"""Keep the native process boundary and the reporting decision independently testable."""

import io
import json
import os
import subprocess
from types import SimpleNamespace

from PIL import Image
import pytest

from breedframe import subjects
from breedframe.agent import Agent
from breedframe.evidence import build_report, compare
from breedframe.policies import RulesController, decision_context
from breedframe.presentation import describe_assessment
from breedframe.store import Store
from test_agent import FakeClassifier, ScriptedController, photo, textured_photo

from conftest import VISIBLE_DOG

ONE = [VISIBLE_DOG]
GROUP = [{"box": b, "score": 0.9} for b in [[0, 0, 0.5, 1], [0.5, 0, 1, 1]]]
AREA = dict(photo_id="photo-1", left=0, top=0, right=0.8, bottom=1)


@pytest.mark.parametrize(
    "output, expected",
    [
        (b"[]", []),
        (json.dumps(ONE).encode(), ONE),
        (b'[{"box":[0,0,1,1],"score":0.9}]', None),
        (b'[{"box":[0,0,1,1],"score":0.9,"face":[[]]}]', None),
        (b'[{"box":[0,0,1,1],"score":0.9,"face":[],"multiplePoses":"false"}]', None),
        (b'[{"box":[0,0,1,1],"score":0.9,"face":[[0,0,NaN],[],[],[],[]]}]', None),
        (b'[{"box":[0,0,1,1],"score":0.9,"face":[[0,0,true],[],[],[],[]]}]', None),
        (b"[[0,0,1,1]]", None),
        (b'[{"box":[0,0,1,1]}]', None),
        (b'[{"box":[0,0,1,1],"score":true}]', None),
        (b'[{"box":[0,0,1,1],"score":NaN}]', None),
        (b'[{"box":[0,0,1,1],"score":1.01}]', None),
        (b'[{"box":[0,0,1,1],"score":0.9},{"box":[0,1,1,0],"score":0.8}]', None),
        (b'[{"box":[0,0,1,1.7],"score":0.9}]', None),
        (b'[{"box":[0,0,1,true],"score":0.9}]', None),
        (b'[{"box":[0,0,NaN,1],"score":0.9}]', None),
        (b"{}", None),
        (b"broken", None),
        (None, None),
    ],
)
def test_native_reader_bounded_and_validated(tmp_path, monkeypatch, output, expected):
    source = tmp_path / "source"
    source.touch()
    os.utime(source, (1, 1))
    helper = tmp_path / "helper"
    helper.touch()
    monkeypatch.setattr(subjects, "SOURCE", source)
    monkeypatch.setattr(subjects, "HELPER", helper)
    monkeypatch.setattr(subjects.sys, "platform", "darwin")
    image = tmp_path / "normalized.png"
    image.write_bytes(textured_photo())

    def read(command, *, stdin, timeout, **kwargs):
        assert command == [str(helper)]
        assert stdin.read() == image.read_bytes()
        assert timeout == 2
        if output is None:
            raise subprocess.TimeoutExpired(command, timeout)
        return SimpleNamespace(stdout=output)

    monkeypatch.setattr(subjects.subprocess, "run", read)
    assert subjects.detect_dogs(image, 2) == expected
    os.utime(helper, (0, 0))
    assert subjects.detect_dogs(image, 2) is None


def test_poor_frames_skip_both_models(tmp_path, monkeypatch):
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: pytest.fail("unnecessary detector call"))
    store = Store(tmp_path)
    case = store.create(photo(size=(48, 32)))
    Agent(store, RulesController(), FakeClassifier()).run(case)
    assert case["events"][0]["output"]["detection"]["status"] == "skipped"
    assert case["request"]["reason"] == "low_resolution"
    assert describe_assessment(case)["action"] == "retake"
    assert not compare(case)["views"][0]["rankings"]


def padded_dog():
    # Test image is 320 by 240. Vision's second frame is 448 by 336.
    face = [[(x * 320 + 64) / 448, (y * 240 + 48) / 336, s] for x, y, s in VISIBLE_DOG["face"][:3]]
    return dict(VISIBLE_DOG, face=face + [[], []])


