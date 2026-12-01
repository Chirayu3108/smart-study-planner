# Explain a decision in plain English.
#
# Input: a SubjectDecision from decision/utility.py (Chirayu's code).
# This file only READS its numbers. It never redoes the probability or
# utility calculations, so the explanation always matches the model.

from smart_study_planner.states import ACTION_HOURS

ACTION_LABELS = {
    "IntensiveStudy": "Intensive study (5 hours)",
    "LightReview": "Light review (1 hour)",
    "Rest": "Rest day",
}

# Friendly names for the evidence shown under "Based on".
EVIDENCE_NAMES = {
    "DaysToExam": "Exam",
    "SubjectDifficulty": "Subject difficulty",
    "CurrentStress": "Stress",
    "SleepQuality": "Sleep",
    "StudyConsistency": "Study consistency",
    "AvailableStudyTime": "Free time",
}

# If the best action wins by less than this, we call it a close call.
# 2 points = the time cost of one study hour (D10).
CLOSE_CALL_GAP = 2


class Recommendation:
    def __init__(self, subject_id, subject_name, best_action, summary, reasons,
                 close_call, table):
        self.subject_id = subject_id
        self.subject_name = subject_name
        self.best_action = best_action
        self.hours = ACTION_HOURS[best_action]
        self.summary = summary        # one sentence
        self.reasons = reasons        # list of sentences
        self.close_call = close_call  # True if the choice was close
        self.table = table            # one row (dict) per action, best first


def percent(probability):
    return str(round(probability * 100)) + "%"


def compare_words(what, old, new):
    # e.g. "a higher chance of high stress (45% instead of 20%)"
    if percent(old) == percent(new):
        return "the same chance of " + what + " (" + percent(new) + ")"
    if new > old:
        word = "a higher"
    else:
        word = "a lower"
    return word + " chance of " + what + " (" + percent(new) + " instead of " + percent(old) + ")"


def actions_that_fit(free_hours):
    # Rest always fits. With no free_hours given, every action counts as fitting.
    fitting = []
    for action in ACTION_LABELS:
        if free_hours is None or action == "Rest" or ACTION_HOURS[action] <= free_hours:
            fitting.append(action)
    return fitting


def check_decision(decision, free_hours):
    # Make sure the decision has what we need, and best_action really is the
    # highest expected utility among the actions that fit.
    for action in ACTION_LABELS:
        if action not in decision.expected_utility or action not in decision.posteriors:
            raise ValueError("Decision for " + decision.subject_id + " is missing action " + action)
        for variable in ["ExamSuccess", "PredictedStress", "SubjectReadiness", "CrammingRisk"]:
            if variable not in decision.posteriors[action]:
                raise ValueError("Decision is missing " + variable + " for " + action)

    best_eu = decision.expected_utility[decision.best_action]
    for action in actions_that_fit(free_hours):
        if decision.expected_utility[action] > best_eu + 1e-9:
            raise ValueError("best_action " + decision.best_action + " is not the highest "
                             "expected utility (" + action + " is higher)")


def get_eu(row):
    return row["expected_utility"]


def explain(decision, free_hours=None, subject_name=None):
    check_decision(decision, free_hours)
    best = decision.best_action
    eu = decision.expected_utility
    post = decision.posteriors
    fitting = actions_that_fit(free_hours)
    name = subject_name or decision.subject_id

    # The table: every action, best expected utility first.
    table = []
    for action in ACTION_LABELS:
        table.append({
            "action": action,
            "label": ACTION_LABELS[action],
            "expected_utility": eu[action],
            "exam_high": post[action]["ExamSuccess"]["High"],
            "stress_high": post[action]["PredictedStress"]["High"],
            "fits": action in fitting,
        })
    table.sort(key=get_eu, reverse=True)

    # Runner-up = the best other action that fits.
    runner_up = None
    for row in table:
        if row["action"] != best and row["fits"]:
            runner_up = row["action"]
            break

    summary = name + ": " + ACTION_LABELS[best] + " is the best choice"
    close_call = False
    if runner_up is not None:
        gap = eu[best] - eu[runner_up]
        close_call = gap < CLOSE_CALL_GAP
        summary += (" (expected utility " + str(round(eu[best], 1)) + ", next best "
                    + ACTION_LABELS[runner_up] + " " + str(round(eu[runner_up], 1)) + ").")
    else:
        summary += "."

    reasons = []
    if close_call:
        reasons.append("This is a close call: " + ACTION_LABELS[runner_up] + " is only "
                       + str(round(eu[best] - eu[runner_up], 1)) + " points behind, "
                       "so either choice is reasonable.")

    # Compare the best action with each other action.
    for action in ACTION_LABELS:
        if action == best:
            continue
        exam_words = compare_words("a high exam result", post[action]["ExamSuccess"]["High"],
                                   post[best]["ExamSuccess"]["High"])
        stress_words = compare_words("high stress", post[action]["PredictedStress"]["High"],
                                     post[best]["PredictedStress"]["High"])
        reasons.append("Compared with " + ACTION_LABELS[action] + ", " + ACTION_LABELS[best]
                       + " gives " + exam_words + " and " + stress_words + ".")

    for action in ACTION_LABELS:
        if action not in fitting:
            reasons.append(ACTION_LABELS[action] + " does not fit in the "
                           + str(free_hours) + " free hours left today.")

    reasons.append("With this choice: chance of high readiness "
                   + percent(post[best]["SubjectReadiness"]["High"])
                   + ", chance of high cramming risk "
                   + percent(post[best]["CrammingRisk"]["High"]) + ".")

    based_on = []
    for variable in EVIDENCE_NAMES:
        if variable in decision.evidence:
            based_on.append(EVIDENCE_NAMES[variable] + " " + decision.evidence[variable])
    if based_on:
        reasons.append("Based on: " + ", ".join(based_on) + ".")

    return Recommendation(decision.subject_id, name, best, summary, reasons, close_call, table)


def format_text(recommendation):
    # The recommendation as text for the terminal.
    lines = [recommendation.summary]
    for reason in recommendation.reasons:
        lines.append("  - " + reason)
    lines.append("")
    lines.append("  " + "Action".ljust(28) + "Exp. utility".ljust(14)
                 + "High exam".ljust(11) + "High stress".ljust(13) + "Fits")
    for row in recommendation.table:
        marker = "*" if row["action"] == recommendation.best_action else " "
        fits = "yes" if row["fits"] else "no"
        lines.append(marker + " " + row["label"].ljust(28)
                     + str(round(row["expected_utility"], 1)).ljust(14)
                     + percent(row["exam_high"]).ljust(11)
                     + percent(row["stress_high"]).ljust(13) + fits)
    return "\n".join(lines)
