Base values of case pass F2 `[computed, prototypes/p03_house3_runs.py]`:

| output | base value | unit |
|---|---|---|
| separating force `force_n` | 1.8433e+06 | N |
| torque per work roll | 541.31 | N m |
| motor power `motor_power_w` | 61317 | W |
| forward slip | 0.30787 | 1 |
| oil film `film_thickness_m` | 8.893e-08 | m |
| closure friction `computed_friction_coefficient` | 0.065455 | 1 |
| strip temperature rise | 26.063 | K |
| strip exit temperature `exit_temperature_k` | 339.21 | K |
| computed strip heat share | 0.21016 | 1 |
| coil hottest point after 24 h | 310.88 | K |
| thermal crown `thermal_crown_m` | 5.3163e-06 | m |
| roll surface excess temperature | 7.1562 | K |
| strip crown, pointwise | 1.7859e-08 | m |
| strip crown, kernel | 1.3925e-07 | m |
| edge drop, pointwise | 5.4864e-09 | m |
| edge drop, kernel | 4.2589e-08 | m |
| kiss force, pointwise | 5.0661e+05 | N |
| kiss force, kernel | 5.1322e+05 | N |
| screw load, pointwise | 2.3519e+06 | N |
| low-order flatness (order 2), pointwise | 159.44 | I-units |
| low-order flatness (order 2), kernel | 1246.2 | I-units |
| bending for a flat low-order profile, pointwise | 3.0267e+05 | N per chock |
| bending for a flat low-order profile, kernel | 3.0569e+05 | N per chock |
| roll-surface gap outside the strip (open-gap model) | -0.00010851 | m |
| kiss stiffness, pointwise | 1.3987e+11 | N/m |
| share of a load step reaching the strip | 0.68273 | 1 |
| crown heredity coefficient, pointwise | 0.98753 | 1 |
| crown heredity coefficient, kernel | 0.97751 | 1 |
| margin to the force limit | 0.69125 | fraction |
| margin to the power curve | 0.90567 | fraction |
| margin to the roll speed limit | 0.69416 | fraction |
| margin to the entry reel maximum | 0.68588 | fraction |
| margin to the exit reel minimum | -0.51616 | fraction |
| chatter critical speed without bite damping | 4.6717 | m/s |
| speed-consistent chatter critical speed | 17.62 | m/s |
| gauge response to entry tension (position control) | -2.0289e-14 | m/Pa |
| entry tension ripple per revolution | 1.0768e+05 | Pa |

**A1. Set-up values, relative steps. Cells: E at the smaller step / at the larger step (per cent per per cent); rows marked "abs": change of the output per 100 % of the input.**

