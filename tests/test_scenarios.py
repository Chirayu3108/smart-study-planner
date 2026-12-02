import pytest

from smart_study_planner.data.loader import load_students
from smart_study_planner.scenarios import SCENARIO_FILE, TODAY, learned_cpts, plot
from smart_study_planner.scheduler.planner import plan_day

# Hour limits and nearest-exam-first ordering are tested in test_planner.py;
# these tests only cover what is specific to the scenario students.


@pytest.fixture(scope="module")
def results():
    learned = learned_cpts()
    return [(s, plan_day(s, TODAY, learned)) for s in load_students(SCENARIO_FILE)]


def test_every_scenario_plans_every_upcoming_subject(results):
    for student, day_plan in results:
        assert len(day_plan.subject_plans) == len(student.upcoming_subjects(TODAY)) > 0
        assert day_plan.total_hours() <= student.free_hours_today


def test_study_actions_get_a_session_and_rest_does_not(results):
    for _, day_plan in results:
        for plan in day_plan.subject_plans:
            assert (plan.session is None) == (plan.decision.best_action == "Rest")


def test_figure_is_written(results, tmp_path):
    path = plot(results, tmp_path / "eu.png")
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
