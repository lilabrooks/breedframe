# Using Scout

BreedFrame lets you explore computer vision with local models on your Mac. Use Scout to follow a photo from dog detection to a breed comparison. Two classifiers rank breeds, two additional models check for lookalikes, obstructions and other dogs, and a text model chooses the next action. Open the local app after following the [setup instructions](setup.md).

If Scout’s local models aren’t ready, a visible setup panel identifies the missing component and explains how to start it. New investigations and inference actions stay disabled until all required models are available. Choose **Check again** after setup; the page also rechecks automatically. You can still reopen saved cases while the app server is reachable.

## Start with a photo

The workspace starts empty. Choose or drop a JPEG, PNG, or WebP image, then use the upload button to begin. Each file can be up to 12 MiB. **Try a demo photo** provides full-resolution and low-resolution versions of the public Beagle photo; either button starts real local work.

Choose a photo with **only one dog in frame**. Scout uses a [second detector](second-dogs.md) to look for partially visible dogs. A small fragment can still escape detection. If you see another dog at the edge, use a different photo or select a region that leaves the other dog out entirely.

Add up to **3 photos of the same dog**, one at a time. Another angle can provide additional evidence. Mixing photos of different dogs or breeds in one case won't give a reliable comparison, so use **Start a separate case** for each dog. The photo badge counts photos already added; you don't need all 3 to begin.

## Follow the investigation

**Scout’s activity** shows the repeating loop:

1. **Choose an action:** Scout reads the recorded evidence and selects a permitted tool.
2. **Run the tool.** Pixel checks measure size, brightness and detail. On photos that pass those checks, Apple Vision looks for one dog and visible facial features. If the subject checks pass, ViT compares 120 classes and ResNet-50 ranks possible matches on the same photo or selected region. A local image model checks for unsupported lookalikes and possible obstructions. Dark fur can pass if there is sufficient detail around the eyes and nose. [How the screen works](photo-screen.md).
3. **Return evidence:** the tool's result becomes available for Scout's next choice. Scout can continue, request another photo, or finish.

The live banner names the current work and stays visible as you scroll. **View activity** returns to the step cards. Action counts reflect attempts within the per-photo budget, rather than a percentage-complete estimate. Motion respects the system's reduced-motion preference.

The action timeline records which action ran, who chose it, its result, and timing. Expand **Inspect input & result** for the recorded inputs, outputs, and model metadata. **How this works** explains the division between Scout, pixel-quality checks, the vision model, and assessment code. These explanations describe the workflow; they don't expose hidden model reasoning.

## Read the assessment

**Possible visual matches** shows three breeds in ResNet-50 order when Scout can see one dog clearly and both models support the list. Each name gets equal emphasis. The actual breed can still be missing. A saved outcome may remain `inconclusive` when there is too little evidence to name a single breed.

**Photo not suitable** means Scout couldn’t verify one clear dog or enough visible detail. Follow the retake tip. Move closer, keep the eyes and muzzle clear and use even light on the face. You can select one dog from a group. The selection must pass its own checks.

**No reliable breed match** can appear even for a clear dog. The models may disagree, have weak evidence or lack the breed. Try a different angle. Scout can still mistake an unfamiliar dog for a similar breed.

Older saved cases may ask **Is one real dog clearly visible?** Confirmation applies only to that recorded view. New assessments do not offer a confirmation shortcut around failed checks.

A **visual match** needs a finished assessment, one clear detected subject, a leading ViT score of at least 0.5, a lead of at least 0.15 over the next class, a complete label and no disagreement between usable views. These thresholds are uncalibrated. The detector can mistake a statue for a dog or miss a real one.

Open **See breed rankings and model scores** for the recorded list. ResNet-50 keeps the original scores across all classes. The scores do not estimate breed probability or ancestry. [Current screenshots](screenshots/README.md) show both a tentative list and a rejected group photo.

Use **Compare photos and raw guesses** to review earlier views or a region alongside the original. Only usable views contribute to comparison. If they disagree, Scout withholds a breed. A crop and its parent still count as one photo.

**Notes and assessment details** shows the recorded outcome. Older saved rankings without a subject check remain available for inspection. Reopening a case does not rerun any model or rewrite its history. See [findings](findings.md) for the limits of the evidence.

Scout checks every follow-up and selected region before ranking it. If it misses the dog or cannot locate facial features, Scout can try once more with extra space around the photo. The breed models still see your original photo or selection. A recovered view can show three possibilities but cannot produce a single-breed headline. If Scout reports that the local dog detector was unavailable, [check the detector setup](setup.md#when-scout-is-unavailable) before trying another photo.

## Start over or manage saved cases

| Control | Effect |
|---|---|
| **Clear all** | Returns to an empty workspace, with no default dog photo. Saved cases remain available. |
| **Start a separate case** | Starts an empty workspace for another dog while keeping previous cases. |
| **Saved cases** | Expands the local history so you can reopen a case and its assessment. Collapsed by default. |
| **Delete this case** | Permanently deletes the current inactive case and its stored photos and reports after confirmation. |
| **Clear saved cases** | Permanently deletes all cases in the browser store, including the current saved case, after confirmation. This also removes their photos and reports. |

Reset and deletion controls wait for active work to stop. **Clear saved cases** applies to the whole browser store, including entries beyond the displayed recent list. CLI and evaluation stores are separate. There is no undo for deletion.

## Continue, inspect a region, or recover

- **Follow-up requests:** supply another view of the same dog when Scout asks. If you can't, use **I can’t provide another photo** to close the stopped case with its available evidence. Completed cases can also accept another photo within the limit.
- Expand **Select one dog**. If Scout suggests a box, check that the ears, face, body and paws are inside. Draw a new box or edit its percentage bounds, then choose **Analyze selected region**. With no detection or several detections you choose the subject from scratch. Scout checks the selected pixels again. One selection per photo uses the remaining action budget.
- **Direct classifier guesses** is available only when the whole photo already has visible matches. This separate ViT comparison never changes the assessment.
- **Cancellation and retry:** **Cancel investigation** waits for the current bounded call to return and retains completed observations. Where offered, **Retry remaining actions** keeps the attempts and time already consumed. A connection-loss message means progress can't currently be confirmed; reconnect before deciding what to do next.
- **Download assessment** uses the same decision as the headline. **Download assessment with all guesses** includes rankings from usable views. **Open execution record** shows the saved JSON. New rejected views do not store breed names.

The default budget is 6 attempts and 240 seconds per photo. See [development and runtime limits](development.md#runtime-limits) for failure handling and storage details.
