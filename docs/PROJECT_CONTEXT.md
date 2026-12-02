# COSC 329 Project Context --- Smart Study Planner

```{=html}
<!--
This file is the authoritative project brief for human contributors and AI coding assistants.
Update the status and decisions as implementation progresses. Do not invent grading weights.
-->
```
> **Purpose of this document:** Give every project
> contributor a complete, accurate understanding of the COSC 329 Smart
> Study Planner: its academic purpose, scope, requirements,
> architecture, deliverables, repository status, implementation plan,
> and working conventions.

**Project:** Smart Study Planner (also referred to in the original
proposal as the Bayesian Calendar)\
**Course:** COSC 329\
**Team:** Chirayu Ahuja and Kinjal Chandel\
**Repository:** <https://github.com/Chirayu3108/smart-study-planner>\
**Default branch:** `main`\
**Last project status review:** 2026-11-30\
**Document status:** Working project specification; update it when
decisions or implementation status change.

------------------------------------------------------------------------

## 1. Instructions for contributors

You are building with the team with a university course project, not building a
generic commercial productivity application. The central academic
requirement is a meaningful **Bayesian Network with learned conditional
probability distributions, probabilistic inference, and decision-making
using expected utility**. The calendar integration is also an explicit
part of the team's original project plan.

Before changing code:

1.  Read this document completely.
2.  Inspect the existing repository and current implementation. Do not
    assume that the status table below is still current if the code has
    changed.
3.  Read `docs/network_design.md` and compare it with the
    implementation.
4.  Preserve the course requirements in Section 3. Do not silently
    remove, replace, or water down them.
5.  Explain significant design choices and keep the implementation
    understandable to two undergraduate computer science students who
    must be able to explain it in a presentation.
6.  Prefer small, testable changes. Do not rewrite the whole project
    when a focused change is sufficient.
7.  Do not invent datasets, results, evaluation metrics, citations,
    assignment requirements, grading weights, or successful API
    integrations.
8.  Clearly label synthetic data and assumptions. Never present
    simulated observations as real student data.
9.  Do not hard-code the final answer to a scenario. Recommendations
    must be produced through the model and decision logic.
10. Keep this document, the README, and the actual implementation
    consistent.

When asked to implement a feature, first identify which requirement and
phase it belongs to, inspect relevant files, describe the intended
change briefly, implement it, and run relevant tests. Report what
changed, what was tested, and what remains incomplete. If a requirement
is ambiguous, state the ambiguity and propose a defensible
interpretation instead of silently guessing.

------------------------------------------------------------------------

## 2. Project overview

### 2.1 What is the project?

The Smart Study Planner is a Bayesian decision-support application that
helps a student decide how to prepare for multiple upcoming exams. It
considers academic information (subjects, topics, mastery, difficulty,
and exam dates) together with study habits and wellbeing-related factors
(study consistency, sleep quality, current stress, and available study
time).

The system represents uncertain relationships between these factors
using a **Bayesian Network**. It uses evidence about a student's current
situation to calculate posterior probabilities, then compares
alternative study actions using an expected-utility calculation. It can
use the selected action to help schedule study sessions in Google
Calendar.

The original proposal called the project **Bayesian Calendar**. The
current repository and product name are **Smart Study Planner**. These
names refer to the same COSC 329 project.

### 2.2 Problem being addressed

Students often have several subjects, topics, and deadlines competing
for limited study time. A simple timetable can distribute hours, but it
does not reason about uncertainty: a student may have low mastery in a
difficult topic, an exam may be close, or a heavy study plan may
increase stress.

This project explores whether a Bayesian Network can combine uncertain
academic and behavioural information to estimate likely outcomes and
support a better study decision.

### 2.3 Intended user workflow

A typical user workflow should be:

1.  Provide or load a student profile and study-habit evidence.
2.  Add multiple subjects, their exam dates and difficulty levels.
3.  Add topics within each subject, including topic difficulty and
    current mastery.
4.  Provide available study time and relevant current conditions.
5.  The system prepares evidence for the Bayesian Network.
6.  The network performs probabilistic inference (using Variable
    Elimination).
7.  The decision component evaluates the three required study actions
    using expected utility.
8.  The system selects or recommends the action with the highest
    expected utility.
9.  The planning/calendar component translates the selected action into
    study-session scheduling.
10. The system displays the recommendation, supporting probabilities,
    and a comprehensible explanation.

The application must make it possible to demonstrate how changing
evidence (for example, mastery, time until an exam, or stress) changes
the posterior probabilities and potentially changes the recommended
action.

### 2.4 Project scope decisions already made

These are decisions previously agreed by Chirayu and Kinjal:

-   **Scope:** Both exam preparation and daily habits/wellbeing factors.
-   **Recommendations:** Both study schedules/time allocation and study
    intensity/action.
-   **Subject structure:** Multiple subjects, each of which can contain
    multiple topics.
-   **Team size/option:** Two-person project option.
-   **Core method:** An expanded Bayesian Network, with CPT parameters
    learned from data for at least four variables.
-   **Decision method:** Compare three study actions using expected
    utility.
-   **Calendar:** Google Calendar API integration to read exam dates and
    schedule study sessions.

Do not turn the product into a single-subject toy example. A small
single-subject fixture can be used in a unit test, but the actual data
model and demonstration must support multiple subjects and multiple
topics.

------------------------------------------------------------------------

## 3. COSC 329 requirements and what must be demonstrated

The following requirements come from the team's saved COSC 329 project
plan. They are project requirements, not invented grading percentages.

### 3.1 Bayesian Network size and structure

-   Design and implement a Bayesian Network with **10 or more
    variables**.
-   Define and document the directed relationships between variables.
-   Ensure the graph is a valid directed acyclic graph (DAG).
-   Explain why each edge exists and what conditional dependency it
    represents.
-   Use the network to reason about a student's academic preparation and
    study-planning situation.
-   The design must support multiple subjects and topics.

### 3.2 Data and learned CPTs

-   Find an appropriate online student-performance dataset **or**
    simulate student data.
-   Clean and process the observations and save the resulting data as
    CSV.
-   Document the data source or, if synthetic, the data-generation
    method and assumptions.
-   Generate or collect **more than 10 data points per parameter being
    learned**, as stated in the team's project plan. Interpret this
    carefully at the CPT level: inspect the parent-state configurations
    for each learned conditional distribution and document sample
    counts. Do not assume that having 11 rows in the entire dataset is
    sufficient.
-   Learn CPT parameters from the data for **at least four variables**.
-   Apply **Laplace smoothing** to avoid zero-probability estimates for
    unobserved or rare configurations.
