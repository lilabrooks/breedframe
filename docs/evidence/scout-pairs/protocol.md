# Second-dog verification plan

Use the existing app after the [photo screen](../../photo-screen.md) as the baseline. Leave its Apple Vision decisions, input pixels, score floors, prompt margins, lookalike check, recovery rules and ResNet order unchanged. Add one local check which may withhold a ranking, never add one. A previously correct list lost on a clear single-dog photo is a regression. Any guessed names on a group count as a failure. Do not enlarge a quiet sample to manufacture one.

The previous 544 and 1,332 are development and regression sets. The known partly visible dog on row 834 and a clear control on row 82 of the larger set were used to test detector compatibility. Use a frozen RT-DETRv2 R50 checkpoint, a dog win above the model example’s 0.50 cutoff, and spatial separation to distinguish two dogs from duplicate boxes. Fix the implementation before testing the fresh photos. Do not tune cutoffs to improve their result.

## New inputs

Draw without predictions. Use the ascending SHA-256 order of "scout-partials-v1/" plus source ID, before checking for duplicates. Drop unavailable, invalid or matching photos with no replacements. Check normalized pixel hashes and 144-bit difference hashes at distance 12 or less against the prior 51, 544 and 1,332, and within the new set. Also check IDs and exact pixel matches against the fitted and validation split. This does not exclude every related animal or unknown pretraining overlap.

- Open Images test. Require real individual dog annotations, no group-of, inside or depiction flags and largest annotated box covering at least 20% of the image. Take all photos where a smaller annotated dog is truncated. Report separately all photos where only the largest annotated dog is truncated. Take 64 other group photos and 96 single-dog photos with the dog truncated as difficult controls. Truncation is a dataset tag. A second dog need not be the smaller animal. No breed hit rate for these photos.
- Oxford-IIIT Pet test. Exclude older photo IDs first. Take 12 photos per shared breed, eight per absent or incomplete breed and two per cat breed. Rate the 19 shared breeds blind to predictions and reference, using clear single, limited, group or uncertain. Score only clear supported singles for delivered top-three hits. Keep unsupported dogs, incomplete classes and non-dogs separate. The older screen was fit on different examples of these breeds.

## Measures

Run the actual app with one normalized JPEG per isolated case and the rules controller. Check all 544 and 1,332 against the saved pre-change decisions. Run both configurations on new photos. Reopen the saved results and verify the displayed assessment, redaction and both report modes. Check every retained clear match for exact list order. Measure removals by group, clear hits retained and lost, wrong lists, abstentions and new exposures. Record all errors. Check the detector separately on every fresh input, including cases blocked before ranking. Distinguish two-dog detections from guesses prevented by the new check. Report these samples separately. They do not estimate the frequency of such scenes in everyday use.
