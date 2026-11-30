# Network Design

**Status:** Proposed by Chirayu (Phase 1). Needs Kinjal's review before the data
generator is built, because the data schema in Section 7 depends on it.

The network reasons about one student, several subjects, and several topics per
subject. It is a *template* (plate) model: a small set of **conceptual variable
types** is instantiated once per student, once per subject, or once per topic.

## 1. Changes from the first draft

| Change | Why |
|---|---|
| Variable count corrected: **16 conceptual variable types** (the first draft said "14 + 2" but listed 15; one aggregation node is now added). | The old count was inconsistent. |
| `StudyAction` moved from topic level to **subject level**. | Each decision is then exactly a choice between the 3 required actions. Per-topic actions would need 3^(topics) combinations. |
| New edge `StudyAction → PlannedWorkload`. | Before, the action could not change stress, so the stress-vs-success trade-off in the utility was meaningless. |
| New node `AvgTopicMastery` (one per subject) between the topic `FutureMastery` nodes and `SubjectReadiness`. | Before, `SubjectReadiness` had all topic nodes plus 2 more as parents. With 3 topics that is 3^5 = 243 parent configurations, far too sparse to learn. It now has 3 parents (27 configurations). |
| `CrammingRisk` is an inferred **output only**, not part of the utility. | It is driven by readiness, which already enters the utility through `ExamSuccess`. Adding it would count readiness twice. |

## 2. Variables

### 2.1 Conceptual variable types (16)

| # | Variable | Level | States (in this order) | Role | Real-world meaning / bins |
|---|---|---|---|---|---|
| 1 | `StudyConsistency` | Student | Low, Medium, High | Evidence | Days studied in the last 7: Low 0–2, Medium 3–4, High 5–7 |
| 2 | `SleepQuality` | Student | Poor, Average, Good | Evidence | Average hours of sleep per night over the last week: Poor < 6, Average 6 to < 7.5, Good ≥ 7.5 |
| 3 | `CurrentStress` | Student | Low, Medium, High | Evidence | Self-rated stress 1–10: Low 1–3, Medium 4–6, High 7–10 |
| 4 | `AvailableStudyTime` | Student | Low, Medium, High | Evidence | Free study hours today: Low < 3, Medium 3 to < 6, High ≥ 6 |
| 5 | `DaysToExam` | Subject | VerySoon, Soon, Later | Evidence | Whole days until the exam: VerySoon 0–3, Soon 4–10, Later ≥ 11. A subject whose exam has already passed (negative days) is left out of the model. |
| 6 | `SubjectDifficulty` | Subject | Easy, Medium, Hard | Evidence | Student rating 1–5: Easy 1–2, Medium 3, Hard 4–5 |
| 7 | `StudyAction` | Subject | IntensiveStudy, LightReview, Rest | **Decision** | 5 h, 1 h, or 0 h on this subject today (see Section 5) |
| 8 | `AvgTopicMastery` | Subject | Low, Medium, High | Deterministic | Average of the subject's topic `FutureMastery` (rule in Section 4.3) |
| 9 | `SubjectReadiness` | Subject | Low, Medium, High | Hidden / query | How prepared the student will be for this exam |
| 10 | `ExamSuccess` | Subject | Low, Medium, High | **Query** | Expected grade band: Low < 60 %, Medium 60–79 %, High ≥ 80 % |
| 11 | `CrammingRisk` | Subject | Low, Medium, High | Query (shown, not in utility) | Risk of last-minute cramming for this exam |
| 12 | `TopicDifficulty` | Topic | Easy, Medium, Hard | Evidence | Student rating 1–5, same bins as `SubjectDifficulty` |
| 13 | `CurrentMastery` | Topic | Low, Medium, High | Evidence | Self-rating or quiz score in %: Low < 50, Medium 50 to < 75, High ≥ 75 |
| 14 | `FutureMastery` | Topic | Low, Medium, High | Hidden / query | Mastery after today's action, same bins as `CurrentMastery` |
| 15 | `PlannedWorkload` | Student (daily) | Low, Medium, High | Deterministic | Total study hours planned today across all subjects: Low 0–2, Medium 3–5, High ≥ 6 |
| 16 | `PredictedStress` | Student (daily) | Low, Medium, High | **Query** | Expected stress after today's plan, same 1–10 bins as `CurrentStress` |

