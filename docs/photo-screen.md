# Scout on unsupported breeds and dark faces

These results predate the [second dog check](second-dogs.md). They serve as its baseline.

The new checks reduced unwanted lists, especially for four known lookalikes, and recovered some clear photos with dark faces. **Scout did not preserve every correct match.** It delivered four more correct lists on the 544 and nine fewer on the 1,332. It still showed 25 lists where the primary evaluation called for none.

[544 decisions](evidence/photo-screen/results-544.csv) · [1,332 decisions](evidence/photo-screen/results-1332.csv) · [Summary](evidence/photo-screen/summary.csv) · [All changes](evidence/photo-screen/changes.csv) · [By breed](evidence/photo-screen/by-breed.csv)

## What people would see

The baseline is Scout with the detector retry on the [544 photos](recovered-matches.md) and the [1,332 photos](scout-review.md). A hit requires a visible list containing the exact reference in the top three on a clear photo of a supported breed. A hidden result earns no hit. A wrong list omits the reference. The counts below use the original primary ratings.

| Clear supported photos | Previous hits | Kept in order | Lost | Gained | Current hits | Wrong lists | Hidden |
|---|---:|---:|---:|---:|---:|---:|---:|
| 544 set, 274 clear | 173 | 171 | 2 | 6 | **177 (64.6%)** | 0 | 97 |
| 1,332 set, 673 clear | 326 | 308 | 18 | 9 | **317 (47.1%)** | 3 | 353 |
| ↳ 408 Oxford photos | 233 | 226 | 7 | 8 | 234 | 1 | 173 |
| ↳ 265 ImageNetV2 photos | 93 | 82 | 11 | 1 | 83 | 2 | 180 |

All 15 newly correct lists ranked the reference first. All 15 came through the new facial detail check. The 544 set lost two correct Boxers to the breed check. On the larger draw the visibility check suppressed 12 correct lists and the breed check suppressed six. All three previous clear-photo misses remained. The 19 Oxford breeds and the additional 91 ImageNetV2 breeds differ in both breed composition and image source. We cannot isolate those effects.

## When names should have stayed hidden

Every list on the other photos counts as a failure, regardless of breed rank. The categories in this table are mutually exclusive.

| Group | 544 before → after | 1,332 before → after |
|---|---:|---:|
| Unsupported breeds | 0 → 0 of 64 | 15 → 1 of 96 |
| Limited views of supported breeds | 0 → 0 of 26 | 31 → 22 of 236 |
| Visually identified groups among supported breeds | 0 → 0 of 4 | 1 → 1 of 79 |
| Negative or uncertain previews among supported breeds | — | 1 → 1 of 14 |
| Incomplete breed labels | 0 → 0 of 32 | 0 → 0 of 48 |
| Non-dogs | 0 → 0 of 96 | 0 → 0 of 108 |
| Wild canids | — | 0 → 0 of 30 |
| Distant dogs | 0 → 0 of 36 | 0 → 0 of 36 |
| Annotated groups | 0 → 0 of 12 | 0 → 0 of 12 |
| **All exclusions** | **0 → 0 of 270** | **48 → 25 of 659** |

On the larger draw the new app suppressed 25 earlier failures, retained 23 and added two. Thirteen previously shown unsupported dogs failed the breed check. A fourteenth failed because a facial patch crossed the image edge. One Havanese, **1135**, still received a list after a detector retry. There were no lists on the 24 American pit bull terriers, 24 American bulldogs or 24 Shiba Inu in that set. The remaining 24 were Havanese.

Twenty limited views still received lists. Two more, **326 and 349**, gained lists via dark-face recovery. The second reader called both clear. The primary reader’s limited ratings still count. When both readers called a view limited, lists fell from 18/181 to 8/181. Photo **738** retained a list despite a negative preview rating. The [earlier review](scout-review.md) notes that the full-size photo shows a dog. Photo **834** retained a list despite a partially visible second dog.

