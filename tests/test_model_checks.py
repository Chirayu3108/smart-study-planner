import pytest

from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.decision import utility
from smart_study_planner.model_checks import cpt_errors, difficulty_sweep, sensitivity, training_data


@pytest.fixture(scope="module")
def data():
    return training_data()


@pytest.fixture(scope="module")
def learned(data):
    return learn_template_cpds(*data)


def test_learned_cpts_are_close_to_the_true_probabilities(learned):
    errors = cpt_errors(learned)
    assert set(errors) == {"FutureMastery", "SubjectReadiness", "ExamSuccess", "PredictedStress"}
    for mean, largest in errors.values():
        assert mean < 0.03
        assert largest < 0.15


def test_harder_topics_change_the_action(learned):
    chosen = {name: d.best_action for name, d in difficulty_sweep(learned).items()}
    assert chosen == {"Easy": "LightReview", "Medium": "LightReview", "Hard": "IntensiveStudy"}


def test_clear_decisions_do_not_depend_on_the_exact_weights(data):
    before = (dict(utility.STRESS_COST), dict(utility.CRAMMING_COST), utility.TIME_COST_PER_HOUR)
    rows, total = sensitivity(*data)
    assert total == 10 and len(rows) == 8
    for _, changes in rows:
        assert ("SC2", "MATH221") not in changes  # high mastery: always rest
        assert ("C3", "COSC329") not in changes   # advanced student: always rest
    # The real weights are back after the check.
    assert before == (utility.STRESS_COST, utility.CRAMMING_COST, utility.TIME_COST_PER_HOUR)