-   Validate that every learned CPT is normalized and that smoothing is
    applied consistently.
-   Explain which CPTs are learned and which are manually specified, and
    justify the distinction.

A synthetic dataset is acceptable under the team's plan, but it must be
transparently identified as synthetic. Synthetic data can demonstrate
the implementation; it does not establish that the model is empirically
validated on real students. Do not make real-world effectiveness claims
from simulated data.

### 3.3 Inference

-   Define query variables and evidence variables.
-   Implement probabilistic inference using **Variable Elimination**
    (pgmpy).
-   Calculate posterior probability distributions for relevant outcomes,
    including exam success and stress-related outcomes.
-   Demonstrate how posterior results change when evidence changes.
-   Explain the meaning of the probabilities and the difference between
    evidence and a query.

### 3.4 Decision-making and expected utility

The team's original plan explicitly requires three actions:

1.  **Intensive study:** a 5-hour study session.
2.  **Light review:** a 1-hour review.
3.  **Rest day:** no study session; prioritize rest.

The system must:

-   Define a utility function that balances exam success and stress.
-   Calculate expected utility for each available action using the
    Bayesian model's probability outputs.
-   Compare the actions and choose the action with the highest expected
    utility.
-   Explain the utility terms, weights, and assumptions.
-   Demonstrate that different student evidence can lead to different
    action choices.

`StudyAction` is conceptually a decision/action variable, not simply
another student-observed fact. The implementation must make the decision
semantics clear. If the chosen pgmpy representation uses an action node
in the Bayesian graph, document how the action is set as evidence for
each alternative and how its consequences are queried. Do not
accidentally treat the decision as an observed student characteristic.

A candidate utility formulation is:

`U(action, outcome) = w_success * success_value - w_stress * stress_cost - w_time * time_cost`

Expected utility is:

`EU(action) = Σ_outcomes P(outcome | evidence, action) * U(action, outcome)`

The team must select and justify the actual values and weights. The
formula above is a design pattern, not a finalized set of weights.
Utility should be calculated from probabilities and stated values, not
selected by hard-coded scenario rules.

### 3.5 Google Calendar integration

The original project plan requires:

-   Connect to Google Calendar using the Google Calendar API.
-   Read exam dates from the calendar.
-   Calculate time until upcoming exams.
-   Schedule study sessions based on the action selected by the decision
    component.
-   Demonstrate the integration with an authorized test Google
    account/calendar.

Use the Google libraries already listed in the project dependencies:
`google-api-python-client`, `google-auth`, and `google-auth-oauthlib`.

Security requirements: - Never commit `credentials.json`, `token.json`,
OAuth client secrets, access tokens, or refresh tokens. - Keep local
credentials outside version control and document setup instructions. -
Handle denied authorization and missing credentials gracefully. - Do not
create duplicate events on repeated runs; design an idempotent
event-creation strategy or clearly document how duplicates are
prevented. - Request only the Google Calendar scopes needed for the
required operations. - Do not claim calendar integration is complete
until reading and creating events have both been tested with an
authorized account.

### 3.6 Testing and scenario evidence

The team plan requires testing different student scenarios and exam
timelines, fixing bugs, and recording results with graphs or
screenshots.

At minimum, prepare scenarios such as:

-   A student with low topic mastery and an exam very soon.
-   A student with high mastery and an exam further away.
-   A student with limited available study time and high current stress.
-   A student with several subjects whose exams are close together.

For each scenario, record: - Input evidence. - Posterior
probabilities. - Expected utility for all three actions. - Selected
action and explanation. - Any generated calendar sessions. - What the
scenario demonstrates.

Do not cherry-pick only scenarios that make the system look good.
Include at least one limitation or surprising result and explain it.

------------------------------------------------------------------------

## 4. Bayesian Network design

### 4.1 Current documented conceptual variables

The repository's `docs/network_design.md` currently lists the following
variable inventory:

  -----------------------------------------------------------------------
  Level                               Variables
  ----------------------------------- -----------------------------------
  Student                             `StudyConsistency`, `SleepQuality`,
                                      `CurrentStress`,
                                      `AvailableStudyTime`

  Subject                             `DaysToExam`, `SubjectDifficulty`,
                                      `SubjectReadiness`, `ExamSuccess`,
                                      `CrammingRisk`

  Topic                               `TopicDifficulty`,
                                      `CurrentMastery`, `StudyAction`,
                                      `FutureMastery`

  Daily planning                      `PlannedWorkload`,
                                      `PredictedStress`
  -----------------------------------------------------------------------

**Important count discrepancy to resolve:** The current design document
says there are 14 conceptual variables plus 2 planning variables, but
the inventory above lists 15 names (4 student + 5 subject + 4 topic + 2
planning). Reconcile the count and update the design document. Do not
repeat the inconsistent count in reports or presentations.

These are conceptual variable types. When the model is instantiated for
multiple subjects and topics, there may be multiple instances of
topic-level and subject-level variables. Document how instance names are
created and how the reusable structure is represented.

### 4.2 Currently documented directed edges

The repository currently documents these relationships:

  -----------------------------------------------------------------------
  Parent                  Child                   Intended interpretation
  ----------------------- ----------------------- -----------------------
  `CurrentMastery`        `FutureMastery`         Existing knowledge
                                                  influences future
                                                  mastery.

  `TopicDifficulty`       `FutureMastery`         Harder topics may be
                                                  harder to master.

  `StudyConsistency`      `FutureMastery`         Consistency influences
                                                  learning progress.

  `SleepQuality`          `FutureMastery`         Sleep quality may
                                                  influence learning.

  `StudyAction`           `FutureMastery`         The selected study
                                                  action influences
                                                  future mastery.

  Topic `FutureMastery`   `SubjectReadiness`      Topic outcomes
  values                                          contribute to subject
                                                  readiness.

  `DaysToExam`            `SubjectReadiness`      Time remaining
                                                  influences readiness.

  `SubjectDifficulty`     `SubjectReadiness`      Subject difficulty
                                                  influences readiness.

  `SubjectReadiness`      `ExamSuccess`           Readiness influences
                                                  exam-success
                                                  probability.

  `DaysToExam`            `CrammingRisk`          A nearer exam can
                                                  increase cramming risk.

  `SubjectReadiness`      `CrammingRisk`          Readiness influences
                                                  cramming risk.

  `StudyConsistency`      `CrammingRisk`          Consistency influences
                                                  cramming risk.

  `CurrentStress`         `PredictedStress`       Existing stress
                                                  influences predicted
                                                  stress.

  `SleepQuality`          `PredictedStress`       Sleep quality
                                                  influences predicted
                                                  stress.

  `AvailableStudyTime`    `PredictedStress`       Available time
                                                  influences predicted
                                                  stress.

  `PlannedWorkload`       `PredictedStress`       Workload influences
                                                  predicted stress.
  -----------------------------------------------------------------------

