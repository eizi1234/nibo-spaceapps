"""Synthetic output-contract tests only: no fitting, private inputs or model loads."""
import copy
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import main
from app.schemas import WearableFeatures
from app.services import logic, model_bridge, store
from app.services.ml_service import ml_service
from app.services.output_contract import public_fatigue, public_sleep, public_tasks


def synthetic_results():
    common = dict(
        status="ok", reason_code=None, reason=None, source="ml_model", input_source="synthetic_fixture",
        provenance=dict(provider="synthetic-contract-only", input_source="synthetic_fixture",
            population="terrestrial_research", controlled_context=True, availability_status="assumed",
            preprocessing_version="SYNTHETIC", source_scenario="primary", partition="validation", feature_count=68),
        model_version="SYNTHETIC-CONTRACT-ONLY", explanation_available=False, explanations=None,
        uncertainty=None, native_reason="SYNTHETIC_PRIVATE_DIAGNOSTIC_DO_NOT_SERIALIZE",
    )
    fatigue = copy.deepcopy(common) | dict(
        fatigue_risk_score=.81, fatigue_risk_probability=None, probability_verified=False,
        calibration_method="native", predicted_elevated_fatigue=True, decision_threshold=.49,
        prediction_horizon="next_day", cutoff_wallclock="2020-01-05T20:00:00", cutoff_datetime_utc=None,
        input_coverage={"sleep_tst_prev": True, "rhr_prev": False},
    )
    sleep = copy.deepcopy(common) | dict(
        sleep_tst_status="ok", sleep_midpoint_status="unavailable", predicted_sleep_tst_minutes=390.123456789,
        predicted_sleep_midpoint_minutes=None, prediction_horizon="next_main_sleep",
        prediction_cutoff="2020-01-05T20:00:00", input_coverage={"selected_features": 68, "available_n": 44, "missing_n": 24},
    )
    return dict(fatigue=fatigue, sleep=sleep)


def failed_result(task, status="insufficient_data"):
    result = synthetic_results()[task]
    result.update(status=status, source=None, input_source="unavailable", provenance={},
                  reason_code="history_context_not_mapped", reason="No mapped historical context.", input_coverage={})
    if task == "fatigue":
        result.update(fatigue_risk_score=None, fatigue_risk_probability=None,
                      predicted_elevated_fatigue=None, decision_threshold=None,
                      cutoff_wallclock=None, cutoff_datetime_utc=None)
    else:
        result.update(sleep_tst_status=status, predicted_sleep_tst_minutes=None, prediction_cutoff=None)
    return result


@pytest.fixture(autouse=True)
def isolated_demo_state(monkeypatch):
    # Tests cannot accidentally use the operator's actual frozen artifacts/history.
    for name in ("NIBO_FATIGUE_ARTIFACT", "NIBO_SLEEP_ARTIFACT", "NIBO_HISTORY_MANIFEST",
                 "NIBO_FATIGUE_MODEL_SHA256", "NIBO_SLEEP_MODEL_SHA256", "NIBO_ALLOW_SYNTHETIC_HISTORY"):
        monkeypatch.delenv(name, raising=False)
    store.reset()
    yield
    store.reset()


@pytest.fixture
def selected_models(monkeypatch):
    calls = []

    def predict(context):
        calls.append(context)
        if (context.user_id, context.scenario, context.mission_day) == ("AST-A", "normal", 142):
            return synthetic_results()
        return {task: failed_result(task) for task in ("fatigue", "sleep")}

    monkeypatch.setattr(model_bridge, "predict_models", predict)
    return calls


@pytest.fixture
def client():
    with TestClient(main.app) as app:
        yield app


def login(client, username="astronaut.a"):
    response = client.post("/api/v1/auth/login", json={"username": username, "pin": "123456"})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["token"]}


def test_allowlisted_mapping_keeps_native_values_and_excludes_private_metadata():
    native = synthetic_results()["fatigue"]
    native["private_path"] = "SYNTHETIC_SECRET_PATH"
    native["provenance"].update(participant_id="SYNTHETIC_PRIVATE_SUBJECT", private_path="SYNTHETIC_SECRET_PATH")
    output = public_fatigue(native).model_dump()
    for key in ("fatigue_risk_score", "decision_threshold", "predicted_elevated_fatigue", "model_version",
                "prediction_horizon", "cutoff_wallclock", "cutoff_datetime_utc", "input_coverage",
                "probability_verified", "calibration_method"):
        assert output[key] == native[key]
    assert output["fatigue_risk_probability"] is None
    assert output["uncertainty"] is None
    assert output["input_coverage"]["sleep_tst_prev"] is True
    assert "native_reason" not in output and "private_path" not in output
    assert "participant_id" not in output["provenance"] and "private_path" not in output["provenance"]
    assert "SYNTHETIC_PRIVATE" not in str(output)


