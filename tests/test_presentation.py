import copy

import pytest

from breedframe.presentation import describe_assessment


def case_with_rankings():
    return {
        "status": "complete",
        "photos": [{"id": "photo-1"}],
        "events": [
            {
                "id": 1,
                "kind": "tool",
                "tool": "inspect_image",
                "status": "ok",
                "photo_id": "photo-1",
                "output": {
                    "quality_flags": [],
                    "detection": {"status": "checked", "boxes": [[0, 0, 1, 1]], "dog_score": 0.84},
                },
            },
            {
                "id": 2,
                "kind": "tool",
                "tool": "classify_breed",
                "status": "ok",
                "photo_id": "photo-1",
                "output": {
                    "candidates": [
                        {"class_id": 30, "label": "beagle", "score": 0.175},
                        {"class_id": 23, "label": "english_foxhound", "score": 0.112},
                        {"class_id": 19, "label": "walker_hound", "score": 0.099},
                        {"class_id": 41, "label": "basset", "score": 0.035},
                        {"class_id": 50, "label": "bluetick", "score": 0.01},
                    ],
                    "margin": 0.063,
                },
            },
        ],
        "report": {"outcome": "inconclusive", "candidates": []},
    }


def test_clear_subject_shows_three_names_without_scores_or_a_strong_report():
    case = case_with_rankings()
    before = copy.deepcopy(case)
    summary = describe_assessment(case)
    assert summary["title"] == "Possible visual matches"
    assert summary["possible_matches"] == ["Beagle", "English foxhound", "Walker hound"]
    assert not summary["candidates"]
    assert summary["guesses"][0]["score_text"] == "17.5%"
    assert summary["guesses"][1]["score_text"] == "11.2%"
    assert "%" not in summary["detail"] and "Beagle" not in summary["title"]
    assert "uncalibrated" in summary["score_note"]
    assert case == before


def test_only_selected_eligible_current_result_receives_a_headline():
    case = case_with_rankings()
    rank = case["events"][-1]["output"]
    rank["candidates"][0]["score"] = 0.8
    rank["margin"] = 0.688
    assert not describe_assessment(case)["candidates"]
    case["report"].update(outcome="visual_matches", selected_result_id=2)
    summary = describe_assessment(case)
    assert summary["title"] == "Top visual match: Beagle"
    assert summary["source"] == "photo-1 · whole photo · event 2"
    assert len(summary["candidates"]) == 3 and len(summary["guesses"]) == 5
    assert not summary["possible_matches"]
    for status in ["running", "ready", "incomplete", "awaiting_photo"]:
        case["status"] = status
        assert not describe_assessment(case)["candidates"]
    case["status"] = "complete"
    case["report"]["selected_result_id"] = 1
    assert not describe_assessment(case)["candidates"]
    case["report"]["selected_result_id"] = 2
    case["events"][0]["output"].pop("detection")
    assert not describe_assessment(case)["candidates"]


def test_unclassified_followup_does_not_reuse_an_earlier_photos_match():
    case = case_with_rankings()
    case["photos"].append({"id": "photo-2"})
    summary = describe_assessment(case)
    assert summary["possible_matches"] == summary["candidates"] == summary["guesses"] == []
    assert summary["source"] is None
    assert "current photo has no classification result" in summary["detail"]


def test_conflicting_region_is_named_and_never_averaged_with_whole_photo():
    case = case_with_rankings()
    region = copy.deepcopy(case["events"][-1])
    region.update(id=3, tool="classify_region", input={"region_id": "region-1"})
    region["output"]["region_inspection"] = case["events"][0]["output"]
    region["output"]["candidates"][0].update(class_id=2, label="golden_retriever", score=0.233)
    case["events"].append(region)
    summary = describe_assessment(case)
    assert not summary["candidates"]
    assert summary["guesses"][0]["score_text"] == "23.3%"
    assert summary["source"] == "photo-1 · region-1 · event 3"
    assert not summary["possible_matches"]
    assert "disagree" in summary["title"]


def test_failed_ranking_is_not_presented_as_a_match():
    case = case_with_rankings()
    case["events"][-1]["status"] = "error"
    assert describe_assessment(case)["guesses"] == []