This is the **existing documented design**, not a guarantee that every
edge or CPT has already been implemented or fully validated.

### 4.3 Design questions that must be resolved before finalizing CPTs

1.  **Multiple topics to subject readiness:** Define a mathematically
    and probabilistically defensible way to combine multiple topic
    mastery/future-mastery variables. Do not arbitrarily connect an
    undefined set of nodes. Consider a reusable per-topic model and a
    subject-level aggregation variable, or another clearly justified
    structure.
2.  **Multiple subjects:** Each subject needs its own exam
    date/days-to-exam, difficulty, readiness, exam-success and
    cramming-risk representation where applicable.
3.  **Multiple topic instances:** Each topic needs its own difficulty,
    current mastery, selected action (if action is topic-specific), and
    future mastery.
4.  **Action alternatives:** Represent the three required actions
    consistently and make clear whether the action is selected per
    topic, per subject, or per study-planning decision. The scope must
    remain manageable and demonstrable.
5.  **Stress branch:** Explain how predicted stress influences the
    utility calculation and the action decision. A disconnected
    prediction branch is not enough if stress is meant to affect the
    chosen action.
6.  **Planned workload:** Define how the proposed workload is calculated
    and what its discrete states mean.
7.  **Time variables:** Define sensible bins for days until an exam and
    available study time. Document bin boundaries and edge cases.
8.  **DAG validity:** Check that all edges form a DAG and that no
    circular dependency is introduced by the decision process.
9.  **Variable count:** Correct the 14-versus-15 discrepancy and state
    whether the count refers to conceptual variable types or
    instantiated graph nodes.

### 4.4 Candidate discrete states

The following are proposed starting states, not final approved states.
The team must review them and document exact meanings and bin
boundaries.

  Variable               Candidate states
  ---------------------- -----------------------------------------
  `StudyConsistency`     `Low`, `Medium`, `High`
  `SleepQuality`         `Poor`, `Average`, `Good`
  `CurrentStress`        `Low`, `Medium`, `High`
  `AvailableStudyTime`   `Low`, `Medium`, `High`
  `DaysToExam`           `VerySoon`, `Soon`, `Later`
  `SubjectDifficulty`    `Easy`, `Medium`, `Hard`
  `SubjectReadiness`     `Low`, `Medium`, `High`
  `ExamSuccess`          `Low`, `Medium`, `High`
  `CrammingRisk`         `Low`, `Medium`, `High`
  `TopicDifficulty`      `Easy`, `Medium`, `Hard`
  `CurrentMastery`       `Low`, `Medium`, `High`
  `StudyAction`          `IntensiveStudy`, `LightReview`, `Rest`
  `FutureMastery`        `Low`, `Medium`, `High`
  `PlannedWorkload`      `Low`, `Medium`, `High`
  `PredictedStress`      `Low`, `Medium`, `High`

If continuous input values are collected (for example, actual hours or
percentage mastery), define and test a discretization function. Use the
same discretization rules in data generation, inference, and the
interface.

### 4.5 CPT strategy

The project must contain a transparent mixture of:

-   **Learned CPTs:** At least four variables must have parameters
    estimated from the prepared CSV data, as required by the two-person
    project plan.
-   **Expert-/assumption-defined CPTs:** Remaining CPTs may be manually
    specified where appropriate, with clear reasoning and citations or
    explicit assumptions.

The team previously considered learning distributions for topic mastery
outcomes (for example, multiple topic instances such as `FutureMastery`
for Topic 1, Topic 2, and Topic 3), `SubjectReadiness`, `ExamSuccess`,
and `PredictedStress`. This is a candidate implementation strategy;
confirm the final four learned variables against the actual graph and
data schema before coding.

For every CPT: - State the child variable and parent variables. - List
the states and state ordering. - Explain the probability values or
learning method. - Confirm each conditional column/distribution sums to
1 within numerical tolerance. - Check that the learned data contains
adequate observations for parent-state combinations. - Apply Laplace
smoothing consistently and explain the alpha value. - Document
missing/rare configurations and the limitations of the data.

Avoid an enormous, sparse CPT. If the parent configuration space is too
large for the available observations, reconsider the variable states or
graph structure and document the trade-off rather than pretending the
estimates are reliable.

------------------------------------------------------------------------

## 5. Data plan

### 5.1 Data requirements

Create a reproducible dataset that supports: - Multiple students or
student scenarios. - Multiple subjects per student. - Multiple topics
per subject. - Student habit and wellbeing variables. - Exam timing and
subject difficulty. - Current and future mastery outcomes. - Study
actions and workload/stress outcomes needed by the model.

The original plan permits either an online dataset or simulated student
data. Decide which approach is feasible and document it. If combining a
real dataset with synthetic fields, clearly identify which fields are
observed, derived, or simulated.

### 5.2 Proposed data files

A possible initial structure is:

``` text
data/
├── raw/
│   └── source_data.csv
├── processed/
│   └── student_observations.csv
├── sample_students.json
├── sample_courses.json
└── sample_topics.json
```

The final structure may differ, but keep raw source data separate from
cleaned/model-ready data where applicable.

### 5.3 Data documentation

Create `docs/data_dictionary.md` containing: - Dataset source or
simulation method. - Number of observations. - Meaning and type of every
column. - Allowed values and state encoding. - Missing-value handling. -
Discretization rules. - Any derived variables. - Sampling assumptions
and limitations. - Which columns are used to learn each CPT. - Counts
for each learned CPT's parent-state configuration.

A synthetic generator should be deterministic when given a fixed random
seed, so the team can reproduce the same dataset. The generator must
encode plausible dependencies and avoid generating labels independently
of their stated causes. Document the assumptions and acknowledge that a
model trained on synthetic data can inherit the generator's assumptions.

------------------------------------------------------------------------

## 6. Expected system architecture

Keep the architecture modular and small enough for a two-person course
project.

### 6.1 Logical components

1.  **Data layer:** Load, validate, and represent student, subject,
    topic, and observation data.
2.  **Bayesian Network layer:** Build the graph and attach learned or
    defined CPDs.
3.  **Inference layer:** Accept evidence and calculate posterior
    distributions using Variable Elimination.
4.  **Decision/utility layer:** Evaluate the three required actions and
    select the highest expected-utility option.
5.  **Recommendation/planning layer:** Convert the selected decision
    into understandable recommendations and study-session plans.
6.  **Google Calendar integration:** Read exam dates and create study
    events with user authorization.
