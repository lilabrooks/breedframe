# Scout’s detector retry and three possible matches

**Scout showed a correct list on 173 of 274 clear photos of supported breeds (63.1%), up from 142 (51.8%).** It kept every previous list in the same order. All 31 additions put the reference breed first. All 270 photos outside the clear supported group stayed unnamed.

[All 544 results](evidence/recovered-matches.csv) · [Prior results](evidence/photo-suitability.csv) · [Assessment of the 50 losses](recognition-recovery.md) · [Input IDs and hashes](evidence/public-followup/inputs.csv)

This was a fresh run of the implemented rules on the same development photos. It verifies the change on those files. The photos helped shape the rules, and only four unsupported breeds were represented. The results cannot establish accuracy or safety on unfamiliar photos.

## What changed

| Source of new list | Additional correct lists | Of the 50 previously lost |
|---|---:|---:|
| Retry when one dog was detected but facial landmarks were missing | 12 | 9 |
| Retry when no dog box was detected | 9 | 0 |
| Both models agree on the first two breeds in order | 6 | 5 |
| Enough facial detail in borderline light | 4 | 3 |
| **Total** | **31** | **17** |

Each row describes a separate path. No view may combine the three new allowances. Coverage increased by 11.3 percentage points. The reference breed ranked first on 171 lists, second on one and third on one. These counts measure whether the reference appears somewhere in the list. They do not establish that all three choices are equally plausible.

The [previous assessment](recognition-recovery.md) identified 50 formerly correct lists lost when stricter checks were introduced. This run recovered 17. Another five additions had once required confirmation and nine never had an automatic list. The remaining 33 former hits originally failed breed evidence (17), lighting (10), face verification (4) or size (2). Two of those four face failures now pass the face check but still fail the breed check.

Photo 14 illustrates the retry. Apple Vision found a dog with score 0.741 but no pose. With more space around the image, the detector located a nose and eye spanning 107 pixels on the original. Scout kept the original box and score. The assessment and Markdown showed Chihuahua, Brabancon griffon and Mexican hairless in that order. The reference was Chihuahua. On photo 15 the retry also located a face, but Scout withheld the list because the breed evidence was insufficient.

## Where guesses stayed hidden

| Disjoint group | Photos | Lists |
|---|---:|---:|
| Clear dogs with complete labels in both models | 274 | 173 |
| Limited visibility, shared labels | 26 | 0 |
| Possible second dog, shared labels | 4 | 0 |
| Unsupported breeds | 64 | 0 |
| Incomplete ViT labels | 32 | 0 |
| Non-dogs | 96 | 0 |
| Distant dogs | 36 | 0 |
| Multiple annotated dogs | 12 | 0 |
| **Total** | **544** | **173** |

All 42 Oxford photos originally rated limited stayed hidden. They include 26 with shared labels, six unsupported and ten with incomplete labels. One assistant assigned the ratings from thumbnails before the original comparison. The [selection, credits and potential training overlap](public-followup.md#evidence-and-limits) still apply.

Among the 101 remaining clear, supported photos with no list, 38 lacked sufficient breed support, 23 failed facial lighting, 12 failed a size check, ten lacked verified landmarks, nine had no dog box and nine had too few pixels in the dog box. These are first reasons after any retry.

## Decision rules

1. **Check the submitted pixels.** The [subject checks](../breedframe/subjects.py) apply to a whole photo or a user-selected region. The [baseline requirements](photo-suitability.md#decision-rules) for image quality, dog score, dimensions, facial landmarks and distance still apply.
2. **Retry detection once when appropriate.** When Vision finds no dog box or cannot locate facial landmarks, the [local helper](../scripts/detect_dogs.swift) can take a second look. Low dog scores, multiple detections or poses, signs of obstruction and failed detail, lighting or size checks do not trigger retries. Both attempts share at most eight seconds within the photo deadline. The detector alone sees a temporary neutral gray border of 20% per side. No padded photo is stored.
3. **Use original coordinates.** Require exactly one dog scoring at least 0.55, clip the mapped box to the source and discard out-of-bounds landmarks. If the first pass found a dog, require at least 0.50 intersection over union and keep its original box and score. Recheck the original pixels, requiring the original lighting and breed rules. A timeout or ambiguous result leaves guesses hidden.
4. **Check borderline light.** On the original detection only, a face with median brightness from 40 up to but excluding 50 can pass when a strict majority of the landmark patches have a pixel standard deviation of at least 20. That means two out of three or both out of two. Keep the brightness floor of 40 and the additional light requirement for small faces. Five photos passed this extra route. Photo 151 still failed breed support.
5. **Require breed support.** The [breed rules](../breedframe/suggestions.py) keep the native ResNet dog winner and 0.90 floor, complete first two ViT labels and untied ViT leader. With a face score of at least 0.80 and the same first two dog names in the same order, a first-pass view meeting the original lighting rules can use 0.90 in place of 0.98 for that condition alone. Matching only the first breed does not qualify for this change. The other [agreement thresholds](photo-suitability.md#decision-rules) still apply.
6. **Limit the result to three possibilities.** Both models use the original pixels. The [evidence checks](../breedframe/evidence.py) apply before storing results and when reopening them. Retry and lighting recoveries cannot authorize single-breed reports. A view admitted only through the ordered pair has a ViT score below the single-report threshold. Disagreement across usable views still blocks suggestions.

## Verification

The [replay script](../scripts/verify_suggestions.py) checked the original input manifest, file and decoded pixel hashes, model files and baseline results. It ran the app agent in isolated cases using the deterministic rules controller. Apple Vision checked every photo. Both classifiers ran on 293 photos using MPS with no fallback. The other 251 skipped classification. No case failed or was replaced. There were 184 retries, comprising 143 missing boxes and 41 missing face checks. The earlier one-off experiment included 185. Photo 457 now stops before a retry because the landmarks suggest a possible obstruction. It stayed hidden in both runs.

The assessment's projected additions and reference positions matched all 544 decisions. I compared the saved cases with the earlier run, including retention of the original boxes and scores on face retries. I also checked the paused and completed inconclusive presentations, the default and optional Markdown exports and the absence of breed labels from all 371 hidden case records.

A separate Playwright check reopened all 544 cases in the browser. Every assessment title, displayed name, order, download link and visibility of score, comparison and confirmation controls matched the expected result. There were 173 **Possible visual matches**, 262 **Photo not suitable** and 109 **No reliable breed match** results. The check covers a single photo per case. It does not exercise Qwen tool selection or establish performance across multiple views.

After setup, with the original public JPEGs in their manifest location, use a new output directory for each replay.

```sh
sh scripts/build_detector.sh
/usr/bin/sandbox-exec -f scripts/offline.sb .venv/bin/python -B scripts/verify_suggestions.py \
  data/recognition-assessment/public-followup/photos data/recognition-assessment/recovery-replay
```

In the [results](evidence/recovered-matches.csv), `previous` refers to the 142-list baseline. `retry_reason` records the first failure for retried photos. `partial_contrast` marks the five views admitted to classification by the lighting change. `added_by` identifies the route for each new list. `position` is the one-based reference rank in the displayed three. Blank device fields mean neither classifier ran. The evidence contains no source photographs or withheld rankings.
