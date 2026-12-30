"""Guard the private, local veto and its interaction with tentative matches."""

from copy import deepcopy
import json

import numpy as np
from PIL import Image
import pytest

from breedframe import screening, subjects
from breedframe.agent import Agent
from breedframe.evidence import compare, ranking_issue
from breedframe.policies import RulesController, decision_context
from breedframe.presentation import describe_assessment
from breedframe.store import Store
from breedframe.suggestions import DOG_IDS
from conftest import VISIBLE_DOG
from test_agent import FakeClassifier, textured_photo


def assess(inside=4, outside=0, known=0, negative=0, obstruction=0, native=162, leader=162, rival=-1):
    breed = [-5.0] * (len(DOG_IDS) + len(screening.OUTSIDE))
    breed[leader - DOG_IDS.start] = inside
    breed[rival] = outside
    view = (
        [0.0] * len(screening.CLEAR) + [obstruction] + [0.0] * (len(screening.OBSCURED + screening.GROUP) - 1)
    )
    projection = [negative] * 6 + [known] * 19
    return screening.screening_result(breed, view, projection, native)


def test_projection_identity_and_scope(tmp_path, monkeypatch):
    from hashlib import sha256

    assert sha256(screening.LOOKALIKES.read_bytes()).hexdigest() == screening.WEIGHTS_SHA256
    params = np.load(screening.LOOKALIKES, allow_pickle=False)
    assert params.shape == (769, 25) and np.isfinite(params).all()
    for f in screening.SCREEN_FILES:
        (tmp_path / f).write_bytes(b"test")
        monkeypatch.setitem(screening.SCREEN_FILES, f, sha256(b"test").hexdigest())
    screening.verify_screen(tmp_path)
    (tmp_path / "tokenizer.json").write_bytes(b"other")
    with pytest.raises(ValueError, match="tokenizer.json"):
        screening.verify_screen(tmp_path)
    monkeypatch.setattr(screening, "LOOKALIKES", tmp_path / "config.json")
    with pytest.raises(ValueError, match="lookalike weights"):
        screening.verify_screen(tmp_path)


def test_projection_training_does_not_use_evaluation_images():
    import csv
    from breedframe.config import ROOT

    def rows(filename):
        with (ROOT / "docs/evidence" / filename).open() as f:
            return list(csv.DictReader(f))

    train = rows("photo-screen/split.csv")
    tests = rows("scout-external/inputs.csv") + rows("public-followup/inputs.csv")
    assert len(train) == len({r["pixels_sha256"] for r in train}) == 2481
    assert sum(r["split"] == "fit" for r in train) == 1977
    assert {r["pixels_sha256"] for r in train}.isdisjoint(r["pixels_sha256"] for r in tests)
    assert {"pet-" + r["id"] for r in train}.isdisjoint(r["photo"] for r in tests)
    supported = {
        r["label"] for r in rows("photo-screen/validation.csv") if r["outside_or_incomplete"] == "False"
    }
    mapped = {r["reference"]: int(r["resnet_id"]) for r in tests if r["cohort"] == "shared"}
    assert {mapped[name] for name in supported} == screening.FITTED
    assert set(mapped.values()) == set(DOG_IDS) - screening.UNSHARED


def test_veto_is_not_a_third_source_of_names():
    assert assess()["in_scope"] and assess()["agrees"]
    assert not assess(negative=0.4, known=0.1)["in_scope"]
    assert not assess(outside=7)["in_scope"]
    assert not assess(inside=0, outside=0.1, negative=0.22)["in_scope"]
    assert not assess(native=202)["in_scope"]
    assert not assess(native=300)["in_scope"]
    assert not assess(native=163)["agrees"]
    assert set(assess()) == {"revision", "weights", "in_scope", "agrees", "visibility"}
    with pytest.raises(ValueError, match="Invalid visual"):
        assess(outside=float("nan"))


