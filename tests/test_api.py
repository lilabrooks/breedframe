import time
import json
import httpx
from fastapi.testclient import TestClient
import pytest
from breedframe import app as api
from breedframe.agent import Agent
from breedframe.store import Store
from test_agent import photo, textured_photo, FakeClassifier, ScriptedController


pytestmark = pytest.mark.usefixtures("single_dog")


def model_files(directory):
    directory.mkdir()
    (directory / "model.safetensors").write_bytes(b"fake weights; API tests use FakeClassifier")
    (directory / "config.json").write_text(json.dumps({"id2label": {str(i): str(i) for i in range(120)}}))
    (directory / "preprocessor_config.json").write_text('{"size": 224}')


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = Store(tmp_path / "cases")
    model_dir = tmp_path / "ready-model"
    model_files(model_dir)
    monkeypatch.setattr(api, "MODEL_DIR", model_dir)
    monkeypatch.setattr(api, "verify_resnet", lambda: None)
    monkeypatch.setattr(api, "verify_screen", lambda: None)
    monkeypatch.setattr(api, "verify_counter", lambda: None)
    monkeypatch.setattr(api, "verify_controller", lambda *args: None)
    fake = FakeClassifier()
    controller = ScriptedController(
        [
            ("inspect_image", {"photo_id": "photo-1"}),
            ("request_another_photo", {"reason": "low_resolution", "view": "closer_full_body"}),
            ("inspect_image", {"photo_id": "photo-2"}),
            ("classify_breed", {"photo_id": "photo-2"}),
            ("finish_assessment", {"outcome": "visual_matches", "selected_result_id": 4}),
        ]
    )
    monkeypatch.setattr(api, "store", store)
    monkeypatch.setattr(api, "classifier", fake)
    monkeypatch.setattr(api, "agent", Agent(store, controller, fake))
    yield TestClient(api.app)
    deadline = time.monotonic() + 5
    while api.busy.locked() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not api.busy.locked()


def terminal(client, case_id):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        case = client.get(f"/api/cases/{case_id}").json()
        if case["status"] not in {"ready", "running"} and not api.busy.locked():
            return case
        time.sleep(0.01)
    raise AssertionError("Case did not stop")


def test_http_upload_pause_resume_and_pixels(client):
    response = client.post(
        "/api/cases", files={"photo": ("private-beagle.jpg", photo(size=(48, 32)), "image/png")}
    )
    assert response.status_code == 202
    case_id = response.json()["id"]
    paused = terminal(client, case_id)
    assert paused["status"] == "awaiting_photo"
    assert "private-beagle" not in str(paused)
    response = client.post(
        f"/api/cases/{case_id}/photos", files={"photo": ("another.png", textured_photo(), "image/png")}
    )
    assert response.status_code == 202
    resumed = terminal(client, case_id)
    assert resumed["status"] == "complete"
    assert len(resumed["photos"]) == 2
    assert resumed["events"][:2] == paused["events"]
    image = client.get(f"/api/cases/{case_id}/photos/photo-2")
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"
    assert "no-store" in image.headers["cache-control"]


def test_same_origin_and_upload_validation(client):
    response = client.post(
        "/api/cases",
        headers={"origin": "https://example.com"},
        files={"photo": ("x.png", photo(), "image/png")},
    )
    assert response.status_code == 403
    response = client.post("/api/cases", files={"photo": ("x.png", b"junk", "image/png")})
    assert response.status_code == 422
    assert not api.busy.locked()
    assert client.get("/api/cases/not-an-id").status_code == 422


def test_concurrent_work_is_rejected(client):
    api.busy.acquire()
    try:
        response = client.post("/api/cases", files={"photo": ("x.png", photo(), "image/png")})
        assert response.status_code == 409
    finally:
        api.busy.release()


