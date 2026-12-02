from datetime import date

import pandas as pd
import pytest

from smart_study_planner.bayesian_network.inference import QUERY_VARIABLES
from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.data.loader import load_students
from smart_study_planner.data.preprocessing import subject_evidence
from smart_study_planner.decision.utility import (
    ACTIONS_FEWEST_HOURS_FIRST,
    decide_subject,
    expected_utility,
)

TODAY = date(2026, 11, 30)


@pytest.fixture(scope="module")
def learned():
    subject_rows, topic_rows = generator.generate()  # project synthetic data, seed 329
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


def sample(student_index, subject_id):
    student = load_students()[student_index]
    subject = next(s for s in student.subjects if s.subject_id == subject_id)
    return subject_evidence(student, subject, TODAY)


# A case found by sweeping all evidence combinations where IntensiveStudy has the
# highest EU even though AvailableStudyTime is Low (< 2 free hours).
OVERCOMMITTED = dict(
    StudyConsistency="Low", SleepQuality="Poor", CurrentStress="High",
    AvailableStudyTime="Low", DaysToExam="VerySoon", SubjectDifficulty="Easy",
    CurrentMastery_T1="Low", CurrentMastery_T2="Low",
    TopicDifficulty_T1="Medium", TopicDifficulty_T2="Medium",
)


def test_expected_utility_by_hand():
    post = {"ExamSuccess": {"Low": 0.2, "Medium": 0.3, "High": 0.5},
            "PredictedStress": {"Low": 0.5, "Medium": 0.3, "High": 0.2},
            "CrammingRisk": {"Low": 0.4, "Medium": 0.5, "High": 0.1}}
    # success 0.3*60 + 0.5*100 = 68; stress 0.3*30 + 0.2*80 = 25;
    # cramming 0.5*20 + 0.1*50 = 15; time 1h * 2 = 2
    assert expected_utility(post, "LightReview") == pytest.approx(68 - 25 - 15 - 2)
    assert expected_utility(post, "IntensiveStudy") == pytest.approx(68 - 25 - 15 - 10)
    assert expected_utility(post, "Rest") == pytest.approx(68 - 25 - 15)


def test_all_three_actions_evaluated_and_best_is_the_maximum(learned):
    d = decide_subject("MATH221", sample(0, "MATH221"), learned)
    assert set(d.expected_utility) == set(d.posteriors) == {"IntensiveStudy", "LightReview", "Rest"}
    for action_post in d.posteriors.values():
        assert set(action_post) == set(QUERY_VARIABLES)
    assert d.expected_utility[d.best_action] == max(d.expected_utility.values())
    assert d.subject_id == "MATH221" and d.evidence == sample(0, "MATH221")


def test_eu_is_computed_from_the_returned_posteriors(learned):
    d = decide_subject("STAT230", sample(1, "STAT230"), learned)
    for action, post in d.posteriors.items():
        assert d.expected_utility[action] == pytest.approx(expected_utility(post, action))


def test_every_action_can_be_chosen_depending_on_evidence(learned):
    # Not hard-coded: different evidence leads to different decisions.
    chosen = {
        decide_subject("COSC329", sample(0, "COSC329"), learned).best_action,
        decide_subject("ENGL112", sample(0, "ENGL112"), learned).best_action,
        decide_subject("X", OVERCOMMITTED, learned).best_action,
    }
    assert chosen == {"Rest", "LightReview", "IntensiveStudy"}


def test_actions_that_do_not_fit_are_never_chosen(learned):
    assert decide_subject("X", OVERCOMMITTED, learned).best_action == "IntensiveStudy"
    limited = decide_subject("X", OVERCOMMITTED, learned, free_hours=1.5)
    assert limited.best_action != "IntensiveStudy"
    assert set(limited.expected_utility) == {"IntensiveStudy", "LightReview", "Rest"}
    assert decide_subject("X", OVERCOMMITTED, learned, free_hours=0).best_action == "Rest"


def test_ties_go_to_the_action_with_fewer_hours():
    assert ACTIONS_FEWEST_HOURS_FIRST == ["Rest", "LightReview", "IntensiveStudy"]


def test_evidence_without_topics_rejected(learned):
    with pytest.raises(ValueError):
        decide_subject("X", {"SleepQuality": "Good"}, learned)
