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


# SubjectMastery has one parent per topic, so its deterministic table has 3^T
# columns (729 for 6 topics). It needs no data, but inference slows beyond this.
MAX_TOPICS = 6


def build_network(topic_ids: list[str]) -> DiscreteBayesianNetwork:
    """Build the graph (no CPDs) for one subject with the given topics.

    Topic IDs become node suffixes, e.g. "T1" -> "FutureMastery_T1".
    They must be unique, alphanumeric, and there must be 1 to MAX_TOPICS.
    """
    if not 1 <= len(topic_ids) <= MAX_TOPICS:
        raise ValueError(f"A subject needs 1 to {MAX_TOPICS} topics, got {len(topic_ids)}.")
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

    # Topic level: each topic gets its own FutureMastery with 5 parents, and
    # every FutureMastery is a parent of SubjectMastery (exact rounded mean, D3).
    for t in topic_ids:
        fm = f"FutureMastery_{t}"
        edges += [
            (f"CurrentMastery_{t}", fm),
            (f"TopicDifficulty_{t}", fm),
            ("StudyConsistency", fm),
            ("SleepQuality", fm),
            ("StudyAction", fm),
            (fm, "SubjectMastery"),
        ]

    return DiscreteBayesianNetwork(edges)