7.  **Presentation/UI layer:** Let the user inspect information, request
    recommendations, and see probabilities, explanations, and calendar
    results.
8.  **Testing/documentation:** Validate each layer and explain the model
    and its limitations.

### 6.2 Proposed technology stack

The original team plan and current repository support the following
stack:

  ----------------------------------------------------------------------------
  Area                    Technology                   Purpose / status
  ----------------------- ---------------------------- -----------------------
  Language                Python 3                     Main implementation
                                                       language.

  Environment/package     `uv`                         Project environment and
  manager                                              dependency management;
                                                       already initialized.

  IDE                     VS Code                      Development environment
                                                       used by the team.

  Bayesian Network        `pgmpy`                      Graphical model, CPDs,
                                                       parameter estimation,
                                                       and inference.

  Inference               Variable Elimination via     Required probabilistic
                          pgmpy                        query method.

  Data processing         `pandas`                     Read, clean, transform,
                                                       and save CSV data.

  Numerical operations    `numpy`                      Simulation, numerical
                                                       calculations, utility.

  Graph structure         `networkx`                   Graph checks and
                                                       visualization support.

  Visualization           `matplotlib`                 Network diagrams and
                                                       result plots.

  Calendar integration    Google Calendar API          Read exam events and
                                                       create study sessions.

  Authentication          `google-auth`,               OAuth authentication.
                          `google-auth-oauthlib`       

  Calendar client         `google-api-python-client`   Google API client.

  Date/time               Python `datetime`            Exam-time calculations
                                                       and event scheduling.

  Version control         Git and GitHub               Collaboration, history,
                                                       code sharing.

  UI (proposed)           Streamlit                    Lightweight Python
                                                       interface; confirm/add
                                                       only if used.

  Testing (proposed)      `pytest`                     Automated unit and
                                                       integration tests;
                                                       confirm/add.

  Data storage (initial   CSV/JSON                     Keep initial project
  proposal)                                            data simple; no
                                                       database is currently
                                                       required.
  ----------------------------------------------------------------------------

Do not add React, a separate web backend, a production database, Docker,
or external AI APIs unless the team explicitly decides they are needed.
They are not part of the current core requirements.

### 6.3 Existing dependency configuration

At the last repository review, `pyproject.toml` contained:

``` toml
[project]
name = "smart-study-planner"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.13"
dependencies = [
    "google-api-python-client>=2.202.0",
    "google-auth>=2.63.1",
    "google-auth-oauthlib>=1.5.0",
    "matplotlib>=3.11.2",
    "networkx>=3.7",
    "numpy>=2.5.5",
    "pandas>=3.1.1",
    "pgmpy>=1.1.2",
]
```

The project already uses `uv` and has a `uv.lock` file. Inspect the
current dependency versions before changing them. Add Streamlit and
pytest only if the team confirms those choices. Keep the lock file
synchronized with `pyproject.toml` using `uv`.

------------------------------------------------------------------------

## 7. Proposed repository structure

This is the target structure, not a claim that all files already exist.
Adjust it to the actual repository and avoid creating empty modules
without a clear purpose.

``` text
smart-study-planner/
│
├── data/
│   ├── raw/
│   ├── processed/
│   ├── sample_students.json
│   ├── sample_courses.json
│   └── sample_topics.json
│
├── docs/
│   ├── network_design.md
│   ├── architecture.md
│   ├── assumptions.md
│   ├── data_dictionary.md
│   ├── testing_results.md
│   └── project_context.md
│
├── src/
│   └── smart_study_planner/
│       ├── __init__.py
│       ├── config.py
│       │
│       ├── data/
│       │   ├── __init__.py
│       │   ├── loader.py
│       │   ├── models.py
│       │   └── preprocessing.py
│       │
│       ├── bayesian_network/
│       │   ├── __init__.py
│       │   ├── network.py
│       │   ├── cpds.py
│       │   ├── training.py
│       │   └── inference.py
│       │
│       ├── decision/
│       │   ├── __init__.py
│       │   └── utility.py
│       │
│       ├── recommendations/
│       │   ├── __init__.py
│       │   └── engine.py
│       │
│       ├── calendar/
│       │   ├── __init__.py
│       │   ├── auth.py
│       │   └── service.py
│       │
│       ├── scheduler/
│       │   ├── __init__.py
│       │   └── planner.py
│       │
│       └── visualization/
│           ├── __init__.py
│           └── network_plot.py
│
├── app/
│   └── dashboard.py
│
├── tests/
│   ├── test_data.py
│   ├── test_network.py
│   ├── test_cpds.py
│   ├── test_inference.py
│   ├── test_utility.py
│   └── test_calendar.py
│
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
├── README.md
└── PROJECT_CONTEXT.md
```

The team may simplify this layout if the implementation is smaller. Keep
clear separation between model construction, parameter learning,
inference, expected utility, calendar integration, and interface code.

------------------------------------------------------------------------

## 8. Functional requirements

Use these as implementation and acceptance criteria.

### FR-01: Student information

The application must accept or load the student's study-related
evidence, including study consistency, sleep quality, current stress,
and available study time.

### FR-02: Multiple subjects

The application must represent more than one subject for a student.

### FR-03: Multiple topics per subject

Each subject must contain multiple topics with topic-specific difficulty
and current mastery.

### FR-04: Exam dates

The application must obtain exam dates from Google Calendar or a clearly
identified test fixture, and calculate days remaining.

### FR-05: Bayesian model

The application must construct a valid Bayesian Network with at least 10
variables and documented edges.

### FR-06: Learned parameters

At least four variables must have CPT parameters learned from the CSV
observations, with Laplace smoothing and documented sample coverage.

### FR-07: Inference

The application must perform Variable Elimination and return posterior
probability distributions for defined query variables.

### FR-08: Action comparison

The application must evaluate intensive study (5 hours), light review (1
hour), and rest day.

### FR-09: Expected utility

The application must calculate and compare expected utility for all
three actions using a documented utility function that accounts for exam
success and stress.

### FR-10: Recommendation

The application must recommend the action with the highest expected
utility and show enough information for the student to understand why.

### FR-11: Calendar scheduling

The application must create study sessions in Google Calendar based on
the selected action and available schedule information.

### FR-12: Scenario evaluation

The team must test different evidence combinations and exam timelines
and record the results.

### FR-13: Reproducibility

Data generation, model training, and scenario tests should be
reproducible through documented commands and fixed seeds where
randomness is involved.

### FR-14: Documentation

The repository must explain setup, data, graph structure, CPT learning,
inference, utility, calendar authorization, tests, limitations, and
demonstration instructions.

------------------------------------------------------------------------