@pytest.mark.parametrize("found", [False, True])
def test_one_padded_retry_maps_to_original_and_only_allows_tentative_matches(tmp_path, monkeypatch, found):
    store = Store(tmp_path)
    case = store.create(textured_photo())
    path = store.photo_path(case, "photo-1")
    first = dict(box=[0.1, 0.1, 0.9, 0.9], score=0.71, face=[])
    calls = []

    def detector(source, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            assert source == path
            return [first] if found else []
        assert len(calls) == 2 and 0 < timeout < calls[0] <= subjects.DETECTION_TIMEOUT
        with Image.open(io.BytesIO(source)) as padded, Image.open(path) as original:
            assert padded.size == (448, 336)
            assert padded.getpixel((0, 0)) == (128, 128, 128)
            assert padded.crop((64, 48, 384, 288)).tobytes() == original.tobytes()
        return [padded_dog()]

    class OriginalOnly(FakeClassifier):
        def classify(self, source, *, with_suggestions=False, subject=None):
            assert source == path and with_suggestions
            return super().classify(source, with_suggestions=True)

    monkeypatch.setattr(subjects, "detect_dogs", detector)
    Agent(store, RulesController(), OriginalOnly()).run(case)
    saved = store.load(case["id"])
    assert len(calls) == 2
    detection = saved["events"][0]["output"]["detection"]
    assert detection["retry_reason"] == ("face_unverified" if found else "no_dog_detected")
    assert detection["boxes"] == [first["box"] if found else VISIBLE_DOG["box"]]
    assert detection["dog_score"] == (first["score"] if found else VISIBLE_DOG["score"])
    assert detection["face"]["span"] == 64
    assert detection["subject"]["width"] == (256 if found else 320)
    assert not compare(saved)["report_eligible_ids"]
    assert describe_assessment(saved)["possible_matches"] == ["Beagle", "Bloodhound", "Bluetick"]


@pytest.mark.parametrize(
    "second",
    [
        [],
        GROUP,
        [dict(padded_dog(), score=0.549)],
        [dict(padded_dog(), multiplePoses=True)],
        [dict(padded_dog(), box=[0.1, 0.1, 0.5, 0.5])],
        [dict(padded_dog(), box=[0, 0, 0.1, 0.1])],
        [dict(padded_dog(), face=[[0.08, 0.6, 0.9], *padded_dog()["face"][1:]])],
        None,
    ],
)
def test_retry_rejects_ambiguous_different_or_off_image_evidence(tmp_path, monkeypatch, second):
    path = tmp_path / "photo.png"
    path.write_bytes(textured_photo())
    replies = iter([[dict(VISIBLE_DOG, face=[])], second])
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: next(replies))
    result = subjects.inspect_subject(path, 3)
    assert result["quality_flags"] == ["detector_unavailable" if second is None else "face_unverified"]
    assert not subjects.can_rank_photo(result)
    assert not list(replies)


@pytest.mark.parametrize(
    "first,expected",
    [
        (None, "detector_unavailable"),
        (GROUP, "multiple_dogs"),
        ([dict(VISIBLE_DOG, score=0.54)], "no_dog_detected"),
        ([dict(VISIBLE_DOG, multiplePoses=True, face=[])], "face_unverified"),
        (
            [dict(VISIBLE_DOG, face=[[], [0.4, 0.4, 0.9], [0.6, 0.4, 0.9], [0.3, 0.3, 0.95], []])],
            "face_unverified",
        ),
        ([dict(VISIBLE_DOG, box=[0, 0, 0.2, 0.5])], "subject_low_resolution"),
    ],
)
def test_only_missing_detections_or_landmarks_can_retry(tmp_path, monkeypatch, first, expected):
    path = tmp_path / "photo.png"
    path.write_bytes(textured_photo())
    calls = iter([first])
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: next(calls))
    assert subjects.inspect_subject(path, 2)["quality_flags"][0] == expected


def test_retry_shares_deadline_and_fails_closed_if_late(tmp_path, monkeypatch):
    path = tmp_path / "photo.png"
    path.write_bytes(textured_photo())
    clock = [0]
    monkeypatch.setattr(subjects, "time", SimpleNamespace(monotonic=lambda: clock[0]))

    def detect(source, timeout):
        if source == path:
            assert timeout == 2
            clock[0] += 1.5
            return []
        assert timeout == 0.5
        clock[0] += 0.6
        return [padded_dog()]

    monkeypatch.setattr(subjects, "detect_dogs", detect)
    result = subjects.inspect_subject(path, 2)
    assert clock[0] > 2 and result["quality_flags"] == ["detector_unavailable"]
    assert not subjects.can_rank_photo(result)


