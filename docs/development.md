# Development and reproducibility

See [ADR 002](adr/002-guarded-breed-suggestions.md) for the current design and its trade-offs. The [architecture diagrams](diagrams/README.md) trace the agent loop and the decision to show or withhold a list.

## Layout

| Path | Responsibility |
|---|---|
| `breedframe/controller.py` | Frozen prompt, compact observation context, legal action schema and loopback Ollama call |
| `breedframe/evidence.py` | Deterministic multi-photo comparison and report eligibility |
| `breedframe/presentation.py` | Current-photo visual-match summary shared by the API and readable export |
| `breedframe/policies.py` | Shared legal actions and deterministic evaluation controller |
| `breedframe/agent.py` | Budget, validation, execution, terminal states, evidence-grounded report |
| `breedframe/classifier.py` | Persistent PyTorch worker with a shared deadline and separate vision processors |
| `breedframe/dog_count.py` | RT-DETRv2, duplicate boxes and [second dog check](second-dogs.md) |
| `breedframe/screening.py` | SigLIP 2, visual coverage and visibility vetoes |
| `breedframe/suggestions.py` | Pinned ResNet-50 assets, dog labels and native ranks |
| `breedframe/images.py` | Safe decoding, metadata removal and pixel diagnostics |
| `breedframe/subjects.py`, `scripts/detect_dogs.swift` | Local dog and pose checks required for new suggestions, including one possible retry |
| `breedframe/store.py` | Generated IDs, private files, atomic JSON writes and restart recovery |
| `breedframe/app.py` | Loopback FastAPI, one active operation, upload and case endpoints |
| `breedframe/static/` | Scout workspace, live step display, recorded timeline, assessments and saved-case controls |
| `scripts/` | Explicit online setup, offline startup, demo, evaluation and probes |
| `tests/` | Deterministic orchestration and HTTP-boundary tests |

## Checks

`make check` first synchronizes the project environment with `uv sync --locked --python 3.11`, then runs Ruff, pytest, JavaScript syntax checks and the Node agent-flow state tests. It fails if the manifest and lock disagree. Setup, the Makefile and CI read the intended minor version from [`.python-version`](../.python-version). Each uv check command passes that selection explicitly, including when `UV_PYTHON` requests another version. Node.js 26 supplies the JavaScript checks in CI.

Python 3.11 is the exercised setup, runtime and CI default. The package metadata permits `>=3.11,<3.14` for dependency resolution; this range does not claim full application validation on 3.12 or 3.13. CI exercises CPU software paths on Ubuntu; the full local setup and MPS integration are exercised on Apple Silicon macOS. Python patch releases may differ between installations.

`UV_PROJECT_ENVIRONMENT` applies to `make check` only. For example:

```sh
UV_PROJECT_ENVIRONMENT=/tmp/breedframe-check-env make check
/tmp/breedframe-check-env/bin/python -c 'import sys; print(sys.executable, sys.version)'
```

Setup rejects a custom path; startup, `make demo`, `make evaluate` and documented Python helpers explicitly use `.venv/`. Unset the override and run setup before launching. Passing checks in a custom environment establishes the packages in that environment only. Setup may download dependencies and models; subsequent application runtime keeps the existing offline boundary. A fresh `make check` may download Python packages, but its tests require no model downloads.

The required classifier tests load the [reviewed ViT processor configuration](../tests/fixtures/vit/README.md) and check image normalization. They generate tiny, untrained ViT weights with a seed in a saved/restored CPU RNG context. A controlled output head ranks ordinary and truncated class IDs so the production worker's `unresolved_label` flags are deterministic. Repeated inference and invalid-class-count rejection remain covered. These tests require the real Transformers, torch and torchvision packages, run without downloaded model weights, and never skip when trained assets are absent. Orchestration and HTTP tests use fakes.

