"""Graph structure of one subject's Bayesian Network.

See docs/network_design.md for the variables and edges, and
docs/design_decisions.md (D2-D5) for why the graph looks like this.
Only nodes and edges are built here; CPDs are attached later.
"""

from pgmpy.models import DiscreteBayesianNetwork


# State Variables
LMH = ["Low", "Medium", "High"]
DIFFICULTY = ["Easy", "Medium", "Hard"]


# States of the 16 conceptual variable types, in the order every CPD uses.
STATES: dict[str, list[str]] = {

    # four type of levels of variables

    # Student level (shared evidence for every subject)
    "StudyConsistency": LMH,
    "SleepQuality": ["Poor", "Average", "Good"],
    "CurrentStress": LMH,
    "AvailableStudyTime": LMH,


    # Subject level
    "DaysToExam": ["VerySoon", "Soon", "Later"],
    "SubjectDifficulty": DIFFICULTY,
    "StudyAction": ["IntensiveStudy", "LightReview", "Rest"],
    "SubjectMastery": LMH,
    "SubjectReadiness": LMH,
    "ExamSuccess": LMH,
    "CrammingRisk": LMH,


    # Topic level (one copy per topic, suffix _<topic_id>)
    "TopicDifficulty": DIFFICULTY,
    "CurrentMastery": LMH,
    "FutureMastery": LMH,


    # Daily planning
    "PlannedWorkload": LMH,
    "PredictedStress": LMH,
}


def build_network(topic_ids: list[str]) -> DiscreteBayesianNetwork:
    """Build the graph (no CPDs) for one subject with the given topics.

    Topic IDs become node suffixes, e.g. "T1" -> "FutureMastery_T1".
    They must be unique, alphanumeric, and there must be at least one.
    """
    if not topic_ids:
        raise ValueError("A subject needs at least one topic.")
    if len(set(topic_ids)) != len(topic_ids):
        raise ValueError(f"Duplicate topic IDs: {topic_ids}")
    for t in topic_ids:
        if not t.isalnum():
            raise ValueError(f"Topic ID {t!r} must be letters/digits only (no '_').")

    edges = [
        # Subject level
        ("SubjectMastery", "SubjectReadiness"),
        ("DaysToExam", "SubjectReadiness"),
        ("SubjectDifficulty", "SubjectReadiness"),
        ("SubjectReadiness", "ExamSuccess"),
        ("DaysToExam", "CrammingRisk"),
        ("SubjectReadiness", "CrammingRisk"),
        ("StudyConsistency", "CrammingRisk"),
        # Stress branch (D5)
        ("StudyAction", "PlannedWorkload"),
        ("AvailableStudyTime", "PlannedWorkload"),
        ("PlannedWorkload", "PredictedStress"),
        ("CurrentStress", "PredictedStress"),
        ("SleepQuality", "PredictedStress"),
    ]

    # Topic level: each topic gets its own FutureMastery with 5 parents.
    future = []
    for t in topic_ids:
        fm = f"FutureMastery_{t}"
        future.append(fm)
        edges += [
            (f"CurrentMastery_{t}", fm),
            (f"TopicDifficulty_{t}", fm),
            ("StudyConsistency", fm),
            ("SleepQuality", fm),
            ("StudyAction", fm),
        ]

    # Aggregation chain (D3): combine topics two parents at a time.
    # Agg_1_k = rounded mean of topics 1..k; the last link is SubjectMastery.
    if len(future) == 1:
        edges.append((future[0], "SubjectMastery"))
    else:
        prev = future[0]
        for k in range(2, len(future) + 1):
            node = "SubjectMastery" if k == len(future) else f"Agg_1_{k}"
            edges += [(prev, node), (future[k - 1], node)]
            prev = node

    return DiscreteBayesianNetwork(edges)