@pytest.mark.parametrize("case_id", ["A" * 32, "a" * 31, "a" * 33, "12345678-1234-1234-1234-123456789abc"])
def test_only_canonical_case_ids_are_accepted(client, case_id):
    assert client.get(f"/api/cases/{case_id}").status_code == 422


@pytest.mark.parametrize(
    ("filename", "suffix"),
    [
        ("case.json", ""),
        ("photo-1.png", "/photos/photo-1"),
        ("photo-1-region-1.png", "/photos/photo-1/regions/region-1"),
    ],
)
def test_case_reads_reject_linked_files(client, tmp_path, filename, suffix):
    case = api.store.create(photo())
    case["photos"][0]["regions"] = [{"id": "region-1"}]
    api.store.save(case)
    outside = tmp_path / "outside"
    outside.write_text(json.dumps(case))
    path = api.store.directory(case["id"]) / filename
    path.unlink(missing_ok=True)
    path.symlink_to(outside)
    response = client.get(f"/api/cases/{case['id']}{suffix}")
    assert response.status_code == 422
    assert str(outside) not in response.text


def test_linked_case_directory_is_never_loaded(client, tmp_path):
    case = api.store.create(photo())
    directory = api.store.directory(case["id"])
    outside = directory.rename(tmp_path / "outside")
    directory.symlink_to(outside, target_is_directory=True)
    assert client.get(f"/api/cases/{case['id']}").status_code == 422
    assert client.get("/api/cases").json() == []
    api.store.recover()
    assert json.loads((outside / "case.json").read_text()) == case


def test_saved_ids_cannot_select_other_files(client):
    case = api.store.create(photo())
    case["photos"][0]["id"] = "other"
    api.store.save(case)
    base = f"/api/cases/{case['id']}/photos"
    assert client.get(f"{base}/other").status_code == 422
    case["photos"][0].update(id="photo-1", regions=[{"id": "other"}])
    api.store.save(case)
    assert client.get(f"{base}/photo-1/regions/other").status_code == 422
    assert client.get(f"{base}/photo-1/regions/region-1").status_code == 422


@pytest.mark.parametrize(
    ("length", "status", "detail"),
    [
        ("invalid", 400, "Invalid content length."),
        (str(api.MAX_UPLOAD + 1024 * 1024 + 1), 413, "Upload exceeds 12 MiB plus form overhead."),
        (None, 411, "Content-Length required."),
    ],
)
def test_content_length_rejected_before_creating_case(client, length, status, detail):
    request = client.build_request("POST", "/api/cases", files={"photo": ("x.png", photo(), "image/png")})
    if length is None:
        del request.headers["content-length"]
    else:
        request.headers["content-length"] = length
    response = client.send(request)
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert not list(api.store.root.iterdir())
    assert not api.busy.locked()


def test_untrusted_host_is_rejected(client):
    response = client.get("/api/cases", headers={"host": "example.com"})
    assert response.status_code == 400
    assert response.text == "Invalid host header"


@pytest.mark.parametrize("controller_ready", [True, False])
@pytest.mark.parametrize(
    "missing_asset", [None, "model.safetensors", "config.json", "preprocessor_config.json"]
)
def test_health_reports_controller_and_asset_availability(
    client, monkeypatch, tmp_path, controller_ready, missing_asset
):
    model_dir = tmp_path / "model"
    model_files(model_dir)
    if missing_asset:
        (model_dir / missing_asset).unlink()
    monkeypatch.setattr(api, "MODEL_DIR", model_dir)

    def verify(*args):
        if not controller_ready:
            raise ValueError("private controller diagnostic")

    monkeypatch.setattr(api, "verify_controller", verify)
    response = client.get("/api/health")
    assert response.status_code == 200
    health = response.json()
    assert health["classifier_ready"] is (missing_asset is None)
    assert health["ready"] is (controller_ready and missing_asset is None)
    if not controller_ready:
        assert "private controller diagnostic" not in response.text
        assert "run setup again" in health["detail"]


