# Make today's study plan for one student.
#
# Subjects are decided one at a time, nearest exam first (D2). Each subject
# gets the hours still free after the earlier subjects, and the model picks
# its action (decide_subject, Chirayu's code). Study actions become timed
# sessions, one after another with a short break.
#
# Run it with:  uv run python -m smart_study_planner.scheduler.planner
# Add --calendar to use the exam dates from Google Calendar.

import sys
from datetime import date, datetime, time, timedelta

from smart_study_planner.data.loader import load_students
from smart_study_planner.data.preprocessing import subject_evidence
from smart_study_planner.decision.utility import decide_subject
from smart_study_planner.recommendations.engine import explain, format_text
from smart_study_planner.states import ACTION_HOURS, remaining_hours

# When the first session starts, and the break between sessions.
# If the sessions would end after LATEST_END, we start earlier instead,
# so nobody studies past 11 pm. Change these if we agree on other times.
START_TIME = time(18, 0)  # 6:00 pm
LATEST_END = time(23, 0)  # 11:00 pm
BREAK_MINUTES = 15


class StudySession:
    def __init__(self, subject_id, subject_name, action, start, end):
        self.subject_id = subject_id
        self.subject_name = subject_name
        self.action = action
        self.start = start  # datetime with the local time zone
        self.end = end
        self.hours = ACTION_HOURS[action]


class SubjectPlan:
    # What was decided for one subject today.
    def __init__(self, subject, free_hours_before, decision, recommendation, session):
        self.subject = subject
        self.free_hours_before = free_hours_before  # hours still free when decided
        self.decision = decision
        self.recommendation = recommendation
        self.session = session  # None for a rest day


class DayPlan:
    def __init__(self, student, day, subject_plans):
        self.student = student
        self.day = day
        self.subject_plans = subject_plans

    def sessions(self):
        result = []
        for plan in self.subject_plans:
            if plan.session is not None:
                result.append(plan.session)
        return result

    def total_hours(self):
        total = 0
        for session in self.sessions():
            total += session.hours
        return total


def todays_date():
    # Today's real date. Tests replace this to get a fixed day.
    return date.today()


def plan_day(student, today, learned=None, start_time=START_TIME, break_minutes=BREAK_MINUTES,
             latest_end=LATEST_END):
    # Step 1: decide every subject, nearest exam first.
    hours_left = student.free_hours_today
    subject_plans = []
    for subject in student.upcoming_subjects(today):
        evidence = subject_evidence(student, subject, today, hours_left)
        decision = decide_subject(subject.subject_id, evidence, learned=learned,
                                  free_hours=hours_left)
        recommendation = explain(decision, free_hours=hours_left, subject_name=subject.name)
        subject_plans.append(SubjectPlan(subject, hours_left, decision, recommendation, None))
        hours_left = remaining_hours(hours_left, ACTION_HOURS[decision.best_action])

    # Step 2: give the study sessions times, one after another.
    add_session_times(subject_plans, today, start_time, break_minutes, latest_end)

    day_plan = DayPlan(student, today, subject_plans)

    # Safety check: never plan more hours than the student has free.
    if day_plan.total_hours() > student.free_hours_today:
        raise ValueError("Plan uses " + str(day_plan.total_hours()) + " hours but only "
                         + str(student.free_hours_today) + " are free")
    return day_plan


def add_session_times(subject_plans, today, start_time, break_minutes, latest_end):
    # Total time needed: all study hours, plus a break between sessions.
    study_plans = []
    for plan in subject_plans:
        if ACTION_HOURS[plan.decision.best_action] > 0:
            study_plans.append(plan)
    total = timedelta(0)
    for plan in study_plans:
        total += timedelta(hours=ACTION_HOURS[plan.decision.best_action])
    if len(study_plans) > 1:
        total += timedelta(minutes=break_minutes * (len(study_plans) - 1))

    # .astimezone() adds the computer's time zone, which Google Calendar needs.
    start = datetime.combine(today, start_time).astimezone()
    latest = datetime.combine(today, latest_end).astimezone()
    if start + total > latest:
        start = latest - total  # start earlier so we finish by latest_end

    clock = start
    for plan in study_plans:
        action = plan.decision.best_action
        end = clock + timedelta(hours=ACTION_HOURS[action])
        plan.session = StudySession(plan.subject.subject_id, plan.subject.name, action, clock, end)
        clock = end + timedelta(minutes=break_minutes)


def format_plan(day_plan):
    # The plan as text for the terminal.
    student = day_plan.student
    lines = ["Study plan for " + student.name + " (" + student.student_id + ") on "
             + str(day_plan.day) + ": " + str(day_plan.total_hours()) + " of "
             + str(student.free_hours_today) + " free hours used", ""]

    if len(day_plan.subject_plans) == 0:
        lines.append("No upcoming exams.")

    for plan in day_plan.subject_plans:
        days = plan.subject.days_to_exam(day_plan.day)
        title = plan.subject.subject_id + " (exam in " + str(days) + " days)"
        if plan.session is None:
            lines.append(title + ": no session today")
        else:
            lines.append(title + ": " + plan.session.start.strftime("%H:%M") + " to "
                         + plan.session.end.strftime("%H:%M"))
        lines.append(format_text(plan.recommendation))
        lines.append("")
    return "\n".join(lines)


def main():
    today = todays_date()
    students = load_students(today=today)

    if "--calendar" in sys.argv:
        # Only imported when needed, so the planner works without Google set up.
        from smart_study_planner.calendar.auth import get_calendar_service
        from smart_study_planner.calendar.service import apply_exam_dates, read_exam_dates
        exam_dates = read_exam_dates(get_calendar_service(), today)
        for student in students:
            apply_exam_dates(student, exam_dates)

    for student in students:
        print(format_plan(plan_day(student, today)))


if __name__ == "__main__":
    main()
