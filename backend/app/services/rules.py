"""Transparent demo gate and suggestions, independent of frozen predictions."""
from typing import List

from app.schemas import Circadian, CognitiveStress, ReadinessGate, WearableFeatures
from .demo_reference import SCHEDULE_REFERENCE, last_night_shortfall


def readiness_gate(readiness_score: float) -> ReadinessGate:
    if readiness_score >= 70:
        return ReadinessGate.GO
    if readiness_score >= 40:
        return ReadinessGate.CAUTION
    return ReadinessGate.HOLD


def recommend(f: WearableFeatures, stress: CognitiveStress, circ: Circadian) -> List[str]:
    actions: List[str] = []
    gap = last_night_shortfall(f)
    if gap.shortfall_minutes > 0:
        actions.append(
            f"Last-night demo sleep gap: {gap.shortfall_minutes / 60:.1f} h below the "
            f"{gap.target_minutes / 60:g} h demo target for that sleep period. "
            "Consider reviewing tonight's planned time in bed; effects are not predicted.")
    if abs(circ.schedule_deviation_hours) >= 1:
        side = "later" if circ.schedule_deviation_hours > 0 else "earlier"
        actions.append(
            f"Demo schedule deviation: bedtime is {abs(circ.schedule_deviation_hours):.1f} h {side} "
            f"than {SCHEDULE_REFERENCE}. Compare planned schedule options; this is not a biological phase measure.")
    if f.workload_hours > 10:
        actions.append("Demo workload: review planned task allocation with the commander; no performance improvement is guaranteed.")
    if stress.risk_level.value == "HIGH":
        actions.append("Demo policy flag: review demanding tasks with the commander. This rule-based score is not operational clearance.")
    return actions or ["Demo routine: no additional rule-based suggestions for this scenario."]