def test_background_error_retains_evidence_and_releases_job(client, monkeypatch):
    def fail_after_evidence(case, **kwargs):
        case["events"].append({"id": 1, "kind": "test_evidence", "status": "ok"})
        raise RuntimeError("Unexpected application failure")

    monkeypatch.setattr(api.agent, "run", fail_after_evidence)
    response = client.post("/api/cases", files={"photo": ("x.png", photo(), "image/png")})
    assert response.status_code == 202
    case = terminal(client, response.json()["id"])
    assert case["status"] == "incomplete"
    assert case["stop_reason"] == "Application error: RuntimeError. Earlier evidence retained."
    assert case["events"] == [{"id": 1, "kind": "test_evidence", "status": "ok"}]
    assert api.active_job["id"] is None
    assert not api.busy.locked()


def test_partial_followup_region_export_and_delete(client):
    from breedframe.policies import RulesController

    response = client.post("/api/cases", files={"photo": ("tiny.png", photo(size=(48, 32)), "image/png")})
    case_id = response.json()["id"]
    assert terminal(client, case_id)["status"] == "awaiting_photo"
    partial = client.post(f"/api/cases/{case_id}/finish-partial").json()
    assert partial["report"]["completed_by"] == "user"
    assert partial["report"]["outcome"] == "inconclusive"
    api.agent.controller = RulesController()
    response = client.post(
        f"/api/cases/{case_id}/photos", files={"photo": ("new.png", textured_photo(), "image/png")}
    )
    assert response.status_code == 202
    finished = terminal(client, case_id)
    assert finished["report"]["outcome"] == "visual_matches"
    assert finished["report_history"][0]["completed_by"] == "user"
    response = client.post(
        f"/api/cases/{case_id}/regions",
        json=dict(photo_id="photo-2", left=0.0, top=0.0, right=0.8, bottom=1.0),
    )
    assert response.status_code == 202
    region_case = terminal(client, case_id)
    assert region_case["attempts"]["photo-2"] == 5
    assert region_case["report"]["comparison"]["ranked_photo_count"] == 1
    assert client.get(f"/api/cases/{case_id}/photos/photo-2/regions/region-1").status_code == 200
    report = client.get(f"/api/cases/{case_id}/report")
    assert report.status_code == 200 and "attachment" in report.headers["content-disposition"]
    assert "region-1" in report.text and "raw score" in report.text
    assert client.request("DELETE", f"/api/cases/{case_id}", json={}).status_code == 200
    assert client.get(f"/api/cases/{case_id}").status_code == 404
    assert not api.store.directory(case_id).exists()


def test_saved_tentative_match_uses_same_summary_in_api_and_report(client):
    from test_presentation import case_with_rankings

    case = api.store.create(textured_photo())
    case.update(events=case_with_rankings()["events"], status="complete")
    case["report"] = {"outcome": "inconclusive", "candidates": []}
    api.store.save(case)
    response = client.get(f"/api/cases/{case['id']}")
    summary = response.json()["assessment"]
    assert summary["title"] == "Possible visual matches"
    assert summary["possible_matches"] == ["Beagle", "English foxhound", "Walker hound"]
    assert not summary["candidates"] and summary["guesses"][0]["score_text"] == "17.5%"
    report = client.get(f"/api/cases/{case['id']}/report").text
    assert summary["title"] in report
    assert summary["detail"] in report
    assert all(label in report for label in summary["possible_matches"])
    assert all(hidden not in report.lower() for hidden in ["0.175000", "17.5%", "basset", "bluetick"])
    optional = client.get(f"/api/cases/{case['id']}/report?include_guesses=true").text
    assert summary["title"] in optional and "beagle: raw score 0.175000" in optional
    assert api.store.load(case["id"])["report"]["outcome"] == "inconclusive"


