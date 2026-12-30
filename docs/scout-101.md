# Why 101 clear dog photos still get no suggestions

**Scout stopped 63 of the 101 photos before either breed classifier ran.** The other 38 failed a breed check that also kept names off 71 excluded photos, including 46 unsupported dogs. I would prioritize missed faces and dark coats while keeping those breed safeguards.

[All 101 photos with measurements and visual notes](evidence/scout-101/photos.csv) · [All 19 breeds](evidence/scout-101/breeds.csv) · [Saved-score comparisons](evidence/scout-101/tradeoffs.csv) · [Full 544-photo run](recovered-matches.md)

This analysis uses the original development set only. I reopened the saved cases and reviewed the source photos. No new predictions, label changes or app changes entered these results. A useful list must appear on a clear photo with complete breed labels in both models and include the reference in its first three. Even a correct list on a poorly visible dog counts against the goal.

## Where the 101 stopped

| Final reason | Clear withheld | Previously correct | Reference in saved top three / available | Distinct detail on review |
|---|---:|---:|---:|---:|
| Insufficient breed evidence | 38 | 19 | 35/36 | 25 |
| Face lighting | 23 | 10 | 15/15 | 9 |
| Small face or small share of frame | 12 | 2 | 7/8 | 8 |
| Face still unverified | 10 | 2 | 7/8 | 7 |
| No dog box | 9 | 0 | No rankings | 7 |
| Dog box below 112 pixels on a side | 9 | 0 | No rankings | 3 |
| **Total** | **101** | **33** | **64/67** | **59** |

The 274 clear supported photos had 125 automatic lists in the first comparison. Of the 50 lost when the count increased to 142, the [latest change](recovered-matches.md) restored 17 and raised the total to 173. The remaining 101 include **33 earlier hits, 23 former confirmation requests and 45 photos that never showed an automatic list**.

The number blocked on breed evidence is still 38, but the photos changed. Six cleared the new ordered-pair rule. Four former face failures and two former missing boxes reached the breed check and stopped there. That moves photos 9 and 15 from the face column to the breed column among the 33 former hits. On 9, the retry found clear landmarks scoring 0.927. ResNet scored 0.768 and the models disagreed. The [agent](../breedframe/agent.py) removed the rejected names. Reopening the case returned **No reliable breed match** with no guesses, direct comparison or exported list.

**The old scores are incomplete.** Fifty-six photos had a full ranking from the first comparison and 11 more from a cached pass on the original image. The reference was first on 52, second on ten and third on two. Three missed, on photos 49, 253 and 482. Earlier filters influenced which photos were scored. Among the other 34, 32 stopped before classification and two ran both models but lack retained rankings. The observed 64/67 cannot be extrapolated to all 101.

Even among the 31 scored historically but now blocked before classification, seven fail the original breed requirements in a saved-score replay. The other 24 still need a valid photo check. I used the stricter breed rules for recovered views and gave unverified faces no strong-landmark credit.

## What the images show

The original clarity ratings came from one assistant viewing thumbnails before predictions. I inspected all 101 source images at their available resolution. I marked **59 distinct** when at least one eye and the muzzle could be distinguished, including profiles, **39 caution** when glare, hair, pose, scale, shadow or blur made important detail harder to see, and **three poor** when key detail was especially difficult to judge. This was a subjective review after selection. It does not measure how an independent reviewer would rate all 274. I kept the original denominator and all original labels.

Of the 33 former hits, 20 looked distinct, 12 merited caution and one looked poor. On photo 433, flash washed out the eyes and muzzle even though an earlier list had contained the reference. On 223, a black dog had well-defined eyes and beard but failed the brightness test. Both kinds of error matter.

### Lighting and size

- **21 of 23 lighting failures** fell below a face median of 40 on the 0–255 scale. The other two were dim with low contrast near landmarks. Four of the 21 would also fail the small-face light requirement. Seven of the eight withheld pugs stopped on lighting. Three of six withheld Newfoundlands did too. Dark fur and backlighting are plausible contributors. The sample does not isolate their effects.
- **Photo 2** had a face median of 39 and good contrast around every landmark. The face spanned 9.93% of the shorter image side, which also requires brightness of 80. The older scores would still fail breed support. A change to the 40 minimum alone would do nothing here.
- **Seven of 12 size failures** had facial spans from 7% to under 10% with brightness below 80. Three boxes covered less than a quarter of one dimension. Two faces fell below the 7% minimum despite spanning at least 24 pixels. Of the separate nine boxes below 112 pixels, three also failed the quarter-frame requirement. None of those nine had a retained ranking.

### Detection and landmarks

All nine clear photos with no box had already received a padded retry. Seven showed distinct eye and muzzle detail on review, including close portraits 262, 305 and 497. Lowering a detector score cannot create a missing box. Among the ten unverified faces, the [earlier retry record](evidence/recognition-recovery/retry-results.csv) indicates seven still lacked qualifying landmarks, two had no box on retry and one had a box mismatch. The last was a clear frontal portrait, photo 243. These subreasons come from that prior run because the app retains only the retry trigger and final stop.

### Breed decisions