## 9. Non-functional requirements and quality standards

-   **Correctness:** Probability distributions must be valid and
    normalized. Graph structure must be a DAG.
-   **Explainability:** Display or report the evidence, posterior
    probabilities, action utilities, and reason for the selected action.
-   **Reproducibility:** A new team member should be able to set up the
    environment and reproduce the demonstration.
-   **Modularity:** Data processing, model logic, decision logic,
    calendar integration, and UI should not be tangled together.
-   **Security:** OAuth credentials and tokens must never be committed.
-   **Robustness:** Handle missing data, invalid states, absent calendar
    credentials, and API errors with useful messages.
-   **Maintainability:** Use clear names, type hints where helpful,
    small functions, and tests.
-   **Academic honesty:** Synthetic data, assumptions, and model
    limitations must be disclosed.
-   **Scope control:** Prioritize required probabilistic reasoning and
    calendar functionality over unnecessary product features or visual
    polish.

------------------------------------------------------------------------

## 10. Deliverables

The team's saved project plan explicitly identifies the following work
products. The final course submission instructions should be checked
against the instructor's latest announcement.

### 10.1 Code and implementation

-   Complete Python source code.
-   Bayesian Network with 10 or more variables.
-   Defined and learned CPTs, with at least four learned variables.
-   Laplace smoothing.
-   Variable Elimination inference.
-   Three-action expected-utility decision component.
-   Google Calendar integration that reads exam dates and creates study
    sessions.
-   Reproducible setup and run instructions.

### 10.2 Dataset

-   Cleaned CSV dataset.
-   Data source or simulation/generation script.
-   Documentation of fields, states, and assumptions.
-   Evidence that the learned CPTs have adequate observations per
    parameter/configuration.
-   Clear disclosure if data is synthetic.

### 10.3 Technical documentation/report

The report should explain: - Problem statement and objectives. -
Bayesian Network variables and graph structure. - Justification of edges
and assumptions. - Dataset source/generation and preprocessing. - Which
CPTs were learned and which were manually defined. - Laplace smoothing
and probability validation. - Inference queries, evidence, and Variable
Elimination. - Three actions and expected-utility formula/weights. -
Scenario results and interpretation. - Google Calendar integration. -
Limitations and possible improvements.

### 10.4 Presentation and demonstration

The saved plan specifies: - Presentation slides. - A Google Calendar
demonstration. - Final project presentation. - Results recorded using
graphs or screenshots.

The project timeline also records a presentation video due at the
beginning of class, followed by a project-voting period. Confirm exact
submission format, location, and deadline from the instructor's current
Canvas/course announcement.

### 10.5 Screenshots and evidence

Capture genuine screenshots/plots of: - The Bayesian Network graph. - A
representative learned CPT. - Probability validation or sample counts. -
Inference output. - Expected utility comparison for all three actions. -
At least two contrasting student scenarios. - Google Calendar exam
reading and created study sessions. - The final application workflow.

Do not fabricate screenshots or claim a feature works based only on code
that has not been executed.

------------------------------------------------------------------------

## 11. Marks and grading: what is known and what is not

**There is no verified numerical marking breakdown in the project-plan
document currently available to the team.** This file therefore does not
assign percentages or marks to individual features. The instructor's
official project rubric, assignment sheet, and latest Canvas
announcements are the authority for grading.

### 11.1 Confirmed requirements that should be treated as high priority

These are explicitly stated in the team's saved plan and should be
completed because they are part of the agreed project scope:

  -----------------------------------------------------------------------
  Requirement                         Evidence to prepare
  ----------------------------------- -----------------------------------
  Bayesian Network with 10+ variables Graph, variable inventory, edge
                                      explanations

  Expanded two-person project         Additional variables and a coherent
                                      model beyond a minimal example

  At least four learned CPTs          Training code, learned CPDs,
                                      dataset and parameter/sample-count
                                      evidence

  More than 10 data points per        Counts for parent-state
  learned parameter                   configurations and explanation

  Laplace smoothing                   Code, alpha choice, and
                                      before/after or validation evidence

  Variable Elimination                Inference code, query/evidence
                                      examples, posterior outputs

  Three study actions                 Explicit comparison of 5-hour
                                      study, 1-hour review, and rest day

  Expected utility                    Utility formula, weights, expected
                                      utility values, chosen action

  Google Calendar integration         Demonstration reading exam dates
                                      and creating study events

  Scenario testing                    Inputs, outputs,
                                      graphs/screenshots, interpretation

  Final report and presentation       Clear explanation of model, data,
                                      utility, results and limitations
  -----------------------------------------------------------------------

### 11.2 Likely evaluation dimensions --- not a confirmed rubric

Based on the explicit project requirements, the team should be ready to
demonstrate:

1.  **Model design and understanding:** Are variables, dependencies, and
    the DAG sensible and well explained?
2.  **Data and parameter learning:** Is there an appropriate dataset,
    reproducible processing, at least four learned CPTs, adequate sample
    coverage, and correct smoothing?
3.  **Probabilistic inference:** Is Variable Elimination used correctly,
    with meaningful evidence and queries?
4.  **Decision theory:** Are the three actions compared using a
    justified utility function and expected utility?
5.  **Integration and functionality:** Does the calendar workflow work
    and connect to the model's decision output?
6.  **Evaluation and reflection:** Are multiple scenarios tested,
    results interpreted, and limitations acknowledged?
7.  **Communication:** Can the team clearly explain the system in the
    report, slides, and demonstration?

These are planning priorities, **not official mark allocations**. Do not
tell the user that any one item is worth a specific number of marks
unless the official rubric confirms it.

### 11.3 What the team must verify

Before final submission, locate the official COSC 329 project
rubric/instructions and update this section with: - Total project
marks. - Exact mark categories and weights. - Required report/video/code
formats. - Submission platform and deadline. - Presentation and voting
requirements. - Any peer-voting or reflection component.

If the official rubric conflicts with this project plan, follow the
instructor's official rubric and document the change.

------------------------------------------------------------------------

## 12. Project phases and status as of 2026-12-01

Status reflects the repository at commit `44af020` (December 1, 2026).
Re-inspect the code before relying on this table. A phase is only marked
complete when its acceptance criteria in Section 13 pass.

