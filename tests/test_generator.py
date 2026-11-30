# Tests for the synthetic data generator.

import csv
import random

from smart_study_planner import states
from smart_study_planner.bayesian_network.network import STATES
from smart_study_planner.data import generator

# A small run so the tests are fast.
SMALL = 300


def test_same_seed_gives_same_data():
    assert generator.generate(1, SMALL) == generator.generate(1, SMALL)


def test_different_seed_gives_different_data():
    assert generator.generate(1, SMALL) != generator.generate(2, SMALL)


def test_rows_have_the_right_columns():
    subject_rows, topic_rows = generator.generate(1, SMALL)
    for row in subject_rows:
        assert list(row.keys()) == generator.SUBJECT_COLUMNS
    for row in topic_rows:
        assert list(row.keys()) == generator.TOPIC_COLUMNS


def test_all_values_are_valid_states():
    subject_rows, topic_rows = generator.generate(1, SMALL)
    for row in subject_rows + topic_rows:
        for column in row:
            if column in STATES:
                assert row[column] in STATES[column]


def test_subject_mastery_is_the_aggregate_of_its_topics():
    subject_rows, topic_rows = generator.generate(1, SMALL)
    for subject in subject_rows:
        topic_masteries = []
        for topic in topic_rows:
            if topic["observation_id"] == subject["observation_id"]:
                topic_masteries.append(topic["FutureMastery"])
        assert subject["SubjectMastery"] == states.aggregate_mastery(topic_masteries)


def test_planned_workload_follows_the_table():
    subject_rows, topic_rows = generator.generate(1, SMALL)
    for row in subject_rows:
        expected = states.planned_workload(row["StudyAction"], row["AvailableStudyTime"])
        assert row["PlannedWorkload"] == expected


def test_hours_used_never_more_than_hours_left():
    assert generator.hours_used("IntensiveStudy", 8) == 5
    assert generator.hours_used("IntensiveStudy", 3) == 3
    assert generator.hours_used("LightReview", 0) == 0
    assert generator.hours_used("Rest", 6) == 0


def test_noisy_state_picks_the_closest_state_most_often():
    rng = random.Random(0)
    counts = {"Low": 0, "Medium": 0, "High": 0}
    for i in range(1000):
        counts[generator.noisy_state(rng, 2, 0.5)] += 1
    assert counts["High"] > counts["Medium"] > counts["Low"]


def share_high(rows, column, filter_column, filter_value):
    # Fraction of rows (with filter_column == filter_value) where column is High.
    total = 0
    high = 0
    for row in rows:
        if row[filter_column] == filter_value:
            total += 1
            if row[column] == "High":
                high += 1
    return high / total


def test_rules_point_the_right_way():
    # Sanity check of our assumptions on a bigger run.
    subject_rows, topic_rows = generator.generate(1, 2000)
    assert (share_high(topic_rows, "FutureMastery", "StudyAction", "IntensiveStudy")
            > share_high(topic_rows, "FutureMastery", "StudyAction", "Rest"))
    assert (share_high(subject_rows, "PredictedStress", "PlannedWorkload", "High")
            > share_high(subject_rows, "PredictedStress", "PlannedWorkload", "Low"))
    assert (share_high(subject_rows, "ExamSuccess", "SubjectReadiness", "High")
            > share_high(subject_rows, "ExamSuccess", "SubjectReadiness", "Low"))


def test_write_csv(tmp_path):
    subject_rows, topic_rows = generator.generate(1, 10)
    path = tmp_path / "out" / "subjects.csv"
    generator.write_csv(subject_rows, generator.SUBJECT_COLUMNS, path)
    with open(path) as file:
        lines = list(csv.reader(file))
    assert lines[0] == generator.SUBJECT_COLUMNS
    assert len(lines) == len(subject_rows) + 1
