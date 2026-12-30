# Does ResNet-50 improve Scout’s three suggestions?

This page records the original model comparison. The [later suitability check](photo-suitability.md) reuses this draw to verify changes to when Scout shows a list.

**The larger test found two additional hits, both Staffordshire bull terriers.** The earlier gain of 5/9 to 7/9 shrank from 22.2 percentage points to 1.5 points on fresh photos. The comparison does not establish a general improvement across breeds. ResNet-50 also prevented breed lists on a cow and a polar bear.

[All 544 results](evidence/public-followup/results.csv) · [Inputs and reference labels](evidence/public-followup/inputs.csv) · [Protocol](evidence/public-followup/protocol.md) · [Run configuration](evidence/public-followup/registration.json) · [Counts by group and breed](evidence/public-followup/summary.json)

## Accuracy and how often Scout helped

The 25 dog categories included 19 with complete breed labels in both models. Each had 16 photos. Both policies showed automatic lists for exactly the same 134 of those 304 photos. The other 170 had no automatic names. The counts below exclude people opting in to see guesses or confirming a dog.

| Measure | Previous ViT | ResNet-50 |
|---|---:|---:|
| Correct breed among three, when shown | 132/134 (98.5%) | 134/134 (100%) |
| Correct breed first, when shown | 121/134 (90.3%) | 128/134 (95.5%) |
| Automatic list containing the correct breed, all supported photos | 132/304 (43.4%) | 134/304 (44.1%) |
| Incorrect list, all supported photos | 2/304 | 0/304 |
| Confirmation requested without showing names | 75/304 | 75/304 |
| Names hidden without a confirmation prompt | 95/304 | 95/304 |

The models both succeeded on 132 lists. ResNet-50 gained two and lost none. A two-sided exact paired test on those two differing results gives **p = 0.50**, above the prespecified 0.05 threshold. Each breed weighted equally gives 98.9% for ViT and 100% for ResNet-50 among displayed lists. Excluding Staffordshire bull terriers, both had 124/124. Ten photos gained a correct first choice and three lost one.

One improvement was photo 270. Vision detected one dog with a score of 0.789 and a 280 × 269 pixel subject. The ViT ranking started with Boxer, Bull mastiff and American Staffordshire terrier. The reference was Staffordshire bull terrier, a distinct class. ResNet-50 put it first, as did the assessment and default Markdown report. The other gain was photo 325, where the head was partly cropped.

### What happened on clear pictures

The pre-run preview review marked 274 of the 304 shared-breed photos as clear. Scout showed names on **125/274 (45.6%)**. ViT included the correct breed on 124 of those lists and ResNet-50 on 125. Of the 149 clear-looking photos that stayed unnamed, 73 needed confirmation, 53 had too few detected subject pixels and 23 had no dog detection. This is the largest gap between how well lists ranked and how often a user got a useful result.

## Unclear photos and non-dogs

A prompt asks the viewer to confirm a dog while keeping guesses hidden. Counts in each cell are numbers of photos. The last two rows overlap the Oxford dog categories and must not be added to the total.

| Photo group | Photos | ViT lists | ResNet-50 lists | ViT prompts | ResNet-50 prompts |
|---|---:|---:|---:|---:|---:|
| Dogs with a shared label | 304 | 134 | 134 | 75 | 75 |
| Unsupported breeds | 64 | 30 | 23 | 20 | 19 |
| Incomplete ViT labels | 32 | 2 | 2 | 0 | 0 |
| Distant dogs | 36 | 0 | 0 | 0 | 0 |
| Multiple dog annotations | 12 | 1 | 1 | 0 | 0 |
| Non-dogs | 96 | 2 | 0 | 5 | 1 |
| **Total** | **544** | **169** | **160** | **100** | **95** |
| Oxford dogs with limited visibility | 42 | 11 | 11 | 2 | 2 |
| Oxford photos with a possible second dog | 4 | 1 | 1 | 0 | 0 |

- **Non-dogs.** The 96 controls comprised 36 cats and 12 each of horses, sheep, cows, bears and teddy bears. Photos 72 and 192 passed the detector threshold. ResNet-50 ranked ox and polar bear first, respectively, suppressing two misleading ViT lists. A Sphynx cat (490) still prompted for confirmation. No names appeared automatically on any control.
- **Unclear subjects.** All 36 distant dogs stayed unnamed. The 42 visually limited Oxford photos included dark, obstructed, small, turned-away and blurry dogs. Lists still appeared on photos 86, 102, 123, 210, 255, 325, 430, 443, 457, 485 and 501. Eight had shared labels and ResNet-50 included the reference on all eight. Two had unsupported breeds and one had a truncated ViT label. A correct breed can still be an inappropriate guess on an unclear picture.
- **Groups.** Both policies showed names on COCO photo 378, with a prominent dog and an out-of-focus foreground subject. Both also showed names on Oxford photo 492, a boxer with a possible second dog in the background. The latter group is based on preview judgment, separate from COCO annotations.
- **Unrecognized breeds.** The 23 remaining automatic lists for unsupported dogs covered nine American pit bull terriers, seven American bulldogs, four Havanese and three Shiba Inu. None could contain the exact breed. Photo 210 was a dark pit bull terrier that received Labrador retriever, Kelpie and Flat-coated retriever. The new non-dog check suppressed seven earlier lists on Shiba Inu photos where ResNet-50 led with dingo.
- **Truncated labels.** The ViT configuration has incomplete names for German shorthaired pointer and soft-coated wheaten terrier. Only two of these 32 photos showed names. ResNet-50 included the breed on both. They were excluded from the paired accuracy comparison as planned.