| Phase | Work | Status | Evidence |
|---|---|---|---|
| 1. Repository setup | GitHub, Python/uv, dependencies, package structure | **Complete** | `src/` package, `uv.lock`, pytest; `main.py` is still the unused starter file |
| 2. Project/network design | Variables, states, edges, graph | **Complete** | `design_decisions.md` (D1–D10), `network_design.md` |
| 3. Data collection/generation | Synthetic generator, CSV, data dictionary | **Complete** | `data/generator.py` (seed 329), `data_dictionary.md`, `check_data` (every learned configuration ≥ 43 rows) |
| 4. Bayesian Network implementation | pgmpy graph and model validation | **Complete** | `bayesian_network/network.py`: one network per subject, 16 variable types, DAG tested for 1–6 topics |
| 5. CPT implementation/learning | Hand CPTs, 4 learned CPTs, Laplace smoothing | **Complete** | `cpds.py`, `training.py` (α = 1, `check_model()` passes, coverage report) |
| 6. Probabilistic inference | Evidence, queries, Variable Elimination | **Complete** | `inference.py`: plain-dict posteriors, evidence validated |
| 7. Expected utility/decisions | Three actions, utility, comparison | **Complete** | `decision/utility.py`: `decide_subject` (D9), utility values fixed in D10 |
| 8. Recommendations/planning | Plain-English explanations, study plan | **Complete** | `recommendations/engine.py`, `scheduler/planner.py` (nearest exam first, never over free hours) |
| 9. Google Calendar integration | OAuth, read exams, create study events | **Complete; screenshots pending** | Read and create tested on an authorized test account, second run made no duplicates (`testing_results.md` §5) |
| 10. UI and visualization | Dashboard, graph and results display | **Visualization done; UI not started** | Figures in `docs/figures/`; Streamlit chosen (one file, `app/dashboard.py`), not yet added |
| 11. Testing/evaluation | Unit, integration, scenario evidence | **Complete** | 217 tests pass (incl. end to end); four scenarios + sensitivity in `scenario_results.md`, interpreted in `testing_results.md` |
| 12. Report/presentation | Report, slides, video/demo | **Started** | README written; report, slides and video not started |

### 12.1 What exists in GitHub

Repository: <https://github.com/Chirayu3108/smart-study-planner>

At this review (`44af020`):

- **Model:** per-subject Bayesian Network (22 nodes for 3 topics), 4 learned
  CPTs (`FutureMastery`, `SubjectReadiness`, `ExamSuccess`, `PredictedStress`)
  with Laplace smoothing, Variable Elimination, expected-utility decision
  over the three required actions.
- **Data:** reproducible synthetic generator, clearly labelled synthetic;
  CSVs are regenerated locally (`data/processed/` is git-ignored).
- **Planning and calendar:** daily planner, plain-English explanations,
  Google Calendar exam reading and duplicate-free study-event sync.
- **Evidence:** 217 passing tests, scenario results and figures, real-account
  calendar test recorded.
- **Documentation:** README, design decisions, network design, data
  dictionary, calendar setup, testing results.

**Still to do before submission:**

1. Streamlit UI (`app/dashboard.py`).
2. Calendar screenshots (exam events, created study event, second run).
3. Report, slides and presentation video.
4. Delete or replace the starter `main.py`.
5. Section 11.3: find the official rubric and submission details.

This is a repository snapshot, not a permanent statement of status.
Contributors should inspect the current working tree and Git history
before deciding what is unfinished.

------------------------------------------------------------------------

## 13. Implementation roadmap

The order below respects the dependencies between the academic
requirements. Do not build a polished dashboard before the Bayesian
model and decision logic work.

### Phase 1 --- Finalize the design

**Tasks** - Review `docs/network_design.md`. - Resolve the
variable-count discrepancy. - Finalize variable states and
numeric-to-discrete mappings. - Finalize multiple-subject and
multiple-topic representation. - Resolve topic-to-subject readiness
aggregation. - Decide action-node semantics. - Ensure stress influences
expected utility. - Validate the graph is a DAG. - Identify the four or
more CPTs to learn. - Write assumptions and architecture documentation.

**Acceptance criteria** - Every variable has a definition, states, and
role. - Every edge has a documented reason. - Multiple subjects and
topics are supported by design. - The graph is acyclic. - The four
learned CPT targets and their data columns are identified. - Decision
and utility semantics are unambiguous.

### Phase 2 --- Build data and preprocessing

**Tasks** - Choose online or synthetic data approach. - Define the
dataset schema and data dictionary. - Create reproducible generator if
using synthetic data. - Generate enough observations for learned CPT
configurations. - Clean data and encode states. - Save model-ready
CSV. - Inspect class/configuration counts and missing values.

**Acceptance criteria** - Dataset loads successfully. - Values match the
documented states. - Data-generation or source method is reproducible
and documented. - Each learned CPT has documented sample coverage. - No
synthetic data is described as real.

### Phase 3 --- Implement the Bayesian Network

**Tasks** - Create the graph with pgmpy. - Add nodes and edges from the
approved design. - Check DAG validity. - Define CPDs for variables that
use specified probabilities. - Implement parameter learning for at least
four variables. - Apply Laplace smoothing. - Attach CPDs to the model. -
Run pgmpy model validation.

**Acceptance criteria** - Model construction runs from a documented
command. - Every node has a valid CPD. - CPDs are normalized. - Learned
and manually specified CPDs are identifiable. - The model passes
validation. - Tests catch missing nodes, invalid edges, invalid
probabilities, and incomplete CPDs.

### Phase 4 --- Implement inference

**Tasks** - Define evidence input format. - Define query variables. -
Implement Variable Elimination. - Return posterior distributions in a
stable, documented format. - Test baseline and changed-evidence
scenarios.

**Acceptance criteria** - Inference runs on the validated model. -
Returned distributions sum to 1. - Evidence is checked for valid
variable names and states. - At least two contrasting scenarios produce
interpretable outputs. - Inference code does not hard-code scenario
answers.

### Phase 5 --- Implement expected utility and decisions

**Tasks** - Finalize the three actions: 5-hour study, 1-hour review,
rest day. - Define the utility function balancing exam success and
stress. - Document the utility scale and weights. - For each action,
condition on that action and calculate relevant posterior outcomes. -
Calculate expected utility. - Select the highest-utility action. -
Explain the result.

**Acceptance criteria** - All three actions are evaluated for the same
evidence. - Each action has a calculated expected utility. - The chosen
action is the maximum expected-utility action. - Utility weights and
outcome values are documented. - Tests verify selection and edge
cases. - The decision is not a hard-coded if/else recommendation
pretending to be Bayesian inference.

### Phase 6 --- Recommendation and study planning

**Tasks** - Convert action and model output into a clear
recommendation. - Consider multiple subjects and topic priorities. -
Respect available study time and upcoming exams. - Produce a schedule or
session plan consistent with the selected action. - Explain the reason
for prioritization.

**Acceptance criteria** - More than one subject can be planned. - The
plan does not allocate more time than is available. - The recommendation
is traceable to model/decision outputs. - The selected action's duration
and meaning are respected.

