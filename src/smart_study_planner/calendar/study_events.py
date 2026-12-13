# Put today's study sessions into Google Calendar, without duplicates.
#
# Every event we create gets hidden tags (Google "private extended properties"):
# the student, the day and the subject. On every run we look up that day's
# tagged events and compare them with the new plan:
#   create - a session that is not in the calendar yet
#   update - a session that is there, but at a different time
#   keep   - a session that is already there, exactly the same
#   delete - one of OUR events that is no longer in the plan
# Events without our tags (like "EXAM: ..." events) are never touched.
#
# sync_exam_events does the same for the exam dates: it adds an all-day
# "EXAM: <subject>" event, or moves the one it added before. EXAM events
# that someone made by hand are never changed.
#
# Run it with:  uv run python -m smart_study_planner.calendar.study_events
# That is a DRY RUN: it only prints what it would do. Add --write to really
# change the calendar. Add --student S2 to plan another sample student.

import sys
from datetime import date, datetime, timedelta

from googleapiclient.errors import HttpError

from smart_study_planner.calendar.service import (CalendarError, clean_subject_id, list_events,
                                                  parse_exam_event)

STUDENT_TAG = "smart_study_student"
DAY_TAG = "smart_study_day"
SUBJECT_TAG = "smart_study_subject"
EXAM_TAG = "smart_study_exam"
EXAM_COLOUR = "11"  # Google Calendar's red ("Tomato")


def event_body(day_plan, plan):
    # The Google Calendar event for one study session.
    session = plan.session
    description = "Created by Smart Study Planner."
    if plan.recommendation is not None:
        description = plan.recommendation.summary + "\n\n" + description
    return {
        "summary": "Study " + session.subject_id + ": " + label(session.action),
        "description": description,
        "start": {"dateTime": session.start.isoformat()},
        "end": {"dateTime": session.end.isoformat()},
        "extendedProperties": {"private": {
            STUDENT_TAG: day_plan.student.student_id,
            DAY_TAG: str(day_plan.day),
            SUBJECT_TAG: session.subject_id,
        }},
    }


def label(action):
    if action == "IntensiveStudy":
        return "Intensive study (5 hours)"
    if action == "LightReview":
        return "Light review (1 hour)"
    return action


def same_time(google_time, our_time):
    # Google may send the time back in another time zone, so compare the moment.
    return datetime.fromisoformat(google_time["dateTime"]) == datetime.fromisoformat(our_time["dateTime"])


def find_our_events(service, student_id, day, calendar_id):
    # Our events for this student and day, as {subject_id: event}.
    tags = [STUDENT_TAG + "=" + student_id, DAY_TAG + "=" + str(day)]
    found = {}
    page_token = None
    while True:
        response = call(service.events().list(
            calendarId=calendar_id, privateExtendedProperty=tags,
            singleEvents=True, pageToken=page_token))
        for event in response.get("items", []):
            subject_id = event["extendedProperties"]["private"][SUBJECT_TAG]
            found[subject_id] = event
        page_token = response.get("nextPageToken")
        if page_token is None:
            return found


def call(request):
    # Run one Google request and turn its errors into CalendarError.
    try:
        return request.execute()
    except HttpError as error:
        raise CalendarError("Google Calendar error: " + str(error))
    except OSError as error:
        raise CalendarError("Could not reach Google Calendar: " + str(error))


def sync_study_events(service, day_plan, calendar_id="primary", dry_run=True):
    # Make the calendar match the plan. Returns a list of (what, subject_id).
    existing = find_our_events(service, day_plan.student.student_id, day_plan.day, calendar_id)
    changes = []

    for plan in day_plan.subject_plans:
        if plan.session is None:
            continue
        subject_id = plan.session.subject_id
        body = event_body(day_plan, plan)
        old = existing.pop(subject_id, None)  # take it out: it is handled

        if old is None:
            changes.append(("create", subject_id))
            if not dry_run:
                call(service.events().insert(calendarId=calendar_id, body=body))
        elif (old.get("summary") == body["summary"] and same_time(old["start"], body["start"])
              and same_time(old["end"], body["end"])):
            changes.append(("keep", subject_id))
        else:
            changes.append(("update", subject_id))
            if not dry_run:
                call(service.events().patch(calendarId=calendar_id, eventId=old["id"], body=body))

    # Anything left in `existing` is one of our events that is no longer planned.
    for subject_id in existing:
        changes.append(("delete", subject_id))
        if not dry_run:
            call(service.events().delete(calendarId=calendar_id, eventId=existing[subject_id]["id"]))

    return changes


