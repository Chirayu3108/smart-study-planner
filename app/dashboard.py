"""Smart Study Planner dashboard.

Run:  uv run streamlit run app/dashboard.py
Needs the synthetic data first:  uv run python -m smart_study_planner.data.generator

This file only displays results. All decisions come from plan_day
(scheduler/planner.py), which calls the Bayesian Network and expected utility.
"""

from datetime import date, datetime, timedelta
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from smart_study_planner.bayesian_network.inference import load_learned
from smart_study_planner.bayesian_network.network_plot import FIGURE_PATH
from smart_study_planner.calendar.auth import CalendarSetupError, get_calendar_service
from smart_study_planner.calendar.service import CalendarError, apply_exam_dates, read_exam_dates
from smart_study_planner.calendar.study_events import sync_exam_events, sync_study_events
from smart_study_planner.data.loader import load_students
from smart_study_planner.data.models import Student, Subject, Topic
from smart_study_planner.recommendations.engine import ACTION_LABELS
from smart_study_planner.scheduler.planner import LATEST_END, plan_day
from smart_study_planner.states import ACTION_HOURS

ACTIONS = ["IntensiveStudy", "LightReview", "Rest"]
COLOURS = {"IntensiveStudy": "#257de0", "LightReview": "#f47230", "Rest": "#00b894"}  # same as report figures
SHORT = {"IntensiveStudy": "Intensive study", "LightReview": "Light review", "Rest": "Rest"}

st.set_page_config(page_title="Smart Study Planner", layout="wide")
st.markdown("""
<style>
  .block-container { max-width: 1100px; padding-top: 2rem; }
  p, li { max-width: 72ch; }
  .muted { color: #5B6475; }
  /* The one accent: a highlighter stroke on the chosen action. */
  mark.hl { background: linear-gradient(transparent 52%, #FFE45C 52%, #FFE45C 92%, transparent 92%);
            color: inherit; padding: 0 .15em; }
  .day { position: relative; height: 92px; margin: .25rem 0 2.2rem; border-top: 1px solid #D9DEE7;
         border-bottom: 1px solid #D9DEE7;
         background: repeating-linear-gradient(90deg, transparent 0 calc(100%/var(--hours) - 1px),
                     #E6EAF0 calc(100%/var(--hours) - 1px) calc(100%/var(--hours))); }
  .hour { position: absolute; bottom: -1.5rem; font-size: .8rem; color: #5B6475;
          transform: translateX(-50%); font-variant-numeric: tabular-nums; }
  .session { position: absolute; top: 14px; bottom: 14px; border-radius: 4px; padding: .35rem .55rem;
             color: #fff; font-size: .9rem; line-height: 1.25; overflow: hidden; }
  .session small { display: block; opacity: .9; font-variant-numeric: tabular-nums; }
  .num { font-variant-numeric: tabular-nums; }
</style>""", unsafe_allow_html=True)


@st.cache_resource
def learned_cpts():
    return load_learned()


def what_if_student(base: Student, today) -> Student:
    """The sidebar sliders start at the student's own values; changing them re-plans."""
    st.sidebar.markdown("**What if…** Change an input and the plan updates.")
    days = st.sidebar.slider("Days studied in the last 7", 0, 7, base.days_studied_last_7)
    sleep = st.sidebar.slider("Average sleep (hours)", 3.0, 10.0, float(base.avg_sleep_hours), 0.5)
    stress = st.sidebar.slider("Stress today (1 = calm, 10 = very stressed)", 1, 10, base.stress_rating)
    free = st.sidebar.slider("Free hours today", 0.0, 10.0, float(base.free_hours_today), 0.5)
    return Student(base.student_id, base.name, days, sleep, stress, free, edit_subjects(base, today))


# Sliders for each subject's exam date and each topic's mastery and difficulty.
# Changing them shows how the concepts change the chosen action.
def edit_subjects(base, today):
    st.sidebar.markdown("**Subjects and topics**")
    new_subjects = []
    for subject in base.subjects:
        # The key includes the starting date, so new calendar dates reset the picker.
        key = base.student_id + "_" + subject.subject_id + "_" + str(subject.exam_date)
        with st.sidebar.expander(subject.subject_id + ": " + subject.name):
            exam_date = st.date_input("Exam date", subject.exam_date, key="exam_" + key)
            new_topics = []
            for topic in subject.topics:
                st.markdown("*" + topic.name + "*")
                mastery = st.slider("Mastery (%)", 0, 100, int(topic.mastery_percent), 5,
                                    key="mastery_" + key + "_" + topic.topic_id)
                difficulty = st.slider("Difficulty (1 = easy, 5 = hard)", 1, 5, topic.difficulty_rating,
                                       key="difficulty_" + key + "_" + topic.topic_id)
                new_topics.append(Topic(topic.topic_id, topic.name, difficulty, mastery))
        new_subjects.append(Subject(subject.subject_id, subject.name, subject.difficulty_rating,
                                    exam_date, new_topics))
    return new_subjects


