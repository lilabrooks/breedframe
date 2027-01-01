# Set up the local models

**Scout requires an Apple Silicon Mac running macOS 14 or later.** The bundled setup checks for Apple Silicon, the launcher uses the macOS sandbox and the detector uses Apple Vision. Running the classifier on a CPU still leaves Scout dependent on Apple Vision for dog and pose checks.

Without a supported Mac, skip setup. You can [reproduce the published comparison with Python 3.11](development.md#reproduce-the-scout-comparison) or [run the repository checks on Ubuntu](development.md#checks).

Scout uses Qwen3 4B to choose actions, a 120-class Vision Transformer for evidence and ResNet-50 for tentative breed suggestions. SigLIP 2 screens for unsupported lookalikes and visibility issues. RT-DETRv2 looks for an additional dog. Setup installs all five models locally. Only the small lookalike coefficient file ships with the code.

## First run

Install Python 3.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/). The prototype was exercised on an M4 MacBook Air with 16 GB memory. Allow several GB of free disk space and an internet connection for setup.

Local dog and pose checks require the Xcode Command Line Tools (`xcode-select --install`). Setup and startup [build the Swift helper](../scripts/build_detector.sh) when its executable is missing or out of date. Scout uses Apple Vision to locate the dog and check its pose. RT-DETRv2 checks for additional dogs later and cannot replace Apple Vision. If your installation predates RT-DETRv2, rerun setup before restarting.

From the repository root, run:

```sh
sh scripts/setup.sh
```

Wait for **Setup complete** before continuing. Setup installs locked Python dependencies, the pinned Ollama 0.40.26 runtime, `qwen3:4b` (Q4_K_M, about 2.5 GB), the pinned ViT checkpoint (about 344 MB), ResNet-50 (about 102 MB), SigLIP 2 and its tokenizer (about 1.54 GB), RT-DETRv2 (about 172 MB), and the attributed demo/evaluation photos. It verifies the controller's reviewed digest, classifier label configuration, the ViT processor against the committed test fixture and the ResNet, SigLIP 2, RT-DETRv2 and lookalike files against their reviewed hashes.

Setup selects Python **3.11** from [`.python-version`](../.python-version) and installs into **`.venv/`**. Startup, demo, evaluation and Python helper commands use that environment explicitly. If you previously set `UV_PROJECT_ENVIRONMENT` for checks, run `unset UV_PROJECT_ENVIRONMENT` before setup; setup rejects a different environment path before downloading anything. A successful custom-environment test run does not install the app's dependencies into `.venv/`.

| Local path | Contents |
|---|---|
| `.runtime/detect-dogs` | Swift helper for Apple Vision dog and pose checks |
| `.runtime/ollama/` | Bundled Ollama runtime |
| `models/ollama/` | Project-local Qwen3 weights |
| `models/vit/` | `model.safetensors`, `config.json`, and `preprocessor_config.json` for the ViT |
| `models/resnet50-candidate/` | Pinned ResNet-50 weights, class map and processor. Setup reuses the existing model directory. |
| `models/rtdetr-v2/` | Pinned RT-DETRv2 R50 checkpoint and processor for finding a second dog. |
| `models/siglip2-base/` | Pinned SigLIP 2 weights, processor and tokenizer. |
| `breedframe/lookalikes.npy` | Local linear screening coefficients, 77 KB. [Training and verification](photo-screen.md). |
| `.venv/` | Locked Python environment |

Then start the app:

```sh
sh scripts/start.sh
```

