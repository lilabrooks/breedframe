# Partially visible second dogs

Scout now hides the breed list on the original two-hound example. On 263 new group photos with at least one dog cropped by the frame, **nine showed guesses before and seven still do**. The new check caught a dog under a bench and a pair with separate heads. It kept all 113 correct matches from the 177 new clear, supported photos. On the older sets, five photos originally rated clear lost a correct match.

[Counts by group](evidence/scout-pairs/summary.csv) · [All eight changed decisions](evidence/scout-pairs/changes.csv) · [Full-size review of changes and misses](evidence/scout-pairs/review.md) · [Results by breed](evidence/scout-pairs/by-breed.csv)

## Preserving clear matches

A hit requires a visible list with the exact reference breed in the first three. Each clear, supported photo counts once. A wrong list omits the reference. A hidden result earns no hit. The previous app was the [lookalike and dark-face version](photo-screen.md). All three sets use their original ratings throughout.

| Set | Clear supported photos | Correct before | Correct now | Correct lists lost | Wrong lists now | Hidden now |
|---|---:|---:|---:|---:|---:|---:|
| [544](evidence/scout-pairs/544.csv) | 274 | 177 | 174 | 3 | 0 | 100 |
| [1,332](evidence/scout-pairs/1332.csv) | 673 | 317 | 315 | 2 | 3 | 355 |
| [723 new](evidence/scout-pairs/fresh.csv) | 177 | 113 | 113 | 0 | 1 | 63 |

Scout kept **602 of the 607 previously correct lists**. This measures how many good results survived the change. On the fresh clear photos it delivered 113 correct results out of 177, including 111 first choices. The unchanged wrong list was for a Pug on row 331.

All five old losses had the reference first. In the 544 set a Chihuahua photo includes another muzzle in the upper right. In the 1,332 set another dog follows an English Cocker Spaniel. On the other three photos, parts of an animal or fur are visible near the edge. I cannot confidently identify all three as additional dogs. I counted all five losses and left the ratings intact.

## What the second check prevents

The [new public photos](evidence/scout-pairs/inputs.csv) include 423 Open Images photos with individual dog annotations and 300 Oxford-IIIT Pet photos. Open Images supplies the dog counts and truncation tags. It does not supply breed references for this comparison. Each row below is a separate Open Images group.

| Open Images photos | Photos | Flagged when checked separately | Lists before | Lists now | Newly hidden |
|---|---:|---:|---:|---:|---:|
| At least one smaller dog cropped | 207 | 163 | 8 | 7 | 1 |
| Only the largest dog cropped | 56 | 44 | 1 | 0 | 1 |
| Multiple dogs, none tagged as cropped | 64 | 52 | 2 | 2 | 0 |
| One annotated dog cropped | 96 | 0 | 23 | 23 | 0 |

The [separate run](evidence/scout-pairs/all-inputs.csv) flagged 207/263 photos with at least one cropped dog and 259/327 annotated groups overall. It flagged none of the 96 cropped single controls or the 177 clear Oxford singles. The 96 controls test whether an edge alone triggers a rejection. Their clarity and breed accuracy were not rated.

In the app, **254 of the 263** cropped groups already had no guesses. Only 23 reached the new check. Of the ten it flagged, eight already failed another check. The other two were rows 492 and 700. Scout therefore withheld 256/263 lists for these groups. Across all Open Images groups, guesses fell from 11 to nine. Only nine cropped group photos had a list to prevent, so the size of the improvement is uncertain.

Close overlap and small fragments remain hard. A muzzle at the lower right on row 534 and a second dog behind the main dog on row 692 both escaped detection. One apparent graphic and one toy also counted as group failures under the fixed annotations. Keep other dogs out of frame, even at the edges.

On the 544 set all 270 photos outside the clear supported group remained hidden. On the 1,332 set lists on those photos fell from 25 to 24 out of 659. The removed list was the known pair of hounds on row 834. The remaining 24 were 22 limited photos, one unsupported breed and one negative preview. On the 300 new Oxford photos, 12/50 limited views and 1/32 unsupported dogs still showed guesses. The group photo, all 16 dogs with incomplete breed labels and all 24 cats stayed hidden. These other outcomes were unchanged.

## App behavior

