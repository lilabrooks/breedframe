"""Build a local lookalike veto using only Oxford-IIIT Pet trainval dog photos.

The test manifests are read solely to exclude duplicate images before fitting.
Run offline with the pinned Google checkpoint. See docs/photo-screen.md.
"""

import argparse
import csv
from hashlib import file_digest, sha256
import io
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from breedframe.screening import SCREEN_DIR, verify_screen  # noqa: E402

# Four breeds are absent. Two more lack a complete label in both classifiers.
OUTSIDE = (
    "american_bulldog",
    "american_pit_bull_terrier",
    "havanese",
    "shiba_inu",
    "german_shorthaired",
    "wheaten_terrier",
)
ARCHIVES = {
    "annotations.tar.gz": "52425fb6de5c424942b7626b428656fcbd798db970a937df61750c0f1d358e91",
    "images.tar.gz": "67195c5e1c01f1ab5f9b6a5d22b8c27a580d896ece458917e61d459337fa318d",
}


def fingerprints(raw):
    with Image.open(io.BytesIO(raw)) as src:
        image = ImageOps.exif_transpose(src).convert("RGB")
    pixels = sha256(image.tobytes() + str(image.size).encode()).hexdigest()
    small = np.asarray(image.convert("L").resize((13, 12)))
    bits = int.from_bytes(np.packbits(small[:, :-1] > small[:, 1:]).tobytes(), "big")
    return image, pixels, bits


def excluded():
    hashes, ids = {}, set()
    for name, count in (("public-followup", 544), ("scout-external", 1332)):
        with (ROOT / "docs/evidence" / name / "inputs.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == count
        directory = ROOT / "data/recognition-assessment" / name / "photos"
        for row in rows:
            ids.add(row["photo"])
            image, key, bits = fingerprints((directory / (row["photo"] + ".jpg")).read_bytes())
            image.close()
            assert key == row["pixels_sha256"]
            hashes[key] = bits
    assert len(hashes) == 1876
    return hashes, ids


def examples(folder):
    for name, digest in ARCHIVES.items():
        with (folder / name).open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected input archive {name}")
    hashes, ids = excluded()
    with tarfile.open(folder / "annotations.tar.gz") as archive:
        split = [line.decode().split() for line in archive.extractfile("annotations/trainval.txt")]
    needed = {f"images/{stem}.jpg": stem for stem, _, species, _ in split if species == "2"}
    assert all("pet-" + name not in ids for name in needed.values())
    with tarfile.open(folder / "images.tar.gz", "r|gz") as archive:
        for member in archive:
            if member.name not in needed:
                continue
            assert member.isfile() and member.size < 12 * 1024 * 1024
            stem = needed.pop(member.name)
            image, key, bits = fingerprints(archive.extractfile(member).read())
            if key in hashes or any((bits ^ old).bit_count() <= 12 for old in hashes.values()):
                print("Excluded similar image", stem, flush=True)
                continue
            hashes[key] = bits
            yield stem, key, image
    assert not needed


def encode(folder):
    import torch
    from transformers import AutoImageProcessor, AutoModel

    verify_screen()
    torch.set_num_threads(4)
    proc = AutoImageProcessor.from_pretrained(SCREEN_DIR, local_files_only=True, backend="pil")
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    encoder = (
        AutoModel.from_pretrained(SCREEN_DIR, local_files_only=True, use_safetensors=True)
        .vision_model.eval()
        .to(device)
    )
    names, keys, vectors, batch = [], [], [], []

    def flush():
        pixels = proc(images=batch, return_tensors="pt").pixel_values
        features = encoder(pixel_values=pixels.to(device)).pooler_output.cpu()
        vectors.append(torch.nn.functional.normalize(features, dim=1).numpy())
        batch.clear()

    with torch.inference_mode():
        for stem, key, image in examples(folder):
            names.append(stem)
            keys.append(key)
            batch.append(image)
            if len(batch) == 16:
                flush()
                if len(names) % 320 == 0:
                    print(len(names), "images encoded", flush=True)
        if batch:
            flush()
    np.savez(folder / "vectors.npz", names=names, hashes=keys, features=np.concatenate(vectors))
    print(len(names), "public training and validation images", device, flush=True)


def fit(features, targets):
    # Ridge regression to one-hot class targets, with unpenalized intercept.
    x = features - features.mean(axis=0)
    weights = np.linalg.solve(x.T @ x + 0.1 * np.eye(x.shape[1]), x.T @ targets)
    return np.vstack((weights, targets.mean(axis=0) - features.mean(axis=0) @ weights)).astype("<f4")


def train(folder):
    data = np.load(folder / "vectors.npz", allow_pickle=False)
    names = data["names"].tolist()
    breeds = [name.rsplit("_", 1)[0] for name in names]
    vocab = [*OUTSIDE, *sorted(set(breeds) - set(OUTSIDE))]
    assert len(vocab) == 25 and set(vocab) == set(breeds)
    x = data["features"].astype(np.float64)
    y = np.array([vocab.index(b) for b in breeds])
    train = np.array([int(sha256(("scout-v1/" + n).encode()).hexdigest(), 16) % 5 != 0 for n in names])
    assert x.shape == (len(names), 768) and np.isfinite(x).all()
    weights = fit(x[train], np.eye(len(vocab))[y[train]])
    np.save(folder / "lookalikes.npy", weights, allow_pickle=False)
    with (folder / "split.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "pixels_sha256", "split"])
        for n, key, in_fit in zip(names, data["hashes"], train, strict=True):
            writer.writerow([n, key, "fit" if in_fit else "validation"])
    validation = np.c_[x[~train], np.ones(sum(~train))] @ weights
    print("fit", sum(train), "validate", sum(~train), "vocabulary", vocab)
    print("top-1", np.sum(validation.argmax(axis=1) == y[~train]))
    for group in range(len(OUTSIDE) + 1):
        keep = np.minimum(y[~train], len(OUTSIDE)) == group
        scores = validation[keep]
        best = scores[:, : len(OUTSIDE)].max(axis=1)
        print(
            vocab[group] if group < len(OUTSIDE) else "other",
            len(scores),
            "outside winner",
            sum(scores.argmax(axis=1) < len(OUTSIDE)),
            "outside strength",
            np.round(np.quantile(best, [0, 0.1, 0.5, 0.9, 1]), 3),
        )
    print(sha256((folder / "lookalikes.npy").read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    encode(args.directory)
    train(args.directory)
