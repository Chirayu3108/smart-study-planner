# Tests for the recommendation engine.

from datetime import date

import pandas as pd
import pytest

from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.data.loader import load_students
from smart_study_planner.data.preprocessing import subject_evidence
from smart_study_planner.decision.utility import SubjectDecision, decide_subject
from smart_study_planner.recommendations.engine import explain, format_text


def dist(high):
    # A Low/Medium/High distribution with the given chance of High. TEST FIXTURE ONLY.
    rest = (1 - high) / 2
    return {"Low": rest, "Medium": rest, "High": high}


def make_decision(eu, exam_high, stress_high, best):
    # A hand-made decision with made-up numbers. TEST FIXTURE ONLY, not model output.
    posteriors = {}
    for action in eu:
        posteriors[action] = {
            "ExamSuccess": dist(exam_high[action]),
            "PredictedStress": dist(stress_high[action]),
            "SubjectReadiness": dist(0.4),
            "CrammingRisk": dist(0.2),
        }
    evidence = {"DaysToExam": "Soon", "CurrentStress": "High", "CurrentMastery_T1": "Low"}
    return SubjectDecision("COSC329", evidence, posteriors, eu, best)


EU = {"IntensiveStudy": 30.0, "LightReview": 20.0, "Rest": 10.0}
EXAM = {"IntensiveStudy": 0.46, "LightReview": 0.30, "Rest": 0.21}
STRESS = {"IntensiveStudy": 0.87, "LightReview": 0.40, "Rest": 0.40}


def test_summary_names_the_best_action():
    rec = explain(make_decision(EU, EXAM, STRESS, "IntensiveStudy"), subject_name="AI")
    assert rec.summary.startswith("AI: Intensive study (5 hours) is the best choice")
    assert "next best Light review (1 hour) 20.0" in rec.summary
    assert rec.hours == 5
    assert rec.close_call is False


def test_reasons_use_the_model_numbers():
    rec = explain(make_decision(EU, EXAM, STRESS, "IntensiveStudy"))
    text = " ".join(rec.reasons)
    assert "Compared with Rest day" in text
    assert "a higher chance of a high exam result (46% instead of 21%)" in text
    assert "a higher chance of high stress (87% instead of 40%)" in text
    assert "chance of high readiness 40%" in text
    assert "Based on: Exam Soon, Stress High." in text


def test_same_percent_says_same():
    eu = {"IntensiveStudy": 5.0, "LightReview": 20.0, "Rest": 10.0}
    rec = explain(make_decision(eu, EXAM, STRESS, "LightReview"))
    assert "the same chance of high stress (40%)" in " ".join(rec.reasons)


def test_close_call():
    eu = {"IntensiveStudy": 3.0, "LightReview": 40.5, "Rest": 39.3}
    rec = explain(make_decision(eu, EXAM, STRESS, "LightReview"))
    assert rec.close_call is True
    assert "close call: Rest day is only 1.2 points behind" in rec.reasons[0]


def test_table_is_sorted_best_first():
    rec = explain(make_decision(EU, EXAM, STRESS, "IntensiveStudy"))
    order = []
    for row in rec.table:
        order.append(row["action"])
    assert order == ["IntensiveStudy", "LightReview", "Rest"]


def test_actions_that_do_not_fit():
    # Intensive has the highest EU but only 3 hours are free.
    rec = explain(make_decision(EU, EXAM, STRESS, "LightReview"), free_hours=3)
    assert rec.best_action == "LightReview"
    assert "Intensive study (5 hours) does not fit in the 3 free hours" in " ".join(rec.reasons)
    for row in rec.table:
        if row["action"] == "IntensiveStudy":
            assert row["fits"] is False


def test_wrong_best_action_is_rejected():
    with pytest.raises(ValueError, match="not the highest"):
        explain(make_decision(EU, EXAM, STRESS, "Rest"))


def test_missing_posterior_is_rejected():
    decision = make_decision(EU, EXAM, STRESS, "IntensiveStudy")
    del decision.posteriors["Rest"]["CrammingRisk"]
    with pytest.raises(ValueError, match="missing CrammingRisk"):
        explain(decision)


def test_format_text_shows_all_actions():
    text = format_text(explain(make_decision(EU, EXAM, STRESS, "IntensiveStudy")))
    assert "* Intensive study (5 hours)" in text
    assert "Light review (1 hour)" in text
    assert "Rest day" in text


def test_works_with_the_real_model():
    # Learn from the generated data in memory, then explain a real decision.
    subject_rows, topic_rows = generator.generate()
    learned = learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))
    student = load_students()[1]
    subject = student.subjects[1]  # STAT230
    today = date(2026, 11, 30)
    evidence = subject_evidence(student, subject, today, 3)
    decision = decide_subject(subject.subject_id, evidence, learned=learned, free_hours=3)

    rec = explain(decision, free_hours=3, subject_name=subject.name)
    assert rec.best_action == decision.best_action
    assert rec.summary.startswith("Probability: ")
    assert "Intensive study (5 hours) does not fit" in " ".join(rec.reasons)
