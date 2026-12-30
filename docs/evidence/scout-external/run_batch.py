"""Offline public photo run. Read a fixed draw and keep all public case outputs local."""

from pathlib import Path
import csv
import sys
import hashlib
import json
import time
import os

evidence = Path(__file__).resolve().parent
ROOT = evidence.parents[2]
D = ROOT / "data/recognition-assessment/scout-external"
sys.path.insert(0, str(ROOT))
os.environ["BREEDFRAME_DATA"] = str(D / "cases")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run():
    from breedframe.agent import Agent
    from breedframe.store import Store
    from breedframe.classifier import Classifier
    from breedframe.policies import RulesController
    from breedframe.subjects import HELPER, SOURCE

    reg = json.loads((evidence / "registration.json").read_text())
    for k, v in reg["sha256"].items():
        assert sha(ROOT / k) == v, k
    assert sha(HELPER) == reg["detector_sha256"] and HELPER.stat().st_mtime_ns > SOURCE.stat().st_mtime_ns
    with (evidence / "inputs.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1332
    store = Store(D / "cases")
    assert store.root == D / "cases"
    worker = Classifier()
    agent = Agent(store, RulesController(), worker)
    path = D / "completed.jsonl"
    done = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    assert [r["photo"] for r in done] == [r["photo"] for r in rows[: len(done)]]
    for line in done:
        assert sha(store.directory(line["case"]) / "case.json") == line["record"]
    start = time.monotonic()
    try:
        with path.open("a") as stream:
            for i, r in enumerate(rows[len(done) :], len(done) + 1):
                source = D / "photos" / (r["photo"] + ".jpg")
                assert sha(source) == r["source_sha256"]
                case = store.create(source.read_bytes())
                assert case["photos"][0]["sha256"] == r["pixels_sha256"]
                agent.run(case)
                check = store.load(case["id"])
                raw = check["events"]
                errors = [e["output"] for e in raw if e["status"] != "ok"]
                inspection = raw[0]["output"]
                if (
                    errors
                    or check["status"] not in ("complete", "awaiting_photo")
                    or inspection.get("detection", {}).get("status") == "unavailable"
                ):
                    print(
                        "Error", i, errors, check.get("stop_reason"), inspection.get("detection"), flush=True
                    )
                    raise RuntimeError("Stop on unresolved environment failures")
                row = dict(
                    n=i,
                    photo=r["photo"],
                    case=case["id"],
                    record=sha(store.directory(case["id"]) / "case.json"),
                )
                print(json.dumps(row), file=stream, flush=True)
                if i in [1, 10, 1332] or i % 50 == 0:
                    print(i, "of 1332 in", round(time.monotonic() - start, 1), "s", flush=True)
    finally:
        proc = worker.process
        worker.close()
        print("Worker exit", proc.exitcode if proc else None, flush=True)


if __name__ == "__main__":
    run()
