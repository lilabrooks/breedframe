# Scout on 1,332 new photos and the 101 it withheld earlier

**Scout delivered more correct lists on both sources and showed more guesses on photos it should have rejected.** It included the reference breed on 326 of 673 clear supported photos, up from 268. It also showed lists on 48 of the 659 other photos, up from 26. No app behavior or thresholds changed during this assessment.

[Full test and examples](scout-external.md) · [Why 101 were withheld](scout-101.md) · [Per-breed results](evidence/scout-external/by-breed.csv) · [All decisions](evidence/scout-external/results.csv) · [Claude’s follow-up](evidence/scout-second-review/claude-follow-up-response.txt)

## What improved and what failed

The [earlier policy](photo-suitability.md) predates the detector retry and two other changes. We reconstructed its decisions on the same photos and checked the method against all 544 saved outcomes. Both policies use the same classifiers. These figures measure how often a person would see the reference breed, counting a hidden result as no hit. A correct list means that one of its three names matched the reference.

| Clear supported photos | Earlier hits | Current hits | Change |
|---|---:|---:|---:|
| 19 previously tested breeds on new Oxford photos | 194/408 | 233/408 | +39 |
| 91 additional breeds sampled from ImageNetV2 | 74/265 | 93/265 | +19 |
| All | 268/673 (39.8%) | 326/673 (48.4%) | +58 |

Scout retained all 268 earlier hits by design. It showed 329 lists on clear supported photos, with 317 references first, nine second or third and three misses. It withheld 344. The **99.1% hit rate among those 329 lists** excludes the 659 photos outside the clear supported group. Of 377 visible lists across the whole draw, 326 met both the clarity and reference criteria.

| Route to a list | Clear hit | Clear miss | Limited | Unsupported | Other exclusions |
|---|---:|---:|---:|---:|---:|
| Already visible under earlier rules | 268 | 2 | 18 | 6 | 2 |
| Retry after no box | 24 | 1 | 8 | 2 | 0 |
| Retry after missing facial landmarks | 23 | 0 | 1 | 4 | 0 |
| Same two breeds in order at lower score | 7 | 0 | 1 | 3 | 0 |
| Borderline lighting with local contrast | 4 | 0 | 3 | 0 | 0 |
| **Total** | **326** | **3** | **31** | **15** | **2** |

Of the 81 additional lists, 58 were useful, one missed and 22 appeared where names should stay hidden. All three changes contributed. Undoing the retry alone would lose 47 useful results while leaving 33 lists outside the target group. The [route breakdown](evidence/scout-second-review/routes.csv) records the first sufficient breed check for each route. Several checks can hold at once.

- **Unsupported dogs received 15 lists out of 96.** Both readers considered all 15 clear. The classifiers agreed on the leader in all 15 and on the same first two names in order in seven. ResNet scored at least 0.98 in 12. On photo 444, a missing-box retry found a face, the models agreed, ResNet scored 0.99986 and Scout offered three names for an unsupported American pit bull terrier. I reopened the case and confirmed that both the assessment and its Markdown export included the names while Scout waited for another photo.
- **Limited views received 31 lists out of 236 shared-label cases.** All 31 contained the reference. They still violated the visibility goal. Both readers marked 18 of those limited, including a cropped face on 225 and a head turned down on 649. The two other exclusions were a second dog partly in frame on 834 and a thumbnail rated negative on 738 that clearly shows a dog at source size. The original ratings stand.
- **No names appeared** on 108 non-dogs, 30 wild canids, 36 distant dogs, 12 annotated groups or 48 photos with incomplete labels. Some groups were identified only by visual review, including 834. These counts apply to the fixed sample.

## How much depends on judging a photo clear

Two AI readers independently rated shuffled previews before seeing predictions. They agreed on clear versus other for 917 of the 1,002 shared-label photos. Their judgments can share errors. Of the clear photos, 33 were selected only by the primary reader and 52 only by the second. The [reader comparison](evidence/scout-second-review/sensitivity.csv) uses overlapping groups.

| Reader | Clear | Earlier hits | Current hits | Current misses | Lists on shared photos rated limited |
|---|---:|---:|---:|---:|---:|
| Primary | 673 | 268 | 326 | 3 | 31/236 |
| Second | 692 | 266 | 328 | 2 | 29/217 |
| Both agree | 640 | 258 | 315 | 2 | 18/181 |

All 57 newly shown lists on photos both called clear included the reference. Eight newly shown lists were on photos both called limited. The one new clear miss, 507, has fur over the eyes and split the two readers. A clarity disagreement cannot explain the 15 unsupported cases.

## Why dark faces deserve a separate test

The second reader marked apparent dark facial fur before seeing any results. Scout stopped 42 of 205 such cases for face lighting (20.5%), compared with two of 487 other clear cases (0.4%). The association appeared in both sources.

| Clear supported photos | Dark face lighting stops | Other lighting stops | Correct lists on dark faces | Correct lists on other faces |
|---|---:|---:|---:|---:|
| Oxford | 30/130 | 1/288 | 65/130 | 169/288 |
| ImageNetV2 | 12/75 | 1/199 | 22/75 | 72/199 |
| Both sources | 42/205 | 2/487 | 87/205 | 241/487 |