def test_projection_cannot_reject_or_whitelist_breeds_absent_from_training():
    assert len(screening.FITTED) == 19
    assert not screening.FITTED & screening.UNSHARED
    for native in set(DOG_IDS) - screening.FITTED - screening.UNSHARED:
        assert assess(native=native, leader=native, negative=0.9)["in_scope"]
        assert not assess(native=native, leader=native, known=0.9, outside=7)["in_scope"]


def test_direct_lookalike_can_veto_even_when_projection_is_weak():
    for native in (162, 163):
        for rival in screening.LOOKALIKE_IDS:
            result = assess(native=native, leader=native, outside=4.1, rival=rival - DOG_IDS.start)
            assert not result["in_scope"] and not result["agrees"]


def test_only_a_fitted_candidate_can_use_strong_projection_support():
    assert assess(known=0.50, outside=7)["in_scope"]
    assert not assess(known=0.49, outside=7)["in_scope"]
    assert not assess(known=0.50, negative=0.51)["in_scope"]
    assert not assess(native=163, leader=163, known=0.50, outside=7)["in_scope"]


def test_uncertain_face_needs_an_ordinary_full_view():
    questionable = assess(obstruction=1)
    face = {"strong_features": True, "min_contrast": 35}
    assert screening.screen_issue(questionable, face) is None
    assert screening.screen_issue(questionable, face, recovered=True) == "face_unverified"
    assert screening.screen_issue(questionable, dict(face, partial_view=True)) == "face_unverified"
    assert screening.screen_issue(questionable, dict(face, dark_detail_recovered=True)) == "face_unverified"


def test_rechecking_screen_on_saved_cases_preserves_historical_decisions():
    output = FakeClassifier().classify(None, with_suggestions=True)
    detection = {"dog_score": 0.9, "face": {"score": 0.9, "fraction": 0.2}, "screen_required": True}
    assert ranking_issue(output, detection) is None
    output["screen"] = assess(obstruction=1.5)
    assert ranking_issue(output, detection) is None
    for update in ({"partial_view": True}, {"dark_detail_recovered": True}):
        assert (
            ranking_issue(output, dict(detection, face={**detection["face"], **update})) == "face_unverified"
        )
    output["screen"] = assess(native=163)
    assert ranking_issue(output, detection) is None
    detection["face"]["dark_detail_recovered"] = True
    assert ranking_issue(output, detection) == "breed_uncertain"
    del detection["face"]["dark_detail_recovered"]
    for bogus in (None, {}, dict(assess(), revision="missing"), dict(assess(), weights="missing")):
        assert ranking_issue(dict(output, screen=bogus), detection) == "breed_uncertain"
    del output["screen"]
    assert ranking_issue(output, detection) == "breed_uncertain"
    del detection["screen_required"]
    assert ranking_issue(output, detection) is None


@pytest.mark.parametrize(
    "block,issue", [(dict(negative=0.9), "breed_uncertain"), (dict(obstruction=4), "face_unverified")]
)
def test_rejection_redacts_whole_and_region_and_does_not_poison_a_retake(tmp_path, single_dog, block, issue):
    class Screened(FakeClassifier):
        reject = True

        def classify(self, path, *, with_suggestions=False, subject=None):
            out = super().classify(path, with_suggestions=with_suggestions)
            if self.reject:
                out["screen"] = assess(**block)
                if "obstruction" in block:
                    out["screen"]["visibility"] = "group"
            return out

    classifier = Screened()
    store = Store(tmp_path)
    agent = Agent(store, RulesController(), classifier)
    case = store.create(textured_photo())
    agent.run(case)
    store.add_region(case, dict(photo_id="photo-1", left=0, top=0, right=0.9, bottom=1))
    agent.run(case)
    saved = store.load(case["id"])
    for result in (saved, decision_context(saved, 4)[0], compare(saved), describe_assessment(saved)):
        assert "beagle" not in json.dumps(result).lower()
    assert [r["quality_flags"] for r in compare(saved)["views"][0]["rankings"]] == [[issue], [issue]]
    assert not describe_assessment(saved)["possible_matches"]
    classifier.reject = False
    store.add_photo(saved, textured_photo(13))
    agent.run(saved)
    assert compare(saved)["ranked_photo_count"] == 1
    assert saved["report"]["candidates"][0]["supporting_photo_ids"] == ["photo-2"]


