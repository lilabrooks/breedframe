# Screenshots

## Current Scout interface

These Playwright captures were taken on December 30, 2026 in the running local app. They show two public cases from the [second dog evaluation](../second-dogs.md). The evaluation used the actual vision models with the deterministic rules controller choosing actions. Opening the saved results in a separate case store kept personal photos out of the browser.

| Capture | Browser viewport | What it shows |
|---|---:|---|
| [Workspace](scout-workspace.png) | 1200 × 803 | A beagle beside flowers, the activity panel and the first inspection result. Scout is waiting for a follow-up. |
| [Possible matches](scout-matches.png) | 1200 × 730 | The whole-photo assessment lists Beagle, Walker hound and English foxhound while asking for another view. |
| [Retake](scout-retake.png) | 1200 × 762 | A second hound enters at the upper right. Scout shows **Photo not suitable** and withholds all breed names. |
| [Narrow assessment](scout-mobile.png) | 390 × 861 | The same beagle suggestions stack vertically in a narrow desktop browser window. |

The two desktop assessment views show **Select one dog** expanded. The box is an editable starting point. No region was submitted. The second hound still overlaps the box, so another photo would be a better choice. The narrow capture checks layout only.

### Source photos and license

The photographs come from the [Oxford-IIIT Pet Dataset](https://www.robots.ox.ac.uk/~vgg/data/pets/) by O. M. Parkhi, A. Vedaldi, A. Zisserman and C. V. Jawahar. The original image owners retain copyright. The app converts photos to RGB, scales them for display and overlays the selection guide when the editor is open.

- `beagle_77.jpg` is row 219 in the [723-photo manifest](../evidence/scout-pairs/inputs.csv) and [results](../evidence/scout-pairs/fresh.csv).
- `basset_hound_48.jpg` is row 834 in the [1,332-photo manifest](../evidence/scout-external/inputs.csv) and [results](../evidence/scout-pairs/1332.csv).

The four current screenshots are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The application code is licensed separately under [MIT](../../LICENSE).

## Scout interface before subject checks

These captures show the running application on 2026-09-12, using the public full-resolution Beagle demo with real Qwen3 4B and ViT calls. Both use a 1280 × 720 browser viewport. The screenshot instance used a separate temporary case store, leaving the user's saved cases untouched.

| Capture | Purpose |
|---|---|
| [scout-working.png](scout-working.png) | Earlier README overview of the vision-model call in progress, with Scout's step cards, live banner, and photo evidence. |
| [scout-assessment.png](scout-assessment.png) | Historical display of the completed demo's top visual match, 17.5% model score, alternative rankings, and tentative-match explanation. |

Both images come from the same local demo case, `820aa93206c64d5abdae181a2f4ed332`. The recorded path was image inspection, breed classification, then assessment. The captures show real UI states and results, with no fabricated progress or scores. This documentation run isn't an accuracy evaluation and doesn't alter the saved experiment results.

Preserve these files when refreshing the interface screenshots. Use a separate case store with public inputs and record the date, source and capture context here.

## Historical evidence

The files below preserve earlier interfaces. They are retained for experiment and verification provenance, and aren't current product screenshots. Their bytes are listed in the [baseline-preservation record](../evidence/controller-comparison/baseline-preservation.json).

| Capture | Historical role |
|---|---|
| [comparison-v2.png](comparison-v2.png) | Desktop evidence and region comparison referenced by the v2 results and product review. |
| [comparison-mobile-v2.png](comparison-mobile-v2.png) | The 390-pixel mobile view from the same v2 browser verification. |
| [paused.png](paused.png) | Earlier desktop request for a follow-up photo. Retired from current usage documentation. |
| [resumed.png](resumed.png) | Earlier desktop request/resume demonstration. Retired from current usage documentation. |
| [mobile.png](mobile.png) | The earlier paused state at 390 pixels. Retired from current usage documentation. |

The earlier desktop captures used a 1280-pixel viewport. The [original verification record](../evidence/verification.json) maps the paused, resumed, and mobile images to their recorded cases. Historical screenshots and model experiment records remain unchanged.

## Historical photo attribution and license

The historical demo uses a beagle photograph by [sannse](https://commons.wikimedia.org/wiki/File:Beagle_600.jpg), licensed [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). It is displayed at a different size inside the application. The low-resolution demo resizes it to 48×32 pixels.

The historical screenshot PNGs retain their CC BY-SA 3.0 license.
