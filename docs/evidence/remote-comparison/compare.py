"""Pair the GitHub replay to the saved Scout assessments without rerunning the models."""

import csv
import json
import os
from pathlib import Path
import sys

import replay

HERE = Path(__file__).resolve().parent
ROOT = replay.ROOT
EVIDENCE = replay.EVIDENCE
WORK = replay.WORK
LAST = replay.DATA / "scout-pairs"
sys.path.insert(0, str(ROOT))
os.environ["BREEDFRAME_DATA"] = str(WORK / "review")
SMALL = {
    "airedale": (54, 191),
    "collie": (67, 231),
    "english_springer": (22, 217),
    "german_shepherd": (79, 235),
    "golden_retriever": (8, 207),
    "labrador_retriever": (80, 208),
    "malinois": (95, 225),
    "scotch_terrier": (116, 199),
}


def journal(directory):
    return [json.loads(x) for x in (directory / "completed.jsonl").read_text().splitlines()]


def checked(directory, entry, pixels):
    p = directory / "cases" / entry["case"] / "case.json"
    assert replay.digest(p) == entry["digest"]
    c = json.loads(p.read_text())
    assert c["photos"][0]["sha256"] == pixels
    assert c["status"] in {"complete", "awaiting_photo"}
    assert len(c["photos"]) == 1 and c["id"] == entry["case"]
    assert all(e["kind"] == "tool" and e["status"] == "ok" for e in c["events"])
    return c


def crosswalk():
    cross = {}
    for key in ("544", "1332"):
        for r in replay.rows(EVIDENCE / replay.SETS[key] / "inputs.csv"):
            if r["cohort"] == "shared":
                pair = (r["reference"], int(r["resnet_id"]))
                assert cross.setdefault(pair, int(r["vit_id"])) == int(r["vit_id"])
    assert len(cross) == 110
    return cross


def group(tag, r):
    if tag == "51":
        return "original " + r["group"]
    if r["cohort"] == "shared":
        return {
            "clear": "clear",
            "limited": "limited",
            "group": "group",
            "negative": "unverified preview",
            "uncertain": "unverified preview",
        }[r["preview"]]
    return {
        "partial": "cropped group",
        "other_partial": "cropped group",
        "single": "cropped single",
        "truncated": "incomplete label",
    }.get(r["cohort"], r["cohort"])


def position(candidates, target):
    ids = [int(c["class_id"]) for c in candidates]
    assert len(set(ids)) == len(ids)
    return str(ids.index(target) + 1) if target in ids else "miss"


def paired(only=None):
    from breedframe import app, config

    assert config.ROOT == ROOT and app.store.root == WORK / "review"
    assert json.loads((WORK / "remote/run.json").read_text())["sha256"] == replay.check_assets()
    mapping = crosswalk()
    old = journal(WORK / "remote")
    if not only:
        assert len(old) == 2650 and len({r["photo"] for r in old}) == 2650
    raw = list(replay.inputs())
    assert len({r[-1] for r in raw}) == 2650
    records = []
    for tag in [only] if only else ["544", "1332", "723", "51"]:
        key = "fresh" if tag == "723" else tag
        small = tag == "51"
        directory = WORK / "latest-51" if small else LAST / ("run-" + key)
        manifest = json.loads((directory / "run.json").read_text())
        if not small:
            assert replay.digest(directory / "results.csv") == replay.digest(
                EVIDENCE / "scout-pairs" / (key + ".csv")
            )
            assert manifest == json.loads((EVIDENCE / "scout-pairs" / ("run-" + key + ".json")).read_text())
            for p, v in manifest["sha256"].items():
                if not p.startswith("models/"):
                    assert replay.digest(ROOT / p) == v, p
        local = journal(directory)
        src = replay.rows(
            EVIDENCE / "resnet-suggestions.csv" if small else EVIDENCE / replay.SETS[tag] / "inputs.csv"
        )
        fresh = [None] * 51 if small else replay.rows(directory / "results.csv")
        before = [e for e in old if e["dataset"] == tag]
        photos = [e for e in raw if e[0] == tag]
        assert len(src) == len(local) == len(before) == int(tag)
        for s, a, b, row, (_, n, photo, _, _, pixels) in zip(src, before, local, fresh, photos, strict=True):
            assert n == a["n"] == b["n"] and a["photo"] == photo
            left = checked(WORK / "remote", a, pixels)
            right = checked(directory, b, pixels)
            previous = left["events"][1]["output"]
            assert len(previous["candidates"]) == a["names"] == 5
            current = right["events"][1]["output"]
            result = app.present_case(right)["assessment"]
            names = result["possible_matches"]
            shown = bool(names)
            assert len(names) in (0, 3)
            if shown:
                assert previous["candidates"] == current["candidates"]
                assert len(result["guesses"]) >= 3
            else:
                assert not result["guesses"] and not current.get("candidates")
            if row:
                assert s["photo"] == row["photo"] == photo
                assert (row["display"] == "list") == shown
                assert all(s[k] == row[k] for k in ("n", "cohort", "preview", "reference"))
            else:
                assert b["names"] == len(names) and s["photo_id"] == photo
            cohort = group(tag, s)
            eligible = cohort in ("clear", "original supported")
            rank = now = ""
            if eligible:
                if small:
                    vi, rn = SMALL[s["reference"]]
                else:
                    rn = int(s["resnet_id"])
                    vi = mapping[(s["reference"], rn)]
                rank = position(previous["candidates"], vi)
                now = position(current["suggestions"]["candidates"][:3], rn) if shown else "hidden"
                if row:
                    assert (row["position"] or "hidden") == now
                    if shown:
                        assert row["top3"].split(" | ") == names
            reason = "" if shown else (row["reason"].split()[0] if row else right["request"]["reason"])
            breed_check = ""
            if row and reason == "breed_uncertain":
                score = current["suggestions"]["native_top_score"]
                if not row["screen"]:
                    assert score < 0.90
                    breed_check = "below 0.90"
                elif row["screen"] == "pass" and row["multiple"] == "no":
                    breed_check = "passed photo and dog count checks"
                else:
                    breed_check = "additional screen or count concern"
            records.append(
                dict(
                    dataset=tag,
                    n=n,
                    photo=photo,
                    group=cohort,
                    reference=s["reference"] if eligible else "",
                    remote_names=5,
                    current_names=len(names),
                    remote_rank=rank,
                    current_rank=now,
                    reason=reason,
                    breed_check=breed_check,
                    remote_formal_match=int((left.get("report") or {}).get("outcome") == "visual_matches"),
                    current_formal_match=int((right.get("report") or {}).get("outcome") == "visual_matches"),
                    remote_device=previous["device"],
                    remote_fallback=bool(previous["fallback"]),
                )
            )
    return records


if __name__ == "__main__":
    output = paired()
    with (HERE / "paired.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print("Matched and verified", len(output))
