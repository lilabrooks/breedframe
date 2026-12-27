# Development and reproducibility

## Layout

| Path | Responsibility |
|---|---|
| `breedframe/controller.py` | Frozen prompt, compact observation context, legal action schema and loopback Ollama call |
| `breedframe/evidence.py` | Deterministic multi-photo comparison and report eligibility |
| `breedframe/presentation.py` | Current-photo visual-match summary shared by the API and readable export |
| `breedframe/policies.py` | Shared legal actions and deterministic evaluation controller |
| `breedframe/agent.py` | Budget, validation, execution, terminal states, evidence-grounded report |
| `breedframe/classifier.py` | Persistent, killable PyTorch worker; MPS and CPU paths |
| `breedframe/images.py` | Safe decoding, metadata removal and pixel diagnostics |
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

## Dependency updates

[The project manifest](../pyproject.toml) pins **torch 2.16.0 and torchvision 0.29.2**. The installed torchvision 0.29.2 package declares `torch>=2.14.0`. BreedFrame tests the exact pair in [the lockfile](../uv.lock). Check the installed package requirements again when upgrading either library.

[Dependabot configuration](../.github/dependabot.yml) proposes weekly uv and GitHub Actions updates. Torch and torchvision share version-update and security-update groups. Review both package requirements together when changing the pair. The configuration has no major-version ignore rules or automatic merges. [GitHub's option reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference) describes the grouping behavior.

Security alerts and security updates should remain enabled in the repository's GitHub settings. Review actionable security fixes promptly, including required major upgrades. If constraints prevent a fix, update the compatible pair or affected dependency constraints explicitly and validate the result; do not dismiss the alert solely to retain existing pins. The weekly version-update schedule does not replace security triage. See the [security policy](../SECURITY.md).

For a dependency PR, resolve the candidate lock, run `make check` in its synchronized environment, and inspect the actual installed versions. For ML-library changes, also compare the installed processor and run the trained ViT on the demo photo in that same environment. Keep that integration result separate from generated-weight CI and historical model measurements. The [Milestone-1 verification record](evidence/setup-checks-2026-09-12.md) records a Transformers patch update and the environment-selection checks.

## Model readiness

[Local setup and troubleshooting](setup.md) documents the two required models and startup commands. `/api/health` checks the pinned Ollama identity, nonempty required classifier assets, and basic JSON configuration. It does not warm the model or validate the entire weights file. The browser fails closed while checking or disconnected, rechecks every 10 seconds and on focus, and checks before submitting inference. The API independently rejects new inference with HTTP 503 before mutating case state when readiness fails. Reads, exports, cancellation, partial completion, and deletion do not require models.

API tests cover unavailable controllers, missing or incomplete classifier files, recovery, and rejected inference leaving the store unchanged. Node tests cover readiness messaging and its distinction from actual investigation activity. Rendered recovery, disabled controls, and accessibility scenarios are tracked in the [UI hardening milestone](https://github.com/lilabrooks/breedframe/milestone/2).

## Local state

Browser cases are in `data/cases/`; CLI, scripted demo, offline verification and evaluation use separate case directories. Each case includes re-encoded images and `case.json`. Uploaded filenames and metadata are excluded from controller input. Model weights are under `models/`; downloaded runtimes and caches are under `.runtime/` and `.venv/`.

`BREEDFRAME_DATA` can set the browser store root before startup. It is intended for trusted local use. Do not point two app instances at one directory. Only one process should serve each app instance; multi-worker deployment is unsupported. No external storage exists.

The browser opens empty. **Clear all** and **Start a separate case** reset the workspace while retaining cases. **Saved cases** reopens local history. **Delete this case** removes one inactive case; **Clear saved cases** removes every case in that store, including cases outside the recent-list limit. Both deletion actions require confirmation. The server rejects clearing during active work and validates that all saved cases can be cleared before deleting any. Use a dedicated temporary `BREEDFRAME_DATA` directory for destructive browser checks, never a user's normal store.

The server rejects cross-origin mutations and untrusted Host headers, limits uploads to 12 MiB and decoded images to 20 million pixels, and accepts single-frame JPEG, PNG and WebP. This does not make it a hardened multi-user service. Keep it on loopback.

## Scout and assessment presentation

[Using Scout](usage.md) describes the current browser controls. Scout is the agent's display name; the configured controller remains `qwen3:4b` by default. The language model chooses tools from numerical observations, the ViT reads pixels, and deterministic code assembles the assessment. The UI's **How this works** section explains these roles and shows the configured controller identity.

`agent-flow.js` derives the visible step from case state and recorded events. The UI distinguishes choosing, running a tool, returned evidence, cancellation, direct classification, connection loss, and terminal states. It shows attempts and actual activity rather than a fabricated completion percentage. Earlier-photo events don't stand in for work on an unclassified follow-up.

`presentation.py` derives the top visual match from the latest classification of the current photo, including region and event provenance. The browser and readable export share that summary. It formats raw scores as percentages with an explicit calibration caveat; it doesn't change `evidence.py` or the stored report outcome. Tentative matches can therefore appear while the underlying outcome remains `inconclusive`. Earlier photo and region rankings remain available for comparison, and report history stays in the saved case.

The [UI hardening milestone](https://github.com/lilabrooks/breedframe/milestone/2) tracks rendered-browser coverage for the core flow, deletion safeguards, and responsive/accessibility checks. Those browser checks are planned work; the current Node state tests don't establish rendered behavior. New documentation screenshots belong alongside the [current capture notes](screenshots/README.md), with historical screenshots preserved separately in the index.

## Runtime limits

Six attempts per photo, three photos per case, 240 seconds per photo, 45 seconds per controller request and 60 seconds per classifier request. Invalid controller responses consume attempts, and two controller failures stop the run. Tool failures become real error observations. Duplicate tool work is blocked. Timeouts preserve completed observations and produce an incomplete state.

The current controller schema removes already completed photo tools and disallows another photo past the case limit. Finish and request require a current-photo inspection. A visual report must reference an eligible actual current-photo classifier event and satisfy the multi-photo comparison boundary. Region selection requires a real region-classification attempt before the controller may request or finish. Inconclusive reports select no classifier event. Every final report attaches actual observed evidence IDs. The user may close a stopped case with an explicitly user-completed, inconclusive partial report.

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
- The controller cannot detect a dog or propose a grounded crop. The optional region editor records user-provided coordinates. Breed-reference retrieval is omitted because it would not validate the depicted dog.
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
