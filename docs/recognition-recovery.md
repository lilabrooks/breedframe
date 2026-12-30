# Why Scout withholds matches on clear dog photos

This assessment preceded implementation. See the [verified results on all 544 photos](recovered-matches.md) for the current app.

**Retry dog and face detection once before changing breed thresholds.** With extra space around the image for Apple Vision alone, 21 more photos passed the existing checks on the original pixels. ResNet-50 placed the reference breed first on all 21. That would take useful coverage from **142 to 163 of 274** clear supported photos, including nine of the 50 previously correct lists now hidden. No other photo received a new list in this test.

[All 544 decisions](evidence/recognition-recovery/all-544.csv) · [Measurements and visual review of the 50 losses](evidence/recognition-recovery/lost-50.csv) · [Fixed retry plan](evidence/recognition-recovery/retry-plan.json) · [185 retry outcomes](evidence/recognition-recovery/retry-results.csv)

This is a development assessment of single photos. The app, models and original results are unchanged. Only the detector retry involved new model calls. The other scenarios below use saved outputs. No photo was replaced, added or reclassified by hand.

## What 142 means

The [current app](photo-suitability.md) showed three possible breeds on 142 of 274 photos the original reviewer rated clear with a breed supported by both models. The reference appeared first 140 times, second once and third once. **51.8% measures how often a user got a correct list across all 274.** Among lists actually shown, 142/142 included the reference here. Both measures matter.

In the [earlier comparison](public-followup.md), 125 of these photos got a correct automatic list. Scout kept 75 in the same order, lost 50 and added 67. Of the additions, 45 previously required confirmation and 22 failed a size check. Of the 132 currently hidden, 50 previously had lists, 28 required confirmation and 54 were hidden in both runs. A net gain of 17 masks substantial turnover.

### Where the 132 stopped

These are mutually exclusive first reasons. A photo can still fail another check after the first issue is resolved. The last two columns combine the one-off test and two exploratory alternatives, each restricted to its original reason.

| First reason | Hidden clear | Of the 50 lost | Reference in saved top three / available | Potential gains | Of the 50 regained |
|---|---:|---:|---:|---:|---:|
| Insufficient breed evidence | 38 | 22 | 37/38 | 6 | 5 |
| Face unverified | 25 | 13 | 23/24 | 12 | 9 |
| Facial lighting | 25 | 13 | 19/19 | 4 | 3 |
| No dog box | 23 | 0 | None scored | 9 | 0 |
| Small dog or small, dim face | 12 | 2 | 7/8 | 0 | 0 |
| Dog box under 112 pixels on one side | 9 | 0 | None scored | 0 | 0 |
| **Total** | **132** | **50** | **86/89** | **31** | **17** |

**94 of 132 stopped before either breed classifier ran.** On the other 38, the saved ResNet rankings put the right breed first 29 times, second seven times and third once. Photo 253 was a miss. The app suppressed these rankings because the combined evidence was too weak. Accepting every eligible dog winner would also expose 60 photos outside the target group.

Across all 132, historical rankings were available for 89. Of these, 74 had the right breed first and 86 had it in the top three. The other misses were photos 49 and 482. Earlier filters determined which images had scores. The 43 missing rankings cannot be treated as hits or misses. The nine new hits from missing boxes had no earlier ranking.

### What happened to the 50

I reviewed the available originals for all 50 and the proposed additions. The 50 previously ranked the reference first 45 times, second four times and third once. The original clarity ratings came from one assistant looking at thumbnails before predictions. I kept those ratings for every calculation. At full size some photos have substantial glare, shadow or partial obstruction, including 433 and 267. Getting the label right once does not make every photo suitable.

- **Breed evidence stopped 22.** Ten had a native ResNet score below 0.90. On two, an incomplete second ViT label blocked even a strong winner. Two more had conflicting leaders. On eight, the leaders agreed but missed the remaining checks. Across all 38 the corresponding counts are 20, 2, 4 and 12, assigning incomplete labels first, then low scores, then disagreement. All four lost beagles passed the photo checks. Six of the eight lost Staffordshire bull terriers failed breed checks.
- **Face verification stopped 13.** Vision returned no pose for 11, including close portraits. The two other nose scores were 0.540 and 0.592 against a 0.60 minimum. Across the 25 clear failures, 21 had no pose and four lacked sufficient landmarks. In a separate 23 clear photos Vision returned no dog box at all. Lowering a score cutoff cannot create a missing box.
- **Lighting stopped 13.** Ten failed the median brightness floor of 40 on a 0–255 scale. Three were between 40 and 50 with one weak patch. Across the 25 clear failures the counts were 20 and five. The test can confuse dark fur with poor lighting. Photo 223 shows a Scottish terrier with distinct eyes and beard, yet the face median was 35. Photo 284 shows a boxer with visible wrinkles and eyes, yet the median was 18. A contrasting face can still be obstructed.
- **Size in dim light stopped two.** In photos 122 and 455 the dog boxes exceeded 160 pixels, but facial points spanned only 8.3% and 9.4% of the shorter image side. Brightness was 56 and 69 against an 80 minimum for faces this small. Among all 12 size failures seven were small and dim, two fell below the 7% face minimum and three had a box below a quarter of the frame on one dimension. The nine low-resolution boxes are counted separately.

