"""Replay Scout on the two fixed sets of public photographs. Never read the user's cases."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EVIDENCE = ROOT / "docs/evidence"
DATA = ROOT / "data/recognition-assessment"
SETS = {
    "544": ("public-followup", "recovered-matches.csv"),
    "1332": ("scout-external", "scout-external/results.csv"),
}


def digest(p):
    with p.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def inspect_result(app, case, src, before):
    from breedframe.evidence import build_report, current_flags, recovered_subject
    from breedframe.screening import screen_issue

    events = case["events"]
    assert all(e["status"] == "ok" and e["kind"] == "tool" for e in events), src["n"]
    assert events[0]["tool"] == "inspect_image" and case["status"] in ("awaiting_photo", "complete")
    inspection = events[0]["output"]
    detection = inspection["detection"]
    assert detection["status"] in ("skipped", "checked")
    classified = events[1]["tool"] == "classify_breed"
    assert classified == (not inspection["quality_flags"])
    out = events[1]["output"] if classified else {}
    alt = out.get("suggestions", {})
    face = detection.get("face", {})
    screen = out.get("screen")
    if classified:
        assert detection["screen_required"]
    if face.get("dark_detail_recovered"):
        assert not detection.get("retry_reason") and not face.get("contrast_recovered")
    view = app.present_case(case)
    report = view["assessment"]
    flags = current_flags(view["comparison"])
    if case["status"] == "awaiting_photo":
        finished = dict(case, status="complete", report=build_report(case), request=None)
        assert app.present_case(finished)["assessment"] == report
    assert not report["review_result_id"] and not view["direct_guesses"] and not report["candidates"]
    names = report["possible_matches"]
    basic = app.export_report(case["id"]).body.decode()
    details = app.export_report(case["id"], include_guesses=True).body.decode()
    assert f"## {report['title']}\n" in basic and report["detail"] in basic
    assert [line[2:] for line in basic.splitlines() if line.startswith("- ")] == names
    assert (": raw score " in details) == bool(names)
    clear = src["preview"] == "clear" and src["cohort"] == "shared"
    position = ""
    if names:
        assert not flags and screen and not screen_issue(screen, face, recovered=recovered_subject(detection))
        assert len(set(names)) == len(names) == 3
        ranked = alt["candidates"][:3]
        ids = [c["class_id"] for c in ranked]
        assert ids == [c["class_id"] for c in report["guesses"][:3]]
        assert names == [c["label"][0].upper() + c["label"][1:].replace("_", " ") for c in ranked]
        if clear:
            target = int(src["resnet_id"])
            position = str(ids.index(target) + 1) if target in ids else "miss"
            if before["display"] == "list":
                assert before["top3"] == " | ".join(names) and before["position"] == position
    else:
        assert flags and not report["guesses"] and not view["allow_direct_comparison"]
        assert not out.get("candidates") and not alt.get("candidates") and "native_top_id" not in alt
        assert not view["comparison"]["candidates"]
        assert report["photo_rejected"] == ("breed_uncertain" not in flags)
    return dict(
        **{k: src[k] for k in ("n", "photo", "preview", "reference", "cohort")},
        previous=before["display"],
        previous_position=before["position"] if clear else "",
        previous_reason=before["reason"],
        display="list" if names else "hidden",
        position=position,
        top3=" | ".join(names) if clear else "",
        reason=" ".join(flags),
        retry_reason=detection.get("retry_reason", ""),
        dark_detail="yes" if face.get("dark_detail_recovered") else "",
        edge="yes" if face.get("clipped_landmark") else "",
        screen=screen_issue(screen, face, recovered=recovered_subject(detection)) or "pass" if screen else "",
        device=out.get("device", ""),
        resnet_device=alt.get("device", ""),
        screen_device=screen["device"] if screen else "",
        fallback=" ".join(
            k for k, v in (("vit", out), ("resnet", alt), ("screen", screen)) if v and v.get("fallback")
        ),
    )


def run(which, folder):
    data, previous = SETS[which]
    source = EVIDENCE / data / "inputs.csv"
    before = EVIDENCE / previous
    inputs, prior = rows(source), rows(before)
    assert len(inputs) == len(prior) == len({r["pixels_sha256"] for r in inputs}) == int(which)
    folder = folder.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    os.environ["BREEDFRAME_DATA"] = str(folder / "cases")
    from breedframe import app
    from breedframe.agent import Agent
    from breedframe.policies import RulesController
    from breedframe.subjects import HELPER, SOURCE
    from breedframe.screening import verify_screen, SCREEN_DIR, SCREEN_FILES, LOOKALIKES
    from breedframe.suggestions import verify_resnet, RESNET_DIR, RESNET_FILES

    verify_screen()
    verify_resnet()
    assert app.store.root == folder / "cases" and HELPER.stat().st_mtime_ns > SOURCE.stat().st_mtime_ns
    files = [
        source,
        before,
        HELPER,
        SOURCE,
        LOOKALIKES,
        Path(__file__).resolve(),
        *sorted((ROOT / "breedframe").glob("*.py")),
        *(SCREEN_DIR / k for k in SCREEN_FILES),
        *(RESNET_DIR / k for k in RESNET_FILES),
        *(ROOT / "models/vit" / k for k in RESNET_FILES),
    ]
    hashes = {str(f.relative_to(ROOT)): digest(f) for f in files}
    manifest = folder / "run.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())["sha256"] == hashes
    else:
        manifest.write_text(
            json.dumps(dict(started_utc=datetime.now(timezone.utc).isoformat(), sha256=hashes), indent=2)
            + "\n"
        )
    completed = folder / "completed.jsonl"
    done = [json.loads(line) for line in completed.read_text().splitlines()] if completed.exists() else []
    agent = Agent(app.store, RulesController(), app.classifier)
    results = []
    try:
        with completed.open("a") as stream:
            for i, (src, old) in enumerate(zip(inputs, prior, strict=True), 1):
                assert str(i) == src["n"] and all(
                    src[k] == old[k] for k in ("n", "photo", "reference", "preview", "cohort")
                )
                path = DATA / data / "photos" / (src["photo"] + ".jpg")
                assert digest(path) == src["source_sha256"]
                if i <= len(done):
                    saved = done[i - 1]
                    assert (
                        saved["n"] == i
                        and digest(app.store.directory(saved["case"]) / "case.json") == saved["digest"]
                    )
                    case = app.store.load(saved["case"])
                else:
                    case = app.store.create(path.read_bytes())
                    assert case["photos"][0]["sha256"] == src["pixels_sha256"]
                    agent.run(case)
                    case = app.store.load(case["id"])
                assert case["photos"][0]["sha256"] == src["pixels_sha256"]
                results.append(inspect_result(app, case, src, old))
                if i > len(done):
                    print(
                        json.dumps(
                            dict(
                                n=i,
                                case=case["id"],
                                digest=digest(app.store.directory(case["id"]) / "case.json"),
                            )
                        ),
                        file=stream,
                        flush=True,
                    )
                if i in (1, 10, len(inputs)) or i % 100 == 0:
                    print("Verified", i, "of", which, flush=True)
    finally:
        app.classifier.close()
    assert all(digest(ROOT / k) == v for k, v in hashes.items())
    with (folder / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(results)
    print(Counter((r["previous"], r["display"], r["position"] or r["cohort"]) for r in results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=SETS)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.dataset, args.destination)
