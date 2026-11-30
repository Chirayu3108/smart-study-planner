import networkx as nx
import pytest

from smart_study_planner.bayesian_network.network import STATES, build_network

# Written out by hand from docs/network_design.md (3 topics), so the test does
# not just repeat the code's own logic.
EXPECTED_EDGES_3_TOPICS = {
    ("SubjectMastery", "SubjectReadiness"),
    ("DaysToExam", "SubjectReadiness"),
    ("SubjectDifficulty", "SubjectReadiness"),
    ("SubjectReadiness", "ExamSuccess"),
    ("DaysToExam", "CrammingRisk"),
    ("SubjectReadiness", "CrammingRisk"),
    ("StudyConsistency", "CrammingRisk"),
    ("StudyAction", "PlannedWorkload"),
    ("AvailableStudyTime", "PlannedWorkload"),
    ("PlannedWorkload", "PredictedStress"),
    ("CurrentStress", "PredictedStress"),
    ("SleepQuality", "PredictedStress"),
    *[
        (parent, f"FutureMastery_{t}")
        for t in ("T1", "T2", "T3")
        for parent in (
            f"CurrentMastery_{t}",
            f"TopicDifficulty_{t}",
            "StudyConsistency",
            "SleepQuality",
            "StudyAction",
        )
    ],
    ("FutureMastery_T1", "Agg_1_2"),
    ("FutureMastery_T2", "Agg_1_2"),
    ("Agg_1_2", "SubjectMastery"),
    ("FutureMastery_T3", "SubjectMastery"),
}


def test_edges_match_design_for_3_topics():
    model = build_network(["T1", "T2", "T3"])
    assert set(model.edges()) == EXPECTED_EDGES_3_TOPICS
    assert len(model.nodes()) == 23


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_is_dag_and_node_count(n):
    model = build_network([f"T{i}" for i in range(1, n + 1)])
    assert nx.is_directed_acyclic_graph(model)
    assert len(model.nodes()) == 13 + 3 * n + max(0, n - 2)


@pytest.mark.parametrize("n", [1, 2, 3, 5])
def test_every_node_maps_to_a_conceptual_variable(n):
    model = build_network([f"T{i}" for i in range(1, n + 1)])
    types = {node.split("_")[0] for node in model.nodes()} - {"Agg"}
    assert types == set(STATES)  # all 16 types present, nothing unknown


def test_aggregation_nodes_have_two_parents():
    model = build_network(["A", "B", "C", "D"])
    for node in ["Agg_1_2", "Agg_1_3", "SubjectMastery"]:
        assert len(model.get_parents(node)) == 2


def test_study_action_is_a_root_decision_node():
    model = build_network(["T1", "T2"])
    assert model.get_parents("StudyAction") == []


@pytest.mark.parametrize("bad", [[], ["T1", "T1"], ["Topic_1"], ["T 1"]])
def test_invalid_topic_ids_rejected(bad):
    with pytest.raises(ValueError):
        build_network(bad)