The existing Apple Vision checks, retry, face and lighting rules, breed thresholds, unsupported-breed screen and ResNet-50 ordering are unchanged. A new [local detector](../breedframe/dog_count.py) can only withhold a list. The [pinned RT-DETRv2 R50 weights](https://huggingface.co/PekingU/rtdetr_v2_r50vd/tree/282494075698cab9faa1096ae26856890030c817) add about 172 MB to [setup](setup.md). The [authors describe the model](https://arxiv.org/abs/2407.17140).

- The worker checks the same image or user selection as the existing screen when a dog wins the native ResNet ranking at 0.90 or above. Each new detector box needs a unique dog winner above 0.50. This is a separate detector cutoff.
- The detector filters overlapping, nearby and nested duplicates. On up to three distinct extra regions, SigLIP 2 compares descriptions of a real or partial dog with prints, artwork and toys. These regions never supply breed guesses. The [frozen design](evidence/scout-pairs/design.md) records the geometry and development checks.
- A detected second dog blocks an otherwise eligible list. A missing or invalid required check also keeps guesses hidden. Scout removes rejected names before recording the action. The user can isolate one dog or retake the photo. A selection goes through its own checks. Saved assessments keep their original decisions.

On row 834 Apple Vision returned one box. The new check recorded a second dog. The saved classification had no breed candidates. The browser showed **Photo not suitable** and no names. With the local models ready, **Select one dog** opened the selection tool.

## Verification and limits

The two older sets served as development and regression data. The new comparison used a [fixed plan](evidence/scout-pairs/protocol.md), [implementation hashes](evidence/scout-pairs/registration.json) and [input hashes](evidence/scout-pairs/draw.json) recorded before running the paired new sample. One [oversize input](evidence/scout-pairs/exclusions.json) was excluded without replacement. No rule changed after testing began.

The [Open Images test annotations](https://storage.googleapis.com/openimages/web/download_v7.html) supplied groups with a substantial main dog, plus cropped singles. The [Oxford-IIIT Pet test split](https://www.robots.ox.ac.uk/~vgg/data/pets/) supplied 12 photos for each of 19 shared breeds, eight per unsupported or incomplete breed and two per cat breed. One AI reader rated the 228 shared dog previews without seeing predictions or reference breeds. These ratings can miss small details. The new draw excluded exact and close pixel matches to earlier evaluations and exact IDs and pixels from the lookalike fit and validation split. Related animals and model pretraining overlap remain possible. This sample deliberately includes many groups and cannot establish how common these scenes are in ordinary use.

The [replay](../scripts/verify_second_dogs.py) used one photo per isolated local case, the real vision worker, fixed rules for choosing actions and external networking blocked. It compared the old saved decisions with both new regression runs and used a frozen copy of the previous app for the [fresh baseline](evidence/scout-pairs/baseline.csv). This tests the vision and display path. It does not measure live Qwen decisions, user-selected crops or latency. Two isolated jobs overlapped on the same Mac. The [separate check](../scripts/evaluate_second_dogs.py) examined all 723 new inputs, including earlier rejections. Its decisions agreed on all 238 photos where the app ran it.

All 675 retained lists preserved their three class IDs, names and original order. No previously hidden photo gained guesses. The [saved-case audit](evidence/scout-pairs/case-audit.csv) found no changes to inspection outcomes. Both report modes were checked. [Browser checks](evidence/scout-pairs/browser.csv) covered all 2,599 saved assessments using [these assertions](evidence/photo-screen/assessment.js) on a read-only local server. The [automated suite](evidence/scout-pairs/checks.txt) passed 264 Python tests and 20 JavaScript tests.

Transformers emitted a warning about start and end token IDs 49406 and 49407 against a 32,000-token vocabulary while reading SigLIP 2 configuration. The installed tokenizer used IDs 2 and 1. I verified that all 678 fixed prompts encoded within the loaded text model’s 256,000-token vocabulary. No model configuration was changed.

Run `.venv/bin/python -B docs/evidence/scout-pairs/audit.py` from the repository root to recompute the tables from the recorded rows without model inference. [The case verifier](evidence/scout-pairs/verify_saved.py) additionally needs the local case folders. Original photos and generated case files stay outside the repository evidence. The run records pin code, model files and inputs for the [544](evidence/scout-pairs/run-544.json), [1,332](evidence/scout-pairs/run-1332.json), [fresh baseline](evidence/scout-pairs/run-baseline.json) and [fresh result](evidence/scout-pairs/run-fresh.json).
