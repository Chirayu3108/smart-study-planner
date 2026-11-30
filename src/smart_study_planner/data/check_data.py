# Check that the generated data has enough rows to learn every CPT.
#
# Run it with:  uv run python -m smart_study_planner.data.check_data
# It uses Chirayu's coverage_report (training.py) and stops with an error
# if any parent configuration has fewer than 21 rows (design decision D7).

import sys

import pandas as pd

from smart_study_planner.bayesian_network.training import MIN_ROWS_PER_CONFIG, coverage_report
from smart_study_planner.data.generator import OUTPUT_DIR


def load_data(folder=OUTPUT_DIR):
    # Read the two CSV files made by the generator.
    topic_path = folder / "topic_observations.csv"
    subject_path = folder / "subject_observations.csv"
    if not topic_path.exists() or not subject_path.exists():
        raise FileNotFoundError(
            "Data files not found in " + str(folder) + ". "
            "Run: uv run python -m smart_study_planner.data.generator"
        )
    return pd.read_csv(topic_path), pd.read_csv(subject_path)


def summarize(report):
    # For each CPT: number of configurations, fewest rows, most rows,
    # and the configurations that have too few rows.
    summary = {}
    for row in report.to_dict("records"):
        cpt = row["cpt"]
        if cpt not in summary:
            summary[cpt] = {"configurations": 0, "min_rows": row["rows"],
                            "max_rows": row["rows"], "too_few": []}
        info = summary[cpt]
        info["configurations"] += 1
        info["min_rows"] = min(info["min_rows"], row["rows"])
        info["max_rows"] = max(info["max_rows"], row["rows"])
        if not row["ok"]:
            info["too_few"].append(row["configuration"] + " (" + str(row["rows"]) + " rows)")
    return summary


def main():
    topic_df, subject_df = load_data()
    print("Topic rows:   " + str(len(topic_df)))
    print("Subject rows: " + str(len(subject_df)))
    print("Need at least " + str(MIN_ROWS_PER_CONFIG) + " rows per configuration.")
    print()

    summary = summarize(coverage_report(topic_df, subject_df))
    all_ok = True
    for cpt in summary:
        info = summary[cpt]
        print(cpt + ": " + str(info["configurations"]) + " configurations, "
              + "rows per configuration " + str(info["min_rows"]) + " to " + str(info["max_rows"]))
        for problem in info["too_few"]:
            print("  TOO FEW: " + problem)
            all_ok = False

    print()
    if all_ok:
        print("OK: every configuration has enough rows.")
    else:
        print("PROBLEM: some configurations have too few rows. Make more data.")
        sys.exit(1)


if __name__ == "__main__":
    main()