All bins are lower-inclusive and upper-exclusive unless a whole-number range is
given. The same discretization functions must be used in data generation,
inference, and the UI (FR consistency rule in PROJECT_CONTEXT §4.4).

### 2.2 Instance naming

Subject and topic IDs must be alphanumeric with no underscores (for example
`MATH200`, `T1`). Node names are built, never parsed:

| Level | Pattern | Example |
|---|---|---|
| Student | `<Var>` | `SleepQuality` |
| Subject | `<Var>_<subject>` | `ExamSuccess_MATH200` |
| Topic | `<Var>_<subject>_<topic>` | `FutureMastery_MATH200_T1` |

### 2.3 Node count

For **S** subjects with **T** topics each, the graph has
`6 + 7·S + 3·S·T` nodes (6 student/daily nodes, 7 per subject, 3 per topic).
For example, 3 subjects × 3 topics = 6 + 21 + 27 = **54 nodes**.

Practical limits: **at most 4 subjects and 5 topics per subject**. The two
deterministic nodes (`PlannedWorkload` and `AvgTopicMastery`) have one parent per
subject or topic, so their tables grow as 3^n. They need no data, but beyond these
limits they become slow to build. A single-subject fixture can be used in unit
tests only. The demonstration uses several subjects.

## 3. Edges

### 3.1 Edge list (template form)

| Parent | Child | Reason |
|---|---|---|
| `CurrentMastery_s_t` | `FutureMastery_s_t` | What you know now is the starting point for what you will know. |
| `TopicDifficulty_s_t` | `FutureMastery_s_t` | Harder topics improve more slowly for the same effort. |
| `StudyConsistency` | `FutureMastery_s_t` | Regular studiers retain and build on material better. |
| `SleepQuality` | `FutureMastery_s_t` | Sleep supports memory consolidation. |
| `StudyAction_s` | `FutureMastery_s_t` | More study time today raises expected mastery. |
| `FutureMastery_s_t` (every topic of s) | `AvgTopicMastery_s` | Deterministic summary of topic mastery for the subject. |
| `AvgTopicMastery_s` | `SubjectReadiness_s` | Knowing the topics is the main part of being ready. |
| `DaysToExam_s` | `SubjectReadiness_s` | More time left means more chances to prepare before the exam. |
| `SubjectDifficulty_s` | `SubjectReadiness_s` | Harder subjects need more mastery for the same readiness. |
| `SubjectReadiness_s` | `ExamSuccess_s` | Readiness drives the expected grade band. |
| `DaysToExam_s` | `CrammingRisk_s` | A close exam pushes toward cramming. |
| `SubjectReadiness_s` | `CrammingRisk_s` | Students who are not ready are more likely to cram. |
| `StudyConsistency` | `CrammingRisk_s` | Consistent studiers cram less. |
| `StudyAction_s` (every subject) | `PlannedWorkload` | Today's total hours are the sum of the chosen actions. |
| `CurrentStress` | `PredictedStress` | Stress carries over from today. |
| `SleepQuality` | `PredictedStress` | Poor sleep makes stress harder to manage. |
| `AvailableStudyTime` | `PredictedStress` | The same workload is more stressful when there is little free time. |
| `PlannedWorkload` | `PredictedStress` | Heavier plans raise stress. |

### 3.2 Diagram (one subject, two topics shown)