# Read the exam dates from Google Calendar once, and keep them until "Read again".
def calendar_exam_dates(today):
    saved_key = "calendar_exams_" + str(today)
    if saved_key not in st.session_state:
        service = get_calendar_service()  # the first time, a browser opens to log in
        st.session_state[saved_key] = read_exam_dates(service, today)
    return st.session_state[saved_key]


def use_calendar_exams(student, today):
    st.sidebar.markdown("**Google Calendar**")
    if not st.sidebar.checkbox("Use exam dates from Google Calendar",
                               help="Reads events titled 'EXAM: <subject>', for example 'EXAM: COSC329'."):
        return
    if st.sidebar.button("Read again"):
        st.session_state.pop("calendar_exams_" + str(today), None)
    try:
        exam_dates = calendar_exam_dates(today)
    except (CalendarSetupError, CalendarError) as error:
        st.sidebar.error("Could not read the calendar: " + str(error))
        return
    not_found = apply_exam_dates(student, exam_dates)
    if len(not_found) == 0:
        st.sidebar.caption("Every subject's exam date comes from the calendar.")
    else:
        st.sidebar.caption("No exam in the calendar for " + ", ".join(not_found)
                           + ", so the sample date is used.")


# Words shown for each change, for a preview and for a real write.
PREVIEW_WORDS = {"create": "would add", "update": "would move to the new time",
                 "keep": "already in the calendar", "delete": "would remove (no longer planned)",
                 "exam create": "would add the exam date", "exam update": "would update the exam event (new date or colour)",
                 "exam keep": "exam date already in the calendar",
                 "exam other": "calendar has an exam on another day, made by someone else; not changed"}
WRITE_WORDS = {"create": "added", "update": "moved to the new time",
               "keep": "already in the calendar, not added again", "delete": "removed (no longer planned)",
               "exam create": "exam date added", "exam update": "exam event updated (new date or colour)",
               "exam keep": "exam date already in the calendar, not added again",
               "exam other": "calendar has an exam on another day, made by someone else; not changed"}


def calendar_section(day_plan):
    st.header("Add to Google Calendar")
    st.caption("Sessions go on " + day_plan.day.strftime("%A %-d %B %Y") + ", and each exam date is added "
               "as an all-day 'EXAM:' event. Running it again does not make duplicates. Only events made "
               "by this planner are changed, never your own events.")
    if day_plan.day < date.today():
        st.warning("This date is in the past. Pick today or a later date to add real sessions.")
    preview_col, write_col = st.columns(2)
    preview = preview_col.button("Preview changes")
    write = write_col.button("Add sessions to my calendar", type="primary")
    if not preview and not write:
        return
    try:
        service = get_calendar_service()
        changes = sync_study_events(service, day_plan, dry_run=not write)
        changes += sync_exam_events(service, day_plan.student, day_plan.day, dry_run=not write)
    except (CalendarSetupError, CalendarError) as error:
        st.error("Could not reach the calendar: " + str(error))
        return
    if len(changes) == 0:
        st.info("No study sessions or exams to add.")
        return
    words = WRITE_WORDS if write else PREVIEW_WORDS
    if write:
        st.success("Calendar updated.")
    else:
        st.info("Preview only: nothing was changed.")
    for what, subject_id in changes:
        st.markdown("- **" + subject_id + "**: " + words[what])


def timeline(day_plan) -> str:
    sessions = day_plan.sessions()
    end_hour = LATEST_END.hour
    first = min([s.start.hour for s in sessions] + [end_hour - 5])
    hours = end_hour - first
    origin = datetime.combine(day_plan.day, datetime.min.time()).astimezone() + timedelta(hours=first)

    def pos(t):
        return 100 * (t - origin).total_seconds() / (hours * 3600)

    marks = "".join(f'<span class="hour" style="left:{100 * i / hours}%">{first + i}:00</span>'
                    for i in range(hours + 1))
    blocks = "".join(
        f'<div class="session" style="left:{pos(s.start)}%;width:{pos(s.end) - pos(s.start)}%;'
        f'background:{COLOURS[s.action]}" title="{escape(s.subject_name)}: {SHORT[s.action]}">'
        f'<b>{escape(s.subject_id)}</b> {SHORT[s.action]}'
        f'<small>{s.start:%H:%M} to {s.end:%H:%M}</small></div>'
        for s in sessions)
    return f'<div class="day" style="--hours:{hours}" role="img" aria-label="Study sessions today">{marks}{blocks}</div>'


def eu_chart(decision, free_hours):
    rows = [{"Action": ACTION_LABELS[a], "key": a, "Expected utility": round(decision.expected_utility[a], 1),
             "Fits today": "yes" if a == "Rest" or ACTION_HOURS[a] <= free_hours else "no"} for a in ACTIONS]
    df = pd.DataFrame(rows)
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=4, height=22).encode(
        x=alt.X("Expected utility:Q", title="Expected utility"),
        y=alt.Y("Action:N", sort=[ACTION_LABELS[a] for a in ACTIONS], title=None),
        color=alt.Color("key:N", scale=alt.Scale(domain=ACTIONS, range=[COLOURS[a] for a in ACTIONS]),
                        legend=None),
        opacity=alt.condition(alt.datum["Fits today"] == "yes", alt.value(1), alt.value(0.3)),
        tooltip=["Action", "Expected utility", "Fits today"],
    )
    labels = bars.mark_text(align="left", dx=4, color="#1D2B45").encode(text="Expected utility:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#5B6475").encode(x="x:Q")
    return (bars + labels + zero).properties(height=120)