def exam_body(student, subject):
    # An all-day "EXAM: <subject>" event, tagged so we know we made it.
    return {
        "summary": "EXAM: " + subject.subject_id,
        "description": subject.name + " exam. Added by Smart Study Planner.",
        "start": {"date": str(subject.exam_date)},
        "end": {"date": str(subject.exam_date + timedelta(days=1))},
        "colorId": EXAM_COLOUR,
        "extendedProperties": {"private": {
            STUDENT_TAG: student.student_id,
            EXAM_TAG: subject.subject_id,
        }},
    }


def sync_exam_events(service, student, today, calendar_id="primary", dry_run=True):
    # Put each upcoming exam date into the calendar. Returns a list of (what, subject_id):
    #   exam create - no EXAM event for this subject yet
    #   exam update - we added one before, on a different day (or not red yet): fix it
    #   exam keep   - there is already an EXAM event for this subject on that day
    #   exam other  - someone made an EXAM event on another day: we leave it alone
    events = list_events(service, today, today + timedelta(days=366), calendar_id)
    changes = []
    for subject in student.subjects:
        if subject.exam_date < today:
            continue
        key = clean_subject_id(subject.subject_id)
        same_day = False
        ours = None
        other_day = False
        for event in events:
            exam = parse_exam_event(event)
            if exam is None or exam[0] != key:
                continue
            private = event.get("extendedProperties", {}).get("private", {})
            made_by_us = (private.get(STUDENT_TAG) == student.student_id
                          and private.get(EXAM_TAG) == subject.subject_id)
            if exam[1] == subject.exam_date:
                same_day = True
                # One we added before without the red colour: colour it now.
                if made_by_us and event.get("colorId") != EXAM_COLOUR:
                    ours = event
            elif made_by_us:
                ours = event
            else:
                other_day = True

        body = exam_body(student, subject)
        if ours is not None:
            changes.append(("exam update", subject.subject_id))
            if not dry_run:
                call(service.events().patch(calendarId=calendar_id, eventId=ours["id"], body=body))
        elif same_day:
            changes.append(("exam keep", subject.subject_id))
        elif other_day:
            changes.append(("exam other", subject.subject_id))
        else:
            changes.append(("exam create", subject.subject_id))
            if not dry_run:
                call(service.events().insert(calendarId=calendar_id, body=body))
    return changes


def main():
    # Imported here so the tests above do not need the model or Google.
    from smart_study_planner.calendar.auth import CalendarSetupError, get_calendar_service
    from smart_study_planner.calendar.service import apply_exam_dates, read_exam_dates
    from smart_study_planner.data.loader import load_students
    from smart_study_planner.scheduler.planner import plan_day

    dry_run = "--write" not in sys.argv
    student_id = "S1"
    if "--student" in sys.argv:
        student_id = sys.argv[sys.argv.index("--student") + 1]

    today = date.today()
    student = None
    for s in load_students(today=today):
        if s.student_id == student_id:
            student = s
    if student is None:
        print("No sample student with ID " + student_id)
        sys.exit(1)

    try:
        service = get_calendar_service()
        apply_exam_dates(student, read_exam_dates(service, today))
        day_plan = plan_day(student, today)
        changes = sync_study_events(service, day_plan, dry_run=dry_run)
    except (CalendarSetupError, CalendarError) as error:
        print("PROBLEM: " + str(error))
        sys.exit(1)

    if dry_run:
        print("DRY RUN (nothing changed). Add --write to change the calendar.")
    if len(changes) == 0:
        print("No study sessions today, and none of ours in the calendar.")
    for what, subject_id in changes:
        print("  " + what + ": " + subject_id)


if __name__ == "__main__":
    main()
