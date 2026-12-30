# Scout on 1,332 new public photos

**Scout delivered a correct top-three list more often on both sources. It also showed more lists on unclear and unsupported dogs.** Of 673 clear photos with a complete breed label in both models, the number receiving a correct list rose from 268 to 326 (39.8% to 48.4%). Among 659 pictures where names should stay hidden, lists rose from 26 to 48 (3.9% to 7.3%). All 138 non-dog and wild-canid controls stayed unnamed.

[All decisions](evidence/scout-external/results.csv) · [Counts per breed](evidence/scout-external/by-breed.csv) · [Inputs and ratings](evidence/scout-external/inputs.csv) · [Protocol](evidence/scout-external/protocol.md)

## Did the improvement hold?

In the earlier [544-photo development run](recovered-matches.md), 31 more of 274 clear photos received a list containing the reference (+11.3 percentage points). The new draw gained 58 hits across 673 clear photos (+8.6 points). Most came from retrying detection. Both policies kept the same rankings on photos where both showed lists. The change helped by **showing more lists**.

| Clear supported photos | Photos | Earlier lists | Earlier hits | Current lists | Current hits | Current hidden | Change in hit rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Oxford-IIIT, 19 previously tested breeds | 408 | 195 | 194 (47.5%) | 234 | 233 (57.1%) | 174 | +9.6 points |
| ImageNetV2, 91 additional breeds | 265 | 75 | 74 (27.9%) | 95 | 93 (35.1%) | 170 | +7.2 points |
| **Both** | **673** | **270** | **268 (39.8%)** | **329** | **326 (48.4%)** | **344** | **+8.6 points** |

A hit means the reference breed appeared among the three automatic suggestions. Among lists on clear, supported dogs, the hit rate was 268/270 before (99.3%) and 326/329 now (99.1%). The reference ranked first 317 times, second six times and third three times. The earlier counts were 261, five and two. All 268 earlier hits remained. There were no single-breed headlines.