def borderline_face(shade, marks):
    image = Image.open(io.BytesIO(textured_photo()))
    image.paste((shade,) * 3, (100, 55, 220, 180))
    for x, y in [(160, 144), (128, 96), (192, 96)][:marks]:
        image.paste((255 if shade < 128 else 0,) * 3, (x - 4, y - 4, x + 4, y + 4))
    return image


@pytest.mark.parametrize(
    "shade,marks,accepted",
    [(39, 2, False), (40, 2, True), (49, 2, True), (43, 1, False), (226, 2, False)],
)
def test_borderline_light_requires_a_strict_majority_and_cannot_stack_with_retry(shade, marks, accepted):
    image = borderline_face(shade, marks)
    metrics, issue = subjects.inspect_face(image, VISIBLE_DOG)
    assert metrics["median_luminance"] == shade
    assert metrics.get("contrast_recovered", False) is accepted
    assert issue == (None if accepted else "face_exposure")
    assert subjects.inspect_face(image, VISIBLE_DOG, allow_partial_contrast=False)[1] == "face_exposure"
    # One informative patch out of two is insufficient.
    two = dict(VISIBLE_DOG, face=[VISIBLE_DOG["face"][0], [], VISIBLE_DOG["face"][2], [], []])
    assert subjects.inspect_face(image, two)[1] == "face_exposure"


@pytest.mark.parametrize("retry", [False, True])
def test_contrast_recovery_is_tentative_only_on_the_original_detection(tmp_path, monkeypatch, retry):
    raw = io.BytesIO()
    borderline_face(43, 2).save(raw, "PNG")
    replies = iter([[], [padded_dog()]] if retry else [ONE])
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: next(replies))
    store = Store(tmp_path)
    case = store.create(raw.getvalue())
    Agent(store, RulesController(), FakeClassifier()).run(case)
    assert not compare(case)["report_eligible_ids"]
    result = describe_assessment(case)
    if retry:
        assert not result["guesses"] and case["request"]["reason"] == "face_exposure"
        assert not compare(case)["views"][0]["rankings"]
    else:
        assert result["possible_matches"] == ["Beagle", "Bloodhound", "Bluetick"]


def test_detail_is_checked_inside_box_before_ranking(tmp_path, monkeypatch):
    # Busy background, uniform gray subject. The whole image passes the existing checks.
    image = Image.open(io.BytesIO(textured_photo()))
    image.paste((130, 130, 130), (0, 0, 160, 240))
    path = tmp_path / "busy.png"
    image.save(path)
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: GROUP[:1])
    result = subjects.inspect_subject(path, 30)
    assert result["quality_flags"] == ["subject_low_detail"]
    assert result["detection"]["subject"]["width"] == 160
    assert result["detection"]["subject"]["laplacian_variance"] == 0


@pytest.mark.parametrize(
    "face,reason,tip",
    [
        ([], "face_unverified", "blocking"),
        ([[], [0.4, 0.4, 0.9], [0.6, 0.4, 0.9], [0.3, 0.3, 0.95], []], "face_unverified", "blocking"),
        ([[0.5, 0.5, 0.9], [0.52, 0.51, 0.99], [], [], []], "small_subject", "closer"),
        ([[0.5, 0.5, 0.4], [0.6, 0.4, 0.9], [], [], []], "face_unverified", "blocking"),
    ],
)
def test_unsuitable_heads_skip_breed_inference_and_allow_a_retake(tmp_path, monkeypatch, face, reason, tip):
    detections = iter([[dict(VISIBLE_DOG, face=face)], ONE])
    # The detector retry is still looking at the first photo, before the retake.
    monkeypatch.setattr(
        subjects, "detect_dogs", lambda src, _: [] if isinstance(src, bytes) else next(detections)
    )
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), FakeClassifier())
    agent.run(case)
    assert [e["tool"] for e in case["events"]] == ["inspect_image", "request_another_photo"]
    assert case["request"]["reason"] == reason
    assessment = describe_assessment(case)
    assert assessment["photo_rejected"] and assessment["title"] == "Photo not suitable"
    assert tip in assessment["context"].lower() and assessment["action"] == "retake"
    assert not assessment["guesses"] and not assessment["review_result_id"]
    store.add_photo(case, textured_photo(12))
    agent.run(case)
    assert describe_assessment(case)["title"] == "Top visual match: Beagle"
    assert compare(case)["ranked_photo_count"] == 1


