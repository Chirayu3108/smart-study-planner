"""Hand-specified CPDs: everything that is NOT learned from data.

- Root evidence variables and StudyAction: uniform (design_decisions.md D4, D7).
- SubjectMastery: deterministic exact rounded mean, via states.aggregate_mastery (D3).
- PlannedWorkload: deterministic, via states.planned_workload (D5).
- CrammingRisk: hand-written monotone table (see _cramming_distribution).

The 4 learned CPDs (FutureMastery, SubjectReadiness, ExamSuccess,
PredictedStress) come from training.py.
"""

from itertools import product

from pgmpy.factors.discrete import TabularCPD
from pgmpy.models import DiscreteBayesianNetwork

from smart_study_planner.bayesian_network.network import STATES
from smart_study_planner.states import aggregate_mastery, planned_workload

LEARNED = {"FutureMastery", "SubjectReadiness", "ExamSuccess", "PredictedStress"}


def variable_type(node: str) -> str:
    """'FutureMastery_T1' -> 'FutureMastery'."""
    return node.split("_")[0]


def states_of(node: str) -> list[str]:
    return STATES[variable_type(node)]


def _table_cpd(node: str, parents: list[str], distribution) -> TabularCPD:
    """Build a CPD from `distribution(*parent_states) -> list of probabilities`.

    Columns follow pgmpy's order: itertools.product over the parents' states,
    with the last parent changing fastest.
    """
    columns = [distribution(*combo) for combo in product(*(states_of(p) for p in parents))]
    values = [list(row) for row in zip(*columns)]  # transpose: one row per state
    return TabularCPD(
        node,
        len(states_of(node)),
        values,
        evidence=parents or None,
        evidence_card=[len(states_of(p)) for p in parents] or None,
        state_names={n: states_of(n) for n in [node, *parents]},
    )


def _deterministic_cpd(node: str, parents: list[str], rule) -> TabularCPD:
    """Probability 1 for the state `rule(*parent_states)` returns, 0 otherwise."""
    states = states_of(node)

    def one_hot(*parent_states):
        result = rule(*parent_states)
        return [1.0 if s == result else 0.0 for s in states]

    return _table_cpd(node, parents, one_hot)


def _uniform_cpd(node: str) -> TabularCPD:
    n = len(states_of(node))
    return _table_cpd(node, [], lambda: [1.0 / n] * n)


def _subject_mastery_cpd(model: DiscreteBayesianNetwork) -> TabularCPD:
    """SubjectMastery = exact rounded mean of all topic FutureMastery nodes (D3)."""
    parents = sorted(model.get_parents("SubjectMastery"))
    return _deterministic_cpd(
        "SubjectMastery", parents, lambda *topic_states: aggregate_mastery(list(topic_states))
    )


# CrammingRisk (Low, Medium, High) by risk score 0-6. The score adds three parts,
# each 0-2: how close the exam is, how unready the student is, and how
# inconsistent their studying is. Higher score -> more mass on High.
# These are assumptions (no cramming data exists), chosen to be monotone.
_CRAMMING_BY_SCORE = [
    [0.80, 0.15, 0.05],
    [0.65, 0.25, 0.10],
    [0.50, 0.35, 0.15],
    [0.30, 0.45, 0.25],
    [0.15, 0.45, 0.40],
    [0.10, 0.30, 0.60],
    [0.05, 0.15, 0.80],
]
_CLOSENESS = {"VerySoon": 2, "Soon": 1, "Later": 0}
_UNREADINESS = {"Low": 2, "Medium": 1, "High": 0}
_INCONSISTENCY = {"Low": 2, "Medium": 1, "High": 0}


def _cramming_distribution(days: str, readiness: str, consistency: str) -> list[float]:
    score = _CLOSENESS[days] + _UNREADINESS[readiness] + _INCONSISTENCY[consistency]
    return _CRAMMING_BY_SCORE[score]


def hand_cpds(model: DiscreteBayesianNetwork) -> list[TabularCPD]:
    """CPDs for every node of `model` whose variable type is not learned."""
    cpds = []
    for node in model.nodes():
        kind = variable_type(node)
        if kind in LEARNED:
            continue
        if kind == "SubjectMastery":
            cpds.append(_subject_mastery_cpd(model))
        elif kind == "PlannedWorkload":
            cpds.append(
                _deterministic_cpd(node, ["StudyAction", "AvailableStudyTime"], planned_workload)
            )
        elif kind == "CrammingRisk":
            cpds.append(
                _table_cpd(
                    node,
                    ["DaysToExam", "SubjectReadiness", "StudyConsistency"],
                    _cramming_distribution,
                )
            )
        else:  # root evidence variables and the StudyAction placeholder
            if model.get_parents(node):
                raise ValueError(f"No hand CPD rule for non-root node {node!r}")
            cpds.append(_uniform_cpd(node))
    return cpds
