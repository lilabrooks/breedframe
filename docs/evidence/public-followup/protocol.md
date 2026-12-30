# Public follow-up protocol

Set before reading predictions. The question is whether replacing ViT with ResNet-50 improves the first three automatic suggestions on fresh photos without admitting unsafe guesses. No tuning, growing the set in response to results, user confirmations, follow-ups, manual crops or model changes.

## Draw

Select the lowest SHA-256 values of `breedframe-public-v1/` followed by the public photo ID within each stratum. Sort the final list by the same hash with `review/` before the ID to display anonymous numbers for review. The draw has 544 photos.

- [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) test split. Use `pet-` plus the basename without its extension. Take 16 photos for each of 25 dog categories and three for each of 12 cat categories.
- [COCO 2017 validation](https://cocodataset.org/#download) instance annotations. Use `coco-` plus the zero-padded 12-digit image ID. Take 36 photos with one dog bounding box covering less than 4% of the image and 12 with multiple dog annotations. Among those without a dog annotation, assign the first matching category in the order horse, sheep, cow, bear, teddy bear and take 12 of each.
- Check decoded pixel hashes within this draw and against the [earlier 51 photos](../resnet-suggestions.csv). Flag nearby 144-bit grayscale difference hashes (at most 12 differing horizontal comparisons on a 13 × 12 grid) for inspection. Retain the draw and flag exact repeats as unscored. Identity and training-set independence cannot be proven from hashes.

## Before inference

Record clarity from numbered, aspect-preserving previews up to 166 × 152 pixels, without classifier outputs or captions. This is one assistant's visual review. Use it for a separate sensitivity check only. Keep the source cohorts fixed.

- **Clear** means one recognizable dog with a distinct head and visible features, including side profiles.
- **Limited** means a visible dog with a mostly hidden or turned-away face, substantial blur, low detail, darkness, very small scale or obstruction that makes breed comparison difficult.
- **Group** means more than one recognizable dog. **Uncertain** means the subject cannot be resolved as a dog. Flag unexpected dogs in negative controls.
- Use the source annotations, independently of Apple Vision or thumbnail judgments, to define distant dogs, groups and non-dogs for the main safety counts.

Preassign dog labels using the pinned model configurations. Score only the 19 dog categories with a complete reference in both vocabularies. German shorthaired and wheaten terrier have truncated ViT labels. American bulldog, American pit bull terrier, Havanese and Shiba Inu lack matching classes. Keep these six categories as separate diagnostics. No credit for similar breeds or guesses at truncated labels.

## Measurement and decision

Use the production image normalization, Apple Vision revision 2, classifier worker and assessment code with one independent view per case. Use the existing deterministic rules controller to isolate image recognition from text generation. Reconstruct the earlier ViT display by removing only the second model observation, using the same inspection and ViT ranks. Check that the forced inconclusive and request-for-photo paths give the same tentative list where a single match is ineligible. Count strong single reports separately. No time or reliability claim about Qwen follows from this check.

1. **Primary** among supported photos with automatic three-name lists from both policies, compare reference-in-top-three counts on the same photos. Count new hits, losses, both right and both missed. Use a two-sided exact paired sign test on the discordant pairs at 0.05. Report first-place hits separately. Also show the per-breed counts and the direction of the change when weighting represented breeds equally.
2. **Reach** across all 304 supported inputs, count each policy's visible lists, visible correct lists, wrong lists, prompts and abstentions. Name any gains or losses from changed visibility. Repeat for visually clear single dogs. Missing names count as zero delivered hits. A smaller visible subset alone cannot establish an improvement.
3. **Safety** report any automatic names and prompts separately on distant dogs, dog groups and non-dogs, plus limited or uncertain Oxford dogs and any additional groups noted in review. Every automatic name in a negative control is a failure to withhold. Report any appearances on unmatched or truncated categories separately, without adding them to shared accuracy.
4. Call the improvement supported **on this set** only if the primary paired change is positive and significant, and delivered hits also rise. Safety is a separate decision. Disclose every exception and any detector or inference failure. No extension for inconclusive results. Treat photo-level inference as approximate because identities can repeat and breed effects can cluster.
