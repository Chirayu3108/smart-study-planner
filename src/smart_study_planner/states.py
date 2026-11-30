"""Discretization rules and deterministic helpers shared across the project.

State names come from `STATES` in bayesian_network/network.py, which is the
single definition of every variable's states. This module adds the bin
boundaries from design decision D6 and the deterministic rules (D2, D3, D5).
The data generator, the loader, the Bayesian model and the UI must all use
these functions so that the same raw input always maps to the same state.
"""

import math
from numbers import Real

from smart_study_planner.bayesian_network.network import STATES

# Low=0, Medium=1, High=2, used by the aggregation chain (D3).
MASTERY_ORDER = STATES["FutureMastery"]

# Hours of study each action schedules (design decision D4).
ACTION_HOURS: dict[str, int] = {"IntensiveStudy": 5, "LightReview": 1, "Rest": 0}


def check_state(variable: str, state: str) -> str:
    """Return `state` if it is a valid state of `variable`, else raise ValueError."""
    if variable not in STATES:
        raise ValueError(f"Unknown variable {variable!r}")
    if state not in STATES[variable]:
        allowed = ", ".join(STATES[variable])
        raise ValueError(f"{state!r} is not a state of {variable} (allowed: {allowed})")
    return state


# --- Discretization of raw inputs (design decision D6)


def _check_number(name: str, value, low: float, high: float | None, integer: bool) -> None:
    if isinstance(value, bool) or not isinstance(value, Real) or math.isnan(value):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if integer and value != int(value):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if value < low or (high is not None and value > high):
        upper = "" if high is None else f" and at most {high}"
        raise ValueError(f"{name} must be at least {low}{upper}, got {value!r}")


def study_consistency_state(days_studied_last_7: int) -> str:
    """Days studied in the last 7: 0-2 Low, 3-4 Medium, 5-7 High."""
    _check_number("Days studied in last 7", days_studied_last_7, 0, 7, integer=True)
    if days_studied_last_7 <= 2:
        return "Low"
    if days_studied_last_7 <= 4:
        return "Medium"
    return "High"


def sleep_quality_state(avg_sleep_hours: float) -> str:
    """Average sleep per night: < 6 Poor, 6 to < 7.5 Average, >= 7.5 Good."""
    _check_number("Average sleep hours", avg_sleep_hours, 0, 24, integer=False)
    if avg_sleep_hours < 6:
        return "Poor"
    if avg_sleep_hours < 7.5:
        return "Average"
    return "Good"


def current_stress_state(stress_rating: int) -> str:
    """Self-rated stress 1-10: 1-3 Low, 4-6 Medium, 7-10 High."""
    _check_number("Stress rating", stress_rating, 1, 10, integer=True)
    if stress_rating <= 3:
        return "Low"
    if stress_rating <= 6:
        return "Medium"
    return "High"


def available_time_state(free_hours: float) -> str:
    """Free study hours: < 2 Low, 2 to < 5 Medium, >= 5 High."""
    _check_number("Free study hours", free_hours, 0, 24, integer=False)
    if free_hours < 2:
        return "Low"
    if free_hours < 5:
        return "Medium"
    return "High"


def days_to_exam_state(days: int) -> str:
    """Whole days until the exam: 0-3 VerySoon, 4-10 Soon, >= 11 Later.

    A past exam (negative days) is not binned: callers must exclude it from
    planning, so it raises ValueError.
    """
    _check_number("Days to exam", days, 0, None, integer=True)
    if days <= 3:
        return "VerySoon"
    if days <= 10:
        return "Soon"
    return "Later"


def difficulty_state(rating: int) -> str:
    """Difficulty rating 1-5: 1-2 Easy, 3 Medium, 4-5 Hard (subjects and topics)."""
    _check_number("Difficulty rating", rating, 1, 5, integer=True)
    if rating <= 2:
        return "Easy"
    if rating == 3:
        return "Medium"
    return "Hard"


def mastery_state(percent: float) -> str:
    """Mastery percentage 0-100: < 50 Low, 50 to < 75 Medium, >= 75 High."""
    _check_number("Mastery percent", percent, 0, 100, integer=False)
    if percent < 50:
        return "Low"
    if percent < 75:
        return "Medium"
    return "High"


# --- Remaining-hours rule (design decision D2)


def remaining_hours(free_hours: float, committed_hours: float) -> float:
    """Hours still free after sessions already chosen for earlier subjects today."""
    return max(0.0, free_hours - committed_hours)


# --- Deterministic CPT logic shared by the generator and the model


def round_half_up(x: float) -> int:
    """Round to the nearest integer, with halves going up (D3).

    Python's round() sends halves to the nearest even number
    (round(0.5) == 0, round(1.5) == 2), which would treat Low+Medium and
    Medium+High differently.
    """
    return math.floor(x + 0.5)


def combine_mastery(previous: str, next_topic: str, k: int) -> str:
    """One step of the aggregation chain (D3).

    `previous` is the rounded mean of the first `k` topics; the result is
    floor((k * previous + next) / (k + 1) + 0.5) with Low=0, Medium=1, High=2.
    Integer arithmetic is used so no floating-point error can flip a half.
    """
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    prev_value = MASTERY_ORDER.index(check_state("SubjectMastery", previous))
    next_value = MASTERY_ORDER.index(check_state("FutureMastery", next_topic))
    total, count = k * prev_value + next_value, k + 1
    return MASTERY_ORDER[(2 * total + count) // (2 * count)]


def aggregate_mastery(topic_masteries: list[str]) -> str:
    """SubjectMastery from the topics' FutureMastery states, via the chain (D3).

    With one topic the state is copied. Because each step rounds, the chain
    approximates the mean: e.g. [Medium, Low, Low] gives Medium although the
    exact mean (0.33) would round to Low.
    """
    if not topic_masteries:
        raise ValueError("A subject needs at least one topic")
    result = check_state("FutureMastery", topic_masteries[0])
    for k, state in enumerate(topic_masteries[1:], start=1):
        result = combine_mastery(result, state, k)
    return result


# PlannedWorkload given (StudyAction, AvailableStudyTime) (design decision D5).
_WORKLOAD_TABLE: dict[str, dict[str, str]] = {
    "Rest": {"Low": "Low", "Medium": "Low", "High": "Low"},
    "LightReview": {"Low": "Medium", "Medium": "Low", "High": "Low"},
    "IntensiveStudy": {"Low": "High", "Medium": "High", "High": "Medium"},
}


def planned_workload(action: str, available_time: str) -> str:
    """Deterministic PlannedWorkload state for an action and AvailableStudyTime state."""
    check_state("StudyAction", action)
    check_state("AvailableStudyTime", available_time)
    return _WORKLOAD_TABLE[action][available_time]