### Phase 7 --- Google Calendar integration

**Tasks** - Configure Google Cloud project and Calendar API. - Set up
OAuth consent and credentials for local development. - Implement
authentication and token handling. - Read exam events and map them to
subjects. - Calculate days remaining. - Create study-session events
based on recommendations. - Prevent accidental duplicate event
creation. - Handle API failures and missing credentials.

**Acceptance criteria** - Authorized user can read exam dates. - Exam
events map to the correct subject. - Recommended study events can be
created. - Repeated runs do not unintentionally duplicate events. - No
credentials or tokens are committed. - Setup and authorization are
documented.

### Phase 8 --- User interface and visualizations

**Tasks** - Confirm Streamlit as the UI framework if the team chooses to
use a UI. - Build student/course/topic input or sample-data selection. -
Display upcoming exams and student evidence. - Display Bayesian Network
graph. - Display posterior distributions and expected utilities. -
Display selected action and explanation. - Display calendar scheduling
results.

**Acceptance criteria** - A user can complete a representative
end-to-end workflow. - UI values use the same validation and state
mappings as the model. - Probabilities are clearly labelled. - Errors
are understandable. - UI does not contain a second, inconsistent copy of
recommendation logic.

### Phase 9 --- Testing, evaluation, and documentation

**Tasks** - Add unit tests for data, model, inference, utility, and
calendar code. - Add integration test for the end-to-end flow using test
fixtures/mocks where appropriate. - Run multiple student scenarios. -
Record probabilities, utilities, selected actions, and calendar
results. - Produce graphs/screenshots. - Document limitations and
assumptions. - Complete README, report, slides, and demo/video.

**Acceptance criteria** - Tests pass and results are reproducible. - The
team can explain at least two contrasting scenarios. - Report describes
learned CPTs and smoothing. - Google Calendar demo is genuine. -
Documentation matches actual implementation. - Both team members can
explain the complete pipeline.

------------------------------------------------------------------------

## 14. Team responsibilities

The project has two contributors: Chirayu Ahuja and Kinjal Chandel. Both
must understand the overall system and be able to explain it.

A suggested division of implementation work is:

### Chirayu --- Bayesian model and probabilistic reasoning

Primary ownership: - Bayesian graph construction. - Variable/state
definitions in the model. - CPD definitions. - CPT parameter learning
and Laplace smoothing. - Variable Elimination inference. - Model
validation and network visualization.

Expected files (adjust to the final architecture): -
`bayesian_network/network.py` - `bayesian_network/cpds.py` -
`bayesian_network/training.py` - `bayesian_network/inference.py` -
`visualization/network_plot.py`

### Kinjal --- Data, planning, and integration support

Primary ownership: - Data schema and sample data. - Data
generation/cleaning/loading. - Data dictionary and sample scenarios. -
Recommendation/planning interfaces. - Study-session planning logic. -
Calendar integration support and integration tests.

Expected files (adjust to the final architecture): - `data/models.py` -
`data/loader.py` - `data/preprocessing.py` -
`recommendations/engine.py` - `scheduler/planner.py` -
`calendar/auth.py` - `calendar/service.py`

### Shared ownership

Both team members should: - Agree on graph structure, variable names,
states, and data schema before parallel coding. - Review the CPT
strategy and expected-utility function together. - Review each other's
changes. - Integrate and test the complete workflow. - Prepare report,
slides, screenshots, and demonstration. - Be able to explain the model,
learned parameters, inference, utility, and limitations.

**Integration contract:** Kinjal's planning code must consume a
documented inference/decision result interface. It must not reimplement
Bayesian inference or create a second set of hard-coded probabilities.
Chirayu's model code must expose stable, documented inputs and outputs
rather than requiring other modules to inspect internal pgmpy objects.

------------------------------------------------------------------------

## 15. Testing strategy

Use pytest if adopted by the team. Keep tests small and deterministic.

### Data tests

-   Valid sample data loads.
-   Required columns exist.
-   Values belong to allowed states.
-   Multiple subjects and topics are represented.
-   Missing/invalid values are handled.
-   Synthetic generation is reproducible with a fixed seed.

### Graph/model tests

-   All expected nodes and edges exist.
-   Graph is a DAG.
-   Every node has a CPD.
-   CPDs have the correct state cardinalities and parent order.
-   Probabilities are finite, nonnegative, and normalized.
-   Model validation succeeds.

### Learning tests

-   At least four target variables are learned from data.
-   Smoothing prevents unintended zero probabilities.
-   Parent-state configuration counts are reported.
-   Learned CPDs can be reproduced from the same dataset and
    configuration.

### Inference tests

-   Variable Elimination runs for documented queries.
-   Posterior distributions sum to 1.
-   Invalid evidence is rejected clearly.
-   Changing evidence changes results when the model structure and
    parameters imply it should.

### Decision tests

-   All three actions are evaluated.
-   Expected utility is calculated from posterior outcomes and utility
    values.
-   Maximum expected utility is selected.
-   Ties and invalid values are handled deterministically.
-   Increasing stress or changing mastery is tested in scenarios without
    assuming every change must always cause a particular result.

### Calendar tests

-   Calendar service can be tested with mocked API responses.
-   Exam dates are parsed correctly, including timezone-aware dates.
-   Event creation uses valid start/end times.
-   Duplicate prevention works.
-   Missing credentials and API errors produce useful messages.

### End-to-end tests

Use a known sample student with multiple subjects and topics. Verify the
complete chain:

`student evidence -> data validation -> Bayesian inference -> expected utility -> selected action -> study plan -> calendar event`

------------------------------------------------------------------------

## 16. Git and collaboration workflow

-   Use `main` as the stable branch.
-   Use focused feature branches for substantial parallel work (for
    example, `feature/data-pipeline`, `feature/bayesian-model`,
    `feature/calendar`).
-   Avoid both contributors editing the same file simultaneously without
    coordination.
-   Commit small, working changes with descriptive messages.
-   Pull before starting work and before pushing.
-   Do not commit `.venv/`, cache files, local environment files, OAuth
    credentials, or tokens.
-   Review diffs before merging.
-   Keep `uv.lock` synchronized with dependency changes.
-   Update this document's phase-status table when a phase is genuinely
    completed.

A phase is not complete just because files exist. Its acceptance
criteria must pass.

------------------------------------------------------------------------

## 17. Security and configuration

Use environment variables or a local ignored configuration file for
secrets. Provide a `.env.example` containing placeholder names only,
never real secrets.

The `.gitignore` should exclude at least:

``` gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.env
.env.*
!.env.example
credentials.json
token.json
*.token
.DS_Store
```

