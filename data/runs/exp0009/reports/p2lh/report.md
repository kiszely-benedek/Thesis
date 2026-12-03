# EXP-0009 P2LH: the full graph against the agent and the cascade (exploratory)

Cutoff 120 s (acc@120); paired bootstrap 10000 resamples, seed 20261101, 95 % percentile CI. Rungs: H1g22, H3g22, H10g22, H30g22.

## Self-check against the registered X1

**PASS**: registered -0.2974 [-0.5015, -0.0920], recomputed over H1g22, H3g22, H10g22: -0.2974 [-0.5015, -0.0920].

## Arms per rung

| Rung | Arm | Scope | n | acc@cutoff [95% CI] | Uncut | Mean $/q x1000 | Median $/q x1000 |
|---|---|---|---|---|---|---|---|
| H1g22 | ctx-high | common | 56 | 0.946 [0.854, 0.982] | 0.946 | 2.733 | 2.613 |
| H1g22 | ctx-high | all | 56 | 0.946 [0.854, 0.982] | 0.946 | 2.733 | 2.613 |
| H1g22 | ag | common | 56 | 0.929 [0.830, 0.972] | 0.929 | 0.560 | 0.299 |
| H1g22 | ag | all | 56 | 0.929 [0.830, 0.972] | 0.929 | 0.560 | 0.299 |
| H1g22 | cascade_v4_iso | common | 56 | 0.911 [0.807, 0.961] | 0.911 | 0.878 | 0.542 |
| H1g22 | cascade_v4_iso | all | 56 | 0.911 [0.807, 0.961] | 0.911 | 0.878 | 0.542 |
| H1g22 | cyp | common | 56 | 0.732 [0.604, 0.830] | 0.732 | 0.528 | 0.484 |
| H1g22 | cyp | all | 56 | 0.732 [0.604, 0.830] | 0.732 | 0.528 | 0.484 |
| H3g22 | ctx-high | common | 59 | 0.898 [0.795, 0.953] | 0.898 | 4.817 | 4.564 |
| H3g22 | ctx-high | all | 61 | 0.902 [0.802, 0.954] | 0.902 | 4.831 | 4.571 |
| H3g22 | ag | common | 59 | 0.966 [0.885, 0.991] | 0.966 | 0.542 | 0.284 |
| H3g22 | ag | all | 61 | 0.967 [0.888, 0.991] | 0.967 | 0.589 | 0.287 |
| H3g22 | cascade_v4_iso | common | 59 | 0.949 [0.861, 0.983] | 0.949 | 0.681 | 0.531 |
| H3g22 | cascade_v4_iso | all | 61 | 0.934 [0.843, 0.974] | 0.934 | 0.685 | 0.555 |
| H3g22 | cyp | common | 59 | 0.831 [0.715, 0.905] | 0.831 | 0.507 | 0.458 |
| H3g22 | cyp | all | 61 | 0.820 [0.705, 0.896] | 0.820 | 0.517 | 0.460 |
| H10g22 | ctx-high | common | 64 | 0.750 [0.632, 0.840] | 0.750 | 15.950 | 15.504 |
| H10g22 | ctx-high | all | 68 | 0.735 [0.620, 0.826] | 0.735 | 15.982 | 15.539 |
| H10g22 | ag | common | 64 | 1.000 [0.943, 1.000] | 1.000 | 1.025 | 0.360 |
| H10g22 | ag | all | 68 | 0.985 [0.921, 0.997] | 0.985 | 1.211 | 0.376 |
| H10g22 | cascade_v4_iso | common | 64 | 0.922 [0.830, 0.966] | 0.922 | 1.014 | 0.557 |
| H10g22 | cascade_v4_iso | all | 68 | 0.882 [0.785, 0.939] | 0.882 | 1.016 | 0.566 |
| H10g22 | cyp | common | 64 | 0.797 [0.683, 0.877] | 0.797 | 0.531 | 0.516 |
| H10g22 | cyp | all | 68 | 0.765 [0.651, 0.850] | 0.765 | 0.561 | 0.521 |
| H30g22 | ctx-high | common | 64 | 0.719 [0.599, 0.814] | 0.719 | 89.083 | 88.581 |
| H30g22 | ctx-high | all | 72 | 0.750 [0.639, 0.836] | 0.750 | 89.026 | 88.575 |
| H30g22 | ag | common | 64 | 1.000 [0.943, 1.000] | 1.000 | 1.232 | 0.379 |
| H30g22 | ag | all | 72 | 0.986 [0.925, 0.998] | 0.986 | 1.314 | 0.379 |
| H30g22 | cascade_v4_iso | common | 64 | 0.969 [0.893, 0.991] | 0.969 | 1.296 | 0.579 |
| H30g22 | cascade_v4_iso | all | 72 | 0.944 [0.866, 0.978] | 0.944 | 1.240 | 0.579 |
| H30g22 | cyp | common | 64 | 0.875 [0.772, 0.935] | 0.875 | 0.582 | 0.521 |
| H30g22 | cyp | all | 72 | 0.861 [0.763, 0.923] | 0.861 | 0.595 | 0.521 |

## Full graph - agent

