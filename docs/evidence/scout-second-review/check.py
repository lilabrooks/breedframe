"""Verify the two blinded readings against the completed public run, without inference."""

import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TEST = HERE.parent / "scout-external"
RUN = HERE.parents[2] / "data/recognition-assessment/scout-external"
BANDS = ("below 85", "85 to under 170", "170 or more", "box fills frame")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, data):
    with (HERE / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surround(path, box, expected):
    with Image.open(path) as im:
        assert hashlib.sha256(im.tobytes() + str(im.size).encode()).hexdigest() == expected
        w, h = im.size
        x0, y0, x1, y1 = box
        outside = np.ones((h, w), dtype=bool)
        outside[math.floor(y0 * h) : math.ceil(y1 * h), math.floor(x0 * w) : math.ceil(x1 * w)] = False
        values = np.asarray(im.convert("L"))[outside]
        if values.size == 0:
            return BANDS[-1]
        level = float(np.median(values))
        return BANDS[0 if level < 85 else 1 if level < 170 else 2]


def evidence_route(events, row):
    """Record the first sufficient agreement rule in production order, without emitting names."""

    def key(candidate):
        return candidate["label"].casefold().replace("-", "_").replace(" ", "_")

    output = events[1]["output"]
    a, b = output["candidates"][:2]
    lead, second = output["suggestions"]["candidates"][:2]
    high = lead["score"]
    assert high >= 0.90 and a["score"] > b["score"]
    if key(a) == key(lead):
        if a["score"] >= 0.20:
            return "same leader, ViT at least 0.20"
        if high >= 0.98 and a["score"] >= 2 * b["score"]:
            return "same leader, ViT at least twice runner-up"
    assert events[0]["output"]["detection"]["face"]["score"] >= 0.80
    if (high >= 0.98 or row["added_by"] == "pair") and (key(a), key(b)) == (key(lead), key(second)):
        return "same ordered pair"
    assert high >= 0.995 and key(lead) in (key(a), key(b))
    return "ResNet at least 0.995 and within ViT pair"


def join():
    plan = json.loads((HERE / "registration.json").read_text())
    for name in ("review-plan.md", "blind-ratings.csv"):
        assert digest(HERE / name) == plan["sha256"][name]
    background = json.loads((HERE / "background-registration.json").read_text())
    assert digest(HERE / background["file"]) == background["sha256"]
    source = read(TEST / "inputs.csv")
    ratings = read(HERE / "blind-ratings.csv")
    results = read(TEST / "results.csv")
    records = [json.loads(line) for line in (RUN / "completed.jsonl").read_text().splitlines()]
    assert (
        len(source) == len({s["pixels_sha256"] for s in source}) == len({c["case"] for c in records}) == 1332
    )
    old = {r["pixels_sha256"] for r in read(HERE.parent / "public-followup/inputs.csv")}
    assert old.isdisjoint(s["pixels_sha256"] for s in source)
    rows = []
    for i, (s, t, r, c) in enumerate(zip(source, ratings, results, records, strict=True), 1):
        assert str(i) == s["n"] == t["n"] == r["n"] == str(c["n"])
        assert all(s[k] == r[k] for k in ("photo", "dataset", "cohort", "reference", "preview"))
        assert s["photo"] == c["photo"]
        directory = RUN / "cases" / c["case"]
        assert digest(directory / "case.json") == c["record"]
        case = json.loads((directory / "case.json").read_text())
        assert case["photos"][0]["sha256"] == s["pixels_sha256"]
        events = case["events"]
        assert all(e["status"] == "ok" for e in events)
        assert r["display"] in ("list", "hidden", "single") and r["previous"] in ("hidden", r["display"])
        assert bool(r["added_by"]) == (r["display"] != r["previous"])
        assert r["previous_position"] == ("" if r["added_by"] else r["position"])
        hit = False
        # The public report deliberately omits positions outside the primary group.
        # Count reference hits in the second reading directly from displayed class IDs.
        if r["display"] == "list" and s["cohort"] == "shared":
            ids = [x["class_id"] for x in events[1]["output"]["suggestions"]["candidates"][:3]]
            assert len(set(ids)) == 3
            ref = int(s["resnet_id"])
            hit = ref in ids
            if r["preview"] == "clear":
                assert r["position"] == (str(ids.index(ref) + 1) if hit else "miss")
        mode = "not measured"
        under = False
        if t["preview"] == "clear" and s["cohort"] == "shared":
            assert t["dark_face"] in ("yes", "no")
            det = events[0]["output"]["detection"]
            face = det.get("face", {})
            if "median_luminance" in face:
                (box,) = det["boxes"]
                mode = surround(directory / "photo-1.png", box, s["pixels_sha256"])
                under = face["median_luminance"] < 40
            if under or "face_exposure" in r["reason"]:
                assert mode != "not measured" and "face_exposure" in r["reason"]
        rule = evidence_route(events, r) if r["display"] == "list" else ""
        rows.append(
            dict(**r, second=t["preview"], dark=t["dark_face"], hit=hit, band=mode, under=under, rule=rule)
        )
    return rows, plan["shared_counts"]


def counts(group, subset, clear=True):
    def displays(field):
        return sum(r[field] == "list" for r in subset), sum(r[field] == "single" for r in subset)

    old, prev_single = displays("previous")
    new, single = displays("display")
    extra = sum(r["hit"] and r["previous"] == "hidden" for r in subset)
    return dict(
        group=group,
        n=len(subset),
        earlier_lists=old,
        earlier_top3=sum(r["hit"] and r["previous"] == "list" for r in subset) if clear else "",
        earlier_single=prev_single,
        current_lists=new,
        current_top3=sum(r["hit"] for r in subset) if clear else "",
        current_single=single,
        added_correct=extra if clear else "",
        added_wrong=new - old - extra if clear else "",
        face_exposure=sum("face_exposure" in r["reason"] for r in subset),
    )


def lighting(group, band, subset):
    return dict(
        group=group,
        outside_box=band,
        n=len(subset),
        face_exposure=sum("face_exposure" in r["reason"] for r in subset),
        median_below_40=sum(r["under"] for r in subset),
        other_stop=sum(r["display"] == "hidden" and "face_exposure" not in r["reason"] for r in subset),
        displayed=sum(r["display"] != "hidden" for r in subset),
    )


def compare(rows, expected):
    shared = [r for r in rows if r["cohort"] == "shared"]
    reviews, bands, breeds = [], [], []
    for source in ["all", *expected]:
        pool = [r for r in shared if source == "all" or r["dataset"] == source]
        primary = [r for r in pool if r["preview"] == "clear"]
        second = [r for r in pool if r["second"] == "clear"]
        both = [r for r in second if r["preview"] == "clear"]
        dark = [r for r in second if r["dark"] == "yes"]
        other = [r for r in second if r["dark"] == "no"]
        if source != "all":
            assert expected[source] == dict(
                shared=len(pool),
                primary=len(primary),
                second=len(second),
                both=len(both),
                dark_second=len(dark),
            )
        for name, subset in (
            ("primary", primary),
            ("second", second),
            ("both", both),
            ("primary only", [r for r in primary if r["second"] != "clear"]),
            ("second only", [r for r in second if r["preview"] != "clear"]),
            ("second dark", dark),
            ("second other", other),
        ):
            reviews.append(counts(f"{source} / {name}", subset))
        for name, subset in (("dark", dark), ("other", other)):
            for band in ("not measured", "measured", *BANDS):
                sample = (
                    [r for r in subset if r["band"] != "not measured"]
                    if band == "measured"
                    else [r for r in subset if r["band"] == band]
                )
                bands.append(lighting(f"{source} / {name}", band, sample))
    for reader in ("preview", "second"):
        for category in ("limited", "group", "uncertain", "negative"):
            sample = [r for r in shared if r[reader] == category]
            reviews.append(counts(f"shared / {reader} {category}", sample, False))
    for cohort in sorted({r["cohort"] for r in rows} - {"shared"}):
        reviews.append(counts(cohort, [r for r in rows if r["cohort"] == cohort], False))
    measured = [r for r in shared if r["second"] == "clear" and r["band"] != "not measured"]
    for ref in sorted({r["reference"] for r in measured}):
        members = [r for r in measured if r["reference"] == ref]
        dark = [r for r in members if r["dark"] == "yes"]
        other = [r for r in members if r["dark"] == "no"]
        if not (dark and other):
            continue
        a, b = (sum("face_exposure" in r["reason"] for r in g) for g in (dark, other))
        difference = a * len(other) - b * len(dark)
        breeds.append(
            dict(
                reference=ref,
                dark=len(dark),
                dark_stops=a,
                other=len(other),
                other_stops=b,
                higher_stop_rate="dark" if difference > 0 else "other" if difference < 0 else "tied",
            )
        )
    write("sensitivity.csv", reviews)
    write("surroundings.csv", bands)
    write("within-breed.csv", breeds)
    routes = Counter()
    for r in rows:
        if r["display"] != "list":
            continue
        branch = r["retry_reason"] if r["added_by"] == "retry" else r["added_by"] or "previous"
        result = r["cohort"]
        if result == "shared":
            result = ("hit" if r["hit"] else "miss") if r["preview"] == "clear" else r["preview"]
        routes[branch, r["rule"], result] += 1
    write(
        "routes.csv",
        [
            dict(path=path, first_breed_rule=rule, primary_outcome=outcome, lists=n)
            for (path, rule, outcome), n in sorted(routes.items())
        ],
    )
    print("Within-breed comparison of measured faces", Counter(row["higher_stop_rate"] for row in breeds))


if __name__ == "__main__":
    compare(*join())
