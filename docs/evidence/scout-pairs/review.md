# Full-size review of changes and missed groups

I reviewed the original images after scoring, with the results visible. These are observations from a single AI reader. They explain possible errors in both directions without changing any primary labels. The numbers refer to the rows of the [544](544.csv), [1,332](1332.csv) and [new public set](inputs.csv). Source links, image IDs and attribution are in each input manifest.

## Earlier photos that lost a list

| Set | Row | Original rating | Visible evidence |
|---|---:|---|---|
| 544 | 47 | Clear, correct Samoyed | Black hindquarters and a tail enter at the lower left. The species is uncertain. |
| 544 | 50 | Clear, correct Chihuahua | Another dog’s muzzle and face enter at the upper right. |
| 544 | 121 | Clear, correct Pug | A small black and white animal under a hand at upper left could be another dog. |
| 1,332 | 798 | Clear, correct Leonberger | A furry fragment at the bottom right is too small to identify confidently. |
| 1,332 | 834 | Group | A second hound’s partial head and leg are on the right. This was the original development example. |
| 1,332 | 1,073 | Clear, correct English Cocker Spaniel | A second dog follows the dog in the foreground. |

All five clear entries had the correct breed first. The old labels count them as five lost matches. Only two of these five clearly show another dog to this reader. A crop might help in some cases, but no credit is given for a hypothetical second attempt.

## Every new Open Images group that previously showed guesses

I checked the original dog boxes as well as the photos. The [fixed draw](draw.json) uses the source annotations throughout. A cropped dog here means the dataset labels its box as truncated. An obscured dog might be fully inside the frame.

| Row | New result | Visible evidence |
|---:|---|---|
| 324 | List | Two large, overlapping dogs with very similar coats. One is cut off at left. |
| 407 | List | A dog partly behind the main dog and a person. Neither box is tagged as truncated. |
| 410 | List | A tongue, muzzle and dark coat above the main dog. |
| 492 | Hidden | A smaller dog is resting under a bench at right, partly cut off by the frame. |
| 534 | List | Part of another dog's muzzle appears at the lower right. |
| 546 | List | A second hound is nearly hidden behind the first. The dataset has three dog boxes. |
| 594 | List | The small box at the lower left appears to mark a dog graphic with lettering. |
| 648 | List | A narrow strip at the top occupies roughly 14% of the width and 4% of the height. The subject in that strip is hard to verify. |
| 692 | List | A dark dog is partly covered by a grey dog and the handler’s leg. |
| 700 | Hidden | Two similar dogs with distinct visible heads. Only the larger box is marked truncated. |
| 711 | List | The second box appears to be a toy beside a ribbon. Neither box is tagged as truncated. |

Rows 594 and 711 illustrate why the source annotations alone cannot establish how often Scout missed a second living dog. Rows 324, 410, 534 and 692 are concrete misses even with this uncertainty. None of this review was used to adjust the detector, extend the draw or alter the reported scores.

## Other new photos

The separate check on all inputs flagged Oxford row 61, a photo in the incomplete breed label group. Another dog is visible at upper left. It missed Oxford row 70, the one shared-breed photo marked as a group. There are smaller animals in shadow on the right. Scout already withheld both lists. Neither row is a scored clear single.
