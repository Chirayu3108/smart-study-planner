# Scenario results

> **Generated** by `uv run python -m smart_study_planner.scenarios`. Do not edit by hand; interpretation is in `testing_results.md`.
>
> Students are **fictional** (`data/scenario_students.json`), today = 2026-11-30. CPTs are learned from the **synthetic** data (seed 329), so these numbers show what the model does under our assumptions, not how real students behave.

Utility (D10): ExamSuccess 0/60/100, PredictedStress cost 0/30/80, 2 per study hour.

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
| Intensive study (5 hours) | 49% / 42% / 9% | 11% / 80% / 9% | 1% | 50% | -6.4 | yes |
| **Light review (1 hour)** | 64% / 31% / 5% | 45% / 54% / 2% | 1% | 55% | **4.5** | yes |
| Rest day | 74% / 23% / 3% | 45% / 54% / 2% | 2% | 58% | -0.5 | yes |

**Chosen:** Light review (1 hour). Artificial Intelligence: Light review (1 hour) is the best choice (expected utility 4.5, next best Rest day -0.5).

- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (5% instead of 9%) and a lower chance of high stress (2% instead of 9%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (5% instead of 3%) and the same chance of high stress (2%).
- With this choice: chance of high readiness 1%, chance of high cramming risk 55%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 18:00 to 19:00 (1 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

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
| Intensive study (5 hours) | 1% / 20% / 79% | 94% / 6% / 0% | 97% | 5% | 78.8 | yes |
| Light review (1 hour) | 1% / 20% / 79% | 100% / 0% / 0% | 97% | 5% | 88.7 | yes |
| **Rest day** | 1% / 20% / 79% | 100% / 0% / 0% | 97% | 5% | **90.7** | yes |

**Chosen:** Rest day. Linear Algebra: Rest day is the best choice (expected utility 90.7, next best Light review (1 hour) 88.7).

- Compared with Intensive study (5 hours), Rest day gives the same chance of a high exam result (79%) and the same chance of high stress (0%).
- Compared with Light review (1 hour), Rest day gives the same chance of a high exam result (79%) and the same chance of high stress (0%).
- With this choice: chance of high readiness 97%, chance of high cramming risk 5%.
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
| Intensive study (5 hours) | 49% / 41% / 10% | 0% / 0% / 99% | 3% | 50% | -54.8 | no |
| **Light review (1 hour)** | 55% / 37% / 7% | 0% / 3% / 97% | 1% | 52% | **-50.7** | yes |
| Rest day | 68% / 28% / 4% | 0% / 13% / 87% | 1% | 56% | -52.5 | yes |

**Chosen:** Light review (1 hour). Probability: Light review (1 hour) is the best choice (expected utility -50.7, next best Rest day -52.5).

- This is a close call: Rest day is only 1.9 points behind, so either choice is reasonable.
- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (7% instead of 10%) and a lower chance of high stress (97% instead of 99%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (7% instead of 4%) and a higher chance of high stress (97% instead of 87%).
- Intensive study (5 hours) does not fit in the 1.5 free hours left today.
- With this choice: chance of high readiness 1%, chance of high cramming risk 52%.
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
| Intensive study (5 hours) | 47% / 41% / 12% | 11% / 80% / 9% | 6% | 49% | -3.9 | yes |
| **Light review (1 hour)** | 70% / 27% / 3% | 45% / 54% / 2% | 1% | 57% | **-0.2** | yes |
| Rest day | 74% / 24% / 2% | 45% / 54% / 2% | 1% | 58% | -0.9 | yes |

**Chosen:** Light review (1 hour). Artificial Intelligence: Light review (1 hour) is the best choice (expected utility -0.2, next best Rest day -0.9).

- This is a close call: Rest day is only 0.7 points behind, so either choice is reasonable.
- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (3% instead of 12%) and a lower chance of high stress (2% instead of 9%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (3% instead of 2%) and the same chance of high stress (2%).
- With this choice: chance of high readiness 1%, chance of high cramming risk 57%.
- Based on: Exam VerySoon, Subject difficulty Hard, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 15:30 to 16:30 (1 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

### MATH221 (Linear Algebra): exam in 2 days, 6 free hours left

Topics: Vectors 65% (difficulty 2), Eigen 70% (difficulty 4).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=High`, `DaysToExam=VerySoon`, `SubjectDifficulty=Medium`, `TopicDifficulty_Vectors=Easy`, `CurrentMastery_Vectors=Medium`, `TopicDifficulty_Eigen=Hard`, `CurrentMastery_Eigen=Medium`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| Intensive study (5 hours) | 10% / 42% / 48% | 11% / 80% / 9% | 49% | 33% | 31.8 | yes |
| **Light review (1 hour)** | 17% / 42% / 40% | 45% / 54% / 2% | 40% | 36% | **46.4** | yes |
| Rest day | 42% / 42% / 16% | 45% / 54% / 2% | 10% | 47% | 23.8 | yes |

**Chosen:** Light review (1 hour). Linear Algebra: Light review (1 hour) is the best choice (expected utility 46.4, next best Intensive study (5 hours) 31.8).

- Compared with Intensive study (5 hours), Light review (1 hour) gives a lower chance of a high exam result (40% instead of 48%) and a lower chance of high stress (2% instead of 9%).
- Compared with Rest day, Light review (1 hour) gives a higher chance of a high exam result (40% instead of 16%) and the same chance of high stress (2%).
- With this choice: chance of high readiness 40%, chance of high cramming risk 36%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 16:45 to 17:45 (1 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

### PHYS101 (Mechanics): exam in 3 days, 5 free hours left

Topics: Kinematics 40% (difficulty 3), Forces 55% (difficulty 3), Energy 50% (difficulty 4).

**Evidence (states):** `StudyConsistency=Medium`, `SleepQuality=Average`, `CurrentStress=Medium`, `AvailableStudyTime=High`, `DaysToExam=VerySoon`, `SubjectDifficulty=Medium`, `TopicDifficulty_Kinematics=Medium`, `CurrentMastery_Kinematics=Low`, `TopicDifficulty_Forces=Medium`, `CurrentMastery_Forces=Medium`, `TopicDifficulty_Energy=Hard`, `CurrentMastery_Energy=Medium`

| Action | ExamSuccess L / M / H | PredictedStress L / M / H | Readiness High | Cramming High | EU | Fits |
|---|---|---|---|---|---|---|
| **Intensive study (5 hours)** | 24% / 42% / 34% | 11% / 80% / 9% | 32% | 39% | **18.5** | yes |
| Light review (1 hour) | 46% / 42% / 11% | 45% / 54% / 2% | 4% | 49% | 17.5 | yes |
| Rest day | 57% / 36% / 7% | 45% / 54% / 2% | 1% | 53% | 11.2 | yes |

**Chosen:** Intensive study (5 hours). Mechanics: Intensive study (5 hours) is the best choice (expected utility 18.5, next best Light review (1 hour) 17.5).

- This is a close call: Light review (1 hour) is only 1.0 points behind, so either choice is reasonable.
- Compared with Light review (1 hour), Intensive study (5 hours) gives a higher chance of a high exam result (34% instead of 11%) and a higher chance of high stress (9% instead of 2%).
- Compared with Rest day, Intensive study (5 hours) gives a higher chance of a high exam result (34% instead of 7%) and a higher chance of high stress (9% instead of 2%).
- With this choice: chance of high readiness 32%, chance of high cramming risk 39%.
- Based on: Exam VerySoon, Subject difficulty Medium, Stress Medium, Sleep Average, Study consistency Medium, Free time High.

**Planned session:** 18:00 to 23:00 (5 h). (These fictional students are not synced to a calendar; `calendar.study_events --write` does that for a real one.)

## Sensitivity: changing evidence for SC1 / COSC329

Same student and topics; only `DaysToExam` and `CurrentStress` change. Each cell: chosen action (EU of Intensive / Light / Rest).

| CurrentStress \ DaysToExam | VerySoon | Soon | Later |
|---|---|---|---|
| Low | Light review (19.8 / 21.0 / 16.0) | Intensive study (40.6 / 31.2 / 19.0) | Intensive study (59.1 / 49.9 / 37.7) |
| Medium | Light review (-6.4 / 4.5 / -0.5) | Light review (14.4 / 14.7 / 2.5) | Light review (32.9 / 33.4 / 21.2) |
| High | Light review (-49.0 / -32.8 / -37.8) | Light review (-28.2 / -22.6 / -34.8) | Light review (-9.7 / -3.9 / -16.1) |