@pytest.mark.parametrize("shade,reason", [(15, "face_exposure"), (128, "face_unverified")])
def test_background_detail_cannot_mask_a_dark_or_featureless_face(tmp_path, single_dog, shade, reason):
    image = Image.open(io.BytesIO(textured_photo()))
    image.paste((shade, shade, shade), (100, 55, 220, 180))
    path = tmp_path / "shadow.png"
    image.save(path)
    inspection = subjects.inspect_subject(path, 2)
    assert inspection["quality_flags"] == [reason]
    assert not inspection["detection"]["subject"]["quality_flags"]
    assert not subjects.can_rank_photo(inspection)


def test_profile_uses_a_strong_same_side_eye_and_ear():
    image = Image.open(io.BytesIO(textured_photo()))
    face = [[], [0.45, 0.5, 0.9], [0.46, 0.51, 0.7], [0.65, 0.65, 0.9], []]
    dog = dict(VISIBLE_DOG, face=face)
    metrics, issue = subjects.inspect_face(image, dog)
    assert metrics["mode"] == "eye_ear" and not issue
    face[3], face[4] = face[4], face[3]
    assert subjects.inspect_face(image, dog)[1] == "face_unverified"


@pytest.mark.parametrize("score,width", [(0.60, 1.0), (0.95, 0.4)])
def test_good_face_and_breed_support_expand_lists_but_never_headlines(tmp_path, monkeypatch, score, width):
    dog = dict(VISIBLE_DOG, box=[0.5 - width / 2, 0, 0.5 + width / 2, 1], score=score)
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: [dog])
    store = Store(tmp_path)
    case = store.create(textured_photo())
    Agent(store, RulesController(), FakeClassifier()).run(case)
    result = describe_assessment(case)
    assert result["possible_matches"] == ["Beagle", "Bloodhound", "Bluetick"]
    assert not result["review_result_id"] and not compare(case)["report_eligible_ids"]
    with pytest.raises(ValueError):
        build_report(case, "visual_matches", 2)
    case["events"][0]["output"]["detection"].pop("face")
    assert not describe_assessment(case)["possible_matches"]


@pytest.mark.parametrize("boxes,reason", [([], "no_dog_detected"), (GROUP, "multiple_dogs")])
def test_no_automatic_breed_for_missing_or_multiple_subjects(tmp_path, monkeypatch, boxes, reason):
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: boxes)
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), FakeClassifier())
    agent.run(case)
    assert case["request"]["reason"] == reason
    assert describe_assessment(case)["action"] == "select"
    assert not compare(case)["views"][0]["rankings"]
    with pytest.raises(ValueError, match="permitted view"):
        agent.execute(case, "classify_breed", {"photo_id": "photo-1"})
    # A manual selection is checked independently and cannot override a failed subject check.
    store.add_region(case, AREA)
    agent.run(case)
    comparison = compare(case)
    assert comparison["views"][0]["rankings"][0]["quality_flags"] == [reason]
    assert not comparison["report_eligible_ids"] and comparison["ranked_photo_count"] == 0
    assessment = describe_assessment(case)
    assert not assessment["possible_matches"] and not assessment["review_result_id"]
    assert not assessment["candidates"] and not assessment["guesses"]
    assert comparison["views"][0]["rankings"][0]["candidates"] == []
    assert assessment["action"] == "retake"


@pytest.mark.parametrize("initial", [[], GROUP, [{"box": [0, 0, 0.2, 0.5], "score": 0.9}]])
def test_a_clear_manual_selection_can_recover_a_rejected_frame(tmp_path, monkeypatch, initial):
    results = iter([initial, ONE])
    monkeypatch.setattr(
        subjects, "detect_dogs", lambda src, _: [] if isinstance(src, bytes) else next(results)
    )
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), FakeClassifier())
    agent.run(case)
    if len(initial) == 1:
        assert not describe_assessment(case)["guesses"]
        assert "small_subject" in case["events"][0]["output"]["quality_flags"]
        assert not compare(case)["views"][0]["rankings"]
    case["baseline"] = {"photo_id": "photo-1", "status": "complete"}
    store.add_region(case, AREA)
    assert "baseline" not in case
    assert decision_context(case, 3)[0]["allowed_tools"] == ["classify_region"]
    agent.run(case)
    report = case["report"]
    assert report["comparison"]["ranked_photo_count"] == 1
    assert len(report["candidates"]) == 2 and len(report["candidates"][0]["observations"]) == 1
    assert report["quality_flags"] == []
    assert describe_assessment(case)["title"] == "Top visual match: Beagle"
    assert "region-1" in describe_assessment(case)["source"]