def test_clear_cases_removes_photos_reports_and_cases_beyond_recent_list(client):
    case_ids = []
    for index in range(41):
        case = api.store.create(photo())
        case["status"] = ["complete", "awaiting_photo", "incomplete"][index % 3]
        case["report"] = {"outcome": "inconclusive", "candidates": []}
        api.store.save(case)
        case_ids.append(case["id"])
    unrelated = api.store.root / "notes.txt"
    unrelated.write_text("Keep unrelated files.")
    assert len(client.get("/api/cases").json()) == 40
    response = client.request("DELETE", "/api/cases", json={})
    assert response.status_code == 200
    assert response.json() == {"deleted_count": 41}
    assert client.get("/api/cases").json() == []
    assert all(not api.store.directory(case_id).exists() for case_id in case_ids)
    assert unrelated.read_text() == "Keep unrelated files."
    assert client.request("DELETE", "/api/cases", json={}).json() == {"deleted_count": 0}
    assert not api.busy.locked()


@pytest.mark.parametrize("operation", ["ready", "running", "baseline"])
def test_clear_cases_checks_all_operations_before_deleting_any(client, operation):
    completed = api.store.create(photo())
    completed["status"] = "complete"
    api.store.save(completed)
    active = api.store.create(photo())
    active["status"] = operation if operation != "baseline" else "complete"
    if operation == "baseline":
        active["baseline"] = {"status": "running"}
    api.store.save(active)
    response = client.request("DELETE", "/api/cases", json={})
    assert response.status_code == 422
    assert api.store.load(completed["id"]) == completed
    assert api.store.load(active["id"]) == active
    assert not api.busy.locked()


def test_clear_cases_rejects_busy_and_cross_origin_requests(client):
    case = api.store.create(photo())
    case["status"] = "complete"
    api.store.save(case)
    api.busy.acquire()
    try:
        assert client.request("DELETE", "/api/cases", json={}).status_code == 409
    finally:
        api.busy.release()
    response = client.request("DELETE", "/api/cases", json={}, headers={"origin": "https://example.com"})
    assert response.status_code == 403
    assert api.store.load(case["id"]) == case


def test_clear_cases_rejects_mismatched_saved_identifiers_before_deleting(client):
    import json

    case = api.store.create(photo())
    case["status"] = "complete"
    api.store.save(case)
    other = api.store.create(photo())
    other.update(status="complete", id=case["id"])
    other_path = next(p for p in api.store.root.glob("*/case.json") if p.parent.name != case["id"])
    other_path.write_text(json.dumps(other))
    assert client.get(f"/api/cases/{other_path.parent.name}").status_code == 422
    assert client.request("DELETE", "/api/cases", json={}).status_code == 422
    assert api.store.load(case["id"]) == case
    assert other_path.exists()
    assert not api.busy.locked()


@pytest.mark.parametrize(
    "failure", [httpx.ConnectError("offline"), httpx.ReadTimeout("slow"), ValueError("wrong digest")]
)
def test_health_controller_failure_and_recovery(client, monkeypatch, failure):
    def fail(*args):
        raise failure

    monkeypatch.setattr(api, "verify_controller", fail)
    health = client.get("/api/health").json()
    assert not health["ready"] and not health["controller_ready"]
    assert health["classifier_ready"]
    assert health["controller_status"] == ("unavailable" if isinstance(failure, ValueError) else "offline")
    monkeypatch.setattr(api, "verify_controller", lambda *args: None)
    assert client.get("/api/health").json()["ready"]


@pytest.mark.parametrize(
    "asset,content",
    [
        ("model.safetensors", b""),
        ("config.json", b"broken"),
        ("config.json", b"{}"),
        ("preprocessor_config.json", b"null"),
    ],
)
def test_health_rejects_incomplete_classifier(client, asset, content):
    (api.MODEL_DIR / asset).write_bytes(content)
    health = client.get("/api/health").json()
    assert not health["ready"] and not health["classifier_ready"]
    assert health["controller_ready"]


