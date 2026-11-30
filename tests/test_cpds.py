from itertools import product

import numpy as np
import pytest
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination

from smart_study_planner.bayesian_network.cpds import (
    LEARNED,
    hand_cpds,
    states_of,
    variable_type,
)
from smart_study_planner.bayesian_network.network import build_network
from smart_study_planner.states import aggregate_mastery, planned_workload


def _placeholder(model, node):
    """TEST FIXTURE ONLY: uniform stand-in for a learned CPD (real ones come in Step 4)."""
    parents = model.get_parents(node)
    n, cols = len(states_of(node)), int(np.prod([len(states_of(p)) for p in parents]))
    return TabularCPD(
        node, n, np.full((n, cols), 1 / n),
        evidence=parents or None,
        evidence_card=[len(states_of(p)) for p in parents] or None,
        state_names={v: states_of(v) for v in [node, *parents]},
    )


def _full_model(topics):
    model = build_network(topics)
    model.add_cpds(*hand_cpds(model))
    model.add_cpds(*(_placeholder(model, n) for n in model.nodes() if variable_type(n) in LEARNED))
    return model


@pytest.mark.parametrize("n", [1, 2, 3, 5])
def test_hand_cpds_cover_exactly_the_non_learned_nodes(n):
    model = build_network([f"T{i}" for i in range(1, n + 1)])
    covered = {cpd.variable for cpd in hand_cpds(model)}
    expected = {node for node in model.nodes() if variable_type(node) not in LEARNED}
    assert covered == expected


@pytest.mark.parametrize("n", [1, 2, 3, 5])
def test_cpds_normalized_and_match_graph(n):
    model = _full_model([f"T{i}" for i in range(1, n + 1)])
    for cpd in hand_cpds(model):
        columns = cpd.get_values()
        assert np.all(columns >= 0)
        assert np.allclose(columns.sum(axis=0), 1.0)
    assert model.check_model()  # parents, cardinalities and state names agree


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_subject_mastery_matches_shared_aggregation_rule(n):
    topics = [f"T{i}" for i in range(1, n + 1)]
    infer = VariableElimination(_full_model(topics))
    for combo in product(["Low", "Medium", "High"], repeat=n):
        evidence = {f"FutureMastery_{t}": s for t, s in zip(topics, combo)}
        post = infer.query(["SubjectMastery"], evidence=evidence, show_progress=False)
        got = post.state_names["SubjectMastery"][int(np.argmax(post.values))]
        assert got == aggregate_mastery(list(combo)), combo
        assert np.isclose(post.values.max(), 1.0)


def test_planned_workload_matches_shared_table():
    cpd = next(c for c in hand_cpds(build_network(["T1"])) if c.variable == "PlannedWorkload")
    for action, time in product(states_of("StudyAction"), states_of("AvailableStudyTime")):
        expected = planned_workload(action, time)
        value = cpd.get_value(PlannedWorkload=expected, StudyAction=action, AvailableStudyTime=time)
        assert value == 1.0


def test_cramming_risk_is_monotone():
    cpd = next(c for c in hand_cpds(build_network(["T1"])) if c.variable == "CrammingRisk")

    def p_high(days, readiness, consistency):
        return cpd.get_value(
            CrammingRisk="High", DaysToExam=days,
            SubjectReadiness=readiness, StudyConsistency=consistency,
        )

    # Each factor alone, others held fixed: worse value -> higher P(High).
    assert p_high("VerySoon", "Medium", "Medium") > p_high("Soon", "Medium", "Medium") > p_high("Later", "Medium", "Medium")
    assert p_high("Soon", "Low", "Medium") > p_high("Soon", "Medium", "Medium") > p_high("Soon", "High", "Medium")
    assert p_high("Soon", "Medium", "Low") > p_high("Soon", "Medium", "Medium") > p_high("Soon", "Medium", "High")
