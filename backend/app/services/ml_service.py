"""Legacy module name for pure demo policy; frozen inference lives in model_bridge."""
from app.schemas import (
    Circadian, CognitiveStress, FeatureImpact, RiskLevel, WearableFeatures,
)
from .demo_reference import SCHEDULE_REFERENCE


class DemoPolicyService:
    def predict_cognitive_risk(self, f: WearableFeatures) -> CognitiveStress:
        """Legacy method name: a handwritten demo index, not cognitive inference."""
        contrib = [
            FeatureImpact(name="demo_rest_parameter", impact=round(0.07 * f.sleep_debt_hours, 3)),
            FeatureImpact(name="hrv_context", impact=round(0.004 * max(0, 50 - f.hrv_rmssd_ms), 3)),
            FeatureImpact(name="resting_hr_context", impact=round(0.002 * max(0, f.resting_hr_bpm - 65), 3)),
            FeatureImpact(name="schedule_deviation", impact=round(0.001 * abs(f.schedule_shift_minutes), 3)),
        ]
        risk = min(1.0, max(0.0, 0.2 + sum(c.impact for c in contrib)))
        level = RiskLevel.LOW if risk < 0.35 else RiskLevel.MEDIUM if risk < 0.65 else RiskLevel.HIGH
        return CognitiveStress(
            risk_level=level, risk_score=round(risk, 3), readiness_score=round((1 - risk) * 100, 1),
            top_features=sorted(contrib, key=lambda c: c.impact, reverse=True),
        )

    def predict_circadian(self, f: WearableFeatures) -> Circadian:
        """Legacy method name: schedule offset plus an illustrative duration rule."""
        shift_h = round(f.schedule_shift_minutes / 60, 1)
        status = "ALIGNED" if abs(shift_h) < 0.5 else "SCHEDULE_DELAY" if shift_h > 0 else "SCHEDULE_ADVANCE"
        sleep = round(max(3.0, 7.5 - 0.004 * abs(f.schedule_shift_minutes) - 0.2 * f.sleep_debt_hours), 1)
        return Circadian(
            status=status, schedule_deviation_hours=shift_h, schedule_reference=SCHEDULE_REFERENCE,
            illustrative_sleep_hours=sleep, phase_shift_hours=shift_h, predicted_sleep_hours=sleep,
        )


ml_service = DemoPolicyService()
