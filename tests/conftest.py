import pytest

VISIBLE_DOG = dict(
    box=[0, 0, 1, 1],
    score=0.9,
    face=[[0.5, 0.6, 0.9], [0.4, 0.4, 0.9], [0.6, 0.4, 0.9], [], []],
)


@pytest.fixture
def single_dog(monkeypatch):
    """Synthetic textured photos stand in for a single, well-framed dog."""
    monkeypatch.setattr("breedframe.subjects.detect_dogs", lambda path, timeout: [VISIBLE_DOG])
