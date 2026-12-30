"""ResNet supplies the tentative list. ViT is still the source of report evidence."""

from copy import deepcopy
from hashlib import sha256
import json

import pytest

from breedframe.config import ROOT
from breedframe.evidence import compare, ranking_issue
from breedframe.policies import decision_context
from breedframe.presentation import describe_assessment
from breedframe.suggestions import (
    DOG_IDS,
    RESNET_FILES,
    RESNET_MODEL,
    RESNET_REVISION,
    breed_suggestions,
    supported_breed,
    usable_suggestions,
    verify_resnet,
)
from test_presentation import case_with_rankings


def ranked(leader=177):
    # Native object classes interleave two dog breeds and the Airedale.
    scores = [0.0] * 1000
    labels = {
        177: "Scottish deerhound, deerhound",
        178: "Irish wolfhound",
        191: "Airedale, Airedale terrier",
        151: "Chihuahua",
        268: "Mexican hairless",
    }
    for i, score in zip([leader, 178, 999, 269, 191, 151, 268], [0.79, 0.08, 0.06, 0.04, 0.02, 0.006, 0.004]):
        scores[i] = score
    return breed_suggestions(scores, labels)


def tentative():
    case = case_with_rankings()
    case["events"][1]["output"]["suggestions"] = ranked()
    return case


def test_pins_and_class_ids_match_reviewed_artifacts():
    directory = ROOT / "docs/evidence/classifier-screen"
    info = json.loads((directory / "download.json").read_text())
    assert info["model"] == RESNET_MODEL and info["revision"] == RESNET_REVISION
    assert RESNET_FILES == {k: v["sha256"] for k, v in info["files"].items() if k != "README.md"}
    assert (
        list(DOG_IDS)
        == json.loads((directory / "development-protocol.json").read_text())["reportable_native_ids"]
    )


def test_resnet_asset_digest_is_rechecked_on_change(tmp_path, monkeypatch):
    for name in RESNET_FILES:
        (tmp_path / name).write_bytes(b"test")
        monkeypatch.setitem(RESNET_FILES, name, sha256(b"test").hexdigest())
    verify_resnet(tmp_path)
    target = tmp_path / "config.json"
    target.write_bytes(b"evil")
    with pytest.raises(ValueError, match="ResNet-50 config.json"):
        verify_resnet(tmp_path)
    target.unlink()
    with pytest.raises(OSError):
        verify_resnet(tmp_path)


def test_object_labels_removed_after_native_choice_preserving_scores_and_aliases():
    result = ranked()
    assert usable_suggestions(result)
    assert result["native_top_id"] == 177
    assert [c["native_rank"] for c in result["candidates"]] == [1, 2, 5, 6, 7]
    assert [c["class_id"] for c in result["candidates"]] == [177, 178, 191, 151, 268]
    assert result["candidates"][2]["label"] == "Airedale"
    assert result["candidates"][2]["score"] == 0.02


@pytest.mark.parametrize("leader", [0, 150, 269, 999])
def test_nondog_or_tie_with_nondog_yields_no_suggestions(leader):
    for dog_score in (0.499, 0.5):
        scores = [0.0] * 1000
        scores[leader], scores[162] = 1 - dog_score, dog_score
        assert not breed_suggestions(scores, {})["candidates"]


@pytest.mark.parametrize("scores", [[0.0] * 120, [float("nan")] * 1000, [float("inf")] * 1000])
def test_invalid_native_output_fails_closed(scores):
    with pytest.raises(ValueError, match="Invalid ResNet"):
        breed_suggestions(scores, {})


@pytest.mark.parametrize(
    "native,vit,runner,strong_face,expected",
    [
        (0.90, 0.20, 0.15, False, True),
        (0.90, 0.16, 0.15, True, True),
        (0.90, 0.16, 0.15, False, False),
        (0.899, 0.50, 0.05, True, False),
        (0.98, 0.16, 0.08, False, True),
        (0.98, 0.16, 0.12, False, False),
        (0.98, 0.16, 0.12, True, True),
        (0.999, 0.16, 0.16, True, False),
    ],
)
def test_cross_model_support_requires_complete_labels_and_keeps_native_order(
    native, vit, runner, strong_face, expected
):
    scores = [0.0] * 1000
    scores[177], scores[178] = native, 1 - native
    labels = {i: str(i) for i in DOG_IDS}
    labels.update({177: "Scottish deerhound", 178: "Irish wolfhound"})
    observation = dict(
        candidates=[dict(label="scottish_deerhound", score=vit), dict(label="irish_wolfhound", score=runner)],
        suggestions=breed_suggestions(scores, labels),
    )
    before = deepcopy(observation)
    assert supported_breed(observation, strong_face=strong_face) is expected
    assert before == observation
    observation["candidates"][1]["unresolved_label"] = True
    assert not supported_breed(observation, strong_face=True)


