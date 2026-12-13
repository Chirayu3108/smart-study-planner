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
from smart_study_planner.data.loader import PROJECT_ROOT, load_students
from smart_study_planner.data.models import Student, Subject, Topic
from smart_study_planner.recommendations.engine import ACTION_LABELS
from smart_study_planner.scheduler.planner import LATEST_END, plan_day, todays_date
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
  /* Welcome page */
  .hero { font-size: 3rem; font-weight: 800; line-height: 1.1; color: #1D2B45; margin-top: .5rem; }
  .tagline { font-size: 1.35rem; color: #5B6475; margin: .4rem 0 1.8rem; }
  .label { font-size: .8rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
           color: #5B6475; margin: 1.6rem 0 .6rem; }
  .card { border: 1px solid #D9DEE7; border-radius: 10px; padding: .9rem 1rem; height: 100%;
          margin-bottom: 1rem; }
  .card .big { font-size: 2rem; font-weight: 800; line-height: 1.1; }
  .card .small { font-size: .95rem; color: #5B6475; margin-top: .3rem; }
</style>""", unsafe_allow_html=True)


@st.cache_resource
def learned_cpts():
    return load_learned()


# The sliders start at the student's own values; changing them re-plans.
def what_if_student(base, today):
    with st.expander("Change the inputs (what if…)"):
        left, right = st.columns(2)
        days = left.slider("Days studied in the last 7", 0, 7, base.days_studied_last_7)
        sleep = left.slider("Average sleep (hours)", 3.0, 10.0, float(base.avg_sleep_hours), 0.5)
        stress = right.slider("Stress today (1 = calm, 10 = very stressed)", 1, 10, base.stress_rating)
        free = right.slider("Free hours today", 0.0, 10.0, float(base.free_hours_today), 0.5)
        subjects = edit_subjects(base, today)
    return Student(base.student_id, base.name, days, sleep, stress, free, subjects)


# Sliders for each subject's exam date and each topic's mastery and difficulty.
# Changing them shows how the concepts change the chosen action.
def edit_subjects(base, today):
    st.markdown("**Subjects and topics**")
    titles = []
    for subject in base.subjects:
        title = subject.subject_id
        if subject.exam_date < today:
            title += " (exam passed)"
        titles.append(title)
    subject_tabs = st.tabs(titles)  # one small tab per subject
    new_subjects = []
    for subject, subject_tab in zip(base.subjects, subject_tabs):
        # The key includes the starting date, so new calendar dates reset the picker.
        key = base.student_id + "_" + subject.subject_id + "_" + str(subject.exam_date)
        passed = subject.exam_date < today
        with subject_tab:
            st.caption(subject.name)
            # The exam cannot be before the day we are planning.
            if passed:
                # The old date cannot be shown (it is too early), so the picker starts empty.
                st.caption("The exam was on " + subject.exam_date.strftime("%-d %B") + ", before the "
                           "planned day, so this subject is not planned. Pick a new date to plan it.")
                exam_date = st.date_input("Exam date", None, min_value=today, key="exam_" + key)
                if exam_date is None:
                    exam_date = subject.exam_date
            else:
                exam_date = st.date_input("Exam date", subject.exam_date, min_value=today,
                                          key="exam_" + key)
            new_topics = []
            for topic in subject.topics:
                st.markdown("*" + topic.name + "*")
                left, right = st.columns(2)
                mastery = left.slider("Mastery (%)", 0, 100, int(topic.mastery_percent), 5,
                                      key="mastery_" + key + "_" + topic.topic_id)
                difficulty = right.slider("Difficulty (1 = easy, 5 = hard)", 1, 5, topic.difficulty_rating,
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
    if not st.checkbox("Use exam dates from Google Calendar",
                       help="Reads events titled 'EXAM: <subject>', for example 'EXAM: COSC329'."):
        return
    if st.button("Read exams again"):
        st.session_state.pop("calendar_exams_" + str(today), None)
    try:
        exam_dates = calendar_exam_dates(today)
    except (CalendarSetupError, CalendarError) as error:
        st.error("Could not read the calendar: " + str(error))
        return
    not_found = apply_exam_dates(student, exam_dates)
    if len(not_found) == 0:
        st.caption("Every subject's exam date comes from the calendar.")
    else:
        st.caption("No exam in the calendar for " + ", ".join(not_found)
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


# --- Compare page: the same course and exam, four different kinds of student.
COMPARE_FILE = PROJECT_ROOT / "data" / "compare_students.json"
COMPARE_DAY = date(2026, 11, 30)


def average_mastery(subject):
    total = 0
    for topic in subject.topics:
        total += topic.mastery_percent
    return round(total / len(subject.topics))


def compare_view(learned):
    st.markdown("Four fictional students take the **same course (COSC329) with the same exam on "
                "8 December**, planned on " + COMPARE_DAY.strftime("%A %-d %B %Y") + ". Only the student "
                "is different, so any change in the plan comes from the Bayesian Network.")

    everyone = load_students(COMPARE_FILE)
    names = [student.name for student in everyone]
    picked = st.multiselect("Students to compare", names, default=names)
    if len(picked) == 0:
        st.info("Pick at least one student.")
        return

    rows = []
    chart_rows = []
    for student in everyone:
        if student.name not in picked:
            continue
        plan = plan_day(student, COMPARE_DAY, learned).subject_plans[0]
        d = plan.decision
        best = d.posteriors[d.best_action]
        session = "none"
        if plan.session is not None:
            session = plan.session.start.strftime("%H:%M") + " to " + plan.session.end.strftime("%H:%M")
        rows.append({
            "Student": student.name,
            "Days studied (last 7)": student.days_studied_last_7,
            "Sleep (h)": student.avg_sleep_hours,
            "Stress (1-10)": student.stress_rating,
            "Average mastery": str(average_mastery(plan.subject)) + "%",
            "Chosen action": ACTION_LABELS[d.best_action],
            "Session": session,
            "High exam result": f"{best['ExamSuccess']['High']:.0%}",
            "High stress": f"{best['PredictedStress']['High']:.0%}",
        })
        for a in ACTIONS:
            chart_rows.append({"Student": student.name, "Action": ACTION_LABELS[a], "key": a,
                               "Expected utility": round(d.expected_utility[a], 1),
                               "Chosen": "yes" if a == d.best_action else "no"})

    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Everyone has 6 free hours today. 'High exam result' and 'High stress' are the chances "
               "with the chosen action.")

    st.markdown("**Expected utility of each action**")
    chart = alt.Chart(pd.DataFrame(chart_rows)).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Expected utility:Q"),
        y=alt.Y("Action:N", sort=[ACTION_LABELS[a] for a in ACTIONS], title=None),
        color=alt.Color("key:N", scale=alt.Scale(domain=ACTIONS, range=[COLOURS[a] for a in ACTIONS]),
                        legend=None),
        opacity=alt.condition(alt.datum["Chosen"] == "yes", alt.value(1), alt.value(0.35)),
        row=alt.Row("Student:N", sort=[r["Student"] for r in rows], title=None),
        tooltip=["Student", "Action", "Expected utility", "Chosen"],
    ).properties(height=80)
    st.altair_chart(chart)
    st.caption("The solid bar is the chosen action (highest expected utility).")

    st.markdown("**What this shows**")
    st.markdown(
        "- **Struggling student** (low mastery, but calm and studying some days): intensive study. "
        "There is the most to gain.\n"
        "- **Steady student** (studies most days, medium mastery): a light review is enough.\n"
        "- **Advanced student** (high mastery): rest. Studying adds stress and time for almost no gain.\n"
        "- **Overwhelmed student** (low mastery, very stressed, poor sleep): rest. The model predicts "
        "high stress whatever they do, so it judges that extra study makes things worse. "
        "This is a close call, and it comes from our synthetic data rules, not from real students.")


# --- Welcome tab

# Short cards: a big word on top, a few small words under it.
def card(big, small, colour="#1D2B45"):
    return ('<div class="card"><div class="big" style="color:' + colour + '">' + big + '</div>'
            + '<div class="small">' + small + '</div></div>')


def welcome_page():
    st.markdown('<div class="hero">Smart Study Planner</div>'
                '<div class="tagline">How should you prepare for each exam <b>today</b>?</div>',
                unsafe_allow_html=True)

    st.markdown('<div class="label">Three choices for each subject</div>', unsafe_allow_html=True)
    one, two, three = st.columns(3)
    one.markdown(card("5 h", "<b>Intensive study</b>", COLOURS["IntensiveStudy"]), unsafe_allow_html=True)
    two.markdown(card("1 h", "<b>Light review</b>", COLOURS["LightReview"]), unsafe_allow_html=True)
    three.markdown(card("0 h", "<b>Rest day</b>", COLOURS["Rest"]), unsafe_allow_html=True)

    st.markdown('<div class="label">How it decides</div>', unsafe_allow_html=True)
    steps = [("1", "Your inputs", "habits, stress, free time, topics, exam dates"),
             ("2", "Bayesian Network", "chance of a good exam, stress and cramming"),
             ("3", "Expected utility", "good exam result vs stress, cramming and time"),
             ("4", "Your plan", "nearest exam first, added to Google Calendar")]
    columns = st.columns(4)
    for column, (number, title, text) in zip(columns, steps):
        column.markdown(card(number, "<b>" + title + "</b><br>" + text, "#257de0"), unsafe_allow_html=True)

    with st.expander("More about the model"):
        st.markdown("One network per subject. Four of its probability tables are learned from "
                    "synthetic data with Laplace smoothing; Variable Elimination answers the queries.")
        st.image(str(FIGURE_PATH), width="stretch")
        st.caption("Utility: exam result Low 0, Medium 60, High 100; stress cost Low 0, Medium 30, "
                   "High 80; cramming cost Low 0, Medium 20, High 50; 2 points per study hour (D10).")

    st.markdown('<div class="label">Get started</div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    left.markdown(card("Plan your study", "today's plan and why"), unsafe_allow_html=True)
    right.markdown(card("Statistics", "charts, and four students compared"), unsafe_allow_html=True)
    st.caption("Fictional students and synthetic data: a demonstration of the method, not advice.")


# --- Plan your study tab

def plan_page(learned):
    # Returns the day plan, so the Statistics tab can use the same student.
    students = {s.student_id: s for s in load_students(today=todays_date())}
    left, middle, right = st.columns([2, 2, 3])
    choice = left.selectbox("Student", list(students), format_func=lambda i: students[i].name)
    # Plans can only be made for today or a later day, never a day that has passed.
    today = middle.date_input("Plan for", todays_date(), min_value=todays_date(),
                              help="The sample exams are 2 to 18 days from today.")
    with right:
        use_calendar_exams(students[choice], today)
    try:
        student = what_if_student(students[choice], today)
    except ValueError as error:
        st.error(str(error))
        return None

    day_plan = plan_day(student, today, learned)
    show_plan(day_plan)
    return day_plan


def show_plan(day_plan):
    student = day_plan.student
    today = day_plan.day
    st.title(f"Study plan for {student.name}")
    st.markdown(f"**{today:%A %-d %B %Y}**")

    # Say which subjects are left out because their exam is before the planned day.
    skipped = []
    for subject in student.subjects:
        if subject.exam_date < today:
            skipped.append(subject.subject_id + " (exam was " + subject.exam_date.strftime("%-d %B") + ")")
    if skipped:
        st.info("Not planned, because the exam is before " + today.strftime("%-d %B") + ": "
                + ", ".join(skipped) + ". Give it a new exam date under 'Change the inputs' to plan it.")

    if not day_plan.subject_plans:
        st.info("No exams after this date. Pick an earlier date.")
        return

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

    # One section per subject, in the order they were decided (nearest exam first)
    st.header("How each subject was decided")
    st.markdown('<p class="muted">Nearest exam first. Each subject gets the hours left after the ones '
                'before it.</p>', unsafe_allow_html=True)

    for n, plan in enumerate(day_plan.subject_plans, start=1):
        d, rec, subject = plan.decision, plan.recommendation, plan.subject
        days = subject.days_to_exam(today)
        st.subheader(f"{n}. {subject.name} ({subject.subject_id})")
        st.markdown(
            f'<p class="num">Exam in {days} day{"s" if days != 1 else ""}, {plan.free_hours_before:g} free '
            f'hours left. Best choice: <mark class="hl"><b>{ACTION_LABELS[d.best_action]}</b></mark>'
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


# --- Statistics tab

def percent(number):
    return f"{number:.0%}"


def student_stats(day_plan):
    if day_plan is None:
        st.info("Fix the inputs in 'Plan your study' first.")
        return
    student = day_plan.student
    st.markdown("Statistics for **" + student.name + "** on " + day_plan.day.strftime("%A %-d %B %Y")
                + ", with the inputs set in *Plan your study*.")
    plans = day_plan.subject_plans
    if len(plans) == 0:
        st.info("No exams after this date, so there is nothing to show.")
        return

    # Averages over the subjects, each with its chosen action.
    exam_total = 0
    stress_total = 0
    cram_total = 0
    for plan in plans:
        best = plan.decision.posteriors[plan.decision.best_action]
        exam_total += best["ExamSuccess"]["High"]
        stress_total += best["PredictedStress"]["High"]
        cram_total += best["CrammingRisk"]["High"]
    one, two, three, four = st.columns(4)
    one.metric("Study hours today", f"{day_plan.total_hours():g} of {student.free_hours_today:g}")
    two.metric("Chance of a high exam result", percent(exam_total / len(plans)),
               help="Average over the subjects, with the chosen action.")
    three.metric("Chance of high stress", percent(stress_total / len(plans)),
                 help="Average over the subjects, with the chosen action.")
    four.metric("Chance of cramming", percent(cram_total / len(plans)),
                help="Average over the subjects, with the chosen action.")

    # One row per subject.
    rows = []
    chance_rows = []
    for plan in plans:
        d = plan.decision
        best = d.posteriors[d.best_action]
        rows.append({
            "Subject": plan.subject.subject_id,
            "Exam in (days)": plan.subject.days_to_exam(day_plan.day),
            "Average mastery": str(average_mastery(plan.subject)) + "%",
            "Chosen action": ACTION_LABELS[d.best_action],
            "High exam result": percent(best["ExamSuccess"]["High"]),
            "High stress": percent(best["PredictedStress"]["High"]),
            "Cramming": percent(best["CrammingRisk"]["High"]),
            "EU Intensive": round(d.expected_utility["IntensiveStudy"], 1),
            "EU Light": round(d.expected_utility["LightReview"], 1),
            "EU Rest": round(d.expected_utility["Rest"], 1),
        })
        for a in ACTIONS:
            chance_rows.append({"Subject": plan.subject.subject_id, "Action": ACTION_LABELS[a], "key": a,
                                "Chance": round(d.posteriors[a]["ExamSuccess"]["High"], 3)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    st.markdown("**Chance of a high exam result with each action**")
    chart = alt.Chart(pd.DataFrame(chance_rows)).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Subject:N", title=None, sort=[r["Subject"] for r in rows], axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("key:N", sort=ACTIONS),
        y=alt.Y("Chance:Q", title="Chance", axis=alt.Axis(format="%")),
        color=alt.Color("key:N", scale=alt.Scale(domain=ACTIONS, range=[COLOURS[a] for a in ACTIONS]),
                        legend=alt.Legend(title=None, orient="top",
                                          labelExpr="{'IntensiveStudy': 'Intensive study', "
                                                    "'LightReview': 'Light review', 'Rest': 'Rest'}"
                                                    "[datum.label]")),
        tooltip=["Subject", "Action", alt.Tooltip("Chance:Q", format=".0%")],
    ).properties(height=260)
    st.altair_chart(chart, width="stretch")
    st.caption("How much each action would raise the chance of a high exam result.")

    st.markdown("**Topic mastery**")
    topic_rows = []
    for plan in plans:
        for topic in plan.subject.topics:
            topic_rows.append({"Topic": plan.subject.subject_id + ": " + topic.name,
                               "Mastery": topic.mastery_percent, "Difficulty": topic.difficulty_rating})
    bars = alt.Chart(pd.DataFrame(topic_rows)).mark_bar(cornerRadiusEnd=3, color="#257de0").encode(
        x=alt.X("Mastery:Q", title="Mastery (%)", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("Topic:N", title=None, sort=None),
        tooltip=["Topic", "Mastery", "Difficulty"],
    )
    # The model's bins: below 50% is Low, 50-74% Medium, 75% and up High.
    edges = alt.Chart(pd.DataFrame({"x": [50, 75]})).mark_rule(color="#5B6475", strokeDash=[4, 3]).encode(
        x="x:Q")
    st.altair_chart((bars + edges).properties(height=28 * len(topic_rows) + 40), width="stretch")
    st.caption("Dashed lines: below 50% counts as Low mastery, 50-74% Medium, 75% and up High.")


def statistics_page(learned, day_plan):
    view = st.radio("Show", ["This student", "Compare students"], horizontal=True)
    if view == "This student":
        student_stats(day_plan)
    else:
        compare_view(learned)


# --- The page

try:
    learned = learned_cpts()
except FileNotFoundError:
    st.error("The training data is missing. Create it once with:\n\n"
             "`uv run python -m smart_study_planner.data.generator`\n\nthen reload this page.")
    st.stop()

welcome_tab, plan_tab, statistics_tab = st.tabs(["Welcome", "Plan your study", "Statistics"])
with welcome_tab:
    welcome_page()
with plan_tab:
    plan_result = plan_page(learned)
with statistics_tab:
    statistics_page(learned, plan_result)
