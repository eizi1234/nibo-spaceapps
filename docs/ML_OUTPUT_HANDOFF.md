# Public prediction and demo-policy contract

This change is stacked on Agent A's stable input/inference handoff
`49ad6e2a3e391d92550c63e725a5594f31f0947a`. The historical provider, frozen helpers,
model binaries, learned preprocessing, research outputs and training code are
unchanged by the output layer.

## Context and access

`logic.predict(user_id, demo_features, scenario, day, include_models=True)` passes
the exact `PredictionContext(user_id, scenario, day)` to A's `predict_models`.
Mission day is required in this internal call; it is never silently replaced by
day 142. API query defaults remain documented boundary defaults only.

The authenticated overview selects the current user's context. GET
`/api/v1/predict/{astronaut_id}` uses the same provider after checking existing
authentication and visibility: self, or commander with full sharing. Unknown,
unauthenticated or hidden users are rejected before inference. Exact manifest
matching remains A's responsibility; an unmapped user/scenario/day abstains.

Readiness-only calculations (check-in, task status, crew projections, rest and
sleep-plan scenarios) do not request frozen inference. They use the selected
mission day for the independent demo policy. Reopening overview may request the
same historical context, but current answers and proposed plans do not enter it.

The public mock endpoint never requests historical inference. The legacy POST
prediction endpoint is deprecated and accepts manual demo/what-if inputs only;
it returns explicit unavailable task objects with `synthetic_demo_input` rather
than treating six fields as approved engineered predictors.

## Native-to-public mapping

The existing `prediction.fatigue` and `prediction.sleep` paths contain required
task objects with independent status. `output_contract.py` allowlists fields;
**internal `native_reason` and unknown fields are never serialized**. Public
provenance is a typed allowlist with no private paths or participant identifiers.

Shared public fields retain `status`, safe `reason_code`/`reason`, `source`,
`input_source`, provenance, version, native horizon and coverage, explanation
availability/content and unsupported uncertainty null. `source=ml_model` describes
successful native inference. `input_source` independently distinguishes approved
history, a software fixture and unavailable history.

Fatigue preserves the native risk score, probability/verification flag,
calibration method, threshold/classification and both native cutoff fields.
The target is elevated self-reported fatigue on the exact next calendar day.
It is not cognition, performance or clearance. A score is not a verified
probability when `probability_verified=false`.

Sleep preserves native `sleep_tst_status`, `sleep_midpoint_status`,
`prediction_cutoff`, horizon, version and TST **in minutes**. Midpoint and
individual uncertainty remain null for the frozen delivery. Coverage remains
the native dictionary, not a confidence fraction. Unsupported/malformed task
outputs fail closed independently without erasing a valid other task.

## Separate demo policy and duration references

Frozen fatigue never replaces demo readiness through `(1-risk)*100`. The legacy
`cognitive_stress` container is explicitly `source=demo_rule`, with a handwritten
demo index, null confidence and `demo_rule_terms` contributions. These terms are
not SHAP or frozen-model explanation. HRV remains separately sourced demo
context.

The legacy `circadian` container is explicitly a demo schedule estimate. New
truthful fields are `schedule_deviation_hours`, `schedule_reference` and
`illustrative_sleep_hours`. Its legacy phase/predicted-hours aliases are
deprecated and documented; biological phase and uncertainty are unavailable.
The reference is the planned demo bedtime 23:30.

The application duration target is **438 minutes / 7.3 hours per sleep period**.
It is an explicit demo target, not a learned model parameter or physiological
need estimate. Successful sleep TST yields a nonnegative duration shortfall
against this target for `next_main_sleep`. Derived shortfall may be rounded;
native TST is unchanged. UI must divide API minutes by 60 only at display and
use the supplied target and period in its label.

`prediction.demo_sleep_shortfall` is a separate last-night gap derived from the
synthetic/manual demo sleep duration and that same explicit target. The old
`sleep_debt_hours` simulator input remains a scripted scenario parameter, not a
measured seven-day deficit; it is not relabelled as measured debt. Public
physiological-debt aliases return null. Planned time in bed and illustrative
schedule comparisons remain separate from frozen predicted minutes asleep.

Backend recommendations describe the actual demo last-night duration gap and
schedule reference, and suggest reviewing plans without promising recovery,
treatment effect or guaranteed score improvement. Rest/sleep-plan mechanics
were not repaired by this change.

## Frontend consumers

The TypeScript task contracts mirror the public fields and nullability. Shared
display helpers keep an unavailable model result separate from an illustrative
demo estimate and retain valid zero scores, false classifications and zero
shortfalls. Sleep minutes are divided by 60 once for presentation; the native
API value is not mutated. Both shortfall labels use the supplied demo target,
with historical next-main-sleep and last-night/demo-plan periods kept explicit.

Overview and Sleep show the task's input source, version, native historical
cutoff and horizon. Horizon wording is relative to the displayed historical
cutoff, not a current astronaut forecast. Controlled approved input is labelled
as terrestrial research, separate from the synthetic mission indicators.
Synthetic test input is labelled as such. Fatigue shows the native score,
classification and threshold without inventing probability or confidence.
Sleep presents predicted TST only; no bedtime, wake time, midpoint or individual
uncertainty is inferred. Planned windows and rule-derived durations have their
own explicitly illustrative labels.

Overview, Sleep and Check-in require the response's user, scenario and mission
day, including the nested prediction context, to match the current selection
before displaying it. Check-in remounts when that selection changes, keeping
prior reaction/check-in state out of the newly selected context. Late
responses are ignored by the existing effect cleanup. Current check-in
answers affect only demo policy, never the frozen historical features/result.

`frontend/tests/prediction-display.test.mjs` contains synthetic software contract
tests for source/status labels, zero/null handling, historical cutoffs/horizons,
duration conversion/target consistency, and selected-context guards. They do not
load models, access research inputs or prove browser behavior. The final
frontend lint, TypeScript and default production-build results are recorded in
Agent B's sanitized verification report outside the application checkout.

## Verification boundary

Focused tests in `backend/tests/test_public_prediction_contract.py` use synthetic
task results labelled `SYNTHETIC-CONTRACT-ONLY`; they do no fitting, model loading
or private data access. They check allowlisting, native values/coverage/cutoffs,
independent failures, unavailable states, explanation absence, zero/false
handling, context propagation, auth/visibility, check-in invariance, unchanged
frozen context under plan changes, explicit legacy abstention and duration
target semantics.

Agent A's original-model native-to-bridge proof remains separate. Agent C must
compare the same approved context through native helper, bridge and final API,
and inspect the final browser app. A software fixture is not actual-model proof.

Rest approval, swap application, sharing persistence, lamp controls and unrelated
production-build failures remain out of this implementation scope.
