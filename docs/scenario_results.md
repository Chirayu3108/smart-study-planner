# Scenario results

> **Generated** by `uv run python -m smart_study_planner.scenarios`. Do not edit by hand; interpretation is in `testing_results.md`.
>
> Students are **fictional** (`data/scenario_students.json`), today = 2026-11-30. CPTs are learned from the **synthetic** data (seed 329), so these numbers show what the model does under our assumptions, not how real students behave.

Utility (D10): ExamSuccess 0/60/100, PredictedStress cost 0/30/80, CrammingRisk cost 0/20/50, 2 per study hour.

![Expected utility per scenario](figures/scenario_eu.png)

## SC1: Low mastery, exam very soon

**Tests:** Low topic mastery and an exam in 2 days: does the model push for study, or judge it too late?

| Raw input | Value |
|---|---|
| Days studied in last 7 | 3 |
| Average sleep (h) | 7 |
| Stress (1-10) | 5 |
| Free hours today | 6 |

### COSC329 (Artificial Intelligence): exam in 2 days, 6 free hours left

Topics: BN 35% (difficulty 3), VE 40% (difficulty 4), EU 30% (difficulty 3).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=High`, `DaysToExam=VerySoon`, `SubjectDifficulty=Medium`, `TopicDifficulty_BN=Medium`, `CurrentMastery_BN=Low`, `TopicDifficulty_VE=Hard`, `CurrentMastery_VE=Low`, `TopicDifficulty_EU=Medium`, `CurrentMastery_EU=Low`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| **Intensive study (5 hours)** | 22% / 57% / 21% | 11% / 80% / 9% | 9% | 41% | **-14.8** | yes |
| Light review (1 hour) | 49% / 40% / 11% | 45% / 54% / 2% | 5% | 50% | -16.3 | yes |
| Rest day | 67% / 29% / 5% | 45% / 54% / 2% | 2% | 56% | -29.8 | yes |

**Chosen:** Intensive study (5 hours). Artificial Intelligence: Intensive study (5 hours) is the best choice (expected utility -14.8, next best Light review (1 hour) -16.3).

- This is a close call: Light review (1 hour) is only 1.5 points behind, so either choice is reasonable.
- Compared with Light review (1 hour), Intensive study (5 hours) gives a higher chance of a high exam result (21% instead of 11%) and a higher chance of high stress (9% instead of 2%).
- Compared with Rest day, Intensive study (5 hours) gives a higher chance of a high exam result (21% instead of 5%) and a higher chance of high stress (9% instead of 2%).
- With this choice: chance of high readiness 9%, chance of high cramming risk 41%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 18:00 to 23:00 (5 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

## SC2: High mastery, exam further away

**Tests:** High mastery and an exam 18 days away: is extra study still worth its stress and time?

| Raw input | Value |
|---|---|
| Days studied in last 7 | 6 |
| Average sleep (h) | 8 |
| Stress (1-10) | 3 |
| Free hours today | 6 |

### MATH221 (Linear Algebra): exam in 18 days, 6 free hours left

Topics: Vectors 85% (difficulty 2), Eigen 80% (difficulty 4), Ortho 90% (difficulty 3).

**Evidence (states):** `StudyConsistency=High`, `SleepQuality=Good`, `CurrentStress=Low`, `AvailableStudyTime=High`, `DaysToExam=Later`, `SubjectDifficulty=Medium`, `TopicDifficulty_Vectors=Easy`, `CurrentMastery_Vectors=High`, `TopicDifficulty_Eigen=Hard`, `CurrentMastery_Eigen=High`, `TopicDifficulty_Ortho=Medium`, `CurrentMastery_Ortho=High`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| Intensive study (5 hours) | 2% / 25% / 72% | 94% / 6% / 0% | 87% | 6% | 69.4 | yes |
| Light review (1 hour) | 2% / 25% / 73% | 100% / 0% / 0% | 87% | 6% | 79.3 | yes |
| **Rest day** | 2% / 25% / 73% | 100% / 0% / 0% | 87% | 6% | **81.3** | yes |

**Chosen:** Rest day. Linear Algebra: Rest day is the best choice (expected utility 81.3, next best Light review (1 hour) 79.3).

- Compared with Intensive study (5 hours), Rest day gives a higher chance of a high exam result (73% instead of 72%) and the same chance of high stress (0%).
- Compared with Light review (1 hour), Rest day gives the same chance of a high exam result (73%) and the same chance of high stress (0%).
- With this choice: chance of high readiness 87%, chance of high cramming risk 6%.
- Based on: Exam Later, Subject difficulty Medium, Stress Low, Sleep Good, Study consistency High, Free time High.

**Planned session:** none (rest). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

## SC3: Limited study time and high stress

**Tests:** Only 1.5 free hours and stress 9/10: the 5-hour session does not fit, and stress is already high.

| Raw input | Value |
|---|---|
| Days studied in last 7 | 2 |
| Average sleep (h) | 5.5 |
| Stress (1-10) | 9 |
| Free hours today | 1.5 |

### STAT230 (Probability): exam in 6 days, 1.5 free hours left

Topics: Bayes 55% (difficulty 3), RV 60% (difficulty 3), CLT 45% (difficulty 4).

**Evidence (states):** `StudyConsistency=Low`, `SleepQuality=Poor`, `CurrentStress=High`, `AvailableStudyTime=Low`, `DaysToExam=Soon`, `SubjectDifficulty=Hard`, `TopicDifficulty_Bayes=Medium`, `CurrentMastery_Bayes=Medium`, `TopicDifficulty_RV=Medium`, `CurrentMastery_RV=Medium`, `TopicDifficulty_CLT=Hard`, `CurrentMastery_CLT=Low`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| Intensive study (5 hours) | 32% / 51% / 17% | 0% / 0% / 99% | 7% | 45% | -72.6 | no |
| **Light review (1 hour)** | 40% / 47% / 13% | 0% / 3% / 97% | 4% | 47% | **-70.2** | yes |
| Rest day | 56% / 36% / 8% | 0% / 13% / 87% | 3% | 52% | -77.2 | yes |

**Chosen:** Light review (1 hour). Probability: Light review (1 hour) is the best choice (expected utility -70.2, next best Rest day -77.2).

- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (13% instead of 17%) and a lower chance of high stress (97% instead of 99%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (13% instead of 8%) and a higher chance of high stress (97% instead of 87%).
- Intensive study (5 hours) does not fit in the 1.5 free hours left today.
- With this choice: chance of high readiness 4%, chance of high cramming risk 47%.
- Based on: Exam Soon, Subject difficulty Hard, Stress High, Sleep Poor, Study consistency Low, Free time Low.

**Planned session:** 18:00 to 19:00 (1 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

## SC4: Several subjects with exams close together

**Tests:** Three exams in 1, 2 and 3 days with 7 free hours: the remaining-hours rule (D2) passes less time to each later subject.

| Raw input | Value |
|---|---|
| Days studied in last 7 | 4 |
| Average sleep (h) | 6.5 |
| Stress (1-10) | 6 |
| Free hours today | 7 |

### COSC329 (Artificial Intelligence): exam in 1 days, 7 free hours left

Topics: BN 50% (difficulty 4), VE 45% (difficulty 5), EU 60% (difficulty 3).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=High`, `DaysToExam=VerySoon`, `SubjectDifficulty=Hard`, `TopicDifficulty_BN=Hard`, `CurrentMastery_BN=Medium`, `TopicDifficulty_VE=Hard`, `CurrentMastery_VE=Low`, `TopicDifficulty_EU=Medium`, `CurrentMastery_EU=Medium`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| **Intensive study (5 hours)** | 28% / 43% / 29% | 11% / 80% / 9% | 25% | 41% | **-15.3** | yes |
| Light review (1 hour) | 48% / 42% / 10% | 45% / 54% / 2% | 3% | 50% | -16.3 | yes |
| Rest day | 58% / 35% / 6% | 45% / 54% / 2% | 1% | 53% | -23.4 | yes |