| output | mode | exit gauge of this pass (the product gauge) | exit speed | exit speed, friction following the closure | entry tension | exit tension | oil viscosity | oil viscosity, friction following the closure | spray coefficient | work roll radius | roll roughness Rq | roll roughness Rq, friction following the closure |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | -2.94 / -2.96 | 0 / 0 | -1.47 / -1.47 | -0.127 / -0.127 | -0.428 / -0.428 | 0 / 0 | -1.47 / -1.47 | 0 / 0 | +2.16 / +2.16 | 0 / 0 | +0.529 / +0.529 |
| torque per work roll | E | -2.17 / -2.16 | 0 / 0 | -0.693 / -0.692 | -0.0638 / -0.0638 | -0.116 / -0.116 | 0 / 0 | -0.693 / -0.692 | 0 / 0 | +1.47 / +1.47 | 0 / 0 | +0.249 / +0.249 |
| motor power `motor_power_w` | E | -1.53 / -1.52 | +1 / +1 | +0.481 / +0.481 | -0.00964 / -0.00964 | -0.141 / -0.141 | 0 / 0 | -0.519 / -0.519 | 0 / 0 | +0.299 / +0.299 | 0 / 0 | +0.187 / +0.187 |
| forward slip | E | -2.69 / -2.69 | 0 / 0 | -0.737 / -0.737 | -0.23 / -0.23 | +0.108 / +0.108 | 0 / 0 | -0.737 / -0.737 | 0 / 0 | +0.743 / +0.743 | 0 / 0 | +0.265 / +0.265 |
| oil film `film_thickness_m` | E | +1.54 / +1.55 | +1 / +1 | +1.1 / +1.1 | +0.0987 / +0.0987 | -0.0142 / -0.0142 | +1 / +1 | +1.1 / +1.1 | 0 / 0 | +0.402 / +0.402 | 0 / 0 | -0.035 / -0.035 |
| closure friction `computed_friction_coefficient` | E | -0.482 / -0.483 | -0.312 / -0.312 | -0.343 / -0.343 | -0.0308 / -0.0308 | +0.00443 / +0.00444 | -0.312 / -0.312 | -0.343 / -0.343 | 0 / 0 | -0.126 / -0.126 | +0.112 / +0.112 | +0.123 / +0.123 |
| strip temperature rise | E | -2.5 / -2.49 | 0 / 0 | -0.512 / -0.511 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | 0 / 0 | +0.295 / +0.295 | 0 / 0 | +0.184 / +0.184 |
| strip exit temperature `exit_temperature_k` | abs, K | -65.1 / -64.9 | 0 / 0 | -13.3 / -13.3 | -3.69 / -3.69 | +0.174 / +0.175 | 0 / 0 | -13.3 / -13.3 | 0 / 0 | +7.68 / +7.68 | 0 / 0 | +4.81 / +4.8 |
| computed strip heat share | E | +1.78 / +1.79 | +0.591 / +0.591 | +0.856 / +0.856 | +0.0359 / +0.0359 | +0.0857 / +0.0857 | +0.166 / +0.166 | +0.431 / +0.431 | 0 / 0 | -0.461 / -0.461 | 0 / 0 | -0.0952 / -0.0952 |
| coil hottest point after 24 h | abs, K | -23.1 / -23.1 | 0 / 0 | -4.14 / -4.13 | -1.14 / -1.14 | +0.054 / +0.0541 | 0 / 0 | -4.14 / -4.13 | 0 / 0 | +2.38 / +2.38 | 0 / 0 | +1.49 / +1.49 |
| thermal crown `thermal_crown_m` | E | -1.5 / -1.49 | +1 / +1 | +0.488 / +0.488 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | -0.988 / -0.99 | +0.281 / +0.281 | 0 / 0 | +0.184 / +0.184 |
| roll surface excess temperature | E | -1.5 / -1.49 | +1 / +1 | +0.488 / +0.488 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | -0.968 / -0.97 | -0.706 / -0.706 | 0 / 0 | +0.184 / +0.184 |
| strip crown, pointwise | E | +2.58 / +2.59 | -0.07 / -0.07 | +0.953 / +0.954 | +0.0203 / +0.0203 | +0.164 / +0.164 | 0 / 0 | +1.02 / +1.02 | +0.0883 / +0.0885 | -1.72 / -1.72 | 0 / 0 | -0.368 / -0.368 |
| strip crown, kernel | E | +4.28 / +4.28 | -0.0694 / -0.0694 | +1.46 / +1.46 | -0.181 / -0.181 | +0.786 / +0.786 | 0 / 0 | +1.53 / +1.53 | +0.0877 / +0.0879 | -2.98 / -2.98 | 0 / 0 | -0.551 / -0.551 |
| edge drop, pointwise | E | +3.62 / +3.64 | -0.392 / -0.392 | +0.932 / +0.933 | +0.088 / +0.088 | +0.179 / +0.179 | 0 / 0 | +1.32 / +1.33 | +0.432 / +0.433 | -2.3 / -2.31 | 0 / 0 | -0.477 / -0.477 |
| edge drop, kernel | E | +5.29 / +5.31 | -0.391 / -0.391 | +1.43 / +1.43 | -0.113 / -0.113 | +0.797 / +0.797 | 0 / 0 | +1.82 / +1.83 | +0.43 / +0.431 | -3.55 / -3.55 | 0 / 0 | -0.657 / -0.656 |
| kiss force, pointwise | E | -4.38 / -4.42 | -0.276 / -0.276 | -2.44 / -2.44 | -0.165 / -0.165 | -0.66 / -0.661 | 0 / 0 | -2.16 / -2.16 | +0.255 / +0.255 | +3.07 / +3.08 | 0 / 0 | +0.777 / +0.777 |
| kiss force, kernel | E | -4.31 / -4.35 | -0.273 / -0.273 | -2.41 / -2.41 | -0.167 / -0.167 | -0.648 / -0.648 | 0 / 0 | -2.14 / -2.14 | +0.252 / +0.252 | +3.03 / +3.03 | 0 / 0 | +0.769 / +0.769 |
| screw load, pointwise | E | -3.25 / -3.28 | -0.0595 / -0.0595 | -1.68 / -1.68 | -0.135 / -0.135 | -0.478 / -0.478 | 0 / 0 | -1.62 / -1.62 | +0.0549 / +0.055 | +2.36 / +2.36 | 0 / 0 | +0.582 / +0.582 |
| low-order flatness (order 2), pointwise | abs, I-units | +247.1 / +248.4 | -4.73 / -4.73 | +158.9 / +159.1 | +2.58 / +2.59 | +27.5 / +27.5 | 0 / 0 | +163.6 / +163.8 | +7.48 / +7.51 | -272.8 / -272.7 | 0 / 0 | -58.9 / -58.9 |
| low-order flatness (order 2), kernel | abs, I-units | +4062 / +4075 | -36.6 / -36.6 | +1880 / +1881 | -231.6 / -231.6 | +992.8 / +992.7 | 0 / 0 | +1917 / +1918 | +58.1 / +58.3 | -3712 / -3709 | 0 / 0 | -690 / -689.7 |
| bending for a flat low-order profile, pointwise | abs, N per chock | -1.079e+06 / -1.089e+06 | -5.124e+04 / -5.124e+04 | -5.969e+05 / -5.979e+05 | -4.255e+04 / -4.255e+04 | -1.659e+05 / -1.659e+05 | 0 / 0 | -5.457e+05 / -5.467e+05 | +4.995e+04 / +5.005e+04 | +5.876e+05 / +5.881e+05 | 0 / 0 | +1.964e+05 / +1.963e+05 |
| bending for a flat low-order profile, kernel | abs, N per chock | -1.077e+06 / -1.087e+06 | -5.13e+04 / -5.13e+04 | -5.984e+05 / -5.994e+05 | -4.362e+04 / -4.362e+04 | -1.651e+05 / -1.651e+05 | 0 / 0 | -5.472e+05 / -5.481e+05 | +5.004e+04 / +5.013e+04 | +5.85e+05 / +5.855e+05 | 0 / 0 | +1.969e+05 / +1.968e+05 |
| roll-surface gap outside the strip (open-gap model) | abs, m | +0.000409 / +0.000412 | +2.59e-05 / +2.59e-05 | +0.00023 / +0.000231 | +1.56e-05 / +1.56e-05 | +6.26e-05 / +6.26e-05 | 0 / 0 | +0.000204 / +0.000205 | -2.41e-05 / -2.41e-05 | -0.000214 / -0.000214 | 0 / 0 | -7.36e-05 / -7.36e-05 |
| kiss stiffness, pointwise | E | -3.62 / -3.68 | -0.0263 / -0.0263 | -2.04 / -2.05 | -0.126 / -0.126 | -0.598 / -0.598 | 0 / 0 | -2.01 / -2.02 | +0.0244 / +0.0244 | +2.84 / +2.85 | 0 / 0 | +0.724 / +0.724 |
| share of a load step reaching the strip | E | +0.0378 / +0.0381 | +0.00835 / +0.00835 | +0.0283 / +0.0283 | +0.00279 / +0.00279 | +0.00449 / +0.0045 | 0 / 0 | +0.02 / +0.0199 | -0.00773 / -0.00774 | -0.0206 / -0.0206 | 0 / 0 | -0.00719 / -0.00718 |
| crown heredity coefficient, pointwise | E | -0.000442 / -0.000441 | +9.73e-06 / +9.73e-06 | -0.000721 / -0.000721 | -0.00014 / -0.00014 | +0.000264 / +0.000264 | 0 / 0 | -0.000731 / -0.000731 | -1.24e-05 / -1.25e-05 | +0.00047 / +0.00047 | 0 / 0 | +0.000263 / +0.000263 |
| crown heredity coefficient, kernel | E | -0.0232 / -0.0235 | +7.46e-05 / +7.46e-05 | -0.0115 / -0.0115 | +0.00125 / +0.00125 | -0.00518 / -0.00518 | 0 / 0 | -0.0116 / -0.0116 | -9.55e-05 / -9.58e-05 | +0.0183 / +0.0183 | 0 / 0 | +0.00417 / +0.00417 |
| margin to the force limit | abs, fraction | +0.909 / +0.915 | 0 / 0 | +0.454 / +0.455 | +0.0392 / +0.0392 | +0.132 / +0.132 | 0 / 0 | +0.454 / +0.455 | 0 / 0 | -0.667 / -0.668 | 0 / 0 | -0.163 / -0.163 |
| margin to the power curve | abs, fraction | +0.145 / +0.144 | -0.0943 / -0.0943 | -0.0453 / -0.0454 | +0.000909 / +0.00091 | +0.0133 / +0.0133 | 0 / 0 | +0.049 / +0.0489 | 0 / 0 | -0.0282 / -0.0282 | 0 / 0 | -0.0176 / -0.0176 |
| margin to the roll speed limit | abs, fraction | -0.193 / -0.193 | -0.306 / -0.306 | -0.359 / -0.359 | -0.0166 / -0.0166 | +0.00775 / +0.00775 | 0 / 0 | -0.0531 / -0.0531 | 0 / 0 | +0.0535 / +0.0535 | 0 / 0 | +0.0191 / +0.0191 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | -0.314 / -0.314 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | +0.484 / +0.484 | 0 / 0 | 0 / 0 | 0 / 0 | +0.484 / +0.484 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | +1.39 / +1.39 | 0 / 0 | +0.527 / +0.526 | +0.0901 / +0.0901 | -0.138 / -0.138 | 0 / 0 | +0.527 / +0.526 | 0 / 0 | -0.752 / -0.751 | 0 / 0 | -0.19 / -0.19 |
| speed-consistent chatter critical speed | E | -0.589 / -0.589 | +0.622 / +0.622 | -0.0208 / -0.0208 | -0.0906 / -0.0906 | -0.0682 / -0.0682 | -0.214 / -0.214 | -0.857 / -0.859 | 0 / 0 | +0.324 / +0.324 | +0.077 / +0.077 | +0.308 / +0.308 |
| gauge response to entry tension (position control) | E | +0.739 / +0.744 | 0 / 0 | +1.11 / +1.11 | +0.353 / +0.353 | +0.184 / +0.184 | 0 / 0 | +1.11 / +1.11 | 0 / 0 | -1.22 / -1.22 | 0 / 0 | -0.399 / -0.399 |
| entry tension ripple per revolution | E | +1.63 / +1.64 | +0.0509 / +0.0515 | -0.338 / -0.337 | -0.362 / -0.362 | +0.19 / +0.19 | 0 / 0 | -0.389 / -0.389 | 0 / 0 | -0.0177 / -0.018 | 0 / 0 | +0.14 / +0.14 |

