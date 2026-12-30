"""Regression checks for independently located dogs and the rejection boundary."""

from hashlib import sha256
import json
from types import SimpleNamespace

import pytest
from PIL import Image

from breedframe import dog_count
from breedframe.agent import Agent
from breedframe.evidence import compare, ranking_issue
from breedframe.policies import RulesController, decision_context
from breedframe.presentation import describe_assessment
from breedframe.store import Store
from conftest import VISIBLE_DOG
from test_agent import FakeClassifier, textured_photo

MAIN = [0.40, 0.50, 0.80, 0.90]
EDGE = [0.91, 0.24, 0.21, 0.50]
SUBJECT = [0.04, 0.03, 0.66, 0.92]


def test_a_clipped_single_or_multiple_proposals_for_one_dog_are_not_a_group():
    assert dog_count.other_dogs([], SUBJECT) == []
    assert dog_count.other_dogs([EDGE], SUBJECT) == []
    boxes = [MAIN, MAIN, [0.45, 0.5, 0.76, 0.85], [0.39, 0.42, 0.19, 0.18]]
    assert dog_count.other_dogs(boxes, SUBJECT) == []


def test_partial_dog_can_overlap_a_large_primary_box_but_cannot_be_a_nested_head():
    primary = [0.5, 0.5, 0.96, 0.96]
    head = [0.2, 0.5, 0.2, 0.35]
    assert dog_count.other_dogs([primary, head, EDGE, EDGE], SUBJECT) == [EDGE]
    assert not dog_count.other_dogs([primary, head], [0, 0, 1, 1])


def test_check_original_pixels_of_distinct_candidates_only():
    frame = Image.new("RGB", (400, 200), "red")
    frame.paste("blue", (320, 0, 400, 100))
    visited = []

    def verify(region):
        visited.append(region.size)
        return region.getpixel((region.width - 1, 0)) == (0, 0, 255)

    assert dog_count.has_second_dog(frame, [MAIN, EDGE], SUBJECT, verify)
    assert visited == [(78, 98)]
    assert not dog_count.has_second_dog(frame, [MAIN, EDGE], SUBJECT, lambda _: False)
    assert not dog_count.has_second_dog(frame, [MAIN], SUBJECT, lambda _: pytest.fail("unnecessary crop"))


@pytest.mark.parametrize("bad", [[0.4, 0.5, 0, 0.1], [float("nan"), 0.5, 0.5, 0.2], [0, 0, 0.1]])
def test_reject_invalid_locations(bad):
    with pytest.raises(ValueError):
        dog_count.other_dogs([MAIN, bad], SUBJECT)


def test_verify_detector_identity_on_change(tmp_path, monkeypatch):
    for name in dog_count.COUNTER_FILES:
        (tmp_path / name).write_bytes(b"fixture")
        monkeypatch.setitem(dog_count.COUNTER_FILES, name, sha256(b"fixture").hexdigest())
    dog_count.verify_counter(tmp_path)
    (tmp_path / "config.json").write_bytes(b"replaced")
    with pytest.raises(ValueError, match="RT-DETRv2"):
        dog_count.verify_counter(tmp_path)


def test_raw_detector_requires_unique_dog_labels_and_positive_logits():
    import torch

    counter = dog_count.DogCounter.__new__(dog_count.DogCounter)
    counter.device = "cpu"
    counter.processor = lambda **kw: SimpleNamespace(pixel_values=torch.zeros(1, 3, 16, 16))
    logits = torch.full((1, 300, 80), -12.0)
    boxes = torch.zeros((1, 300, 4))
    boxes[0, :2] = torch.tensor([MAIN, EDGE])
    counter.model = lambda **kw: SimpleNamespace(logits=logits, pred_boxes=boxes)
    logits[0, 0, 16] = 4

    def check():
        return counter.check(Image.new("RGB", (100, 100)), SUBJECT, lambda _: True)

    for dog, other in [(0, -2), (1, 1), (1, 2)]:
        logits[0, 1, 16], logits[0, 1, 52] = dog, other
        assert not check()["multiple"]
    logits[0, 1, 16] = 3
    assert check() == dict(multiple=True, revision=dog_count.COUNTER_REVISION, device="cpu", fallback=False)
    logits[0, 250, 2] = float("nan")
    with pytest.raises(ValueError, match="Invalid dog detector"):
        check()


def test_missing_or_untrusted_count_fails_closed_without_changing_legacy_cases():
    out = FakeClassifier().classify(None, with_suggestions=True)
    det = dict(dog_score=0.9, face=dict(score=0.9), screen_required=True, count_required=True)
    saved = out.pop("dog_count")
    assert ranking_issue(out, det) == "face_unverified"
    for bad in [None, {}, dict(saved, multiple=0), dict(saved, revision="other")]:
        assert ranking_issue(dict(out, dog_count=bad), det) == "face_unverified"
    assert ranking_issue(dict(out, dog_count=saved), det) is None
    del det["count_required"]
    assert ranking_issue(out, det) is None


@pytest.mark.parametrize("still_multiple", [True, False])
def test_group_rejection_redacts_names_and_selected_region_is_checked_again(
    tmp_path, single_dog, still_multiple
):
    class CounterClassifier(FakeClassifier):
        calls = 0

        def classify(self, path, *, with_suggestions=False, subject=None):
            assert subject == VISIBLE_DOG["box"]
            self.calls += 1
            result = super().classify(path, with_suggestions=with_suggestions)
            result["dog_count"]["multiple"] = self.calls == 1 or still_multiple
            return result

    fake = CounterClassifier()
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), fake)
    agent.run(case)
    case = store.load(case["id"])
    assert case["request"]["reason"] == "multiple_dogs"
    assert describe_assessment(case)["action"] == "select"
    assert describe_assessment(case)["photo_rejected"]
    assert not compare(case)["report_eligible_ids"]
    assert "beagle" not in json.dumps([case, decision_context(case, 4)[0]]).lower()
    assert "native_top_id" not in case["events"][1]["output"]["suggestions"]
    store.add_region(case, dict(photo_id="photo-1", left=0, top=0, right=0.9, bottom=1))
    agent.run(case)
    assert fake.calls == 2
    result = describe_assessment(store.load(case["id"]))
    assert result["photo_rejected"] == still_multiple
    if still_multiple:
        assert not result["possible_matches"] and not result["guesses"]
        assert result["action"] == "retake"
    else:
        assert result["title"] == "Top visual match: Beagle"
        assert compare(case)["ranked_photo_count"] == 1
