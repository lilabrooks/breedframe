# ResNet-50 suggestions on 51 public photos

The [follow-up on 544 new public photos](public-followup.md) checks how well these results held across more breeds.

**The correct breed appeared in 7 of 9 scorable lists, up from 5 of 9 with ViT.** The same 11 photos received three automatic suggestions. All five previous hits stayed in the list. No photo received a single-breed headline.

[See the previous and current results for every photo](evidence/resnet-suggestions.csv) · [Using Scout](usage.md) · [Historical experiments](findings.md)

## What changed

Scout uses [ResNet-50](../breedframe/suggestions.py) to rank tentative matches on the whole photo or an explicitly selected region. [Subject checks](../breedframe/subjects.py) still require one detected dog, sufficient size and detail, and acceptable lighting. A detector score of at least two thirds is required for automatic display. A borderline result can ask for confirmation with all names hidden.

ResNet-50 ranks 1,000 classes. If a non-dog class wins or ties for first, Scout withholds the list and skips confirmation. Otherwise it takes the first three reviewed dog breeds in model order. Scores retain their original scale and stay in the optional details. The [single-match rules](../breedframe/evidence.py) still require a ViT score of at least 0.5 and a lead of at least 0.15. A high ResNet-50 score cannot qualify a single match.

## What people would see

Each photo started a separate case. Both the confirmation prompt and the other hidden results withheld all breed names by default.

| Photo group | Photos | Three names | Confirmation prompt | Other hidden results |
|---|---:|---:|---:|---:|
| Dog with a supported reference breed | 24 | 9 | 2 | 13 |
| Dog with an unsupported breed | 4 | 1 | 0 | 3 |
| Dog with unknown ancestry | 3 | 1 | 0 | 2 |
| Multiple dogs | 6 | 0 | 0 | 6 |
| Cats, horses and sculptures | 14 | 0 | 0 | 14 |
| **Total** | **51** | **11** | **2** | **38** |

All ten photos flagged for a small or low-resolution subject stayed unnamed. These overlap the groups above, including one group shot. Of the four cats, five horses and five sculptures, none received a breed list or a confirmation prompt. One sculpture (`bobby-statue-02`) previously prompted for confirmation. Its leading ResNet-50 class was outside the dog list.

## Which breeds improved

The nine scorable lists cover seven dogs and five breeds. Five of the nine photos are Labradors. The first two rows below account for the increase.

| Photo | Reference breed | Previous ViT position | ResNet-50 position |
|---|---|---:|---:|
| Koni 02 | Labrador retriever | Outside top three | 2 |
| Laddie 02 | Airedale | Outside top three | 3 |
| Buddy 01 | Labrador retriever | 2 | 1 |
| Barney 02, Sully 01, Sully 02, Conan 02 | Scotch terrier, two Labradors, Malinois | 1 each | 1 each |
| Buddy 02 | Labrador retriever | Outside top three | Outside top three |
| Blanco 02 | Collie | Outside top three | Outside top three |

Across **all 24 supported photos**, Scout automatically showed the right breed on seven, showed three other breeds on two and withheld names on 15. The two additional lists went to Bo, whose breed was unsupported, and a dog of unknown ancestry. Neither contributes to the nine scored lists. Those suggestions illustrate why a clear picture can still lead to misleading guesses.

## How this was checked

- The inputs were the 25 [paired-suitability photos](evidence/paired-suitability/manifest.json) and the 26 [identity-comparison photos](evidence/identity-comparison/manifest.json). The normalized PNG hashes matched the manifests. No personal photos, automatic dog crops, follow-ups, retries or confirmations were used in the counts.
- Each upload went through the local FastAPI case endpoint and a separate temporary case store. All 51 completed with the pinned Qwen3 4B controller and Apple Vision revision 2. ViT ran on 24 views. ResNet-50 ran on the 14 with one detected subject and no quality flags. Both classifiers used MPS. No model or controller errors were recorded.
- The previous display comes from the saved ViT assessment on the same photos. The new run also reproduced the first five ViT class IDs wherever ViT ran. For both lists, a hit requires the reference breed at position 1, 2 or 3. Blank rank cells mean there was no automatic list or no supported reference. The CSV contains only automatically shown names.
- After updates to score wording, handling invalid saved rankings and worker shutdown, all 51 saved assessments and both Markdown exports per case were checked again without new inference. Browser checks on copies covered both new hits, a small dog, a cat, a sculpture and confirming and undoing a borderline dog. The bundled Beagle demo was separate from the 51.

These photos informed the display rules and model choice. There were no independent human clarity ratings. The counts describe this implementation on a small, previously examined set. They cannot establish future accuracy or guarantee that every unclear photo or non-dog will be caught.
