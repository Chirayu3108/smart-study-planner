import pytest

from smart_study_planner import states as s
from smart_study_planner.bayesian_network.network import STATES


@pytest.mark.parametrize(
    "func, value, expected",
    [
        (s.study_consistency_state, 0, "Low"),
        (s.study_consistency_state, 2, "Low"),
        (s.study_consistency_state, 3, "Medium"),
        (s.study_consistency_state, 4, "Medium"),
        (s.study_consistency_state, 5, "High"),
        (s.study_consistency_state, 7, "High"),
        (s.sleep_quality_state, 5.99, "Poor"),
        (s.sleep_quality_state, 6, "Average"),
        (s.sleep_quality_state, 7.49, "Average"),
        (s.sleep_quality_state, 7.5, "Good"),
        (s.current_stress_state, 1, "Low"),
        (s.current_stress_state, 3, "Low"),
        (s.current_stress_state, 4, "Medium"),
        (s.current_stress_state, 6, "Medium"),
        (s.current_stress_state, 7, "High"),
        (s.current_stress_state, 10, "High"),
        (s.available_time_state, 0, "Low"),
        (s.available_time_state, 1.99, "Low"),
        (s.available_time_state, 2, "Medium"),
        (s.available_time_state, 4.99, "Medium"),
        (s.available_time_state, 5, "High"),
        (s.days_to_exam_state, 0, "VerySoon"),
        (s.days_to_exam_state, 3, "VerySoon"),
        (s.days_to_exam_state, 4, "Soon"),
        (s.days_to_exam_state, 10, "Soon"),
        (s.days_to_exam_state, 11, "Later"),
        (s.difficulty_state, 1, "Easy"),
        (s.difficulty_state, 2, "Easy"),
        (s.difficulty_state, 3, "Medium"),
        (s.difficulty_state, 4, "Hard"),
        (s.difficulty_state, 5, "Hard"),
        (s.mastery_state, 0, "Low"),
        (s.mastery_state, 49.9, "Low"),
        (s.mastery_state, 50, "Medium"),
        (s.mastery_state, 74.9, "Medium"),
        (s.mastery_state, 75, "High"),
        (s.mastery_state, 100, "High"),
    ],
)
def test_bin_boundaries(func, value, expected):
    assert func(value) == expected


@pytest.mark.parametrize(
    "func, value",
    [
        (s.study_consistency_state, 8),
        (s.study_consistency_state, 2.5),
        (s.current_stress_state, 0),
        (s.current_stress_state, 11),
        (s.days_to_exam_state, -1),
        (s.difficulty_state, 6),
        (s.mastery_state, 101),
        (s.sleep_quality_state, float("nan")),
        (s.available_time_state, "3"),
        (s.available_time_state, True),
    ],
)
def test_invalid_inputs_are_rejected(func, value):
    with pytest.raises(ValueError):
        func(value)


def test_action_hours_cover_every_action():
    assert set(s.ACTION_HOURS) == set(STATES["StudyAction"])


def test_bin_outputs_are_valid_states():
    # Every bin function must return a state the network knows about.
    assert s.study_consistency_state(5) in STATES["StudyConsistency"]
    assert s.sleep_quality_state(8) in STATES["SleepQuality"]
    assert s.current_stress_state(5) in STATES["CurrentStress"]
    assert s.available_time_state(3) in STATES["AvailableStudyTime"]
    assert s.days_to_exam_state(20) in STATES["DaysToExam"]
    assert s.difficulty_state(1) in STATES["SubjectDifficulty"]
    assert s.difficulty_state(5) in STATES["TopicDifficulty"]
    assert s.mastery_state(60) in STATES["CurrentMastery"]


def test_check_state():
    assert s.check_state("DaysToExam", "Soon") == "Soon"
    with pytest.raises(ValueError):
        s.check_state("DaysToExam", "Medium")
    with pytest.raises(ValueError):
        s.check_state("NotAVariable", "Low")


def test_round_half_up_differs_from_python_round():
    assert s.round_half_up(0.5) == 1 and round(0.5) == 0
    assert s.round_half_up(1.5) == 2
    assert s.round_half_up(1.49) == 1


@pytest.mark.parametrize(
    "topics, expected",
    [
        (["High"], "High"),
        (["Low", "Medium"], "Medium"),  # halves round up
        (["Medium", "High"], "High"),
        (["Low", "High"], "Medium"),
        (["Low", "Low", "High"], "Medium"),
        (["High", "High", "Low"], "Medium"),  # mean 1.33
        (["High", "High", "Medium"], "High"),  # mean 1.67
        (["Medium", "Low", "Low"], "Low"),  # mean 0.33 (the old chain gave Medium)
        (["High", "Low", "Low", "Low", "Low"], "Low"),  # mean 0.4
        (["Low", "Low", "Medium", "High"], "Medium"),  # mean 0.75
        (["Low", "High", "High", "Low"], "Medium"),  # mean 1.0
    ],
)
def test_aggregate_mastery(topics, expected):
    assert s.aggregate_mastery(topics) == expected


def test_aggregate_mastery_ignores_topic_order():
    from itertools import permutations
    # The old chain depended on topic order; the exact mean must not.
    for order in permutations(["Low", "Medium", "High", "High"]):
        assert s.aggregate_mastery(list(order)) == "Medium"  # mean 1.25


def test_aggregate_mastery_rejects_bad_input():
    with pytest.raises(ValueError):
        s.aggregate_mastery([])
    with pytest.raises(ValueError):
        s.aggregate_mastery(["Low", "Great"])


def test_remaining_hours_never_negative():
    assert s.remaining_hours(6, 5) == 1
    assert s.remaining_hours(3, 5) == 0


def test_planned_workload_matches_d5_table():
    assert s.planned_workload("Rest", "Low") == "Low"
    assert s.planned_workload("LightReview", "Low") == "Medium"
    assert s.planned_workload("LightReview", "High") == "Low"
    assert s.planned_workload("IntensiveStudy", "Medium") == "High"
    assert s.planned_workload("IntensiveStudy", "High") == "Medium"
    for action in STATES["StudyAction"]:
        for available in STATES["AvailableStudyTime"]:
            assert s.planned_workload(action, available) in STATES["PlannedWorkload"]