**Chosen:** Intensive study (5 hours). Artificial Intelligence: Intensive study (5 hours) is the best choice (expected utility -15.3, next best Light review (1 hour) -16.3).

- This is a close call: Light review (1 hour) is only 0.9 points behind, so either choice is reasonable.
- Compared with Light review (1 hour), Intensive study (5 hours) gives a higher chance of a high exam result (29% instead of 10%) and a higher chance of high stress (9% instead of 2%).
- Compared with Rest day, Intensive study (5 hours) gives a higher chance of a high exam result (29% instead of 6%) and a higher chance of high stress (9% instead of 2%).
- With this choice: chance of high readiness 25%, chance of high cramming risk 41%.
- Based on: Exam VerySoon, Subject difficulty Hard, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 16:45 to 21:45 (5 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

### MATH221 (Linear Algebra): exam in 2 days, 2 free hours left

Topics: Vectors 65% (difficulty 2), Eigen 70% (difficulty 4).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=Medium`, `DaysToExam=VerySoon`, `SubjectDifficulty=Medium`, `TopicDifficulty_Vectors=Easy`, `CurrentMastery_Vectors=Medium`, `TopicDifficulty_Eigen=Hard`, `CurrentMastery_Eigen=Medium`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| Intensive study (5 hours) | 3% / 26% / 72% | 0% / 16% / 84% | 86% | 27% | -17.4 | no |
| **Light review (1 hour)** | 6% / 32% / 62% | 45% / 54% / 2% | 72% | 30% | **38.1** | yes |
| Rest day | 18% / 52% / 30% | 45% / 54% / 2% | 22% | 39% | 15.5 | yes |

**Chosen:** Light review (1 hour). Linear Algebra: Light review (1 hour) is the best choice (expected utility 38.1, next best Rest day 15.5).

- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (62% instead of 72%) and a lower chance of high stress (2% instead of 84%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (62% instead of 30%) and the same chance of high stress (2%).
- Intensive study (5 hours) does not fit in the 2 free hours left today.
- With this choice: chance of high readiness 72%, chance of high cramming risk 30%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time Medium.

**Planned session:** 22:00 to 23:00 (1 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

### PHYS101 (Mechanics): exam in 3 days, 1 free hours left

Topics: Kinematics 40% (difficulty 3), Forces 55% (difficulty 3), Energy 50% (difficulty 4).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=Low`, `DaysToExam=VerySoon`, `SubjectDifficulty=Medium`, `TopicDifficulty_Kinematics=Medium`, `CurrentMastery_Kinematics=Low`, `TopicDifficulty_Forces=Medium`, `CurrentMastery_Forces=Medium`, `TopicDifficulty_Energy=Hard`, `CurrentMastery_Energy=Medium`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| Intensive study (5 hours) | 9% / 37% / 54% | 0% / 16% / 84% | 59% | 32% | -30.5 | no |
| Light review (1 hour) | 20% / 56% / 24% | 11% / 80% / 9% | 14% | 40% | -4.3 | yes |
| **Rest day** | 36% / 48% / 15% | 45% / 54% / 2% | 6% | 46% | **-3.9** | yes |

**Chosen:** Rest day. Mechanics: Rest day is the best choice (expected utility -3.9, next best Light review (1 hour) -4.3).

- This is a close call: Light review (1 hour) is only 0.4 points behind, so either choice is reasonable.
- Compared with Intensive study (5 hours), Rest day gives a lower chance of a high exam result (15% instead of 54%) and a lower chance of high stress (2% instead of 84%).
- Compared with Light review (1 hour), Rest day gives a lower chance of a high exam result (15% instead of 24%) and a lower chance of high stress (2% instead of 9%).
- Intensive study (5 hours) does not fit in the 1 free hours left today.
- With this choice: chance of high readiness 6%, chance of high cramming risk 46%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time Low.

**Planned session:** none (rest). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

## Sensitivity: changing evidence for SC1 / COSC329

Same student and topics; only `DaysToExam` and `CurrentStress` change. Each cell: chosen action (EU of Intensive / Light / Rest).

| CurrentStress \ DaysToExam | VerySoon | Soon | Later |
|---|---|---|---|
| Low | Intensive study (11.5 / 0.2 / -13.3) | Intensive study (30.2 / 21.0 / 8.9) | Light review (47.6 / 48.7 / 43.5) |
| Medium | Intensive study (-14.8 / -16.3 / -29.8) | Light review (4.0 / 4.5 / -7.6) | Light review (21.3 / 32.2 / 27.0) |
| High | Light review (-57.3 / -53.6 / -67.1) | Light review (-38.6 / -32.8 / -44.9) | Light review (-21.2 / -5.1 / -10.3) |
