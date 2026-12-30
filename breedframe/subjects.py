"""Local subject checks on normalized images, before any breed ranking."""

import io
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .config import ROOT
from .images import inspect_image, measure_pixels

HELPER = ROOT / ".runtime/detect-dogs"
SOURCE = ROOT / "scripts/detect_dogs.swift"
DETECTION_TIMEOUT = 8
# The original threshold still governs single matches and saved pre-pose cases.
# Tentative lists also require facial detail and support from both breed models.
MIN_AUTO_DOG_SCORE = 2 / 3
MIN_TENTATIVE_DOG_SCORE = 0.55
MIN_LANDMARK = 0.6
STRONG_LANDMARK = 0.8
MIN_SUBJECT_PIXELS = 112  # Half the 224-pixel model input. The source still needs 160.


def detect_dogs(source: Path | bytes, timeout: float) -> list | None:
    """None means the detector could not run. An empty list is a completed check."""
    if sys.platform != "darwin" or timeout <= 0:
        return None

    def run(**pixels):
        return subprocess.run(
            [str(HELPER)],
            **pixels,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=True,
        )

    try:
        if HELPER.stat().st_mtime_ns <= SOURCE.stat().st_mtime_ns:
            return None
        if isinstance(source, bytes):
            result = run(input=source)
        else:
            with source.open("rb") as pixels:
                result = run(stdin=pixels)
        dogs = json.loads(result.stdout)
        if not isinstance(dogs, list):
            return None
        for dog in dogs:
            if not isinstance(dog, dict):
                return None
            b, score = dog.get("box"), dog.get("score")
            if type(score) not in (int, float) or not 0 <= score <= 1:
                return None
            if not isinstance(b, list) or len(b) != 4 or any(type(n) not in (int, float) for n in b):
                return None
            if not (0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1):
                return None
        if len(dogs) == 1:
            if type(dogs[0].get("multiplePoses", False)) is not bool:
                return None
            face = dogs[0].get("face")
            if not isinstance(face, list) or len(face) not in (0, 5):
                return None
            for point in face:
                if not isinstance(point, list) or len(point) not in (0, 3):
                    return None
                if any(type(v) not in (int, float) or not 0 <= v <= 1 for v in point):
                    return None
        return dogs
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _retry_detection(image, original, deadline):
    """Give Vision extra context once. Only coordinates return to the original image."""
    width, height = image.size
    dx, dy = round(width * 0.20), round(height * 0.20)
    with io.BytesIO() as data:
        with ImageOps.expand(image, border=(dx, dy), fill=(128, 128, 128)) as padded:
            w, h = padded.size
            padded.save(data, format="PNG", compress_level=1)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        dogs = detect_dogs(data.getvalue(), remaining)
    if dogs is None:
        return None
    if len(dogs) != 1 or dogs[0]["score"] < MIN_TENTATIVE_DOG_SCORE or dogs[0].get("multiplePoses"):
        return []
    dog = dogs[0]

    def project(x, y):
        return (x * w - dx) / width, (y * h - dy) / height

    left, top, right, bottom = dog["box"]
    left, top = project(left, top)
    right, bottom = project(right, bottom)
    left, top, right, bottom = max(0, left), max(0, top), min(1, right), min(1, bottom)
    if left >= right or top >= bottom:
        return []
    box = [left, top, right, bottom]
    score = dog["score"]
    if original:
        # Do not switch dogs or replace the first detection with a stronger one.
        x1, y1, x2, y2 = original["box"]
        overlap = max(0, min(right, x2) - max(left, x1)) * max(0, min(bottom, y2) - max(top, y1))
        union = (right - left) * (bottom - top) + (x2 - x1) * (y2 - y1) - overlap
        if overlap < 0.50 * union:
            return []
        box, score = original["box"], original["score"]

    face = []
    for point in dog.get("face", []):
        if not point:
            face.append([])
            continue
        x, y = project(*point[:2])
        face.append([x, y, point[2]] if 0 <= x <= 1 and 0 <= y <= 1 else [])
    return [dict(box=box, score=score, face=face)]


