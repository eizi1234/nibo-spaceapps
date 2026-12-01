import type { FatiguePrediction, PredictionResponse, SleepPrediction, TaskPrediction } from "../types/astronaut";
import type { OverviewResponse } from "../types/crew";

function finite(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

export function matchesOverviewContext(overview: OverviewResponse | null | undefined, scenario: string, day: number, userId: string): boolean {
  return overview?.scenario === scenario && overview.day === day &&
    overview.user?.id === userId && overview.prediction?.astronaut_id === userId &&
    overview.prediction.scenario === scenario && overview.prediction.mission_day === day;
}

export function hasModelResult(task: TaskPrediction | null | undefined): boolean {
  return task?.status === "ok" && task.source === "ml_model" &&
    (task.input_source === "approved_history" || task.input_source === "synthetic_fixture");
}

export function hasFatigueResult(task: FatiguePrediction | null | undefined): boolean {
  return hasModelResult(task) && finite(task?.fatigue_risk_score);
}

export function inputSourceLabel(task: TaskPrediction): string {
  if (task.input_source === "synthetic_fixture") return "Synthetic test input; not approved user history";
  if (task.input_source === "approved_history") {
    return task.provenance.controlled_context
      ? "Controlled historical research record"
      : "Approved historical research input";
  }
  return "Historical result unavailable for this context";
}

export function taskStatusLabel(task: TaskPrediction): string {
  if (task.status === "ok") return "Frozen research model result";
  return task.reason ?? (task.status === "insufficient_data" ? "Insufficient historical data" : "Model unavailable");
}

export function horizonLabel(horizon: string | null): string {
  if (horizon === "next_day") return "Exact next calendar day after the historical cutoff";
  if (horizon === "next_main_sleep") return "Next main sleep after the historical cutoff";
  return horizon ?? "Unavailable";
}

export function cutoffLabel(task: FatiguePrediction | SleepPrediction): string {
  if ("cutoff_datetime_utc" in task && task.cutoff_datetime_utc) return task.cutoff_datetime_utc + " (UTC)";
  const wallclock = "cutoff_wallclock" in task ? task.cutoff_wallclock : task.prediction_cutoff;
  return wallclock ? wallclock + " (wall clock)" : "Unavailable";
}

export function sleepDisplay(prediction: PredictionResponse) {
  const sleep = prediction.sleep;
  const valid = hasModelResult(sleep) && finite(sleep.predicted_sleep_tst_minutes) && sleep.predicted_sleep_tst_minutes > 0;
  const modelHours = valid ? sleep.predicted_sleep_tst_minutes! / 60 : null;
  const targetHours = finite(sleep.sleep_target_minutes) ? sleep.sleep_target_minutes / 60 : null;
  const modelShortfallHours = valid && targetHours !== null && finite(sleep.sleep_shortfall_minutes)
    ? sleep.sleep_shortfall_minutes / 60 : null;
  const illustrativeHours = finite(prediction.circadian.illustrative_sleep_hours)
    ? prediction.circadian.illustrative_sleep_hours : null;
  const illustrativeShortfallHours = illustrativeHours !== null && targetHours !== null
    ? Math.max(0, targetHours - illustrativeHours) : null;
  return { modelHours, targetHours, modelShortfallHours, illustrativeHours, illustrativeShortfallHours };
}