def dark_texture():
    y, x = np.indices((240, 320))
    return Image.fromarray(np.uint8(12 + 32 * ((x // 3 + y // 4) % 2))).convert("RGB")


def test_dark_recovery_needs_visible_texture_in_each_patch_and_original_detection():
    image = dark_texture()
    metrics, issue = subjects.inspect_face(image, VISIBLE_DOG)
    assert not issue and metrics["dark_detail_recovered"]
    assert subjects.inspect_face(image, VISIBLE_DOG, allow_partial_contrast=False)[1] == "face_exposure"
    for index in [1, 2]:
        partial = deepcopy(VISIBLE_DOG)
        partial["face"][index] = []
        assert subjects.inspect_face(image, partial)[1] == "face_exposure"
    image.paste((25, 25, 25), (110, 75, 146, 115))
    assert subjects.inspect_face(image, VISIBLE_DOG)[1] == "face_exposure"
    assert (
        subjects.inspect_face(Image.new("RGB", image.size, (10, 10, 10)), VISIBLE_DOG)[1] == "face_exposure"
    )


def test_cropped_landmark_rejects_even_a_high_confidence_face():
    dog = deepcopy(VISIBLE_DOG)
    dog["face"][0][1] = 0.99
    measurements, issue = subjects.inspect_face(dark_texture(), dog)
    assert issue == "face_unverified" and measurements["clipped_landmark"]


def test_even_a_partial_second_detection_at_the_edge_blocks_the_list(tmp_path, monkeypatch):
    main = dict(VISIBLE_DOG, box=[0, 0, 0.88, 1])
    partial = dict(box=[0.91, 0.0, 1, 0.24], score=0.61)
    monkeypatch.setattr(subjects, "detect_dogs", lambda *_: [main, partial])
    store = Store(tmp_path)
    case = store.create(textured_photo())
    Agent(store, RulesController(), FakeClassifier()).run(case)
    assert case["request"]["reason"] == "multiple_dogs"
    assert not compare(case)["views"][0]["rankings"]
    result = describe_assessment(case)
    assert result["photo_rejected"] and not result["possible_matches"] and not result["guesses"]


def test_only_a_detailed_first_pass_can_resolve_a_scene_warning():
    warning = assess(obstruction=4)
    detailed = {"strong_features": True, "min_contrast": 21}
    assert screening.screen_issue(warning, detailed) is None
    assert screening.screen_issue(warning, detailed, recovered=True) == "face_unverified"
    assert screening.screen_issue(warning, dict(detailed, min_contrast=19)) == "face_unverified"
    assert screening.screen_issue(warning, dict(detailed, strong_features=False)) == "face_unverified"
    assert screening.screen_issue(dict(warning, visibility="group"), detailed) == "face_unverified"


def test_dark_face_needs_two_strong_eyes_and_absolute_detail():
    low_eye = deepcopy(VISIBLE_DOG)
    low_eye["face"][1][2] = 0.79
    assert subjects.inspect_face(dark_texture(), low_eye)[1] == "face_exposure"
    # The relative range is large, but local texture is still weak in every patch.
    y, x = np.indices((240, 320))
    dim = Image.fromarray(np.uint8(18 + 20 * ((x // 3 + y // 4) % 2))).convert("RGB")
    assert subjects.inspect_face(dim, VISIBLE_DOG)[1] == "face_exposure"


def test_dark_recovery_never_qualifies_for_single_headline(tmp_path, single_dog):
    import io

    raw = io.BytesIO()
    image = dark_texture()
    image.paste((115, 115, 115), (0, 0, 320, 48))
    image.save(raw, format="PNG")
    store = Store(tmp_path)
    case = store.create(raw.getvalue())
    Agent(store, RulesController(), FakeClassifier()).run(case)
    assert case["events"][0]["output"]["detection"]["face"]["dark_detail_recovered"]
    assert not compare(case)["report_eligible_ids"]
    assert describe_assessment(case)["possible_matches"] == ["Beagle", "Bloodhound", "Bluetick"]
