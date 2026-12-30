"""Score the fixed Scout run without invoking either classifier or the detector."""

import csv
import json
import os

from run_batch import D, ROOT, evidence, sha


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_rows(path, rows):
    if path.exists():
        assert read_rows(path) == rows, f"Results diverged from {path}"
        return
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def score(app, case, row, *, check_exports):
    from breedframe.evidence import build_report, current_flags
    from breedframe.subjects import STRONG_LANDMARK
    from breedframe.suggestions import breed_key, supported_breed

    assert case["photos"][0]["sha256"] == row["pixels_sha256"]
    events = case["events"]
    assert all(e["kind"] == "tool" and e["status"] == "ok" for e in events)
    assert events[0]["tool"] == "inspect_image"
    inspection = events[0]["output"]
    detection = inspection["detection"]
    assert detection["status"] in {"checked", "skipped"}
    face = detection.get("face", {})
    retry = detection.get("retry_reason", "")
    contrast = face.get("contrast_recovered", False)
    assert not (retry and contrast)
    if retry:
        assert retry in {"no_dog_detected", "face_unverified"}
    if contrast:
        assert 40 <= face["median_luminance"] < 50
    classified = events[1]["tool"] == "classify_breed"
    assert classified == (not inspection["quality_flags"])
    output = events[1]["output"] if classified else {}
    suggestions = output.get("suggestions", {})

    view = app.present_case(case)
    result = view["assessment"]
    flags = current_flags(view["comparison"])
    if case["status"] == "awaiting_photo":
        finished = dict(case, status="complete", report=build_report(case), request=None)
        assert app.present_case(finished)["assessment"] == result
    assert not result["review_result_id"] and not view["direct_guesses"]

    names = result["possible_matches"]
    headline = result["candidates"]
    if check_exports:
        markdown = app.export_report(case["id"]).body.decode()
        detailed = app.export_report(case["id"], include_guesses=True).body.decode()
        assert f"## {result['title']}\n" in markdown and result["detail"] in markdown
        if not headline:
            assert [s[2:] for s in markdown.splitlines() if s.startswith("- ")] == names
        assert (": raw score " in detailed) == bool(names or headline)

    position = added = ""
    shared_clear = row["preview"] == "clear" and row["cohort"] == "shared"
    if names or headline:
        assert not flags and not (names and headline)
        strong = face["score"] >= STRONG_LANDMARK
        prior_support = supported_breed(output, strong_face=strong, allow_pair_at_floor=False)
        if retry or contrast:
            # A failed subject or exposure check used to end processing before classification.
            assert prior_support and not headline
            added = "retry" if retry else "contrast"
        elif not prior_support:
            assert strong and 0.90 <= suggestions["native_top_score"] < 0.98
            assert list(map(breed_key, output["candidates"][:2])) == list(
                map(breed_key, suggestions["candidates"][:2])
            )
            added = "pair"
        if names:
            display = "list"
            assert len(names) == len(set(names)) == 3
            candidates = suggestions["candidates"][:3]
            ids = [c["class_id"] for c in candidates]
            assert ids == [c["class_id"] for c in result["guesses"][:3]]
            assert names == [c["label"][0].upper() + c["label"][1:].replace("_", " ") for c in candidates]
            assert "ResNet-50" in result["source"]
            if shared_clear:
                target = int(row["resnet_id"])
                position = str(ids.index(target) + 1) if target in ids else "miss"
        else:
            display = "single"
            assert result["tag"] == "VISUAL MATCH" and case["status"] == "complete"
            if shared_clear:
                position = "1" if int(row["vit_id"]) == headline[0]["class_id"] else "miss"
    else:
        display = "hidden"
        assert flags and not result["guesses"] and not view["allow_direct_comparison"]
        assert not output.get("candidates") and not suggestions.get("candidates")
        assert "native_top_id" not in suggestions and not view["comparison"]["candidates"]
        assert result["photo_rejected"] == ("breed_uncertain" not in flags)

    return dict(
        n=row["n"],
        photo=row["photo"],
        dataset=row.get("dataset", ""),
        cohort=row["cohort"],
        reference=row["reference"],
        preview=row["preview"],
        previous="hidden" if added else display,
        display=display,
        top3=" | ".join(names) if shared_clear else "",
        position=position,
        added_by=added,
        retry_reason=retry,
        reason=" ".join(flags),
        device=output.get("device", ""),
        previous_position="" if added else position,
        partial_contrast="yes" if contrast else "",
        resnet_device=suggestions.get("device", ""),
        fallback=" ".join(
            label for label, raw in (("vit", output), ("resnet", suggestions)) if raw.get("fallback")
        ),
    )