## What changed for dark faces

The [second reader’s tags](evidence/scout-second-review/blind-ratings.csv) were recorded before predictions. On 205 supported photos this reader judged clear with apparent dark facial fur, face-lighting rejections fell from 42 to 29 and visible lists rose from 87 to 94. These are overlapping sensitivity checks. Brightness, shadows and coat color can be difficult to separate.

| Both readers judged clear | Previous hits | Kept | Lost | Added | Current hits | Wrong lists |
|---|---:|---:|---:|---:|---:|---:|
| Dark face, 174 | 79 | 76 | 3 | 8 | **84** | 0 |
| Other faces, 466 | 236 | 225 | 11 | 1 | **226** | 2 |

The screen helped on dark faces in this sample at a cost elsewhere. The two readers were AI reviewers with possible shared errors. The app never sees these ratings.

## A second dog at the edge

Scout already withholds lists when it finds multiple dog boxes, multiple poses or a strong group warning. A second detection has no minimum size for rejecting the whole image. On **834**, two reviewers saw a group, but Apple Vision returned one dog box and one pose. The second muzzle and ear are visible at the right edge. Even a padded detection and separate checks of the half frames, upper right and area to the right of the detected box did not locate it independently.

After the replay, a separate offline check tested three descriptions of a partially visible second dog on all 522 displayed photos. At the existing group margin of two, comparing against the usual clear-view descriptions would have removed two correct first choices, 824 and 1045, and missed 834. Comparing against three explicit single-dog descriptions would have removed no lists. Neither variation went into the app. This was a diagnostic on known photos, with only one previously shown group in the sample.

Upload and region guidance now ask for every part of other dogs to stay outside the frame. A new test checks that even a narrow second detection at the edge prevents a ranking. This does not fix an undetected second dog. The guidance was checked in the browser after the replays and does not alter inference.

### Examples from the saved results

- **544, photo 68.** The original detector located both eyes and the nose on a Leonberger. Median face brightness was 36 out of 255, below the old floor of 40. The weakest patch had a standard deviation of 15.05. The new route accepted the view, the screen agreed with the leader, and the reference came first in the displayed and exported list.
- **544, photo 334.** A previously correct Boxer passed facial checks, including the scene check. The new breed check rejected it. This is a clear-photo loss.
- **1,332, photo 444.** The padded detection retry again found a dog. The [previous run](scout-review.md) displayed a list for this unsupported American pit bull terrier. The new breed check rejected the list and removed the names before saving.
- **1,332, photos 225 and 649.** A facial patch crossed the frame edge on 225. It stopped before classification. On 649 the detector had retried and the scene comparison questioned the view. That combination withheld the ranking after classification.

## Should the app change its threshold?

**Keep the current cutoffs for now.** The remaining group photo scored more like one dog than a group. The check compares a description of several dogs with the best clear-view description. A margin of two or more currently blocks the list. Even treating any tie or group win as enough to block would miss 834.

The [threshold comparison](evidence/photo-screen/thresholds.csv) starts with the 522 visible results across both sets. Each row below tightens one requirement at a time. It counts lost correct lists among 494 current hits, suppressed clear misses among three, and excluded lists avoided among 25. The three categories do not overlap.

| Extra restriction | Correct lists lost | Clear misses removed | Unwanted lists removed | Catches 834 |
|---|---:|---:|---:|---|
| Lower group margin from 2 to 1 | 2 | 0 | 0 | No |
| Reject any group tie or win | 8 | 0 | 0 | No |
| Move the cutoff far enough to catch 834 | 96 | 0 | 5 | Yes |
| Increase dog detection floor from 0.55 to two thirds | 185 | 1 | 12 | Yes |
| Increase ResNet floor from 0.90 to 0.98 | 33 | 1 | 1 | No |
| Require the screening model to agree with ResNet on every list | 51 | 0 | 5 | No |
| Disable the new dark-face recovery | 15 | 0 | 2 | No |

