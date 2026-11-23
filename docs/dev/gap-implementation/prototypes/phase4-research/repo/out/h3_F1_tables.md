Base values of case pass F1 `[computed, prototypes/p03_house3_runs.py]`:

| output | base value | unit |
|---|---|---|
| separating force `force_n` | 1.1503e+06 | N |
| torque per work roll | 633.14 | N m |
| motor power `motor_power_w` | 1.025e+05 | W |
| forward slip | 0.18965 | 1 |
| oil film `film_thickness_m` | 9.5018e-08 | m |
| closure friction `computed_friction_coefficient` | 0.064073 | 1 |
| strip temperature rise | 20.281 | K |
| strip exit temperature `exit_temperature_k` | 333.43 | K |
| computed strip heat share | 0.33821 | 1 |
| coil hottest point after 24 h | 308.04 | K |
| thermal crown `thermal_crown_m` | 8.9634e-06 | m |
| roll surface excess temperature | 12.066 | K |
| strip crown, pointwise | 5.5403e-08 | m |
| strip crown, kernel | 5.1987e-07 | m |
| edge drop, pointwise | 1.7486e-08 | m |
| edge drop, kernel | 1.6302e-07 | m |
| kiss force, pointwise | 54429 | N |
| kiss force, kernel | 61129 | N |
| screw load, pointwise | 1.2065e+06 | N |
| low-order flatness (order 2), pointwise | 304.73 | I-units |
| low-order flatness (order 2), kernel | 2873.6 | I-units |
| bending for a flat low-order profile, pointwise | 1.1813e+05 | N per chock |
| bending for a flat low-order profile, kernel | 1.2129e+05 | N per chock |
| roll-surface gap outside the strip (open-gap model) | -2.1702e-05 | m |
| kiss stiffness, pointwise | 3.437e+10 | N/m |
| share of a load step reaching the strip | 0.72065 | 1 |
| crown heredity coefficient, pointwise | 0.99112 | 1 |
| crown heredity coefficient, kernel | 0.97192 | 1 |
| margin to the force limit | 0.80732 | fraction |
| margin to the power curve | 0.84231 | fraction |
| margin to the roll speed limit | 0.5629 | fraction |
| margin to the entry reel maximum | 0.5178 | fraction |
| margin to the exit reel minimum | -0.232 | fraction |
| chatter critical speed without bite damping | 6.3631 | m/s |
| speed-consistent chatter critical speed | 16.766 | m/s |
| gauge response to entry tension (position control) | -5.3555e-14 | m/Pa |
| entry tension ripple per revolution | 95000 | Pa |
| next pass: separating force | 1.8433e+06 | N |
| next pass: motor power | 61317 | W |
| next pass: strip exit temperature | 339.21 | K |

**A1. Set-up values, relative steps. Cells: E at the smaller step / at the larger step (per cent per per cent); rows marked "abs": change of the output per 100 % of the input.**