def test_missing_suggestion_model_blocks_inference_but_saved_cases_still_open(client, monkeypatch):
    case = api.store.create(textured_photo())

    def fail():
        raise ValueError("Unexpected weights")

    monkeypatch.setattr(api, "verify_resnet", fail)
    health = client.get("/api/health").json()
    assert not health["ready"] and not health["classifier_ready"] and not health["resnet_ready"]
    assert "ResNet-50" in health["classifier_detail"]
    assert client.post("/api/demo/clear").status_code == 503
    assert client.get("/api/cases/" + case["id"]).status_code == 200


def test_missing_second_dog_detector_preserves_saved_cases_and_blocks_new_work(client, monkeypatch):
    case = api.store.create(textured_photo())

    def fail():
        raise OSError("Missing model")

    monkeypatch.setattr(api, "verify_counter", fail)
    status = client.get("/api/health").json()
    assert not status["ready"] and not status["classifier_ready"] and not status["counter_ready"]
    assert status["screen_ready"] and status["missing_classifier_files"] == ["RT-DETRv2"]
    assert client.post("/api/demo/clear").status_code == 503
    assert client.get("/api/cases/" + case["id"]).status_code == 200


def test_missing_screen_blocks_new_inference_but_preserves_saved_cases(client, monkeypatch):
    case = api.store.create(textured_photo())

    def fail():
        raise ValueError("Changed screen")

    monkeypatch.setattr(api, "verify_screen", fail)
    status = client.get("/api/health").json()
    assert not status["ready"] and not status["classifier_ready"] and not status["screen_ready"]
    assert status["resnet_ready"] and status["missing_classifier_files"] == ["SigLIP 2"]
    assert client.post("/api/demo/clear").status_code == 503
    assert client.get("/api/cases/" + case["id"]).status_code == 200


def test_invalid_saved_suggestions_stay_out_of_both_reports(client):
    from test_presentation import case_with_rankings

    case = api.store.create(textured_photo())
    saved = case_with_rankings()
    case.update(events=saved["events"], status="complete", report=saved["report"])
    case["events"][1]["output"]["suggestions"] = {"model": "microsoft/resnet-50"}
    api.store.save(case)
    url = "/api/cases/" + case["id"]
    reopened = client.get(url).json()
    assert not reopened["assessment"]["possible_matches"]
    assert "suggestions" not in reopened["comparison"]["views"][0]["rankings"][0]
    for suffix in ("/report", "/report?include_guesses=true"):
        report = client.get(url + suffix)
        assert report.status_code == 200 and "ResNet-50" not in report.text


@pytest.mark.parametrize("issue", ["disagree", "truncated", "weak_native", "missing_runner", "non_dog"])
def test_rejected_breed_evidence_stays_out_of_events_reviews_and_downloads(client, monkeypatch, issue):
    from breedframe.policies import RulesController
    from breedframe.suggestions import breed_suggestions

    class Unsupported(FakeClassifier):
        def classify(self, path, *, with_suggestions=False, subject=None):
            result = super().classify(path, with_suggestions=with_suggestions)
            native = result["suggestions"]
            if issue == "disagree":
                result["candidates"][0].update(class_id=15, label="pug")
            elif issue == "truncated":
                result["candidates"][1]["unresolved_label"] = True
            elif issue == "weak_native":
                native["native_top_score"] = native["candidates"][0]["score"] = 0.89
            elif issue == "missing_runner":
                result["candidates"].pop()
            else:
                result["suggestions"] = breed_suggestions([1.0] + [0.0] * 999, {})
            return result

    api.agent.controller = RulesController()
    monkeypatch.setattr(api.agent, "classifier", Unsupported())
    response = client.post("/api/cases", files={"photo": ("dog.png", textured_photo(), "image/png")})
    case = terminal(client, response.json()["id"])
    url = "/api/cases/" + case["id"]
    result = case["assessment"]
    if issue == "non_dog":
        assert result["photo_rejected"] and case["request"]["reason"] == "no_dog_detected"
    else:
        assert not result["photo_rejected"] and result["title"] == "No reliable breed match"
        assert case["request"]["reason"] == "breed_uncertain"
    assert not result["possible_matches"] and not result["review_result_id"] and not result["guesses"]
    assert not case["comparison"]["ranked_photo_count"] and not case["comparison"]["report_eligible_ids"]
    assert not case["allow_direct_comparison"]
    assert client.post(url + "/baseline").status_code == 422
    assert (
        client.post(url + "/subject", json=dict(photo_id="photo-1", result_id=2, clear=True)).status_code
        == 422
    )
    for suffix in ("", "/report", "/report?include_guesses=true"):
        body = client.get(url + suffix).text.lower()
        assert not any(name in body for name in ("beagle", "pug", "bloodhound", "english_foxhound"))


