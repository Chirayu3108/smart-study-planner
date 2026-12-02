# Tests for putting study sessions into a (fake) Google Calendar.
# The plans here are made by hand (TEST FIXTURE ONLY), so these tests do
# not depend on which action the model picks.

from datetime import date, datetime, timedelta, timezone

import pytest

from fake_calendar import FakeCalendar, http_error
from smart_study_planner.calendar.service import CalendarError, read_exam_dates
from smart_study_planner.calendar.study_events import sync_study_events
from smart_study_planner.data.loader import load_students
from smart_study_planner.scheduler.planner import DayPlan, StudySession, SubjectPlan

TODAY = date(2026, 11, 30)
ZONE = timezone(timedelta(hours=-8))


def at(hour, minute=0):
    return datetime(2026, 11, 30, hour, minute, tzinfo=ZONE)


def make_plan(sessions, student_index=0):
    # sessions: {subject_id: (action, start hour)}. Other subjects rest.
    student = load_students()[student_index]
    subject_plans = []
    for subject in student.subjects:
        session = None
        if subject.subject_id in sessions:
            action, hour = sessions[subject.subject_id]
            length = 5 if action == "IntensiveStudy" else 1
            session = StudySession(subject.subject_id, subject.name, action,
                                   at(hour), at(hour) + timedelta(hours=length))
        subject_plans.append(SubjectPlan(subject, 6, None, None, session))
    return DayPlan(student, TODAY, subject_plans)


def exam_event():
    return {"id": "exam1", "summary": "EXAM: COSC329", "start": {"date": "2026-12-03"}}


def test_dry_run_changes_nothing():
    calendar = FakeCalendar([exam_event()])
    changes = sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 18)}))
    assert changes == [("create", "MATH221")]
    assert len(calendar.items) == 1  # only the exam


def test_write_creates_tagged_events():
    calendar = FakeCalendar([])
    plan = make_plan({"COSC329": ("IntensiveStudy", 13), "MATH221": ("LightReview", 18)})
    changes = sync_study_events(calendar, plan, dry_run=False)
    assert changes == [("create", "COSC329"), ("create", "MATH221")]
    event = calendar.items[1]
    assert event["summary"] == "Study MATH221: Light review (1 hour)"
    assert event["start"]["dateTime"] == "2026-11-30T18:00:00-08:00"
    assert event["end"]["dateTime"] == "2026-11-30T19:00:00-08:00"
    assert event["extendedProperties"]["private"] == {
        "smart_study_student": "S1", "smart_study_day": "2026-11-30",
        "smart_study_subject": "MATH221"}


def test_running_twice_makes_no_duplicates():
    calendar = FakeCalendar([])
    plan = make_plan({"COSC329": ("IntensiveStudy", 13), "MATH221": ("LightReview", 18)})
    sync_study_events(calendar, plan, dry_run=False)
    changes = sync_study_events(calendar, plan, dry_run=False)
    assert changes == [("keep", "COSC329"), ("keep", "MATH221")]
    assert len(calendar.items) == 2


def test_same_time_in_another_time_zone_is_kept():
    # Google may send 18:00 Vancouver back as 02:00 UTC the next day.
    calendar = FakeCalendar([])
    plan = make_plan({"MATH221": ("LightReview", 18)})
    sync_study_events(calendar, plan, dry_run=False)
    calendar.items[0]["start"] = {"dateTime": "2026-12-01T02:00:00Z"}
    calendar.items[0]["end"] = {"dateTime": "2026-12-01T03:00:00Z"}
    assert sync_study_events(calendar, plan, dry_run=False) == [("keep", "MATH221")]


def test_moved_session_is_updated_not_duplicated():
    calendar = FakeCalendar([])
    sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 18)}), dry_run=False)
    changes = sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 20)}), dry_run=False)
    assert changes == [("update", "MATH221")]
    assert len(calendar.items) == 1
    assert calendar.items[0]["start"]["dateTime"] == "2026-11-30T20:00:00-08:00"


def test_session_no_longer_planned_is_deleted():
    calendar = FakeCalendar([exam_event()])
    sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 18)}), dry_run=False)
    changes = sync_study_events(calendar, make_plan({}), dry_run=False)  # rest day now
    assert changes == [("delete", "MATH221")]
    assert calendar.items == [exam_event()]  # the exam is never touched


def test_other_students_events_are_not_touched():
    calendar = FakeCalendar([])
    sync_study_events(calendar, make_plan({"COSC329": ("LightReview", 18)}, 1), dry_run=False)
    changes = sync_study_events(calendar, make_plan({}, 0), dry_run=False)
    assert changes == []
    assert len(calendar.items) == 1  # student S2's session is still there


def test_study_events_are_not_read_as_exams():
    calendar = FakeCalendar([])
    sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 18)}), dry_run=False)
    assert read_exam_dates(calendar, TODAY) == {}


def test_google_error_gives_calendar_error():
    calendar = FakeCalendar([])
    calendar.error = http_error(500)
    with pytest.raises(CalendarError, match="Google Calendar error"):
        sync_study_events(calendar, make_plan({"MATH221": ("LightReview", 18)}), dry_run=False)