| output | mode | exit gauge of this pass (= entry gauge of the next) | exit speed | exit speed, friction following the closure | entry tension | exit tension | oil viscosity | oil viscosity, friction following the closure | spray coefficient | work roll radius | roll roughness Rq | roll roughness Rq, friction following the closure |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | -2.31 / -2.32 | 0 / 0 | -1.14 / -1.14 | -0.148 / -0.148 | -0.263 / -0.263 | 0 / 0 | -1.14 / -1.14 | 0 / 0 | +1.62 / +1.62 | 0 / 0 | +0.411 / +0.411 |
| torque per work roll | E | -2.42 / -2.42 | 0 / 0 | -0.839 / -0.839 | +0.000318 / +0.000315 | -0.217 / -0.217 | 0 / 0 | -0.839 / -0.839 | 0 / 0 | +1.68 / +1.68 | 0 / 0 | +0.302 / +0.302 |
| motor power `motor_power_w` | E | -1.92 / -1.92 | +1 / +1 | +0.341 / +0.342 | +0.0421 / +0.0421 | -0.229 / -0.229 | 0 / 0 | -0.659 / -0.659 | 0 / 0 | +0.503 / +0.503 | 0 / 0 | +0.237 / +0.237 |
| forward slip | E | -3.12 / -3.13 | 0 / 0 | -1.13 / -1.13 | -0.262 / -0.262 | +0.0703 / +0.0703 | 0 / 0 | -1.13 / -1.13 | 0 / 0 | +1.12 / +1.12 | 0 / 0 | +0.406 / +0.406 |
| oil film `film_thickness_m` | E | +1.46 / +1.46 | +1 / +1 | +1.11 / +1.11 | +0.0898 / +0.0898 | -0.00654 / -0.00654 | +1 / +1 | +1.11 / +1.11 | 0 / 0 | +0.396 / +0.396 | 0 / 0 | -0.0378 / -0.0378 |
| closure friction `computed_friction_coefficient` | E | -0.485 / -0.485 | -0.333 / -0.333 | -0.368 / -0.368 | -0.0299 / -0.0299 | +0.00217 / +0.00217 | -0.333 / -0.333 | -0.368 / -0.368 | 0 / 0 | -0.132 / -0.132 | +0.12 / +0.12 | +0.132 / +0.132 |
| strip temperature rise | E | -2.86 / -2.86 | 0 / 0 | -0.645 / -0.644 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | 0 / 0 | +0.492 / +0.492 | 0 / 0 | +0.232 / +0.232 |
| strip exit temperature `exit_temperature_k` | abs, K | -58 / -58.1 | 0 / 0 | -13.1 / -13.1 | -2.33 / -2.33 | -0.911 / -0.911 | 0 / 0 | -13.1 / -13.1 | 0 / 0 | +9.98 / +9.97 | 0 / 0 | +4.71 / +4.7 |
| computed strip heat share | E | +1.58 / +1.58 | +0.591 / +0.591 | +0.769 / +0.768 | +0.0336 / +0.0336 | +0.0436 / +0.0436 | +0.191 / +0.191 | +0.368 / +0.368 | 0 / 0 | -0.299 / -0.299 | 0 / 0 | -0.0638 / -0.0638 |
| coil hottest point after 24 h | abs, K | -17.9 / -17.9 | 0 / 0 | -3.66 / -3.66 | -0.654 / -0.654 | -0.255 / -0.255 | 0 / 0 | -3.66 / -3.66 | 0 / 0 | +2.8 / +2.79 | 0 / 0 | +1.32 / +1.32 |
| thermal crown `thermal_crown_m` | E | -1.86 / -1.86 | +1 / +1 | +0.355 / +0.356 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | -0.988 / -0.99 | +0.478 / +0.478 | 0 / 0 | +0.232 / +0.232 |
| roll surface excess temperature | E | -1.86 / -1.86 | +1 / +1 | +0.355 / +0.356 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | -0.968 / -0.97 | -0.509 / -0.51 | 0 / 0 | +0.232 / +0.232 |
| strip crown, pointwise | E | +2.37 / +2.35 | -0.239 / -0.24 | +0.505 / +0.494 | +0.0517 / +0.0517 | -0.0501 / -0.0499 | 0 / 0 | +0.749 / +0.747 | +0.273 / +0.274 | -0.998 / -0.994 | 0 / 0 | -0.269 / -0.269 |
| strip crown, kernel | E | +2.04 / +2 | -0.224 / -0.222 | +0.177 / +0.161 | -0.0602 / -0.0602 | +0.13 / +0.13 | 0 / 0 | +0.401 / +0.397 | +0.258 / +0.258 | -0.888 / -0.881 | 0 / 0 | -0.142 / -0.144 |
| edge drop, pointwise | E | +3.56 / +3.52 | -1.15 / -1.15 | -0.282 / -0.304 | +0.1 / +0.1 | -0.123 / -0.122 | 0 / 0 | +0.881 / +0.877 | +1.21 / +1.22 | -1.55 / -1.55 | 0 / 0 | -0.316 / -0.317 |
| edge drop, kernel | E | +3.31 / +3.21 | -1.1 / -1.1 | -0.524 / -0.566 | -0.00776 / -0.00778 | +0.067 / +0.0683 | 0 / 0 | +0.573 / +0.567 | +1.16 / +1.16 | -1.49 / -1.48 | 0 / 0 | -0.2 / -0.205 |
| kiss force, pointwise | E | -11.9 / -11.9 | -3.28 / -3.27 | -8.93 / -8.88 | -0.643 / -0.644 | -1.62 / -1.62 | 0 / 0 | -5.69 / -5.68 | +3.03 / +3.03 | +7.52 / +7.5 | 0 / 0 | +2.04 / +2.05 |
| kiss force, kernel | E | -11.1 / -11 | -3.02 / -3.03 | -8.42 / -8.32 | -0.619 / -0.619 | -1.5 / -1.5 | 0 / 0 | -5.39 / -5.38 | +2.8 / +2.81 | +7.15 / +7.12 | 0 / 0 | +1.93 / +1.94 |
| screw load, pointwise | E | -2.74 / -2.75 | -0.148 / -0.148 | -1.49 / -1.49 | -0.171 / -0.171 | -0.324 / -0.325 | 0 / 0 | -1.35 / -1.35 | +0.137 / +0.137 | +1.88 / +1.88 | 0 / 0 | +0.485 / +0.485 |
| low-order flatness (order 2), pointwise | abs, I-units | +377.2 / +372.3 | -42.3 / -42.5 | +181.2 / +178.5 | +14.3 / +14.3 | -12.9 / -12.8 | 0 / 0 | +224.5 / +224.1 | +51.6 / +51.9 | -288.8 / -287.8 | 0 / 0 | -80.8 / -80.8 |
| low-order flatness (order 2), kernel | abs, I-units | +2608 / +2522 | -364.9 / -360.5 | +748.5 / +708.7 | -189.1 / -189.2 | +395.9 / +396.8 | 0 / 0 | +1111 / +1104 | +455.3 / +453.7 | -2404 / -2388 | 0 / 0 | -395.4 / -399.1 |
| bending for a flat low-order profile, pointwise | abs, N per chock | -3.7e+05 / -3.717e+05 | -7.385e+04 / -7.381e+04 | -2.697e+05 / -2.695e+05 | -2.322e+04 / -2.322e+04 | -5.256e+04 / -5.258e+04 | 0 / 0 | -1.961e+05 / -1.961e+05 | +7.245e+04 / +7.254e+04 | +2.044e+05 / +2.042e+05 | 0 / 0 | +7.054e+04 / +7.053e+04 |
| bending for a flat low-order profile, kernel | abs, N per chock | -3.771e+05 / -3.779e+05 | -7.485e+04 / -7.495e+04 | -2.771e+05 / -2.765e+05 | -2.42e+04 / -2.42e+04 | -5.346e+04 / -5.348e+04 | 0 / 0 | -2.021e+05 / -2.022e+05 | +7.345e+04 / +7.365e+04 | +2.095e+05 / +2.091e+05 | 0 / 0 | +7.264e+04 / +7.27e+04 |
| roll-surface gap outside the strip (open-gap model) | abs, m | +0.000161 / +0.000162 | +4.32e-05 / +4.32e-05 | +0.000122 / +0.000122 | +8.98e-06 / +8.98e-06 | +2.22e-05 / +2.22e-05 | 0 / 0 | +7.87e-05 / +7.87e-05 | -4.02e-05 / -4.02e-05 | -8.53e-05 / -8.53e-05 | 0 / 0 | -2.83e-05 / -2.83e-05 |
| kiss stiffness, pointwise | E | -6.78 / -5.73 nl | -1.34 / -0.927 nl | -4.54 / -4.32 | -0.464 / -0.452 | -0.999 / -0.864 | 0 / 0 | -3.19 / -3.39 | +1.24 / +0.846 nl | +4.55 / +4.63 | 0 / 0 | +1.47 / +1.19 nl |
| share of a load step reaching the strip | E | +1.15 / +0.912 nl | +0.378 / +0.263 nl | +0.796 / +0.764 | +0.0819 / +0.079 | +0.192 / +0.155 nl | 0 / 0 | +0.412 / +0.469 | -0.349 / -0.239 nl | -0.686 / -0.714 | 0 / 0 | -0.236 / -0.159 nl |
| crown heredity coefficient, pointwise | E | +0.0038 / +0.00241 nl | +0.00141 / +0.00177 nl | +0.00281 / +0.00215 nl | -0.000111 / -0.000118 | +0.000718 / +0.000839 | 0 / 0 | +0.000778 / +0.000705 | -0.00125 / -0.00157 nl | -0.00275 / -0.00247 | 0 / 0 | -1.42e-05 / -0.000259 nl |
| crown heredity coefficient, kernel | E | +0.0272 / +0.0281 | +0.017 / +0.0131 nl | +0.0218 / +0.0204 | +0.00287 / +0.00287 | +0.00599 / +0.00553 | 0 / 0 | +0.0118 / +0.00789 nl | -0.0154 / -0.0124 nl | -0.0174 / -0.0162 | 0 / 0 | -0.00743 / -0.00492 nl |
| margin to the force limit | abs, fraction | +0.446 / +0.447 | 0 / 0 | +0.22 / +0.22 | +0.0286 / +0.0286 | +0.0507 / +0.0507 | 0 / 0 | +0.22 / +0.22 | 0 / 0 | -0.312 / -0.312 | 0 / 0 | -0.0793 / -0.0792 |
| margin to the power curve | abs, fraction | +0.304 / +0.303 | -0.158 / -0.158 | -0.0537 / -0.0539 | -0.00664 / -0.00664 | +0.036 / +0.036 | 0 / 0 | +0.104 / +0.104 | 0 / 0 | -0.0794 / -0.0793 | 0 / 0 | -0.0374 / -0.0374 |
| margin to the roll speed limit | abs, fraction | -0.218 / -0.218 | -0.437 / -0.437 | -0.516 / -0.516 | -0.0183 / -0.0183 | +0.0049 / +0.0049 | 0 / 0 | -0.0787 / -0.0787 | 0 / 0 | +0.078 / +0.078 | 0 / 0 | +0.0283 / +0.0283 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | -0.482 / -0.482 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | +0.768 / +0.768 | 0 / 0 | 0 / 0 | 0 / 0 | +0.768 / +0.768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | +1.5 / +1.51 | 0 / 0 | +0.231 / +0.23 | -0.0134 / -0.0134 | -0.0881 / -0.0881 | 0 / 0 | +0.231 / +0.23 | 0 / 0 | -0.464 / -0.464 | 0 / 0 | -0.0832 / -0.0831 |
| speed-consistent chatter critical speed | E | -0.508 / -0.509 | +0.611 / +0.611 | -0.00996 / -0.01 | -0.0914 / -0.0914 | -0.0991 / -0.0992 | -0.0948 / -0.0949 | -0.716 / -0.717 | 0 / 0 | +0.527 / +0.527 | +0.0341 / +0.0341 | +0.257 / +0.257 |
| gauge response to entry tension (position control) | E | -0.00638 / -0.0078 nl | 0 / 0 | +0.918 / +0.92 | +0.362 / +0.362 | +0.032 / +0.0321 | 0 / 0 | +0.918 / +0.92 | 0 / 0 | -0.776 / -0.777 | 0 / 0 | -0.33 / -0.33 |
| entry tension ripple per revolution | E | +1.27 / +1.27 | +0.0384 / +0.0388 | -0.684 / -0.683 | -0.354 / -0.354 | +0.0611 / +0.0611 | 0 / 0 | -0.723 / -0.723 | 0 / 0 | +0.436 / +0.437 | 0 / 0 | +0.26 / +0.26 |
| next pass: separating force | E | +1.78 / +1.78 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -1.47 / -1.47 | 0 / 0 | +2.16 / +2.16 | 0 / 0 | +0.529 / +0.529 |
| next pass: motor power | E | +2.24 / +2.24 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -0.519 / -0.519 | 0 / 0 | +0.299 / +0.299 | 0 / 0 | +0.187 / +0.187 |
| next pass: strip exit temperature | abs, K | +57.5 / +57.5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -13.3 / -13.3 | 0 / 0 | +7.68 / +7.68 | 0 / 0 | +4.81 / +4.8 |

