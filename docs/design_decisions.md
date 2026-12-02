# Design Decisions (Phase 1)

This document resolves the open design questions in
`PROJECT_CONTEXT.md` Section 4.3 that block the data schema, the data
generator and the planner. Each decision lists the reason, so either of us
can explain it in the presentation.

---

## D1. Variable count

`network_design.md` says "14 conceptual variables + 2 planning variables",
but the inventory lists **15** names (4 student + 5 subject + 4 topic + 2
planning). With the additions below (`SubjectMastery`), the model has
**16 conceptual variable types**.

"Conceptual variable type" means one row in the inventory. The number of
actual graph nodes is larger, because topic-level variables are repeated
for every topic (see D2). Reports and slides should always say which of
the two numbers they mean.

## D2. Multiple subjects and topics

**Decision:** Build **one Bayesian Network per subject**. Student-level
nodes are shared evidence (the same values are entered into every
subject's network). Topic-level nodes are repeated once per topic, with
the topic index as a suffix:

```
TopicDifficulty_T1, CurrentMastery_T1, FutureMastery_T1
TopicDifficulty_T2, CurrentMastery_T2, FutureMastery_T2
...
```

**Why:** One network for all subjects at once would multiply the graph
size and make inference and explanation harder. Per-subject networks
reuse the same structure and CPTs, and a student with any number of
subjects is handled by running the same model once per subject.

**Cross-subject workload (remaining-hours rule):** subjects are decided
one at a time, nearest exam first. For each subject, `AvailableStudyTime`
is set from the hours **still free** after the sessions already chosen for
earlier subjects that day (`max(0, free_hours - committed_hours)`, then
binned as in D6). So an intensive session for an early exam leaves less
time for the next subject, which raises its `PlannedWorkload` and
`PredictedStress` and can change its best action. In the data,
`AvailableStudyTime` has the same meaning: the free hours left when this
subject's action is chosen.

**Known limitation:** deciding greedily (one subject at a time) can miss
the best combined plan across all subjects. Trying every combination
(3^subjects) is a possible extension. The planner still checks that the
combined schedule fits in the student's available time.

## D3. Combining topics into subject readiness

**Problem:** "FutureMastery (all topics) -> SubjectReadiness" gives
`SubjectReadiness` a different number of parents for every subject, and
with 3+ topics its CPT becomes too large to learn.

**Decision:** Add an aggregation variable **`SubjectMastery`**
(`Low`, `Medium`, `High`): one deterministic node whose parents are all the
subject's topic `FutureMastery` nodes, set to their **exact rounded mean**:

```
FutureMastery_T1 ─┐
FutureMastery_T2 ─┼─> SubjectMastery
FutureMastery_T3 ─┘
```

- States are mapped to numbers `Low=0, Medium=1, High=2`, and
  `SubjectMastery = floor(mean + 0.5)` (computed with integers:
  `(2·total + n) // (2·n)`), e.g. [Medium, Low, Low] → 0.33 → Low.
- **Round halves up, not with Python's `round()`.** `round()` rounds
  halves to the nearest even number (`round(0.5) = 0`, `round(1.5) = 2`),
  so Low+Medium would give Low but Medium+High would give High. The
  generator and the model share one helper (`states.aggregate_mastery`).
- This CPT is **manually specified (deterministic)**, not learned, so its
  3^T columns need no data. Limit: **at most 6 topics per subject**
  (729 columns); `build_network` rejects more.
- **Why not a chain of 2-parent nodes?** An earlier version combined topics
  two at a time. Each step rounded, and the errors added up: compared with
  the exact mean, it was wrong for 4/27 combinations with 3 topics, 14/81
  with 4 and 58/243 (24%) with 5, and the answer depended on topic order.
  The single node is exact and simpler to explain.

Then: `SubjectMastery, DaysToExam, SubjectDifficulty -> SubjectReadiness`
(27 parent configurations, learnable).

The data generator uses exactly the same aggregation function, so the
training data and the model agree.

## D4. Study action semantics

**Decision:**
- `StudyAction` is chosen **per subject, per planning day**
  (`IntensiveStudy` = 5 h, `LightReview` = 1 h, `Rest` = 0 h). The same
  action node is a parent of every topic's `FutureMastery` in that
  subject.
- `StudyAction` is a **root node** (no parents) with a uniform
  placeholder CPD. During decision-making it is **always set as
  evidence**, once per action, and outcomes are queried for each.
  Because it has no parents, setting it as evidence is the same as
  choosing it (no back-door effects), so this is a valid way to compute
  `P(outcome | evidence, do(action))`.
- It is never treated as an observed fact about the student.
- In the synthetic data, the action is assigned **uniformly at random**,
  like a randomized experiment. This keeps the learned effect of the
  action on `FutureMastery` free of confounding.

## D5. Connecting stress to the decision

**Problem:** In the current graph, `StudyAction` has no path to
`PredictedStress`, so stress cannot change the chosen action.

**Decision:** Make `PlannedWorkload` depend on the action:

```
StudyAction, AvailableStudyTime -> PlannedWorkload
PlannedWorkload, CurrentStress, SleepQuality -> PredictedStress
```

`PlannedWorkload` means "planned study hours compared to available
hours". Its CPT is **deterministic** (manually specified):

| StudyAction    | Available: Low | Available: Medium | Available: High |
|----------------|----------------|-------------------|-----------------|
| Rest           | Low            | Low               | Low             |
| LightReview    | Medium         | Low               | Low             |
| IntensiveStudy | High           | High              | Medium          |

**Simplification:** remove the edge
`AvailableStudyTime -> PredictedStress`, because available time already
affects stress through `PlannedWorkload`. This shrinks the
`PredictedStress` CPT from 81 to 27 parent configurations.

`PredictedStress` must then appear in the utility function, so a heavy
plan for an already stressed student can lose to a lighter one.

## D6. Discrete states and bin boundaries

The same functions are used by the data generator, the loader and the
UI.

| Variable | Raw input | Low / first state | Medium / middle state | High / last state |
|---|---|---|---|---|
| `StudyConsistency` | days studied in last 7 | `Low`: 0–2 | `Medium`: 3–4 | `High`: 5–7 |
| `SleepQuality` | average hours slept per night | `Poor`: < 6 | `Average`: 6 to < 7.5 | `Good`: ≥ 7.5 |
| `CurrentStress` | self-rating 1–10 | `Low`: 1–3 | `Medium`: 4–6 | `High`: 7–10 |
| `AvailableStudyTime` | free hours today | `Low`: < 2 | `Medium`: 2 to < 5 | `High`: ≥ 5 |
| `DaysToExam` | whole days from today to exam | `VerySoon`: 0–3 | `Soon`: 4–10 | `Later`: ≥ 11 |
| `SubjectDifficulty`, `TopicDifficulty` | rating 1–5 | `Easy`: 1–2 | `Medium`: 3 | `Hard`: 4–5 |
| `CurrentMastery` | self-assessed or quiz % (0–100) | `Low`: < 50 | `Medium`: 50 to < 75 | `High`: ≥ 75 |

Edge cases:
- An exam whose date has passed (negative days) is **excluded** from
  planning, not binned.
- `AvailableStudyTime` of exactly 5 h is `High`, so a 5-hour intensive
  session only fits completely on a `High` day.
- Inputs outside the allowed range are rejected with an error.

All other variables (`FutureMastery`, `SubjectMastery`,
`SubjectReadiness`, `ExamSuccess`, `CrammingRisk`, `PlannedWorkload`,
`PredictedStress`) use `Low`, `Medium`, `High`.

## D7. Learned CPTs and data size

**Learned from data (4):**

| Variable | Parents | Parent configurations |
|---|---|---|
| `FutureMastery` | CurrentMastery, TopicDifficulty, StudyConsistency, SleepQuality, StudyAction | 243 |
| `SubjectReadiness` | SubjectMastery, DaysToExam, SubjectDifficulty | 27 |
| `ExamSuccess` | SubjectReadiness | 3 |
| `PredictedStress` | PlannedWorkload, CurrentStress, SleepQuality | 27 |

`CrammingRisk` can be a fifth learned CPT if the data allows it.
Manually specified: root priors, `PlannedWorkload`, the `SubjectMastery`
average, and the `StudyAction` placeholder.

**"More than 10 data points per parameter":** a child with 3 states has 2
free parameters per parent configuration. We interpret the rule as
**every parent configuration having more than 10 × 2 = 20 observations**,
and we target at least **30** for a safety margin. The coverage report
prints the minimum count for every learned CPT and fails if any
configuration is below 21.

`FutureMastery` is the hardest: 243 × 30 ≈ 7,300 topic rows minimum,
spread unevenly. The generator will produce about **20,000 topic rows**
and check the coverage, increasing the size if needed.

Laplace smoothing alpha: **1** (add-one), applied to every learned CPT.

## D8. Data files (observation unit)

One **observation** = one student, one subject, one planning day.

- `data/processed/subject_observations.csv`: one row per observation.
  Columns: `observation_id`, `student_id`, `subject_id`, the 4 student
  variables, `DaysToExam`, `SubjectDifficulty`, `StudyAction`,
  `PlannedWorkload`, `SubjectMastery`, `SubjectReadiness`, `ExamSuccess`,
  `CrammingRisk`, `PredictedStress`.
- `data/processed/topic_observations.csv`: one row per topic in an
  observation. Columns: `observation_id`, `topic_id`, `TopicDifficulty`,
  `CurrentMastery`, `FutureMastery`, plus the parent columns needed to
  learn `FutureMastery` (copied from the observation).

All synthetic files are marked synthetic in `docs/data_dictionary.md`
and in a comment line of the generator.

## D9. Interface between model and planner

The planner consumes only this result (it never opens pgmpy objects or
repeats inference). Shape, per subject:

```python
@dataclass
class SubjectDecision:
    subject_id: str
    evidence: dict[str, str]                           # what was observed
    posteriors: dict[str, dict[str, dict[str, float]]] # action -> variable -> state -> P
    expected_utility: dict[str, float]                 # action -> EU
    best_action: str                                   # argmax of expected_utility
```

`posteriors` must contain at least `ExamSuccess`, `PredictedStress`,
`SubjectReadiness` and `CrammingRisk` for each of the three actions.

Because of the remaining-hours rule (D2), the planner cannot receive all
decisions at once: each subject's `AvailableStudyTime` depends on the
sessions already chosen. The model therefore exposes **one function that
the planner calls once per subject**, nearest exam first:

```python
def decide_subject(subject_id: str, evidence: dict[str, str]) -> SubjectDecision: ...
```

`evidence` holds state names (not raw numbers), including the updated
`AvailableStudyTime` and one `TopicDifficulty_Ti` / `CurrentMastery_Ti`
pair per topic. The planner subtracts the chosen action's hours and
calls it again for the next subject.

Until the model exists, the planner is tested with a stand-in
`decide_subject` that is clearly labelled as a test fixture.

**Shared code:** state names are defined once, in `STATES` in
`src/smart_study_planner/bayesian_network/network.py`. The D6 bin
functions, `round_half_up`, the D3 `SubjectMastery` average, the D5 workload
table and the remaining-hours rule live in
`src/smart_study_planner/states.py`, which reads its state names from
`STATES`. The generator, the loader and the model all import from these
two files instead of keeping their own copies.

## D10. Utility function and action choice

**Agreed before running any scenarios.** These values must not be changed to
make a scenario give a particular answer.

```
EU(a) = Σ P(ExamSuccess=s | e, a)·v(s) − Σ P(PredictedStress=s | e, a)·c(s)
        − Σ P(CrammingRisk=s | e, a)·k(s) − 2·hours(a)
v (ExamSuccess):     Low 0,  Medium 60, High 100
c (PredictedStress): Low 0,  Medium 30, High 80
k (CrammingRisk):    Low 0,  Medium 20, High 50   (added 2026-12-02, see below)
time cost:           2 per study hour (5 h intensive, 1 h review, 0 h rest)
```

- **Cramming cost (added later).** The first version had no `k` term, so
  `CrammingRisk` never affected a decision and the model did not react to a
  close exam. A close exam raises cramming risk and studying lowers it, so
  this term makes a near exam more urgent. It also matches the project goal
  of minimizing last-minute cramming stress. Unlike `v` and `c`, it was added
  *after* we had seen results; the values were chosen once and not tuned.
  Cramming is one kind of stress, so it costs less than `PredictedStress`.

- A sum of one term per variable only needs each variable's marginal, not
  their joint distribution.
- High stress (80) costs almost as much as the best grade band is worth,
  so a heavy plan has to buy a real gain in success to win.
- **Ties** go to the action with fewer hours.
- **Fit check:** `decide_subject(..., free_hours=h)` reports EU for all three
  actions but only picks among those whose hours fit in `h` (Rest always
  fits). The planner passes the hours still free (D2). Without this, the
  model can recommend a 5-hour session on a day with less than 2 free hours:
  when current stress is already High, extra workload barely changes
  `PredictedStress` (it cannot rise above High), so the stress penalty is
  small. This was found by checking every evidence combination.
- Implemented in `src/smart_study_planner/decision/utility.py`.

---

## Graph (one subject, 3 topics)

```mermaid
graph TD;
StudyConsistency-->FutureMastery_Ti;
SleepQuality-->FutureMastery_Ti;
StudyAction-->FutureMastery_Ti;
TopicDifficulty_Ti-->FutureMastery_Ti;
CurrentMastery_Ti-->FutureMastery_Ti;
FutureMastery_Ti-->SubjectMastery["SubjectMastery (rounded mean)"];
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

(`_Ti` stands for each topic T1, T2, T3.) With 3 topics, one subject's
network has 22 nodes. The graph is acyclic: every edge points from
inputs/actions toward outcomes, and no outcome feeds back into an input.