Keep that terminal running. Open [BreedFrame](http://127.0.0.1:8765) and wait for **LOCAL MODELS READY**. Choose your own photo or an explicit demo to start Scout. The worker loads ViT on the first classification and ResNet-50 on the first suitable subject. SigLIP 2 and RT-DETRv2 load when a dog wins the native ResNet ranking at 0.90 or above. The first such check also encodes a fixed set of prompts and can take several seconds.

## Upgrading an existing installation

Stop BreedFrame and its Ollama server before upgrading. If you exported `BREEDFRAME_CONTROLLER`, run `unset BREEDFRAME_CONTROLLER` so setup verifies the default model. Run `sh scripts/setup.sh` to refresh the bundled runtime and default assets. To update only the Apple Silicon runtime, use `sh scripts/install_ollama.sh`. It skips a matching executable and verifies the release archive and new executable before replacing the runtime directory.

The default `qwen3:4b` digest is unchanged. If you use the optional `qwen3.5:4b` controller, download its new Apple Silicon MLX build (about 4 GB) separately after the runtime upgrade:

```sh
sh scripts/download_controller.sh qwen3.5:4b
BREEDFRAME_CONTROLLER=qwen3.5:4b sh scripts/start.sh
```

BreedFrame checks the exact digest reported by Ollama before each decision. The previous Qwen3.5 package and the alternative llama.cpp build have different digests. Neither is accepted for this pin. Omit `BREEDFRAME_CONTROLLER` to use the default.

## Later sessions

Run `sh scripts/start.sh` from the repository root. Startup verifies the configured controller and classifier configuration; it does not download missing weights. If startup fails, the website may not open. Follow the terminal error and rerun setup when assets are missing.

Ctrl-C stops processes launched by the startup script. Saved cases remain in `data/cases/`. Newly launched Ollama and the app run under the macOS offline policy; a pre-existing Ollama process keeps its own policy. [Storage and offline verification](development.md).

## When Scout is unavailable

If the app is reachable but its models are unavailable, a setup panel identifies the affected component. Upload, demo, retry, region analysis, and direct classification stay disabled. Existing saved cases and reports remain accessible while the app itself is reachable. The page rechecks every 10 seconds, on window focus, and before a new inference request. **Check again** retries immediately.

**LOCAL MODELS READY** refers to the controller, ViT, ResNet-50, SigLIP 2, RT-DETRv2 and the lookalike coefficients. Scout checks the Apple Vision helper separately during photo inspection. If it cannot run, Scout withholds breed names for that view. Saved cases keep their original inspections.

| Message or symptom | What to do |
|---|---|
| **Dog detection unavailable** in the terminal or **The local dog detector was unavailable** in Scout | Check for compiler errors. Verify `xcrun swiftc --version` and install missing tools with `xcode-select --install`. Restart with `sh scripts/start.sh` to retry the build, then start a new case with the full-resolution demo. |
| Ollama is not running or reachable | Keep the startup terminal open. If it exited, run `sh scripts/start.sh` and inspect any terminal error. |
| Ollama is using a different model directory | Stop the other server on port 11434 from its own terminal. Restart BreedFrame with `sh scripts/start.sh` to use the project-local store. |
| Default `qwen3:4b` is missing or its digest changed | Stop BreedFrame and follow the default controller repair steps below. |
| Optional `qwen3.5:4b` is missing or its digest changed | Setup downloads only the default controller. Follow the [upgrade steps](#upgrading-an-existing-installation) to download the MLX build separately and restart with `BREEDFRAME_CONTROLLER=qwen3.5:4b`. If the digest still differs, keep the pin intact and use the default controller until the new package is reviewed. |
| Vision files missing, incomplete, or unreadable | Rerun `sh scripts/setup.sh` online and let it finish. Check `models/vit/`, `models/resnet50-candidate/`, `models/siglip2-base/` and `models/rtdetr-v2/`. Restore `breedframe/lookalikes.npy` from the matching source release if it is missing or changed. Preserve the terminal error if setup still fails. |
| Scout can’t reach the local app | Restart with `sh scripts/start.sh`, reopen the local page, then choose **Check again**. Cases remain on disk, but browsing them requires the app server. |
| Setup download fails | Restore internet access and check available disk space, then rerun setup. Readiness checks never pull models themselves. |
| Processor fixture drift | Keep the reported field names. Check that the pinned model revision and repository fixture belong to the same checkout; follow the [fixture review procedure](../tests/fixtures/vit/README.md) before changing either. |

To repair the default controller after installing the bundled runtime, stop BreedFrame and run these commands from the repository root.

```sh
unset BREEDFRAME_CONTROLLER
sh scripts/download_controller.sh qwen3:4b
sh scripts/start.sh
```

The download helper uses a temporary server on port 11435 and the project's `models/ollama/` directory. It checks the reviewed digest and stops its own server afterward. Stop an existing BreedFrame app before starting another instance. Downloading into a separate system Ollama store does not set up this repository.

The website's readiness check verifies the available Ollama model identity, nonempty required ViT files, basic ViT configuration and the pinned ResNet-50, SigLIP 2, RT-DETRv2 and lookalike file hashes. It does **not** load the full checkpoint or run a test inference: a damaged weights file, insufficient memory, or a later runtime failure can still stop an investigation. Recorded failures and completed evidence remain in the case. [Model identities and limitations](../README.md#accuracy-models-and-data).

The default remains `qwen3:4b`; selecting the separately reviewed Qwen3.5 candidate is an [explicit development operation](development.md#explicit-local-controller-selection).
