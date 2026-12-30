"""Pinned ResNet-50 suggestions, separate from the ViT report and its score thresholds."""

from functools import lru_cache
from hashlib import file_digest
import math

from .config import ROOT

RESNET_DIR = ROOT / "models/resnet50-candidate"
RESNET_MODEL = "microsoft/resnet-50"
RESNET_REVISION = "34c2154c194f829b11125337b98c8f5f9965ff19"
RESNET_FILES = {
    "config.json": "a1be0f56d516d0b55f9844ce0fbfe5fb359195cba6c6c102d41ae6c202c84d5e",
    "preprocessor_config.json": "fd575b890da5a949493e1d1e7a70bfcb9e4b99fe444004d2dbfa253add254741",
    "model.safetensors": "9c6061af1f450bb0847e529fd742aa5066017be379c71bbf5546b198e5b13a1e",
}
# Reviewed for this exact ImageNet mapping. Excludes wolves, wild canids and other objects.
DOG_IDS = range(151, 269)
MATCH_LIMIT = 3


@lru_cache(maxsize=12)
def _digest(path, inode, size, modified, changed):
    # Health polling should not reread the weights unless the file changed.
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_resnet(directory=RESNET_DIR):
    for name, expected in RESNET_FILES.items():
        path = directory / name
        stat = path.stat()
        if _digest(path, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != expected:
            raise ValueError(f"Unexpected ResNet-50 {name}. Run scripts/setup.sh.")


def breed_suggestions(scores, labels):
    """Keep native ranks and scores from the full 1,000-class softmax."""
    if len(scores) != 1000 or not all(math.isfinite(s) and 0 <= s <= 1 for s in scores):
        raise ValueError("Invalid ResNet-50 output.")
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    first = order[0]
    result = dict(
        model=RESNET_MODEL,
        revision=RESNET_REVISION,
        native_top_id=first,
        native_top_score=scores[first],
        candidates=[],
    )
    # Filtering first would manufacture a dog list for every image.
    if any(i not in DOG_IDS and scores[i] == scores[first] for i in order):
        return result
    for rank, i in enumerate(order, 1):
        if i in DOG_IDS:
            result["candidates"].append(
                dict(class_id=i, label=labels[i].split(",")[0].strip(), score=scores[i], native_rank=rank)
            )
            if len(result["candidates"]) == 5:
                break
    return result


def usable_suggestions(result):
    """A stored suggestion list must start at the native winner, without missing or repeated breeds."""
    if (
        not isinstance(result, dict)
        or result.get("model") != RESNET_MODEL
        or result.get("revision") != RESNET_REVISION
    ):
        return False
    breeds = result.get("candidates")
    if not isinstance(breeds, list) or len(breeds) < MATCH_LIMIT:
        return False
    seen = set()
    rank = 0
    for breed in breeds:
        if not isinstance(breed, dict):
            return False
        i, position = breed.get("class_id"), breed.get("native_rank")
        if (
            type(i) is not int
            or i not in DOG_IDS
            or i in seen
            or type(position) is not int
            or position <= rank
        ):
            return False
        if not isinstance(breed.get("label"), str) or not breed["label"].strip():
            return False
        if type(breed.get("score")) not in (int, float) or not 0 <= breed["score"] <= 1:
            return False
        rank = position
        seen.add(i)
    return (
        breeds[0]["native_rank"] == 1
        and breeds[0]["class_id"] == result.get("native_top_id")
        and breeds[0]["score"] == result.get("native_top_score")
        and all(a["score"] >= b["score"] for a, b in zip(breeds, breeds[1:]))
    )


def breed_key(candidate):
    # The two label maps use different class IDs and separators.
    return candidate["label"].casefold().replace("-", "_").replace(" ", "_")


def supported_breed(output, *, strong_face, allow_pair_at_floor=True):
    """Abstain on weak or unfamiliar evidence, even when both models name dogs.

    Heuristics for the pinned models. Neither model can prove a breed is in
    its vocabulary. Never combine scores or reorder the ResNet suggestions.
    """
    suggestions = output.get("suggestions")
    vit = output.get("candidates", [])
    if not usable_suggestions(suggestions) or len(vit) < 2:
        return False
    for candidate in vit[:2]:
        if candidate.get("unresolved_label") or not candidate.get("label"):
            return False
        score = candidate.get("score")
        if type(score) not in (int, float) or not 0 <= score <= 1:
            return False
    winner, runner = vit[0]["score"], vit[1]["score"]
    score = suggestions["native_top_score"]
    if winner <= runner or score < 0.90:
        return False
    first, second = map(breed_key, vit[:2])
    lead, next_breed = map(breed_key, suggestions["candidates"][:2])
    if first == lead and (winner >= 0.20 or (score >= 0.98 and winner >= 2 * runner)):
        return True
    # With a strong face, the exact ordered pair can corroborate a close
    # ViT race. Recovered views still need the original 0.98 for this path.
    return strong_face and (
        ((allow_pair_at_floor or score >= 0.98) and (first, second) == (lead, next_breed))
        or (score >= 0.995 and lead in (first, second))
    )