def test_new_tentative_list_and_opt_in_details_use_the_same_view_and_model(client, monkeypatch):
    from breedframe.policies import RulesController

    class NewRanking(FakeClassifier):
        def classify(self, path, *, with_suggestions=False, subject=None):
            r = super().classify(path, with_suggestions=with_suggestions)
            r["candidates"] = [
                dict(class_id=30, label="beagle", score=0.21),
                dict(class_id=15, label="pug", score=0.082),
            ]
            r["margin"] = 0.128
            return r

    api.agent.controller = RulesController()
    monkeypatch.setattr(api.agent, "classifier", NewRanking())
    response = client.post("/api/cases", files={"photo": ("dog.png", textured_photo(), "image/png")})
    case = terminal(client, response.json()["id"])
    url = "/api/cases/" + case["id"]
    a = case["assessment"]
    assert a["possible_matches"] == ["Beagle", "Bloodhound", "Bluetick"]
    assert a["guesses"][0]["score_text"] == "98.0%"
    assert "ResNet-50" in a["source"] and not a["candidates"]
    assert client.get(url).json()["assessment"] == a
    report = client.get(url + "/report").text
    assert "- Beagle\n- Bloodhound\n- Bluetick\n" in report
    assert all(
        x not in report.lower() for x in ["pug", "basset", "98.0%", ": raw score ", "top visual match"]
    )
    detail = client.get(url + "/report?include_guesses=true").text
    assert "beagle (rank 1): raw score 0.980000" in detail and "pug: raw score 0.082000" in detail
    assert client.post(url + "/baseline").status_code == 202
    assert terminal(client, case["id"])["direct_guesses"][0]["display_label"] == "Beagle"


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/cases",
        "/api/demo/clear",
        "/api/demo/small",
        "/api/cases/{id}/photos",
        "/api/cases/{id}/retry",
        "/api/cases/{id}/regions",
        "/api/cases/{id}/baseline",
        "/api/cases/{id}/demo-resume",
    ],
)
def test_unavailable_models_reject_inference_before_mutation(client, monkeypatch, endpoint):
    response = client.post("/api/cases", files={"photo": ("x.png", photo(size=(48, 32)), "image/png")})
    case_id = response.json()["id"]
    terminal(client, case_id)
    before = {
        str(p.relative_to(api.store.root)): p.read_bytes() for p in api.store.root.rglob("*") if p.is_file()
    }
    monkeypatch.setattr(api, "health", lambda: {"ready": False})
    url = endpoint.format(id=case_id)
    kwargs = {}
    if endpoint == "/api/cases" or endpoint.endswith("/photos"):
        kwargs["files"] = {"photo": ("x.png", textured_photo(), "image/png")}
    elif endpoint.endswith("/regions"):
        kwargs["json"] = {"photo_id": "photo-1", "left": 0, "top": 0, "right": 1, "bottom": 1}
    response = client.post(url, **kwargs)
    assert response.status_code == 503
    assert "Scout" in response.json()["detail"]
    assert not api.busy.locked()
    after = {
        str(p.relative_to(api.store.root)): p.read_bytes() for p in api.store.root.rglob("*") if p.is_file()
    }
    assert before == after
    assert client.get(f"/api/cases/{case_id}").status_code == 200
    assert client.get("/api/cases").status_code == 200
    assert client.post(f"/api/cases/{case_id}/finish-partial").status_code == 200
    assert client.get(f"/api/cases/{case_id}/report").status_code == 200