def test_sleep_minutes_coverage_horizon_and_cutoff_are_not_converted_or_flattened():
    native = synthetic_results()["sleep"]
    output = public_sleep(native).model_dump()
    for key in ("predicted_sleep_tst_minutes", "prediction_cutoff", "prediction_horizon", "input_coverage"):
        assert output[key] == native[key]
    assert output["sleep_target_minutes"] == 438.0
    assert output["sleep_shortfall_minutes"] == round(438 - native["predicted_sleep_tst_minutes"], 1)
    assert output["sleep_target_source"] == "demo_duration_target"
    assert output["sleep_shortfall_period"] == "next_main_sleep"
    assert output["predicted_sleep_midpoint_minutes"] is None and output["uncertainty"] is None


@pytest.mark.parametrize("task", ["fatigue", "sleep"])
@pytest.mark.parametrize("status", ["unavailable", "insufficient_data"])
def test_failed_task_preserves_its_status_and_other_task_success(task, status):
    native = synthetic_results()
    native[task] = failed_result(task, status)
    fatigue, sleep = public_tasks(native)
    actual = dict(fatigue=fatigue, sleep=sleep)
    other = "sleep" if task == "fatigue" else "fatigue"
    assert actual[task].status == status and actual[task].source is None
    assert actual[other].status == "ok" and actual[other].source == "ml_model"
    assert actual[task].model_dump().get("fatigue_risk_score") is None
    assert actual[task].model_dump().get("predicted_sleep_tst_minutes") is None


def test_invalid_public_task_does_not_erase_other_prediction():
    native = synthetic_results()
    native["fatigue"]["fatigue_risk_probability"] = .81  # unverified probability is unsupported
    fatigue, sleep = public_tasks(native)
    assert fatigue.status == "unavailable" and fatigue.reason_code == "public_contract_invalid"
    assert sleep.status == "ok" and sleep.predicted_sleep_tst_minutes == native["sleep"]["predicted_sleep_tst_minutes"]


def test_missing_explanations_do_not_remove_valid_native_scores():
    fatigue, sleep = public_tasks(synthetic_results())
    assert fatigue.status == sleep.status == "ok"
    assert not fatigue.explanation_available and fatigue.explanations is None
    assert not sleep.explanation_available and sleep.explanations is None
    assert fatigue.fatigue_risk_score == .81 and sleep.predicted_sleep_tst_minutes == 390.123456789


@pytest.mark.parametrize("score", [0.0, .37])
def test_valid_zero_or_below_threshold_is_not_an_unavailable_value(score):
    native = synthetic_results()["fatigue"]
    native.update(fatigue_risk_score=score, predicted_elevated_fatigue=False)
    output = public_fatigue(native)
    assert output.status == "ok" and output.fatigue_risk_score == score
    assert output.predicted_elevated_fatigue is False and output.decision_threshold == .49


def test_frozen_fatigue_does_not_replace_demo_readiness(selected_models):
    features = WearableFeatures()
    expected = ml_service.predict_cognitive_risk(features)
    result = logic.predict("AST-A", features, "normal", 142)
    assert result.cognitive_stress.readiness_score == expected.readiness_score == 76.5
    assert result.fatigue.fatigue_risk_score == .81
    assert result.cognitive_stress.confidence is None
    assert result.cognitive_stress.source == "demo_rule"
    assert all(term.method == "demo_rule" for term in result.cognitive_stress.top_features)
    assert selected_models == [model_bridge.PredictionContext("AST-A", "normal", 142)]


def test_checkin_adjusts_demo_score_without_changing_or_recomputing_native_result(client, selected_models):
    headers = login(client)
    before = client.get("/api/v1/overview?scenario=normal&day=142", headers=headers).json()
    calls_before = len(selected_models)
    response = client.post("/api/v1/checkin?scenario=normal&day=142", headers=headers,
        json=dict(reaction_ms=800, mood=1, drink="coffee", took_sleep_medication=False))
    assert response.status_code == 200
    assert len(selected_models) == calls_before  # check-in policy makes no frozen inference request
    after = client.get("/api/v1/overview?scenario=normal&day=142", headers=headers).json()
    assert after["readiness_score"] < before["readiness_score"]
    assert after["prediction"]["fatigue"] == before["prediction"]["fatigue"]
    assert after["prediction"]["sleep"] == before["prediction"]["sleep"]


