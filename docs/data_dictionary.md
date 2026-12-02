# Data Dictionary

> **The training data is SYNTHETIC (made up by a program).** It is not data
> from real students. It shows that the learning and inference code works.
> It does not show that the model is correct for real students.

## 1. Files

| File | What it is | In git? |
|---|---|---|
| `data/processed/subject_observations.csv` | One row per student, subject and day | No (made by the generator) |
| `data/processed/topic_observations.csv` | One row per topic in each of those rows | No (made by the generator) |
| `data/sample_students.json` | Two fictional students for demos and tests | Yes |

Make the CSV files and check them:

```bash
uv run python -m smart_study_planner.data.generator    # writes data/processed/
uv run python -m smart_study_planner.data.check_data   # checks rows per configuration
```

The generator uses a fixed seed (`SEED = 329` in `generator.py`), so it always
makes exactly the same files.

## 2. Size

| | Count |
|---|---|
| Fake students (one day each) | 4,500 |
| Subject rows | 8,963 |
| Topic rows | 26,958 |
| Missing values | 0 |

Each fake student has 1 to 3 subjects (about one third each), and each subject
has 2 to 4 topics (about one third each).

## 3. How the data is made

The generator (`src/smart_study_planner/data/generator.py`) follows the
network's arrows: causes are picked first, then the outcomes that depend on
them.

1. **Student inputs** (`StudyConsistency`, `SleepQuality`, `CurrentStress`) are
   picked evenly from their states, matching the model's uniform priors.
   Free hours today are picked evenly from 0 to 8, in half hours.
2. **Subjects** get a difficulty (picked evenly) and an exam date. The
   `DaysToExam` state is picked evenly first, then a whole number of days inside
   it (VerySoon 0-3, Soon 4-10, Later 11-20).
3. Subjects are handled **nearest exam first** (D2). For each subject:
   - `AvailableStudyTime` is the state of the hours still free.
   - `StudyAction` is picked **at random**, like a randomized experiment (D4),
     so its effect is not mixed up with the student's other inputs.
   - `PlannedWorkload` comes from the D5 table (`states.planned_workload`).
   - The hours used are `min(action hours, hours still free)`, and the next
     subject gets what is left (remaining-hours rule).
4. **Topics** get a difficulty and a current mastery (both picked evenly), then
   a `FutureMastery` from the rule below.
5. `SubjectMastery` is the D3 exact average of the topics' `FutureMastery`,
   rounded half up (`states.aggregate_mastery`; topic order does not matter).
6. `SubjectReadiness`, `ExamSuccess` and `PredictedStress` come from the rules
   below. `CrammingRisk` is picked from the hand-written table in `cpds.py`.

### The rules (our assumptions)

Each outcome gets an **expected level** on the scale Low = 0, Medium = 1,
High = 2. The state closest to it is most likely, and the next states are
possible too. How spread out the result is: 0.5 (0.6 for `ExamSuccess`).

| Outcome | Start from | Then add |
|---|---|---|
| `FutureMastery` | `CurrentMastery` | IntensiveStudy +1, LightReview +0.5, Rest 0; consistency Low −0.25 / High +0.25; sleep Poor −0.25 / Good +0.25; topic Easy +0.25 / Hard −0.25 |
| `SubjectReadiness` | weight × `SubjectMastery` + (1 − weight) × High, with weight VerySoon 1, Soon 0.75, Later 0.5 | subject Easy +0.5 / Hard −0.5 |
| `ExamSuccess` | `SubjectReadiness` | nothing |
| `PredictedStress` | `CurrentStress` | workload Low −0.5 / High +1; sleep Poor +0.5 / Good −0.5 |

For `SubjectReadiness`: the more days are left before the exam, the more of
the gap to High the student can still close later. With the exam very soon,
today's mastery is all that counts, so studying today matters most then. (The
first version took a fixed 0.5 off for a close exam and added 0.5 for a far
one. Then studying helped the same amount whatever the date, so the model did
not react to a close exam. See `testing_results.md`, section 4.)

