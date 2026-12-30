# BreedFrame specification

**BreedFrame explores computer vision with local models.** Dog photos provide a way to study how subject detection, image quality, breed classification and screening interact. The [original prototype](findings.md) missed its breed-report coverage target. [ADR 002](adr/002-guarded-breed-suggestions.md) explains the subsequent change to tentative suggestions.

Scout coordinates the steps and records observations. A user can inspect the results, supply a second view and compare it with the earlier evidence.

The current workspace checks local model availability before enabling Scout. Missing or incomplete model assets, an unavailable controller, or a failed health connection produce a visible setup panel. New inference requires the controller and all four vision models. Saved results remain readable while the API is reachable. See [local setup](setup.md) for installation and recovery.

## Product contract

The current flow evaluates one dog per view. When Scout detects a group, it asks the user to isolate one dog or supply another photo. An earlier [review response](review-02-response.md) considered scene-level matches for groups and reports for dogs of unknown ancestry. The current schema does not distinguish those scopes.

- Photos and inference stay on this Mac. Downloads happen only during explicit setup. Runtime binds to loopback and loads local weights.
- Report **likely visual breed matches**. Scores are uncalibrated classifier outputs, not ancestry percentages. Candidates are alternatives. A known-class classifier cannot establish that an image contains a dog.
- Preserve the model's original class indices and published labels, including unresolved truncated names.
- A text-only local controller chooses actions from evidence returned by tools. It never receives invented visual descriptions.
- Show each tool execution, status, permitted results and follow-up requests. Remove rejected breed names before recording a new event. Explain why Scout needs another view.

## Workflow

Upload → local controller → validated tool call → recorded result → controller chooses again. Six action attempts per photo; invalid calls consume budget. Bound controller and classifier time, block duplicate work, and preserve partial observations on failure. A system stop is labeled incomplete, never presented as an agent conclusion.

The tools are inspect_image, classify_breed, classify_region, request_another_photo and finish_assessment. Inspection may suggest one editable dog box. The user supplies or confirms the only coordinates sent to the region classifier. On usable inputs the controller must attempt the current classification before requesting or finishing. A missing or ambiguous subject, rejected pixels or unavailable check cannot supply a breed vote.

A request pauses the same persisted case. A new photo resumes it with earlier observations available and a fresh six-action budget. Cap each case at three photos. Compare actual candidate history across photos and regions without averaging raw scores. Disagreement, weak scores and unresolved quality or label concerns block eligible breed reports. A crop shares its parent photo's vote. Permit an inconclusive report. Completed cases can accept more evidence while retaining report history. Support partial completion, cancellation, retry without resetting budgets, readable export and deletion.

## Original exploration goals

1. Establish a real photo → controller → classifier → report trace before building the UI.
2. Browser UI supports upload, live progress, evidence history, pause/resume, report, and a direct-classifier baseline.
3. Demonstrate two model-selected paths with separate curated demo inputs, including a request/resume path.
4. Freeze a small licensed evaluation manifest before tuning. Run baseline and agent on identical inputs. Count all cases, requests, abstentions, failures, latency and tool calls; report label accuracy only where labels support it. Do not claim generalization from a tiny convenience set.
5. Test argument validation, budget exhaustion, failures and persistence/resumption. Verify UI and offline operation after setup.
6. README includes setup, screenshots, architecture, attribution, measured results and limits. Keep private cases, downloaded model weights, caches and secrets out of Git.

## Weekend scope and assumptions

The original weekend scope was one user, one server process, one active inference operation, local JSON storage, Python API and plain browser assets. It excluded cloud APIs, accounts, breed ancestry claims and medical advice. The later local subject check adds suggested framing with explicit user confirmation. A small text controller's benefit over the classifier remains unproven.

## Original prototype outcome

The real controller demonstrated both a direct report path and an inadequate-photo request/resume path. The fixed five-input evaluation found no classification improvement and exposed three invalid tool attempts. Offline model execution, MPS and the explicit CPU path were exercised. See the [original evaluation](evaluation.md) for measured values and evidence limits.

## Expanded implementation outcome

The historical v2 browser put case status and evidence comparison before the trace. Its report-count comparison is confounded: direct outputs are ungated, while the 0.5 reporting gate blocks every recorded v2 ViT result for rules and Qwen3. Gating the cached direct outputs also produces zero reports. Qwen3 did not request follow-ups or classify the supplied second views; these remain measured action choices under that configuration. The original request/resume demonstration is historical, not evidence that the current controller reliably chooses that path. See [recorded v2 results](evidence-comparison.md). The crop pilot does not establish the usefulness of subject-separating crops.

## Current Scout interface

The [2,650-photo comparison](remote-comparison.md) reports correct lists, wrong lists and withheld answers separately. [Issue 58](https://github.com/lilabrooks/breedframe/issues/58) tracks the unresolved loss of useful suggestions on clear photos.

The current workspace orders **Photo evidence**, **Scout’s activity**, and **Assessment**. It starts empty, with explicit upload and demo actions. Photo guidance allows up to 3 views of the same dog and directs users to separate cases for different dogs or breeds. This guidance doesn't implement the scene-level reporting scope described above.

Scout is the local agent's UI name. Its text controller chooses actions; separate tools inspect image quality, classify pixels, and assemble the result. A prominent live banner and repeating step cards identify current work, while the timeline retains actual inputs, results, and action attribution. **How this works** explains the AI/ML roles. Progress accounts for connection loss, cancellation, and completion, with reduced-motion styling.

The browser and readable export show three tentative ResNet-50 names when one dog has enough visible facial detail and both models support the list. Unsuitable photos get a retake tip. Inadequate breed evidence gets a separate explanation. New rejected views expose no guesses through confirmation, direct comparison, activity records or downloads. Only a completed assessment with an eligible current result can name a single leading breed. Existing reports keep their original outcome. The [second dog check](second-dogs.md) can reject a group even if the first detector found one dog. A separate screening check can withhold the list for an unsupported lookalike or a possible obstruction. See [decision rules and verification](photo-screen.md).

**Clear all** resets to an empty workspace while preserving history. **Saved cases** reopens prior cases and includes a confirmed permanent clear action for all cases, photos, and reports in the browser store. Active work blocks reset and deletion. See [Using Scout](usage.md) for the current flow and [UI hardening](https://github.com/lilabrooks/breedframe/milestone/2) for the planned browser checks.
