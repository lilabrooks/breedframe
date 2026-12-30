"""One killable, persistent inference process. No network during inference."""

import multiprocessing as mp
import os
from pathlib import Path
import threading
import time

from .config import CLASSIFIER_TIMEOUT, MODEL_DIR
from .dog_count import DogCounter
from .screening import PhotoScreen
from .suggestions import RESNET_DIR, breed_suggestions, verify_resnet

TRUNCATED = {29, 57, 59, 85, 87, 90, 113}


def _load_processor(model_dir):
    from transformers import AutoImageProcessor

    return AutoImageProcessor.from_pretrained(model_dir, local_files_only=True, backend="pil")


class _VisionModel:
    """Loaded only inside the bounded worker. Each model owns its processor and device."""

    def __init__(self, directory, device, classes):
        from transformers import AutoModelForImageClassification

        self.processor = _load_processor(directory)
        model, info = AutoModelForImageClassification.from_pretrained(
            directory, local_files_only=True, use_safetensors=True, output_loading_info=True
        )
        if set(model.config.id2label) != set(range(classes)):
            raise ValueError(f"Classifier requires a {classes}-class label mapping.")
        if any(info.get(key) for key in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
            raise ValueError("Classifier weights do not match the model configuration.")
        self.labels = model.config.id2label
        self.model = model.eval().to(device)
        self.device = device

    def predict(self, image):
        import torch

        inputs = self.processor(images=image, return_tensors="pt")
        fallback = None
        with torch.inference_mode():
            try:
                logits = self.model(**{k: v.to(self.device) for k, v in inputs.items()}).logits
            except RuntimeError as exc:
                if self.device != "mps":
                    raise
                fallback = str(exc)[:240]
                self.model.to("cpu")
                torch.mps.empty_cache()
                self.device = "cpu"
                logits = self.model(**inputs).logits
            return logits.float().softmax(-1)[0].cpu(), fallback


def _worker(conn, model_dir, preference):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    try:
        import torch
        from PIL import Image

        torch.set_num_threads(4)
        device = "mps" if preference != "cpu" and torch.backends.mps.is_available() else "cpu"
        vit = _VisionModel(model_dir, device, 120)
        resnet = None
        screen = None
        counter = None
        while True:
            request = conn.recv()
            if request is None:
                break
            path, with_suggestions, subject = request
            start = time.monotonic()
            with Image.open(path) as source:
                image = source.convert("RGB")
            scores, fallback = vit.predict(image)
            values, indices = scores.topk(5)
            result = dict(
                candidates=[
                    dict(
                        class_id=int(i),
                        label=vit.labels[int(i)],
                        score=round(float(s), 6),
                        unresolved_label=int(i) in TRUNCATED,
                    )
                    for s, i in zip(values, indices)
                ],
                margin=round(float(values[0] - values[1]), 6),
                device=vit.device,
                inference_seconds=round(time.monotonic() - start, 4),
                fallback=fallback,
                mps_allocated_bytes=torch.mps.current_allocated_memory() if device == "mps" else 0,
                mps_driver_bytes=torch.mps.driver_allocated_memory() if device == "mps" else 0,
            )
            if with_suggestions:
                started = time.monotonic()
                if resnet is None:
                    verify_resnet()
                    resnet = _VisionModel(RESNET_DIR, device, 1000)
                native, fallback = resnet.predict(image)
                result["suggestions"] = dict(
                    **breed_suggestions(native.tolist(), resnet.labels),
                    device=resnet.device,
                    fallback=fallback,
                    inference_seconds=round(time.monotonic() - started, 4),
                )
                if result["suggestions"]["candidates"] and result["suggestions"]["native_top_score"] >= 0.90:
                    started = time.monotonic()
                    if screen is None:
                        screen = PhotoScreen(resnet.labels, device)
                    result["screen"] = screen.check(image, result["suggestions"]["native_top_id"])
                    result["screen"]["inference_seconds"] = round(time.monotonic() - started, 4)
                    started = time.monotonic()
                    if counter is None:
                        counter = DogCounter(device)
                    result["dog_count"] = counter.check(image, subject, screen.real_dog)
                    result["dog_count"]["inference_seconds"] = round(time.monotonic() - started, 4)
            conn.send({"ok": result})
    except KeyboardInterrupt:
        # Ctrl-C reaches both the local server and its worker.
        return
    except Exception as exc:
        conn.send({"error": f"{type(exc).__name__}: {exc}"[:500]})
    finally:
        conn.close()


class Classifier:
    def __init__(self, model_dir=MODEL_DIR, device="auto", timeout=CLASSIFIER_TIMEOUT):
        self.model_dir, self.device, self.timeout = str(model_dir), device, timeout
        self.process = None
        self.conn = None
        self.lock = threading.Lock()

    def classify(self, path, *, with_suggestions=False, subject=None):
        with self.lock:
            if self.process is None or not self.process.is_alive():
                self.close()
                # Missing assets should fail before process startup or heavy ML imports.
                try:
                    for name in ("config.json", "preprocessor_config.json", "model.safetensors"):
                        asset = Path(self.model_dir) / name
                        if not asset.is_file() or asset.stat().st_size == 0:
                            raise OSError(f"Missing or empty classifier file: {asset}. Run scripts/setup.sh.")
                except OSError as exc:
                    raise RuntimeError(f"OSError: {exc}") from exc
                self.conn, child = mp.get_context("spawn").Pipe()
                self.process = mp.get_context("spawn").Process(
                    target=_worker, args=(child, self.model_dir, self.device), daemon=True
                )
                self.process.start()
                child.close()
            try:
                self.conn.send((str(path), with_suggestions, subject))
                if not self.conn.poll(self.timeout):
                    raise TimeoutError("Classifier time limit exceeded; worker terminated.")
                result = self.conn.recv()
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result["ok"]
            except Exception:
                self.close(force=True)
                raise

    def close(self, *, force=False):
        if self.process is not None:
            if not force and self.process.is_alive():
                # Let an idle worker release its own PyTorch resources.
                # A failed or timed-out call still terminates immediately.
                try:
                    self.conn.send(None)
                    self.process.join(timeout=3)
                except OSError:
                    pass
            if self.process.is_alive():
                self.process.terminate()
            self.process.join(timeout=3)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(timeout=3)
        if self.conn is not None:
            self.conn.close()
        self.process = self.conn = None
