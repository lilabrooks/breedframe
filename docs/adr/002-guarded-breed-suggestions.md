# 002. Check the photo and the breed evidence before showing suggestions

**Implemented on December 30, 2026.** BreedFrame explores computer vision with local models, using dog photos as the working example. This extends [ADR 001](001-local-inference.md). The original controller, bounded local worker and stricter rules for a formal report remain in place. This decision changes which views can supply breed evidence and what the user sees while the case is still inconclusive.

## Why change the assessment?

A classifier trained to choose among 120 dog breeds always has a highest score. On [the previous GitHub version](https://github.com/lilabrooks/breedframe/commit/691a2658fabc80547c7e6db5acbd7116246b2b8c), the browser and downloaded assessment exposed ranked candidates even when the agent could not issue a formal match. A non-dog could therefore get a prominent breed name. Raising the report threshold alone would have left those names visible.

The exploration asks two separate questions. Can Scout see enough of one dog to consider a guess? If so, is there enough support for a useful list of breeds? A person should be able to tell whether a better picture could help or whether the models are uncertain about an otherwise clear dog.

## Decision

1. **Check the submitted view.** [Photo normalization](../../breedframe/images.py) removes metadata. [Subject inspection](../../breedframe/subjects.py) uses an on-device [Apple Vision helper](../../scripts/detect_dogs.swift) for dog boxes and pose. If the box or landmarks are missing, one padded retry can locate them. Scout maps the result back to the original image. The padding never enters a breed classifier.
2. **Require a classification attempt for a usable view.** [Action selection](../../breedframe/policies.py) constrains the text controller. Each usable upload and each selected region gets its own check. The controller receives numerical observations and legal actions. It cannot choose an arbitrary breed or waive a failed check. A user selection shares its parent photo’s vote and time budget.
3. **Keep the models’ roles distinct.** The [local worker](../../breedframe/classifier.py) runs ViT for report evidence and [ResNet-50](../../breedframe/suggestions.py) for tentative matches in the original model order. A non-dog winning or tying for first prevents suggestions. A dog winner scoring at least 0.90 triggers both [SigLIP 2 screening](../../breedframe/screening.py) and the [RT-DETRv2 second-dog check](../../breedframe/dog_count.py). They can withhold a list for poor visibility, an unsupported lookalike or another dog. Extra detector regions never determine breed rankings.
4. **Remove rejected names before saving.** The [agent](../../breedframe/agent.py) records a reason and execution metadata instead of rejected breed candidates. The [comparison](../../breedframe/evidence.py) ignores rejected votes. The [shared assessment](../../breedframe/presentation.py) governs the browser and readable export. Direct classification requires a permitted whole-photo comparison. A model or helper failure cannot authorize an alternative list. Previously saved observations retain their historical interpretation.
5. **Keep tentative and formal results separate.** A paused or inconclusive case can show three possible visual matches. A formal leading match needs a completed case, an eligible selected result, a ViT score of at least 0.5 and a margin of at least 0.15, with the stronger first-pass subject and agreement checks. A detector retry or recovered lighting can support only a tentative list. Scores remain uncalibrated.

[Runtime architecture and inference diagrams](../diagrams/README.md) · [Setup and local assets](../setup.md) · [User workflow](../usage.md)

## Alternatives considered

- **Show the strongest breed despite a warning.** This exposed candidate names on all 1,379 excluded photos in the paired rules replay.
- **Rely on a single formal answer.** Neither version produced one on the 2,650 single-photo cases. Keeping a separate tentative list lets the user see plausible visual matches.
- **Always crop to a detector box.** A box can omit a second animal or parts of the intended subject. The [crop pilot](../evidence-comparison.md) did not establish a general improvement. The person can still choose a region, which goes through the same checks.
- **Rely on the first detected dog alone.** On photo 834 in the 1,332 set, Apple Vision returned one box. The second detector found another dog. The stored action contained no candidates, both export modes withheld names, and the browser offered **Select one dog**. [Trace and remaining misses](../second-dogs.md).

## Consequences and remaining work

The added checkpoints require more disk space and work on the first eligible photo. Setup verifies the pinned files, and startup checks model availability. The app can still mistake an unsupported breed for a familiar one or miss a heavily overlapping dog. The comparison did not measure end-to-end latency or live controller behavior.

In the [paired replay](../remote-comparison.md), unwanted lists fell from 1,379 to 46. Correct top-three lists on clear, supported views fell from 1,065 to 602 out of 1,124. On the 606 clear photos where both versions showed names, correct lists increased from 600 to 602. The dominant effect was deciding when to abstain.

[Issue 58](https://github.com/lilabrooks/breedframe/issues/58) tracks recovering more correct matches while retaining safeguards. Start with breed uncertainty, then review face visibility, size, detection and second-dog failures. A comparison must count both newly correct answers and lost answers, check each exclusion group and keep the original 51-photo rubric separate. These public development cases can show regressions. They cannot establish performance on unseen personal photos.
