# Try the real Google Calendar connection.
#
# Run it with:  uv run python -m smart_study_planner.calendar.check_calendar
# The first time, a browser opens to log in. Then it prints the exams it
# found and matches them to the sample students' subjects.
# It only READS the calendar. It does not create or change any events.

import sys
from datetime import date

from smart_study_planner.calendar.auth import CalendarSetupError, get_calendar_service
from smart_study_planner.calendar.service import CalendarError, apply_exam_dates, read_exam_dates
from smart_study_planner.data.loader import load_students


def main():
    today = date.today()
    try:
        service = get_calendar_service()
        exam_dates = read_exam_dates(service, today)
    except (CalendarSetupError, CalendarError) as error:
        print("PROBLEM: " + str(error))
        sys.exit(1)

    if len(exam_dates) == 0:
        print("Connected, but no events titled 'EXAM: <subject>' in the next 60 days.")
        return

    print("Exams found in the calendar:")
    for subject_id in exam_dates:
        days = (exam_dates[subject_id] - today).days
        print("  " + subject_id + ": " + str(exam_dates[subject_id]) + " (" + str(days) + " days)")

    print()
    for student in load_students():
        not_found = apply_exam_dates(student, exam_dates)
        if len(not_found) == 0:
            print(student.student_id + ": every subject has an exam in the calendar")
        else:
            print(student.student_id + ": no exam in the calendar for " + ", ".join(not_found)
                  + " (keeps the date from the sample file)")


if __name__ == "__main__":
    main()