def test_unavailable_is_distinct_from_a_negative_and_excluded_from_votes(tmp_path, monkeypatch):
    results = iter([None, ONE])
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: next(results))
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), FakeClassifier())
    agent.run(case)
    assert case["status"] == "complete"
    summary = describe_assessment(case)
    assert "unavailable" in summary["detail"] and not summary["guesses"] and not summary["candidates"]
    with pytest.raises(ValueError):
        build_report(case, "visual_matches", 2)
    assert not compare(case)["views"][0]["rankings"]
    case["baseline"] = {"photo_id": "photo-1", "status": "complete"}
    store.add_photo(case, textured_photo(30))
    assert "baseline" not in case
    agent.run(case)
    assert case["report"]["outcome"] == "visual_matches"
    assert case["report"]["comparison"]["relation"] == "single_photo"
    assert case["report"]["candidates"][0]["supporting_photo_ids"] == ["photo-2"]


def test_required_followup_enforced_by_schema_and_execution(tmp_path, single_dog):
    store = Store(tmp_path)
    case = store.create(textured_photo())
    agent = Agent(store, RulesController(), FakeClassifier())
    agent.run(case)
    store.add_photo(case, textured_photo(20))
    Agent(store, RulesController(), FakeClassifier(), budget=1).run(case)
    state, schema = decision_context(case, 5)
    assert state["allowed_tools"] == ["classify_breed"]
    assert schema["properties"]["call"]["anyOf"] == [{"$ref": "#/$defs/ClassifyCall"}]
    for tool, args in [
        ("finish_assessment", dict(outcome="inconclusive", selected_result_id=None)),
        ("request_another_photo", dict(reason="insufficient_evidence", view="closer_full_body")),
    ]:
        with pytest.raises(ValueError, match="required classification"):
            agent.execute(case, tool, args)
    store.retry(case)
    agent.controller = ScriptedController(
        [
            ("classify_breed", {"photo_id": "photo-1"}),
            ("finish_assessment", {"outcome": "inconclusive", "selected_result_id": None}),
            ("classify_breed", {"photo_id": "photo-2"}),
            ("finish_assessment", {"outcome": "inconclusive", "selected_result_id": None}),
        ]
    )
    agent.run(case)
    assert [e["status"] for e in case["events"][-4:]] == ["error", "error", "ok", "ok"]
    assert compare(case)["ranked_photo_count"] == 2


def test_failed_classification_is_recorded_once_and_can_finish(tmp_path, single_dog):
    class Broken(FakeClassifier):
        def classify(self, path, *, with_suggestions=False, subject=None):
            raise TimeoutError("worker timed out")

    store = Store(tmp_path)
    case = store.create(textured_photo())
    Agent(store, RulesController(), Broken()).run(case)
    assert len(case["events"]) == 3
    assert (
        case["events"][1]["status"] == "error" and "worker timed out" in case["events"][1]["output"]["error"]
    )
    assert "classify_breed" not in decision_context(case, 3)[0]["allowed_tools"]
    assert not describe_assessment(case)["guesses"]


@pytest.mark.parametrize(
    "boxes,expected",
    [
        (None, []),
        ([], []),
        (GROUP, []),
        (ONE, [True]),
        ([{"box": [0, 0, 0.2, 0.2], "score": 0.99}], []),
    ],
)
def test_suggestions_only_run_on_checked_unflagged_single_subjects(tmp_path, monkeypatch, boxes, expected):
    attempts = []

    class MissingSuggestions(FakeClassifier):
        def classify(self, path, *, with_suggestions=False, subject=None):
            attempts.append(with_suggestions)
            return super().classify(path)

    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: boxes)
    store = Store(tmp_path)
    case = store.create(textured_photo())
    Agent(store, RulesController(), MissingSuggestions()).run(case)
    assert attempts == expected
    if expected == [True]:
        assert case["events"][1]["status"] == "error"
        assert "Missing ResNet-50" in case["events"][1]["output"]["error"]
    result = describe_assessment(case)
    assert not result["possible_matches"] and not result["candidates"]
