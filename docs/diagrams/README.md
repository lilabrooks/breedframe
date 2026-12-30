# Scout architecture diagrams

[Editable two-page draw.io source](breedframe-architecture.drawio) · [Runtime architecture](breedframe-architecture.svg) · [Photo to assessment](breedframe-inference.svg)

## Local runtime

The browser sends photos and user selections to FastAPI on `127.0.0.1:8765`. Scout asks Qwen3 4B on the local Ollama service at `127.0.0.1:11434` to choose an allowed action. The controller receives text describing the case and evidence. Photos stay on the Mac. The app checks each decision, executes the tool and records the result. It requires a classification attempt for each usable view, including follow-ups.

A short-lived Swift process runs Apple Vision during inspection. A separate persistent Python worker loads ViT, ResNet-50, SigLIP 2 and RT-DETRv2 as needed. For suggestions, the app sends a file path, request flag and dog box over a multiprocessing pipe. The worker returns scores and screening results. The optional direct comparison runs only ViT on the whole photo, after matches are visible and without a selected region.

Setup downloads the runtime and weights. The [macOS launcher](../../scripts/start.sh) applies its [network policy](../../scripts/offline.sb) to processes it starts. An already running Ollama service retains its own policy. See [development](../development.md) for alternative controllers and evaluation tools.

## From photo to assessment

Read the second page from top to bottom for the checks on a new single photo or selected region. Side arrows show reasons to stop. The page groups checks by decision. In the worker, a native ResNet-50 dog winner at 0.90 or above triggers both screens before the application evaluates the combined evidence.

- A missing dog box or certain missing landmarks can trigger one padded detection retry. Scout checks the resulting location against the original pixels. A selected region gets its own inspection.
- RT-DETRv2 proposes other dogs. SigLIP 2 checks distinct proposals for real dogs, prints or toys. These additional regions never supply breed rankings. Scout strips rejected breed names before saving a new classification.
- A paused or inconclusive assessment can show three possible matches in ResNet-50 order. A single leading match also requires a completed, eligible selection, agreement on the leading breed, a complete label and consistent views. Detection retries and recovered lighting qualify only for tentative suggestions. The score cutoffs are uncalibrated.

See [usage](../usage.md) for follow-up photos and disagreements. The [paired evaluation](../remote-comparison.md) measures both correct matches and withheld guesses.

## Source references

| Component | Files |
|---|---|
| Browser, loopback API and case storage | [app.js](../../breedframe/static/app.js), [agent-flow.js](../../breedframe/static/agent-flow.js), [app.py](../../breedframe/app.py), [store.py](../../breedframe/store.py) |
| Agent, action constraints and limits | [agent.py](../../breedframe/agent.py), [policies.py](../../breedframe/policies.py), [contracts.py](../../breedframe/contracts.py), [config.py](../../breedframe/config.py) |
| Local text controller and model identity | [controller.py](../../breedframe/controller.py), [model_identity.py](../../breedframe/model_identity.py) |
| Normalization, dog detection and face checks | [images.py](../../breedframe/images.py), [subjects.py](../../breedframe/subjects.py), [detect_dogs.swift](../../scripts/detect_dogs.swift) |
| Inference worker and breed rankings | [classifier.py](../../breedframe/classifier.py), [suggestions.py](../../breedframe/suggestions.py) |
| Photo screening and additional dogs | [screening.py](../../breedframe/screening.py), [dog_count.py](../../breedframe/dog_count.py) |
| Report eligibility and display | [evidence.py](../../breedframe/evidence.py), [presentation.py](../../breedframe/presentation.py) |
| Model installation and checks | [setup.sh](../../scripts/setup.sh), [download_classifier.py](../../scripts/download_classifier.py), [check_models.py](../../scripts/check_models.py) |

## Refresh the previews

Edit the grouped shapes and attached connectors in the two-page source. Each SVG also embeds its own editable page. Run these commands from the repository root with draw.io Desktop 33.0.9. This version numbers pages from one.

```sh
drawio --disable-update -x -e --embed-svg-fonts false --theme light --timeout 30 -p 1 -o docs/diagrams/breedframe-architecture.svg docs/diagrams/breedframe-architecture.drawio
drawio --disable-update -x -e --embed-svg-fonts false --theme light --timeout 30 -p 2 -o docs/diagrams/breedframe-inference.svg docs/diagrams/breedframe-architecture.drawio
```

Check both previews at README width for text clipping and connector alignment.
