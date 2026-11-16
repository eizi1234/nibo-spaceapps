// Synthetic software contract fixtures only; no model files or research outputs.
import assert from "node:assert/strict";
import test from "node:test";
import {
  cutoffLabel, hasFatigueResult, hasModelResult, horizonLabel,
  inputSourceLabel, matchesOverviewContext, sleepDisplay, taskStatusLabel,
} from "../src/lib/prediction-display.ts";

function task(extra = {}) {
  return {
    status: "ok", source: "ml_model", input_source: "synthetic_fixture", reason: null,
    model_version: "SYNTHETIC-DISPLAY-ONLY", provenance: { controlled_context: true },
    ...extra,
  };
}

function prediction(extraSleep = {}, illustrative = 6.2) {
  return {
    sleep: task({ predicted_sleep_tst_minutes: 390, sleep_target_minutes: 438,
      sleep_shortfall_minutes: 48, ...extraSleep }),
    circadian: { illustrative_sleep_hours: illustrative },
  };
}

test("zero risk and false classification remain a valid result", () => {
  assert.equal(hasFatigueResult(task({ fatigue_risk_score: 0, predicted_elevated_fatigue: false })), true);
});

test("unavailable and absent results are not fabricated zero values", () => {
  assert.equal(hasFatigueResult(task({ status: "unavailable", fatigue_risk_score: null })), false);
  assert.equal(hasFatigueResult(null), false);
  assert.equal(hasModelResult(undefined), false);
});

test("a rule output cannot be promoted to frozen ML by status alone", () => {
  assert.equal(hasModelResult(task({ source: "demo_rule" })), false);
  assert.equal(hasModelResult(task({ input_source: "unavailable" })), false);
});

test("controlled approved history is labelled separately from mission data", () => {
  assert.equal(inputSourceLabel(task({ input_source: "approved_history" })), "Controlled historical research record");
});

test("software fixtures are not labelled approved history", () => {
  assert.match(inputSourceLabel(task()), /Synthetic test input/);
  assert.match(inputSourceLabel(task()), /not approved user history/);
});

test("wall-clock cutoff does not invent UTC", () => {
  assert.equal(cutoffLabel(task({ cutoff_wallclock: "2020-01-05T20:00:00", cutoff_datetime_utc: null })),
    "2020-01-05T20:00:00 (wall clock)");
  assert.equal(cutoffLabel(task({ prediction_cutoff: "2020-01-05T20:00:00" })),
    "2020-01-05T20:00:00 (wall clock)");
});

test("supplied UTC cutoff remains explicit and unchanged", () => {
  assert.equal(cutoffLabel(task({ cutoff_wallclock: "2020-01-05T20:00:00", cutoff_datetime_utc: "2020-01-05T13:00:00Z" })),
    "2020-01-05T13:00:00Z (UTC)");
});

test("horizons are relative to historical cutoff instead of today's mission", () => {
  assert.match(horizonLabel("next_day"), /Exact next calendar day after the historical cutoff/);
  assert.match(horizonLabel("next_main_sleep"), /Next main sleep after the historical cutoff/);
});

test("minutes convert to hours once without mutating native values", () => {
  const input = prediction({ predicted_sleep_tst_minutes: 390.123456789 });
  const nativeMinutes = input.sleep.predicted_sleep_tst_minutes;
  const display = sleepDisplay(input);
  assert.equal(display.modelHours, nativeMinutes / 60);
  assert.equal(input.sleep.predicted_sleep_tst_minutes, nativeMinutes);
  assert.deepEqual(sleepDisplay(input), display);
});

test("missing ML stays unavailable while an illustrative estimate stays separate", () => {
  const display = sleepDisplay(prediction({ status: "unavailable", source: null, predicted_sleep_tst_minutes: null,
    sleep_shortfall_minutes: null }));
  assert.equal(display.modelHours, null);
  assert.equal(display.modelShortfallHours, null);
  assert.equal(display.illustrativeHours, 6.2);
  assert.ok(Math.abs(display.illustrativeShortfallHours - 1.1) < 1e-12);
});

test("shortfall label and conversion use the exact supplied target", () => {
  const display = sleepDisplay(prediction({ predicted_sleep_tst_minutes: 408, sleep_shortfall_minutes: 30 }));
  assert.equal(display.targetHours, 7.3);
  assert.equal(display.modelHours, 6.8);
  assert.equal(display.modelShortfallHours, .5);
});

test("zero shortfall is supported, missing target and estimate remain unavailable", () => {
  const zero = sleepDisplay(prediction({ predicted_sleep_tst_minutes: 450, sleep_shortfall_minutes: 0 }));
  assert.equal(zero.modelShortfallHours, 0);
  const missing = sleepDisplay(prediction({ sleep_target_minutes: null }, null));
  assert.equal(missing.targetHours, null);
  assert.equal(missing.illustrativeHours, null);
  assert.equal(missing.illustrativeShortfallHours, null);
});

test("task status uses the safe public reason", () => {
  assert.equal(taskStatusLabel(task({ status: "insufficient_data", reason: "No mapped historical context." })),
    "No mapped historical context.");
});

test("prior approved results cannot appear under another scenario or day", () => {
  const response = { user: { id: "AST-A" }, scenario: "normal", day: 142,
    prediction: { astronaut_id: "AST-A", scenario: "normal", mission_day: 142 } };
  assert.equal(matchesOverviewContext(response, "normal", 142, "AST-A"), true);
  assert.equal(matchesOverviewContext(response, "chaotic_schedule", 142, "AST-A"), false);
  assert.equal(matchesOverviewContext(response, "normal", 143, "AST-A"), false);
  assert.equal(matchesOverviewContext(response, "normal", 142, "AST-B"), false);
  assert.equal(matchesOverviewContext({ ...response, prediction: { ...response.prediction, mission_day: 141 } }, "normal", 142, "AST-A"), false);
  assert.equal(matchesOverviewContext(null, "normal", 142, "AST-A"), false);
});