**A2. Set-up values, absolute steps. Cells: fraction of the output per unit named in the column head; rows marked "abs": change of the output per that unit.**

| output | mode | oil inlet temperature [per K] | oil inlet temperature [per K], friction following the closure | bending [per 10 kN per chock] | ground camber, radius [per um] | coolant temperature [per K] | coil start temperature [per K] |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | 0 / 0 | +0.0171 / +0.0171 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| torque per work roll | E | 0 / 0 | +0.0126 / +0.0126 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | 0 / 0 | +0.00989 / +0.00987 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| forward slip | E | 0 / 0 | +0.0169 / +0.0169 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -0.015 / -0.015 | -0.0166 / -0.0166 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.00499 / +0.00499 | +0.00551 / +0.00551 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | 0 / 0 | +0.196 / +0.196 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |
| computed strip heat share | E | -0.00287 / -0.00287 | -0.00553 / -0.00554 | 0 / 0 | 0 / 0 | +0.0271 / +0.0271 | -0.0271 / -0.0271 |
| coil hottest point after 24 h | abs, K | 0 / 0 | +0.0549 / +0.0548 | 0 / 0 | 0 / 0 | 0 / 0 | +0.28 / +0.28 |
| thermal crown `thermal_crown_m` | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| roll surface excess temperature | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip crown, pointwise | E | 0 / 0 | -0.0112 / -0.0112 | -0.0377 / -0.0402 | -0.0307 / -0.0309 | 0 / 0 | 0 / 0 |
| strip crown, kernel | E | 0 / 0 | -0.00599 / -0.00583 | -0.0358 / -0.0378 | -0.0302 / -0.0304 | 0 / 0 | 0 / 0 |
| edge drop, pointwise | E | 0 / 0 | -0.0131 / -0.013 | -0.123 / -0.129 | -0.0387 / -0.0391 | 0 / 0 | 0 / 0 |
| edge drop, kernel | E | 0 / 0 | -0.00857 / -0.00814 | -0.117 / -0.122 | -0.037 / -0.0377 | 0 / 0 | 0 / 0 |
| kiss force, pointwise | E | 0 / 0 | +0.085 / +0.0843 | -0.451 / -0.43 | -0.12 / -0.118 | 0 / 0 | 0 / 0 |
| kiss force, kernel | E | 0 / 0 | +0.0807 / +0.0797 | -0.414 / -0.398 | -0.114 / -0.112 | 0 / 0 | 0 / 0 |
| screw load, pointwise | E | 0 / 0 | +0.0202 / +0.0201 | -0.00378 / -0.00285 nl | -0.00545 / -0.00537 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | 0 / 0 | -3.36 / -3.36 | -8.71 / -9.35 | -8.76 / -8.81 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | 0 / 0 | -16.6 / -16.2 | -77.8 / -82.8 | -81.9 / -82.5 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | 0 / 0 | +2938 / +2930 | -852.4 / -712 nl | -5111 / -5098 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, kernel | abs, N per chock | 0 / 0 | +3030 / +3019 | -962.1 / -846.2 | -5243 / -5227 | 0 / 0 | 0 / 0 |
| roll-surface gap outside the strip (open-gap model) | abs, m | 0 / 0 | -1.18e-06 / -1.18e-06 | +7.91e-06 / +7.91e-06 | +1.81e-06 / +1.81e-06 | 0 / 0 | 0 / 0 |
| kiss stiffness, pointwise | E | 0 / 0 | +0.0519 / +0.0485 | -0.0988 / -0.131 nl | -0.0371 / -0.0342 | 0 / 0 | 0 / 0 |
| share of a load step reaching the strip | E | 0 / 0 | -0.00734 / -0.00671 | +0.0281 / +0.0422 nl | +0.0105 / +0.00997 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, pointwise | E | 0 / 0 | -1.49e-05 / -7.33e-06 nl | +0.000179 / +0.000235 nl | +7.6e-05 / +7.15e-05 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, kernel | E | 0 / 0 | -0.000138 / -0.000115 nl | +0.00124 / +0.00179 nl | +0.00058 / +0.000598 | 0 / 0 | 0 / 0 |
| margin to the force limit | abs, fraction | 0 / 0 | -0.0033 / -0.0033 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | 0 / 0 | -0.00156 / -0.00156 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | 0 / 0 | +0.00118 / +0.00118 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | 0 / 0 | -0.00346 / -0.00343 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| speed-consistent chatter critical speed | E | +0.00142 / +0.00142 | +0.0107 / +0.0107 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| gauge response to entry tension (position control) | E | 0 / 0 | -0.0138 / -0.0139 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| entry tension ripple per revolution | E | 0 / 0 | +0.0108 / +0.0109 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: separating force | E | 0 / 0 | +0.0221 / +0.0221 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: motor power | E | 0 / 0 | +0.00779 / +0.00779 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: strip exit temperature | abs, K | 0 / 0 | +0.2 / +0.2 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |

**A3. Incoming strip and model assumptions, relative steps (as A1).**

| output | mode | entry gauge | entry crown | flow stress | friction coefficient | strip heat share | housing stiffness |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | +1.69 / +1.7 | 0 / 0 | +2.04 / +2.04 | +1.61 / +1.61 | 0 / 0 | 0 / 0 |
| torque per work roll | E | +2.74 / +2.74 | 0 / 0 | +1.4 / +1.4 | +1.18 / +1.18 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | +2.42 / +2.42 | 0 / 0 | +1.26 / +1.26 | +0.928 / +0.927 | 0 / 0 | 0 / 0 |
| forward slip | E | +2 / +2 | 0 / 0 | +0.842 / +0.842 | +1.59 / +1.59 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -1.86 / -1.87 | 0 / 0 | -0.456 / -0.458 | -0.148 / -0.148 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.617 / +0.621 | 0 / 0 | +0.152 / +0.152 | +0.0492 / +0.0492 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | +1 / +1 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | +48 / +48 | 0 / 0 | +25.1 / +25.1 | +18.4 / +18.4 | +20.3 / +20.3 | 0 / 0 |
| computed strip heat share | E | -1.07 / -1.08 | 0 / 0 | -0.412 / -0.413 | -0.249 / -0.249 | 0 / 0 | 0 / 0 |
| coil hottest point after 24 h | abs, K | +13.5 / +13.5 | 0 / 0 | +7.03 / +7.02 | +5.16 / +5.15 | +5.68 / +5.68 | 0 / 0 |
| thermal crown `thermal_crown_m` | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | -0.282 / -0.282 | 0 / 0 |
| roll surface excess temperature | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | -0.282 / -0.282 | 0 / 0 |
| strip crown, pointwise | E | -0.368 / -0.37 | 0 / 0 | -0.0388 / -0.0295 nl | -1.05 / -1.05 | +0.0676 / +0.0675 | 0 / 0 |
| strip crown, kernel | E | -0.145 / -0.145 | 0 / 0 | -0.488 / -0.468 | -0.563 / -0.551 | +0.0632 / +0.0632 | 0 / 0 |
| edge drop, pointwise | E | -1.71 / -1.72 | 0 / 0 | -0.316 / -0.306 | -1.23 / -1.23 | +0.325 / +0.325 | 0 / 0 |
| edge drop, kernel | E | -1.49 / -1.5 | 0 / 0 | -0.845 / -0.792 | -0.807 / -0.775 | +0.311 / +0.311 | 0 / 0 |
| kiss force, pointwise | E | +3.25 / +3.24 | 0 / 0 | +9.71 / +9.67 | +7.99 / +7.96 | +0.923 / +0.924 | 0 / 0 |
| kiss force, kernel | E | +3.07 / +3.09 | 0 / 0 | +9.19 / +9.08 | +7.58 / +7.52 | +0.853 / +0.853 | 0 / 0 |
| screw load, pointwise | E | +1.76 / +1.76 | 0 / 0 | +2.39 / +2.38 | +1.9 / +1.9 | +0.0417 / +0.0417 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | -64.5 / -65.1 | 0 / 0 | -2.93 / -0.785 nl | -315.7 / -315 | +12 / +11.9 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | +34.5 / +36.1 | 0 / 0 | -1306 / -1258 | -1563 / -1533 | +102.9 / +102.9 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | +1.817e+05 / +1.818e+05 | 0 / 0 | +3.424e+05 / +3.425e+05 | +2.759e+05 / +2.758e+05 | +2.082e+04 / +2.083e+04 | +4756 / +4757 |
| bending for a flat low-order profile, kernel | abs, N per chock | +1.853e+05 / +1.856e+05 | 0 / 0 | +3.514e+05 / +3.509e+05 | +2.845e+05 / +2.841e+05 | +2.111e+04 / +2.111e+04 | +4841 / +4842 |
| roll-surface gap outside the strip (open-gap model) | abs, m | -4.89e-05 / -4.91e-05 | 0 / 0 | -0.000135 / -0.000135 | -0.000111 / -0.000111 | -1.22e-05 / -1.22e-05 | 0 / 0 |
| kiss stiffness, pointwise | E | +1.82 / +1.66 | 0 / 0 | +5.79 / +5 | +4.68 / +4.59 | +0.409 / +0.391 | 0 / 0 |
| share of a load step reaching the strip | E | -0.35 / -0.306 | 0 / 0 | -0.986 / -0.811 nl | -0.634 / -0.631 | -0.115 / -0.11 | 0 / 0 |
| crown heredity coefficient, pointwise | E | +0.00493 / +0.00462 | -0.0066 / -0.0066 | -0.00448 / -0.00333 nl | -0.00138 / -0.000684 nl | -0.000391 / -0.00038 | 0 / 0 |
| crown heredity coefficient, kernel | E | -0.0195 / -0.0128 nl | -0.00676 / -0.00676 | -0.0182 / -0.0156 | -0.013 / -0.0102 nl | -0.0048 / -0.00479 | 0 / 0 |
| margin to the force limit | abs, fraction | -0.327 / -0.327 | 0 / 0 | -0.393 / -0.393 | -0.31 / -0.31 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | -0.382 / -0.382 | 0 / 0 | -0.199 / -0.199 | -0.146 / -0.146 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | +0.14 / +0.14 | 0 / 0 | +0.0586 / +0.0587 | +0.111 / +0.111 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | -0.482 / -0.482 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | -1.04 / -1.05 | 0 / 0 | +0.498 / +0.499 | -0.325 / -0.323 | 0 / 0 | +0.000223 / +0.000219 |
| speed-consistent chatter critical speed | E | +0.0275 / +0.0245 | 0 / 0 | +0.863 / +0.863 | +0.874 / +0.874 | 0 / 0 | +0.15 / +0.15 |
| gauge response to entry tension (position control) | E | +1.78 / +1.78 | 0 / 0 | -1.65 / -1.66 | -1.29 / -1.3 | 0 / 0 | -0.0195 / -0.0195 |
| entry tension ripple per revolution | E | -1.72 / -1.74 | 0 / 0 | +1.13 / +1.13 | +1.02 / +1.02 | 0 / 0 | +0.00825 / +0.00825 |
| next pass: separating force | E | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: motor power | E | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: strip exit temperature | abs, K | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | +26.1 / +26.1 | 0 / 0 |

