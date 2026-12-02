"""Expected utility and the per-subject decision (design_decisions.md D9).

    U(action, outcome) = SUCCESS_VALUE[ExamSuccess] - STRESS_COST[PredictedStress]
                         - CRAMMING_COST[CrammingRisk] - TIME_COST_PER_HOUR * hours(action)

    EU(action) = sum_s P(ExamSuccess=s | e, action) * SUCCESS_VALUE[s]
               - sum_s P(PredictedStress=s | e, action) * STRESS_COST[s]
               - sum_s P(CrammingRisk=s | e, action) * CRAMMING_COST[s]
               - TIME_COST_PER_HOUR * hours(action)

The utility is a sum of one term per variable, and the expectation of a sum is
the sum of expectations, so the three marginals are enough; their joint
distribution is not needed.

The values below were agreed by the team BEFORE running any scenarios and must
not be tuned to make a scenario produce a particular answer. CRAMMING_COST was
added later, after the first results (see D10); it was chosen once, not tuned.
"""

from dataclasses import dataclass
from functools import cache

from pgmpy.factors.discrete import TabularCPD

from smart_study_planner.bayesian_network.inference import load_learned, posteriors
from smart_study_planner.bayesian_network.training import build_model
from smart_study_planner.states import ACTION_HOURS

# --- Utility values (agreed: Chirayu and Kinjal)
SUCCESS_VALUE = {"Low": 0, "Medium": 60, "High": 100}  # grade band <60%, 60-79%, >=80%
STRESS_COST = {"Low": 0, "Medium": 30, "High": 80}     # high stress costs more than a grade band
# Last-minute cramming stress (added later, see D10). A close exam raises the
# risk and studying lowers it, so this is what makes a near exam more urgent.
CRAMMING_COST = {"Low": 0, "Medium": 20, "High": 50}
TIME_COST_PER_HOUR = 2                                  # small cost of giving up free time

# Tie-break: if two actions have exactly the same EU, pick the one with fewer
# hours (no reason to study more for no gain). max() keeps the first maximum.
ACTIONS_FEWEST_HOURS_FIRST = sorted(ACTION_HOURS, key=ACTION_HOURS.get)


@dataclass
class SubjectDecision:
    subject_id: str
    evidence: dict[str, str]                            # what was observed
    posteriors: dict[str, dict[str, dict[str, float]]]  # action -> variable -> state -> P
    expected_utility: dict[str, float]                  # action -> EU
    best_action: str                                    # argmax of expected_utility


def expected_utility(post: dict[str, dict[str, float]], action: str) -> float:
    """EU of one action from its posteriors (ExamSuccess, PredictedStress, CrammingRisk)."""
    success = sum(p * SUCCESS_VALUE[s] for s, p in post["ExamSuccess"].items())
    stress = sum(p * STRESS_COST[s] for s, p in post["PredictedStress"].items())
    cramming = sum(p * CRAMMING_COST[s] for s, p in post["CrammingRisk"].items())
    return success - stress - cramming - TIME_COST_PER_HOUR * ACTION_HOURS[action]


@cache
def _default_learned() -> dict[str, TabularCPD]:
    return load_learned()  # read the CSVs and learn once per program run


def decide_subject(subject_id: str, evidence: dict[str, str],
                   learned: dict[str, TabularCPD] | None = None,
                   free_hours: float | None = None) -> SubjectDecision:
    """Evaluate all three actions for one subject and pick the highest EU.

    `evidence` holds state names, including the current AvailableStudyTime
    (remaining-hours rule, D2) and one TopicDifficulty_<t> / CurrentMastery_<t>
    pair per topic. The topics are read from the evidence keys, in order.
    `learned` defaults to the CPTs learned from data/processed/.

    `free_hours` (hours still free today): if given, best_action is chosen only
    among actions that fit (Rest always fits). EU is still reported for all three.
    Without it the model can recommend a 5-hour session on a day with < 2 free
    hours: if current stress is already High, the extra workload barely raises
    PredictedStress (it cannot go above High), so the stress penalty is small.
    """
    topic_ids = [key.split("_", 1)[1] for key in evidence if key.startswith("CurrentMastery_")]
    if not topic_ids:
        raise ValueError(f"No CurrentMastery_<topic> evidence for subject {subject_id!r}.")
    model = build_model(topic_ids, learned if learned is not None else _default_learned())

    post = {a: posteriors(model, evidence, a) for a in ACTIONS_FEWEST_HOURS_FIRST}
    eu = {a: expected_utility(post[a], a) for a in ACTIONS_FEWEST_HOURS_FIRST}
    feasible = [a for a in ACTIONS_FEWEST_HOURS_FIRST
                if free_hours is None or ACTION_HOURS[a] <= free_hours or a == "Rest"]
    return SubjectDecision(
        subject_id=subject_id,
        evidence=dict(evidence),
        posteriors=post,
        expected_utility=eu,
        best_action=max(feasible, key=eu.__getitem__),
    )
