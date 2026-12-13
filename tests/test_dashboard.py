from datetime import date
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from fake_calendar import FakeCalendar
from smart_study_planner.bayesian_network import inference
from smart_study_planner.calendar import auth
from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.scheduler import planner

APP = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")


@pytest.fixture(scope="module")
def learned():
    subject_rows, topic_rows = generator.generate()  # seed 329, same data as the CSVs
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


@pytest.fixture
def app(learned, monkeypatch):
    # The dashboard reads data/processed/; tests use the same data from memory instead.
    monkeypatch.setattr(inference, "load_learned", lambda: learned)
    # Pretend today is 30 Nov 2026, so the sample exams are still ahead.
    monkeypatch.setattr(planner, "todays_date", lambda: date(2026, 11, 30))
    st.cache_resource.clear()
    return AppTest.from_file(APP, default_timeout=60).run()


def find_text(at, words):
    # True if any markdown on the page contains these words.
    for item in at.markdown:
        if words in item.value:
            return True
    return False


def test_dashboard_has_welcome_plan_and_statistics_tabs(app):
    assert not app.exception
    labels = [tab.label for tab in app.tabs]
    assert labels[0] == "Welcome" and "Plan your study" in labels and "Statistics" in labels
    assert find_text(app, "Smart Study Planner")


def test_dashboard_runs_and_plans_every_subject(app):
    assert not app.exception
    assert app.title[0].value.startswith("Study plan for Sample Student A")
    assert len(app.subheader) == 3  # S1 has three upcoming subjects


def test_changing_free_hours_changes_the_plan(app):
    app.slider[3].set_value(0.0).run()  # "Free hours today"
    assert not app.exception
    assert find_text(app, "0 study sessions")  # nothing fits: every subject rests


def test_missing_data_shows_how_to_create_it(monkeypatch):
    def missing():
        raise FileNotFoundError("no data")
    monkeypatch.setattr(inference, "load_learned", missing)
    st.cache_resource.clear()  # earlier tests cached the loaded data
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert "generator" in at.error[0].value


# --- Topic sliders and Google Calendar (the calendar is the fake one)

def find_button(at, label):
    for button in at.button:
        if button.label == label:
            return button
    raise AssertionError("no button " + label)


def chosen_actions(at):
    # The "Best choice" line of every subject, in order.
    lines = []
    for item in at.markdown:
        if "Best choice" in item.value:
            lines.append(item.value)
    return lines


def test_changing_topic_mastery_changes_the_plan(app):
    before = chosen_actions(app)
    # Every ENGL112 topic down to 20% mastery: it should no longer be a rest day.
    for slider in app.slider:
        if slider.key is not None and slider.key.startswith("mastery_S1_ENGL112"):
            slider.set_value(20)
    app.run()
    assert not app.exception
    assert chosen_actions(app) != before


def test_exam_dates_come_from_the_calendar(app, monkeypatch):
    calendar = FakeCalendar([{"id": "e1", "summary": "EXAM: ENGL112", "start": {"date": "2026-12-01"}}])
    monkeypatch.setattr(auth, "get_calendar_service", lambda: calendar)
    app.checkbox[0].check().run()
    assert not app.exception
    # ENGL112's exam is now tomorrow, so it is decided first.
    assert app.subheader[0].value.endswith("(ENGL112)")


def test_preview_then_add_sessions_without_duplicates(app, monkeypatch):
    calendar = FakeCalendar([])
    monkeypatch.setattr(auth, "get_calendar_service", lambda: calendar)

    find_button(app, "Preview changes").click().run()
    assert not app.exception
    assert len(calendar.items) == 0  # a preview changes nothing

    find_button(app, "Add sessions to my calendar").click().run()
    added = len(calendar.items)
    assert added > 0

    find_button(app, "Add sessions to my calendar").click().run()
    assert len(calendar.items) == added  # no duplicates


# --- Compare page

def test_compare_page_shows_different_actions(app):
    app.radio[0].set_value("Compare students").run()
    assert not app.exception
    table = app.dataframe[-1].value  # the compare table is the last one on the page
    chosen = {}
    for name, action in zip(table["Student"], table["Chosen action"]):
        chosen[name] = action
    # The text under "What this shows" describes these choices, so check they still hold.
    assert chosen["Struggling student"].startswith("Intensive study")
    assert chosen["Steady student"].startswith("Light review")
    assert chosen["Advanced student"].startswith("Rest")
    assert chosen["Overwhelmed student"].startswith("Rest")


# --- Dates

def test_dates_before_today_cannot_be_picked(app):
    plan_for = app.date_input[0]
    assert plan_for.label == "Plan for"
    assert plan_for.value == date(2026, 11, 30)
    assert plan_for.min == date(2026, 11, 30)
    for picker in app.date_input[1:]:
        assert picker.label == "Exam date"
        assert picker.min == date(2026, 11, 30)  # not before the planned day


def test_demo_still_has_exams_months_later(app, monkeypatch):
    monkeypatch.setattr(planner, "todays_date", lambda: date(2027, 3, 1))
    later = AppTest.from_file(APP, default_timeout=60).run()
    assert not later.exception
    assert find_text(later, "Exam in 3 days")


def test_subject_with_passed_exam_is_shown_not_hidden(app):
    # S2's COSC329 exam is on 2 Dec. Plan for 3 Dec: COSC329 is not planned, but the page says so.
    app.selectbox[0].set_value("S2").run()
    app.date_input[0].set_value(date(2026, 12, 3)).run()
    assert not app.exception
    planned = [h.value for h in app.subheader]
    assert not any("COSC329" in title for title in planned)
    assert "COSC329" in app.info[0].value
    assert "COSC329 (exam passed)" in [tab.label for tab in app.tabs]

    # Giving it a new exam date brings it back.
    for picker in app.date_input:
        if picker.key is not None and picker.key.startswith("exam_S2_COSC329"):
            picker.set_value(date(2026, 12, 10))
    app.run()
    assert any("COSC329" in h.value for h in app.subheader)


def test_compare_page_can_pick_students(app):
    app.radio[0].set_value("Compare students").run()
    app.multiselect[0].set_value(["Struggling student", "Advanced student"]).run()
    assert not app.exception
    assert list(app.dataframe[-1].value["Student"]) == ["Struggling student", "Advanced student"]


def test_statistics_for_this_student(app):
    assert not app.exception
    labels = [metric.label for metric in app.metric]
    assert labels == ["Study hours today", "Chance of a high exam result", "Chance of high stress",
                      "Chance of cramming"]
    # Changing the student in "Plan your study" changes the statistics too.
    app.selectbox[0].set_value("S2").run()
    assert find_text(app, "Statistics for **Sample Student B**")