## What to try in order

| Cumulative scenario | Correct lists / 274 | First place | Previous 50 regained | Lists on other 270 |
|---|---:|---:|---:|---:|
| Current app | 142 (51.8%) | 140 | 0 | 0 |
| Retry a missing face when a dog was already found | 154 (56.2%) | 152 | 9 | 0 |
| Also retry when no dog box was found | 163 (59.5%) | 161 | 9 | 0 |
| Also allow exact agreement on the first two breeds | 169 (61.7%) | 167 | 14 | 0 |
| Also use most facial patches for borderline lighting | 173 (63.1%) | 171 | 17 | 0 |

The last two rows are **projections from saved scores**. Each change applies only to a specific original failure. A retried photo must pass the unchanged breed and light checks. A lighting exception must pass the unchanged breed checks. All 142 existing lists are outside these branches by construction. The combined estimate adds 17 former lists, five former confirmation cases and nine never shown. None of the 31 additions missed the reference in this analysis.

That would still leave 101 clear photos hidden. Of the 33 former hits still hidden, 17 first failed breed evidence, ten lighting, four face verification and two size. For two of those four the retry found landmarks but the breed checks still failed. Further relaxing the face check alone could not recover those two.

### 1. Give the detector a wider frame once

The owner-approved offline test covered all 143 original empty detections and 42 failed face checks. The [plan](evidence/recognition-recovery/retry-plan.json) fixed IDs, code hashes, geometry and rejection criteria before the run. It excluded low scores, multiple dogs and non-dog classifier winners as retry triggers.

Vision saw a neutral gray border of 20% of each dimension per side. The source pixels were unchanged. I required one dog at 0.55 or above, mapped the results back, clipped the box and discarded landmarks outside the photo. When a box already existed, I required at least 0.50 intersection over union and retained the original box and score. The [subject checks](../breedframe/subjects.py) and both classifiers used the original image. The test changed only the detector input. It cannot tell us whether scale, framing or some other detector response explains the improvement.

- **48 clear supported photos** included 23 with no box and 25 with no verified face. Nine and 12 respectively produced new correct lists. Of the 13 former hits eligible for retry, nine returned. Photos 9 and 15 now failed breed checks. Photos 105 and 226 still lacked a verified face.
- **137 other photos** comprised 88 non-dogs, 25 distant dogs, 15 unsupported breeds, two with incomplete labels, five annotated groups, one possible group and one limited shared-breed photo. All stayed hidden. Only two of the 42 limited Oxford photos were eligible, including one in the incomplete-label group. Evidence for this particular risk is thin.
- **Cost and failure behavior.** Of 185 retries, 127 returned no box, one returned several and one disagreed on the box. Of 56 mapped detections, 40 reached both classifiers on MPS. There were no model errors or fallbacks. An implementation would add 185 Vision requests and 40 classifier pairs on this mix. User-facing latency is unmeasured. Keep one overall time budget and leave guesses hidden on timeout or inconsistent detections.

**Prioritize the 42 failed face checks if latency matters.** They account for 12 of the 21 gains and all nine recovered former hits, with 26 additional classifier pairs. The other 143 requests added nine entirely new hits and required 14 classifier pairs. These are counts of operations. Their elapsed costs may differ.

For example, photo 14 had a dog score of 0.741 and no pose. With the same original box, the retry located a nose and eye with score 0.882 and span 107.36 pixels. The agent ranked the original image. The reopened assessment and exported Markdown both showed Chihuahua first, matching the reference. This recovered a close portrait without exempting it from a face check.

### 2. Test exact ordered agreement on two breeds

For an original photo that already passed quality checks, keep the native dog winner, valid ranks, complete first two ViT labels, untied ViT leader and strong face score of at least 0.80. When the two models agree on the first two dog breeds in order, evaluate using the existing 0.90 ResNet floor in place of 0.98 for this one condition. Leave the [other conditions](../breedframe/suggestions.py) and list order intact.

Saved results add photos 43, 177, 180, 241, 271 and 411, five of them former hits. On 43 both models ranked beagle then Walker hound, but ResNet scored 0.9131. Photo 241 scored 0.97955. Its second dog ranked fifth across all object classes. Agreement on dog names offers some corroboration. The scores remain uncalibrated.

### 3. Test a narrower lighting check

Only when median face brightness is at least 40 and below 50, require contrast of at least 20 in a strict majority of the landmark patches. With two patches both must still pass. Keep the absolute floor, size, detail and breed checks. On photo 128, a black dog in daylight, the three local standard deviations were 57.92, 23.12 and 19.78. The weakest one alone vetoed the photo.

