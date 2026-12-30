"""Replay the unmodified GitHub commit on the existing public inputs in an isolated case store."""

from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

COMMIT = "691a2658fabc80547c7e6db5acbd7116246b2b8c"
EVIDENCE = Path(__file__).resolve().parents[1]
ROOT = EVIDENCE.parents[1]
DATA = ROOT / "data/recognition-assessment"
WORK = DATA / "remote-691a265"
ORIGINAL = WORK / "source"
SETS = {"544": "public-followup", "1332": "scout-external", "723": "scout-pairs"}
LOCAL = "--local-51" in sys.argv
CODE = ROOT if LOCAL else ORIGINAL
sys.path.insert(0, str(CODE))
OUT = WORK / ("latest-51" if LOCAL else "remote")
os.environ["BREEDFRAME_DATA"] = str(OUT / "cases")
os.environ["HF_HUB_OFFLINE"] = "1"


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inputs():
    for tag, name in SETS.items():
        records = rows(EVIDENCE / name / "inputs.csv")
        assert len(records) == int(tag)
        for r in records:
            yield (
                tag,
                int(r["n"]),
                r["photo"],
                DATA / name / "photos" / (r["photo"] + ".jpg"),
                r["source_sha256"],
                r["pixels_sha256"],
            )
    sources = {}
    for directory in ("paired-suitability", "identity-comparison"):
        for item in json.loads((EVIDENCE / directory / "manifest.json").read_text())["images"]:
            sources[item["id"]] = item
    small = rows(EVIDENCE / "resnet-suggestions.csv")
    assert len(sources) == len(small) == 51
    for n, row in enumerate(small, 1):
        r = sources[row["photo_id"]]
        assert r["normalized_sha256"] == row["normalized_png_sha256"]
        yield (
            "51",
            n,
            r["id"],
            ROOT / r["normalized_path"],
            r["normalized_sha256"],
            r["normalized_metadata"]["sha256"],
        )


def check_assets():
    if not LOCAL:
        tracked = subprocess.check_output(
            [
                "git",
                "ls-tree",
                "-r",
                COMMIT,
                "breedframe",
                "scripts/download_classifier.py",
                "scripts/offline.sb",
                "uv.lock",
            ],
            cwd=ROOT,
            text=True,
        )
        for line in tracked.splitlines():
            info, name = line.split("\t", 1)
            raw = (CODE / name).read_bytes()
            assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == info.split()[2], name
        assert digest(CODE / "uv.lock") == digest(ROOT / "uv.lock")
        assert digest(CODE / "scripts/offline.sb") == digest(ROOT / "scripts/offline.sb")
    current = json.loads((EVIDENCE / "scout-pairs/run-fresh.json").read_text())["sha256"]
    for name, expected in current.items():
        if name.startswith("models/vit/"):
            assert digest(CODE / name) == expected
        if LOCAL and (name.startswith(("models/", "breedframe/")) or name == ".runtime/detect-dogs"):
            assert digest(ROOT / name) == expected
    return {
        str(p.relative_to(ROOT)): digest(p)
        for p in [
            Path(__file__),
            *[EVIDENCE / s / "inputs.csv" for s in SETS.values()],
            EVIDENCE / "resnet-suggestions.csv",
            *sorted((CODE / "breedframe").glob("*.py")),
            CODE / "breedframe/static/app.js",
            CODE / "uv.lock",
            *[CODE / k for k in current if k.startswith("models/vit/")],
        ]
    }


def run():
    from breedframe import app, config
    from breedframe.agent import Agent
    from breedframe.policies import RulesController

    assert config.ROOT == CODE and app.store.root == OUT / "cases"
    records = [r for r in inputs() if not LOCAL or r[0] == "51"]
    assert len(records) == (51 if LOCAL else 2650)
    hashes = check_assets()
    registration = OUT / "run.json"
    if not registration.exists():
        registration.write_text(
            json.dumps(
                dict(
                    commit=COMMIT if not LOCAL else "local",
                    start=datetime.now(timezone.utc).isoformat(),
                    sha256=hashes,
                ),
                indent=2,
            )
            + "\n"
        )
    assert json.loads(registration.read_text())["sha256"] == hashes
    journal = OUT / "completed.jsonl"
    done = [json.loads(x) for x in journal.read_text().splitlines()] if journal.exists() else []
    agent = Agent(app.store, RulesController(), app.classifier)
    counts = Counter()
    try:
        with journal.open("a") as stream:
            for i, (dataset, n, photo, path, source, pixels) in enumerate(records):
                assert digest(path) == source
                if i < len(done):
                    past = done[i]
                    case_id = past["case"]
                    assert digest(app.store.directory(case_id) / "case.json") == past["digest"]
                else:
                    c = app.store.create(path.read_bytes())
                    assert c["photos"][0]["sha256"] == pixels
                    agent.run(c)
                    case_id = c["id"]
                case = app.store.load(case_id)
                assert len(case["photos"]) == 1 and case["photos"][0]["sha256"] == pixels
                events = case["events"]
                assert all(e["kind"] == "tool" and e["status"] == "ok" for e in events)
                assert case["status"] in ("complete", "awaiting_photo")
                view = app.present_case(case)
                result = view["assessment"]
                if not LOCAL:
                    assert [e["tool"] for e in events][:2] == ["inspect_image", "classify_breed"]
                    assert len(result["candidates"]) == 5 and "visual match" in result["title"].lower()
                    names = [c["display_label"] for c in result["candidates"]]
                    doc = app.export_report(case_id).body.decode()
                    assert f"## {result['title']}\n" in doc
                    assert all(f"- {name}:" in doc for name in names)
                else:
                    names = result["possible_matches"]
                    assert len(names) in (0, 3)
                counts[(dataset, len(names), case["status"])] += 1
                entry = dict(
                    dataset=dataset,
                    n=n,
                    photo=photo,
                    case=case_id,
                    digest=digest(app.store.directory(case_id) / "case.json"),
                    names=len(names),
                )
                if i >= len(done):
                    print(json.dumps(entry), file=stream, flush=True)
                else:
                    assert past == entry
                if n in (1, int(dataset)) or n % 200 == 0:
                    print(dataset, n, flush=True)
    finally:
        app.classifier.close()
    assert check_assets() == hashes
    print(counts, flush=True)


if __name__ == "__main__":
    run()