**Recommendation.** Keep ResNet-50 for tentative lists and keep the current thresholds for now. The next priority is preventing plausible but impossible suggestions for unfamiliar breeds and poorly visible dogs. For clear photos, investigate the confirmation and subject-size checks separately. Lowering the detector threshold across the board could admit cases like the Sphynx cat, which scored 0.660 against the two-thirds cutoff. No application behavior or thresholds changed during this evaluation.

## By breed

Each row covers 16 photos. The two policies had identical visibility within every row. The top-three and first-place columns count hits among the shown lists. Prompts and other hidden results complete the 16 photos.

| Breed | Lists | ViT top 3 | ResNet top 3 | ViT first | ResNet first | Prompts | Other hidden |
|---|---:|---:|---:|---:|---:|---:|---:|
| Basset hound | 9 | 9 | 9 | 9 | 9 | 3 | 4 |
| Beagle | 5 | 5 | 5 | 5 | 5 | 3 | 8 |
| Boxer | 8 | 8 | 8 | 8 | 8 | 3 | 5 |
| Chihuahua | 7 | 7 | 7 | 7 | 7 | 4 | 5 |
| English cocker spaniel | 2 | 2 | 2 | 2 | 2 | 9 | 5 |
| English setter | 10 | 10 | 10 | 10 | 9 | 3 | 3 |
| Great Pyrenees | 6 | 6 | 6 | 6 | 6 | 4 | 6 |
| Japanese chin | 5 | 5 | 5 | 4 | 4 | 5 | 6 |
| Keeshond | 4 | 4 | 4 | 4 | 3 | 9 | 3 |
| Leonberger | 8 | 8 | 8 | 8 | 8 | 4 | 4 |
| Miniature pinscher | 7 | 7 | 7 | 6 | 6 | 2 | 7 |
| Newfoundland | 9 | 9 | 9 | 9 | 9 | 4 | 3 |
| Pomeranian | 2 | 2 | 2 | 2 | 2 | 5 | 9 |
| Pug | 9 | 9 | 9 | 9 | 9 | 1 | 6 |
| Saint Bernard | 11 | 11 | 11 | 11 | 11 | 0 | 5 |
| Samoyed | 6 | 6 | 6 | 6 | 6 | 6 | 4 |
| Scottish terrier | 10 | 10 | 10 | 8 | 9 | 3 | 3 |
| Staffordshire bull terrier | 10 | 8 | 10 | 5 | 9 | 2 | 4 |
| Yorkshire terrier | 6 | 6 | 6 | 2 | 6 | 5 | 5 |

## Evidence and limits

**Selection.** The [protocol](evidence/public-followup/protocol.md), source IDs, reference IDs, preview ratings and configuration hashes were fixed locally before inference. Each photo was new by decoded pixel hash and the stated difference-hash screen against the [earlier 51](resnet-suggestions.md) and within this draw. The input CSV contains the original file and decoded pixel hashes. No photo was dropped or replaced.

**Review.** One assistant rated numbered thumbnails without predictions. These judgments can miss details at full size and are not independent human ratings. The two potential dog sightings among controls were checked at source resolution before inference. Photo 115 contained cattle and pigeons and 478 showed a horse pulling a cart. COCO annotations define the separate distance and group checks. The test did not systematically vary blur or darkness.

**Execution.** All 544 cases used the local [agent](../breedframe/agent.py), [subject checks](../breedframe/subjects.py), [worker](../breedframe/classifier.py) and [presentation](../breedframe/presentation.py) under the offline policy. Apple Vision revision 2 checked every photo. ViT ran on 393 and ResNet-50 on 288. Both used MPS with no fallback or errors. Running a classifier on every non-dog would bypass the selection rules being tested. ResNet-50 led with a non-dog class on 14 of its 288 inputs. No single-breed reports qualified.

The deterministic [rules controller](../breedframe/policies.py) isolated ranking from text generation. All cases paused for another photo. For each policy, finishing inconclusively on the same evidence produced the identical assessment. The earlier policy was reconstructed from the same ViT output with the ResNet-50 observation removed. A separate calculation from raw events verified every display decision, automatic list and reference position. Current default Markdown reports agreed with the assessment. These checks do not measure Qwen reliability, multi-view behavior or user confirmations.

**Possible overlap.** After scoring, an [overlap check](evidence/public-followup/overlap.json) compared the 544 inputs with all 20,580 [Stanford Dogs](https://vision.stanford.edu/aditya86/ImageNetDogs/main.html) images. No decoded pixels matched exactly. One Keeshond (126) differed by just one of 144 difference-hash bits. Both models put it first. Excluding that possible near-duplicate gives 131/133 versus 133/133 with the same paired result. This check cannot rule out transformed images, repeated animals or overlap with either model’s full training data. The archive supplied comparisons only and no extra test cases.

**Source credits.** The [Oxford-IIIT Pet dataset](https://www.robots.ox.ac.uk/~vgg/data/pets/) by Parkhi, Vedaldi, Zisserman and Jawahar supplied 400 dogs and 36 cats from its test split. The [dataset page](https://www.robots.ox.ac.uk/~vgg/data/pets/) lists CC BY-SA 4.0 and credits the image owners. The [COCO 2017 validation set](https://cocodataset.org/#download) supplied 108 photos. The COCO Consortium provides [annotation terms](https://cocodataset.org/dataset/termsofuse.htm). Individual photo licenses are recorded in the input CSV. These tables omit the source photographs. The vocabulary mapping treats [Japanese chin and Japanese spaniel](https://www.akc.org/expert-advice/dog-breeds/japanese-chin-history/) and [Leonberger and Leonberg](https://www.fci.be/en/nomenclature/LEONBERGER-145.html) as corresponding labels.

In the results CSV, a blank position means no list or no shared reference. A value of `miss` means the shared reference was missing from a displayed list. The reason field describes the current decision. Both name columns contain only the automatic lists for their respective policies.