| Rung | Scope | Difference | n | Delta | 95% CI |
|---|---|---|---|---|---|
| H1g22 | common | ctx-high - ag | 56 | +0.01786 | [-0.07143, +0.10714] |
| H1g22 | all | ctx-high - ag | 56 | +0.01786 | [-0.07143, +0.10714] |
| H3g22 | common | ctx-high - ag | 59 | -0.06780 | [-0.15254, +0.01695] |
| H3g22 | all | ctx-high - ag | 61 | -0.06557 | [-0.14754, +0.00000] |
| H10g22 | common | ctx-high - ag | 64 | -0.25000 | [-0.35938, -0.15625] |
| H10g22 | all | ctx-high - ag | 68 | -0.25000 | [-0.35294, -0.14706] |
| H30g22 | common | ctx-high - ag | 64 | -0.28125 | [-0.39062, -0.17188] |
| H30g22 | all | ctx-high - ag | 72 | -0.23611 | [-0.34722, -0.13889] |

Trend over log10(sheets), common families, H1g22, H3g22, H10g22, H30g22: slope -0.2694 per log10(sheets), 95% CI [-0.3871, -0.1562].

## Full graph - cascade (kept apart from the agent comparison)

| Rung | Scope | Difference | n | Delta | 95% CI |
|---|---|---|---|---|---|
| H1g22 | common | ctx-high - cascade_v4_iso | 56 | +0.03571 | [-0.05357, +0.12500] |
| H1g22 | all | ctx-high - cascade_v4_iso | 56 | +0.03571 | [-0.05357, +0.12500] |
| H3g22 | common | ctx-high - cascade_v4_iso | 59 | -0.05085 | [-0.15254, +0.05085] |
| H3g22 | all | ctx-high - cascade_v4_iso | 61 | -0.03279 | [-0.13115, +0.06557] |
| H10g22 | common | ctx-high - cascade_v4_iso | 64 | -0.17188 | [-0.28125, -0.06250] |
| H10g22 | all | ctx-high - cascade_v4_iso | 68 | -0.14706 | [-0.26471, -0.04412] |
| H30g22 | common | ctx-high - cascade_v4_iso | 64 | -0.25000 | [-0.37500, -0.14062] |
| H30g22 | all | ctx-high - cascade_v4_iso | 72 | -0.19444 | [-0.30556, -0.08333] |

Trend over log10(sheets), common families, H1g22, H3g22, H10g22, H30g22: slope -0.2463 per log10(sheets), 95% CI [-0.3631, -0.1304].

## Deadlines and outcomes (all families)

| Rung | Arm | n | > 120 s | > 300 s | Not ANSWERED |
|---|---|---|---|---|---|
| H1g22 | ctx-high | 56 | 0 | 0 | 0 |
| H1g22 | ag | 56 | 0 | 0 | 1 |
| H1g22 | cascade_v4_iso | 56 | 0 | 0 | 0 |
| H1g22 | cyp | 56 | 0 | 0 | 0 |
| H3g22 | ctx-high | 61 | 0 | 0 | 0 |
| H3g22 | ag | 61 | 0 | 0 | 0 |
| H3g22 | cascade_v4_iso | 61 | 0 | 0 | 0 |
| H3g22 | cyp | 61 | 0 | 0 | 1 |
| H10g22 | ctx-high | 68 | 0 | 0 | 0 |
| H10g22 | ag | 68 | 0 | 0 | 0 |
| H10g22 | cascade_v4_iso | 68 | 0 | 0 | 0 |
| H10g22 | cyp | 68 | 0 | 0 | 0 |
| H30g22 | ctx-high | 72 | 0 | 0 | 0 |
| H30g22 | ag | 72 | 0 | 0 | 0 |
| H30g22 | cascade_v4_iso | 72 | 0 | 0 | 0 |
| H30g22 | cyp | 72 | 0 | 0 | 0 |

- **H1g22 ctx-high**: over 120 s: none; over 300 s: none; not answered: none
- **H3g22 ctx-high**: over 120 s: none; over 300 s: none; not answered: none
- **H10g22 ctx-high**: over 120 s: none; over 300 s: none; not answered: none
- **H30g22 ctx-high**: over 120 s: none; over 300 s: none; not answered: none

## Scopes

- **common** (16 families): CONNECTED, COUNT_IN_UNIT, CROSS_UNIT, FEEDING_UNITS, FLOW_PATH, INSTRUMENTS_OF_ITEM, LOOKUP_TYPE, LOOKUP_UNIT, LOOPS_NEAR_ITEM, LOOP_MEASURED_EQUIPMENT, NEIGHBOURS_DOWNSTREAM, NO_PATH, SAME_UNIT, UNANSWERABLE_TAG, UNITS_REACHED, VALVES_ON_PATH
- **all** (19 families): CONNECTED, COUNT_IN_UNIT, CROSS_UNIT, FEEDING_UNITS, FLOW_PATH, INSTRUMENTS_OF_ITEM, LOOKUP_TYPE, LOOKUP_UNIT, LOOPS_NEAR_ITEM, LOOP_ACTUATED_VALVE, LOOP_MEASURED_EQUIPMENT, NEIGHBOURS_DOWNSTREAM, NO_PATH, ROUTE_AVOIDING, SAME_UNIT, SHEETS_OF_TAG, UNANSWERABLE_TAG, UNITS_REACHED, VALVES_ON_PATH

## Arms or rungs not scored

none