Five images would advance. Four yield correct lists from saved scores (128, 187, 221 and 467), including three former hits. Photo 151 remains hidden. This is the weakest evidence of the three proposals. It does not resolve genuinely dark faces or most dark-coat losses.

## Why broader changes are risky

Each row is a separate comparison against today's rules using available saved scores. Rows overlap and cannot be added. A list on any photo outside the 274 counts against the user's goal, even if a limited photo happens to have the right breed.

| Alternative | Additional correct clear lists | Of the 50 | Additional undesirable lists |
|---|---:|---:|---|
| Restore all former automatic lists alongside today's lists | 50 | 50 | 35 other photos, including 23 unsupported and 11 limited, with overlap |
| Accept any eligible ResNet dog winner after photo checks | 37 | 22 | 60 other photos and one wrong clear list |
| Remove the 0.90 floor alone | 4 | 3 | 2 unsupported |
| Ignore an incomplete ViT runner-up | 2 | 2 | 3 Havanese |
| Accept matching leaders at 0.90 with complete labels | 12 | 8 | 3 unsupported, 1 limited, 1 possible group |
| Also require the same ResNet winner on a saved crop | 11 | 8 | The same five |
| Require the ordered pair at 0.90 without strong landmarks | 7 | 6 | 1 possible group |
| Remove the extra light requirement on small faces | 5 | 1 | 2 limited |
| Remove the brightness floor while retaining contrast | 3 known | 2 | 1 limited, plus one unscored clear photo |

The models agreed on American Staffordshire terrier on three unsupported American pit bull terriers (32, 258 and 425), both on the full photo and the crop. The original ResNet scores ranged from 0.933 to 0.991. A crop can repeat a confident mistake. Photo 492, a possible group, also passes exact pair agreement at 0.90 but its landmark score was only 0.761.

Photo 501 illustrates the danger of using contrast alone. It shares a median of 35 with the clear Scottish terrier in 223. All its landmark patches exceed the contrast requirement, yet it shows a dog in shadow with a ball. Removing all face exposure checks would admit at least five limited photos. Six affected photos lack usable saved scores. Skipping the face check when no pose exists looks promising at 15 correct additions, but that branch has **zero** limited Oxford examples to test the risk. A second attempt to verify the face is more defensible.

## What would justify a change

I would evaluate the detector retry first and keep the other two proposals separate until they have independent evidence. Keep the current distinction between an unusable image and an uncertain breed. In the latter case, ask for a second view without telling the user their photo is bad. Continue presenting the three names as possibilities. In all 142 current lists the third dog's raw ResNet score was under 0.01, and in 64 it ranked below third across all classes. A correct top-three list does not validate every alternative equally.

Before release, freeze the proposed conditions and a separate, fixed set of previously unseen photos. Use clarity reviews made without predictions, preferably by an independent reviewer. Include close and edge-cropped portraits, dark coats in good light, matched dim or obstructed faces, distant and multiple dogs, unsupported lookalikes, mixed breeds and non-dogs. Include ordinary phone photos if authorized. Compare the unchanged app with each proposal on identical inputs and record how many cases actually trigger each change.

Count retained and lost current hits, correct new lists over **all** clear supported photos, reference rank among additions, wrong clear lists, exposure by each exclusion group and extra latency. Reject a proposed change if it loses an existing correct list, adds a wrong list or exposes any excluded case in that check. A clean result with few relevant examples remains inconclusive. Stop at the fixed sample size. No follow-up run is scheduled.

## Audit trail

The [input manifest](evidence/public-followup/inputs.csv), [original results](evidence/public-followup/results.csv), [current decisions](evidence/photo-suitability.csv) and [source credits and overlap limits](public-followup.md#evidence-and-limits) apply. The 274 cover 19 shared breeds. The other 270 comprise 26 limited and four possible-group shared photos, 64 unsupported, 32 with incomplete labels, 96 non-dogs, 36 distant dogs and 12 annotated groups. The 42 limited Oxford photos overlap these categories (26 shared, six unsupported, ten incomplete). Only four unsupported breeds are represented. These results cannot establish a real-world error rate.

I joined all 544 by ID and verified matching stored pixel hashes, current reasons and displayed names. I checked saved original scores against current scores where both were present, reproduced the 342 available face measurements or decisions with the production check, and used the [ranking](../breedframe/evidence.py) and [presentation](../breedframe/presentation.py) paths for the saved alternatives. For the retry, I verified input pixels, used isolated cases and the deterministic rules controller, checked paused and completed assessments, and compared the displayed names with Markdown. No new end-to-end browser or multi-photo test was run.

In the 544-row table, `n` is the original photo number. `previous` is the former display mode and `current` is today's list or first reason. `saved_position` records the historical reference rank for clear shared photos where available. `miss` means outside the three. `retry` records the one-off outcome only for eligible cases. `branch` and `position` describe the combined scenario, with `pair` and `contrast` denoting estimates. Blank fields mean unavailable or inapplicable. The tables omit source photos and hidden breed predictions.