```mermaid
graph TD;
  subgraph Student
    StudyConsistency; SleepQuality; CurrentStress; AvailableStudyTime;
  end
  subgraph "Subject s"
    DaysToExam_s; SubjectDifficulty_s; StudyAction_s{{StudyAction_s}};
    AvgTopicMastery_s; SubjectReadiness_s; ExamSuccess_s; CrammingRisk_s;
  end
  subgraph "Topic t1 of s"
    CurrentMastery_t1; TopicDifficulty_t1; FutureMastery_t1;
  end
  subgraph "Topic t2 of s"
    CurrentMastery_t2; TopicDifficulty_t2; FutureMastery_t2;
  end

  CurrentMastery_t1-->FutureMastery_t1; TopicDifficulty_t1-->FutureMastery_t1;
  CurrentMastery_t2-->FutureMastery_t2; TopicDifficulty_t2-->FutureMastery_t2;
  StudyConsistency-->FutureMastery_t1; StudyConsistency-->FutureMastery_t2;
  SleepQuality-->FutureMastery_t1; SleepQuality-->FutureMastery_t2;
  StudyAction_s-->FutureMastery_t1; StudyAction_s-->FutureMastery_t2;
  FutureMastery_t1-->AvgTopicMastery_s; FutureMastery_t2-->AvgTopicMastery_s;
  AvgTopicMastery_s-->SubjectReadiness_s; DaysToExam_s-->SubjectReadiness_s;
  SubjectDifficulty_s-->SubjectReadiness_s;
  SubjectReadiness_s-->ExamSuccess_s;
  DaysToExam_s-->CrammingRisk_s; SubjectReadiness_s-->CrammingRisk_s;
  StudyConsistency-->CrammingRisk_s;
  StudyAction_s-->PlannedWorkload;
  CurrentStress-->PredictedStress; SleepQuality-->PredictedStress;
  AvailableStudyTime-->PredictedStress; PlannedWorkload-->PredictedStress;
```

The hexagon marks the decision node. With more subjects, every
`StudyAction_s` also points into the single `PlannedWorkload` node. This is how
the subjects share one stress outcome.

### 3.3 Why the graph is a DAG

Edges only go from evidence and decision roots → topic → subject → outcome, or
from roots → daily workload → stress. No edge points back up these levels. The
decision process sets `StudyAction_s` as evidence and does not add any edges, so
it cannot create a cycle. This is checked automatically in the Step 2 tests.

## 4. CPDs

### 4.1 Learned from data (4 variables, Laplace smoothing, α = 1)

| Child | Parents | Parent configurations | Free parameters |
|---|---|---|---|
| `FutureMastery` | CurrentMastery, TopicDifficulty, StudyConsistency, SleepQuality, StudyAction | 3^5 = 243 | 486 |
| `SubjectReadiness` | AvgTopicMastery, DaysToExam, SubjectDifficulty | 27 | 54 |
| `ExamSuccess` | SubjectReadiness | 3 | 6 |
| `PredictedStress` | CurrentStress, SleepQuality, AvailableStudyTime, PlannedWorkload | 81 | 162 |

**Parameter sharing:** one CPT is learned per *variable type* and reused for
every instance. For example, every `FutureMastery_s_t` uses the same table,
learned from all topic rows. This is standard for template models and is what
makes multiple subjects learnable from a single dataset.

**Laplace smoothing:** pgmpy `BayesianEstimator` with `prior_type="K2"` adds 1
pseudo-count to every (configuration, state) cell. α = 1 is the classic Laplace
choice. With at least 20 rows per configuration, it moves at most 3/23 ≈ 13 % of
the probability mass toward uniform, and it guarantees no zero probabilities.

**"More than 10 data points per parameter":** this requirement is ambiguous.
Our interpretation is that **every parent configuration of every learned CPT has
more than 10 observations**, so each conditional distribution is estimated from
more than 10 rows. The target is 20 or more, to leave a safety margin. Counts per
configuration (and per cell) are reported by `training.py` and copied into
`docs/data_dictionary.md`. `FutureMastery` is the hardest CPT to cover (243
configurations), so the generator needs roughly 10,000 topic rows, with its root
variables spread across all states.

### 4.2 Hand-specified (assumption-based)

| Variable(s) | CPD | Justification |
|---|---|---|
| Root evidence variables (1–6, 12, 13) | Uniform | These are almost always observed. When a root is observed, its prior has no effect on the posterior. Uniform priors are the neutral choice when it is not observed. |
| `StudyAction` | Uniform placeholder | It is a decision, not a fact about the student. pgmpy needs a CPD, but this one is never used: the action is always set as evidence (Section 5). |
| `CrammingRisk` | Hand-written table | There is no observed cramming variable in the data. The table is monotone: a closer exam, lower readiness, and lower consistency each give a higher risk. |

