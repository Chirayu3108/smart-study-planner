"""Probabilistic inference with Variable Elimination.

Evidence = what we observed about the student, subject and topics (state names).
Query    = the variables whose posterior distribution we want.
The study action is NOT evidence about the student: it is the decision being
evaluated, so it is passed separately and set on the StudyAction root node
(design_decisions.md D4). Results are plain dicts, so other modules never
need pgmpy objects (D9).
"""

from pathlib import Path

import pandas as pd
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.models import DiscreteBayesianNetwork

from smart_study_planner.bayesian_network.cpds import states_of
from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data.generator import OUTPUT_DIR

# D9: the planner needs at least these for every action.
QUERY_VARIABLES = ["ExamSuccess", "PredictedStress", "SubjectReadiness", "CrammingRisk"]


def load_learned(data_dir: Path = OUTPUT_DIR, alpha: float = 1.0) -> dict[str, TabularCPD]:
    """Read the processed CSVs and learn the 4 template CPTs (do this once)."""
    data_dir = Path(data_dir)
    paths = [data_dir / "topic_observations.csv", data_dir / "subject_observations.csv"]
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(
                f"{path} not found. Create the synthetic data first with:\n"
                "  uv run python -m smart_study_planner.data.generator"
            )
    topic_df, subject_df = (pd.read_csv(p) for p in paths)
    return learn_template_cpds(topic_df, subject_df, alpha)


def check_evidence(model: DiscreteBayesianNetwork, evidence: dict[str, str]) -> None:
    """Raise ValueError for unknown nodes, invalid states, or a StudyAction in the evidence."""
    if "StudyAction" in evidence:
        raise ValueError("StudyAction is the decision, not evidence: pass it as `action`.")
    nodes = set(model.nodes())
    for node, state in evidence.items():
        if node not in nodes:
            raise ValueError(f"Unknown evidence variable {node!r} for this subject's network.")
        if state not in states_of(node):
            raise ValueError(f"{state!r} is not a state of {node} (allowed: {states_of(node)})")


def posteriors(model: DiscreteBayesianNetwork, evidence: dict[str, str], action: str,
               queries: list[str] = QUERY_VARIABLES) -> dict[str, dict[str, float]]:
    """P(query | evidence, StudyAction = action) for each query variable, via Variable Elimination.

    Returns e.g. {"ExamSuccess": {"Low": 0.03, "Medium": 0.26, "High": 0.71}, ...}.
    """
    check_evidence(model, evidence)
    if action not in states_of("StudyAction"):
        raise ValueError(f"Unknown action {action!r} (allowed: {states_of('StudyAction')})")
    observed = set(evidence) & set(queries)
    if observed:
        raise ValueError(f"{sorted(observed)} cannot be both evidence and a query.")

    factors = VariableElimination(model).query(
        queries, evidence={**evidence, "StudyAction": action}, joint=False, show_progress=False
    )
    return {
        var: {state: float(p) for state, p in zip(f.state_names[var], f.values)}
        for var, f in factors.items()
    }
