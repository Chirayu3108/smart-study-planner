# Tests for the data classes, the loader and the evidence builder.

import json
from datetime import date

import pytest

from smart_study_planner.bayesian_network.network import STATES, build_network
from smart_study_planner.data.loader import SAMPLE_STUDENTS_PATH, load_students, read_students
from smart_study_planner.data.preprocessing import subject_evidence

# A fixed "today" so the tests do not depend on the real date.
TODAY = date(2026, 11, 30)


def sample_data():
    # The sample file as plain Python data, so a test can break one value.
    with open(SAMPLE_STUDENTS_PATH) as file:
        return json.load(file)


def first_topic(data):
    return data["students"][0]["subjects"][0]["topics"][0]


def test_sample_file_has_several_subjects_and_topics():
    students = load_students()
    assert len(students) == 2
    for student in students:
        assert len(student.subjects) >= 3
        for subject in student.subjects:
            assert len(subject.topics) >= 2


def test_topic_order_is_kept():
    ai = load_students()[0].subjects[0]
    ids = []
    for topic in ai.topics:
        ids.append(topic.topic_id)
    assert ids == ["BN", "VE", "EU"]


def test_nearest_exam_comes_first():
    student = load_students()[0]
    ids = []
    for subject in student.upcoming_subjects(TODAY):
        ids.append(subject.subject_id)
    assert ids == ["COSC329", "MATH221", "ENGL112"]


def test_sample_exams_stay_ahead_when_the_demo_runs_later():
    much_later = date(2027, 3, 1)
    for old, new in zip(load_students(), load_students(today=much_later)):
        for before, after in zip(old.subjects, new.subjects):
            assert after.days_to_exam(much_later) == before.days_to_exam(TODAY)
    # On or before demo_day nothing moves.
    assert load_students(today=TODAY)[0].subjects[0].exam_date == date(2026, 12, 3)


def test_exam_dates_do_not_move_without_demo_day(tmp_path):
    data = sample_data()
    del data["demo_day"]
    path = tmp_path / "students.json"
    path.write_text(json.dumps(data))
    student = load_students(path, today=date(2027, 3, 1))[0]
    assert student.subjects[0].exam_date == date(2026, 12, 3)


def test_past_exams_are_left_out():
    student = load_students()[0]
    later = date(2026, 12, 10)  # after the COSC329 and MATH221 exams
    upcoming = student.upcoming_subjects(later)
    assert len(upcoming) == 1
    assert upcoming[0].subject_id == "ENGL112"
    with pytest.raises(ValueError):
        subject_evidence(student, student.subjects[0], later)


def test_evidence_matches_network_nodes_and_states():
    # Every evidence key must be a node in Chirayu's network,
    # and every value must be one of that node's states.
    for student in load_students():
        for subject in student.upcoming_subjects(TODAY):
            topic_ids = []
            for topic in subject.topics:
                topic_ids.append(topic.topic_id)
            network = build_network(topic_ids)

            evidence = subject_evidence(student, subject, TODAY)
            for node in evidence:
                assert node in network.nodes()
                variable = node.split("_")[0]
                assert evidence[node] in STATES[variable]


def test_evidence_values_for_student_a():
    student = load_students()[0]
    evidence = subject_evidence(student, student.subjects[0], TODAY)
    assert evidence["StudyConsistency"] == "Low"    # 2 days
    assert evidence["SleepQuality"] == "Average"    # 6.5 hours
    assert evidence["CurrentStress"] == "High"      # rating 7
    assert evidence["AvailableStudyTime"] == "High" # 6 hours
    assert evidence["DaysToExam"] == "VerySoon"     # 3 days
    assert evidence["SubjectDifficulty"] == "Hard"
    assert evidence["TopicDifficulty_VE"] == "Hard"
    assert evidence["CurrentMastery_VE"] == "Low"   # 30 %
    assert evidence["CurrentMastery_EU"] == "Medium" # 60 %


def test_less_free_time_changes_available_time():
    student = load_students()[0]
    subject = student.subjects[1]
    assert subject_evidence(student, subject, TODAY)["AvailableStudyTime"] == "High"
    assert subject_evidence(student, subject, TODAY, free_hours=1)["AvailableStudyTime"] == "Low"


def test_bad_topic_id():
    data = sample_data()
    first_topic(data)["topic_id"] = "Topic_1"
    with pytest.raises(ValueError, match="letters/digits"):
        read_students(data)


def test_bad_mastery_shows_where_the_error_is():
    data = sample_data()
    first_topic(data)["mastery_percent"] = 120
    with pytest.raises(ValueError, match="student 0 > subject 0 > topic 0"):
        read_students(data)


def test_bad_exam_date():
    data = sample_data()
    data["students"][0]["subjects"][0]["exam_date"] = "03/12/2026"
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        read_students(data)


def test_subject_with_no_topics():
    data = sample_data()
    data["students"][0]["subjects"][0]["topics"] = []
    with pytest.raises(ValueError, match="at least one topic"):
        read_students(data)


def test_too_many_topics():
    data = sample_data()
    topics = data["students"][0]["subjects"][0]["topics"]
    for i in range(7 - len(topics)):
        new_topic = dict(topics[0])
        new_topic["topic_id"] = "Extra" + str(i)
        topics.append(new_topic)
    with pytest.raises(ValueError, match="at most 6"):
        read_students(data)


def test_bad_student_values():
    data = sample_data()
    data["students"][0]["stress_rating"] = 0
    with pytest.raises(ValueError, match="Stress"):
        read_students(data)

    data = sample_data()
    data["students"][0]["days_studied_last_7"] = 9
    with pytest.raises(ValueError, match="Days studied"):
        read_students(data)


def test_duplicate_topic_ids():
    data = sample_data()
    topics = data["students"][0]["subjects"][0]["topics"]
    topics[1]["topic_id"] = topics[0]["topic_id"]
    with pytest.raises(ValueError, match="Duplicate topic"):
        read_students(data)


def test_missing_field():
    data = sample_data()
    del data["students"][0]["stress_rating"]
    with pytest.raises(ValueError, match="missing field"):
        read_students(data)


def test_unknown_field():
    data = sample_data()
    data["students"][0]["stres_rating"] = 5  # typo
    with pytest.raises(ValueError, match="unknown field"):
        read_students(data)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        load_students(tmp_path / "nope.json")
