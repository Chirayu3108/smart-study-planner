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

APP = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")


@pytest.fixture(scope="module")
def learned():
    subject_rows, topic_rows = generator.generate()  # seed 329, same data as the CSVs
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


@pytest.fixture
def app(learned, monkeypatch):
    # The dashboard reads data/processed/; tests use the same data from memory instead.
    monkeypatch.setattr(inference, "load_learned", lambda: learned)
    st.cache_resource.clear()
    return AppTest.from_file(APP, default_timeout=60).run()


def test_dashboard_runs_and_plans_every_subject(app):
    assert not app.exception
    assert app.title[0].value.startswith("Study plan for Sample Student A")
    assert len(app.subheader) == 3  # S1 has three upcoming subjects


def test_changing_free_hours_changes_the_plan(app):
    app.slider[3].set_value(0.0).run()  # "Free hours today"
    assert not app.exception
    assert "0 study sessions" in app.markdown[2].value  # nothing fits: every subject rests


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
    # Every COSC329 topic to 100% mastery (sliders: 4 student ones, then mastery/difficulty pairs).
    for slider in app.slider:
        if slider.key is not None and slider.key.startswith("mastery_S1_COSC329"):
            slider.set_value(100)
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