Scout still withheld all names on 344 clear photos. Of these, **182 reached the classifiers**. Breed evidence was insufficient on 180. Two more (#232 and #638) lacked an eligible native ResNet dog winner and received the same `no_dog_detected` reason as a failed detector check.

The other **162 stopped before classification**. Their first reasons were face verification on 36, face lighting on 34, subject resolution on 32, no dog detection on 31, subject size on 18, multiple dogs on six and other image or exposure checks on five. A hidden case contributes no delivered hit. Hidden cases provide no ranking to score.

Hits increased for 16 of 19 Oxford breeds and 18 of 91 additional breeds. With only six photos per additional breed, three had no clear examples. Among the other 88, 54 had at least one hit. Breed and source changed together, so the gap between datasets cannot be attributed to breed alone. The 19 Oxford breeds supply 408 of 673 clear photos. Performance on everyday phone photos remains unknown.

## What each change added

| New route | Correct clear lists | Missed reference on clear list | Limited visibility | Unsupported breed |
|---|---:|---:|---:|---:|
| Retry after no dog detection | 24 | 1 | 8 | 2 |
| Retry after face not verified | 23 | 0 | 1 | 4 |
| Exact first two breeds in order | 7 | 0 | 1 | 3 |
| Borderline light with local detail | 4 | 0 | 3 | 0 |
| **Total** | **58** | **1** | **13** | **9** |

Of 59 new lists on clear supported dogs, 58 included the reference (98.3%). Counting all 81 new lists, 58 met both the visibility and breed requirements (71.6%). The remaining 23 were one breed miss, 13 limited photos and nine unsupported dogs. These proportions depend on how many challenging controls are in the sample.

Photo 129 shows how a retry helped. Apple Vision initially found no dog. A second pass found a 367 × 418 pixel subject and nose and eye landmarks 150 pixels apart in the original. The original-image ResNet ranking led with Sealyham terrier, the reference. ViT placed it second. The assessment and default Markdown export both showed Sealyham terrier, Old English sheepdog and Irish terrier in that order.

The new miss was photo 507, labeled Old English sheepdog. After a retry the list omitted the reference despite a ResNet score above 0.998. The reviewers disagreed on clarity here. Long hair hides the eyes in the original. The two earlier misses persisted on 622 (Maltese) and 880 (Great Pyrenees). These are disagreements with the source labels. The photos alone cannot establish their true breeds.

## Where names should have stayed hidden

| Disjoint exclusion | Photos | Earlier lists | Current lists |
|---|---:|---:|---:|
| Limited view, shared breed | 236 | 18 | 31 |
| Apparent group, shared breed | 79 | 1 | 1 |
| Negative or uncertain preview, shared breed | 14 | 1 | 1 |
| Unsupported breed | 96 | 6 | 15 |
| Incomplete ViT label | 48 | 0 | 0 |
| Cats and other non-dogs | 108 | 0 | 0 |
| Wolves, coyotes and foxes | 30 | 0 | 0 |
| Distant dog, annotated area below 4% | 36 | 0 | 0 |
| Multiple annotated dogs | 12 | 0 | 0 |
| **Total** | **659** | **26** | **48** |

**Unsupported breeds are the clearest risk.** The 15 lists covered nine American pit bull terriers, three American bulldogs and three Havanese. No Shiba Inu received a list. Each breed had 24 photos. Both models agreed on the lead in all 15 exposures, on the first two in order in seven, and ResNet scored at least 0.98 on 12. None of those exact references was available. Strong scores and agreement alone cannot certify breed support. The [diagnostics for excluded lists](evidence/scout-external/exposures.csv) omit all predicted names.

**Visibility matters even when the breed is right.** All 31 limited shared lists included the reference. On the 181 shared photos both reviewers considered limited, Scout showed 18 lists. Examples after retry include #225 with half the face cut off, #275 carrying a stick across the muzzle and #649 with its head lowered and facial features obscured. Across all three breed vocabulary groups, 31 of 248 limited photos received names, up from 18. This last count overlaps the table.

Both policies showed a list on #834 with part of a second dog visible. Photo 738 was rated negative in the primary preview and uncertain in the second. The source photo clearly shows a real dog. It remains in the original preview category. It does not show a failure on a non-dog. The [second ratings](evidence/scout-second-review/sensitivity.csv) also show that the gain persists on the 640 photos both reviewers considered clear, with correct deliveries rising from 258 to 315.

**The absolute safety goal failed on this draw.** Test any next change against unsupported breeds and obstructed or cropped faces before relaxing more checks. Track the 47 extra hits from retry separately from the 15 additional lists on excluded pictures. The current results cannot establish a safe new cutoff.

## Checks and limitations

The run completed every case without substitution. Seven photos stopped at image checks and 1,325 reached Apple Vision. There were 440 retries, 332 for missing dog detections and 108 for unverified faces. Both classifiers ran on 697 cases using MPS without fallback. The other 635 stopped earlier. The scorer reopened all cases and checked that all 955 hidden results withheld names from the assessment and both export modes.

No decoded pixel duplicate or nearby difference hash was found within the draw or against the earlier 51 and 544. Screening against 20,580 Stanford Dogs photos found [three possible overlaps](evidence/scout-external/overlap.json), none pixel-identical. Just one (#302) was in the main analysis. Removing all three leaves 267 versus 325 correct deliveries on 672 clear photos, still a gain of 58. These checks cannot exclude training overlap, repeated animals or more heavily altered duplicates. Zero exposures on the sampled non-dogs or distant dogs do not guarantee zero risk.

## What was compared

The [protocol](evidence/scout-external/protocol.md), [input list](evidence/scout-external/inputs.csv), [second review](evidence/scout-second-review/blind-ratings.csv), code and model hashes were [frozen before inference](evidence/scout-external/registration.json). A single run used Apple Vision and the installed classifiers when eligible with the rules controller and one isolated case per photograph. No personal images, user confirmations, crops, extra views, language model, or threshold adjustments entered the comparison.

Both reviewers were assistants. Each rated the same unlabeled, shuffled thumbnails before seeing results. The main comparison requires one apparent dog with a distinct head and visible features plus a complete reference label in both models. A small, obscured, dark, turned-away or blurry face could count as limited. These judgments can differ at source resolution. Group, distance, wild-animal, non-dog and breed exclusions also use dataset metadata. The exact class ID supplied by the dataset defines a hit. It cannot verify ancestry or resolve ambiguous labels. For example, ImageNetV2 photos 502 and 1085 carry a toy poodle label but look like figurines. Both remained in the evaluation as non-clear shared-label examples.

The [previous policy](photo-suitability.md) used the same classifiers and rankings. On each new photo the scorer reconstructs its decision by removing the [three new ways to qualify](recovered-matches.md#decision-rules). A retry started from a failed detector check, recovered contrast started from a failed lighting check, and matching the exact ordered pair previously required a score of at least 0.98 on that route. All other decisions carry over. This is a paired reconstruction from the same observations. Retention follows from the additive design. It cannot test repeatability of two independent runs. As a check, the reconstruction reproduced both versions’ displays, displayed names in order and positions on all 544 earlier saved cases without rerunning inference.

## Rechecking the evidence

Run `.venv/bin/python -B docs/evidence/scout-external/summarize.py` from the repository root using only the published CSVs and overlap file. It prints counts and recreates the [breed breakdown](evidence/scout-external/by-breed.csv). In the [row-level results](evidence/scout-external/results.csv), `previous` and `display` refer to automatic visibility, `added_by` identifies each recovery path, and `retry_reason` records the first detector failure. Positions are one-based. A miss means a displayed list lacked the exact reference. Excluded photos have blank names and ranks even when a list appeared. Blank device fields mean neither classifier ran.

The [offline runner](evidence/scout-external/run_batch.py) uses the pinned Mac environment, `scripts/offline.sb` and the public JPEGs in `data/recognition-assessment/scout-external/photos/<photo>.jpg`. It verifies source and decoded pixel hashes and only processes unfinished rows. The [scorer](evidence/scout-external/score.py) requires those saved public cases and the older isolated `scout-recovery/cases` for historical verification. It checks the stored evidence, presentation and both Markdown export modes. This test did not operate a browser or assess the multi-photo conversation.

## Data credits

- O. M. Parkhi, A. Vedaldi, A. Zisserman and C. V. Jawahar authored the [Oxford-IIIT Pet dataset](https://www.robots.ox.ac.uk/~vgg/data/pets/). The dataset is available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Original owners retain image copyright.
- B. Recht, R. Roelofs, L. Schmidt and V. Shankar describe the new ImageNet test sets in their [2019 study](https://proceedings.mlr.press/v97/recht19a.html). This draw uses the [ImageNetV2 matched-frequency archive](https://huggingface.co/datasets/vaishaal/ImageNetV2). No individual image redistribution rights are assumed.
- The [COCO 2017](https://cocodataset.org/#download) annotations belong to the COCO Consortium under [CC BY 4.0](https://cocodataset.org/dataset/termsofuse.htm). The manifest records individual image licenses and source URLs.
- A. Khosla, N. Jayadevaprakash, B. Yao and L. Fei-Fei assembled [Stanford Dogs](https://vision.stanford.edu/aditya86/ImageNetDogs/main.html). Only the overlap check used those photos. The published evidence includes no source photographs.