def test_context_day_user_scenario_reach_provider_without_fallback(client, selected_models):
    headers = login(client)
    response = client.get("/api/v1/predict/AST-A?scenario=chaotic_schedule&day=143", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["mission_day"] == 143 and data["scenario"] == "chaotic_schedule"
    assert data["fatigue"]["status"] == data["sleep"]["status"] == "insufficient_data"
    assert selected_models == [model_bridge.PredictionContext("AST-A", "chaotic_schedule", 143)]
    selected_models.clear()
    logic.forecast("AST-A", "normal", 143)
    logic.simulate_plan("AST-A", 60, 90, "normal", 143)
    assert selected_models == []  # illustrative scenario policies do not request frozen predictions


def test_auth_and_visibility_are_checked_before_historical_inference(client, selected_models):
    assert client.get("/api/v1/predict/AST-A").status_code == 401
    crew = login(client, "astronaut.b")
    assert client.get("/api/v1/predict/AST-A", headers=crew).status_code == 403
    commander = login(client)
    assert client.get("/api/v1/predict/UNKNOWN", headers=commander).status_code == 404
    store.STATE["users"]["AST-B"]["sharing"] = "status"
    assert client.get("/api/v1/predict/AST-B", headers=commander).status_code == 403
    assert selected_models == []


def test_public_mock_and_manual_legacy_inputs_cannot_claim_frozen_success(client, selected_models):
    mock = client.get("/api/v1/mock-prediction?day=150")
    assert mock.status_code == 200
    data = mock.json()
    assert data["mission_day"] == 150
    assert data["fatigue"]["reason_code"] == data["sleep"]["reason_code"] == "synthetic_demo_input"
    assert data["fatigue"]["fatigue_risk_score"] is None and data["sleep"]["predicted_sleep_tst_minutes"] is None
    manual = client.post("/api/v1/predict/AST-A?day=151", headers=login(client), json={"sleep_hours": 4})
    assert manual.status_code == 200
    result = manual.json()
    assert result["mission_day"] == 151 and result["cognitive_stress"]["input_source"] == "manual_demo"
    assert result["fatigue"]["status"] == result["sleep"]["status"] == "unavailable"
    assert result["cognitive_stress"]["confidence"] is None
    assert selected_models == []


def test_unconfigured_actual_boundary_produces_explicit_public_unavailable(client):
    response = client.get("/api/v1/predict/AST-A?day=142&scenario=normal", headers=login(client))
    assert response.status_code == 200
    for task in ("fatigue", "sleep"):
        result = response.json()[task]
        assert result["status"] == "unavailable"
        assert result["reason_code"] == "artifact_not_configured"
        assert result["source"] is None and result["input_coverage"] == {}


def test_demo_gap_has_last_night_target_and_never_relabels_scenario_parameter_as_debt(selected_models):
    features = WearableFeatures(sleep_hours=4, sleep_debt_hours=20, schedule_shift_minutes=180)
    result = logic.predict("AST-A", features, "normal", 142)
    assert result.demo_sleep_shortfall.observed_sleep_minutes == 240
    assert result.demo_sleep_shortfall.target_minutes == 438
    assert result.demo_sleep_shortfall.shortfall_minutes == 198
    assert result.demo_sleep_shortfall.period == "last_night"
    assert result.circadian.schedule_reference == "planned demo bedtime 23:30"
    assert result.circadian.biological_phase_hours is None
    actions = " ".join(result.recommended_actions)
    assert "3.3 h below the 7.3 h demo target" in actions
    assert "Your body clock" not in actions and "Sleep debt is" not in actions and "to recover" not in actions


def test_overview_has_explicit_research_provenance_and_null_physiological_debt(client, selected_models):
    response = client.get("/api/v1/overview?scenario=normal&day=142", headers=login(client))
    assert response.status_code == 200
    data = response.json()
    assert data["sleep_debt_hours"] is None
    assert data["prediction"]["fatigue"]["input_source"] == "synthetic_fixture"
    assert data["prediction"]["fatigue"]["provenance"]["controlled_context"] is True
    assert data["prediction"]["cognitive_stress"]["input_source"] == "synthetic_demo"
    assert "SYNTHETIC_PRIVATE" not in response.text


def test_plan_changes_only_illustrative_policy_and_preserves_frozen_context(client, selected_models):
    headers = login(client)
    before = client.get("/api/v1/overview?day=142&scenario=normal", headers=headers).json()
    apply = client.post("/api/v1/sleep-plan/apply?day=142&scenario=normal", headers=headers,
        json=dict(user_id="AST-A", bedtime_earlier_minutes=60, recovery_sleep_minutes=90))
    assert apply.status_code == 200 and apply.json()["applied"] is True
    assert apply.json()["with_change"]["source"] == "demo_rule"
    assert apply.json()["with_change"]["sleep_debt_hours"] is None
    after = client.get("/api/v1/overview?day=142&scenario=normal", headers=headers).json()
    assert before["prediction"]["fatigue"] == after["prediction"]["fatigue"]
    assert before["prediction"]["sleep"] == after["prediction"]["sleep"]
    assert before["prediction"]["circadian"]["illustrative_sleep_hours"] != after["prediction"]["circadian"]["illustrative_sleep_hours"]
