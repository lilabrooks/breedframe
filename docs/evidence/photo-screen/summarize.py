"""Audit published, redacted results without running a model or opening any photos."""

import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {
    544: ("public-followup/inputs.csv", "recovered-matches.csv"),
    1332: ("scout-external/inputs.csv", "scout-external/results.csv"),
}


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, records):
    with (HERE / name).open("w", newline="") as f:
        fields = dict.fromkeys(key for record in records for key in record)
        writer = csv.DictWriter(f, fieldnames=list(fields), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def target(row):
    return row["cohort"] == "shared" and row["preview"] == "clear"


def hit(pos):
    return pos in ("1", "2", "3")


def counts(dataset, name, group, *, scored):
    before = sum(r["previous"] == "list" for r in group)
    now = sum(r["display"] == "list" for r in group)
    kept = sum(r["previous"] == r["display"] == "list" for r in group)
    row = dict(
        dataset=dataset,
        group=name,
        n=len(group),
        before_lists=before,
        now_lists=now,
        hidden=len(group) - now,
        kept_lists=kept,
        removed_lists=before - kept,
        added_lists=now - kept,
    )
    if scored:
        previous = sum(hit(r["previous_position"]) for r in group)
        current = sum(hit(r["position"]) for r in group)
        retained = sum(hit(r["position"]) and hit(r["previous_position"]) for r in group)
        row.update(
            before_hits=previous,
            now_hits=current,
            retained_hits=retained,
            lost_hits=previous - retained,
            added_hits=current - retained,
            first=sum(r["position"] == "1" for r in group),
            wrong=now - current,
        )
    return row


def audit(dataset):
    src, base = SOURCES[dataset]
    registration = json.loads((HERE / "registration.json").read_text())
    run = json.loads((HERE / f"run-{dataset}.json").read_text())
    assert registration["frozen_utc"] < run["started_utc"]
    for key, value in registration["sha256"].items():
        if key.startswith("docs/"):
            assert sha256((HERE.parents[2] / key).read_bytes()).hexdigest() == value
        elif key != "scripts/fit_photo_screen.py":
            assert run["sha256"][key] == value
    for f in (src, base):
        assert run["sha256"]["docs/evidence/" + f] == sha256((HERE.parent / f).read_bytes()).hexdigest()
    records = read(HERE / f"results-{dataset}.csv")
    assert len(records) == len({r["photo"] for r in records}) == dataset
    for row, source, prior in zip(records, read(HERE.parent / src), read(HERE.parent / base), strict=True):
        for key in ("n", "photo", "preview", "reference", "cohort"):
            assert row[key] == source[key] == prior[key]
        assert row["previous"] == prior["display"] and row["previous_reason"] == prior["reason"]
        assert row["display"] in ("list", "hidden")
        assert bool(row["reason"]) == (row["display"] == "hidden")
        if row["display"] == "list":
            assert row["screen"] == "pass"
        if not target(row):
            assert not row["position"] and not row["previous_position"] and not row["top3"]
        else:
            assert prior["position"] == row["previous_position"]
            if row["display"] == "list":
                assert hit(row["position"]) or row["position"] == "miss"
                assert len(set(row["top3"].split(" | "))) == 3
                if row["previous"] == "list":
                    assert row["position"] == row["previous_position"] and row["top3"] == prior["top3"]
            else:
                assert not row["top3"] and not row["position"]
        if row["dark_detail"]:
            assert not row["retry_reason"]
        row["source"] = source.get(
            "dataset", "Oxford-IIIT-test" if row["photo"].startswith("pet-") else "COCO"
        )
    return records


def main():
    summary, breeds, changes = [], [], []
    for n in SOURCES:
        records = audit(n)
        clear = [r for r in records if target(r)]
        excluded = [r for r in records if not target(r)]
        assert len(clear) == {544: 274, 1332: 673}[n]
        summary.append(counts(n, "all clear supported", clear, scored=True))
        for key in ("source", "reference"):
            groups = defaultdict(list)
            for row in records:
                if row["cohort"] == "shared":
                    groups[row[key]]
                    if target(row):
                        groups[row[key]].append(row)
            for name, group in sorted(groups.items()):
                (breeds if key == "reference" else summary).append(counts(n, name, group, scored=True))
        groups = defaultdict(list)
        for r in excluded:
            key = "shared " + r["preview"] if r["cohort"] == "shared" else r["cohort"]
            groups[key].append(r)
        for k, group in [("all excluded", excluded), *sorted(groups.items())]:
            summary.append(counts(n, k, group, scored=False))
        for breed in sorted({r["reference"] for r in groups["unsupported"]}):
            group = [r for r in groups["unsupported"] if r["reference"] == breed]
            summary.append(counts(n, "unsupported " + breed, group, scored=False))
        for row in records:
            if row["previous"] != row["display"]:
                changes.append(
                    dict(
                        dataset=n,
                        n=row["n"],
                        cohort=row["cohort"],
                        preview=row["preview"],
                        reference=row["reference"],
                        previous=row["previous"],
                        display=row["display"],
                        before=row["previous_reason"] or row["previous_position"],
                        now=row["reason"] or row["position"],
                        screen=row["screen"],
                        edge=row["edge"],
                        dark_detail=row["dark_detail"],
                    )
                )
        if n == 1332:
            secondary = read(HERE.parent / "scout-second-review/blind-ratings.csv")
            for r, t in zip(records, secondary, strict=True):
                assert r["n"] == t["n"]
                r["second"] = t["preview"]
                r["dark"] = t["dark_face"]
            for flag in ("yes", "no"):
                group = [
                    r
                    for r in records
                    if r["cohort"] == "shared" and r["second"] == "clear" and r["dark"] == flag
                ]
                # Secondary-only clear rows have no published breed position.
                # Report visibility and exposure rejections only.
                stratum = counts(n, "second clear, dark=" + flag, group, scored=False)
                stratum.update(
                    before_lighting_stops=sum("face_exposure" in r["previous_reason"] for r in group),
                    now_lighting_stops=sum("face_exposure" in r["reason"] for r in group),
                )
                summary.append(stratum)
            for flag in ("yes", "no"):
                both = [r for r in clear if r["second"] == "clear" and r["dark"] == flag]
                summary.append(counts(n, "both clear, dark=" + flag, both, scored=True))
            both = [
                r for r in excluded if r["cohort"] == "shared" and r["preview"] == r["second"] == "limited"
            ]
            summary.append(counts(n, "both limited", both, scored=False))
        print(
            n,
            "devices",
            Counter((r["device"], r["resnet_device"], r["screen_device"], r["fallback"]) for r in records),
        )
        print(
            "dark detail",
            Counter((target(r), r["display"], r["reason"]) for r in records if r["dark_detail"]),
        )
        print(
            "removed hits",
            Counter(
                (r["reason"], r["screen"], r["edge"])
                for r in records
                if hit(r["previous_position"]) and not hit(r["position"])
            ),
        )
    write("summary.csv", summary)
    write("by-breed.csv", breeds)
    write("changes.csv", changes)


if __name__ == "__main__":
    main()