**A2. Set-up values, absolute steps. Cells: fraction of the output per unit named in the column head; rows marked "abs": change of the output per that unit.**

| output | mode | oil inlet temperature [per K] | oil inlet temperature [per K], friction following the closure | bending [per 10 kN per chock] | ground camber, radius [per um] | coolant temperature [per K] | coil start temperature [per K] |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | 0 / 0 | +0.0221 / +0.0221 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| torque per work roll | E | 0 / 0 | +0.0104 / +0.0104 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | 0 / 0 | +0.00779 / +0.00779 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| forward slip | E | 0 / 0 | +0.0111 / +0.0111 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -0.015 / -0.015 | -0.0165 / -0.0165 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.00468 / +0.00468 | +0.00514 / +0.00514 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | 0 / 0 | +0.2 / +0.2 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |
| computed strip heat share | E | -0.00249 / -0.0025 | -0.00647 / -0.00648 | 0 / 0 | 0 / 0 | +0.0369 / +0.0369 | -0.0369 / -0.0369 |
| coil hottest point after 24 h | abs, K | 0 / 0 | +0.0621 / +0.062 | 0 / 0 | 0 / 0 | 0 / 0 | +0.31 / +0.31 |
| thermal crown `thermal_crown_m` | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| roll surface excess temperature | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip crown, pointwise | E | 0 / 0 | -0.0154 / -0.0154 | -0.0194 / -0.0194 | -0.0211 / -0.0211 | 0 / 0 | 0 / 0 |
| strip crown, kernel | E | 0 / 0 | -0.023 / -0.023 | -0.0192 / -0.0192 | -0.0211 / -0.0211 | 0 / 0 | 0 / 0 |
| edge drop, pointwise | E | 0 / 0 | -0.0199 / -0.02 | -0.0684 / -0.0684 | -0.022 / -0.022 | 0 / 0 | 0 / 0 |
| edge drop, kernel | E | 0 / 0 | -0.0274 / -0.0274 | -0.068 / -0.0681 | -0.022 / -0.022 | 0 / 0 | 0 / 0 |
| kiss force, pointwise | E | 0 / 0 | +0.0324 / +0.0324 | -0.0573 / -0.0573 | -0.017 / -0.017 | 0 / 0 | 0 / 0 |
| kiss force, kernel | E | 0 / 0 | +0.032 / +0.032 | -0.0566 / -0.0566 | -0.0171 / -0.0171 | 0 / 0 | 0 / 0 |
| screw load, pointwise | E | 0 / 0 | +0.0243 / +0.0243 | -0.00383 / -0.00383 | -0.00368 / -0.00368 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | 0 / 0 | -2.46 / -2.46 | -2.22 / -2.22 | -3.25 / -3.25 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | 0 / 0 | -28.8 / -28.7 | -17.2 / -17.2 | -25.5 / -25.5 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | 0 / 0 | +8182 / +8183 | -1520 / -1519 | -5707 / -5707 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, kernel | abs, N per chock | 0 / 0 | +8205 / +8205 | -1526 / -1525 | -5776 / -5775 | 0 / 0 | 0 / 0 |
| roll-surface gap outside the strip (open-gap model) | abs, m | 0 / 0 | -3.07e-06 / -3.07e-06 | +7.75e-06 / +7.75e-06 | +1.83e-06 / +1.83e-06 | 0 / 0 | 0 / 0 |
| kiss stiffness, pointwise | E | 0 / 0 | +0.0302 / +0.0303 | -0.00253 / -0.00254 | -0.00172 / -0.00172 | 0 / 0 | 0 / 0 |
| share of a load step reaching the strip | E | 0 / 0 | -0.000299 / -0.000298 | +0.000802 / +0.000807 | +0.000546 / +0.000547 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, pointwise | E | 0 / 0 | +1.1e-05 / +1.11e-05 | +6.02e-06 / +6.05e-06 | +7.65e-06 / +7.65e-06 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, kernel | E | 0 / 0 | +0.000174 / +0.000175 | +4.63e-05 / +4.66e-05 | +5.89e-05 / +5.89e-05 | 0 / 0 | 0 / 0 |
| margin to the force limit | abs, fraction | 0 / 0 | -0.00681 / -0.00681 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | 0 / 0 | -0.000735 / -0.000734 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | 0 / 0 | +0.000796 / +0.000798 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | 0 / 0 | -0.0079 / -0.00789 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| speed-consistent chatter critical speed | E | +0.00321 / +0.00321 | +0.0129 / +0.0129 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| gauge response to entry tension (position control) | E | 0 / 0 | -0.0166 / -0.0167 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| entry tension ripple per revolution | E | 0 / 0 | +0.00584 / +0.00585 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

