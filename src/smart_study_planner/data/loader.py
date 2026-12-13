# Load students, their subjects and topics from a JSON file.
# See data/sample_students.json for the format.
# Errors say where the problem is, e.g. "student 0 > subject 1 > topic 2".

import json
from datetime import date
from pathlib import Path

from smart_study_planner.data.models import Student, Subject, Topic

# Path of the sample file: <project>/data/sample_students.json
PROJECT_ROOT = Path(__file__).resolve().parents[3]
SAMPLE_STUDENTS_PATH = PROJECT_ROOT / "data" / "sample_students.json"

TOPIC_FIELDS = ["topic_id", "name", "difficulty_rating", "mastery_percent"]
SUBJECT_FIELDS = ["subject_id", "name", "difficulty_rating", "exam_date", "topics"]
STUDENT_FIELDS = ["student_id", "name", "days_studied_last_7", "avg_sleep_hours",
                  "stress_rating", "free_hours_today", "subjects"]


def check_fields(record, field_names, where):
    # Every field must be there, and no extra fields (catches typos).
    if not isinstance(record, dict):
        raise ValueError(where + ": expected a JSON object")
    for name in field_names:
        if name not in record:
            raise ValueError(where + ": missing field " + name)
    for name in record:
        if name not in field_names:
            raise ValueError(where + ": unknown field " + name)


def read_topic(record, where):
    check_fields(record, TOPIC_FIELDS, where)
    try:
        return Topic(record["topic_id"], record["name"],
                     record["difficulty_rating"], record["mastery_percent"])
    except ValueError as error:
        raise ValueError(where + ": " + str(error))


def read_subject(record, where):
    check_fields(record, SUBJECT_FIELDS, where)

    try:
        exam_date = date.fromisoformat(record["exam_date"])
    except (TypeError, ValueError):
        raise ValueError(where + ": exam_date must be YYYY-MM-DD")

    topics = []
    for i in range(len(record["topics"])):
        topics.append(read_topic(record["topics"][i], where + " > topic " + str(i)))

    try:
        return Subject(record["subject_id"], record["name"],
                       record["difficulty_rating"], exam_date, topics)
    except ValueError as error:
        raise ValueError(where + ": " + str(error))


def read_student(record, where):
    check_fields(record, STUDENT_FIELDS, where)

    subjects = []
    for i in range(len(record["subjects"])):
        subjects.append(read_subject(record["subjects"][i], where + " > subject " + str(i)))

    try:
        return Student(record["student_id"], record["name"],
                       record["days_studied_last_7"], record["avg_sleep_hours"],
                       record["stress_rating"], record["free_hours_today"], subjects)
    except ValueError as error:
        raise ValueError(where + ": " + str(error))


def read_students(data):
    # data is the JSON already read into Python (a dict).
    if not isinstance(data, dict) or "students" not in data:
        raise ValueError('The file must have a "students" list')

    students = []
    seen_ids = []
    for i in range(len(data["students"])):
        student = read_student(data["students"][i], "student " + str(i))
        if student.student_id in seen_ids:
            raise ValueError("Duplicate student ID " + student.student_id)
        seen_ids.append(student.student_id)
        students.append(student)
    return students


def move_demo_exams(students, demo_day, today):
    # Keep the sample exams the same number of days away as they were on demo_day.
    try:
        days_passed = today - date.fromisoformat(demo_day)
    except (TypeError, ValueError):
        raise ValueError("demo_day must be YYYY-MM-DD")
    if days_passed.days <= 0:
        return
    for student in students:
        for subject in student.subjects:
            subject.exam_date = subject.exam_date + days_passed


def load_students(path=SAMPLE_STUDENTS_PATH, today=None):
    # Load students from a JSON file (the sample file if no path is given).
    # If today is given and the file has a demo_day, its exam dates move
    # forward so they are still ahead. Without today they stay as written.
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError("Student data file not found: " + str(path))

    with open(path, encoding="utf-8") as file:
        try:
            data = json.load(file)
        except json.JSONDecodeError as error:
            raise ValueError(str(path) + " is not valid JSON: " + str(error))

    students = read_students(data)
    if today is not None and "demo_day" in data:
        move_demo_exams(students, data["demo_day"], today)
    return students
