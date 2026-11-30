# Read exam dates from Google Calendar.
#
# An exam is any event whose title starts with "EXAM:", followed by the
# subject ID, for example "EXAM: COSC329". Spaces and upper/lower case in
# the subject ID do not matter ("EXAM: cosc 329" also works).

from datetime import date, datetime, time, timedelta, timezone

from googleapiclient.errors import HttpError

EXAM_PREFIX = "EXAM:"


class CalendarError(Exception):
    # Google Calendar could not be reached or gave an error.
    pass


def clean_subject_id(text):
    # "cosc 329" -> "COSC329"
    return text.replace(" ", "").upper()


def parse_exam_event(event):
    # Returns (subject_id, exam_date), or None if the event is not an exam.
    title = event.get("summary", "").strip()
    if not title.upper().startswith(EXAM_PREFIX):
        return None
    subject_id = clean_subject_id(title[len(EXAM_PREFIX):])
    if subject_id == "":
        return None

    start = event.get("start", {})
    if "date" in start:
        # All-day event: {"date": "2026-12-03"}
        exam_date = date.fromisoformat(start["date"])
    elif "dateTime" in start:
        # Timed event: {"dateTime": "2026-12-03T09:00:00-07:00"}
        # We use the date in the event's own time zone.
        exam_date = datetime.fromisoformat(start["dateTime"]).date()
    else:
        return None
    return subject_id, exam_date


def list_events(service, start_day, end_day, calendar_id="primary"):
    # All events from start_day to end_day, reading every page of results.
    time_min = datetime.combine(start_day, time.min, tzinfo=timezone.utc).isoformat()
    time_max = datetime.combine(end_day, time.max, tzinfo=timezone.utc).isoformat()

    events = []
    page_token = None
    while True:
        try:
            response = service.events().list(
                calendarId=calendar_id, timeMin=time_min, timeMax=time_max,
                singleEvents=True, orderBy="startTime", pageToken=page_token,
            ).execute()
        except HttpError as error:
            raise CalendarError("Google Calendar error: " + str(error))
        except OSError as error:
            raise CalendarError("Could not reach Google Calendar: " + str(error))

        events.extend(response.get("items", []))
        page_token = response.get("nextPageToken")
        if page_token is None:
            return events


def read_exam_dates(service, today, days_ahead=60, calendar_id="primary"):
    # Returns {subject_id: exam_date} for exams from today to days_ahead.
    # If a subject has more than one exam, the earliest one is used.
    events = list_events(service, today, today + timedelta(days=days_ahead), calendar_id)
    exam_dates = {}
    for event in events:
        exam = parse_exam_event(event)
        if exam is None:
            continue
        subject_id, exam_date = exam
        if exam_date < today:
            continue
        if subject_id not in exam_dates or exam_date < exam_dates[subject_id]:
            exam_dates[subject_id] = exam_date
    return exam_dates


def apply_exam_dates(student, exam_dates):
    # Put the calendar's exam dates into the student's subjects.
    # Returns the IDs of subjects that had no exam in the calendar
    # (they keep the date they already had).
    not_found = []
    for subject in student.subjects:
        key = clean_subject_id(subject.subject_id)
        if key in exam_dates:
            subject.exam_date = exam_dates[key]
        else:
            not_found.append(subject.subject_id)
    return not_found
