"""Explicit application demo references, separate from frozen model features."""
from app.schemas import DemoSleepShortfall, WearableFeatures

DEMO_SLEEP_TARGET_MINUTES = 438.0  # 7.3 hours for a single sleep period
SCHEDULE_REFERENCE = "planned demo bedtime 23:30"


def last_night_shortfall(f: WearableFeatures, input_source: str = "synthetic_demo") -> DemoSleepShortfall:
    observed = round(f.sleep_hours * 60.0, 1)
    return DemoSleepShortfall(
        source=input_source, observed_sleep_minutes=observed,
        target_minutes=DEMO_SLEEP_TARGET_MINUTES,
        shortfall_minutes=round(max(0.0, DEMO_SLEEP_TARGET_MINUTES - observed), 1),
    )
