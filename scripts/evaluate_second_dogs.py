"""Measure the spatial check on all new public photos, even when Scout withheld a list earlier."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

from verify_second_dogs import HERE, ROOT, digest, rows, save_csv


def run(run_directory):
    import torch
    from PIL import Image
    from breedframe.dog_count import DogCounter
    from breedframe.screening import PhotoScreen
    from breedframe.suggestions import RESNET_DIR, verify_resnet

    os.environ["HF_HUB_OFFLINE"] = "1"
    for key, expected in json.loads((HERE / "registration.json").read_text())["sha256"].items():
        assert digest(ROOT / key) == expected
    inputs = rows(HERE / "inputs.csv")
    actual = rows(run_directory / "results.csv")
    records = [json.loads(line) for line in (run_directory / "completed.jsonl").read_text().splitlines()]
    assert len(inputs) == len(actual) == len(records) == 723
    torch.set_num_threads(4)
    verify_resnet()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    labels = json.loads((RESNET_DIR / "config.json").read_text())["id2label"]
    counter = DogCounter(device)
    screen = PhotoScreen({int(k): v for k, v in labels.items()}, device)
    results = []
    for n, (src, result, rec) in enumerate(zip(inputs, actual, records, strict=True), 1):
        assert n == rec["n"] and src["photo"] == result["photo"]
        folder = run_directory / "cases" / rec["case"]
        assert digest(folder / "case.json") == rec["digest"]
        case = json.loads((folder / "case.json").read_text())
        boxes = case["events"][0]["output"]["detection"].get("boxes", [])
        anchor = boxes[0] if len(boxes) == 1 else None
        with Image.open(folder / "photo-1.png") as image:
            rgb = image.convert("RGB")
            assert hashlib.sha256(rgb.tobytes() + str(rgb.size).encode()).hexdigest() == src["pixels_sha256"]
            check = counter.check(rgb, anchor, screen.real_dog)
        outcome = "yes" if check["multiple"] else "no"
        if result["multiple"]:
            assert result["multiple"] == outcome, n
        results.append(
            dict(
                n=n,
                photo=src["photo"],
                cohort=src["cohort"],
                apple_boxes=len(boxes),
                app_checked=bool(result["multiple"]),
                multiple=outcome,
                device=check["device"],
                fallback=check["fallback"],
            )
        )
        if n % 100 == 0:
            print(n, "of", len(inputs), flush=True)
    save_csv(run_directory / "all-inputs.csv", results)
    print(Counter((x["cohort"], x["multiple"]) for x in results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    run(parser.parse_args().run_directory)