### 4.3 Deterministic CPDs (probability 1 for the computed state)

- **`AvgTopicMastery_s`:** map Low/Medium/High to 0/1/2 and take the mean over
  the subject's topics. A mean below 2/3 gives Low, a mean up to 4/3 gives Medium,
  and anything higher gives High.
- **`PlannedWorkload`:** count 5 h for IntensiveStudy, 1 h for LightReview and
  0 h for Rest, then sum over subjects. A total of 0–2 h gives Low, 3–5 h gives
  Medium, and 6 h or more gives High.

The data generator must compute these two columns with **the same rules**, so
the learned CPTs see the same values the network produces.

## 5. Decision semantics

`StudyAction_s` is a **decision** that the planner chooses. The student does not
observe it.

- It is a **root node** (it has no parents). Setting a root as evidence gives the
  same result as forcing it (`do(A = a)`), so conditioning on it gives the effect
  of *choosing* the action. Its uniform CPD is never used.
- **Per-subject decision, greedy order:**
  1. Sort subjects by nearest exam.
  2. For the first subject, evaluate all three actions. The other subjects not yet
     decided are set to `Rest`, so only workload that has actually been committed
     counts.
  3. Fix the chosen action as evidence and move on to the next subject.
  4. An action is skipped if the hours committed so far plus its hours would
     exceed the student's free hours today.

  In this way, the stress from earlier choices affects later ones. This is how
  the "several exams close together" scenario is handled.
- **Known limitation:** the greedy order can miss the best joint plan. Checking
  every combination of actions (3^S) is a possible extension.

## 6. Inference and utility (outline, finalized in Steps 5 and 7)

**Evidence:** all observed root variables.
**Queries:** `ExamSuccess_s`, `PredictedStress`, `SubjectReadiness_s`,
`CrammingRisk_s`, `FutureMastery_s_t`.
**Method:** Variable Elimination (pgmpy).

Proposed utility, with values still to be agreed by the team:

```
U = w_success · v(ExamSuccess_s) − w_stress · c(PredictedStress) − w_time · hours(action)
v: Low 0, Medium 60, High 100      c: Low 0, Medium 30, High 80
w_success = w_stress = 1, w_time = 2 per hour
```

Expected utility is a sum, and expectation splits over sums. So

`EU(a) = Σ P(ES | e, a)·v(ES) − Σ P(PS | e, a)·c(PS) − w_time·hours(a)`

The two outcomes can therefore be queried separately, without their joint
distribution. Weights are fixed before running scenarios, and they are never
tuned to produce a particular answer.

## 7. Data schema handed to Kinjal (learning inputs)

There are three tidy CSVs in `data/processed/`. All values are the state names
above. IDs link the rows across files.

| File | One row per | Columns |
|---|---|---|
| `topic_observations.csv` | student × day × subject × topic | `student_id, day, subject_id, topic_id, CurrentMastery, TopicDifficulty, StudyConsistency, SleepQuality, StudyAction, FutureMastery` |
| `subject_observations.csv` | student × day × subject | `student_id, day, subject_id, AvgTopicMastery, DaysToExam, SubjectDifficulty, SubjectReadiness, ExamSuccess` |
| `daily_observations.csv` | student × day | `student_id, day, CurrentStress, SleepQuality, AvailableStudyTime, PlannedWorkload, PredictedStress` |

**Generator requirements:**
- Use a fixed random seed.
- Sample children from their stated parents, never independently.
- Compute the deterministic columns with the rules in Section 4.3.
- Make sure every learned CPT's parent configurations each get more than 10 rows
  (target 20 or more).
- Label the data as **synthetic** everywhere it is used.

## 8. Open decisions for the team

1. The bin boundaries in Section 2.1.
2. The utility values and weights in Section 6.
3. The limits of 4 subjects and 5 topics per subject.
4. The data generator approach (synthetic, as the plan allows).