def test_direct_classification_cannot_bypass_a_failed_dog_check(client, monkeypatch):
    from breedframe.policies import RulesController

    api.agent.controller = RulesController()
    monkeypatch.setattr("breedframe.subjects.detect_dogs", lambda *_: [])
    response = client.post("/api/cases", files={"photo": ("x.png", textured_photo(), "image/png")})
    case_id = response.json()["id"]
    initial = terminal(client, case_id)
    assert initial["assessment"]["action"] == "select"
    assert initial["direct_guesses"] == []
    url = f"/api/cases/{case_id}"
    assert client.post(url + "/baseline").status_code == 422
    result = terminal(client, case_id)
    assert not result["direct_guesses"] and not result["allow_direct_comparison"]
    assert result["assessment"] == initial["assessment"]
    assert "beagle" not in client.get(url + "/report").text.lower()
    assert (
        client.post(url + "/photos", files={"photo": ("y.png", textured_photo(11), "image/png")}).status_code
        == 202
    )
    assert not terminal(client, case_id)["direct_guesses"]


def test_previous_guesses_stay_out_of_default_download_even_when_a_retake_qualifies(client):
    from test_presentation import case_with_rankings
    from breedframe.policies import RulesController

    case = api.store.create(textured_photo())
    events = case_with_rankings()["events"]
    events[0]["output"]["quality_flags"] = ["small_subject"]
    events[1]["output"]["candidates"][0].update(label="giant_schnauzer", class_id=98)
    case.update(events=events, status="awaiting_photo")
    api.store.finish_partial(case)
    url = f"/api/cases/{case['id']}"
    partial = client.get(url).json()["assessment"]
    assert partial["tag"] == "PARTIAL ASSESSMENT" and not partial["candidates"]
    assert "schnauzer" not in client.get(url + "/report").text.lower()
    api.store.add_photo(case, textured_photo(31))
    Agent(api.store, RulesController(), FakeClassifier()).run(case)
    report = client.get(url + "/report").text
    assert "Top visual match: Beagle" in report and "schnauzer" not in report.lower()
    optional = client.get(url + "/report?include_guesses=true")
    assert (
        "giant_schnauzer" not in optional.text and "with-guesses" in optional.headers["content-disposition"]
    )


