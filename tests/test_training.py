from itertools import product

import numpy as np
import pandas as pd
import pytest
from pgmpy.inference import VariableElimination

from smart_study_planner.bayesian_network.network import STATES
from smart_study_planner.bayesian_network.training import (
    LEARNED_FAMILIES,
    MIN_ROWS_PER_CONFIG,
    build_model,
    coverage_report,
    learn_template_cpds,
)


def make_fixture(seed=0, topic_rows=15_000, subject_rows=3_000):
    """TEST FIXTURE ONLY - tiny synthetic data in the D8 column format.

    Not the project dataset (Kinjal's generator makes that). Parents are uniform;
    each child follows a simple rule 70% of the time, otherwise a random state.
    Rule for FutureMastery: IntensiveStudy raises CurrentMastery by one level.
    """
    rng = np.random.default_rng(seed)
    lmh = STATES["FutureMastery"]

    def uniform(col, n):
        return rng.choice(STATES[col], n)

    def noisy(rule_idx):
        keep = rng.random(len(rule_idx)) < 0.7
        return np.where(keep, np.array(lmh)[rule_idx], rng.choice(lmh, len(rule_idx)))

    topic = pd.DataFrame({c: uniform(c, topic_rows) for c in LEARNED_FAMILIES["FutureMastery"]})
    level = topic["CurrentMastery"].map(lmh.index).to_numpy()
    topic["FutureMastery"] = noisy(np.minimum(2, level + (topic["StudyAction"] == "IntensiveStudy")))

    cols = ["SubjectMastery", "DaysToExam", "SubjectDifficulty", "PlannedWorkload", "CurrentStress", "SleepQuality"]
    subject = pd.DataFrame({c: uniform(c, subject_rows) for c in cols})
    subject["SubjectReadiness"] = noisy(subject["SubjectMastery"].map(lmh.index).to_numpy())
    subject["ExamSuccess"] = noisy(subject["SubjectReadiness"].map(lmh.index).to_numpy())
    subject["PredictedStress"] = noisy(subject["PlannedWorkload"].map(lmh.index).to_numpy())
    return topic, subject


@pytest.fixture(scope="module")
def data():
    return make_fixture()


@pytest.fixture(scope="module")
def learned(data):
    return learn_template_cpds(*data)


def test_four_cpts_learned_and_normalized(learned):
    assert set(learned) == {"FutureMastery", "SubjectReadiness", "ExamSuccess", "PredictedStress"}
    for cpd in learned.values():
        values = cpd.get_values()
        assert np.allclose(values.sum(axis=0), 1.0)
        assert np.all(values > 0)  # smoothing: no zero probabilities


def test_laplace_smoothing_exact_values():
    # Readiness=Low seen 7 times: ExamSuccess Low x5, Medium x2, High x0.
    # Add-one: (5+1, 2+1, 0+1) / (7+3) = 0.6, 0.3, 0.1.
    # Readiness=Medium/High never seen -> uniform 1/3.
    topic, _ = make_fixture(topic_rows=300)
    subject = pd.DataFrame({
        "SubjectReadiness": ["Low"] * 7,
        "ExamSuccess": ["Low"] * 5 + ["Medium"] * 2,
        "SubjectMastery": "Low", "DaysToExam": "Soon", "SubjectDifficulty": "Easy",
        "PlannedWorkload": "Low", "CurrentStress": "Low", "SleepQuality": "Good",
        "PredictedStress": "Low",
    })
    cpd = learn_template_cpds(topic, subject)["ExamSuccess"]
    assert np.allclose(cpd.get_values()[:, 0], [0.6, 0.3, 0.1])
    assert np.allclose(cpd.get_values()[:, 1:], 1 / 3)


def test_learned_effect_has_the_right_direction(learned):
    # The fixture's rule: intensive study raises mastery. Catches column-order bugs.
    cpd = learned["FutureMastery"]
    given = dict(CurrentMastery="Low", TopicDifficulty="Medium",
                 StudyConsistency="Medium", SleepQuality="Average")
    p_intensive = cpd.get_value(FutureMastery="Medium", StudyAction="IntensiveStudy", **given)
    p_rest = cpd.get_value(FutureMastery="Medium", StudyAction="Rest", **given)
    assert p_intensive > p_rest


def test_full_model_valid_and_topic_copies_share_the_template(learned):
    model = build_model(["BN", "VE", "EU"], learned)  # check_model runs inside
    infer = VariableElimination(model)
    parents = dict(TopicDifficulty="Hard", StudyConsistency="High",
                   SleepQuality="Poor", StudyAction="LightReview", CurrentMastery="Medium")
    expected = learned["FutureMastery"].get_value(FutureMastery="High", **parents)
    for t in ["BN", "VE", "EU"]:
        evidence = {(f"{k}_{t}" if k in ("TopicDifficulty", "CurrentMastery") else k): v
                    for k, v in parents.items()}
        post = infer.query([f"FutureMastery_{t}"], evidence=evidence, show_progress=False)
        assert np.isclose(post.get_value(**{f"FutureMastery_{t}": "High"}), expected)


def test_coverage_report_lists_every_configuration(data):
    report = coverage_report(*data)
    sizes = report.groupby("cpt").size().to_dict()
    assert sizes == {"FutureMastery": 243, "SubjectReadiness": 27, "ExamSuccess": 3, "PredictedStress": 27}
    assert report["ok"].all()  # fixture is big enough everywhere


def test_coverage_report_flags_thin_configurations(data):
    topic, subject = data
    thin = topic[~((topic["CurrentMastery"] == "High") & (topic["StudyAction"] == "Rest"))]
    report = coverage_report(thin, subject)
    flagged = report[~report["ok"]]
    assert len(flagged) == 27  # 3^3 combinations of the other FutureMastery parents
    assert (flagged["rows"] == 0).all() and (flagged["cpt"] == "FutureMastery").all()
    assert MIN_ROWS_PER_CONFIG == 21


@pytest.mark.parametrize("problem", ["missing_column", "bad_state", "missing_value"])
def test_bad_data_rejected(data, problem):
    topic, subject = data[0].copy(), data[1]
    if problem == "missing_column":
        topic = topic.drop(columns="StudyAction")
    elif problem == "bad_state":
        topic.loc[0, "SleepQuality"] = "Terrible"
    else:
        topic.loc[0, "CurrentMastery"] = None
    with pytest.raises(ValueError):
        learn_template_cpds(topic, subject)
