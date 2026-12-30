"""Offline replay of the fixed public draw through Scout. Never reads the user's cases."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/public-followup"
sys.path.insert(0, str(ROOT))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def verify_case(app, case, row, prior):
    from breedframe.evidence import build_report, current_flags
    from breedframe.subjects import STRONG_LANDMARK
    from breedframe.suggestions import supported_breed

    events = case["events"]
    assert all(e["kind"] == "tool" and e["status"] == "ok" for e in events)
    assert events[0]["tool"] == "inspect_image"
    inspection = events[0]["output"]
    detection = inspection["detection"]
    assert detection["status"] in {"checked", "skipped"}
    retry = detection.get("retry_reason", "")
    face = detection.get("face", {})
    contrast = face.get("contrast_recovered", False)
    assert not (retry and contrast)
    if retry:
        assert retry == prior["reason"] and retry in {"no_dog_detected", "face_unverified"}
    if contrast:
        assert prior["reason"] == "face_exposure" and 40 <= face["median_luminance"] < 50
    classified = events[1]["tool"] == "classify_breed"
    assert classified == (not inspection["quality_flags"])
    output = events[1]["output"] if classified else {}
    if classified:
        assert not output["fallback"] and not output["suggestions"]["fallback"]

    view = app.present_case(case)
    result = view["assessment"]
    flags = current_flags(view["comparison"])
    assert case["status"] == "awaiting_photo" and not view["comparison"]["report_eligible_ids"]
    finished = dict(case, status="complete", report=build_report(case), request=None)
    assert app.present_case(finished)["assessment"] == result
    assert not result["candidates"] and not result["review_result_id"] and not view["direct_guesses"]
    names = result["possible_matches"]
    markdown = app.export_report(case["id"]).body.decode()
    detailed = app.export_report(case["id"], include_guesses=True).body.decode()
    assert f"## {result['title']}\n" in markdown and result["detail"] in markdown
    assert [s[2:] for s in markdown.splitlines() if s.startswith("- ")] == names
    position = ""
    added_by = ""
    if names:
        assert len(names) == len(set(names)) == 3 and not flags
        candidates = output["suggestions"]["candidates"][:3]
        ids = [c["class_id"] for c in candidates]
        assert ids == [c["class_id"] for c in result["guesses"][:3]]
        assert names == [c["label"][0].upper() + c["label"][1:].replace("_", " ") for c in candidates]
        assert "ResNet-50" in result["source"] and ": raw score " in detailed
        prior_support = supported_breed(
            output, strong_face=face["score"] >= STRONG_LANDMARK, allow_pair_at_floor=False
        )
        if retry or contrast:
            assert prior_support
            added_by = "retry" if retry else "contrast"
        elif not prior_support:
            assert prior["reason"] == "breed_uncertain"
            added_by = "pair"
        assert bool(added_by) == (prior["display"] == "hidden")
        if row["cohort"] == "shared":
            target = int(row["resnet_id"])
            position = ids.index(target) + 1 if target in ids else "miss"
    else:
        assert flags and not result["guesses"] and not view["allow_direct_comparison"]
        assert not output.get("candidates") and not output.get("suggestions", {}).get("candidates")
        assert "native_top_id" not in output.get("suggestions", {})
        assert not view["comparison"]["candidates"] and ": raw score " not in detailed
        assert result["photo_rejected"] == ("breed_uncertain" not in flags)

    return {
        **{k: row[k] for k in ("n", "photo", "cohort", "reference", "preview")},
        "previous": prior["display"],
        "retry_reason": retry,
        "partial_contrast": "yes" if contrast else "",
        "added_by": added_by,
        "display": "list" if names else "hidden",
        "top3": " | ".join(names),
        "position": position,
        "reason": " ".join(flags),
        "device": output.get("device", ""),
        "resnet_device": output.get("suggestions", {}).get("device", ""),
    }


def run(photos, destination):
    registration = json.loads((EVIDENCE / "registration.json").read_text())
    for filename, checksum in registration["sha256"].items():
        if filename.startswith(("models/", "docs/")):
            assert digest(ROOT / filename) == checksum, filename
    rows = read_rows(EVIDENCE / "inputs.csv")
    baseline = EVIDENCE.parent / "photo-suitability.csv"
    plan = json.loads((EVIDENCE.parent / "recognition-recovery/retry-plan.json").read_text())
    assert digest(baseline) == plan["checksums"][str(baseline.relative_to(ROOT))]
    previous = read_rows(baseline)
    assert len(rows) == len(previous) == len({r["pixels_sha256"] for r in rows}) == 544
    destination.mkdir(parents=True, exist_ok=False)
    os.environ["BREEDFRAME_DATA"] = str(destination / "cases")
    from breedframe import app
    from breedframe.agent import Agent
    from breedframe.policies import RulesController
    from breedframe.subjects import HELPER, SOURCE

    assert app.store.root == destination / "cases"
    assert HELPER.stat().st_mtime_ns > SOURCE.stat().st_mtime_ns
    agent = Agent(app.store, RulesController(), app.classifier)
    results = []
    try:
        for index, (row, prior) in enumerate(zip(rows, previous, strict=True), 1):
            assert all(row[k] == prior[k] for k in ("n", "photo", "cohort", "preview", "reference"))
            assert index == int(row["n"])
            source = photos / (row["photo"] + ".jpg")
            assert digest(source) == row["source_sha256"], source
            case = app.store.create(source.read_bytes())
            assert case["photos"][0]["sha256"] == row["pixels_sha256"]
            agent.run(case)
            results.append(verify_case(app, app.store.load(case["id"]), row, prior))
            if index % 100 == 0 or index == len(rows):
                print(f"Verified {index}/{len(rows)}", flush=True)
    finally:
        app.classifier.close()
    with (destination / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    clear = [r for r in results if r["cohort"] == "shared" and r["preview"] == "clear"]
    shown = [r for r in results if r["display"] == "list"]
    helpful = [r for r in clear if r["position"] in (1, 2, 3)]
    print(f"{len(helpful)}/{len(clear)} clear photos with a top-three hit, {len(shown)} lists in all.")
    retained = [r for r in previous if r["display"] == "list"]
    for old in retained:
        current = results[int(old["n"]) - 1]
        assert current["top3"] == old["top3"] and str(current["position"]) == old["position"], old["n"]
    assert len(helpful) > len(retained) == 142
    assert len(helpful) == len(shown), "Check for a miss or a list outside the clear supported group."
    print(f"Retained {len(retained)} lists in order. No lists on the other {len(rows) - len(clear)} photos.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path, help="Public JPEGs named with the photo IDs in inputs.csv")
    parser.add_argument("destination", type=Path, help="New directory for local cases and results.csv")
    args = parser.parse_args()
    run(args.photos, args.destination)
