"""Allowlisted native-to-public mapping; no native diagnostics or private paths."""
import logging

from app.schemas import FatiguePrediction, ModelProvenance, SleepPrediction
from .demo_reference import DEMO_SLEEP_TARGET_MINUTES

log = logging.getLogger("nibo.output_contract")

COMMON_FIELDS = (
    "status", "reason_code", "reason", "source", "input_source", "model_version",
    "prediction_horizon", "input_coverage", "explanation_available", "explanations", "uncertainty",
)
FATIGUE_FIELDS = (
    "fatigue_risk_score", "fatigue_risk_probability", "probability_verified", "calibration_method",
    "predicted_elevated_fatigue", "decision_threshold", "cutoff_wallclock", "cutoff_datetime_utc",
)
SLEEP_FIELDS = (
    "sleep_tst_status", "sleep_midpoint_status", "prediction_cutoff",
    "predicted_sleep_tst_minutes", "predicted_sleep_midpoint_minutes",
)


def _public_fields(native: dict) -> dict:
    # Never serialize the internal-only native_reason or unknown metadata.
    fields = {key: native[key] for key in COMMON_FIELDS if key in native}
    provenance = native.get("provenance") or {}
    fields["provenance"] = ModelProvenance(**{
        key: provenance[key] for key in ModelProvenance.model_fields if key in provenance
    })
    return fields


def public_fatigue(native: dict) -> FatiguePrediction:
    fields = _public_fields(native)
    fields.update({key: native[key] for key in FATIGUE_FIELDS if key in native})
    return FatiguePrediction(**fields)


def public_sleep(native: dict) -> SleepPrediction:
    fields = _public_fields(native)
    fields.update({key: native[key] for key in SLEEP_FIELDS if key in native})
    fields["sleep_target_minutes"] = DEMO_SLEEP_TARGET_MINUTES
    tst = fields.get("predicted_sleep_tst_minutes")
    fields["sleep_shortfall_minutes"] = (
        round(max(0.0, DEMO_SLEEP_TARGET_MINUTES - tst), 1)
        if fields.get("status") == "ok" and tst is not None else None
    )
    return SleepPrediction(**fields)


def demo_only_tasks() -> tuple[FatiguePrediction, SleepPrediction]:
    common = dict(status="unavailable", reason_code="synthetic_demo_input",
                  reason="Demo/what-if inputs are separate from approved historical frozen-model inputs.")
    return FatiguePrediction(**common), SleepPrediction(**common)


def public_tasks(native: dict) -> tuple[FatiguePrediction, SleepPrediction]:
    """A malformed task cannot remove a valid prediction from the other task."""
    results = []
    for task, mapper, schema in (("fatigue", public_fatigue, FatiguePrediction),
                                 ("sleep", public_sleep, SleepPrediction)):
        try:
            results.append(mapper(native[task]))
        except (KeyError, TypeError, ValueError):
            log.warning("Frozen %s output did not satisfy the public task contract", task)
            results.append(schema(status="unavailable", reason_code="public_contract_invalid",
                reason="This task output does not match the supported public contract."))
    return results[0], results[1]
