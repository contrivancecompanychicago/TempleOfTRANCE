"""Pure, non-clinical game reward calculations.

These functions are motivational examples, not health targets or clinical advice.
They must never be used to recommend treatment, exercise intensity, or changes to
medical care. In particular, out-of-range glucose readings are never penalized.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import mean
from typing import Sequence


@dataclass(frozen=True)
class SleepReward:
    """Game-only sleep score and companion progress."""

    drowsy_power: int
    companion_xp: int


def calculate_drowsy_power(
    sleep_minutes: int,
    recent_sleep_minutes: Sequence[int] = (),
) -> SleepReward:
    """Return a bounded, illustrative score based on sleep duration/consistency.

    The score is a game mechanic, not a recommended sleep duration. Consistency
    is based on the spread of user-provided recent durations; missing history
    receives a neutral consistency factor rather than a penalty.
    """
    if sleep_minutes < 0 or any(value < 0 for value in recent_sleep_minutes):
        raise ValueError("Sleep durations must be non-negative minutes.")

    duration_component = min(sleep_minutes / 480, 1.0) * 70
    if len(recent_sleep_minutes) < 2:
        consistency_component = 15.0
    else:
        average = mean(recent_sleep_minutes)
        variance = mean((value - average) ** 2 for value in recent_sleep_minutes)
        standard_deviation = sqrt(variance)
        consistency_component = max(0.0, 15.0 * (1 - standard_deviation / 240))

    score = round(min(100.0, duration_component + consistency_component + 15.0))
    return SleepReward(drowsy_power=score, companion_xp=score)


def activity_items_for_steps(steps: int) -> dict[str, int]:
    """Convert step milestones into capped, non-clinical game items.

    One berry is earned per 2,500 steps, capped at four per day. This is only a
    prototype reward rule and should be user-configurable; it is not an activity
    recommendation. No items are removed when a milestone is not reached.
    """
    if steps < 0:
        raise ValueError("Steps must be non-negative.")
    berries = min(steps // 2_500, 4)
    return {"berries": berries, "candy": berries}


def glucose_logging_reward(consecutive_logging_days: int) -> dict[str, int | bool]:
    """Reward logging consistency only, never glucose values or ranges.

    The encounter chance is capped and based solely on a consecutive logging
    streak. A missed day resets future streak progress in the caller's tracker,
    but this function does not remove previously earned rewards.
    """
    if consecutive_logging_days < 0:
        raise ValueError("Logging days must be non-negative.")
    encounter = consecutive_logging_days >= 3 and consecutive_logging_days % 3 == 0
    return {
        "logging_days": consecutive_logging_days,
        "rare_encounter": encounter,
        "encounter_tokens": 1 if encounter else 0,
    }


def time_in_range_percentage(
    readings_mg_dl: Sequence[float],
    lower: float = 70.0,
    upper: float = 180.0,
) -> float | None:
    """Return an informational percentage, never a game reward or alert.

    Empty input returns ``None``. Threshold defaults are supplied only to match
    the requested display convention; users should consult their care team for
    personal targets. The result must not influence encounters, XP, or penalties.
    """
    if lower >= upper:
        raise ValueError("lower must be less than upper.")
    if not readings_mg_dl:
        return None
    if any(value < 0 for value in readings_mg_dl):
        raise ValueError("Readings must be non-negative.")
    in_range = sum(lower <= value <= upper for value in readings_mg_dl)
    return round(100 * in_range / len(readings_mg_dl), 1)
