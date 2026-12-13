# Model checks

> **Generated** by `uv run python -m smart_study_planner.model_checks`. Do not edit by hand.
> Synthetic data (seed 329) and fictional students, today = 2026-11-30.

## 1. Accuracy of the learned CPTs

The data is simulated, so the true probabilities are known. Each error is the difference between a learned probability and the generator's probability.

| CPT | Mean error | Largest error |
|---|---|---|
| `FutureMastery` | 0.022 | 0.139 |
| `SubjectReadiness` | 0.019 | 0.111 |
| `ExamSuccess` | 0.005 | 0.011 |
| `PredictedStress` | 0.014 | 0.059 |

## 2. Changing only topic difficulty

The SC1 student (low mastery, exam in 2 days, 6 free hours). Only the difficulty of the three topics changes.

| Topics | EU Intensive | EU Light | EU Rest | Chosen |
|---|---|---|---|---|
| Easy | -7.3 | 0.5 | -23.2 | Light review (1 hour) |
| Medium | -13.7 | -12.6 | -29.0 | Light review (1 hour) |
| Hard | -18.5 | -22.8 | -30.7 | Intensive study (5 hours) |

## 3. Sensitivity of the decisions

One setting changes at a time. The table counts how many of the 10 decisions (four scenarios and four comparison students) then change.

| Change | Decisions changed | Which |
|---|---|---|
| Stress cost 25% lower | 1 | SC4 PHYS101: Light review (1 hour) |
| Stress cost 25% higher | 3 | SC1 COSC329: Light review (1 hour), SC4 COSC329: Light review (1 hour), SC4 PHYS101: Light review (1 hour) |
| Cramming cost 25% lower | 0 | none |
| Cramming cost 25% higher | 1 | SC4 PHYS101: Light review (1 hour) |
| Time cost 1 per hour instead of 2 | 1 | SC4 PHYS101: Light review (1 hour) |
| Time cost 3 per hour instead of 2 | 4 | SC1 COSC329: Light review (1 hour), SC4 COSC329: Light review (1 hour), SC4 PHYS101: Light review (1 hour), C1 COSC329: Light review (1 hour) |
| Laplace alpha 0.1 instead of 1 | 1 | SC4 PHYS101: Light review (1 hour) |
| Laplace alpha 5 instead of 1 | 3 | SC1 COSC329: Light review (1 hour), SC4 COSC329: Light review (1 hour), SC4 PHYS101: Light review (1 hour) |
