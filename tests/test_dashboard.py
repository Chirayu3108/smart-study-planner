from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from smart_study_planner.bayesian_network import inference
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
