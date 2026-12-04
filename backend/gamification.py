"""Pure, motivational game mechanics; contains no medical decision logic."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import mean
from typing import Sequence


@dataclass(frozen=True)
class SleepReward:
    """Illustrative Drowsy Power and companion XP values."""

    drowsy_power: int
    companion_xp: int


def calculate_drowsy_power(
    sleep_minutes: int,
    recent_sleep_minutes: Sequence[int] = (),
) -> SleepReward:
    """Calculate an illustrative bounded score from duration and consistency.

    This is only a game score, not a sleep recommendation, health assessment, or
    target. Missing history receives a neutral consistency component.
    """
    if sleep_minutes < 0 or any(value < 0 for value in recent_sleep_minutes):
        raise ValueError("Sleep durations must be non-negative minutes.")
    duration = min(sleep_minutes / 480, 1.0) * 70
    if len(recent_sleep_minutes) < 2:
        consistency = 15.0
    else:
        average = mean(recent_sleep_minutes)
        variance = mean((value - average) ** 2 for value in recent_sleep_minutes)
        consistency = max(0.0, 15.0 * (1 - sqrt(variance) / 240))
    score = round(min(100.0, duration + consistency + 15))
    return SleepReward(score, score)


def activity_items_for_steps(steps: int) -> dict[str, int]:
    """Convert step milestones into capped prototype berries and candy.

    This is not a recommended activity goal. Rewards only increase; missing a
    milestone never removes previously earned items.
    """
    if steps < 0:
        raise ValueError("Steps must be non-negative.")
    berries = min(steps // 2_500, 4)
    return {"berries": berries, "candy": berries}


def glucose_logging_reward(consecutive_logging_days: int) -> dict[str, int | bool]:
    """Reward logging cadence, never the glucose value or its range."""
    if consecutive_logging_days < 0:
        raise ValueError("Logging days must be non-negative.")
    encounter = consecutive_logging_days > 0 and consecutive_logging_days % 3 == 0
    return {
        "logging_days": consecutive_logging_days,
        "rare_encounter": encounter,
        "encounter_tokens": int(encounter),
    }


def time_in_range_percentage(
    readings_mg_dl: Sequence[float], lower: float = 70, upper: float = 180
) -> float | None:
    """Return an informational percentage only; never use it for rewards.

    The conventional range is a display placeholder, not a personal target.
    Users should consult their care team about personal metrics. Empty input
    returns ``None`` and no reading is ever penalized.
    """
    if lower >= upper:
        raise ValueError("lower must be less than upper.")
    if any(value < 0 for value in readings_mg_dl):
        raise ValueError("Readings must be non-negative.")
    if not readings_mg_dl:
        return None
    in_range = sum(lower <= value <= upper for value in readings_mg_dl)
    return round(100 * in_range / len(readings_mg_dl), 1)