After downloading the pinned classifier, setup runs `.venv/bin/python scripts/check_processor.py`. The comparison checks all JSON fields against the fixture, ignores formatting, and reports changed settings. Required tests deliberately change resize, rescale, normalization and processor settings to prove drift is rejected. The comparison is also available as a standalone command after setup.

Generated weights verify software compatibility. They provide no evidence about breed accuracy or compatibility with the trained checkpoint. After classifier or dependency changes, also run the installed classifier on the demo photograph with the synchronized environment; `make demo` covers the wider local integration when Ollama and the reviewed model assets are available. Keep those smoke checks separate from the closed model experiments and their saved measurements.

## Reproduce the Scout comparison

To recompute the published counts from the redacted records, run these commands from the repository root with Python 3.11. They rewrite the derived CSV tables in place. Neither command needs the model files, personal photos or a network connection.

```sh
python3 docs/evidence/scout-pairs/audit.py
python3 docs/evidence/remote-comparison/summarize.py
```

The first command checks the frozen registrations and compares the [second dog results](second-dogs.md) with the preceding version. The second rebuilds the [comparison with commit 691a265](remote-comparison.md) from the saved rows. It uses 1,124 clear supported photos, 1,379 photos where guesses should stay hidden and 96 cropped single controls. The original 51 have their own rubric.

A full model replay is a separate operation. [The replay script](evidence/remote-comparison/replay.py) expects the earlier source tree, original public photo archives and pinned models. [The pairing script](evidence/remote-comparison/compare.py) needs the isolated local case journals for both versions. These directories are outside Git. Preserve the manifest order and normalized pixel hashes. The normal setup only downloads the demo and original evaluation photos.

## Dependency updates

[CodeQL advanced setup](../.github/workflows/codeql.yml) scans GitHub Actions, JavaScript/TypeScript, Python and Swift on pull requests to `main`, pushes to `main` and Fridays at 03:53 UTC. A new run cancels older CodeQL runs for the same PR. Pushes and weekly scans run independently. Keep GitHub's default CodeQL setup off while this workflow handles uploads.

The Swift job first type-checks only the Foundation and Vision imports to warm a temporary SDK module cache. The cache lasts for one job. CodeQL traces the compilation of [the detector](../scripts/detect_dogs.swift) with Xcode 26.3 on an Intel macOS runner. This checks the source without running Scout or testing Apple Silicon inference. The workflow invokes the compiler directly because [the local build script](../scripts/build_detector.sh) may reuse a binary or continue after a compiler error. When updating Xcode, verify that CodeQL extracts the Swift file and uploads the `/language:swift` analysis.

To verify Dependabot coverage, inspect the first commit of a new Dependabot PR before pushing any changes. Confirm that `dependabot[bot]` triggered the `pull_request` run and that all four analyses uploaded results. A neutral summary alone leaves coverage unverified. Check all four results again on the merged commit.

[The project manifest](../pyproject.toml) pins **torch 2.16.0 and torchvision 0.29.2**. The installed torchvision 0.29.2 package declares `torch>=2.14.0`. BreedFrame tests the exact pair in [the lockfile](../uv.lock). Check the installed package requirements again when upgrading either library.