@pytest.mark.parametrize("score,expected", [(0.899, False), (0.90, True), (0.979, True), (0.98, True)])
def test_ordered_pair_at_floor_requires_strong_first_pass_face_and_full_labels(score, expected):
    scores = [0.0] * 1000
    scores[177], scores[178] = score, 1 - score
    labels = {i: str(i) for i in DOG_IDS}
    labels.update({177: "Scottish deerhound", 178: "Irish wolfhound"})
    output = dict(
        candidates=[dict(label="scottish_deerhound", score=0.16), dict(label="irish_wolfhound", score=0.15)],
        suggestions=breed_suggestions(scores, labels),
    )
    detection = dict(dog_score=0.9, face={"score": 0.80})
    assert (ranking_issue(output, detection) is None) is expected
    assert ranking_issue(output, dict(detection, face={"score": 0.799})) == "breed_uncertain"
    for recovered in (
        dict(detection, retry_reason="face_unverified"),
        dict(detection, retry_reason="no_dog_detected"),
        dict(detection, face={"score": 0.90, "contrast_recovered": True}),
    ):
        assert (ranking_issue(output, recovered) is None) == (score >= 0.98)
    output["candidates"][1]["label"] = "other"
    assert ranking_issue(output, detection) == "breed_uncertain"
    output["candidates"][0]["label"] = "irish_wolfhound"
    output["candidates"][1]["label"] = "scottish_deerhound"
    assert ranking_issue(output, detection) == "breed_uncertain"


def test_close_vit_race_requires_strong_face_and_concentrated_native_winner_in_pair():
    scores = [0.0] * 1000
    scores[177], scores[178] = 0.996, 0.004
    labels = {i: str(i) for i in DOG_IDS}
    labels.update({177: "Scottish deerhound", 178: "Irish wolfhound"})
    observation = dict(
        candidates=[dict(label="irish_wolfhound", score=0.19), dict(label="scottish_deerhound", score=0.17)],
        suggestions=breed_suggestions(scores, labels),
    )
    assert supported_breed(observation, strong_face=True)
    assert not supported_breed(observation, strong_face=False)
    observation["candidates"][1]["label"] = "beagle"
    assert not supported_breed(observation, strong_face=True)


def test_tentative_names_and_details_share_resnet_but_scores_cannot_authorize_a_report():
    case = tentative()
    original = deepcopy(case)
    assessment = describe_assessment(case)
    assert assessment["possible_matches"] == ["Scottish deerhound", "Irish wolfhound", "Airedale"]
    assert assessment["guesses"][2]["score_text"] == "2.0%"
    assert "ResNet-50" in assessment["source"]
    assert not assessment["candidates"]
    state, _ = decision_context(case, 3)
    assert "suggestions" not in state["comparison"]["views"][0]["rankings"][0]
    assert not state["comparison"]["report_eligible_ids"]
    assert state["comparison"]["candidates"][0]["class_id"] == 30
    assert case == original
    case.update(status="awaiting_photo", request={"reason": "ambiguous_scores"}, report=None)
    assert describe_assessment(case)["possible_matches"] == assessment["possible_matches"]


@pytest.mark.parametrize(
    "issue", ["non_dog", "wrong_id", "missing", "truncated", "duplicate", "wrong_model", "invalid_score"]
)
def test_rejected_suggestion_never_reveals_vit_on_either_report_type(issue):
    case = tentative()
    output = case["events"][1]["output"]
    alt = output["suggestions"]
    if issue == "non_dog":
        output["suggestions"] = ranked(285)
    elif issue == "wrong_id":
        alt["native_top_id"] = 285
    elif issue == "missing":
        output["suggestions"] = None
    elif issue == "truncated":
        del alt["candidates"][2:]
    elif issue == "duplicate":
        alt["candidates"][2]["class_id"] = 177
    elif issue == "wrong_model":
        alt["revision"] = "unreviewed"
    else:
        alt["candidates"][1]["score"] = float("nan")
    output["candidates"][0]["score"], output["margin"] = 0.9, 0.7
    for outcome in ["inconclusive", "visual_matches"]:
        case["report"].update(outcome=outcome, selected_result_id=2 if outcome == "visual_matches" else None)
        decision = describe_assessment(case)
        assert not compare(case)["report_eligible_ids"]
        assert (
            not decision["candidates"]
            and not decision["possible_matches"]
            and not decision["review_result_id"]
        )


def test_conflicts_are_within_models_and_a_rejected_view_cannot_veto_a_retake():
    case = tentative()
    followup = deepcopy(case["events"])
    for event in followup:
        event.update(id=event["id"] + 2, photo_id="photo-2")
    case["photos"].append(dict(id="photo-2"))
    case["events"].extend(followup)
    assert compare(case)["relation"] == "agreement"
    # Keep the ViT leader fixed and change only the second model's leading breed.
    alt = followup[1]["output"]["suggestions"]
    alt["native_top_id"] = alt["candidates"][0]["class_id"] = 162
    alt["candidates"][0]["label"] = "beagle"
    assert compare(case)["relation"] == "disagreement"
    assert not describe_assessment(case)["possible_matches"]
    case["events"][0]["output"]["quality_flags"] = ["subject_low_detail"]
    assert describe_assessment(case)["possible_matches"][0] == "Beagle"


@pytest.mark.parametrize(
    "flag",
    [
        "low_detail",
        "subject_exposure",
        "small_subject",
        "multiple_dogs",
        "no_dog_detected",
        "detector_unavailable",
    ],
)
def test_resnet_cannot_overrule_rejected_subjects(flag):
    case = tentative()
    case["events"][0]["output"]["quality_flags"] = [flag]
    summary = describe_assessment(case)
    assert not summary["possible_matches"] and not summary["candidates"] and not summary["review_result_id"]
