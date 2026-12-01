"""Run the PROJECT_CONTEXT 3.6 scenarios and record every number.

Run:  uv run python -m smart_study_planner.scenarios
Writes docs/scenario_results.md and docs/figures/scenario_eu.png.

Everything comes from the real pipeline: raw student numbers -> states
(states.py) -> Bayesian Network -> expected utility -> explanation. This file
only loops and prints; it contains no decision logic. The CPTs are learned from
the project's synthetic data (generator seed 329), so results are reproducible.
"""

from datetime import date
from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

from smart_study_planner.bayesian_network.training import learn_template_cpds
from smart_study_planner.data import generator
from smart_study_planner.data.loader import PROJECT_ROOT, load_students
from smart_study_planner.data.preprocessing import subject_evidence
from smart_study_planner.decision.utility import decide_subject
from smart_study_planner.recommendations.engine import ACTION_LABELS, explain
from smart_study_planner.states import ACTION_HOURS, remaining_hours

TODAY = date(2026, 11, 30)
SCENARIO_FILE = PROJECT_ROOT / "data" / "scenario_students.json"
RESULTS_MD = PROJECT_ROOT / "docs" / "scenario_results.md"
FIGURE = PROJECT_ROOT / "docs" / "figures" / "scenario_eu.png"

# What each scenario is meant to test (written before running it).
PURPOSE = {
    "SC1": "Low topic mastery and an exam in 2 days: does the model push for study, or judge it too late?",
    "SC2": "High mastery and an exam 18 days away: is extra study still worth its stress and time?",
    "SC3": "Only 1.5 free hours and stress 9/10: the 5-hour session does not fit, and stress is already high.",
    "SC4": "Three exams in 1, 2 and 3 days with 7 free hours: the remaining-hours rule (D2) passes less time to each later subject.",
}

# Fixed action order and colours (validated categorical slots 1-3).
ACTIONS = ["IntensiveStudy", "LightReview", "Rest"]
COLOURS = {"IntensiveStudy": "#257de0", "LightReview": "#f47230", "Rest": "#00b894"}


def learned_cpts():
    subject_rows, topic_rows = generator.generate()  # seed 329, same as the CSVs
    return learn_template_cpds(pd.DataFrame(topic_rows), pd.DataFrame(subject_rows))


def run_student(student, learned):
    """Decide every upcoming subject, nearest exam first, passing on the hours left."""
    free = student.free_hours_today
    results = []
    for subject in student.upcoming_subjects(TODAY):
        evidence = subject_evidence(student, subject, TODAY, free)
        decision = decide_subject(subject.subject_id, evidence, learned, free_hours=free)
        recommendation = explain(decision, free, subject.name)
        results.append({"subject": subject, "free_before": free,
                        "decision": decision, "recommendation": recommendation})
        free = remaining_hours(free, ACTION_HOURS[decision.best_action])
    return results


def sensitivity(student, learned):
    """Vary one subject's DaysToExam and CurrentStress, everything else fixed."""
    subject = student.upcoming_subjects(TODAY)[0]
    base = subject_evidence(student, subject, TODAY, student.free_hours_today)
    rows = []
    for stress in ["Low", "Medium", "High"]:
        for days in ["VerySoon", "Soon", "Later"]:
            evidence = {**base, "CurrentStress": stress, "DaysToExam": days}
            d = decide_subject(subject.subject_id, evidence, learned,
                               free_hours=student.free_hours_today)
            rows.append((stress, days, d))
    return subject, rows


def pct(p):
    return f"{p * 100:.0f}%"


def dist(d):
    return " / ".join(pct(d[s]) for s in ["Low", "Medium", "High"])


def student_md(student, results):
    lines = [f"## {student.student_id}: {student.name}", "", f"**Tests:** {PURPOSE[student.student_id]}", "",
             "| Raw input | Value |", "|---|---|",
             f"| Days studied in last 7 | {student.days_studied_last_7} |",
             f"| Average sleep (h) | {student.avg_sleep_hours} |",
             f"| Stress (1-10) | {student.stress_rating} |",
             f"| Free hours today | {student.free_hours_today} |", ""]
    for r in results:
        d, rec, subject = r["decision"], r["recommendation"], r["subject"]
        topics = ", ".join(f"{t.topic_id} {t.mastery_percent}% (difficulty {t.difficulty_rating})"
                           for t in subject.topics)
        lines += [
            f"### {subject.subject_id} ({subject.name}): exam in {subject.days_to_exam(TODAY)} days, "
            f"{r['free_before']} free hours left",
            "",
            f"Topics: {topics}.",
            "",
            "**Evidence (states):** " + ", ".join(f"`{k}={v}`" for k, v in d.evidence.items()),
            "",
            "| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |",
            "|---|---|---|---|---|---|---|",
        ]
        for a in ACTIONS:
            p = d.posteriors[a]
            fits = "yes" if a == "Rest" or ACTION_HOURS[a] <= r["free_before"] else "no"
            mark = "**" if a == d.best_action else ""
            lines.append(f"| {mark}{ACTION_LABELS[a]}{mark} | {dist(p['ExamSuccess'])} | "
                         f"{dist(p['PredictedStress'])} | {pct(p['SubjectReadiness']['High'])} | "
                         f"{pct(p['CrammingRisk']['High'])} | {mark}{d.expected_utility[a]:.1f}{mark} | {fits} |")
        lines += ["", f"**Chosen:** {ACTION_LABELS[d.best_action]}. {rec.summary}", ""]
        lines += [f"- {reason}" for reason in rec.reasons]
        lines += ["", "**Calendar sessions:** not generated yet (planner and event creation are still in progress).", ""]
    return lines


