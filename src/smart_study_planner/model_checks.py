"""Extra model checks: learned CPT accuracy, topic difficulty, and sensitivity.

Run:  uv run python -m smart_study_planner.model_checks
Writes docs/model_checks.md.

1. Accuracy: the data is simulated, so the true probabilities are known. How
   close are the learned CPTs to them?
2. Topic difficulty: change only the difficulty of the topics. Does the
   chosen action change?
3. Sensitivity: change one utility weight or the smoothing alpha at a time.
   How many decisions change?
"""

from copy import deepcopy
from itertools import product
from unittest.mock import patch

import pandas as pd

from smart_study_planner.bayesian_network.network import STATES
from smart_study_planner.bayesian_network.training import LEARNED_FAMILIES, learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.data.loader import PROJECT_ROOT, load_students
from smart_study_planner.decision import utility
from smart_study_planner.recommendations.engine import ACTION_LABELS
from smart_study_planner.scenarios import ACTIONS, SCENARIO_FILE, TODAY
from smart_study_planner.scheduler.planner import plan_day

COMPARE_FILE = PROJECT_ROOT / "data" / "compare_students.json"
RESULTS_MD = PROJECT_ROOT / "docs" / "model_checks.md"

# The generator's own rule for each learned variable, with its parents in order.
GENERATOR_RULES = {
    "FutureMastery": (generator.future_mastery,
                      ["CurrentMastery", "TopicDifficulty", "StudyConsistency", "SleepQuality", "StudyAction"]),
    "SubjectReadiness": (generator.subject_readiness, ["SubjectMastery", "DaysToExam", "SubjectDifficulty"]),
    "ExamSuccess": (generator.exam_success, ["SubjectReadiness"]),
    "PredictedStress": (generator.predicted_stress, ["PlannedWorkload", "CurrentStress", "SleepQuality"]),
}


class _TrueProbabilities:
    """Stands in for the random generator: returns the probabilities instead of a random pick."""

    @staticmethod
    def choices(states, weights):
        return [{s: w / sum(weights) for s, w in zip(states, weights)}]


def training_data():
    subject_rows, topic_rows = generator.generate()  # seed 329, same as the CSVs
    return pd.DataFrame(topic_rows), pd.DataFrame(subject_rows)


def cpt_errors(learned):
    """{variable: (mean, largest)} absolute error of the learned probabilities."""
    result = {}
    for child, (rule, parents) in GENERATOR_RULES.items():
        errors = []
        for states in product(*[STATES[p] for p in parents]):
            true = rule(_TrueProbabilities, *states)
            given = dict(zip(parents, states))
            errors += [abs(learned[child].get_value(**{child: s}, **given) - p) for s, p in true.items()]
        result[child] = (sum(errors) / len(errors), max(errors))
    return result


def difficulty_sweep(learned):
    """SC1's student with every topic Easy, Medium or Hard; nothing else changes."""
    student = load_students(SCENARIO_FILE)[0]
    result = {}
    for name, rating in [("Easy", 1), ("Medium", 3), ("Hard", 5)]:
        changed = deepcopy(student)
        for topic in changed.subjects[0].topics:
            topic.difficulty_rating = rating
        result[name] = plan_day(changed, TODAY, learned).subject_plans[0].decision
    return result


def decisions(learned):
    """The chosen action of every scenario and comparison student, per subject."""
    return {(student.student_id, plan.subject.subject_id): plan.decision.best_action
            for student in load_students(SCENARIO_FILE) + load_students(COMPARE_FILE)
            for plan in plan_day(student, TODAY, learned).subject_plans}


def sensitivity(topic_df, subject_df):
    """[(change, {decision: new action})] for one changed setting at a time."""
    learned = learn_template_cpds(topic_df, subject_df)
    base = decisions(learned)

    def changed(new):
        return {key: action for key, action in new.items() if action != base[key]}

    settings = []
    for label, name in [("Stress cost", "STRESS_COST"), ("Cramming cost", "CRAMMING_COST")]:
        for text, factor in [("25% lower", 0.75), ("25% higher", 1.25)]:
            settings.append((f"{label} {text}", name, {s: c * factor for s, c in getattr(utility, name).items()}))
    for points in (1, 3):
        settings.append((f"Time cost {points} per hour instead of 2", "TIME_COST_PER_HOUR", points))

    rows = []
    for label, name, value in settings:
        with patch.object(utility, name, value):
            rows.append((label, changed(decisions(learned))))
    for alpha in (0.1, 5):
        smoothed = learn_template_cpds(topic_df, subject_df, alpha)
        rows.append((f"Laplace alpha {alpha} instead of 1", changed(decisions(smoothed))))
    return rows, len(base)


def main():
    topic_df, subject_df = training_data()
    learned = learn_template_cpds(topic_df, subject_df)
    assert set(GENERATOR_RULES) == set(LEARNED_FAMILIES)

    lines = ["# Model checks", "",
             "> **Generated** by `uv run python -m smart_study_planner.model_checks`. Do not edit by hand.",
             "> Synthetic data (seed 329) and fictional students, today = 2026-11-30.", "",
             "## 1. Accuracy of the learned CPTs", "",
             "The data is simulated, so the true probabilities are known. Each error is the difference between"
             " a learned probability and the generator's probability.", "",
             "| CPT | Mean error | Largest error |", "|---|---|---|"]
    lines += [f"| `{name}` | {mean:.3f} | {largest:.3f} |" for name, (mean, largest) in cpt_errors(learned).items()]

    lines += ["", "## 2. Changing only topic difficulty", "",
              "The SC1 student (low mastery, exam in 2 days, 6 free hours). Only the difficulty of the three"
              " topics changes.", "",
              "| Topics | EU Intensive | EU Light | EU Rest | Chosen |", "|---|---|---|---|---|"]
    for name, decision in difficulty_sweep(learned).items():
        values = " | ".join(f"{decision.expected_utility[a]:.1f}" for a in ACTIONS)
        lines.append(f"| {name} | {values} | {ACTION_LABELS[decision.best_action]} |")

    rows, total = sensitivity(topic_df, subject_df)
    lines += ["", "## 3. Sensitivity of the decisions", "",
              f"One setting changes at a time. The table counts how many of the {total} decisions (four scenarios"
              " and four comparison students) then change.", "",
              "| Change | Decisions changed | Which |", "|---|---|---|"]
    for label, changes in rows:
        which = ", ".join(f"{s} {subject}: {ACTION_LABELS[a]}" for (s, subject), a in changes.items())
        lines.append(f"| {label} | {len(changes)} | {which or 'none'} |")

    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote", RESULTS_MD)


if __name__ == "__main__":
    main()
