"""Public contracts for frozen research predictions and separate demo policy."""
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ReadinessGate(str, Enum):
    GO = "GO"
    CAUTION = "CAUTION"
    HOLD = "HOLD"


class FeatureImpact(BaseModel):
    """Handwritten demo rule term; never a frozen-model attribution."""
    name: str
    impact: float = Field(description="Contribution to the demo rule index; not SHAP or model explanation")
    method: Literal["demo_rule"] = "demo_rule"


class WearableFeatures(BaseModel):
    """Legacy demo/what-if inputs, not the approved historical ML contract."""
    hrv_rmssd_ms: float = 55
    resting_hr_bpm: float = 62
    sleep_hours: float = 7.0
    sleep_debt_hours: float = Field(0.5, description="Legacy scripted scenario parameter; not measured physiological debt")
    schedule_shift_minutes: float = Field(0, description="Demo bedtime deviation from the planned schedule")
    workload_hours: float = 8


class CognitiveStress(BaseModel):
    """Legacy field name for transparent demo policy, not cognitive inference."""
    source: Literal["demo_rule"] = "demo_rule"
    input_source: Literal["synthetic_demo", "manual_demo"] = "synthetic_demo"
    risk_level: RiskLevel = Field(description="Legacy severity bucket for the demo rule index")
    risk_score: float = Field(ge=0, le=1, description="Demo rule index; not fatigue probability")
    readiness_score: float = Field(ge=0, le=100)
    confidence: None = None
    top_features: List[FeatureImpact]
    explanation_method: Literal["demo_rule_terms"] = "demo_rule_terms"


class Circadian(BaseModel):
    """Legacy container for a schedule offset and an illustrative duration rule."""
    source: Literal["demo_rule"] = "demo_rule"
    input_source: Literal["synthetic_demo", "manual_demo"] = "synthetic_demo"
    status: Literal["ALIGNED", "SCHEDULE_DELAY", "SCHEDULE_ADVANCE"]
    schedule_deviation_hours: float
    schedule_reference: str = "planned demo bedtime 23:30"
    illustrative_sleep_hours: float
    phase_shift_hours: float = Field(deprecated=True, description="Legacy alias of schedule_deviation_hours; not biological phase")
    predicted_sleep_hours: float = Field(deprecated=True, description="Legacy alias of illustrative_sleep_hours; not frozen-model output")
    biological_phase_hours: None = None
    uncertainty: None = None


ModelStatus = Literal["ok", "insufficient_data", "unavailable"]
PredictionSource = Literal["ml_model"]
ModelInputSource = Literal["approved_history", "synthetic_fixture", "unavailable"]
CoverageValue = Union[bool, int, float, None]


class ModelProvenance(BaseModel):
    """Allowlisted public provenance, excluding paths and subject identifiers."""
    provider: Optional[str] = None
    input_source: ModelInputSource = "unavailable"
    population: Optional[str] = None
    controlled_context: bool = False
    availability_status: Optional[str] = None
    preprocessing_version: Optional[str] = None
    source_scenario: Optional[str] = None
    partition: Optional[Literal["train", "validation"]] = None
    feature_count: Optional[int] = None


class TaskPrediction(BaseModel):
    status: ModelStatus
    reason_code: Optional[str] = None
    reason: Optional[str] = None
    source: Optional[PredictionSource] = None
    input_source: ModelInputSource = "unavailable"
    provenance: ModelProvenance = Field(default_factory=ModelProvenance)
    model_version: Optional[str] = None
    prediction_horizon: Optional[str] = None
    input_coverage: Dict[str, CoverageValue] = Field(default_factory=dict)
    explanation_available: bool = False
    explanations: Optional[Any] = None
    uncertainty: None = None

    @model_validator(mode="after")
    def truthful_method(self):
        if self.status == "ok" and (self.source != "ml_model" or self.input_source == "unavailable"):
            raise ValueError("A successful frozen result requires its method and input provenance")
        if self.status != "ok" and self.source is not None:
            raise ValueError("An unavailable task cannot claim successful ML execution")
        return self


class FatiguePrediction(TaskPrediction):
    target: Literal["elevated_self_reported_fatigue_exact_next_calendar_day"] = "elevated_self_reported_fatigue_exact_next_calendar_day"
    prediction_horizon: Optional[str] = "next_day"
    fatigue_risk_score: Optional[float] = Field(None, ge=0, le=1)
    fatigue_risk_probability: Optional[float] = Field(None, ge=0, le=1)
    probability_verified: bool = False
    calibration_method: Optional[str] = None
    predicted_elevated_fatigue: Optional[bool] = None
    decision_threshold: Optional[float] = None
    cutoff_wallclock: Optional[str] = None
    cutoff_datetime_utc: Optional[str] = None

    @model_validator(mode="after")
    def supported_fatigue_values(self):
        if not self.probability_verified and self.fatigue_risk_probability is not None:
            raise ValueError("Unverified probability must remain null")
        if self.status == "ok" and any(value is None for value in (
            self.fatigue_risk_score, self.decision_threshold, self.predicted_elevated_fatigue, self.model_version,
        )):
            raise ValueError("A successful fatigue result requires its native score and decision metadata")
        return self


class SleepPrediction(TaskPrediction):
    prediction_horizon: Optional[str] = "next_main_sleep"
    sleep_tst_status: ModelStatus = "unavailable"
    sleep_midpoint_status: Literal["unavailable"] = "unavailable"
    prediction_cutoff: Optional[str] = None
    predicted_sleep_tst_minutes: Optional[float] = None
    predicted_sleep_midpoint_minutes: None = None
    sleep_shortfall_minutes: Optional[float] = None
    sleep_target_minutes: float = 438.0
    sleep_target_source: Literal["demo_duration_target"] = "demo_duration_target"
    sleep_shortfall_period: Literal["next_main_sleep"] = "next_main_sleep"

    @model_validator(mode="after")
    def supported_sleep_values(self):
        if self.status != self.sleep_tst_status:
            raise ValueError("Public and native sleep task status must match")
        if self.status == "ok" and (self.predicted_sleep_tst_minutes is None or self.model_version is None):
            raise ValueError("A successful sleep result requires its native TST and model version")
        return self


class DemoSleepShortfall(BaseModel):
    source: Literal["synthetic_demo", "manual_demo"] = "synthetic_demo"
    observed_sleep_minutes: float
    target_minutes: float = 438.0
    shortfall_minutes: float
    target_source: Literal["demo_duration_target"] = "demo_duration_target"
    period: Literal["last_night"] = "last_night"


class PredictionResponse(BaseModel):
    astronaut_id: str
    mission_day: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    scenario: str = "custom"
    is_simulated: bool = Field(True, description="The adjacent readiness/schedule policy uses demo inputs; see each ML task's separate input_source")
    cognitive_stress: CognitiveStress
    circadian: Circadian
    demo_sleep_shortfall: DemoSleepShortfall
    readiness_gate: ReadinessGate
    recommended_actions: List[str]
    fatigue: FatiguePrediction
    sleep: SleepPrediction