def sensitivity_md(subject, rows):
    lines = [f"## Sensitivity: changing evidence for SC1 / {subject.subject_id}", "",
             "Same student and topics; only `DaysToExam` and `CurrentStress` change. "
             "Each cell: chosen action (EU of Intensive / Light / Rest).", "",
             "| CurrentStress \\ DaysToExam | VerySoon | Soon | Later |", "|---|---|---|---|"]
    for stress in ["Low", "Medium", "High"]:
        cells = []
        for s, days, d in rows:
            if s == stress:
                eus = " / ".join(f"{d.expected_utility[a]:.1f}" for a in ACTIONS)
                cells.append(f"{ACTION_LABELS[d.best_action].split(' (')[0]} ({eus})")
        lines.append(f"| {stress} | " + " | ".join(cells) + " |")
    return lines + [""]


def plot(all_results, path: Path = FIGURE) -> Path:
    groups = [(s.student_id, r) for s, results in all_results for r in results]
    fig = Figure(figsize=(12, 5.5))
    ax = fig.add_subplot()
    width = 0.26
    for i, a in enumerate(ACTIONS):
        xs = [g + (i - 1) * width for g in range(len(groups))]
        eus = [r["decision"].expected_utility[a] for _, r in groups]
        bars = ax.bar(xs, eus, width - 0.02, color=COLOURS[a], label=ACTION_LABELS[a])
        for bar, (_, r), eu in zip(bars, groups, eus):
            chosen = r["decision"].best_action == a
            fits = a == "Rest" or ACTION_HOURS[a] <= r["free_before"]
            if not fits:  # faded + hatched: evaluated, but cannot be chosen
                bar.set_alpha(0.35)
                bar.set_hatch("//")
            label = f"{eu:.1f}" + ("\n★" if chosen else "") + ("" if fits else "\ndoesn't fit")
            y = eu + (1.5 if eu >= 0 else -1.5)
            ax.text(bar.get_x() + bar.get_width() / 2, y, label,
                    ha="center", va="bottom" if eu >= 0 else "top", fontsize=8,
                    color="#191919", fontweight="bold" if chosen else "normal")
    ax.axhline(0, color="#666666", linewidth=0.8)
    low, high = ax.get_ylim()
    ax.set_ylim(low - 8, high + 10)  # room for labels above/below the bars
    ax.set_xticks(range(len(groups)),
                  [f"{sid}\n{r['subject'].subject_id}\n({r['free_before']} h free)" for sid, r in groups],
                  fontsize=9)
    ax.set_ylabel("Expected utility")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("Expected utility of each action per scenario (★ = chosen, among actions that fit)")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return path


def main():
    learned = learned_cpts()
    students = load_students(SCENARIO_FILE)
    all_results = [(s, run_student(s, learned)) for s in students]

    lines = ["# Scenario results", "",
             "> **Generated** by `uv run python -m smart_study_planner.scenarios`. Do not edit by hand;"
             " interpretation is in `testing_results.md`.", ">",
             "> Students are **fictional** (`data/scenario_students.json`), today = 2026-11-30. CPTs are learned"
             " from the **synthetic** data (seed 329), so these numbers show what the model does under our"
             " assumptions, not how real students behave.", "",
             "Utility (D10): ExamSuccess 0/60/100, PredictedStress cost 0/30/80, 2 per study hour.", "",
             "![Expected utility per scenario](figures/scenario_eu.png)", ""]
    for student, results in all_results:
        lines += student_md(student, results)
    lines += sensitivity_md(*sensitivity(students[0], learned))

    RESULTS_MD.write_text("\n".join(lines), encoding="utf-8")
    print("Wrote", RESULTS_MD)
    print("Wrote", plot(all_results))


if __name__ == "__main__":
    main()
