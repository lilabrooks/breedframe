"""Explicit online setup. Runtime never calls the Hub."""

from pathlib import Path
import sys
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from breedframe.suggestions import RESNET_DIR, RESNET_MODEL, RESNET_REVISION, verify_resnet  # noqa: E402
from breedframe.screening import SCREEN_DIR, SCREEN_FILES, SCREEN_MODEL, SCREEN_REVISION, verify_screen  # noqa: E402
from breedframe.dog_count import COUNTER_DIR, COUNTER_MODEL, COUNTER_REVISION, verify_counter  # noqa: E402

MODEL = "wesleyacheng/dog-breeds-multiclass-image-classification-with-vit"
REVISION = "160ee8611d7974c550bbaaa108378fbe8be9ef9c"
if __name__ == "__main__":
    for model, revision, directory in (
        (MODEL, REVISION, ROOT / "models/vit"),
        (RESNET_MODEL, RESNET_REVISION, RESNET_DIR),
        (SCREEN_MODEL, SCREEN_REVISION, SCREEN_DIR),
        (COUNTER_MODEL, COUNTER_REVISION, COUNTER_DIR),
    ):
        snapshot_download(
            model,
            revision=revision,
            local_dir=directory,
            allow_patterns=[*SCREEN_FILES, "README.md"]
            if model == SCREEN_MODEL
            else ["config.json", "preprocessor_config.json", "model.safetensors", "README.md"],
        )
        print(model, "downloaded at pinned revision", revision)
    verify_resnet()
    verify_screen()
    verify_counter()
