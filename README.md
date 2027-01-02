# BreedFrame

**BreedFrame explores computer vision with local models.** Use a dog photo to see how object detection, image quality checks and breed classification work together. Inspect the evidence at each step and see how a different view changes the result.

[![CI](https://github.com/lilabrooks/breedframe/actions/workflows/ci.yml/badge.svg?branch=main&event=push)](https://github.com/lilabrooks/breedframe/actions/workflows/ci.yml?query=branch%3Amain)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](.python-version)
[![macOS on Apple Silicon](https://img.shields.io/badge/macOS-Apple_Silicon-555555?logo=apple&logoColor=white)](docs/setup.md)
[![MIT license](https://img.shields.io/badge/License-MIT-3B7A57)](LICENSE)

**Running Scout requires an Apple Silicon Mac with macOS 14 or later.** [Try a demo photo or one of your own](#run-it). Scout can show three possible visual matches, ask for a better view or do both. Photos and case history stay on your Mac.

**Without a Mac**, you can [walk through Scout’s screens](docs/screenshots/README.md), [explore the results](#measured-results) or [reproduce the comparison](docs/development.md#reproduce-the-scout-comparison) with Python 3.11 using the included records. On Ubuntu, you can also [run the tests](#verify-and-develop) without installing Scout.

**What improved?** The earlier classifier always ranked breeds, even for a cat. Scout now checks for one visible dog, enough facial detail and support from two breed classifiers. In a replay of public photos, these checks prevented 1,333 of the 1,379 unwanted lists the earlier app showed.

**What still needs work?** On clear photos where both versions showed names, the new ranking gained two correct top-three matches. Scout also withheld 465 previously correct lists. [Recovering more of those matches](https://github.com/lilabrooks/breedframe/issues/58) starts with photos that passed inspection but failed the breed checks. [See the results](#measured-results).

![Scout suggests Beagle, Walker hound and English foxhound for the whole photo while the selection tool is open.](docs/screenshots/scout-matches.png)

## Table of contents

- [Run it](#run-it)
- [Investigate a photo with Scout](#investigate-a-photo-with-scout)
- [Measured results](#measured-results)
- [Architecture](#architecture)
- [Accuracy, models and data](#accuracy-models-and-data)
- [Verify and develop](#verify-and-develop)

## Run it

Use an **Apple Silicon Mac with macOS 14 or later**, the Xcode Command Line Tools, Python 3.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/). First-time setup needs internet access and several GB of free space. BreedFrame was tested on an M4 MacBook Air with 16 GB of memory.

Before ranking breeds, Scout checks for one dog and visible facial features using [a Swift helper](scripts/detect_dogs.swift) that requires Apple Vision on macOS. Setup can finish even if the detector fails to compile. If you see **Dog detection unavailable**, [check the detector setup](docs/setup.md#when-scout-is-unavailable) before trying a photo.

From the repository root, run setup once and wait for **Setup complete**. Rerun setup if you installed BreedFrame before the new vision checks.

```sh
sh scripts/setup.sh
```

Start the app with this command for each session.

```sh
sh scripts/start.sh
```

Keep the terminal open. Go to [BreedFrame on localhost](http://127.0.0.1:8765), wait for **LOCAL MODELS READY**, then choose **Try a demo photo → Full-resolution photo** to investigate the built-in Beagle. Press Ctrl-C in the terminal to stop the app.

[Setup and troubleshooting](docs/setup.md) covers model downloads, port conflicts, upgrades and the optional Qwen3.5 controller. If you set `UV_PROJECT_ENVIRONMENT` for testing, unset it before setup.

## Investigate a photo with Scout

1. **Choose one dog.** Upload a JPEG, PNG or WebP up to 12 MiB and 20 megapixels. Keep the eyes and muzzle visible and other dogs completely out of frame.
2. **Follow Scout’s activity.** Expand **Inspect input & result** to see which tool ran, what it measured and how long it took.
3. **Read the assessment.** A clear photo can still produce **No reliable breed match** if the models disagree or lack enough evidence. Try another angle. Each case accepts up to three photos of the same dog.
4. **Check the framing.** When Scout sees two dogs, **Photo not suitable** offers a retake or **Select one dog**. The selected region goes through the checks again.

![Scout withholds breed names on a photo of two basset hounds and offers to select one dog or try another photo.](docs/screenshots/scout-retake.png)

**Clear all** resets the workspace and keeps your history. **Clear saved cases** permanently deletes the cases, photos and reports in the browser’s local store after confirmation.

[Using Scout](docs/usage.md) · [Scout’s activity](docs/screenshots/scout-workspace.png) · [Mobile view](docs/screenshots/scout-mobile.png) · [Screenshot credits](docs/screenshots/README.md)

## Measured results

We compared Scout with the previous app at [commit `691a265`](https://github.com/lilabrooks/breedframe/commit/691a2658fabc80547c7e6db5acbd7116246b2b8c) on **2,650 public photos**. Neither version issued a formal single-breed report. The previous app still displayed five ranked candidates. We counted a list as correct only if the reference breed appeared among the first three visible names.

| First photo in each case | Previous | Current |
|---|---:|---:|
| Clear, supported photos with a correct list | 1,065 / 1,124 | **602 / 1,124** |
| Clear, supported photos with a wrong list | 59 | **4** |
| Clear, supported photos with no list | 0 | **518** |
| Correct lists where both versions showed names | 600 / 606 | **602 / 606** |
| Unwanted lists on unsuitable photos or unsupported breeds | 1,379 / 1,379 | **46 / 1,379** |

The reference breed appeared in **99.3% of the lists Scout showed on clear photos**. Only **53.6% of all clear, supported photos** received a correct list, down from 94.8%. Scout withheld more answers and gained two correct matches on the 606 clear photos where both versions showed names.

Of the 46 unwanted lists, 34 appeared on photos with a limited view of the dog, nine on groups, two on unsupported breeds and one on a photo where the reviewer could not confirm a dog.

The table excludes 96 cropped single-dog controls without clarity or breed ratings and the original 51 examples scored separately. Both versions used a deterministic controller for this replay. These results describe the fixed sample, including photos used during development. They do not measure live Qwen decisions or predict everyday accuracy.

[Full comparison](docs/remote-comparison.md) · [All paired results](docs/evidence/remote-comparison/paired.csv) · [Results by breed](docs/evidence/remote-comparison/breeds.csv)

### What remains

Breed uncertainty accounts for 230 of the 465 lost matches. The [first priority](https://github.com/lilabrooks/breedframe/issues/59) is to recover correct suggestions while continuing to suppress guesses on unclear pictures, unsupported breeds and non-dogs. The next checks cover [face visibility and lighting](https://github.com/lilabrooks/breedframe/issues/60), [small or missed dogs](https://github.com/lilabrooks/breedframe/issues/61) and [overlapping dogs or fragments at the frame edge](https://github.com/lilabrooks/breedframe/issues/57).

## Architecture

The browser talks to FastAPI on `127.0.0.1:8765`. [Scout’s agent loop](breedframe/agent.py) sends text descriptions of the evidence and allowed actions to Qwen3 through Ollama on `127.0.0.1:11434`. A Swift helper runs Apple Vision. A persistent Python worker runs the four vision models locally with PyTorch and Transformers.

<a href="docs/diagrams/breedframe-architecture.svg">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/diagrams/breedframe-architecture-mobile.svg">
    <img src="docs/diagrams/breedframe-architecture.svg" alt="The browser sends photos to the local app. Scout coordinates Ollama, Apple Vision, the vision worker and the local case store.">
  </picture>
</a>

### What does the agent do?

Qwen3 chooses among permitted actions, including asking for another view. The app requires inspection first and a classification attempt on each usable photo. [Evidence rules](breedframe/evidence.py) control which names can appear. Each photo has a budget of six attempts and 240 seconds. A selected region shares its parent photo’s vote.

### AI/ML stack

| Step | What happens |
|---|---|
| Inspect | Pillow applies image orientation and drops metadata. NumPy measures brightness and detail. [Apple Vision](scripts/detect_dogs.swift) locates dogs and facial features. A [detection retry](docs/recovered-matches.md) can help when either is missing. |
| Rank | A Vision Transformer (ViT) compares 120 breed classes. [ResNet-50](breedframe/suggestions.py) ranks possible matches on the same photo or selection. |
| Screen | [SigLIP 2](docs/photo-screen.md) checks for unsupported lookalikes and possible obstructions. [RT-DETRv2](docs/second-dogs.md) looks for an additional dog. These checks can withhold the list without reordering it. |
| Present | Scout can show three tentative suggestions even when the recorded outcome is inconclusive. Naming a single leading breed requires stronger evidence and a completed assessment. |

<a href="docs/diagrams/breedframe-inference.svg">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/diagrams/breedframe-inference-mobile.svg">
    <img src="docs/diagrams/breedframe-inference.svg" alt="The inference path from image quality and subject checks through breed ranking, screening and the decision to show or withhold names.">
  </picture>
</a>

[Editable diagrams](docs/diagrams/breedframe-architecture.drawio) · [Diagram notes](docs/diagrams/README.md) · [Local inference decision](docs/adr/001-local-inference.md) · [Breed suggestion decision](docs/adr/002-guarded-breed-suggestions.md)

## Accuracy, models and data

The suggestions describe visual resemblance. They cannot establish breed identity or ancestry. The models can mistake an unfamiliar breed for a similar dog in their training data. Scores are uncalibrated. The ViT has [seven incomplete labels](docs/evidence/model-verification.json).

<details>
<summary>Model versions and photo credits</summary>

- **Controller.** [Ollama 0.40.26](scripts/install_ollama.sh) serves [Qwen3 4B Q4_K_M](https://ollama.com/library/qwen3:4b) under Apache 2.0. BreedFrame checks the [pinned digest](breedframe/config.py) at startup and before each decision.
- **Breed classifiers.** Setup downloads [wesleyacheng’s ViT](https://huggingface.co/wesleyacheng/dog-breeds-multiclass-image-classification-with-vit/tree/160ee8611d7974c550bbaaa108378fbe8be9ef9c) (MIT) and [Microsoft ResNet-50](https://huggingface.co/microsoft/resnet-50/tree/34c2154c194f829b11125337b98c8f5f9965ff19) (Apache 2.0).
- **Additional checks.** [Google SigLIP 2 Base](https://huggingface.co/google/siglip2-base-patch16-224/tree/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2) and [PekingU RT-DETRv2 R50](https://huggingface.co/PekingU/rtdetr_v2_r50vd/tree/282494075698cab9faa1096ae26856890030c817) use Apache 2.0. The [lookalike coefficients](breedframe/lookalikes.npy) use CC BY-SA 4.0.
- **Photos.** The Beagle demo and Pug evaluation image are by sannse (CC BY-SA 3.0). Golden Retriever Carlos is by Dirk Vorderstraße (CC BY 2.0). The 48 × 32 derivatives retain their source licenses. See the [photo manifest](docs/evidence/image-provenance.json) and [screenshot credits](docs/screenshots/README.md).

</details>

Setup downloads the models. The startup script restricts outbound traffic to loopback for the app and the Ollama process it launches. An existing Ollama server keeps its own network policy. Browser cases are stored unencrypted in `data/cases/` by default. Keep the app on localhost for a single user.

## Verify and develop

With Python 3.11, uv and Node.js installed, run the same command as the [Repository checks job](.github/workflows/ci.yml).

```sh
make check
```

This syncs the [locked dependencies](uv.lock), then runs Ruff, pytest, JavaScript syntax checks and Node tests. The Ubuntu job uses Node.js 26 and generated test weights. A separate [CodeQL workflow](.github/workflows/codeql.yml) compiles the Swift detector on macOS for static analysis. Neither job runs Apple Vision on photos.

[Development and reproducibility](docs/development.md) covers [processor verification](tests/fixtures/vit/README.md), integration checks, storage and runtime limits.

With setup complete and Ollama running, try the [CLI](scripts/run_case.py) in a separate terminal.

```sh
PYTHONPATH=. .venv/bin/python scripts/run_case.py data/demo/beagle.jpg
```

The CLI prints the case as JSON and saves it separately from browser cases. Use `--resume CASE_ID` with another photo to continue.

### Earlier experiments

The [original findings](docs/findings.md) record the September 2026 closeout and [earlier controller comparisons](docs/evidence-comparison.md). Subsequent work tested [ResNet-50 suggestions](docs/resnet-suggestions.md), [photo suitability](docs/photo-suitability.md), [detection retries](docs/recovered-matches.md), [unsupported breeds and dark faces](docs/photo-screen.md) and [partially visible second dogs](docs/second-dogs.md). The [specification](docs/spec.md) describes the current behavior.

[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Security policy](SECURITY.md)
