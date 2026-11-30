"""Learn the 4 data-driven CPTs with Laplace smoothing, and assemble the full model.

Learned (design_decisions.md D7): FutureMastery, SubjectReadiness, ExamSuccess,
PredictedStress. Each is learned ONCE as a template with generic names
(e.g. "FutureMastery" with parent "CurrentMastery") and then copied onto every
instance in a subject's network (e.g. "FutureMastery_BN" with parent
"CurrentMastery_BN"). This is parameter sharing: all topics use the same table.

Data (D8): FutureMastery is learned from topic_observations.csv, the other three
from subject_observations.csv. Column names are the variable names and values
are state names.
"""

from itertools import product

import pandas as pd
from pgmpy.factors.discrete import TabularCPD
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.parameter_estimator import DiscreteBayesianEstimator

from smart_study_planner.bayesian_network.cpds import hand_cpds, variable_type
from smart_study_planner.bayesian_network.network import STATES, build_network

# Child -> parents of every learned CPT. (pgmpy sorts the parents alphabetically
# inside the learned CPD, so code reads the order from cpd.variables, not from here.)
LEARNED_FAMILIES: dict[str, list[str]] = {
    "FutureMastery": ["CurrentMastery", "TopicDifficulty", "StudyConsistency", "SleepQuality", "StudyAction"],
    "SubjectReadiness": ["SubjectMastery", "DaysToExam", "SubjectDifficulty"],
    "ExamSuccess": ["SubjectReadiness"],
    "PredictedStress": ["PlannedWorkload", "CurrentStress", "SleepQuality"],
}
SOURCE = {"FutureMastery": "topic", "SubjectReadiness": "subject",
          "ExamSuccess": "subject", "PredictedStress": "subject"}

# D7: "more than 10 data points per parameter", 2 free parameters per
# configuration -> more than 20 rows per parent configuration.
MIN_ROWS_PER_CONFIG = 21


def _family_data(child: str, topic_df: pd.DataFrame, subject_df: pd.DataFrame) -> pd.DataFrame:
    """The columns needed for one CPT, checked: present, no missing values, valid states."""
    df = topic_df if SOURCE[child] == "topic" else subject_df
    columns = [child, *LEARNED_FAMILIES[child]]
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{SOURCE[child]} data is missing columns {missing} needed for {child}")
    data = df[columns]
    if data.isna().any().any():
        raise ValueError(f"{SOURCE[child]} data has missing values in {columns}")
    for c in columns:
        bad = set(data[c]) - set(STATES[c])
        if bad:
            raise ValueError(f"Column {c} has invalid states {sorted(bad)}; allowed {STATES[c]}")
    return data


def learn_template_cpds(topic_df: pd.DataFrame, subject_df: pd.DataFrame,
                        alpha: float = 1.0) -> dict[str, TabularCPD]:
    """Learn the 4 template CPTs with Laplace (add-alpha) smoothing.

    For each parent configuration: P(state) = (count(state) + alpha) / (n + 3*alpha).
    A configuration never seen in the data gets the uniform distribution.
    """
    learned = {}
    for child, parents in LEARNED_FAMILIES.items():
        data = _family_data(child, topic_df, subject_df)
        family = DiscreteBayesianNetwork([(p, child) for p in parents])
        estimator = DiscreteBayesianEstimator(
            state_names={c: STATES[c] for c in [child, *parents]},
            prior_type="dirichlet",
            pseudo_counts=alpha,
        ).fit(family, data)
        # fit() learns every node of the small family network; keep only the child.
        learned[child] = next(c for c in estimator.parameters_ if c.variable == child)
    return learned


def _instantiate(template: TabularCPD, model: DiscreteBayesianNetwork, node: str) -> TabularCPD:
    """Copy a template CPD onto `node`, renaming topic parents (e.g. CurrentMastery -> CurrentMastery_BN)."""
    suffix = node[len(template.variable):]  # "" for subject nodes, "_BN" for topic nodes
    actual_parents = set(model.get_parents(node))

    def rename(name):
        return name + suffix if name + suffix in actual_parents else name

    generic_parents = template.variables[1:]
    parents = [rename(p) for p in generic_parents]
    return TabularCPD(
        node,
        template.variable_card,
        template.get_values(),
        evidence=parents,
        evidence_card=[len(STATES[p]) for p in generic_parents],
        state_names={node: STATES[template.variable],
                     **{rename(p): STATES[p] for p in generic_parents}},
    )


def build_model(topic_ids: list[str], learned: dict[str, TabularCPD]) -> DiscreteBayesianNetwork:
    """Full, validated network for one subject: graph + hand CPDs + learned CPDs."""
    model = build_network(topic_ids)
    model.add_cpds(*hand_cpds(model))
    model.add_cpds(*(
        _instantiate(learned[variable_type(n)], model, n)
        for n in model.nodes() if variable_type(n) in learned
    ))
    model.check_model()  # raises if any CPD is missing, unnormalized or mismatched
    return model


def coverage_report(topic_df: pd.DataFrame, subject_df: pd.DataFrame) -> pd.DataFrame:
    """Row count for EVERY parent configuration of every learned CPT (zeros included).

    Columns: cpt, configuration, rows, ok (rows >= MIN_ROWS_PER_CONFIG).
    This is the evidence for the 'more than 10 data points per parameter' rule.
    """
    records = []
    for child, parents in LEARNED_FAMILIES.items():
        data = _family_data(child, topic_df, subject_df)
        counts = data.groupby(parents).size()
        for combo in product(*(STATES[p] for p in parents)):
            n = int(counts.get(combo if len(parents) > 1 else combo[0], 0))
            records.append({
                "cpt": child,
                "configuration": ", ".join(f"{p}={s}" for p, s in zip(parents, combo)),
                "rows": n,
                "ok": n >= MIN_ROWS_PER_CONFIG,
            })
    return pd.DataFrame(records)
