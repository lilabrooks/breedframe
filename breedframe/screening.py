"""A local veto for unfamiliar dogs and obstructed views. Never supplies names to Scout."""

import numpy as np

from .config import ROOT
from .suggestions import DOG_IDS, _digest

SCREEN_DIR = ROOT / "models/siglip2-base"
SCREEN_MODEL = "google/siglip2-base-patch16-224"
SCREEN_REVISION = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
LOOKALIKES = ROOT / "breedframe/lookalikes.npy"
WEIGHTS_SHA256 = "a0e6184f55a5da483354e9862a45da281fc2c40aedd65a66124244fa0038ac47"
SCREEN_FILES = {
    "config.json": "fe8b5fe6d5734360678fd71c11c21e1ea3364bd8598d34295d9206335973ffd7",
    "preprocessor_config.json": "9b36b57ebaf20f09bf4c22100ccc21877ea6bfe5aead0c00c59f8af8ccefacfc",
    "model.safetensors": "612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b",
    "tokenizer.json": "cb9140fae3ac5122c972d37adf83e1248471a38147ad76f8215c8872c6fd8322",
    "special_tokens_map.json": "baec30ea10906f16adb8c18af7a34023002c1746542612b8b41c9f09e1351351",
    "tokenizer_config.json": "14afe629fe4959b9e0d51e1852b8d9f7ad074f90a1a7125a4fcdd17f06e78fc8",
}

# ResNet classes without a complete matching ViT label. They still compete as negatives.
UNSHARED = {155, 165, 188, 202, 205, 206, 210, 251}
# ResNet IDs corresponding to the 19 supported classes in the fitted classifier.
# Its output cannot compare an unseen candidate with one of its six negatives.
FITTED = {151, 152, 161, 162, 179, 187, 199, 212, 219, 237, 242, 247, 254, 255, 256, 257, 258, 259, 261}
# Expand abbreviated or ambiguous ImageNet names only in the private text prompts.
ALIASES = {
    152: "japanese chin",
    154: "pekingese",
    156: "blenheim cavalier king charles spaniel",
    161: "basset hound",
    164: "bluetick coonhound",
    166: "treeing walker coonhound",
    168: "redbone coonhound",
    179: "staffordshire bull terrier",
    191: "airedale terrier",
    192: "cairn terrier",
    194: "dandie dinmont terrier",
    195: "boston terrier",
    199: "scottish terrier",
    204: "lhasa apso",
    210: "german shorthaired pointer",
    216: "clumber spaniel",
    217: "english springer spaniel",
    224: "belgian sheepdog groenendael",
    225: "belgian malinois",
    227: "australian kelpie",
    240: "appenzeller sennenhund",
    241: "entlebucher mountain dog",
    243: "bullmastiff",
    248: "american eskimo dog",
    249: "alaskan malamute",
    255: "leonberger",
    260: "chow chow",
    262: "brussels griffon",
    263: "pembroke welsh corgi",
    264: "cardigan welsh corgi",
    268: "xoloitzcuintli",
}
# Include close relatives, other common breeds, crosses and wild canids. This is a finite
# negative vocabulary, not a claim to recognize every unknown breed.
OUTSIDE = (
    "akita",
    "alaskan klee kai",
    "american bulldog",
    "american bully",
    "american foxhound",
    "american hairless terrier",
    "american pit bull terrier",
    "american water spaniel",
    "anatolian shepherd",
    "australian cattle dog",
    "australian shepherd",
    "australian stumpy tail cattle dog",
    "barbet",
    "bearded collie",
    "beauceron",
    "belgian tervuren",
    "bergamasco sheepdog",
    "bichon frise",
    "black russian terrier",
    "black mouth cur",
    "boerboel",
    "bolognese",
    "boykin spaniel",
    "bull terrier",
    "cane corso",
    "catahoula leopard dog",
    "chinese crested",
    "chinese shar pei",
    "coton de tulear",
    "dachshund",
    "dogo argentino",
    "dogue de bordeaux",
    "dutch shepherd",
    "english bulldog",
    "english mastiff",
    "english shepherd",
    "eurasier",
    "field spaniel",
    "finnish lapphund",
    "finnish spitz",
    "fox terrier smooth coat",
    "german pinscher",
    "german wirehaired pointer",
    "glen of imaal terrier",
    "goldendoodle",
    "greyhound",
    "havanese",
    "hungarian puli",
    "icelandic sheepdog",
    "irish red and white setter",
    "jack russell terrier",
    "japanese spitz",
    "jindo",
    "kai ken",
    "kangal",
    "karelian bear dog",
    "labradoodle",
    "lagotto romagnolo",
    "lowchen",
    "manchester terrier",
    "maremma sheepdog",
    "miniature american shepherd",
    "miniature bull terrier",
    "mudi",
    "neapolitan mastiff",
    "nova scotia duck tolling retriever",
    "old english bulldog",
    "pharaoh hound",
    "pit bull",
    "pit bull mix",
    "plott hound",
    "pointer",
    "poodle mix",
    "portuguese water dog",
    "presa canario",
    "rat terrier",
    "russell terrier",
    "schnoodle",
    "shiba inu",
    "shikoku",
    "silken windhound",
    "sloughi",
    "soft haired mixed breed",
    "spanish water dog",
    "swedish vallhund",
    "tibetan spaniel",
    "toy fox terrier",
    "treeing cur",
    "welsh terrier",
    "white swiss shepherd",
    "wirehaired pointing griffon",
    "mixed breed",
    "mutt",
    "cavapoo",
    "cockapoo",
    "maltipoo",
    "puggle",
    "wolfdog",
    "dingo",
    "african wild dog",
    "dhole",
)
# Direct outside matches in the broad vocabulary. Include both pit bull names.
LOOKALIKE_IDS = UNSHARED | {
    DOG_IDS.stop + OUTSIDE.index(name)
    for name in ("american bulldog", "american pit bull terrier", "pit bull", "havanese", "shiba inu")
}
CLEAR = (
    "a clear portrait of one dog showing its face.",
    "a photo of a dog with its eyes and nose visible.",
    "a photo of one dog seen in profile.",
    "a photo of a dog looking at the camera.",
)
OBSCURED = (
    "a photo of a dog with its face hidden behind something.",
    "a photo of a dog facing away from the camera.",
    "a photo of a dog with its eyes covered by hair.",
    "a photo of a dog with its head down sniffing the ground.",
    "a photo of a dog carrying an object in its mouth.",
    "a photo of a dog with half its face cropped out of the frame.",
    "a photo of a blurry dog in the dark.",
)
GROUP = ("a photo of several dogs together.", "a photo of two dogs.")
REAL_DOG = ("a photo of a real dog.", "a photograph of part of a dog.", "a dog partly visible in a photo.")
IMITATION = (
    "a picture of a dog printed on fabric.",
    "a drawing or painting of a dog.",
    "a stuffed toy animal.",
    "a picture printed on a shirt.",
    "a plush dog toy.",
)


