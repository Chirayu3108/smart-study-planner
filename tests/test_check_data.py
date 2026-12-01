# Tests for the data check, and a check that the real generated data
# works with Chirayu's training code.

import pandas as pd
import pytest

from smart_study_planner.bayesian_network.training import (
    build_model,
    coverage_report,
    learn_template_cpds,
)
from smart_study_planner.data import generator
from smart_study_planner.data.check_data import load_data, summarize


@pytest.fixture(scope="module")
def real_data():
    # The full dataset with the real seed (same as running the generator).
    subject_rows, topic_rows = generator.generate()
    return pd.DataFrame(topic_rows), pd.DataFrame(subject_rows)


def test_real_data_has_enough_rows_everywhere(real_data):
    topic_df, subject_df = real_data
    summary = summarize(coverage_report(topic_df, subject_df))
    assert len(summary) == 4
    for cpt in summary:
        assert summary[cpt]["too_few"] == []
        assert summary[cpt]["min_rows"] >= 30  # our safety target (D7)


def test_model_can_be_learned_from_real_data(real_data):
    topic_df, subject_df = real_data
    learned = learn_template_cpds(topic_df, subject_df)
    model = build_model(["BN", "VE", "EU"], learned)  # raises if anything is wrong
    assert len(model.nodes()) == 22  # 13 + 3 per topic (single SubjectMastery node, D3)


def test_summarize_lists_thin_configurations(real_data):
    topic_df, subject_df = real_data
    # Remove every topic row where the student rested, so those
    # FutureMastery configurations have 0 rows.
    no_rest = topic_df[topic_df["StudyAction"] != "Rest"]
    summary = summarize(coverage_report(no_rest, subject_df))
    assert summary["FutureMastery"]["min_rows"] == 0
    assert len(summary["FutureMastery"]["too_few"]) == 81  # 3^4 other parent combinations
    assert summary["ExamSuccess"]["too_few"] == []


def test_missing_files_say_how_to_make_them(tmp_path):
    with pytest.raises(FileNotFoundError, match="data.generator"):
        load_data(tmp_path)
