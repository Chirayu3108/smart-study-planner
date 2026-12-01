# Tests for the planner. They use the real model, learned from generated data.
# They check rules that must always hold, not which action the model picks.

from datetime import date, time, timedelta

import pandas as pd
import pytest

from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.data.loader import load_students
from smart_study_planner.data.models import Student, Subject, Topic
from smart_study_planner.scheduler.planner import format_plan, plan_day
from smart_study_planner.states import ACTION_HOURS

TODAY = date(2026, 11, 30)


@pytest.fixture(scope="module")
def learned():
    subject_rows, topic_rows = generator.generate()
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


@pytest.fixture(scope="module")
def plans(learned):
    result = []
    for student in load_students():
        result.append(plan_day(student, TODAY, learned=learned))
    return result


def test_subjects_are_planned_nearest_exam_first(plans):
    for day_plan in plans:
        dates = []
        for plan in day_plan.subject_plans:
            dates.append(plan.subject.exam_date)
        assert dates == sorted(dates)
        assert len(dates) == 3


def test_never_more_hours_than_free(plans):
    for day_plan in plans:
        assert day_plan.total_hours() <= day_plan.student.free_hours_today


def test_each_subject_gets_the_hours_left(plans):
    # Remaining-hours rule: the next subject starts with what is left.
    for day_plan in plans:
        expected = day_plan.student.free_hours_today
        for plan in day_plan.subject_plans:
            assert plan.free_hours_before == expected
            expected = max(0, expected - ACTION_HOURS[plan.decision.best_action])


def test_chosen_action_fits_in_the_hours_left(plans):
    for day_plan in plans:
        for plan in day_plan.subject_plans:
            assert ACTION_HOURS[plan.decision.best_action] <= plan.free_hours_before


def test_sessions_match_the_action(plans):
    for day_plan in plans:
        for plan in day_plan.subject_plans:
            action = plan.decision.best_action
            if action == "Rest":
                assert plan.session is None
            else:
                assert plan.session.action == action
                assert plan.session.end - plan.session.start == timedelta(hours=ACTION_HOURS[action])
            assert plan.recommendation.best_action == action


def test_sessions_follow_each_other_with_a_break(learned):
    # A student with lots of free time, so there is more than one session.
    student = load_students()[0]
    student.free_hours_today = 12
    day_plan = plan_day(student, TODAY, learned=learned, start_time=time(9, 0), break_minutes=30)
    sessions = day_plan.sessions()
    if len(sessions) > 0:
        assert sessions[0].start.hour == 9
        assert sessions[0].start.tzinfo is not None  # has a time zone
    for i in range(1, len(sessions)):
        assert sessions[i].start == sessions[i - 1].end + timedelta(minutes=30)


def test_sessions_never_go_past_latest_end(learned):
    # Scenario SC4 (three exams, 7 free hours) used to end at 1:30 am.
    from smart_study_planner.scenarios import SCENARIO_FILE
    student = load_students(SCENARIO_FILE)[3]
    day_plan = plan_day(student, TODAY, learned=learned)
    sessions = day_plan.sessions()
    assert len(sessions) > 0
    last_end = sessions[-1].end
    assert last_end.date() == TODAY
    assert (last_end.hour, last_end.minute) <= (23, 0)


def test_start_earlier_only_when_needed(learned):
    # One short session easily fits after 6 pm, so it starts at 6 pm.
    day_plan = plan_day(one_subject_student(1.5, date(2026, 12, 3)), TODAY, learned=learned)
    for session in day_plan.sessions():
        assert session.start.hour == 18


def one_subject_student(free_hours, exam_date):
    topics = [Topic("T1", "Topic 1", 3, 40), Topic("T2", "Topic 2", 3, 60)]
    subject = Subject("COSC329", "AI", 4, exam_date, topics)
    return Student("X", "Test Student", 3, 7, 5, free_hours, [subject])


def test_no_free_time_means_rest(learned):
    day_plan = plan_day(one_subject_student(0, date(2026, 12, 3)), TODAY, learned=learned)
    assert day_plan.subject_plans[0].decision.best_action == "Rest"
    assert day_plan.sessions() == []


def test_past_exams_are_not_planned(learned):
    day_plan = plan_day(one_subject_student(4, date(2026, 11, 1)), TODAY, learned=learned)
    assert day_plan.subject_plans == []
    assert "No upcoming exams." in format_plan(day_plan)


def test_format_plan(plans):
    text = format_plan(plans[0])
    assert text.startswith("Study plan for Sample Student A (S1) on 2026-11-30")
    assert "COSC329 (exam in 3 days)" in text