If Google OAuth credentials are downloaded locally, verify they are
ignored before the first commit. Do not paste tokens or secret contents
into issues, logs, screenshots, or AI prompts.

------------------------------------------------------------------------

## 18. Known risks and limitations

  -----------------------------------------------------------------------
  Risk                    Why it matters          Mitigation
  ----------------------- ----------------------- -----------------------
  Sparse CPT              Learned probabilities   Reduce state/parent
  configurations          may be unstable or      complexity,
                          undefined               collect/generate
                                                  adequate observations,
                                                  smooth, report counts

  Synthetic data bias     The model may reproduce Disclose synthetic
                          assumptions rather than source, document
                          real student behaviour  generator, avoid
                                                  real-world performance
                                                  claims

  Overcomplicated graph   Too many parents create Keep the DAG focused
                          huge CPTs and sparse    and justify every edge
                          data                    

  Ambiguous topic         Multiple topic outcomes Specify and test a
  aggregation             do not automatically    defensible aggregation
                          define subject          structure
                          readiness               

  Decision variable       Study action is chosen, Treat it explicitly as
  confusion               not passively observed  an action in
                                                  expected-utility
                                                  calculations

  Disconnected stress     Stress predictions      Include stress outcomes
  branch                  cannot influence        in utility and
                          decisions if not        demonstrate their
                          included in utility     effect

  Calendar permissions    OAuth setup can consume Test early with a
                          time and fail           dedicated authorized
                                                  account

  Duplicate calendar      Repeated runs may       Store event identifiers
  events                  create duplicate        or use a stable
                          sessions                idempotency strategy

  Time zones              Exam/session times may  Use timezone-aware
                          shift or be interpreted datetimes and test
                          incorrectly             boundary cases

  Too much UI work        Visual polish can       Complete model,
                          displace core academic  learning, inference,
                          requirements            utility, and calendar
                                                  first
  -----------------------------------------------------------------------

The project is a course prototype. It should not claim to diagnose
stress, predict actual grades with clinical/academic certainty, or
guarantee exam success. Probabilities are conditional on the model
structure, data, and assumptions.

------------------------------------------------------------------------

## 19. Definition of done

The project should be considered ready for final demonstration only when
all of the following are true. Ticked items were checked against the
repository at commit `44af020` (December 1, 2026); the evidence is in brackets.

-   [x] The approved network contains at least 10 variables and is a
    valid DAG. (16 variable types; `test_network.py` checks the DAG for 1–6 topics)
-   [x] The graph, variables, states, and edges are documented.
    (`network_design.md`, `design_decisions.md`, `docs/figures/bayesian_network.png`)
-   [x] Multiple subjects and multiple topics are supported.
    (one network per subject, 1–6 topics each; scenario SC4 plans three subjects)
-   [x] Dataset source or simulation method is documented.
    (`data_dictionary.md`: synthetic, rules and limitations)
-   [x] Model-ready CSV data is included or reproducibly generated.
    (`data/generator.py`, fixed seed 329)
-   [x] At least four CPTs are learned from the data.
    (`FutureMastery`, `SubjectReadiness`, `ExamSuccess`, `PredictedStress`)
-   [x] More than 10 data points per learned parameter are evidenced and
    documented. (every configuration ≥ 43 rows; `check_data`, `data_dictionary.md` §6)
-   [x] Laplace smoothing is implemented and explained.
    (α = 1 in `training.py`; exact values tested; side effect on rare cases in `testing_results.md` §4)
-   [x] Every CPD is validated and normalized. (`check_model()` and normalization tests)
-   [x] Variable Elimination inference works. (`inference.py`, `test_inference.py`)
-   [x] Three actions (5-hour study, 1-hour review, rest day) are
    compared. (`decision/utility.py`, EU reported for all three)
-   [x] Expected utility balances exam success and stress. (D10)
-   [x] The selected action is the maximum-expected-utility action.
    (among actions that fit the free hours; `test_utility.py`)
-   [x] Multiple student scenarios are tested and recorded.
    (four scenarios + sensitivity table in `scenario_results.md`, interpreted in `testing_results.md`)
-   [x] Google Calendar exam reading works with authorization.
    (real test account, `testing_results.md` §5)
-   [x] Study-session event creation works and duplicate behaviour is
    controlled. (real test account: second run created no duplicate)
-   [ ] The team has genuine screenshots/graphs/results.
    Graphs and results exist; calendar screenshots are still to be taken.
-   [ ] README setup and execution instructions work on both team
    members' computers. README is written; each team member still needs to
    run it from a fresh clone.
-   [ ] Report, slides, and presentation/demo are complete.
-   [ ] Both team members can explain the implementation and its
    limitations.

------------------------------------------------------------------------

## 20. Immediate next steps

As of December 1, 2026 the model, data, decision, planner, calendar and
testing work is complete (Section 12). The remaining work, in order:

1.  **Streamlit UI** (`app/dashboard.py`): one file that uses `plan_day`
    and the existing figures. It must not contain a second copy of the
    recommendation logic. Add `streamlit` with `uv add streamlit`.
2.  **Calendar screenshots:** the exam events, a created study event, and
    the second `--write` run showing no duplicates.
3.  **Fresh-clone check:** each team member follows the README from a new
    clone, then runs `uv run pytest` and the scenarios.
4.  **Tidy up:** delete or replace the starter `main.py`.
5.  **Rubric:** find the official COSC 329 rubric and submission details,
    and update Section 11.3.
6.  **Report, slides and video:** use `testing_results.md`,
    `scenario_results.md` and the figures in `docs/figures/`. Include at
    least one limitation (Section 3.6), for example SC1/SC4's "too late"
    result or the Laplace smoothing side effect.
7.  **Practice explaining:** both team members can walk through the
    pipeline, from evidence to network to expected utility to calendar,
    and its limitations.

------------------------------------------------------------------------

## 21. Source-of-truth and update policy

When sources disagree, use this order:

1.  Latest official COSC 329 assignment instructions, rubric, and
    instructor announcements.
2.  Explicit decisions made by Chirayu and Kinjal.
3.  This project context document.
4.  Existing implementation and repository documentation.
5.  Assistant-generated suggestions.

This document was assembled from the team's saved project plan, prior
project decisions, and a repository review dated November 30, 2026. The
exact numerical grading rubric was not available during preparation and
must be added only after verification.

Update this document whenever: - A phase changes status. - A variable,
edge, state, or CPT strategy is approved or changed. - The data source
or simulation method changes. - The utility formula or weights are
finalized. - The architecture or technology stack changes. - A course
requirement or grading detail is confirmed by the instructor.

**End of project context.**
