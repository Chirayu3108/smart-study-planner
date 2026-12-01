# Classes for a student, their subjects and the topics in each subject.
# We keep the raw numbers (hours, ratings, %) and check them when the
# object is made. The bin functions in states.py raise an error for bad values.

from smart_study_planner import states
from smart_study_planner.bayesian_network.network import MAX_TOPICS


class Topic:
    def __init__(self, topic_id, name, difficulty_rating, mastery_percent):
        # The topic ID is used in node names like "FutureMastery_BN",
        # so it can only have letters and digits.
        if not isinstance(topic_id, str) or not topic_id.isalnum():
            raise ValueError("Topic ID " + repr(topic_id) + " must be letters/digits only")

        states.difficulty_state(difficulty_rating)
        states.mastery_state(mastery_percent)

        self.topic_id = topic_id
        self.name = name
        self.difficulty_rating = difficulty_rating
        self.mastery_percent = mastery_percent

    def difficulty_state(self):
        return states.difficulty_state(self.difficulty_rating)

    def mastery_state(self):
        return states.mastery_state(self.mastery_percent)


class Subject:
    def __init__(self, subject_id, name, difficulty_rating, exam_date, topics):
        if subject_id == "":
            raise ValueError("Subject ID must not be empty")
        if len(topics) == 0:
            raise ValueError("Subject " + subject_id + " needs at least one topic")
        # Same limit as build_network (SubjectMastery has one parent per topic).
        if len(topics) > MAX_TOPICS:
            raise ValueError("Subject " + subject_id + " has " + str(len(topics))
                             + " topics; at most " + str(MAX_TOPICS) + " are allowed")

        # No two topics in a subject can have the same ID.
        seen_ids = []
        for topic in topics:
            if topic.topic_id in seen_ids:
                raise ValueError("Duplicate topic ID " + topic.topic_id + " in " + subject_id)
            seen_ids.append(topic.topic_id)

        states.difficulty_state(difficulty_rating)

        self.subject_id = subject_id
        self.name = name
        self.difficulty_rating = difficulty_rating
        self.exam_date = exam_date
        self.topics = topics  # kept in the same order as the file

    def difficulty_state(self):
        return states.difficulty_state(self.difficulty_rating)

    def days_to_exam(self, today):
        # Negative if the exam has already passed.
        return (self.exam_date - today).days


class Student:
    def __init__(self, student_id, name, days_studied_last_7, avg_sleep_hours,
                 stress_rating, free_hours_today, subjects):
        if student_id == "":
            raise ValueError("Student ID must not be empty")
        if len(subjects) == 0:
            raise ValueError("Student " + student_id + " needs at least one subject")

        seen_ids = []
        for subject in subjects:
            if subject.subject_id in seen_ids:
                raise ValueError("Duplicate subject ID " + subject.subject_id)
            seen_ids.append(subject.subject_id)

        states.study_consistency_state(days_studied_last_7)
        states.sleep_quality_state(avg_sleep_hours)
        states.current_stress_state(stress_rating)
        states.available_time_state(free_hours_today)

        self.student_id = student_id
        self.name = name
        self.days_studied_last_7 = days_studied_last_7
        self.avg_sleep_hours = avg_sleep_hours
        self.stress_rating = stress_rating
        self.free_hours_today = free_hours_today
        self.subjects = subjects

    def upcoming_subjects(self, today):
        # Subjects whose exam has not passed yet, nearest exam first.
        upcoming = []
        for subject in self.subjects:
            if subject.days_to_exam(today) >= 0:
                upcoming.append(subject)
        upcoming.sort(key=get_exam_date)
        return upcoming


def get_exam_date(subject):
    return subject.exam_date