def inspect_face(image, dog, *, allow_partial_contrast=True):
    """Visibility proxy for a single pose. Retain measurements, not landmark coordinates."""
    left, top, right, bottom = dog["box"]

    def confidence(point):
        if point and left <= point[0] <= right and top <= point[1] <= bottom:
            return point[2]
        return 0

    face = dog.get("face")
    if not face or dog.get("multiplePoses"):
        return {}, "face_unverified"

    def location(point):
        return point[0] * image.width, point[1] * image.height

    nose, *rest = face
    eyes, ears = rest[:2], rest[2:]
    score = min(confidence(nose), max(map(confidence, eyes)))
    if score >= MIN_LANDMARK:
        points = [nose, *(eye for eye in eyes if confidence(eye) >= MIN_LANDMARK)]
        mode = "nose_eye"
    else:
        # In profile the muzzle can be missed. Require strong points on the same side.
        score, eye, ear = max(
            (min(confidence(eye), confidence(ear)), eye, ear) for eye, ear in zip(eyes, ears)
        )
        if score < STRONG_LANDMARK:
            return {}, "face_unverified"
        # Widely spaced eyes with a missing muzzle suggest an obstruction.
        # On a profile Vision can return two nearly coincident eye estimates.
        if min(map(confidence, eyes)) >= MIN_LANDMARK and math.dist(*map(location, eyes)) > (
            math.dist(location(eye), location(ear)) / 4
        ):
            return {"possible_obstruction": True}, "face_unverified"
        points, mode = [eye, ear], "eye_ear"

    pixels = list(map(location, points))
    span = max(math.dist(a, b) for a in pixels for b in pixels)
    fraction = span / min(image.size)
    metrics = dict(mode=mode, score=score, span=round(span, 2), fraction=round(fraction, 4))
    if len(points) < 3:
        metrics["partial_view"] = True
    elif all(confidence(point) >= STRONG_LANDMARK for point in points):
        metrics["strong_features"] = True
    if span < 24 or fraction < 0.07:
        return metrics, "small_subject"

    # A nose and one eye can also be the visible half of a face cut off
    # by the frame. Don't accept a landmark patch that crosses the edge.
    radius = span * 0.18
    if any(min(x, y, image.width - x, image.height - y) < radius for x, y in pixels):
        return dict(metrics, possible_obstruction=True, clipped_landmark=True), "face_unverified"

    # Sample the face itself. A bright background can mask shadow and a dark
    # coat can still have contrast around every landmark.
    def patch(x, y, radius):
        bounds = (
            max(0, int(x - radius)),
            max(0, int(y - radius)),
            min(image.width, int(x + radius + 1)),
            min(image.height, int(y + radius + 1)),
        )
        return np.asarray(image.crop(bounds).convert("L"))

    cx, cy = np.mean(pixels, axis=0)
    brightness = float(np.median(patch(cx, cy, span / 2)))
    samples = [patch(x, y, radius) for x, y in pixels]
    contrasts = [float(sample.std()) for sample in samples]
    metrics.update(median_luminance=brightness, min_contrast=round(min(contrasts), 2))
    if brightness < 40 or (not 50 <= brightness <= 225 and min(contrasts) < 20):
        # A single dark patch can veto a visible dark coat. Require both
        # patches for a profile, or at least two of three for a frontal face.
        majority = sum(value >= 20 for value in contrasts) > len(contrasts) / 2
        if allow_partial_contrast and 40 <= brightness < 50 and majority:
            metrics["contrast_recovered"] = True
        elif (
            allow_partial_contrast
            and 16 <= brightness < 50
            and fraction >= 0.10
            and metrics.get("strong_features")
            and min(contrasts) >= 15
            and all(
                np.ptp(np.percentile(sample, [10, 90])) >= max(12, 0.5 * np.median(sample))
                for sample in samples
            )
        ):
            # Look for contrast relative to the coat in *each* eye and
            # muzzle patch. Sparse highlights alone cannot satisfy this.
            metrics["dark_detail_recovered"] = True
        else:
            return metrics, "face_exposure"
    if max(contrasts) < 5:
        return metrics, "face_unverified"
    if fraction < 0.10 and brightness < 80:
        return metrics, "small_subject"
    return metrics, None


def _check_dogs(image, dogs, *, retry=False):
    boxes = [dog["box"] for dog in dogs]
    detection = dict(
        status="checked",
        detector="Apple Vision",
        revision=2,
        boxes=boxes,
        screen_required=True,
        count_required=True,
    )
    if len(boxes) != 1:
        return detection, ["multiple_dogs" if boxes else "no_dog_detected"]

    detection["dog_score"] = dogs[0]["score"]
    detection["pose_revision"] = 1
    if detection["dog_score"] < MIN_TENTATIVE_DOG_SCORE:
        return detection, ["no_dog_detected"]
    left, top, right, bottom = boxes[0]
    bounds = (
        math.floor(left * image.width),
        math.floor(top * image.height),
        math.ceil(right * image.width),
        math.ceil(bottom * image.height),
    )
    subject = measure_pixels(image.crop(bounds), min_pixels=MIN_SUBJECT_PIXELS)
    detection["subject"] = subject
    flags = ["subject_" + flag for flag in subject["quality_flags"]]
    if min(right - left, bottom - top) < 0.25:
        flags.append("small_subject")
    if not flags:
        detection["face"], issue = inspect_face(image, dogs[0], allow_partial_contrast=not retry)
        if issue:
            flags.append(issue)
    return detection, flags


def inspect_subject(path: Path, timeout: float) -> dict:
    deadline = time.monotonic() + min(timeout, DETECTION_TIMEOUT)
    inspection = inspect_image(path)
    if inspection["quality_flags"]:
        inspection["detection"] = {"status": "skipped"}
        return inspection

    def unavailable():
        return dict(inspection, detection={"status": "unavailable"}, quality_flags=["detector_unavailable"])

    dogs = detect_dogs(path, deadline - time.monotonic())
    if dogs is None or time.monotonic() >= deadline:
        return unavailable()
    with Image.open(path) as image:
        detection, flags = _check_dogs(image, dogs)
        # Only missing points qualify. Detail failures, signs of obstruction
        # and multiple animals cannot be rescued by padding.
        missing_face = (
            flags == ["face_unverified"] and not detection["face"] and not dogs[0].get("multiplePoses")
        )
        if not dogs or missing_face:
            reason = flags[0]
            retry = _retry_detection(image, dogs[0] if dogs else None, deadline)
            if retry is None or time.monotonic() >= deadline:
                return unavailable()
            if retry:
                detection, flags = _check_dogs(image, retry, retry=True)
            detection["retry_reason"] = reason
    return dict(inspection, detection=detection, quality_flags=flags)


def single_subject(detection):
    return bool(detection and detection.get("status") == "checked" and len(detection.get("boxes", [])) == 1)


def clear_detection(detection):
    if not single_subject(detection):
        return False
    score = detection.get("dog_score")
    return type(score) in (int, float) and MIN_AUTO_DOG_SCORE <= score <= 1


def can_rank_photo(inspection):
    detection = inspection.get("detection")
    return bool(not inspection["quality_flags"] and single_subject(detection) and detection.get("face"))
