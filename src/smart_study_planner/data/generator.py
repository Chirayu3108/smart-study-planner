# SYNTHETIC DATA GENERATOR. The data it makes is NOT real student data.
#
# It makes fake "study days" so we can learn the 4 CPTs
# (FutureMastery, SubjectReadiness, ExamSuccess, PredictedStress).
# The same seed always gives the same data.
#
# Run it with:  uv run python -m smart_study_planner.data.generator
# It writes two CSV files into data/processed/ (see design decision D8).

import csv
import math
import random
from pathlib import Path

from smart_study_planner import states
from smart_study_planner.bayesian_network.cpds import _cramming_distribution
from smart_study_planner.bayesian_network.network import STATES

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

SEED = 329
NUMBER_OF_DAYS = 4500  # about 27,000 topic rows, so every CPT column has 30+ rows

# Days until the exam for each DaysToExam state (same bins as states.py).
DAYS_RANGE = {"VerySoon": (0, 3), "Soon": (4, 10), "Later": (11, 20)}

# ---------------------------------------------------------------------
# THE RULES (our assumptions). Change the numbers here if we agree to.
#
# Each outcome gets an "expected level" on the scale Low=0, Medium=1, High=2.
# We start from a base level and add the effects below. Then we pick a
# state at random: the closest state is most likely, nearby states can
# also happen (SPREAD controls how much).
# ---------------------------------------------------------------------

LEVEL = {"Low": 0, "Medium": 1, "High": 2}

# FutureMastery: base = CurrentMastery level, then add:
ACTION_EFFECT = {"IntensiveStudy": 1.0, "LightReview": 0.5, "Rest": 0.0}
CONSISTENCY_EFFECT = {"Low": -0.25, "Medium": 0.0, "High": 0.25}
SLEEP_EFFECT_ON_LEARNING = {"Poor": -0.25, "Average": 0.0, "Good": 0.25}
TOPIC_DIFFICULTY_EFFECT = {"Easy": 0.25, "Medium": 0.0, "Hard": -0.25}

# SubjectReadiness: how much of today's SubjectMastery counts.
# The more days are left, the more of the gap to High the student can still
# close later. So with the exam very soon, today's mastery is all that counts,
# and studying today matters most. With the exam later, it counts half.
#   expected = weight * SubjectMastery level + (1 - weight) * High level
MASTERY_WEIGHT = {"VerySoon": 1.0, "Soon": 0.75, "Later": 0.5}
# then add:
SUBJECT_DIFFICULTY_EFFECT = {"Easy": 0.5, "Medium": 0.0, "Hard": -0.5}

# ExamSuccess: base = SubjectReadiness level (nothing added).

# PredictedStress: base = CurrentStress level, then add:
WORKLOAD_EFFECT = {"Low": -0.5, "Medium": 0.0, "High": 1.0}
SLEEP_EFFECT_ON_STRESS = {"Poor": 0.5, "Average": 0.0, "Good": -0.5}

SPREAD = 0.5
EXAM_SPREAD = 0.6  # exams are a bit less predictable

# CrammingRisk is not learned. We use Chirayu's hand-written table from
# cpds.py so the data and the model agree.

# ---------------------------------------------------------------------

SUBJECT_COLUMNS = [
    "observation_id", "student_id", "subject_id",
    "StudyConsistency", "SleepQuality", "CurrentStress", "AvailableStudyTime",
    "DaysToExam", "SubjectDifficulty", "StudyAction", "PlannedWorkload",
    "SubjectMastery", "SubjectReadiness", "ExamSuccess", "CrammingRisk", "PredictedStress",
]
TOPIC_COLUMNS = [
    "observation_id", "topic_id", "TopicDifficulty", "CurrentMastery", "FutureMastery",
    "StudyConsistency", "SleepQuality", "StudyAction",
]


def noisy_state(rng, expected, spread):
    # Pick Low/Medium/High. States closer to `expected` get a bigger weight.
    weights = []
    for level in [0, 1, 2]:
        distance = level - expected
        weights.append(math.exp(-(distance * distance) / (2 * spread * spread)))
    return rng.choices(["Low", "Medium", "High"], weights=weights)[0]


def future_mastery(rng, current, difficulty, consistency, sleep, action):
    expected = (LEVEL[current] + ACTION_EFFECT[action] + CONSISTENCY_EFFECT[consistency]
                + SLEEP_EFFECT_ON_LEARNING[sleep] + TOPIC_DIFFICULTY_EFFECT[difficulty])
    return noisy_state(rng, expected, SPREAD)


def subject_readiness(rng, mastery, days, difficulty):
    weight = MASTERY_WEIGHT[days]
    expected = (weight * LEVEL[mastery] + (1 - weight) * LEVEL["High"]
                + SUBJECT_DIFFICULTY_EFFECT[difficulty])
    return noisy_state(rng, expected, SPREAD)