def probability_table(decision, free_hours):
    return pd.DataFrame([{
        "Action": ACTION_LABELS[a],
        "High exam result": f"{decision.posteriors[a]['ExamSuccess']['High']:.0%}",
        "High stress": f"{decision.posteriors[a]['PredictedStress']['High']:.0%}",
        "High readiness": f"{decision.posteriors[a]['SubjectReadiness']['High']:.0%}",
        "Expected utility": f"{decision.expected_utility[a]:.1f}",
        "Fits today": "yes" if a == "Rest" or ACTION_HOURS[a] <= free_hours else "no",
    } for a in ACTIONS])


# --- Sidebar: who and when
try:
    learned = learned_cpts()
except FileNotFoundError:
    st.error("The training data is missing. Create it once with:\n\n"
             "`uv run python -m smart_study_planner.data.generator`\n\nthen reload this page.")
    st.stop()

students = {s.student_id: s for s in load_students()}
choice = st.sidebar.selectbox("Student", list(students), format_func=lambda i: students[i].name)
today = st.sidebar.date_input("Plan for", date(2026, 11, 30),
                              help="Sample exam dates are in December 2026.")
use_calendar_exams(students[choice], today)
try:
    student = what_if_student(students[choice], today)
except ValueError as error:
    st.sidebar.error(str(error))
    st.stop()

day_plan = plan_day(student, today, learned)

# --- Main: the day
st.title(f"Study plan for {student.name}")
st.markdown(f"**{today:%A %-d %B %Y}**")
st.caption("Fictional sample student. The model learned from synthetic data, so treat this as a "
           "demonstration of the method, not advice.")

if not day_plan.subject_plans:
    st.info("No exams after this date. Pick an earlier date in the sidebar.")
    st.stop()

used, free = day_plan.total_hours(), student.free_hours_today
resting = [p.subject.subject_id for p in day_plan.subject_plans if p.session is None]
n_sessions = len(day_plan.sessions())
summary = (f"{n_sessions} study session{'' if n_sessions == 1 else 's'}, "
           f"{used:g} of {free:g} free hours used.")
if resting:
    summary += f" Rest for {', '.join(resting)}."
st.markdown(f'<p class="muted num">{summary}</p>', unsafe_allow_html=True)
if day_plan.sessions():
    st.markdown(timeline(day_plan), unsafe_allow_html=True)
calendar_section(day_plan)

# --- One section per subject, in the order they were decided (nearest exam first)
st.header("How each subject was decided")
st.markdown('<p class="muted">Nearest exam first. Each subject gets the hours left after the ones '
            'before it.</p>', unsafe_allow_html=True)

for n, plan in enumerate(day_plan.subject_plans, start=1):
    d, rec, subject = plan.decision, plan.recommendation, plan.subject
    days = subject.days_to_exam(today)
    st.subheader(f"{n}. {subject.name} ({subject.subject_id})")
    st.markdown(
        f'<p class="num">Exam in {days} day{"s" if days != 1 else ""}, {plan.free_hours_before:g} free hours '
        f'left. Best choice: <mark class="hl"><b>{ACTION_LABELS[d.best_action]}</b></mark>'
        + (" (a close call)" if rec.close_call else "") + "</p>", unsafe_allow_html=True)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.altair_chart(eu_chart(d, plan.free_hours_before), width="stretch")
    with right:
        best = d.posteriors[d.best_action]
        st.markdown(
            f'<p class="num">With this choice:<br>'
            f'Chance of a high exam result: <b>{best["ExamSuccess"]["High"]:.0%}</b><br>'
            f'Chance of high stress: <b>{best["PredictedStress"]["High"]:.0%}</b><br>'
            f'Chance of cramming: <b>{best["CrammingRisk"]["High"]:.0%}</b></p>', unsafe_allow_html=True)
    with st.expander("Why this choice"):
        for reason in rec.reasons:
            st.markdown(f"- {reason}")
        st.dataframe(probability_table(d, plan.free_hours_before), hide_index=True,
                     width="stretch")
        st.caption("Evidence given to the network: "
                   + ", ".join(f"{k} = {v}" for k, v in d.evidence.items()))

# --- The model
st.header("How the model works")
st.markdown(
    "Each subject has its own Bayesian Network. The inputs (blue) are what we know about the student "
    "and the topics. Four probability tables (green) are learned from the synthetic data with Laplace "
    "smoothing. For each of the three actions, Variable Elimination gives the chance of each exam result "
    "and stress level, and expected utility picks the best action that fits in the free time.")
with st.expander("Show the network"):
    st.image(str(FIGURE_PATH), width="stretch")
st.caption("Utility: exam result Low 0, Medium 60, High 100; stress cost Low 0, Medium 30, High 80; "
           "2 points per study hour (design decision D10).")