def test_subject_review_is_optional_reversible_and_scoped_to_one_result(client, monkeypatch):
    from test_presentation import case_with_rankings

    case = api.store.create(textured_photo())
    saved = case_with_rankings()
    case.update(events=saved["events"], status="complete", report=saved["report"])
    case["events"][0]["output"]["detection"]["dog_score"] = 0.598
    api.store.save(case)
    url = f"/api/cases/{case['id']}"
    review = {"photo_id": "photo-1", "result_id": 2, "clear": True}
    initial = client.get(url).json()
    assert initial["assessment"]["review_result_id"] == 2 and not initial["assessment"]["possible_matches"]
    assert initial["comparison"]["ranked_photo_count"] == 0
    assert "beagle" not in client.get(url + "/report").text.lower()
    for wrong in [{"result_id": 1}, {"photo_id": "photo-2"}, {"clear": False}, {"clear": "true"}]:
        assert client.post(url + "/subject", json=review | wrong).status_code == 422
    # No model run or extra tool attempt is necessary to review stored evidence.
    monkeypatch.setattr(api, "health", lambda: {"ready": False})
    result = client.post(url + "/subject", json=review)
    assert result.status_code == 200
    confirmed = client.get(url).json()
    assert confirmed["assessment"]["subject_confirmed"]
    assert confirmed["assessment"]["possible_matches"] == ["Beagle", "English foxhound", "Walker hound"]
    assert confirmed["comparison"]["ranked_photo_count"] == 1
    assert confirmed["report"] == initial["report"] and confirmed["attempts"] == initial["attempts"]
    assert confirmed["events"][:-1] == initial["events"]
    assert confirmed["events"][-1]["kind"] == "user_action"
    assert client.post(url + "/subject", json=review).status_code == 422
    report = client.get(url + "/report").text
    assert "Beagle" in report and "confirmed" in report and "Basset" not in report and "17.5%" not in report
    undo = client.post(url + "/subject", json=review | {"clear": False})
    assert undo.status_code == 200 and undo.json()["assessment"] == initial["assessment"]
    assert "beagle" not in client.get(url + "/report").text.lower()
    assert client.post(url + "/subject", json=review).status_code == 200
    restored = api.store.load(case["id"])
    api.store.add_photo(restored, textured_photo(20))
    latest = client.get(url).json()["assessment"]
    assert not latest["possible_matches"] and not latest["subject_confirmed"]
    assert client.post(url + "/subject", json=review).status_code == 422


def test_crop_requires_its_own_subject_check_even_after_confirmation(client, monkeypatch):
    from breedframe.policies import RulesController
    from test_presentation import case_with_rankings

    monkeypatch.setattr(
        "breedframe.subjects.detect_dogs", lambda *_: [{"box": [0, 0, 1, 1], "score": 0.9, "face": []}]
    )
    api.agent.controller = RulesController()
    case = api.store.create(textured_photo())
    saved = case_with_rankings()
    case.update(events=saved["events"], status="complete", report=saved["report"])
    case["events"][0]["output"]["detection"]["dog_score"] = 0.60
    api.store.save(case)
    case_id = case["id"]
    url = f"/api/cases/{case_id}"
    whole = terminal(client, case_id)
    assert not whole["comparison"]["report_eligible_ids"]
    review = dict(photo_id="photo-1", result_id=whole["assessment"]["review_result_id"], clear=True)
    expected = ["Beagle", "English foxhound", "Walker hound"]
    assert client.post(url + "/subject", json=review).json()["assessment"]["possible_matches"] == expected
    response = client.post(
        url + "/regions", json=dict(photo_id="photo-1", left=0, top=0, right=0.8, bottom=1)
    )
    assert response.status_code == 202
    crop = terminal(client, case_id)
    assert crop["assessment"]["review_result_id"] != review["result_id"]
    assert not crop["assessment"]["possible_matches"]
    assert client.post(url + "/subject", json=review).status_code == 422
    assert crop["assessment"]["title"] == "Photo not suitable"
    assert not crop["assessment"]["guesses"] and not crop["assessment"]["review_result_id"]
    assert client.post(url + "/baseline").status_code == 422


def test_subject_review_cannot_override_an_unusable_frame_or_a_stopped_case(client):
    from test_presentation import case_with_rankings

    case = api.store.create(textured_photo())
    saved = case_with_rankings()
    case.update(events=saved["events"], status="complete", report=saved["report"])
    case["events"][0]["output"]["detection"]["dog_score"] = 0.45
    url = f"/api/cases/{case['id']}"
    for status, flags in [
        ("running", []),
        ("incomplete", []),
        ("complete", ["subject_low_detail"]),
        ("complete", ["no_dog_detected"]),
    ]:
        case["status"] = status
        case["events"][0]["output"]["quality_flags"] = flags
        api.store.save(case)
        assert (
            client.post(url + "/subject", json=dict(photo_id="photo-1", result_id=2, clear=True)).status_code
            == 422
        )
        assert "beagle" not in client.get(url + "/report").text.lower()