def test_ties_and_incomplete_labels_stay_out_of_headline():
    case = case_with_rankings()
    candidates = case["events"][-1]["output"]["candidates"]
    candidates[1]["score"] = candidates[0]["score"]
    candidates[0]["unresolved_label"] = True
    summary = describe_assessment(case)
    assert not summary["candidates"] and "incomplete" in summary["detail"]
    assert summary["guesses"][0]["display_label"] == "Beagle (label incomplete)"
    assert summary["guesses"][0]["score_text"] == summary["guesses"][1]["score_text"]


def test_failed_selection_never_inherits_a_whole_photo_match():
    case = case_with_rankings()
    case["events"][-1]["output"].update(
        candidates=[{"class_id": 30, "label": "beagle", "score": 0.9}], margin=0.85
    )
    case["report"].update(outcome="visual_matches", selected_result_id=2)
    case["photos"][0]["regions"] = [{"id": "region-1"}]
    case["events"].append(dict(id=3, kind="tool", tool="classify_region", status="error", photo_id="photo-1"))
    summary = describe_assessment(case)
    assert summary["guesses"] == summary["candidates"] == []
    assert summary["source"] is None and "selected area" in summary["detail"]


@pytest.mark.parametrize("status", ["ready", "running", "incomplete", "awaiting_photo"])
def test_unfinished_or_missing_request_does_not_publish_names(status):
    case = case_with_rankings()
    case.update(status=status, report=None)
    summary = describe_assessment(case)
    assert not summary["possible_matches"] and not summary["candidates"] and not summary["review_result_id"]


def test_clear_view_can_show_suggestions_while_waiting_for_another_photo_but_not_after_partial_stop():
    case = case_with_rankings()
    case.update(status="awaiting_photo", report=None, request={"reason": "ambiguous_scores"})
    assert len(describe_assessment(case)["possible_matches"]) == 3
    case.update(status="complete", request=None, report={"outcome": "inconclusive", "completed_by": "user"})
    assert not describe_assessment(case)["possible_matches"]


@pytest.mark.parametrize(
    "flag",
    [
        "small_subject",
        "low_resolution",
        "exposure",
        "subject_low_detail",
        "multiple_dogs",
        "no_dog_detected",
        "detector_unavailable",
    ],
)
def test_any_quality_flag_blocks_suggestions_and_confirmation(flag):
    case = case_with_rankings()
    case["events"][0]["output"]["quality_flags"] = [flag]
    summary = describe_assessment(case)
    assert not summary["possible_matches"] and not summary["candidates"]
    assert summary["review_result_id"] is None


@pytest.mark.parametrize(
    "score,automatic",
    [(None, False), (True, False), (1.1, False), (0.598, False), (2 / 3, True), (0.824, True)],
)
def test_dog_detector_score_controls_visibility_independently_of_breed_score(score, automatic):
    case = case_with_rankings()
    detection = case["events"][0]["output"]["detection"]
    if score is None:
        detection.pop("dog_score")
    else:
        detection["dog_score"] = score
    summary = describe_assessment(case)
    assert bool(summary["possible_matches"]) == automatic
    assert summary["review_result_id"] == (None if automatic else 2)
    assert not summary["candidates"]


def test_confident_breed_score_cannot_bypass_ambiguous_subject_or_legacy_inspection():
    case = case_with_rankings()
    case["events"][1]["output"]["candidates"][0]["score"] = 0.81
    case["events"][1]["output"]["margin"] = 0.698
    case["report"].update(outcome="visual_matches", selected_result_id=2)
    inspection = case["events"][0]["output"]
    inspection["detection"]["dog_score"] = 0.598
    summary = describe_assessment(case)
    assert summary["review_result_id"] == 2 and not summary["candidates"] and not summary["possible_matches"]
    inspection.pop("detection")
    legacy = describe_assessment(case)
    assert legacy["review_result_id"] is None and not legacy["possible_matches"] and not legacy["candidates"]


def test_usable_repeat_preserves_model_order_and_mentions_agreement():
    case = case_with_rankings()
    followup = copy.deepcopy(case["events"])
    for event in followup:
        event.update(photo_id="photo-2", id=event["id"] + 2)
    followup[1]["output"]["candidates"][1:3] = reversed(followup[1]["output"]["candidates"][1:3])
    case["photos"].append({"id": "photo-2"})
    case["events"].extend(followup)
    summary = describe_assessment(case)
    assert summary["possible_matches"] == ["Beagle", "Walker hound", "English foxhound"]
    assert "agrees" in summary["context"] and "photo-2" in summary["source"]
    followup[1]["output"]["candidates"][0].update(class_id=2, label="golden_retriever")
    assert not describe_assessment(case)["possible_matches"]
