import pytest

from smart_study_planner.data.loader import load_students
from smart_study_planner.scenarios import SCENARIO_FILE, TODAY, learned_cpts, plot, run_student
from smart_study_planner.states import ACTION_HOURS


@pytest.fixture(scope="module")
def results():
    learned = learned_cpts()
    return [(s, run_student(s, learned)) for s in load_students(SCENARIO_FILE)]


def test_every_scenario_produces_a_decision_per_upcoming_subject(results):
    for student, runs in results:
        assert len(runs) == len(student.upcoming_subjects(TODAY)) > 0


def test_plan_never_uses_more_hours_than_the_student_has(results):
    for student, runs in results:
        free = student.free_hours_today
        for run in runs:
            assert run["free_before"] == free  # remaining-hours rule passed on correctly
            hours = ACTION_HOURS[run["decision"].best_action]
            assert hours <= free or run["decision"].best_action == "Rest"
            free -= hours
        assert free >= 0


def test_subjects_are_decided_nearest_exam_first(results):
    for _, runs in results:
        dates = [run["subject"].exam_date for run in runs]
        assert dates == sorted(dates)


def test_figure_is_written(results, tmp_path):
    path = plot(results, tmp_path / "eu.png")
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