Steps used (relative steps as fractions; temperatures in K, bending in N per chock, camber in m): exit gauge of this pass (= entry gauge of the next): 0.02 and 0.05; exit speed: 0.02 and 0.05; entry tension: 0.02 and 0.05; exit tension: 0.02 and 0.05; oil inlet temperature: 2 and 5; oil viscosity: 0.02 and 0.05; bending: 10000 and 25000; ground camber, radius: 2e-06 and 5e-06; spray coefficient: 0.02 and 0.05; coolant temperature: 2 and 5; coil start temperature: 2 and 5; work roll radius: 0.02 and 0.035; roll roughness Rq: 0.02 and 0.05; entry gauge: 0.02 and 0.05; entry crown: 0.02 and 0.05; flow stress: 0.02 and 0.05; friction coefficient: 0.02 and 0.05; strip heat share: 0.02 and 0.05; housing stiffness: 0.02 and 0.05.

Largest elasticities (relative steps, |E| at the smaller step):

- kiss force, pointwise against exit gauge of this pass (= entry gauge of the next): -11.9 (larger step -11.9)
- kiss force, kernel against exit gauge of this pass (= entry gauge of the next): -11.1 (larger step -11)
- kiss force, pointwise against flow stress: +9.71 (larger step +9.67)
- kiss force, kernel against flow stress: +9.19 (larger step +9.08)
- kiss force, pointwise against exit speed, friction following the closure: -8.93 (larger step -8.88)
- kiss force, kernel against exit speed, friction following the closure: -8.42 (larger step -8.32)
- kiss force, pointwise against friction coefficient: +7.99 (larger step +7.96)
- kiss force, kernel against friction coefficient: +7.58 (larger step +7.52)
- kiss force, pointwise against work roll radius: +7.52 (larger step +7.5)
- kiss force, kernel against work roll radius: +7.15 (larger step +7.12)
- kiss stiffness, pointwise against exit gauge of this pass (= entry gauge of the next): -6.78 (larger step -5.73)
- kiss stiffness, pointwise against flow stress: +5.79 (larger step +5)
- kiss force, pointwise against oil viscosity, friction following the closure: -5.69 (larger step -5.68)
- kiss force, kernel against oil viscosity, friction following the closure: -5.39 (larger step -5.38)
- kiss stiffness, pointwise against friction coefficient: +4.68 (larger step +4.59)
- kiss stiffness, pointwise against work roll radius: +4.55 (larger step +4.63)
- kiss stiffness, pointwise against exit speed, friction following the closure: -4.54 (larger step -4.32)
- edge drop, pointwise against exit gauge of this pass (= entry gauge of the next): +3.56 (larger step +3.52)
- edge drop, kernel against exit gauge of this pass (= entry gauge of the next): +3.31 (larger step +3.21)
- kiss force, pointwise against exit speed: -3.28 (larger step -3.27)
- kiss force, pointwise against entry gauge: +3.25 (larger step +3.24)
- kiss stiffness, pointwise against oil viscosity, friction following the closure: -3.19 (larger step -3.39)
- forward slip against exit gauge of this pass (= entry gauge of the next): -3.12 (larger step -3.13)
- kiss force, kernel against entry gauge: +3.07 (larger step +3.09)
- kiss force, pointwise against spray coefficient: +3.03 (larger step +3.03)

Status words, flags or sections that changed inside a stencil (run key: input | step | sign | a = friction as entered, b = friction following the closure):

- exit_speed|0.05|-1|b: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- oil_inlet_temperature|5|+1|b: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- bending_per_chock|25000|-1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- work_roll_ground_camber|5e-06|-1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- flow_stress|0.05|+1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- flow_stress|0.05|-1|a: flags differ from base: ['CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE']
- friction_coefficient|0.05|+1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
