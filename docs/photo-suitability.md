# First suitability checks for Scout’s three matches

This is the 142-list baseline. The [subsequent verification](recovered-matches.md) covers the current rules and the detector retry. “Current” below refers to the baseline run.

**On the same 274 clear photos with a supported breed, Scout showed a correct list on 142 (51.8%), up from 125 (45.6%).** The reference breed appeared first on 140, second on one and third on one. All 402 other photos stayed unnamed. No photo required confirmation or earned a single-breed headline.

[All 544 decisions](evidence/photo-suitability.csv) · [Original comparison](public-followup.md) · [Frozen inputs and reference IDs](evidence/public-followup/inputs.csv) · [Verification script](../scripts/verify_suggestions.py)

This is a **development-set check**. The earlier predictions, preview ratings and local measurements on these photos informed the new rules. The run verifies what Scout does on these files. It cannot estimate the error rate on unfamiliar breeds, lighting or cameras. The classifiers and their ordering are unchanged.

## What changed for users

| Photo group | Photos | Previous lists | Current lists |
|---|---:|---:|---:|
| All photos of breeds with complete labels in both models | 304 | 134 | 142 |
| Unsupported breeds | 64 | 23 | 0 |
| Incomplete ViT breed labels | 32 | 2 | 0 |
| Distant dogs | 36 | 0 | 0 |
| Multiple annotated dogs | 12 | 1 | 0 |
| Non-dogs | 96 | 0 | 0 |
| **All photos** | **544** | **160** | **142** |

The next rows overlap the groups above. The original preview ratings were recorded before the first run by one assistant looking at thumbnails. They are imperfect judgments of visibility.

| Oxford dog photos | Photos | Previous lists | Current lists |
|---|---:|---:|---:|
| Clear and supported by both models | 274 | 125 | 142 |
| Limited visibility, including dark or obstructed faces | 42 | 11 | 0 |
| Possible second dog | 4 | 1 | 0 |

**67 new lists, 50 previous lists withheld.** Among the 274 clear supported photos, 75 kept the same three breeds in the same order. Another 45 used to require confirmation and 22 previously failed the size check. Three of those 22 also had a dog score below two thirds. The 50 newly withheld lists had been correct. The models lacked sufficient joint support on 22, facial exposure failed on 13, landmarks were insufficient on 13, and two faces were too small. In total, 132 of the 274 clear photos still received no names.

- On photo 10, the detected dog was only 117 pixels wide, but the facial landmarks spanned 44 pixels. Scout showed English setter, Irish setter and Bull mastiff. English setter was the reference.
- On photo 16, the detector score was 0.630. A visible face and strong breed evidence let Scout show Keeshond first without asking for confirmation.
- On photo 102, the subject as a whole passed exposure checks. The face was dark with low contrast around a landmark. Scout requested better lighting and skipped both classifiers.
- On photo 425, an American pit bull terrier passed the face checks. The breed evidence failed the stricter rule, so Scout withheld the guesses without blaming the photo.

## Clear photos by breed

| Reference | Clear photos | Previous lists | Current lists |
|---|---:|---:|---:|
| Basset hound | 15 | 9 | 8 |
| Beagle | 15 | 5 | 5 |
| Boxer | 13 | 7 | 6 |
| Chihuahua | 16 | 7 | 9 |
| English cocker spaniel | 15 | 2 | 8 |
| English setter | 15 | 10 | 9 |
| Great Pyrenees | 15 | 6 | 13 |
| Japanese chin | 14 | 5 | 5 |
| Keeshond | 15 | 4 | 11 |
| Leonberger | 13 | 7 | 5 |
| Miniature pinscher | 13 | 6 | 8 |
| Newfoundland | 11 | 7 | 4 |
| Pomeranian | 15 | 2 | 9 |
| Pug | 16 | 9 | 8 |
| Saint Bernard | 14 | 11 | 7 |
| Samoyed | 16 | 6 | 15 |
| Scottish terrier | 14 | 8 | 6 |
| Staffordshire bull terrier | 15 | 9 | 3 |
| Yorkshire terrier | 14 | 5 | 3 |

