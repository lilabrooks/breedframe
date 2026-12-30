"""Withhold guesses when a second dog is localized independently of the first one."""

from math import isfinite

from .config import ROOT
from .suggestions import _digest

COUNTER_MODEL = "PekingU/rtdetr_v2_r50vd"
COUNTER_REVISION = "282494075698cab9faa1096ae26856890030c817"
COUNTER_DIR = ROOT / "models/rtdetr-v2"
COUNTER_FILES = {
    "config.json": "d754c04c9a4c6d015d8393fa2dae4c63f4a9f0ba173c3d1a66e55cff59d8f060",
    "preprocessor_config.json": "cd38cd59999e7a95d68e487fbe5132df3d4e5c32a0836add57e6126ba0c4eaf1",
    "model.safetensors": "3331d977dbc0c7a6cdae9ec0b0b6ad156eb6720d65b7cf0fa710dcc541d88d71",
}
DOG_LABEL = 16  # This checkpoint's contiguous mapping, not the COCO category ID.


def verify_counter(directory=COUNTER_DIR):
    for name, expected in COUNTER_FILES.items():
        path = directory / name
        stat = path.stat()
        if _digest(path, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != expected:
            raise ValueError(f"Unexpected RT-DETRv2 {name}. Run scripts/setup.sh.")


def _distinct(a, b):
    """Ignore overlapping proposals or nested head/body boxes with similar centers."""
    x, y, w, h = a
    u, v, s, t = b
    if abs(x - u) < 0.25 * max(w, s) and abs(y - v) < 0.25 * max(h, t):
        return False
    overlap_x = max(0, min(x + w / 2, u + s / 2) - max(x - w / 2, u - s / 2))
    overlap_y = max(0, min(y + h / 2, v + t / 2) - max(y - h / 2, v - t / 2))
    intersection = overlap_x * overlap_y
    return intersection < 0.5 * (w * h + s * t - intersection)


def other_dogs(boxes, subject):
    """Return potential other dogs in score order, never just the visible edges of a box."""
    for box in boxes:
        if len(box) != 4 or not all(isfinite(x) and 0 <= x <= 1 for x in box) or min(box[2:]) <= 0:
            raise ValueError("Invalid dog box.")
    if not boxes:
        return []
    primary = boxes[0]
    cx, cy, w, h = primary
    regions = []
    for other in boxes[1:]:
        if not _distinct(primary, other):
            continue
        x, y, width, height = other
        # If both detectors put this center on the main dog, it could
        # simply be another box around its head or hindquarters.
        if subject and abs(cx - x) <= w / 2 and abs(cy - y) <= h / 2:
            left, top, right, bottom = subject
            if left <= x <= right and top <= y <= bottom:
                continue
        if any(not _distinct(previous, other) for previous in regions):
            continue
        regions.append(other)
        if len(regions) == 3:
            break
    return regions


def has_second_dog(image, boxes, subject, real_dog):
    for x, y, w, h in other_dogs(boxes, subject):
        left = max(0, int((x - w / 2) * image.width))
        top = max(0, int((y - h / 2) * image.height))
        right = min(image.width, round((x + w / 2) * image.width))
        bottom = min(image.height, round((y + h / 2) * image.height))
        if left < right and top < bottom:
            with image.crop((left, top, right, bottom)) as region:
                if real_dog(region):
                    return True
    return False


def counter_issue(result):
    if (
        not isinstance(result, dict)
        or result.get("revision") != COUNTER_REVISION
        or type(result.get("multiple")) is not bool
    ):
        return "face_unverified"
    return "multiple_dogs" if result["multiple"] else None


class DogCounter:
    """A second spatial check. No crop selection, breed predictions or stored coordinates."""

    def __init__(self, device):
        from transformers import AutoImageProcessor, AutoModelForObjectDetection

        verify_counter()
        self.processor = AutoImageProcessor.from_pretrained(COUNTER_DIR, local_files_only=True, backend="pil")
        model, info = AutoModelForObjectDetection.from_pretrained(
            COUNTER_DIR, local_files_only=True, use_safetensors=True, output_loading_info=True
        )
        if any(info.get(k) for k in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
            raise ValueError("Unexpected dog detector weights.")
        if model.config.id2label.get(DOG_LABEL) != "dog" or not model.config.use_focal_loss:
            raise ValueError("Unexpected dog detector configuration.")
        self.model = model.eval().to(device)
        self.device = device

    def check(self, image, subject, real_dog):
        import torch

        pixels = self.processor(images=image, return_tensors="pt").pixel_values
        fallback = False
        with torch.inference_mode():
            try:
                prediction = self.model(pixel_values=pixels.to(self.device))
            except RuntimeError:
                if self.device != "mps":
                    raise
                self.device = "cpu"
                self.model.to("cpu")
                torch.mps.empty_cache()
                fallback = True
                prediction = self.model(pixel_values=pixels)
            logits = prediction.logits[0].float().cpu()
            boxes = prediction.pred_boxes[0].float().cpu()
            if (
                logits.shape != (300, 80)
                or boxes.shape != (300, 4)
                or not torch.isfinite(logits).all()
                or not torch.isfinite(boxes).all()
            ):
                raise ValueError("Invalid dog detector output.")
            # The model's example uses sigmoid confidence > 0.50. A positive
            # logit is equivalent. Require dog to be the unique winning label.
            best, labels = logits.topk(2, dim=1)
            mask = (labels[:, 0] == DOG_LABEL) & (best[:, 0] > 0) & (best[:, 0] > best[:, 1])
            dogs = boxes[mask][best[mask, 0].argsort(descending=True)]
            return dict(
                revision=COUNTER_REVISION,
                multiple=has_second_dog(image, dogs.tolist(), subject, real_dog),
                device=self.device,
                fallback=fallback,
            )
