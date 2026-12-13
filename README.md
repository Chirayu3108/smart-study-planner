# Smart Study Planner

COSC 329 project by Chirayu Ahuja and Kinjal Chandel.

The planner helps a student decide how to prepare for several upcoming exams.
It uses a **Bayesian Network** to estimate the chance of a good exam result, of
high stress and of last-minute cramming, compares three actions with
**expected utility**, and puts the chosen study sessions and the exam dates into
**Google Calendar**. A **dashboard** in the browser shows the plan and why.

| Action | Study time |
|---|---|
| Intensive study | 5 hours |
| Light review | 1 hour |
| Rest day | none |

> **The training data is synthetic** (made by a program, not collected from
> real students). Results show how the model behaves under our assumptions,
> not how real students behave. See [docs/data_dictionary.md](docs/data_dictionary.md).

![One subject's Bayesian Network](docs/figures/bayesian_network.png)

## Project status

**Status: complete.** Every feature in our project plan works and is tested.

| Planned feature | Status | Code | How it is tested |
|---|---|---|---|
| Bayesian Network with 10+ variables (we have 16) | Done | `bayesian_network/network.py` | `test_network.py`, `test_network_plot.py` |
| Simulated student data, saved as CSV, 10+ data points per learned parameter | Done | `data/generator.py`, `data/check_data.py` | `test_generator.py`, `test_check_data.py` |
| Hand-written CPTs for the remaining variables | Done | `bayesian_network/cpds.py`, `states.py` | `test_cpds.py`, `test_states.py` |
| Four CPTs learned from data with Laplace smoothing | Done | `bayesian_network/training.py` | `test_training.py`, `test_model_checks.py` |
| Variable Elimination with query variables and evidence | Done | `bayesian_network/inference.py` | `test_inference.py` |
| Three actions, utility function, best action by expected utility | Done | `decision/utility.py` | `test_utility.py` |
| Google Calendar: read exam dates, schedule sessions | Done | `calendar/`, `scheduler/planner.py` | `test_calendar.py`, `test_study_events.py`, `test_planner.py`, `test_end_to_end.py`, and by hand on a test account |
| Different student scenarios and exam timelines | Done | `scenarios.py`, `model_checks.py` | `test_scenarios.py`, `test_model_checks.py` |
| Results as graphs and screenshots | Done | `docs/figures/` | |
| *Extra:* dashboard | Done | `app/dashboard.py` | `test_dashboard.py` |
| *Extra:* plain-English explanations | Done | `recommendations/engine.py` | `test_engine.py` |

Code paths are inside `src/smart_study_planner/`, except `app/` and `docs/`.

### Known issues

No failing tests. These are the problems we know about:

- **The sample exam dates are fixed** (2 to 18 December 2026). After a date
  passes, the planner and the dashboard treat that exam as over, and a student
  with no exams left gets "No upcoming exams". To try the planner later, set
  new exam dates under *Change the inputs* in the dashboard, or edit
  `exam_date` in `data/sample_students.json`. The tests, scenarios and *Compare
  students* use a fixed day (30 November 2026), so they always work.
- **Sessions can overlap other events.** The planner does not check what is
  already in the calendar.
- **Old training data is not detected.** If `generator.py` changes, run step 1
  below again, or the planner keeps using the old CSV files.

## How it works

1. **Student data** (`data/sample_students.json`): study habits, sleep, stress,
   free hours today, and each subject's topics, difficulty and exam date.
2. **Exam dates** can be read from Google Calendar (events titled `EXAM: <subject>`).
3. Raw numbers are turned into states such as Low / Medium / High (`states.py`).
4. **One Bayesian Network per subject**. Four of its probability tables are
   learned from the synthetic data with Laplace smoothing.
5. **Variable Elimination** gives the chance of each exam result, stress level
   and cramming risk for each of the three actions.
6. **Expected utility** weighs a good exam result against stress, cramming and
   time, and picks the best action that fits in the free time. A close exam
   makes studying today more worth it.
7. Subjects are decided **nearest exam first**; each one gets the hours still free.
8. The plan becomes timed study sessions (starting at 6 pm, or earlier so they
   finish by 11 pm), with a plain-English explanation for each subject.
9. The sessions, and the exam dates as red all-day events, can be added to
   **Google Calendar**, without duplicates.

The design and the reasons behind it are in
[docs/design_decisions.md](docs/design_decisions.md) and
[docs/network_design.md](docs/network_design.md).

## Setup

You need [uv](https://docs.astral.sh/uv/) installed. Python 3.13 is installed by uv if needed.

```bash
git clone https://github.com/Chirayu3108/smart-study-planner.git
cd smart-study-planner
uv sync                      # creates .venv and installs everything
```

Run `uv sync` again after every `git pull`.

## Run it

All commands are run from the `smart-study-planner/` folder.

```bash
# 1. Make the synthetic training data (writes data/processed/, not in git)
uv run python -m smart_study_planner.data.generator

# 2. Check there is enough data for every probability table
uv run python -m smart_study_planner.data.check_data

# 3. Print today's study plan for the sample students
uv run python -m smart_study_planner.scheduler.planner

# 4. Run all the tests
uv run pytest
```

Steps 1 and 2 only need to be run once (and again if the generator changes).
The generator uses a fixed seed, so everyone gets exactly the same data.

### Other commands

| Command | What it does |
|---|---|
| `uv run python -m smart_study_planner.scenarios` | Runs the test scenarios and writes `docs/scenario_results.md` and `docs/figures/scenario_eu.png` |
| `uv run python -m smart_study_planner.model_checks` | Checks the accuracy of the learned tables, the effect of topic difficulty and the sensitivity to the utility weights; writes `docs/model_checks.md` |
| `uv run python -m smart_study_planner.bayesian_network.network_plot` | Redraws `docs/figures/bayesian_network.png` |

## Dashboard

```bash
uv run streamlit run app/dashboard.py     # needs step 1 above first
```

It opens in your browser at http://localhost:8501. Keep the terminal open
while you use it. After changing any code, stop it with Ctrl+C and start it
again.

| Tab | What you can do |
|---|---|
| **Welcome** | See what the planner does and how it decides |
| **Plan your study** | Pick a student and a day (today or later). Under *Change the inputs* move the sliders for habits, stress, free hours, each topic's mastery and difficulty, and each exam date: the plan updates at once. See the timeline and why each subject got its action. Read exam dates from Google Calendar and add the plan to it |
| **Statistics** | *This student*: summary numbers and charts for the student set up in *Plan your study*. *Compare students*: four kinds of student with the same exam (struggling, steady, advanced, overwhelmed) get different plans |

![Dashboard welcome tab](docs/figures/dashboard_welcome.png)

## Testing

`uv run pytest` runs 237 automated tests. They need no Google account (the
calendar is faked) and no CSV files (the data is generated in memory).

| What we test | Passes when |
|---|---|
| Code | All 237 tests pass |
| Training data | Every combination of parent states has at least 21 rows, which is more than 10 per parameter (smallest: 43) |
| Learned tables | Mean error against the generator's true probabilities is under 0.03, and no single error is over 0.15 |
| Behaviour | Scenarios and student types get the expected actions, and harder topics lead to more study |
| Google Calendar | Exams are read, sessions are added, and a second run adds no duplicates |

**Data used:** the training CSVs are recreated exactly by step 1 above and
described in [docs/data_dictionary.md](docs/data_dictionary.md). The test
students are in [data/](data/). Results:
[testing_results.md](docs/testing_results.md),
[scenario_results.md](docs/scenario_results.md) and
[model_checks.md](docs/model_checks.md).

## Google Calendar (optional)

Everything above works without Google. To connect a calendar, follow
[docs/calendar_setup.md](docs/calendar_setup.md) once (about 20-30 minutes,
with a test Google account). Then:

```bash
# Check the connection: lists the exams found (read only)
uv run python -m smart_study_planner.calendar.check_calendar

# Plan today using the calendar's exam dates (read only)
uv run python -m smart_study_planner.scheduler.planner --calendar

# Add today's study sessions to the calendar
uv run python -m smart_study_planner.calendar.study_events            # dry run: shows what it would do
uv run python -m smart_study_planner.calendar.study_events --write    # really adds them
```

`study_events` uses sample student S1; add `--student S2` for the other one.

The dashboard can do the same from *Plan your study*: tick **Use exam dates
from Google Calendar**, then **Preview changes** and **Add sessions to my
calendar**. It also adds each exam date as a red all-day `EXAM:` event.

Running it again does not create duplicates: it keeps, moves or removes only
the events it created itself. Events you made yourself (including your own
`EXAM:` events) are never changed. Both ways were tried on a test Google
account; see [docs/testing_results.md](docs/testing_results.md).

**Never commit `credentials.json` or `token.json`.** Both are in `.gitignore`.

## Project structure

```text
data/
  sample_students.json       two fictional students for demos
  scenario_students.json     students for the test scenarios
  compare_students.json      four kinds of student for the dashboard's Statistics tab
  processed/                 generated training data (not in git)
docs/                        design, data dictionary, calendar setup, test results
  figures/                   network diagram, scenario chart, screenshots
src/smart_study_planner/
  states.py                  raw numbers -> states, shared rules
  data/                      student classes, loader, evidence, generator, data check
  bayesian_network/          graph, hand-written and learned tables, inference, plot
  decision/utility.py        expected utility and the choice of action
  recommendations/engine.py  plain-English explanations
  scheduler/planner.py       today's plan and session times
  calendar/                  Google login, reading exams, adding study sessions
  scenarios.py               test scenarios and results
  model_checks.py            accuracy, topic difficulty and sensitivity checks
app/dashboard.py             Streamlit dashboard (Welcome, Plan your study, Statistics)
tests/                       pytest tests (Google Calendar is faked in tests)
```

## Documentation

| File | Contents |
|---|---|
| [docs/report/](docs/report/) | Final report (Word) |
| [docs/design_decisions.md](docs/design_decisions.md) | Every design choice (D1-D10) and why |
| [docs/network_design.md](docs/network_design.md) | Variables, states, edges, diagram |
| [docs/data_dictionary.md](docs/data_dictionary.md) | How the synthetic data is made, every column, limitations |
| [docs/calendar_setup.md](docs/calendar_setup.md) | Connecting Google Calendar |
| [docs/scenario_results.md](docs/scenario_results.md) | Numbers from the test scenarios (generated) |
| [docs/model_checks.md](docs/model_checks.md) | Accuracy, topic difficulty and sensitivity results (generated) |
| [docs/testing_results.md](docs/testing_results.md) | What the tests and scenarios show, and limitations |

## Limitations

- The model learns the rules we wrote into the synthetic data generator, so its
  probabilities are only as good as those assumptions.
- Subjects are decided one at a time (nearest exam first), which can miss a
  better combined plan.
- The planner plans one day at a time.
- See `docs/testing_results.md` for surprising results we found, such as the
  model choosing rest for a student with very hard topics, low mastery and poor
  study or sleep habits, and for what we changed after the first results.

## Team

- **Chirayu Ahuja:** Bayesian Network, learned probability tables, inference,
  expected utility, network figure, scenarios, first version of the dashboard.
- **Kinjal Chandel:** shared state rules, student data and loader, synthetic
  data generator and data check, recommendations, planner, Google Calendar,
  dashboard tabs, calendar buttons and statistics.
