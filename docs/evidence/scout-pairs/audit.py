"""Recompute the paired results using the redacted records, without running inference."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = {
    "544": ("public-followup/inputs.csv", "photo-screen/results-544.csv"),
    "1332": ("scout-external/inputs.csv", "photo-screen/results-1332.csv"),
    "fresh": ("scout-pairs/inputs.csv", "scout-pairs/baseline.csv"),
}


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, items):
    with (HERE / name).open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(items)


def clear(r):
    return r["cohort"] == "shared" and r["preview"] == "clear"


def hits(r):
    return r["position"] in {"1", "2", "3"}


def counts(name, group, rr):
    shown = sum(r["display"] == "list" for r in rr)
    previous = sum(r["previous"] == "list" for r in rr)
    before_hits = sum(r["previous_position"] in {"1", "2", "3"} for r in rr)
    current_hits = sum(hits(r) for r in rr)
    scored = all(clear(r) for r in rr)
    return dict(
        dataset=name,
        group=group,
        n=len(rr),
        before_lists=previous,
        lists=shown,
        hidden=len(rr) - shown,
        removed=previous - shown,
        app_checked=sum(bool(r["multiple"]) for r in rr),
        app_found_multiple=sum(r["multiple"] == "yes" for r in rr),
        separate_found_multiple=sum(r["separate"] == "yes" for r in rr) if name == "fresh" else "",
        earlier_hits=before_hits if scored else "",
        kept_hits=current_hits if scored else "",
        lost_hits=before_hits - current_hits if scored else "",
        first=sum(r["position"] == "1" for r in rr) if scored else "",
        wrong=shown - current_hits if scored else "",
    )


def audit(name):
    src, prev = (HERE.parent / p for p in SOURCES[name])
    source, old, results = rows(src), rows(prev), rows(HERE / (name + ".csv"))
    independent = rows(HERE / "all-inputs.csv") if name == "fresh" else [None] * len(results)
    assert len(results) == len({r["photo"] for r in results}) == (723 if name == "fresh" else int(name))
    registration = json.loads((HERE / "registration.json").read_text())
    run = json.loads((HERE / ("run-" + name + ".json")).read_text())
    assert registration["frozen"] < run["start"]
    for k, v in registration["sha256"].items():
        if k.endswith("design.md"):
            assert sha256((HERE / "design.md").read_bytes()).hexdigest() == v
        else:
            assert run["sha256"][k] == v
    for p in (src, prev, HERE / "protocol.md"):
        assert run["sha256"][str(p.relative_to(HERE.parents[2]))] == sha256(p.read_bytes()).hexdigest()
    if name == "fresh":
        frozen = json.loads((HERE / "draw.json").read_text())
        base = json.loads((HERE / "run-baseline.json").read_text())
        assert frozen["frozen"] < base["start"] < run["start"]
        for k in ("inputs.csv", "exclusions.json", "registration.json"):
            assert frozen["sha256"][k] == sha256((HERE / k).read_bytes()).hexdigest()
        for k, v in json.loads((HERE.parent / "photo-screen/registration.json").read_text())[
            "sha256"
        ].items():
            if k.startswith("breedframe/"):
                assert base["sha256"][k] == v
    for i, (s, a, b, c) in enumerate(zip(source, old, results, independent, strict=True), 1):
        assert all(s[k] == a[k] == b[k] for k in ("photo", "n", "reference", "preview", "cohort"))
        assert i == int(s["n"]) and b["previous"] == a["display"] and b["previous_reason"] == a["reason"]
        assert b["previous_position"] == a["position"]
        assert b["display"] in ("list", "hidden") and b["multiple"] in ("yes", "no", "")
        assert bool(b["screen"]) == bool(b["multiple"])
        assert bool(b["reason"]) == (b["display"] == "hidden")
        assert a["retry_reason"] == b["retry_reason"]
        if b["display"] == "list":
            assert a["display"] == "list" and b["multiple"] == "no" and b["screen"] == "pass"
            assert b["position"] == a["position"] and b["top3"] == a["top3"]
            if clear(b):
                assert len(set(b["top3"].split(" | "))) == 3 and (hits(b) or b["position"] == "miss")
        if not clear(b) or b["display"] == "hidden":
            assert not b["top3"] and not b["position"]
        if a["display"] != b["display"]:
            assert b["multiple"] == "yes" and b["reason"] == "multiple_dogs"
        else:
            assert a["reason"] == b["reason"]
        b["separate"] = ""
        if c:
            assert c["n"] == s["n"] and c["photo"] == s["photo"] and c["cohort"] == s["cohort"]
            assert c["app_checked"] == str(bool(b["multiple"]))
            assert c["multiple"] in ("yes", "no") and (not b["multiple"] or b["multiple"] == c["multiple"])
            b["separate"] = c["multiple"]
    return results


def main():
    summary, changes, breeds = [], [], []
    for name in SOURCES:
        items = audit(name)
        groups = defaultdict(list)
        by_breed = defaultdict(list)
        for r in items:
            group = r["cohort"] if r["cohort"] != "shared" else "shared " + r["preview"]
            groups[group].append(r)
            if clear(r):
                by_breed[r["reference"]].append(r)
            if r["display"] != r["previous"]:
                changes.append(
                    dict(
                        dataset=name,
                        **{
                            k: r[k]
                            for k in (
                                "n",
                                "photo",
                                "cohort",
                                "preview",
                                "reference",
                                "previous_position",
                                "reason",
                            )
                        },
                    )
                )
        summary.append(counts(name, "all", items))
        summary.extend(counts(name, k, g) for k, g in sorted(groups.items()))
        breeds.extend(counts(name, k, g) for k, g in sorted(by_breed.items()))
        print(name, Counter((r["multiple"], r["detector_device"], r["detector_fallback"]) for r in items))
    write("summary.csv", summary)
    write("changes.csv", changes)
    write("by-breed.csv", breeds)


if __name__ == "__main__":
    main()
