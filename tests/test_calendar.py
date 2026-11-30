# Tests for Google Calendar login and reading exams, using a fake calendar.

import json
from datetime import date

import pytest

from fake_calendar import FakeCalendar, http_error
from smart_study_planner.calendar import auth
from smart_study_planner.calendar.service import (
    CalendarError,
    apply_exam_dates,
    parse_exam_event,
    read_exam_dates,
)
from smart_study_planner.data.loader import load_students

TODAY = date(2026, 11, 30)


def exam(title, day):
    # An all-day event.
    return {"summary": title, "start": {"date": day}}


# --- Reading one event

def test_all_day_exam():
    assert parse_exam_event(exam("EXAM: COSC329", "2026-12-03")) == ("COSC329", date(2026, 12, 3))


def test_timed_exam_uses_its_own_time_zone():
    # 11 pm in Vancouver is already the next day in UTC; the exam is still Dec 3.
    event = {"summary": "EXAM: COSC329", "start": {"dateTime": "2026-12-03T23:00:00-08:00"}}
    assert parse_exam_event(event) == ("COSC329", date(2026, 12, 3))


def test_utc_time_with_z():
    event = {"summary": "EXAM: MATH221", "start": {"dateTime": "2026-12-09T15:00:00Z"}}
    assert parse_exam_event(event) == ("MATH221", date(2026, 12, 9))


def test_spaces_and_case_do_not_matter():
    assert parse_exam_event(exam("exam: cosc 329", "2026-12-03"))[0] == "COSC329"


def test_events_that_are_not_exams():
    assert parse_exam_event(exam("Study group", "2026-12-03")) is None
    assert parse_exam_event(exam("EXAM:", "2026-12-03")) is None
    assert parse_exam_event({"summary": "EXAM: COSC329"}) is None  # no start
    assert parse_exam_event({"start": {"date": "2026-12-03"}}) is None  # no title


# --- Reading the calendar

def test_read_exam_dates_from_all_pages():
    calendar = FakeCalendar([
        exam("EXAM: COSC329", "2026-12-03"),
        exam("Dentist", "2026-12-04"),
        exam("EXAM: MATH221", "2026-12-09"),
        exam("EXAM: ENGL112", "2026-12-18"),
        exam("Party", "2026-12-20"),
    ], page_size=2)
    exam_dates = read_exam_dates(calendar, TODAY)
    assert exam_dates == {
        "COSC329": date(2026, 12, 3),
        "MATH221": date(2026, 12, 9),
        "ENGL112": date(2026, 12, 18),
    }
    assert calendar.list_calls == [None, "2", "4"]  # read 3 pages


def test_earliest_exam_is_used_and_past_exams_ignored():
    calendar = FakeCalendar([
        exam("EXAM: COSC329", "2026-11-20"),  # already passed
        exam("EXAM: COSC329", "2026-12-15"),  # final
        exam("EXAM: COSC329", "2026-12-03"),  # midterm, earliest upcoming
    ])
    assert read_exam_dates(calendar, TODAY) == {"COSC329": date(2026, 12, 3)}


def test_google_error_gives_calendar_error():
    calendar = FakeCalendar([])
    calendar.error = http_error(403)
    with pytest.raises(CalendarError, match="Google Calendar error"):
        read_exam_dates(calendar, TODAY)


def test_no_internet_gives_calendar_error():
    calendar = FakeCalendar([])
    calendar.error = OSError("network is down")
    with pytest.raises(CalendarError, match="Could not reach"):
        read_exam_dates(calendar, TODAY)


# --- Putting exam dates into a student

def test_apply_exam_dates():
    student = load_students()[0]  # subjects COSC329, MATH221, ENGL112
    not_found = apply_exam_dates(student, {"COSC329": date(2026, 12, 5)})
    assert student.subjects[0].exam_date == date(2026, 12, 5)
    assert student.subjects[0].days_to_exam(TODAY) == 5
    assert not_found == ["MATH221", "ENGL112"]
    assert student.subjects[1].exam_date == date(2026, 12, 9)  # kept its old date


# --- Login

def test_missing_credentials_file(tmp_path):
    with pytest.raises(auth.CalendarSetupError, match="credentials.json not found"):
        auth.get_credentials(tmp_path / "credentials.json", tmp_path / "token.json")


def write_fake_token(token_path, expiry):
    token = {"token": "fake", "refresh_token": "fake", "client_id": "fake",
             "client_secret": "fake", "scopes": auth.SCOPES, "expiry": expiry}
    token_path.write_text(json.dumps(token))


def test_saved_token_is_reused(tmp_path):
    # A saved login that has not expired: no browser login needed.
    token_path = tmp_path / "token.json"
    write_fake_token(token_path, "2099-01-01T00:00:00Z")
    creds = auth.get_credentials(tmp_path / "credentials.json", token_path)
    assert creds.token == "fake"


def test_expired_token_that_cannot_refresh(tmp_path, monkeypatch):
    # The saved login expired and refreshing fails, so we need to log in
    # again. With no credentials.json, that gives a clear error.
    token_path = tmp_path / "token.json"
    write_fake_token(token_path, "2000-01-01T00:00:00Z")

    def failing_refresh(self, request):
        raise Exception("refresh failed")

    monkeypatch.setattr(auth.Credentials, "refresh", failing_refresh)
    with pytest.raises(auth.CalendarSetupError, match="credentials.json not found"):
        auth.get_credentials(tmp_path / "credentials.json", token_path)


class DeniedFlow:
    # Acts like the browser login when the user clicks "Cancel".
    def run_local_server(self, port):
        raise Exception("access_denied")


def test_denied_login(tmp_path, monkeypatch):
    credentials_path = tmp_path / "credentials.json"
    credentials_path.write_text("{}")

    def fake_from_file(path, scopes):
        return DeniedFlow()

    monkeypatch.setattr(auth.InstalledAppFlow, "from_client_secrets_file", fake_from_file)
    with pytest.raises(auth.CalendarSetupError, match="access was denied"):
        auth.get_credentials(credentials_path, tmp_path / "token.json")
    assert not (tmp_path / "token.json").exists()


def test_only_event_access_is_requested():
    assert auth.SCOPES == ["https://www.googleapis.com/auth/calendar.events"]
