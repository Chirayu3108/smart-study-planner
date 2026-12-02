# End-to-end test of the whole chain (PROJECT_CONTEXT section 15):
# student data -> exam dates from the calendar -> evidence -> Bayesian network
# -> expected utility -> chosen action -> plan -> calendar events.
# Google Calendar is the fake one; the model is the real one.

from datetime import date

import pandas as pd
import pytest

from fake_calendar import FakeCalendar
from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.calendar.service import apply_exam_dates, read_exam_dates
from smart_study_planner.calendar.study_events import sync_study_events
from smart_study_planner.data import generator
from smart_study_planner.data.loader import load_students
from smart_study_planner.scheduler.planner import plan_day

TODAY = date(2026, 11, 30)


@pytest.fixture(scope="module")
def learned():
    subject_rows, topic_rows = generator.generate()
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


def exam(title, day):
    return {"id": title, "summary": title, "start": {"date": day}}


def run_once(calendar, learned, student_index):
    # One full run, like a student using the planner once.
    student = load_students()[student_index]
    not_found = apply_exam_dates(student, read_exam_dates(calendar, TODAY))
    day_plan = plan_day(student, TODAY, learned=learned)
    changes = sync_study_events(calendar, day_plan, dry_run=False)
    return student, not_found, day_plan, changes


def test_whole_chain(learned):
    exams = [exam("EXAM: COSC329", "2026-12-04"), exam("EXAM: MATH221", "2026-12-15"),
             exam("EXAM: ENGL112", "2026-12-18")]
    calendar = FakeCalendar(list(exams))

    student, not_found, day_plan, changes = run_once(calendar, learned, 0)

    # The calendar's exam dates were used.
    assert not_found == []
    assert student.subjects[0].exam_date == date(2026, 12, 4)
    assert day_plan.subject_plans[0].subject.subject_id == "COSC329"  # nearest exam first

    # Every planned session became exactly one calendar event at the same time.
    sessions = day_plan.sessions()
    assert len(sessions) > 0  # so this test really checks some events
    study_events = []
    for event in calendar.items:
        if event not in exams:
            study_events.append(event)
    assert len(study_events) == len(sessions)
    for session in sessions:
        matches = 0
        for event in study_events:
            if (event["summary"].startswith("Study " + session.subject_id + ":")
                    and event["start"]["dateTime"] == session.start.isoformat()
                    and event["end"]["dateTime"] == session.end.isoformat()):
                matches += 1
        assert matches == 1

    # Nothing more than the free time was planned, and the exams are untouched.
    assert day_plan.total_hours() <= student.free_hours_today
    for event in exams:
        assert event in calendar.items


def test_running_again_changes_nothing(learned):
    calendar = FakeCalendar([exam("EXAM: COSC329", "2026-12-04")])
    run_once(calendar, learned, 0)
    events_after_first_run = len(calendar.items)

    student, not_found, day_plan, changes = run_once(calendar, learned, 0)
    assert len(calendar.items) == events_after_first_run
    for what, subject_id in changes:
        assert what == "keep"


def test_two_students_share_one_calendar(learned):
    # Each student's sessions are kept apart by their tags.
    calendar = FakeCalendar([])
    student_a, x, plan_a, y = run_once(calendar, learned, 0)
    student_b, x, plan_b, y = run_once(calendar, learned, 1)
    assert len(calendar.items) == len(plan_a.sessions()) + len(plan_b.sessions())