**A3. Incoming strip and model assumptions, relative steps (as A1).**

| output | mode | entry gauge | entry crown | flow stress | friction coefficient | strip heat share | housing stiffness |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | +1.78 / +1.78 | 0 / 0 | +2.72 / +2.73 | +2.16 / +2.16 | 0 / 0 | 0 / 0 |
| torque per work roll | E | +2.69 / +2.69 | 0 / 0 | +1.11 / +1.11 | +1.02 / +1.01 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | +2.24 / +2.24 | 0 / 0 | +0.986 / +0.984 | +0.762 / +0.76 | 0 / 0 | 0 / 0 |
| forward slip | E | +1.94 / +1.95 | 0 / 0 | +0.526 / +0.524 | +1.08 / +1.08 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -1.95 / -1.97 | 0 / 0 | -0.443 / -0.445 | -0.143 / -0.143 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.608 / +0.612 | 0 / 0 | +0.138 / +0.139 | +0.0446 / +0.0446 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | +1 / +1 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | +57.5 / +57.5 | 0 / 0 | +25.3 / +25.3 | +19.6 / +19.5 | +26.1 / +26.1 | 0 / 0 |
| computed strip heat share | E | -1.06 / -1.08 | 0 / 0 | -0.631 / -0.633 | -0.388 / -0.389 | 0 / 0 | 0 / 0 |
| coil hottest point after 24 h | abs, K | +17.8 / +17.8 | 0 / 0 | +7.85 / +7.84 | +6.07 / +6.06 | +8.08 / +8.08 | 0 / 0 |
| thermal crown `thermal_crown_m` | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | -0.282 / -0.282 | 0 / 0 |
| roll surface excess temperature | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | -0.282 / -0.282 | 0 / 0 |
| strip crown, pointwise | E | +0.0764 / +0.0751 | 0 / 0 | -0.889 / -0.889 | -1.5 / -1.51 | +0.0197 / +0.0197 | 0 / 0 |
| strip crown, kernel | E | -0.366 / -0.364 | 0 / 0 | -3.12 / -3.12 | -2.25 / -2.25 | +0.0196 / +0.0196 | 0 / 0 |
| edge drop, pointwise | E | -0.642 / -0.649 | 0 / 0 | -1.39 / -1.39 | -1.95 / -1.95 | +0.111 / +0.111 | 0 / 0 |
| edge drop, kernel | E | -1.08 / -1.08 | 0 / 0 | -3.6 / -3.61 | -2.68 / -2.68 | +0.11 / +0.11 | 0 / 0 |
| kiss force, pointwise | E | +2.1 / +2.1 | 0 / 0 | +3.95 / +3.98 | +3.17 / +3.18 | +0.0779 / +0.0779 | 0 / 0 |
| kiss force, kernel | E | +2.07 / +2.08 | 0 / 0 | +3.9 / +3.92 | +3.14 / +3.14 | +0.077 / +0.077 | 0 / 0 |
| screw load, pointwise | E | +1.85 / +1.85 | 0 / 0 | +2.98 / +3 | +2.38 / +2.38 | +0.0168 / +0.0168 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | +20.9 / +20.8 | 0 / 0 | -142.7 / -142.8 | -240.3 / -240.9 | +1.33 / +1.33 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | -388.8 / -385.7 | 0 / 0 | -3908 / -3906 | -2814 / -2815 | +10.3 / +10.3 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | +5.722e+05 / +5.725e+05 | 0 / 0 | +1.005e+06 / +1.011e+06 | +8.01e+05 / +8.03e+05 | +1.445e+04 / +1.445e+04 | +8131 / +8133 |
| bending for a flat low-order profile, kernel | abs, N per chock | +5.739e+05 / +5.741e+05 | 0 / 0 | +1.006e+06 / +1.011e+06 | +8.032e+05 / +8.051e+05 | +1.447e+04 / +1.447e+04 | +8205 / +8207 |
| roll-surface gap outside the strip (open-gap model) | abs, m | -0.000199 / -0.000199 | 0 / 0 | -0.000375 / -0.000376 | -0.0003 / -0.000301 | -7.3e-06 / -7.3e-06 | 0 / 0 |
| kiss stiffness, pointwise | E | +0.777 / +0.778 | 0 / 0 | +3.5 / +3.54 | +2.96 / +2.97 | +0.00742 / +0.00742 | 0 / 0 |
| share of a load step reaching the strip | E | -0.0208 / -0.021 | 0 / 0 | -0.0335 / -0.0336 | -0.0293 / -0.0292 | -0.00235 / -0.00235 | 0 / 0 |
| crown heredity coefficient, pointwise | E | +0.0105 / +0.0105 | -0.011 / -0.011 | -0.000819 / -0.00082 | +0.00107 / +0.00108 | -2.75e-06 / -2.75e-06 | 0 / 0 |
| crown heredity coefficient, kernel | E | +0.012 / +0.012 | -0.0107 / -0.0107 | +0.0196 / +0.0199 | +0.017 / +0.0171 | -2.1e-05 / -2.1e-05 | 0 / 0 |
| margin to the force limit | abs, fraction | -0.55 / -0.55 | 0 / 0 | -0.839 / -0.843 | -0.666 / -0.668 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | -0.211 / -0.211 | 0 / 0 | -0.093 / -0.0928 | -0.0719 / -0.0717 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | +0.14 / +0.14 | 0 / 0 | +0.0379 / +0.0378 | +0.0779 / +0.0779 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | -0.314 / -0.314 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | -0.642 / -0.65 | 0 / 0 | +0.319 / +0.328 | -0.773 / -0.771 | 0 / 0 | +1.71e-05 / +2.05e-05 nl |
| speed-consistent chatter critical speed | E | +0.282 / +0.28 | 0 / 0 | +0.684 / +0.684 | +0.944 / +0.944 | 0 / 0 | +0.0991 / +0.0992 |
| gauge response to entry tension (position control) | E | +1.48 / +1.48 | 0 / 0 | -2.35 / -2.36 | -1.63 / -1.63 | 0 / 0 | -0.00585 / -0.00585 |
| entry tension ripple per revolution | E | -1.64 / -1.65 | 0 / 0 | +0.546 / +0.543 | +0.572 / +0.571 | 0 / 0 | +0.00129 / +0.00129 |