def exposure(row, case):
    """Describe an excluded list without disclosing any prediction."""
    from breedframe.suggestions import breed_key

    output = case["events"][1]["output"]
    vit = list(map(breed_key, output["candidates"][:2]))
    suggestions = output["suggestions"]["candidates"][:3]
    ranks = list(map(breed_key, suggestions[:2]))
    return dict(
        n=row["n"],
        same_first="yes" if vit[0] == ranks[0] else "no",
        same_pair="yes" if vit == ranks else "no",
        resnet_at_least_098="yes" if suggestions[0]["score"] >= 0.98 else "no",
        reference_in_three=("yes" if int(row["resnet_id"]) in [s["class_id"] for s in suggestions] else "no")
        if row["cohort"] == "shared" and row["preview"] == "limited"
        else "",
    )


def check_reconstruction(app):
    history = D.parent / "scout-recovery/cases"
    old = evidence.parent
    rows = read_rows(old / "public-followup/inputs.csv")
    prior = read_rows(old / "photo-suitability.csv")
    current = read_rows(old / "recovered-matches.csv")
    records = {}
    for path in history.glob("*/case.json"):
        case = json.loads(path.read_text())
        records[case["photos"][0]["sha256"]] = case
    assert len(records) == len(rows) == 544
    for row, before, after in zip(rows, prior, current, strict=True):
        predicted = score(app, records[row["pixels_sha256"]], row, check_exports=False)
        assert all(predicted[k] == v for k, v in after.items()), row["n"]
        assert (
            predicted["previous"] == before["display"]
            and predicted["previous_position"] == before["position"]
        )
        assert before["top3"] == (predicted["top3"] if predicted["previous"] == "list" else "")
    print("Reproduced the two prior decision files on all 544 earlier photos.")


def run():
    from breedframe import app
    from breedframe.subjects import HELPER

    assert app.store.root == D / "cases" and os.environ["BREEDFRAME_DATA"] == str(app.store.root)
    registration = json.loads((evidence / "registration.json").read_text())
    for filename, checksum in registration["sha256"].items():
        assert sha(ROOT / filename) == checksum, filename
    assert sha(HELPER) == registration["detector_sha256"]
    check_reconstruction(app)
    rows = read_rows(evidence / "inputs.csv")
    done = [json.loads(line) for line in (D / "completed.jsonl").read_text().splitlines()]
    assert len(rows) == len(done) == len({r["pixels_sha256"] for r in rows}) == 1332
    results, exposures = [], []
    for i, (row, record) in enumerate(zip(rows, done, strict=True), 1):
        assert int(row["n"]) == record["n"] == i and row["photo"] == record["photo"]
        assert sha(app.store.directory(record["case"]) / "case.json") == record["record"]
        case = app.store.load(record["case"])
        result = score(app, case, row, check_exports=True)
        results.append(result)
        if result["display"] == "list" and not result["position"]:
            exposures.append(exposure(row, case))
    write_rows(evidence / "results.csv", results)
    if exposures:
        write_rows(evidence / "exposures.csv", exposures)
    print("Reopened and checked both export formats for all", len(results), "public cases.")


if __name__ == "__main__":
    run()
