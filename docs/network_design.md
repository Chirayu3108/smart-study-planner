# Network Design

This file is the **reference** for the network: variables, states, edges, and the
diagram. The reasons behind each choice are in
[`design_decisions.md`](design_decisions.md) (D1–D9). If the two files ever
disagree, `design_decisions.md` wins, and this file must be updated to match.

## 1. Structure in one paragraph

We build **one Bayesian Network per subject** (D2), all with the same structure
and the same learned CPTs. The student-level values are entered as evidence into
every subject's network. Topic-level nodes are repeated for each topic, with the
suffix `_T1`, `_T2`, and so on. Subjects are decided one at a time, nearest exam
first. Each later subject's `AvailableStudyTime` is the time still free after the
earlier subjects' sessions (D2, remaining-hours rule).

## 2. Variables (16 conceptual types)

| # | Variable | Level | States (in order) | Role |
|---|---|---|---|---|
| 1 | `StudyConsistency` | Student | Low, Medium, High | Evidence |
| 2 | `SleepQuality` | Student | Poor, Average, Good | Evidence |
| 3 | `CurrentStress` | Student | Low, Medium, High | Evidence |
| 4 | `AvailableStudyTime` | Student | Low, Medium, High | Evidence (hours still free, D2) |
| 5 | `DaysToExam` | Subject | VerySoon, Soon, Later | Evidence |
| 6 | `SubjectDifficulty` | Subject | Easy, Medium, Hard | Evidence |
| 7 | `StudyAction` | Subject | IntensiveStudy, LightReview, Rest | **Decision** (D4) |
| 8 | `SubjectMastery` | Subject | Low, Medium, High | Deterministic aggregation (D3) |
| 9 | `SubjectReadiness` | Subject | Low, Medium, High | Hidden, learned |
| 10 | `ExamSuccess` | Subject | Low, Medium, High | **Query**, learned |
| 11 | `CrammingRisk` | Subject | Low, Medium, High | Query |
| 12 | `TopicDifficulty` | Topic | Easy, Medium, Hard | Evidence |
| 13 | `CurrentMastery` | Topic | Low, Medium, High | Evidence |
| 14 | `FutureMastery` | Topic | Low, Medium, High | Hidden, learned |
| 15 | `PlannedWorkload` | Daily | Low, Medium, High | Deterministic (D5) |
| 16 | `PredictedStress` | Daily | Low, Medium, High | **Query**, learned |

Bin boundaries for the raw inputs are in D6. The intermediate `Agg_*` nodes in
the aggregation chain are helpers, not conceptual variables (D3).

**Graph nodes per subject network** with T topics: `13 + 3·T + max(0, T − 2)`.
For 3 topics, that is **23 nodes**.

## 3. Edges

| Parent | Child | Reason |
|---|---|---|
| `CurrentMastery_Ti` | `FutureMastery_Ti` | Current knowledge is the starting point. |
| `TopicDifficulty_Ti` | `FutureMastery_Ti` | Harder topics improve more slowly for the same effort. |
| `StudyConsistency` | `FutureMastery_Ti` | Regular studiers retain and build on material better. |
| `SleepQuality` | `FutureMastery_Ti` | Sleep supports memory consolidation. |
| `StudyAction` | `FutureMastery_Ti` | More study time today raises expected mastery. |
| `FutureMastery_Ti` (via `Agg_*` chain) | `SubjectMastery` | Deterministic rounded mean of topic mastery (D3). |
| `SubjectMastery` | `SubjectReadiness` | Knowing the topics is the main part of being ready. |
| `DaysToExam` | `SubjectReadiness` | More time left means more chances to prepare. |
| `SubjectDifficulty` | `SubjectReadiness` | Harder subjects need more mastery for the same readiness. |
| `SubjectReadiness` | `ExamSuccess` | Readiness drives the expected grade band. |
| `DaysToExam` | `CrammingRisk` | A close exam pushes toward cramming. |
| `SubjectReadiness` | `CrammingRisk` | Students who are not ready are more likely to cram. |
| `StudyConsistency` | `CrammingRisk` | Consistent studiers cram less. |
| `StudyAction` | `PlannedWorkload` | The chosen hours set today's load (D5). |
| `AvailableStudyTime` | `PlannedWorkload` | The same hours are a heavier load when little time is free (D5). |
| `PlannedWorkload` | `PredictedStress` | Heavier plans raise stress. |
| `CurrentStress` | `PredictedStress` | Stress carries over from today. |
| `SleepQuality` | `PredictedStress` | Poor sleep makes stress harder to manage. |

The first draft had an edge `AvailableStudyTime → PredictedStress`. It was
removed because available time already acts through `PlannedWorkload` (D5).

## 4. Diagram (one subject, 3 topics)

```mermaid
graph TD;
  StudyAction{{StudyAction}};
  CurrentMastery_Ti-->FutureMastery_Ti;
  TopicDifficulty_Ti-->FutureMastery_Ti;
  StudyConsistency-->FutureMastery_Ti;
  SleepQuality-->FutureMastery_Ti;
  StudyAction-->FutureMastery_Ti;
  FutureMastery_Ti-->SubjectMastery["SubjectMastery (Agg chain)"];
  SubjectMastery-->SubjectReadiness;
  DaysToExam-->SubjectReadiness;
  SubjectDifficulty-->SubjectReadiness;
  SubjectReadiness-->ExamSuccess;
  DaysToExam-->CrammingRisk;
  SubjectReadiness-->CrammingRisk;
  StudyConsistency-->CrammingRisk;
  StudyAction-->PlannedWorkload;
  AvailableStudyTime-->PlannedWorkload;
  PlannedWorkload-->PredictedStress;
  CurrentStress-->PredictedStress;
  SleepQuality-->PredictedStress;
```

`_Ti` stands for each topic (T1, T2, T3). The hexagon is the decision node.

**Why it is a DAG:** every edge points from inputs or the action toward outcomes,
and no outcome feeds back into an input. The decision process only sets
`StudyAction` as evidence and never adds edges. This is checked by a test when
the graph is built (Step 2).

## 5. CPDs at a glance

| Kind | Variables |
|---|---|
| **Learned** (Laplace, α = 1, D7) | `FutureMastery` (243 parent configurations), `SubjectReadiness` (27), `ExamSuccess` (3), `PredictedStress` (27) |
| **Deterministic** | `SubjectMastery` and the `Agg_*` chain (D3), `PlannedWorkload` (D5) |
| **Hand-specified** | Uniform priors for the root evidence variables, a uniform placeholder for `StudyAction` (D4), and `CrammingRisk` (could become a fifth learned CPT, D7) |

Every learned CPT is shared by all of its instances: every `FutureMastery_Ti`
uses the same table, learned from all topic rows.
