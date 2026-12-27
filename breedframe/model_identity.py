"""Use an explicitly selected, pinned local model; never substitute on failure."""

import httpx

from .config import CONTROLLER, CONTROLLER_MODELS, OLLAMA_URL


def verify_controller(model=CONTROLLER, client=None):
    if model not in CONTROLLER_MODELS:
        raise ValueError("Unknown controller; choose a reviewed local model.")
    if client is None:
        with httpx.Client(timeout=5, trust_env=False) as connection:
            return verify_controller(model, connection)
    response = client.get(OLLAMA_URL + "/api/tags")
    response.raise_for_status()
    return check_installed_model(model, response.json()["models"])


def check_installed_model(model, models):
    matches = [m for m in models if m["name"] == model]
    if (
        model not in CONTROLLER_MODELS
        or len(matches) != 1
        or matches[0].get("digest") != CONTROLLER_MODELS[model]
    ):
        raise ValueError(f"Pinned controller {model} is unavailable or its digest changed. No substitution.")
    return dict(model=model, digest=matches[0]["digest"], details=matches[0].get("details", {}))