These are exploratory counts on known photos. The third row deliberately uses the observed failure as the boundary to show the cost. It is unsuitable as a production cutoff. Group margins came from the separate prompt diagnostic on the original normalized inputs. Other restrictions use saved evidence. These are additional vetoes only. They cannot tell us which hidden photos would produce correct guesses if the general rules were loosened.

Both the partial group and the remaining unsupported dog had ResNet scores over 0.999. A strong breed score does not establish that the frame contains only one dog or the breed is known. The unresolved problem is finding the second subject spatially. A future test should compare an independent way of locating dogs against single-dog controls, particularly at the edges. Keep the display rules fixed until there is evidence on new photos, including unsupported breeds excluded from training.

## What changed in the app

1. **Keep the old rankings.** Apple Vision and the existing checks still run on the submitted photo or selected region. The original ViT and ResNet-50 processors, class mappings, score requirements and ranking order are unchanged. A detector retry only sees a padded image during detection.
2. **Screen the result before saving names.** For a native dog winner at 0.90 or higher, the bounded [worker](../breedframe/classifier.py) now also runs [Google SigLIP 2 Base](https://huggingface.co/google/siglip2-base-patch16-224/tree/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2). The [screen](../breedframe/screening.py) compares the image with prompts for the 110 shared dog classes, the eight remaining domestic dog classes, and additional lookalikes, crosses and wild canids. It also applies a small fitted classifier to the same image features. These two checks share a representation. Their agreement does not prove breed identity.
3. **Keep dark faces eligible when details are visible.** On a first detection only, a previously rejected face with median brightness from 16 to below 50 needs both eyes and the nose each scoring at least 0.80. They must span at least 24 pixels and 10% of the shorter side. Each patch needs standard deviation at least 15 and a 10th-to-90th percentile range of at least 12 and at least half the local median. The screen must pass visibility and pick the same leader as ResNet across the broader vocabulary. This route cannot combine with the retry or the lower ordered-pair threshold. It cannot qualify a single-breed headline. Older lighting and detail checks remain in force for other views. The [code](../breedframe/subjects.py) uses the pixels available at the face. It never consumes the reviewer’s fur tag.
4. **Check obstructions.** Reject a facial landmark patch crossing the edge. Compare scene descriptions for a clear face and for possible obstructions or groups. A group warning blocks the list. Partial, retried or lighting-recovered views cannot override an obstruction warning. On an ordinary first pass a strong warning requires high-confidence points and local detail around both eyes and nose to proceed. A strong detector score can still be wrong about a hidden eye or nose.
5. **Keep rejected names private.** The [evidence check](../breedframe/evidence.py) applies to whole photos, selected regions, follow-ups and reopened cases. The screen records its version, coarse decisions, elapsed time and device information. It cannot add a name or a vote. Rejected results lose both candidate lists and the ResNet winner ID before storage. Older saved decisions keep their historical rules. Reopening an old case does not rescore it.

An unshared native winner always fails. The fitted scores are used only when ResNet leads with one of the 19 supported training classes. A fitted negative score of 0.30 or more that beats or ties the highest supported score blocks a list. A fitted supported score of 0.50 or more can then resolve competing prompt evidence. Otherwise, including on the 91 other supported classes, the broader check withholds a list if any incomplete class, known missing breed or alternate pit bull prompt matches or beats the best supported prompt, or any outside category leads by two logits. A competing outside prompt also suffices for a fitted candidate with an excluded projection of at least 0.20. Visibility warnings compare the strongest relevant prompt with the strongest clear prompt. The margins are 1 for caution, 2 for a group, and 3 for a strong warning. These are development heuristics. None of these scores is a probability that the dog is an unsupported breed.

## How the lookalike check was built

Only the [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) **trainval** dog split supplied examples for fitting. Of 2,492 eligible photos, 11 were excluded before the fit. The [fitting script](../scripts/fit_photo_screen.py) screened for matching IDs, decoded pixels and nearby 144-bit difference hashes within the training source and against all 1,876 test photos. A hash distance of 12 or less excluded the incoming training candidate. The [split manifest](evidence/photo-screen/split.csv) identifies 1,977 fitting and 504 validation photos. A duplicate check cannot exclude every transformed image, repeated animal or prior pretraining overlap.

The image encoder is frozen. Ridge regression with penalty 0.1 maps normalized image features to 25 class outputs. The four absent classes are American bulldog, American pit bull terrier, Havanese and Shiba Inu. German shorthaired pointer and soft-coated wheaten terrier lack complete ViT labels. The projection is used only to test coverage. It cannot make these classes displayable.

On the [504 separate validation images](evidence/photo-screen/validation.csv), the projection veto alone flagged 118 of 122 excluded dogs and seven of 382 supported dogs. These counts describe the fitted component before image quality, the two existing classifiers and prompt comparisons. Validation informed the cutoff. The six excluded categories also occur in training. The results cannot establish rejection of breeds entirely absent from the training data.

### Development decisions

A preliminary text comparison alone flagged 60/64 unsupported photos but would also have blocked 14/173 correct lists on the 544. In a first development replay, ten clear photos gained a hit, eleven lost one and two limited photos gained a list. Full-size inspection showed false warnings about hair and objects near clear faces, and difficult views that the initial dark check allowed. The final rules therefore require three strong points and a local contrast minimum for dark recovery. A detailed ordinary view can resolve a scene warning. Both changes preceded the [first full replay](evidence/photo-screen/first-replay/summary.csv). That version lost two previous hits on 544 and **41 on 1,332**. On the larger draw it suppressed 34 of 93 previous hits for breeds outside the small classifier’s training vocabulary. It could overrule a correct, corroborated winner for a class it had never learned.

The [correction](evidence/photo-screen/correction.md) limits use of the fitted scores and recognizes direct competition from a known missing breed or incomplete label. The readiness check also covers the local model and coefficients. Both public draws informed this process. The final replay kept every photo, rating and baseline and used the original JPEGs again.

### What the verification covers

Each input started a new isolated local case under the rules controller. The [runner](../scripts/verify_photo_screen.py) checked source bytes and decoded pixels against the two input manifests. It called the app’s native detector, vision worker and decision code, reopened the saved case, compared visible results with both Markdown exports and checked for name leakage when a list was withheld. It checked the same model and application hashes at both ends. The replays blocked external network access.

A separate read-only localhost server exposed only the public replay cases. In an isolated browser the [Playwright check](evidence/photo-screen/assessment.js) loaded each saved result and compared the heading, exact names in order, score and direct-classifier controls, and report link with the expected values. Each batch replaced `RECORDS` with tuples of row number, temporary local case ID, expected names and expected heading. Those private run IDs stay local. The two tests check how the app makes and displays a decision. They cannot establish that a label or a reviewer’s rating is correct. The browser reported a missing favicon. No assessment failed its page checks.

The replays used one photo per case. They did not exercise Qwen’s choice of actions or model a live multi-photo conversation. [Unit and integration tests](../tests/test_photo_screen.py) cover selected regions, rejected views followed by retakes, missing evidence, dark and partially visible faces, and older cases. Only the photo replays used the real vision stack. The [API tests](../tests/test_api.py) check that unavailable screening assets block new inference while saved cases remain readable.

The [screening times](evidence/photo-screen/timing.csv) include lazy loading on first use. On this Mac the first screen took 7.38 and 9.52 seconds in separate workers. The median later check took about 24 ms. Of 1,876 photos, 1,016 reached classification and 750 reached screening. All ran on MPS without a CPU fallback. These are worker measurements of the added screen, excluding the rest of the investigation.

The new local assets occupy about 1.54 GB. During model loading, Transformers warned about start and end token defaults outside a 32,000-token vocabulary. The pinned checkpoint’s text configuration and tokenizer each have 256,000 entries. All 670 unpadded prompts fit within 19 tokens, ended with token 1, and used IDs no larger than 235,306. No prompt ran past the model’s vocabulary or 64-token input. The warning remains visible on this installation.

## Independent review and checks

[Claude’s first review](evidence/photo-screen/claude-review.txt) used the signed-in Claude CLI with tools disabled. The model reported was `claude-haiku-5-5`. It received the 1,876 public test identifiers and per-photo results, secondary ratings, both comparison summaries, training and verification methods, relevant implementation and tests, the check transcript and browser counts. Source photographs, local case files and weights stayed on the Mac. This was an independent reading of the records. Claude did not run the app or rate the photos.

Claude confirmed the main arithmetic and challenged both preservation and the zero-guess objective. Neither was achieved. Important checks on the review follow.

- The larger set has 1,332 total photos, of which **673** are clear and supported. All three old misses are still visible on rows 507, 622 and 880. The reduction in excluded lists and the loss of nine net correct lists both occurred on this same larger set.
- The results identify the first blocking reason. A different rule might also have blocked a view. Thirteen unsupported removals reached the breed check and the remaining one stopped at a clipped facial patch.
- Claude’s proposed extra veto for ties with missing breeds cannot account for the 25 remaining failures. Only one is an unsupported breed. In that case, 1135, the native winner is outside the 19 fitted classes, so the existing tie check already ran without a fitted exemption. The broad check accepted it despite disagreement on the leader.
- A second local audit rechecked all saved case hashes. Of 1,354 hidden results, 860 stopped before breed ranking. All 494 withheld rankings had an empty breed list, no ResNet candidate names and no native winner ID. The review relied on the supplied records for these checks.

The [follow-up review](evidence/photo-screen/claude-thresholds.txt) received the threshold table, run manifests, registration, check totals, remaining failures, code and updated report. Claude withdrew the tie-veto suggestion and advised leaving the cutoffs in place. Two qualifications matter. The threshold totals above combine **both** draws. The group cutoff chosen to catch 834 loses 44 correct lists on 544 and 52 on 1,332. Increasing the dog detection floor also catches 834, at an even higher cost. These figures describe the tested alternatives only.

## Rechecking

[Protocol](evidence/photo-screen/protocol.md) · [Frozen inputs and code](evidence/photo-screen/registration.json) · [544 run](evidence/photo-screen/run-544.json) · [1,332 run](evidence/photo-screen/run-1332.json) · [Browser checks](evidence/photo-screen/browser.csv) · [Tests](evidence/photo-screen/checks.txt)

Run `.venv/bin/python -B docs/evidence/photo-screen/summarize.py` to recompute the summary, breed and change tables using only the published records. For a new local replay, complete [setup](setup.md) and restore the public JPEGs by ID to the corresponding `data/recognition-assessment/public-followup/photos` and `data/recognition-assessment/scout-external/photos` folders. Each source file must match its input manifest. Use a new destination for each run.

```sh
/usr/bin/sandbox-exec -f scripts/offline.sb .venv/bin/python -B scripts/verify_photo_screen.py 544 data/replay-544
/usr/bin/sandbox-exec -f scripts/offline.sb .venv/bin/python -B scripts/verify_photo_screen.py 1332 data/replay-1332
```

The 77 KB [coefficient file](../breedframe/lookalikes.npy) ships with the code. To reproduce the fit, supply the same evaluation images for duplicate checking and both original Oxford archives in a separate working directory. Run `.venv/bin/python -B scripts/fit_photo_screen.py WORKING_DIRECTORY`. It writes a separate matrix and split file there. Floating point differences across hardware can change the byte hash. [Credits and terms](../THIRD_PARTY_NOTICES.md) apply.