Steps used (relative steps as fractions; temperatures in K, bending in N per chock, camber in m): exit gauge of this pass (the product gauge): 0.02 and 0.05; exit speed: 0.02 and 0.05; entry tension: 0.02 and 0.05; exit tension: 0.02 and 0.05; oil inlet temperature: 2 and 5; oil viscosity: 0.02 and 0.05; bending: 10000 and 25000; ground camber, radius: 2e-06 and 5e-06; spray coefficient: 0.02 and 0.05; coolant temperature: 2 and 5; coil start temperature: 2 and 5; work roll radius: 0.02 and 0.035; roll roughness Rq: 0.02 and 0.05; entry gauge: 0.02 and 0.05; entry crown: 0.02 and 0.05; flow stress: 0.02 and 0.05; friction coefficient: 0.02 and 0.05; strip heat share: 0.02 and 0.05; housing stiffness: 0.02 and 0.05.

Largest elasticities (relative steps, |E| at the smaller step):

- edge drop, kernel against exit gauge of this pass (the product gauge): +5.29 (larger step +5.31)
- kiss force, pointwise against exit gauge of this pass (the product gauge): -4.38 (larger step -4.42)
- kiss force, kernel against exit gauge of this pass (the product gauge): -4.31 (larger step -4.35)
- strip crown, kernel against exit gauge of this pass (the product gauge): +4.28 (larger step +4.28)
- kiss force, pointwise against flow stress: +3.95 (larger step +3.98)
- kiss force, kernel against flow stress: +3.9 (larger step +3.92)
- edge drop, pointwise against exit gauge of this pass (the product gauge): +3.62 (larger step +3.64)
- kiss stiffness, pointwise against exit gauge of this pass (the product gauge): -3.62 (larger step -3.68)
- edge drop, kernel against flow stress: -3.6 (larger step -3.61)
- edge drop, kernel against work roll radius: -3.55 (larger step -3.55)
- kiss stiffness, pointwise against flow stress: +3.5 (larger step +3.54)
- screw load, pointwise against exit gauge of this pass (the product gauge): -3.25 (larger step -3.28)
- kiss force, pointwise against friction coefficient: +3.17 (larger step +3.18)
- kiss force, kernel against friction coefficient: +3.14 (larger step +3.14)
- strip crown, kernel against flow stress: -3.12 (larger step -3.12)
- kiss force, pointwise against work roll radius: +3.07 (larger step +3.08)
- kiss force, kernel against work roll radius: +3.03 (larger step +3.03)
- screw load, pointwise against flow stress: +2.98 (larger step +3)
- strip crown, kernel against work roll radius: -2.98 (larger step -2.98)
- kiss stiffness, pointwise against friction coefficient: +2.96 (larger step +2.97)
- separating force `force_n` against exit gauge of this pass (the product gauge): -2.94 (larger step -2.96)
- kiss stiffness, pointwise against work roll radius: +2.84 (larger step +2.85)
- separating force `force_n` against flow stress: +2.72 (larger step +2.73)
- torque per work roll against entry gauge: +2.69 (larger step +2.69)
- forward slip against exit gauge of this pass (the product gauge): -2.69 (larger step -2.69)

Status words, flags or sections that changed inside a stencil (run key: input | step | sign | a = friction as entered, b = friction following the closure):

- flow_stress|0.05|-1|a: flags differ from base: ['CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE', 'CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE', 'FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE']