def exam_success(rng, readiness):
    return noisy_state(rng, LEVEL[readiness], EXAM_SPREAD)


def predicted_stress(rng, workload, current_stress, sleep):
    expected = (LEVEL[current_stress] + WORKLOAD_EFFECT[workload]
                + SLEEP_EFFECT_ON_STRESS[sleep])
    return noisy_state(rng, expected, SPREAD)


def cramming_risk(rng, days, readiness, consistency):
    probabilities = _cramming_distribution(days, readiness, consistency)
    return rng.choices(STATES["CrammingRisk"], weights=probabilities)[0]


def hours_used(action, hours_left):
    # An action can only use the hours that are still free.
    return min(states.ACTION_HOURS[action], hours_left)


def make_day(rng, day_number):
    # One fake student on one day, with 1-3 subjects.
    # Returns (subject rows, topic rows).
    student_id = "SYN" + str(day_number)

    # Student inputs are picked evenly, like the model's uniform priors.
    consistency = rng.choice(STATES["StudyConsistency"])
    sleep = rng.choice(STATES["SleepQuality"])
    stress = rng.choice(STATES["CurrentStress"])
    hours_left = rng.randint(0, 16) / 2  # 0 to 8 free hours, in half hours

    # Make the subjects, then sort them nearest exam first (D2).
    # Pick the DaysToExam state evenly first (like the model's uniform prior),
    # then a day inside that state. This gives enough VerySoon exams.
    subjects = []
    for number in range(1, rng.randint(1, 3) + 1):
        days_state = rng.choice(STATES["DaysToExam"])
        low, high = DAYS_RANGE[days_state]
        subjects.append({"subject_id": "SUB" + str(number), "days": rng.randint(low, high)})
    subjects.sort(key=get_days)

    subject_rows = []
    topic_rows = []
    for subject in subjects:
        observation_id = student_id + "-" + subject["subject_id"]
        available = states.available_time_state(hours_left)
        action = rng.choice(STATES["StudyAction"])  # random, like an experiment (D4)
        workload = states.planned_workload(action, available)
        days = states.days_to_exam_state(subject["days"])
        subject_difficulty = rng.choice(STATES["SubjectDifficulty"])

        # Topics: each one gets its own FutureMastery.
        topic_masteries = []
        for number in range(1, rng.randint(2, 4) + 1):
            difficulty = rng.choice(STATES["TopicDifficulty"])
            current = rng.choice(STATES["CurrentMastery"])
            future = future_mastery(rng, current, difficulty, consistency, sleep, action)
            topic_masteries.append(future)
            topic_rows.append({
                "observation_id": observation_id, "topic_id": "T" + str(number),
                "TopicDifficulty": difficulty, "CurrentMastery": current,
                "FutureMastery": future, "StudyConsistency": consistency,
                "SleepQuality": sleep, "StudyAction": action,
            })

        mastery = states.aggregate_mastery(topic_masteries)
        readiness = subject_readiness(rng, mastery, days, subject_difficulty)
        subject_rows.append({
            "observation_id": observation_id, "student_id": student_id,
            "subject_id": subject["subject_id"],
            "StudyConsistency": consistency, "SleepQuality": sleep,
            "CurrentStress": stress, "AvailableStudyTime": available,
            "DaysToExam": days, "SubjectDifficulty": subject_difficulty,
            "StudyAction": action, "PlannedWorkload": workload,
            "SubjectMastery": mastery, "SubjectReadiness": readiness,
            "ExamSuccess": exam_success(rng, readiness),
            "CrammingRisk": cramming_risk(rng, days, readiness, consistency),
            "PredictedStress": predicted_stress(rng, workload, stress, sleep),
        })

        # Remaining-hours rule: the next subject gets less time.
        hours_left = states.remaining_hours(hours_left, hours_used(action, hours_left))

    return subject_rows, topic_rows


def get_days(subject):
    return subject["days"]


def generate(seed=SEED, number_of_days=NUMBER_OF_DAYS):
    # Make all the fake days. Returns (subject rows, topic rows).
    rng = random.Random(seed)
    all_subject_rows = []
    all_topic_rows = []
    for day_number in range(1, number_of_days + 1):
        subject_rows, topic_rows = make_day(rng, day_number)
        all_subject_rows.extend(subject_rows)
        all_topic_rows.extend(topic_rows)
    return all_subject_rows, all_topic_rows


def write_csv(rows, columns, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    subject_rows, topic_rows = generate()
    write_csv(subject_rows, SUBJECT_COLUMNS, OUTPUT_DIR / "subject_observations.csv")
    write_csv(topic_rows, TOPIC_COLUMNS, OUTPUT_DIR / "topic_observations.csv")
    print("Synthetic data written to " + str(OUTPUT_DIR))
    print("Subject rows: " + str(len(subject_rows)))
    print("Topic rows:   " + str(len(topic_rows)))


if __name__ == "__main__":
    main()
