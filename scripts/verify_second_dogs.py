"""Isolated regression checks for the second-dog guard on fixed public photos."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

from verify_photo_screen import DATA, EVIDENCE, ROOT, digest, inspect_result, rows

# The shared verifier prepends the live tree when multiprocessing reimports
# this module. Restore the original worker path for the paired baseline.
if __name__ == "__mp_main__" and "--original" in sys.argv:
    sys.path.insert(0, str(Path(sys.argv[sys.argv.index("--original") + 1]).resolve()))

HERE = EVIDENCE / "scout-pairs"
SOURCES = {
    "544": "public-followup",
    "1332": "scout-external",
    "fresh": "scout-pairs",
    "baseline": "scout-pairs",
}


def save_csv(dest, entries):
    with dest.open("w", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=list(entries[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(entries)


def run(which, folder, original):
    base = which == "baseline"
    if base != bool(original):
        raise ValueError("Only the fresh baseline requires a separate copy of the previous app.")
    if base:
        sys.path.insert(0, str(original.resolve()))
    source = SOURCES[which]
    inputs = EVIDENCE / source / "inputs.csv"
    prior = HERE / "baseline.csv" if which == "fresh" else EVIDENCE / f"photo-screen/results-{which}.csv"
    photos = rows(inputs)
    previous = [{} for _ in photos] if base else rows(prior)
    assert len(photos) == len({p["pixels_sha256"] for p in photos}) == len(previous)
    assert len(photos) == (int(which) if which.isdecimal() else 723)
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    os.environ["BREEDFRAME_DATA"] = str(folder / "cases")
    from breedframe import app, config
    from breedframe.agent import Agent
    from breedframe.policies import RulesController
    from breedframe.subjects import HELPER, SOURCE
    from breedframe.screening import verify_screen, SCREEN_DIR, SCREEN_FILES, LOOKALIKES
    from breedframe.suggestions import verify_resnet, RESNET_DIR, RESNET_FILES

    assert app.store.root == folder / "cases"
    assert config.ROOT == (original.resolve() if base else ROOT)
    assert HELPER.stat().st_mtime_ns > SOURCE.stat().st_mtime_ns
    verify_screen()
    verify_resnet()
    files = [HELPER, SOURCE, LOOKALIKES, *sorted((config.ROOT / "breedframe").glob("*.py"))]
    for directory, names in (
        (SCREEN_DIR, SCREEN_FILES),
        (RESNET_DIR, RESNET_FILES),
        (config.MODEL_DIR, RESNET_FILES),
    ):
        files.extend(directory / name for name in names)
    if base:
        registration = json.loads((EVIDENCE / "photo-screen/registration.json").read_text())["sha256"]
        for path, fingerprint in registration.items():
            if path.startswith("breedframe/"):
                assert digest(config.ROOT / path) == fingerprint
    else:
        from breedframe.dog_count import COUNTER_DIR, COUNTER_FILES, verify_counter, counter_issue

        verify_counter()
        files.extend(COUNTER_DIR / name for name in COUNTER_FILES)
    hashes = {str(f.relative_to(config.ROOT)): f for f in files}
    for f in (
        inputs,
        Path(__file__).resolve(),
        ROOT / "scripts/verify_photo_screen.py",
        HERE / "protocol.md",
    ):
        hashes[str(f.relative_to(ROOT))] = f
    if not base:
        hashes[str(prior.relative_to(ROOT))] = prior

    def fingerprints():
        return {k: digest(v) for k, v in hashes.items()}

    frozen = fingerprints()
    manifest = folder / "run.json"
    if manifest.exists():
        assert json.loads(manifest.read_text())["sha256"] == frozen
    else:
        manifest.write_text(
            json.dumps(dict(start=datetime.now(timezone.utc).isoformat(), sha256=frozen), indent=2) + "\n"
        )
    completed = folder / "completed.jsonl"
    done = [json.loads(line) for line in completed.read_text().splitlines()] if completed.exists() else []
    agent = Agent(app.store, RulesController(), app.classifier)
    records = []
    try:
        with completed.open("a") as stream:
            for n, (src, old) in enumerate(zip(photos, previous, strict=True), 1):
                assert src["n"] == str(n)
                if not base:
                    assert all(src[k] == old[k] for k in ("n", "photo", "preview", "cohort", "reference"))
                path = DATA / source / "photos" / (src["photo"] + ".jpg")
                assert digest(path) == src["source_sha256"]
                if n <= len(done):
                    saved = done[n - 1]
                    assert (
                        saved["n"] == n
                        and digest(app.store.directory(saved["case"]) / "case.json") == saved["digest"]
                    )
                    case = app.store.load(saved["case"])
                else:
                    case = app.store.create(path.read_bytes())
                    assert case["photos"][0]["sha256"] == src["pixels_sha256"]
                    agent.run(case)
                    case = app.store.load(case["id"])
                assert case["photos"][0]["sha256"] == src["pixels_sha256"]
                result = inspect_result(app, case, src, old or dict(display="", position="", reason=""))
                evidence = case["events"][1]["output"]
                count = evidence.get("dog_count")
                if not base:
                    assert bool(evidence.get("screen")) == bool(count)
                    if count:
                        assert counter_issue(count) in (None, "multiple_dogs")
                    assert result["display"] == "hidden" or (
                        old["display"] == "list" and count and not count["multiple"]
                    )
                    if result["display"] != old["display"]:
                        assert count["multiple"] and result["reason"] == "multiple_dogs"
                    assert result["retry_reason"] == old["retry_reason"]
                result.update(
                    multiple=("yes" if count["multiple"] else "no") if count else "",
                    detector_device=count["device"] if count else "",
                    detector_fallback=count["fallback"] if count else "",
                    detector_seconds=count["inference_seconds"] if count else "",
                )
                records.append(result)
                if n > len(done):
                    print(
                        json.dumps(
                            dict(
                                n=n,
                                case=case["id"],
                                digest=digest(app.store.directory(case["id"]) / "case.json"),
                            )
                        ),
                        file=stream,
                        flush=True,
                    )
                if n in (1, 10, len(photos)) or n % 100 == 0:
                    print(which, n, "of", len(photos), flush=True)
    finally:
        app.classifier.close()
    assert fingerprints() == frozen
    save_csv(folder / "results.csv", records)
    print(Counter((r["previous"], r["display"], r["position"] or r["cohort"]) for r in records), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("which", choices=SOURCES)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--original", type=Path)
    args = parser.parse_args()
    run(args.which, args.folder, args.original)
