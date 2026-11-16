export type Scenario = "normal" | "sleep_deprived" | "chaotic_schedule";
export type ReadinessGate = "GO" | "CAUTION" | "HOLD";

/** Demo/what-if input only; never the approved historical predictor contract. */
export interface WearableFeatures {
  hrv_rmssd_ms: number;
  resting_hr_bpm: number;
  sleep_hours: number;
  sleep_debt_hours: number;
  schedule_shift_minutes: number;
  workload_hours: number;
}

export interface FeatureImpact {
  name: string;
  impact: number;
  method: "demo_rule";
}

export interface CognitiveRiskPrediction {
  source: "demo_rule";
  input_source: "synthetic_demo" | "manual_demo";
  readiness_score: number;
  risk_score: number;
  risk_level: "LOW" | "MEDIUM" | "HIGH";
  confidence: null;
  top_features: FeatureImpact[];
  explanation_method: "demo_rule_terms";
}

export interface CircadianPrediction {
  source: "demo_rule";
  input_source: "synthetic_demo" | "manual_demo";
  status: "ALIGNED" | "SCHEDULE_DELAY" | "SCHEDULE_ADVANCE";
  schedule_deviation_hours: number;
  schedule_reference: string;
  illustrative_sleep_hours: number;
  /** @deprecated Schedule deviation alias, not biological phase. */
  phase_shift_hours: number;
  /** @deprecated Illustrative demo duration, not frozen model TST. */
  predicted_sleep_hours: number;
  biological_phase_hours: null;
  uncertainty: null;
}

export type ModelStatus = "ok" | "insufficient_data" | "unavailable";
export type PredictionSource = "ml_model";
export type ModelInputSource = "approved_history" | "synthetic_fixture" | "unavailable";

export interface ModelProvenance {
  provider: string | null;
  input_source: ModelInputSource;
  population: string | null;
  controlled_context: boolean;
  availability_status: string | null;
  preprocessing_version: string | null;
  source_scenario: string | null;
  partition: "train" | "validation" | null;
  feature_count: number | null;
}

export interface TaskPrediction {
  status: ModelStatus;
  reason_code: string | null;
  reason: string | null;
  source: PredictionSource | null;
  input_source: ModelInputSource;
  provenance: ModelProvenance;
  model_version: string | null;
  prediction_horizon: string | null;
  input_coverage: Record<string, boolean | number | null>;
  explanation_available: boolean;
  explanations: unknown | null;
  uncertainty: null;
}

export interface FatiguePrediction extends TaskPrediction {
  target: "elevated_self_reported_fatigue_exact_next_calendar_day";
  fatigue_risk_score: number | null;
  fatigue_risk_probability: number | null;
  probability_verified: boolean;
  calibration_method: string | null;
  predicted_elevated_fatigue: boolean | null;
  decision_threshold: number | null;
  cutoff_wallclock: string | null;
  cutoff_datetime_utc: string | null;
}

export interface SleepPrediction extends TaskPrediction {
  sleep_tst_status: ModelStatus;
  sleep_midpoint_status: "unavailable";
  prediction_cutoff: string | null;
  predicted_sleep_tst_minutes: number | null;
  predicted_sleep_midpoint_minutes: null;
  sleep_shortfall_minutes: number | null;
  sleep_target_minutes: number;
  sleep_target_source: "demo_duration_target";
  sleep_shortfall_period: "next_main_sleep";
}

export interface DemoSleepShortfall {
  source: "synthetic_demo" | "manual_demo";
  observed_sleep_minutes: number;
  target_minutes: number;
  shortfall_minutes: number;
  target_source: "demo_duration_target";
  period: "last_night";
}

export interface PredictionResponse {
  fatigue: FatiguePrediction;
  sleep: SleepPrediction;
  astronaut_id: string;
  mission_day: number;
  timestamp: string;
  scenario: string;
  is_simulated: boolean;
  cognitive_stress: CognitiveRiskPrediction;
  circadian: CircadianPrediction;
  demo_sleep_shortfall: DemoSleepShortfall;
  readiness_gate: ReadinessGate;
  recommended_actions: string[];
}
