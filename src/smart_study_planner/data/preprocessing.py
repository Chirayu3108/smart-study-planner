# Turn a student's raw numbers into evidence for one subject's network.
# The keys are node names (like "CurrentMastery_BN") and the values are
# state names (like "Low"), so the result can go straight to the model.

from smart_study_planner import states


def student_evidence(student, free_hours=None):
    # free_hours = time still free for this subject (remaining-hours rule).
    # If not given, use all of the student's free time today.
    if free_hours is None:
        free_hours = student.free_hours_today

    evidence = {}
    evidence["StudyConsistency"] = states.study_consistency_state(student.days_studied_last_7)
    evidence["SleepQuality"] = states.sleep_quality_state(student.avg_sleep_hours)
    evidence["CurrentStress"] = states.current_stress_state(student.stress_rating)
    evidence["AvailableStudyTime"] = states.available_time_state(free_hours)
    return evidence


def subject_evidence(student, subject, today, free_hours=None):
    # All evidence for one subject: student, subject and topic level.
    # Gives an error if the exam has already passed.
    evidence = student_evidence(student, free_hours)
    evidence["DaysToExam"] = states.days_to_exam_state(subject.days_to_exam(today))
    evidence["SubjectDifficulty"] = subject.difficulty_state()

    for topic in subject.topics:
        evidence["TopicDifficulty_" + topic.topic_id] = topic.difficulty_state()
        evidence["CurrentMastery_" + topic.topic_id] = topic.mastery_state()

    return evidence