[Dependabot configuration](../.github/dependabot.yml) proposes weekly uv and GitHub Actions updates. Torch and torchvision share version-update and security-update groups. Review both package requirements together when changing the pair. The configuration has no major-version ignore rules or automatic merges. [GitHub's option reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) describes the grouping behavior.

Security alerts and security updates should remain enabled in the repository's GitHub settings. Review actionable security fixes promptly, including required major upgrades. If constraints prevent a fix, update the compatible pair or affected dependency constraints explicitly and validate the result; do not dismiss the alert solely to retain existing pins. The weekly version-update schedule does not replace security triage. See the [security policy](../SECURITY.md).

For a dependency PR, resolve the candidate lock, run `make check` in its synchronized environment, and inspect the actual installed versions. For ML-library changes, also compare the installed processor and run the trained ViT on the demo photo in that same environment. Keep that integration result separate from generated-weight CI and historical model measurements. The [Milestone-1 verification record](evidence/setup-checks-2026-09-12.md) records a Transformers patch update and the environment-selection checks.

## Model readiness

[Local setup and troubleshooting](setup.md) documents the five required models and startup commands. `/api/health` checks the pinned Ollama identity, nonempty ViT files, basic ViT JSON configuration and hashes for ResNet-50, SigLIP 2, RT-DETRv2 and the lookalike coefficients. Hashes are cached while file metadata is unchanged. This check leaves inference cold and does not verify all ViT weight bytes. The browser fails closed while checking or disconnected, rechecks every 10 seconds and on focus, and checks before submitting inference. The API independently rejects new inference with HTTP 503 before mutating case state when readiness fails. Reads, exports, cancellation, partial completion, and deletion do not require models.

API tests cover unavailable controllers, missing or incomplete classifier files, recovery, and rejected inference leaving the store unchanged. Node tests cover readiness messaging and its distinction from actual investigation activity. Rendered recovery, disabled controls, and accessibility scenarios are tracked in the [UI hardening milestone](https://github.com/lilabrooks/breedframe/milestone/2).

## Local state

Browser cases are in `data/cases/`; CLI, scripted demo, offline verification and evaluation use separate case directories. Each case includes re-encoded images and `case.json`. Uploaded filenames and metadata are excluded from controller input. Model weights are under `models/`; downloaded runtimes and caches are under `.runtime/` and `.venv/`.

`BREEDFRAME_DATA` can set the browser store root before startup. It is intended for trusted local use. Do not point two app instances at one directory. Only one process should serve each app instance; multi-worker deployment is unsupported. No external storage exists.

The browser opens empty. **Clear all** and **Start a separate case** reset the workspace while retaining cases. **Saved cases** reopens local history. **Delete this case** removes one inactive case; **Clear saved cases** removes every case in that store, including cases outside the recent-list limit. Both deletion actions require confirmation. The server rejects clearing during active work and validates that all saved cases can be cleared before deleting any. Use a dedicated temporary `BREEDFRAME_DATA` directory for destructive browser checks, never a user's normal store.

The server rejects cross-origin mutations and untrusted Host headers, limits uploads to 12 MiB and decoded images to 20 million pixels, and accepts single-frame JPEG, PNG and WebP. This does not make it a hardened multi-user service. Keep it on loopback.

## Scout and assessment presentation

[Using Scout](usage.md) describes the current browser controls. Scout is the agent's display name; the configured controller remains `qwen3:4b` by default. The language model chooses tools from numerical observations, both image classifiers read pixels, and deterministic code assembles the assessment. The UI's **How this works** section explains these roles and shows the configured controller identity.

`agent-flow.js` derives the visible step from case state and recorded events. The UI distinguishes choosing, running a tool, returned evidence, cancellation, direct classification, connection loss, and terminal states. It shows attempts and actual activity rather than a fabricated completion percentage. Earlier-photo events don't stand in for work on an unclassified follow-up.

The browser and Markdown export both use `presentation.py`. A finished or paused assessment can show three names in `assessment.possible_matches`. Only an eligible completed assessment can name one leading match. A new unsuitable photo or region skips both classifiers. If the models run but fail the breed checks, the agent removes the rankings and records a reason before persisting the event. The direct classifier endpoint requires visible matches on the whole photo. Previous reports remain in `report_history`.

The worker runs the 120-class ViT for evidence and also runs ResNet-50 when exactly one subject passes the quality checks. Both passes use the same normalized pixels or explicitly selected region within one bounded request. ResNet-50 uses its own PIL processor and a softmax across all 1,000 classes. It must rank a domestic dog first with no non-dog tie. The five highest dog classes retain their native ranks and scores. The nested `suggestions` result stays out of the text controller prompt and the ViT vote count. A change of leader within either model across usable views blocks display. Old case events without a suggestion record retain their original ViT results. A new inference error cannot substitute a ViT suggestion list.

New tentative lists require one usable face check and [cross-model support](recovered-matches.md#decision-rules). [SigLIP 2 screening](photo-screen.md) runs on the original submitted pixels for a native dog winner scoring at least 0.90. RT-DETRv2 checks that same view. Evidence for a second dog suppresses the list and offers a selection or retake. A withheld list contributes no breed votes. An older stored view without the new screening requirement keeps its original assessment. Only first-pass views meeting the original lighting, two-thirds dog score and 160-pixel subject requirements can support single-match reports. Saved cases predating the pose check keep their earlier confirmation rule. `POST /api/cases/{id}/subject` accepts a current `photo_id`, event `result_id` and Boolean `clear` only when that review is available. It cannot override a rejected view.

The [UI hardening milestone](https://github.com/lilabrooks/breedframe/milestone/2) tracks rendered-browser coverage for the core flow, deletion safeguards, and responsive/accessibility checks. Those browser checks are planned work; the current Node state tests don't establish rendered behavior. New documentation screenshots belong alongside the [current capture notes](screenshots/README.md), with historical screenshots preserved separately in the index.

## Runtime limits

Six attempts per photo, three photos per case, 240 seconds per photo, 45 seconds per controller request and 60 seconds per classifier request. Invalid controller responses consume attempts, and two controller failures stop the run. Tool failures become real error observations. Duplicate tool work is blocked. Timeouts preserve completed observations and produce an incomplete state.

The controller schema and runtime require inspection and a classification attempt for each usable view. The region action inspects the selected pixels before inference. A rejection records the reason. Unavailable detection prevents ranking. Only an eligible current result can supply a visual match. Inconclusive reports select no event. The user can close a stopped case with a partial assessment.

The helper receives upright PNG bytes on stdin. It uses Vision animal recognition revision 2, requiring Dog as the unique top label. For one dog it uses animal pose revision 1 on the same image. A missing box or unverified landmarks can trigger one more detection with a gray border of 20% per side. Both calls share an eight-second budget within the photo deadline. The inspection maps coordinates back to the original pixels and records the box, visibility measurements and any retry reason. The padded input and landmark coordinates stay in memory only.

The browser adds 15% padding per side for the editable suggestion. The classifiers use the original whole image or the user’s selected crop. The vision models never receive the detector border. See [photo checks and replay instructions](recovered-matches.md).

The fixed classifier audit and paired-suitability replay explicitly use their original comparison without subject checks. They cannot validate the live policy. Orchestration tests inject detector responses. To check the native app in a temporary store, try the low-resolution demo and then add the full-resolution view. Verify that the first photo has no breed names and the second has its own inspection. Check that the assessment and default download agree, whether Scout shows a list or withholds it.

A requested case accepts a new photo and gets a fresh six-attempt budget while retaining all previous observations. An identical decoded image is rejected without consuming the photo allowance. An incomplete case can accept a new photo too. A completed case can accept another photo: its earlier report is archived in `report_history`, and the new assessment uses all available observations. User-selected regions and retries share their parent photo's existing action and cumulative time budgets.

Automatic MPS fallback is implemented for an unavailable device or a runtime error. The explicit CPU path was exercised on the beagle demo and checked against MPS. Simulating every possible driver failure is outside the test scope.

## Repeat the offline check

Stop BreedFrame before starting a separate controller if it already owns port 11434. Run the local server under the same macOS network policy used during verification:

```sh
/usr/bin/sandbox-exec -f scripts/offline.sb sh scripts/serve_ollama.sh
```

In another terminal at the repository root:

```sh
PYTHONPATH=. /usr/bin/sandbox-exec -f scripts/offline.sb .venv/bin/python scripts/offline_smoke.py
```

This verifies blocked external HTTPS and a completed local assessment, then writes `docs/evidence/offline-smoke.json`. It replaces that measurement file. The test must run with both processes under the policy; a separately running unconfined Ollama server is not sufficient evidence of network denial.

## Reproduce a comparison

`make evaluate` uses the fixed manifest and retains all five cases. The output includes per-case statuses, exact events, elapsed time, method order, input hashes, prompt source hash, memory-accounting method and aggregate counts. Model weights, library versions, device, model warmness, background load and controller prompt can affect results. The committed `uv.lock` pins the Python environment.

Do not use these five inputs to tune thresholds and then claim held-out accuracy. The two source photographs also may overlap training material. A larger labeled study would require new data and a separate protocol; the current result is a weekend smoke evaluation.

## Known rough edges

- Unsupported request reasons are removed from the current schema and still rejected at execution. No rejected calls occurred in the v2 fixed evaluation.
- Low leading scores are common. The stricter policy withheld all breed reports in the v2 sample. Thresholds are uncalibrated; zero coverage is a limitation.
- The text controller never sees pixels. Apple Vision can miss a dog or suggest a box around an object. The optional region editor records confirmed coordinates. Breed-reference retrieval remains omitted.
- The required CPU classifier tests use real libraries and generated weights. `make demo` and browser testing cover integration with the trained local models and Ollama. CI does not verify MPS or the macOS launcher and network policy.
- Browser state updates arrive by polling, roughly once per second. Cancellation waits for the current bounded call to return, then retains completed observations. Retry preserves consumed attempts and cumulative per-photo inference time.

## Expanded evidence runs

The current protocol and results are in [Evidence comparison](evidence-comparison.md). `scripts/evaluate_pairs.py` accepts `--split development` or `--split reserved_evaluation`, and `--mode policy` or `--mode forced_pair`. `--output` must name a new file. `scripts/evaluate_crops.py --output data/my-crop-results.json` runs the fixed three-photo exploratory crop pilot. Both runners retain actual events and source hashes. Their fake-model unit tests verify metric denominators separately from real local-model measurements.

The frozen paired outputs predate the explicit selected-region action guard and cumulative retry-time correction. Those runs used neither regions nor retries. Their hashes are retained as measured; the crop and browser integration records exercise the later code. A new run on the reserved photographs after policy tuning would be reuse, not a fresh holdout.

## Explicit local controller selection

The default is `qwen3:4b`. After ordinary setup, the optional Apple Silicon MLX build of `qwen3.5:4b` can be downloaded explicitly:

```sh
sh scripts/download_controller.sh qwen3.5:4b
BREEDFRAME_CONTROLLER=qwen3.5:4b sh scripts/start.sh
```

The download script uses a temporary loopback server on port 11435 and verifies the downloaded digest. It stops if that port is occupied. It does not change the inference server's network policy. The application then runs under the existing offline policy on port 8765. Stop an existing app before starting another instance. Omit `BREEDFRAME_CONTROLLER` to use the baseline again; there is no automatic fallback.

The launcher, health endpoint and controller use the same [identity check](../breedframe/model_identity.py). Before each decision, the controller queries Ollama's `/api/tags` and requires exactly one entry with the selected name and the [pinned digest](../breedframe/config.py). It also rejects a chat response that names a different model.

Saved model events include the requested and returned names, digest, text-only request hash, token counts and loading duration. The memory sampler attributes residency to the selected model and retains the full loaded-model inventory. Raw requests are saved only by the explicit public-development probe.

For a new development comparison, set the same environment variable before `scripts/evaluate_pairs.py`. Each output must be a new path. The historical comparison in `docs/evidence/controller-comparison/` used Ollama 0.34.0 and an earlier Qwen3.5 digest. Its results do not measure the current build. These public fixtures have already been observed and cannot serve as a fresh holdout for future tuning.