Coverage fell most for Staffordshire bull terriers. Both non-first hits were Japanese chins (photos 62 and 175, labeled Japanese spaniel in the model). The unsupported set covers only American bulldogs, American pit bull terriers, Havanese and Shiba Inu. Two classifiers can confidently agree on an incorrect lookalike. Visibility checks can miss an obstruction or reject a well-lit dog with dark fur.

## Decision rules

1. [Check the image and the subject](../breedframe/subjects.py). Keep the 160-pixel minimum for the full image or selected region, along with the existing exposure and detail checks. Require one Apple Vision dog box with score at least 0.55, at least a quarter of each image dimension and at least 112 pixels on each side. Apply the same exposure and detail checks inside the box.
2. Check one animal pose. Look for a nose and at least one eye scoring 0.60 or more inside the box. A profile can use a same-side eye and ear at 0.80 or higher if two distinct, widely spaced eyes are absent. The landmarks must span at least 24 pixels and 7% of the shorter image dimension. A face below 10% needs better light. Check brightness around the face and contrast near the landmarks. This is a proxy for visibility. Failed checks skip classification. An unavailable detector gives a setup message.
3. [Check breed support](../breedframe/suggestions.py). ResNet-50 must lead with a domestic dog across all 1,000 classes, with a native score of at least 0.90. The first two ViT labels must be complete and untied. Compare names across models using consistent case and separators. The leaders must agree with a ViT score of at least 0.20, or agree with a ResNet score of at least 0.98 and a ViT leader at least twice its runner-up. With strong landmarks (0.80), also accept the same ordered pair at 0.98 or a ResNet winner in the ViT pair at 0.995. These are uncalibrated heuristics. No photo IDs, reference labels or breed exceptions enter the rule.
4. [Compare usable views](../breedframe/evidence.py). Disagreement between views within either classifier still blocks suggestions. New latitude for tentative lists cannot create a single-breed report. That requires agreement on the leader, the original subject size and detector score, a ViT score of at least 0.5 with a lead of at least 0.15, and an eligible completed report.

## Verification

The [original draw, review and credits](public-followup.md#evidence-and-limits) apply. The original protocol and results remain unchanged. During development, a fixed dog crop was also checked for corroboration. The models could still agree on an unsupported breed. Production uses only the submitted view or an explicit selection.

The offline replay verified all 544 JPEG and normalized pixel hashes and the pinned model files, created isolated cases, ran the application agent, and checked reopened assessments against the default and optional Markdown reports. It checked class IDs against the frozen references and compared paused and completed inconclusive presentations. Apple Vision ran on all 544 photos. Both classifiers ran on 248 using MPS with no fallback. Of the 402 hidden views, 296 skipped both classifiers, eight had no eligible dog winner and 98 lacked sufficient breed support. No case failed or was replaced.

The batch used the same deterministic rules controller as the original comparison. It measures automatic suggestions on one photo per case. Separately, the local Qwen3 controller and API rejected the tiny bundled demo, then returned Beagle, English foxhound and Walker hound for the full-resolution profile in the same case. That demo is outside the 544 counts.

A separate Playwright check opened every saved case in the local browser workspace. It verified the exact visible names and order, the assessment title and the visibility of confirmation and comparison controls. All 544 agreed with the row file. There were 142 lists, 304 **Photo not suitable** results and 98 **No reliable breed match** results. The 402 hidden case records contained no breed labels. The browser check used these saved cases and did not run the models again.

The [replay script](../scripts/verify_suggestions.py) now compares the updated app against this baseline. See [replay instructions](recovered-matches.md#verification).

The [row file](evidence/photo-suitability.csv) records the old display mode, current list, reference position and reasons for withholding. Empty device fields mean the classifiers were skipped. The case records and photos stay local.