The numbers are in one block at the top of `generator.py`, so they are easy to
change.

## 4. Columns

All state columns hold state names exactly as in `STATES` (`network.py`).
Bin boundaries for raw inputs are in D6 (`states.py`).

### `subject_observations.csv`

| Column | Meaning | Values |
|---|---|---|
| `observation_id` | ID of this student-subject-day, e.g. `SYN12-SUB2` | text |
| `student_id` | Fake student, e.g. `SYN12` | text |
| `subject_id` | Subject within that student, e.g. `SUB2` | text |
| `StudyConsistency` | How regularly the student studies | Low, Medium, High |
| `SleepQuality` | Average sleep | Poor, Average, Good |
| `CurrentStress` | Stress today | Low, Medium, High |
| `AvailableStudyTime` | Hours **still free** when this subject is decided | Low, Medium, High |
| `DaysToExam` | Time until this subject's exam | VerySoon, Soon, Later |
| `SubjectDifficulty` | How hard the subject is | Easy, Medium, Hard |
| `StudyAction` | Action taken (random) | IntensiveStudy, LightReview, Rest |
| `PlannedWorkload` | Load of the action compared to free time (derived, D5) | Low, Medium, High |
| `SubjectMastery` | Average of the topics' FutureMastery (derived, D3) | Low, Medium, High |
| `SubjectReadiness` | How ready the student is for the exam | Low, Medium, High |
| `ExamSuccess` | Expected grade band | Low, Medium, High |
| `CrammingRisk` | Chance the student crams | Low, Medium, High |
| `PredictedStress` | Stress after today's plan | Low, Medium, High |

### `topic_observations.csv`

| Column | Meaning | Values |
|---|---|---|
| `observation_id` | Links to the row in `subject_observations.csv` | text |
| `topic_id` | Topic within that subject, e.g. `T3` | text |
| `TopicDifficulty` | How hard the topic is | Easy, Medium, Hard |
| `CurrentMastery` | Mastery before today | Low, Medium, High |
| `FutureMastery` | Mastery after today's action | Low, Medium, High |
| `StudyConsistency`, `SleepQuality`, `StudyAction` | Copied from the subject row, needed to learn `FutureMastery` | as above |

## 5. Which columns each learned CPT uses

| CPT | File | Parent columns |
|---|---|---|
| `FutureMastery` | topic | CurrentMastery, TopicDifficulty, StudyConsistency, SleepQuality, StudyAction |
| `SubjectReadiness` | subject | SubjectMastery, DaysToExam, SubjectDifficulty |
| `ExamSuccess` | subject | SubjectReadiness |
| `PredictedStress` | subject | PlannedWorkload, CurrentStress, SleepQuality |

## 6. Rows per parent configuration

Rule (D7): more than 10 data points per parameter. A child with 3 states has 2
free parameters per parent configuration, so every configuration needs **at
least 21 rows**. Our safety target is 30.

Output of `check_data` for seed 329:

| CPT | Configurations | Fewest rows | Most rows |
|---|---|---|---|
| `FutureMastery` | 243 | 79 | 149 |
| `SubjectReadiness` | 27 | 43 | 513 |
| `ExamSuccess` | 3 | 750 | 4,860 |
| `PredictedStress` | 27 | 181 | 576 |

The thinnest configurations are in `SubjectReadiness` where `SubjectMastery`
is Low (fewest: Low, exam Later, subject Medium, 43 rows): Low subject mastery
is rare because studying usually raises mastery.

## 7. Limitations

- **The model learns our rules back.** The learned CPTs can only be as right as
  the rules above. They are reasonable guesses, not measured facts.
- Inputs are picked evenly and independently. Real students are not like that
  (for example, poor sleep and high stress often go together).
- Each fake student has only one day, so there is no learning over many days.
- The action is random in the data. Real students choose their action, so real
  data would need more care to separate the action's effect.
- Results from this data must not be presented as findings about real students.