def verify_screen(directory=SCREEN_DIR):
    stat = LOOKALIKES.stat()
    if _digest(LOOKALIKES, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != WEIGHTS_SHA256:
        raise ValueError("Unexpected lookalike weights. Restore breedframe/lookalikes.npy.")
    for name, expected in SCREEN_FILES.items():
        path = directory / name
        stat = path.stat()
        if _digest(path, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != expected:
            raise ValueError(f"Unexpected SigLIP 2 {name}. Run scripts/setup.sh.")


def prompts(labels):
    names = [ALIASES.get(i, labels[i].split(",")[0].lower()) for i in DOG_IDS] + list(OUTSIDE)
    templates = ("a photo of a {}.", "a photo of a {} dog.", "a portrait of a {}, a type of dog.")
    return [template.format(name) for template in templates for name in names] + list(
        CLEAR + OBSCURED + GROUP
    )


def screening_result(breed, view, projection, native):
    """Only the veto and coarse evidence leave the worker, never alternative labels."""
    if (
        len(breed) != len(DOG_IDS) + len(OUTSIDE)
        or len(view) != len(CLEAR) + len(OBSCURED) + len(GROUP)
        or len(projection) != 25
        or not all(np.isfinite(v).all() for v in (breed, view, projection))
    ):
        raise ValueError("Invalid visual screening evidence.")
    # The first six columns are the two incomplete and four missing breeds in
    # the training label map. Only consult this comparison for a fitted candidate.
    negative, known = max(projection[:6]), max(projection[6:])
    fitted = native in FITTED
    inside = max(score for i, score in enumerate(breed, DOG_IDS.start) if i in DOG_IDS and i not in UNSHARED)
    outside = max(score for i, score in enumerate(breed, DOG_IDS.start) if i not in DOG_IDS or i in UNSHARED)
    gap = outside - inside
    direct = max(breed[i - DOG_IDS.start] for i in LOOKALIKE_IDS) >= inside
    reject = (
        native not in DOG_IDS
        or native in UNSHARED
        or (fitted and negative >= 0.30 and negative >= known)
        or (
            (not fitted or known < 0.50)
            and (direct or gap >= 2 or (fitted and gap >= 0 and negative >= 0.20))
        )
    )
    # Scores are relative evidence, not probabilities of visibility.
    clear = max(view[: len(CLEAR)])
    obstruction = max(view[len(CLEAR) :]) - clear
    group = max(view[-len(GROUP) :]) - clear
    return dict(
        revision=SCREEN_REVISION,
        weights=WEIGHTS_SHA256,
        in_scope=bool(not reject),
        agrees=bool(native in DOG_IDS and breed[native - DOG_IDS.start] == max(breed)),
        visibility="group"
        if group >= 2
        else "obscured"
        if obstruction >= 3
        else "questionable"
        if obstruction >= 1
        else "pass",
    )


def screen_issue(result, face, *, recovered=False):
    if (
        not isinstance(result, dict)
        or result.get("revision") != SCREEN_REVISION
        or result.get("weights") != WEIGHTS_SHA256
        or result.get("in_scope") is not True
    ):
        return "breed_uncertain"
    level = result.get("visibility")
    if level not in ("pass", "questionable", "obscured"):
        return "face_unverified"
    # A carried object need not cover the muzzle. On an ordinary first pass
    # use local detail at both eyes and nose to resolve a scene-level warning.
    # No such override for groups, retries or recovered illumination.
    detailed = face.get("strong_features") is True and face.get("min_contrast", 0) >= 20
    if level != "pass" and (
        recovered
        or face.get("dark_detail_recovered")
        or face.get("partial_view")
        or (level == "obscured" and not detailed)
    ):
        return "face_unverified"
    if face.get("dark_detail_recovered") and result.get("agrees") is not True:
        return "breed_uncertain"
    return None


class PhotoScreen:
    """Cache text vectors once. Keep only the image tower in memory after setup."""

    def __init__(self, labels, device):
        import torch
        from transformers import AutoImageProcessor, AutoModel, AutoTokenizer

        verify_screen()
        self.weights = np.load(LOOKALIKES, allow_pickle=False)
        tokenizer = AutoTokenizer.from_pretrained(SCREEN_DIR, local_files_only=True)
        self.processor = AutoImageProcessor.from_pretrained(SCREEN_DIR, local_files_only=True, backend="pil")
        model, info = AutoModel.from_pretrained(
            SCREEN_DIR, local_files_only=True, use_safetensors=True, output_loading_info=True
        )
        if any(info.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
            raise ValueError("SigLIP 2 weights do not match the model configuration.")
        model.eval()
        self.device = device
        with torch.inference_mode():
            tokens = tokenizer(
                prompts(labels), padding="max_length", max_length=64, truncation=True, return_tensors="pt"
            )
            chunks = [
                model.get_text_features(input_ids=batch).pooler_output for batch in tokens.input_ids.split(32)
            ]
            self.text = torch.nn.functional.normalize(torch.cat(chunks), dim=1)
            other = tokenizer(
                list(REAL_DOG + IMITATION),
                padding="max_length",
                max_length=64,
                truncation=True,
                return_tensors="pt",
            )
            self.other = torch.nn.functional.normalize(
                model.get_text_features(input_ids=other.input_ids).pooler_output, dim=1
            )
            self.scale = model.logit_scale.exp().item()
        self.vision = model.vision_model.to(device)

    def _encode(self, image):
        import torch

        pixels = self.processor(images=image, return_tensors="pt").pixel_values
        fallback = False
        with torch.inference_mode():
            try:
                features = self.vision(pixel_values=pixels.to(self.device)).pooler_output
            except RuntimeError:
                if self.device != "mps":
                    raise
                self.device = "cpu"
                self.vision.to("cpu")
                torch.mps.empty_cache()
                fallback = True
                features = self.vision(pixel_values=pixels).pooler_output
            unit = torch.nn.functional.normalize(features[0].float().cpu(), dim=0)
            return unit, fallback

    def real_dog(self, region):
        """Verify an extra spatial proposal without producing any breed names."""
        import torch

        with torch.inference_mode():
            unit, _ = self._encode(region)
            scores = self.other @ unit
            if not torch.isfinite(scores).all():
                raise ValueError("Invalid secondary region evidence.")
            return bool(scores[: len(REAL_DOG)].max() > scores[len(REAL_DOG) :].max())

    def check(self, image, native):
        import torch

        with torch.inference_mode():
            unit, fallback = self._encode(image)
            scores = (self.text @ unit) * self.scale
            if not torch.isfinite(scores).all():
                raise ValueError("Invalid SigLIP 2 scores.")
            n = len(DOG_IDS) + len(OUTSIDE)
            breed = scores[: 3 * n].reshape(3, n).mean(0)
            view = scores[3 * n :]
            projected = unit.numpy() @ self.weights[:-1] + self.weights[-1]
            return dict(
                **screening_result(breed.tolist(), view.tolist(), projected, native),
                device=self.device,
                fallback=fallback,
            )
