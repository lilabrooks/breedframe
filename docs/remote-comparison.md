# Scout compared with GitHub main

The local app is much better at withholding guesses when a breed list could mislead. It is also withholding many good answers. On the same 606 clear photos where both versions showed names, the new ranking gained **two** correct top-three results. On the other 518 clear photos it hid **465** previously correct results.

The baseline is [GitHub main at 691a265](https://github.com/lilabrooks/breedframe/commit/691a2658fabc80547c7e6db5acbd7116246b2b8c), checked on December 30, 2026. The comparison includes all local recognition changes through the [second dog check](second-dogs.md).

[Paired photo results](evidence/remote-comparison/paired.csv) · [Clear photos](evidence/remote-comparison/clear.csv) · [Results by breed](evidence/remote-comparison/breeds.csv) · [Controls](evidence/remote-comparison/controls.csv) · [Rejections](evidence/remote-comparison/rejections.csv)

## Correct answers on clear pictures

A hit means the exact reference was among the first three names a person could see on the first photo. Hidden suggestions earn no hit. The remote app displayed five ranked ViT candidates, so only positions one through three count. The current app automatically shows three tentative ResNet-50 matches when the checks pass.

| Public set | Clear, supported | Remote hits | Local hits | Local wrong | Local hidden | Previously correct, now hidden |
|---|---:|---:|---:|---:|---:|---:|
| 544 | 274 | 268 | 174 | 0 | 100 | 94 |
| 1,332 | 673 | 629 | 315 | 3 | 355 | 316 |
| 723 | 177 | 168 | 113 | 1 | 63 | 55 |
| **Total** | **1,124** | **1,065** | **602** | **4** | **518** | **465** |

The share of clear photos that received a correct top-three list fell from **94.8% to 53.6%**, down 41.2 percentage points. Visible wrong lists fell from 59 to four. Of the 59 old misses, 53 were hidden, two were corrected and four remained wrong. The 518 hidden clear photos included 465 old hits, or 89.8%.

Among lists actually displayed, accuracy went from 94.8% to 99.3%. Most of that difference comes from selecting which pictures get an answer. Restricting both versions to exactly the same 606 clear pictures separates that effect from ranking changes.

| Measure on those 606 photos | Remote | Local | Change |
|---|---:|---:|---:|
| Reference first | 577 (95.2%) | 590 (97.4%) | +13 |
| Reference among the first three | 600 (99.0%) | 602 (99.3%) | +2 |

Fifteen references moved up to first place and two moved down. All 600 earlier top-three hits stayed in the top three. The two gains were the Eskimo dog on row 489 and Dandie Dinmont on row 679 of the 1,332 set. Two gains are too few to establish a general breed recognition advantage. This subset was selected by today's app, so it cannot estimate how ResNet alone would do on every photo.

The trade-off holds on the 640 photos both reviewers called clear in the 1,332 set. Remote delivered 600 correct lists and current Scout delivered 308. Across the three main sets, 107 breeds had at least one clear photo. Scout showed no list for 38 breeds represented by just 92 clear pictures in total. Small per-breed samples make it hard to judge any one breed.

## Where breed names should stay hidden

The primary ratings and source cohorts are unchanged. Each of these 1,379 photos counts once. A visible list on any of them counts as unwanted, even if it happens to name a dog in the picture.

| Photo category | Remote lists | Local lists |
|---|---:|---:|
| Limited view of a supported dog | 312 | 34 |
| Multiple dogs, including cropped groups | 435 | 9 |
| Unsupported breed | 192 | 2 |
| Incomplete breed label | 96 | 0 |
| Non-dog | 228 | 0 |
| Wild canid | 30 | 0 |
| Distant dog | 72 | 0 |
| Negative or uncertain preview from a supported class | 14 | 1 |
| **All** | **1,379** | **46** |

Scout prevented 1,333 unwanted lists, a **96.7% reduction**. Of the nine remaining group lists, seven are in the 263-photo cropped group subset covered by [issue 57](https://github.com/lilabrooks/breedframe/issues/57). The [case review](evidence/scout-pairs/review.md) describes uncertain annotations. The final detector alone prevented two of the nine lists that still reached cropped groups after the preceding changes.

The remaining 96 photos in the three main sets were edge-cropped singles with no clarity or breed rating. Remote showed names on 96 and current Scout on 23. They receive no credit or penalty in either table. The evaluation deliberately includes difficult images. A combined success rate would depend on how often people actually submit such pictures.

## What to investigate first

| First recorded reason for hiding guesses | Clear photos hidden | Previously correct among them | Unwanted lists also hidden |
|---|---:|---:|---:|
| Uncertain breed | 264 | 230 | 290 |
| Face could not be verified | 66 | 64 | 105 |
| Face exposure | 41 | 41 | 53 |
| Small dog or low subject resolution | 82 | 72 | 187 |
| No dog detected | 49 | 42 | 392 |
| Multiple dogs | 11 | 11 | 294 |
| Other exposure, detail or resolution | 5 | 5 | 12 |
| **All** | **518** | **465** | **1,333** |

These counts describe the first recorded reason. Other checks could still reject the same photo. The earlier ratings are imperfect. For example, [two photos originally rated clear](evidence/scout-pairs/review.md) plainly show a second dog at full size.

Start with the 85 clear photos that passed the photo screen and second-dog check but still failed the breed decision. The remote top three were correct on 74 of them. That same combination also occurred on 14 limited views, two groups, one unsupported dog and seven unscored cropped singles. How many of the 74 could be safely recovered remains unknown. The below-0.90 branch alone includes 96 unsupported dogs. Keep existing safeguards while investigating the breed evidence and checking any proposed change on the difficult controls.

## Original 51 photos

These earlier development examples use a different rubric. Of the 24 supported references, the remote first three included the reference on 11. Today only one received a list, with the correct breed first. The other 27 pictures went from all showing names to none. These 24 were never all rated clear. The [earlier 5/9 and 7/9](resnet-suggestions.md) used only the nine scorable lists shown by two intermediate configurations.

## How the comparison was checked

- The [baseline replay](evidence/remote-comparison/replay.py) used a local Git archive of the verified remote commit. It checked tracked source bytes, the dependency lock and installed ViT files. It processed the same public inputs in isolated storage with external networking blocked. The remote assessment and its readable export both showed all five candidate names on all 2,650 cases.
- The [pairing check](evidence/remote-comparison/compare.py) reopened the latest [544](evidence/scout-pairs/run-544.json), [1,332](evidence/scout-pairs/run-1332.json) and [723](evidence/scout-pairs/run-fresh.json) saved cases after checking code and input hashes. It verified matching normalized pixels, saved decisions, visible names and exact reference positions. It checked the underlying ViT top five for equality on retained lists. The original 51 were replayed on both versions. See the [remote record](evidence/remote-comparison/remote-run.json) and [local 51 record](evidence/remote-comparison/current-51-run.json).
- Both paths used one photo per case and each version's deterministic rules controller. No user crop, follow-up, prompt tuning or new model was involved. Neither issued a formal single-breed report. The visible candidate names are what changed. A live Qwen controller can choose different actions. This comparison does not estimate latency, live-session success or performance on private photos.
- Public labels, reviewer judgments and model training overlap are sources of uncertainty. Earlier sets helped develop the changes. Treat these as paired counts on fixed cases. The three sets have different mixes of breeds and difficult inputs.

Run `.venv/bin/python -B docs/evidence/remote-comparison/summarize.py` to rebuild the tables from the redacted rows. Full replays require the local public photo archives, model files and the matching source snapshot. No photo or rejected prediction name is included in the comparison tables.