Claude suggested a further check of brightness outside the dog. I specified the [exploratory comparison](evidence/scout-second-review/background-plan.md) during the run before inspecting new outcomes. Of the 692 clear photos in this reading, 130 never reached face brightness measurement. In the remaining 562, lighting stopped 42/176 dark faces and 2/386 others.

| Median brightness outside the dog box | Dark face stops | Other face stops |
|---|---:|---:|
| Below 85 | 8/25 | 1/119 |
| 85 to below 170 | 21/96 | 1/210 |
| 170 or higher | 13/55 | 0/57 |

Of 34 breeds with both face types measured, the rate was higher on dark faces for 16, equal for 17 and lower for one. Many cells contain one or two photos. Dark faces account for 36 of 37 measured faces below the app’s brightness floor of 40. A bright background can leave the face in shadow. Apparent fur color, exposure and visibility are intertwined. These results justify a closer look at visible facial detail. They cannot establish that any specific withheld breed list would be right.

[Background counts](evidence/scout-second-review/surroundings.csv) · [Within-breed counts](evidence/scout-second-review/within-breed.csv) · [Blinded ratings](evidence/scout-second-review/blind-ratings.csv) · [Review plan](evidence/scout-second-review/review-plan.md) · [Registration](evidence/scout-second-review/registration.json)

## Why the original 101 still matter

On the [earlier 544 photos](recovered-matches.md), 63 of the 101 withheld clear views stopped before either model ranked breeds. Lighting accounted for 23, scale or pixel count for 21, missing face points for ten and missing dog boxes for nine. The other 38 failed a breed check. Among the 33 once-correct lists still hidden, 19 failed breed support, ten lighting, two face verification and two size.

A reviewer examined all [101 originals](scout-101.md) at their available resolution. An eye and muzzle were distinct in 59. In 39, issues such as shadow, angle and hair made the features harder to judge. Three were especially hard. This was a retrospective check. All original labels stayed fixed.

Of 38 breed rejections, 35 of 36 available historical rankings contained the reference. Across the 101, it was 64 of 67. Selection into scoring depended on earlier rules. We do not know the missing 34 outcomes. The breed check also blocked 46 unsupported photos. In [separate saved-score comparisons](evidence/scout-101/tradeoffs.csv), removing the 0.90 minimum recovered six known hits and exposed six unsupported dogs. Accepting matching leaders with complete labels recovered six and exposed five excluded views. Requiring the same crop winner still exposed those five. Neither comparison estimates the effect of a new model.

## What Claude reviewed

I sent Claude Haiku 5.5 a [summary of the earlier 544](evidence/scout-second-review/claude-request.txt) and a [follow-up with the completed 101-photo review](evidence/scout-second-review/claude-follow-up-request.txt). Claude received aggregate facts only, without photos, source code, file access, case identifiers or fresh predictions. Its [initial response](evidence/scout-second-review/claude-response.txt) and [follow-up](evidence/scout-second-review/claude-follow-up-response.txt) are preserved verbatim.

Claude recommended keeping the breed safeguards and testing whether lighting checks reject dark faces even with bright surroundings. The new test supports investigating that gap and also uncovered a more immediate risk from unsupported breeds. Three qualifications affect the interpretation.

- First stopping reasons are mutually exclusive in these tables. Multiple underlying weaknesses can occur together.
- The historical rankings came from the same pinned full-image ResNet under different admission rules. A different classifier or the absence of the second model cannot be inferred from these records.
- The comparisons rule out specific shortcuts. They cannot prove all 19 earlier breed losses are irrecoverable. A color gap alone cannot establish that a photo was safe to classify. Claude’s suggested limits were illustrative and did not change the protocol. I did not add logging of withheld breed names.

## Decision

**Do not expand automatic guesses with the present rules.** I would first test a separate check for dogs outside Scout’s breed vocabulary. Use unsupported lookalikes, reserve entire unsupported breeds for evaluation and check that visually similar supported breeds retain their correct lists. Agreement between the current classifiers would still admit demonstrated errors. A rollback to the previous rules alone would leave 26 unwanted lists on this draw.

Separately, judge whether enough of the face is visible after detection. Include cropped, obstructed and turned-away faces alongside well-lit and shadowed dark coats, reviewed at full size without predictions. A second view can help when key features are missing. Another view cannot add an absent breed to the vocabulary.

Treat both existing sets as known examples for future development. Freeze any candidate before testing on unfamiliar photos. Compare retained and lost hits, new hits, clear misses and every excluded group separately, including failures already present. Any names on excluded photos fail the stated goal. These samples cannot establish a universal zero-error rate.

## What was verified

The public sources were [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/), [ImageNetV2](https://proceedings.mlr.press/v97/recht19a.html) and [COCO](https://cocodataset.org/#download). Breed and source vary together. Only four unsupported breed categories were tested. The [fixed protocol](evidence/scout-external/protocol.md) covers one photo per case with the rules controller. The test measures the app’s decisions on this draw. It cannot estimate how often these photos occur in everyday use.

The [supplementary checker](evidence/scout-second-review/check.py) joins saved case hashes and class IDs to both reviews and computes background brightness from normalized originals. With the retained local public cases, run `.venv/bin/python -B docs/evidence/scout-second-review/check.py`. This regenerates the four supplementary tables without loading either classifier or calling the detector.