Of 38 clear breed failures, **23 had a native ResNet score below 0.90**. Nine also had conflicting leaders, seven agreed on the leader but still lacked sufficient support, six would pass the remaining checks and one lacked the saved names needed to test agreement. This group accounted for 12 of the 19 formerly correct lists now blocked on breed evidence.

Among the other 15, five had different leaders, five agreed on the leader but had weak support and different runners-up, three had an incomplete ViT runner-up, and one matched both breeds but had a face score of 0.756 against the required 0.80. The final case, 473, retains a score of 0.989 but no ranking to explain which remaining check failed. All 19 shared reference names align across the installed model label maps after Scout's normalization. An incomplete *alternative* can still veto a correctly named leader.

Japanese chins and Staffordshire bull terriers each had nine withheld, including five breed stops apiece. Yorkshire terriers had five breed stops among eight withheld. With so few examples per breed I would review individual cases and keep consistent rules across breeds.

## What the saved evidence rules out

These are separate exploratory replays, each retaining later checks. The breed comparisons use the 92 first-pass breed failures with standard lighting and no detector retry, including 32 clear targets and 60 others. All 92 have original and crop scores. This restriction prevents combining the extra allowances. Do not sum rows.

| Change tested on saved observations | Extra correct clear lists | Of the 33 former hits | Extra lists to avoid | Unknown |
|---|---:|---:|---|---:|
| Remove the 0.90 minimum, keeping other conditions | 6 | 4 | 6 unsupported | 0 |
| Accept matching leaders at 0.90 with complete labels | 6 | 3 | 3 unsupported, 1 limited, 1 possible group | 0 |
| Also require the same ResNet winner on a fixed crop | 5 | 3 | The same five | 0 |
| Permit either order for the same first pair with strong landmarks | 1 | 1 | 1 unsupported | 0 |
| Ignore the incomplete ViT runner-up | 2 | 2 | 3 unsupported | 0 |
| Remove the 40 floor but require strong contrast at every point | 3 | 2 | 1 limited | 1 clear |
| Require strong contrast at a strict majority of points below 40 | 4 | 3 | 2 limited | 3 clear |
| Drop the extra light requirement for small faces | 5 | 1 | 2 limited | 0 |

The three unsupported photos that passed matching leaders and crop stability were American pit bull terriers (32, 258, 425). The same models can repeat the same mistake on a crop. Outside these first-pass comparisons, photo 299 illustrates why the retry still needs the stricter rules. Both models agreed on the winner after the face was located. The ResNet score was 0.992, but the reference was an unsupported American bulldog.

Both photo 223 and limited photo 501 have face medians of 35 and contrast above 20 at every sampled point. In 501 the dog looks down at a ball in shadow. Photos 6 and 297 illustrate the risks of relaxing the small-face light rule, with grass across a face and little eye detail on a small upward-facing head.

Two other comparisons had zero observed excluded lists but weak evidence. Dropping only the 7% minimum while retaining 24 pixels and the extra light check could recover 222. Reconstructed face medians were 138 for 222, 42 for 474 and 66 for the only relevant limited control, 430. Only the first passes 80. Bypassing unverified landmarks on retried photos could yield six known hits, but the branch contains **no limited Oxford controls** and lacks scores for two clear photos and one distant dog. Neither comparison justifies removal of the safeguard.

## Priorities

1. **Keep the breed safeguards.** The 109 breed rejections comprise 38 clear targets and 71 other photos. The latter include 46 unsupported, 21 with incomplete labels, two limited shared breeds and two groups or possible groups. Eleven more controls had no usable native dog winner. Check the independent evaluation for false matches on lookalikes before expanding visibility.
2. **Target missed portraits and dark coats separately.** For missed boxes or points, test whether one user-selected region or a second view obtains valid measurements. For dark faces, compare clearly visible features with similarly dark, obstructed faces under an independent visual review. Keep the original thresholds for a proposed recovery until the new evidence distinguishes those cases. The saved crops here test classifier consistency only.
3. **Keep the stopping reason specific.** A lighting or distance problem can justify a retake tip. On a clear photo failing model support, request another angle and acknowledge limited breed coverage. For future approved evaluations, retaining coarse reasons such as “incomplete second label” would help diagnose withheld decisions without storing the guesses.

Any future comparison should fix its policy and sample before scoring, compare the same photos under both policies, and report lost existing hits, correct and incorrect new lists, triggers and exposures by exclusion group. Sparse control counts remain inconclusive. Do not extend the draw based on results.

## Evidence checks

I matched all 544 IDs and source hashes to the [frozen manifest](evidence/public-followup/inputs.csv), checked stored pixel hashes across runs and verified the current [assessment and Markdown checks](../scripts/verify_suggestions.py) against the saved cases. I compared retained model scores and margins with older observations where available, reproduced 301 first-pass face decisions from stored points, and cross-checked 294 recorded brightness and contrast measurements before reconstructing the missing medians for the relative-size comparison. [Source credits and original limits](public-followup.md#evidence-and-limits) apply.

In the photo table, `early_display` refers to the 125-list comparison and `baseline_stop` to the 142-list policy. `current_stop` is the reason after any retry. `saved_reference_in_three` covers the historical full frame only. The `breed_check` column tests only the remaining breed conditions when the current case stopped earlier. A pass cannot override a photo failure. Blanks are unavailable or inapplicable. The tables omit the source images and withheld predictions.
