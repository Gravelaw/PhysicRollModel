# Do the documented equations contribute to the output?

Audit of `physicroll` at commit 6748fcc, document `docs/band-diagnosis.md`. Every number below is read from the files of this folder (`summary.json`, `equations.json`).

## 1. Counts

- Raw hits of the extraction rule (`extract.py`): **456** (74 fenced-block lines, 363 inline code spans on one line, 19 inline spans that wrap over a line break).
- Distinct texts after merging exact duplicates: **433** records.
- Per kind (distinct records / raw hits):
  - model: 260 / 264
  - criterion: 31 / 31
  - definition: 67 / 68
  - published_reference: 5 / 5
  - not_an_equation: 70 / 88

The slide's "260+ equations" counted every formula-like line. Honestly it should read: **358 distinct relations the tool is meant to evaluate** (260 model relations, 31 criteria, 67 definitions), plus 5 published relations quoted for comparison. 70 of the distinct hits are not equations (settings, key paths, file names, sign conventions, worked numbers, test expectations). Of the 358, the measured answer to "does it contribute" is in section 2.

## 2. Summary (model + criterion + definition records)

| category | records |
|---|---|
| (a) implemented, executed in a plain run, and changing the result there | 144 |
| (b) implemented, acting only when optional inputs are given (a worked example) | 90 |
| (c) implemented and executed, but no measured change in any result | 20 |
| (d) implemented, executed only by the test suite | 84 |
| (e) implemented, never executed (plain runs, worked examples, traced tests) | 0 |
| (f) written in the document, no code found that evaluates it | 20 |
| (g) mapping unconfirmed | 0 |
| total | 358 |

In words: 234 of the 358 coded relations were shown to change a result (144 already in a plain run, 90 only with the inputs of a worked example); 20 run but changed nothing measurable; 84 are reached only by tests (all but one belong to options that no plain run or worked example switches on; EQ-033 is a branch no traced case reaches); 20 have no code of their own (mostly derivation steps and stated limits); none is implemented but unreachable by everything traced (category (e) is empty after tracing tests/test_band_foil and tests/test_mill_dynamics). 251 answers are measured, 3 are by reading (EQ-041, EQ-236, EQ-242). Only 7 records moved the shortlist (EQ-031, EQ-032, EQ-035, EQ-036, EQ-038, EQ-347, EQ-353): the plain runs carry no observations, so nearly every hypothesis stays NOT_OBSERVED whatever the physics computes, and the set-up path has no hypotheses at all. "Numbers" therefore mostly means the reported physics sections (width, process, chatter, setup_check ...), not the ranking. Whether a relation moves the ranking of a real case depends on the observations entered.

## 3. The records that do not (measurably) contribute

### (c) implemented and executed, but no measured change in any result: 20

| id | doc line | formula | code | executed | finding | reaches |
|---|---|---|---|---|---|---|
| EQ-026 | 2600 | h0/R <= 0.05 | chatter.py:157 (BitePass.validate) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | Validity guard of the bite model (raises outside it). The foil mill plain run has h0/R = 5e-5/0.135 = 3.7e-4 against 0.05: thresholds scaled by 0.5..2 are never crossed. Acts only by refusing a case. | none |
| EQ-027 | 2601 | width/h0 >= 20 | chatter.py:157 (BitePass.validate) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | Validity guard: width/h0 = 1.2/5e-5 = 24000 against 20 in the plain run; never crossed by the scaled threshold. Acts only by refusing a case. | none |
| EQ-034 | 2869 | red > 0.02 | band_diagnosis.py:2356 (_h_yield) | D: D_cli_bearing_order, D_cli_thin_gauge_chatter | Rule 'contradicts when first seen at bite exit after > 2 % reduction': the bearing-order example has a reduction of 0.30, far above 0.02 (and 0.04 at factor 2), so the verdict cannot flip. Feeds the shortlist when a case is near 2 %. | none |
| EQ-080 | 3399 | q = -(sigma_T + sigma_res) | strip_shape.py:1134 (flatness_from_elongation); strip_shape.py:1133 (flatness_from_elongation) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | q = -(sigma_T + sigma_res) is used only for its sign at the most compressed sample (whether a band is in net compression, choosing the 'mill' search); scaling cannot change a sign. The utilisation itself is computed from the released compression with the tension as offset. | none |
| EQ-089 | 3436 | N(R) = (R - R_i)/h | strip_shape.py:1620 (coil_ridge_buildup) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | In every traced run coil_ridge_buildup is called with ridge height 0 (band_width line 3448, the per-pass coil check), so the build-up c*N*r is 0 whatever N is; only the critical ridge height r_crit reaches the result there. With an incoming ridge (no example has one) N enters. | none |
| EQ-090 | 3436 | dRad = c*N*r | strip_shape.py:1621 (coil_ridge_buildup) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | As N(R): called with ridge height 0 in every traced run, so the build-up is 0. | none |
| EQ-091 | 3437 | dRad/R > (sigma_y - sigma_T)/E | strip_shape.py:1622 (coil_ridge_buildup); strip_shape.py:1628 (coil_ridge_buildup) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | The yield test is evaluated as 'onset radius <= outer radius' (a boolean); with the ridge height 0 used in every traced run the onset is at infinity and the test is false at any scaling. | none |
| EQ-153 | 4147 | dT_b = 0.5*eta_x*dT_r | band_local.py:341 (local_changes) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+9 more) | The mid-bite temperature list is stored in the local-change dict but not carried into the result (key absent from the realistic-header result); the flow-stress change recomputes 0.5*dT_x inline. Inert in the output. | none |
| EQ-238 | 4933 | h = 0 | roll_stack.py:687 (solve_stack); roll_stack.py:732 (solve_stack) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+7 more) | Active-set logic of the kiss contact (booleans and sign tests with tolerances): a closed slice keeps h = 0 as a row of the system. Not perturbable by scaling; no traced kiss slice changes state under the scaled tests. | none |
| EQ-239 | 4933 | s = 0 | roll_stack.py:729 (solve_stack) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+7 more) | Opening test of a kiss slice (load below -tolerance): no traced slice is near the switch, so scaling the tolerance changes nothing. | none |
| EQ-240 | 4943 | delta(0) = 0 | roll_stack.py:335 (wr_bur_approach) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+7 more) | Guard returning zero approach for zero or negative line load; scaling the guard's comparison with 0 has no effect. Not exercised by a non-zero perturbation. | none |
| EQ-255 | 5308 | dsigma > 0 | band_roll_stack.py:2570 (_edge_entry) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+7 more) | Tight-edge status (dsigma > 0): in the mill-data example every edge is slack beyond the linear model, so the tight branch is never taken; scaling the threshold 0 has no effect. | none |
| EQ-256 | 5310 | -sigma_x < dsigma < 0 | band_roll_stack.py:2596 (_edge_entry) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+6 more) | Loose-edge status: the matched statement is the branch assignment (no number); every traced edge is slack (EDGE_SLACK_OUTSIDE_LINEAR_MODEL), so the branch result is unchanged. | none |
| EQ-258 | 5316 | sigma_x + dsigma >= k_f | band_roll_stack.py:2557 (_edge_entry) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+7 more) | Edge at the flow stress (sigma_x + dsigma >= k_f) is only tested for a tight edge; all traced edges are slack, so it never decides. | none |
| EQ-307 | 6003 | (entry thickness dF0 = F_hin*dh_in; flow stress dF/dY*dY; friction dF/dmu*dmu) | mill_dynamics.py:434 (_static_analytic) | D: D_cli_lengthwise_bands | The flow-stress branch of the analytic static check (mill_dynamics._static_analytic) is an analytic cross-check reported beside the state-space result; in the lengthwise example its output is not in the engine result. | none |
| EQ-322 | 6076 | dh/dS = M_eff/den | foil_gauge.py:277 (gauge_sensitivities) | P: P3_foil_setup_blank_quick | dh/dS is computed in gauge_sensitivities; on the set-up path (the only traced runs that executed it) it is not in the result; band_report prints it on the cause path. Also used in a regime test (dh_dgap < limit) that no traced case crosses. | none |
| EQ-349 | 6318 | h' = [ (2x/R)*h + s*4*mu*p/K_p ] / (h - 2K/K_p)   (s = +1 entry side, -1 exit side)   [D] | foil_bite.py:367 (numerator) | P: P1_foil_detailed, P1_foil_quick, P3_foil_setup_blank_quick | The numerator of h' is used only for its sign (entry check 'the strip cannot start thinning'); scaling cannot change a sign, so the measured 'none' is expected. Not dead: the check guards the domain. | none |
| EQ-352 | 6326 | h > 2K/K_p | foil_bite.py:343 (_solve_core) | P: P1_foil_detailed, P1_foil_quick, P3_foil_setup_blank_quick | Mattress limiting gauge 2K/K_p: the guard raises below it; the plain foil case (30 um) is far above it at any scaling. | none |
| EQ-354 | 6328 | t_min = 3.58*mu*D*(Y - sigma_mean)/E_roll | foil_bite.py:585 (_stone) | P: P1_foil_detailed, P1_foil_quick, P3_foil_setup_blank_quick | Stone's minimum thickness is computed (context only) and returned by the mattress bite, but the engine does not copy it into the result; it only raises a flag when the exit gauge is below it, which no traced case is. | none |
| EQ-357 | 6337 | tau_f = -mu*p | foil_bite.py:276 (residual) | P: P1_foil_detailed, P1_foil_quick, P3_foil_setup_blank_quick | The statement is the residual of a root search (exit contact zone); scaling a residual does not move its root, so the measured 'none' is a limit of the method. The zone length it defines enters the mattress bite when contact end zones are on. | none |

### (d) implemented, executed only by the test suite: 84

| id | doc line | formula | code | executed | finding |
|---|---|---|---|---|---|
| EQ-001 | 526,7635 | dh = (h/H)*dH | band_width.py:2284 (_ridge_proportional) | T only: T_test_band_foil | no-bite ridge estimate; needs an incoming ridge and no bite; only tests/test_band_foil builds that case. no-bite exit ridge = (h/H)*dH; band_width ratio h/H times entry ridge height |
| EQ-005 | 1231 | h_fp = h_bg + spray_mean_htc*2pi/phi | band_thermal.py:931 (footprint_equivalent_htc) | T only: T_test_band_thermal_check | needs width_model.spray_wetted_arc_rad; no example sets it. footprint-equivalent spray coefficient (reported beside the wetted-arc option) |
| EQ-008 | 1346 | V_r = u_x | mill_limits.py:457 (pass_quantities) | T only: T_test_mill_limits | slip-unknown fallback V_r = u_x: every traced case has a bite with a slip. fallback when slip unknown |
| EQ-033 | 2862 | u_op < u_crit(0) | band_diagnosis.py:1887 (_h_chatter) | T only: T_test_band_diagnosis, T_test_band_foil | else-branch of the chatter speed-margin rule (u_op below u_crit(0)): no plain run or example operates below the beta=0 critical speed; reachable by a case. chatter speed-margin rule |
| EQ-055 | 3121 | h(z) = h_bg + h_spray * sum_r share_r * weight_r(z) | roll_thermal.py:701 (_Problem.__init__); roll_thermal.py:707 (_Problem.__init__) | T only: T_test_band_thermal_independent_sources | option of the solver: rows of spray headers with their own coolant temperature (roll_thermal) or the strip thickness spring (halfspace_bite, half-space bite not selected in any example). several spray rows |
| EQ-078 | 3392 | wave: I = (pi*H_w/(2*L_w))^2 * 1e5                 [V: QCA-1; Bailey] | strip_shape.py:911 (i_units_from_wave); strip_buckling.py:482 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling, T_test_strip_shape | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it. wave height to I-units (strip_shape.i_units_from_wave and inline in strip_buckling.post_buckling) |
| EQ-088 | 3431 | C_h = (1-eta)*C_gap + eta*(h/H)*C_H | strip_shape.py:782 (crown_heredity) | T only: T_test_band_lengthwise, T_test_strip_shape | crown heredity; needs entry/gap crown inputs; no example sets them. crown heredity |
| EQ-093 | 3439 | R_on = c*r*R_i/(c*r - s*h) | strip_shape.py:1625 (coil_ridge_buildup) | T only: T_test_band_coil_winding, T_test_band_foil, T_test_band_lengthwise (+1 more) | onset radius of a ridge that yields; needs a non-zero ridge (incoming ridge input); every traced call has ridge height 0. onset radius |
| EQ-095 | 3442 | dh = 2*C*(F_hin/W + N_x'*E*xi/H)*dH/(1 + 2*C*Q_eff) | band_width.py:2322 (_ridge); band_width.py:2321 (_ridge) | T only: T_test_band_coil_winding, T_test_band_lengthwise | incoming-ridge transfer; needs an incoming ridge (width_model ridge input); no example has one. incoming ridge transfer |
| EQ-107 | 3466 | tau = E*W^2*theta/(6*a^2) | strip_shape.py:1882 (misalignment_shear_stress_pa) | T only: T_test_band_foil, T_test_strip_shape | span alignment check; no example sets its inputs. span shear from misalignment |
| EQ-108 | 3467 | m = dR/(R*W) | strip_shape.py:1892 (taper_equivalent_misalignment_rad) | T only: T_test_strip_shape | span alignment check; no example sets its inputs. roller taper as misalignment |
| EQ-109 | 3470 | sigma_2 = sigma_x/2 - sqrt(sigma_x^2/4 + tau^2) | strip_shape.py:1899 (second_principal_stress_pa) | T only: T_test_band_foil, T_test_strip_shape | span alignment check; no example sets its inputs. second principal stress (stable form) |
| EQ-110 | 3471 | theta_cr = (6*a^2/(E*W^2))*sqrt(s*(sigma_x + s)) | strip_shape.py:1910 (critical_misalignment_rad) | T only: T_test_band_foil, T_test_strip_shape | span alignment check; needs span misalignment inputs; no example sets them. critical misalignment |
| EQ-111 | 3472 | K*a = (a/W)*sqrt(12*sigma_x/E) | strip_shape.py:1972 (span_lateral_stress) | T only: T_test_band_foil, T_test_strip_shape | span alignment check; no example sets its inputs. tension-stiffening parameter, reported to justify neglecting it |
| EQ-112 | 3496 | q = 2*T*sin(wrap/2) | strip_shape.py:1923 (roller_deflection) | T only: T_test_strip_shape | roller deflection under wrap load; needs roller inputs; no example sets them. roller load |
| EQ-113 | 3496 | I_r = pi*(D^4 - (D - 2*w)^4)/64 | strip_shape.py:1924 (roller_deflection) | T only: T_test_strip_shape | roller deflection under wrap load; needs roller inputs; no example sets them. tube second moment |
| EQ-134 | 4058 | D = 6*sqrt(a*t_rev) | roll_skin.py:251 (surface_cycle) | T only: T_test_band_local, T_test_roll_skin | roll surface within one revolution; needs the spray-arc layout of width_model; no example sets it. depth of the surface layer |
| EQ-135 | 4059 | t_rev = 2*pi*R/V_r | band_width.py:3803 (roll_surface_cycle_section) | T only: T_test_band_local, T_test_roll_skin | roll surface within one revolution; needs the spray-arc layout of width_model; no example sets it. revolution time |
| EQ-136 | 4065 | T_s - T_c = q_b*A + (T_D - T_c)*B | band_width.py:3846 (roll_surface_cycle_section) | T only: T_test_band_local, T_test_roll_skin | roll surface within one revolution; needs the spray-arc layout of width_model; no example sets it. superposition of unit solutions |
| EQ-138 | 4085 | <h*(T_s - T_c)>/(<T_s> - T_c) | roll_skin.py:270 (surface_cycle); band_width.py:3855 (roll_surface_cycle_section) | T only: T_test_band_local, T_test_roll_skin | roll surface within one revolution; needs the spray-arc layout of width_model; no example sets it. effective coefficient over a revolution |
| EQ-173 | 4467 | G*a = mu*A*a | strip_buckling.py:196 (_count_positive) | T only: T_test_band_buckling_fe, T_test_benchmarks, T_test_strip_buckling | wavelength search eigenproblem (strip_buckling); needs buckling_model sine_mode_and_fe; no example sets it. generalised eigenvalue by inertia bisection |
| EQ-174 | 4484 | sigma_res = -E*1e-5*I | band_width.py:6312,6368 (_bf_state, _bf_table) | T only: T_test_band_buckling_fe | wavelength search for waves; needs buckling_model sine_mode_and_fe (detailed profile only); no example sets it. residual stress from the I-unit profile for the wavelength search |
| EQ-175 | 4535 | w = a*f(z)*cos(k*x) | strip_buckling.py:478 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it. mode ansatz; enters through the saturated stress |
| EQ-176 | 4536 | sigma(z; a) = sigma_T + sigma_res(z) + (E*k^2*a^2/4)*(f^2 - m) | strip_buckling.py:478 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it. stress at amplitude a |
| EQ-177 | 4536 | m = Int f^2/W | strip_buckling.py:477 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it.  |
| EQ-179 | 4538 | Phi = Int f^4 - (Int f^2)^2/W | strip_buckling.py:462 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it.  |
| EQ-180 | 4539 | a^2 = 4*(N - R)/(E*k^2*Phi) | strip_buckling.py:475 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it. post-buckling amplitude |
| EQ-181 | 4539 | H = 2*a | strip_buckling.py:480 (post_buckling) | T only: T_test_band_buckling_fe, T_test_strip_buckling | post-buckling amplitude (strip_buckling); part of the wavelength search option; no example sets it. peak to valley |
| EQ-184 | 4553 | w = a*\|f\|*(1 + cos(k*x)) | strip_buckling.py:547 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it. one-sided mode on a table; enters through g1 |
| EQ-185 | 4554 | g1 = rho*g*t*Int \|f\| | strip_buckling.py:547 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it. gravity term |
| EQ-186 | 4554 | R_s = 2*D*Int f''^2/(t*k^2) | strip_buckling.py:546 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it. bending of the mean lift |
| EQ-187 | 4555 | c2 = t*k^2*(N - R - R_s)/2 | strip_buckling.py:551 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it.  |
| EQ-188 | 4555 | c4 = E*t*k^4*Phi/8 | strip_buckling.py:548 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it.  |
| EQ-189 | 4559 | c4*a^3 - c2*a + g1 = 0 | strip_buckling.py:556 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it. wave height on the table (Newton) |
| EQ-208 | 4697 | P = -sigma_r | wound_roll.py:219 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. pressure = -radial stress |
| EQ-209 | 4698 | y = d_sigma_r | wound_roll.py:225 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. radial stress increment of a lap |
| EQ-210 | 4698 | d_sigma_t = y + r*y' | wound_roll.py:229 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. hoop increment from equilibrium |
| EQ-211 | 4699 | eps_t = (d_sigma_t - nu*d_sigma_r)/E_t | wound_roll.py:221 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. orthotropic law inside the lap ODE coefficients |
| EQ-212 | 4704 | E_t/E_c = 0 | wound_roll.py:214 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. rigid core default |
| EQ-214 | 4705 | sigma_r += y | wound_roll.py:241 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it.  |
| EQ-215 | 4705 | += y + r*y' | wound_roll.py:244 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it.  |
| EQ-216 | 4706 | u = r*((y + r*y') - nu*y)/E_t | wound_roll.py:239 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. radial displacement |
| EQ-217 | 4709 | E_r = E_t/ratio | wound_roll.py:127 (radial_modulus_pa) | T only: T_test_band_coil_winding, T_test_wound_roll | radial law options of the coil winding model; no example sets it. radial law option |
| EQ-218 | 4711 | E_r = K2*(P + K1) | wound_roll.py:129 (radial_modulus_pa) | T only: T_test_band_coil_winding, T_test_wound_roll | radial law options of the coil winding model; no example sets it. Pfeiffer radial law option |
| EQ-220 | 4730 | g(P) = g0*P_a/(P + P_a) | wound_roll.py:133 (radial_modulus_pa); wound_roll.py:197 (WoundLane.gap_under_pressure_m) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model with air gap; no example sets it. air gap under pressure |
| EQ-221 | 4731 | 1/E_r,eq = (h/(h + g))/E_r + (g/(h + g))/(P + P_a) | wound_roll.py:135 (radial_modulus_pa) | T only: T_test_wound_roll | radial law options of the coil winding model; no example sets it. series stiffness with air gap |
| EQ-223 | 4741 | sigma_r(r) = -(T_w/2)*(1 + beta*r_c^2/r^2)*ln((R^2 + beta*r_c^2)/(r^2 + beta*r_c^2)) | wound_roll.py:340 (isotropic_rigid_core_closed_form) | T only: T_test_wound_roll | closed-form check used by tests only. closed form used as a check |
| EQ-224 | 4742 | beta = (1 - nu)/(1 + nu) | wound_roll.py:338 (isotropic_rigid_core_closed_form) | T only: T_test_wound_roll | closed-form check used by tests only. closed-form constant |
| EQ-225 | 4752 | h0 = C*R*(6*mu_g*U/T)^(2/3) | wound_roll.py:375 (entrained_air_film_m) | T only: T_test_wound_roll | entrained air film; coil winding option; no example sets it. entrained air film |
| EQ-226 | 4752 | H''' = (1 - H)/H^3 | wound_roll.py:353 (f) | T only: T_test_wound_roll | foil-bearing constant of the entrained-air film (RK4); coil winding option; no example sets it. foil bearing equation (RK4) |
| EQ-228 | 4787 | eps_j = (s_j - s0)/s0 - e_j | wound_roll.py:441 (allocate_tension) | T only: T_test_band_coil_winding, T_test_wound_roll | lane tension allocation of the coil winding model; no example sets it. lane strain |
| EQ-229 | 4787 | sigma_j = min(max(E*eps_j, 0), sigma_y) | wound_roll.py:442 (allocate_tension) | T only: T_test_band_coil_winding, T_test_wound_roll | lane tension allocation of the coil winding model; no example sets it. lane stress |
| EQ-230 | 4788 | eps_p,j = max(0, eps_j - sigma_y/E) | wound_roll.py:442 (allocate_tension) | T only: T_test_band_coil_winding, T_test_wound_roll | lane tension allocation of the coil winding model; no example sets it. lane plastic strain |
| EQ-246 | 5208 | y(x) = a + theta*x + sum_j c(\|x\|, \|x_j\|)*F_j | roll_stack.py:1115 (_FullModel.__init__) | T only: T_test_roll_stack_full | full-length roll-stack model; no example sets it. roll axis deflection of the full stack |
| EQ-247 | 5213 | y_b(+-L_s/2) - R_side/k_side = S_side | roll_stack.py:1312 (solve_full_stack) | T only: T_test_roll_stack_full | full-length (asymmetric) roll-stack model; needs width_model.roll_stack full_length options (tilt, offset); no example sets it. screw-position bearing condition |
| EQ-249 | 5215 | R_R = R_L | roll_stack.py:1300 (solve_full_stack) | T only: T_test_roll_stack_full | full-length (asymmetric) roll-stack model; needs width_model.roll_stack full_length options (tilt, offset); no example sets it. equal screw loads of the base state |
| EQ-269 | 5417 | eta = eta0*exp{(ln eta0 + 9.67)*[(1 + p/196.2 MPa)^z - 1]} | bite_tribology.py:424 (Lubricant.dynamic_viscosity_pa_s) | T only: T_test_benchmarks, T_test_bite_tribology | Roelands pressure law option (tribology pressure_law roelands); no example sets it. Roelands pressure law option |
| EQ-270 | 5452 | mu = A*mu_c + (1 - A)*mu_v | bite_tribology.py:845 (_load_sharing) | T only: T_test_band_friction_identification, T_test_band_local, T_test_bite_tribology | load-sharing friction closure option; no example selects it. load-sharing friction option |
| EQ-271 | 5525 | plateau_exponential:  mu(u) = mu_op + A [exp(-u/u0) - exp(-u_op/u0)]      u0 in (0, 100] m | bite_tribology.py:1069 (speed_law_friction) | T only: T_test_speed_law | tribology.speed_law option; no example sets it. speed law option |
| EQ-272 | 5526 | power:                mu(u) = mu_op (u/u_op)^(-n),   u >= valid_from_m_s    n in [0, 2] | bite_tribology.py:1071 (speed_law_friction) | T only: T_test_speed_law | tribology.speed_law option; no example sets it. speed law option |
| EQ-284 | 5617 | sigma = sigma_y + K*eps^n | materials.py:58 (PowerHardeningLaw.stress) | T only: T_test_bite_tribology | power hardening law option; no example selects it (they use supplied flow stress or Voce). power hardening law |
| EQ-288 | 5700 | sigma = (s_v + theta4*eps)*(1 - exp(-theta0*eps/s_v)) | bite_tribology.py:1449 (TomeVoceHardening._sigma) | T only: T_test_band_rate_temperature, T_test_bite_tribology | Tome-Voce hardening law option; no example selects it. Tome-Voce law |
| EQ-292 | 5826 | mu_c = (mu - (1 - A)*mu_v)/A | band_process.py:2376 (implied_contact_friction) | T only: T_test_band_friction_identification | load-sharing friction identification; needs tribology.friction_closure load_sharing_curve plus logged force; no example sets it. contact friction from the identified friction |
| EQ-300 | 5954 | A         = \|sin(pi L/lambda) / (pi L/lambda)\|   mean over a weighed piece of length L | setup_targets.py:504 (averaging_factor) | T only: T_test_setup_check_targets | weighed-piece averaging of the gauge budget; needs targets.weighed_piece_length_m; no example sets it. averaging over a weighed piece |
| EQ-327 | 6141 | S = 1 - spot(jw)*T1(jw)*exp(-jw*theta) | foil_gauge.py:358 (Loop.sensitivity) | T only: T_test_foil_gauge | Smith-predictor form of the foil gauge loop; needs foil_gauge_control.smith_predictor; no example sets it. Smith predictor sensitivity |
| EQ-328 | 6141 | T1 = L1/(1 + L1) | foil_gauge.py:358 (Loop.sensitivity) | T only: T_test_foil_gauge | Smith-predictor form of the foil gauge loop; needs foil_gauge_control.smith_predictor; no example sets it.  |
| EQ-329 | 6146 | S = 1 - T0*exp(-s*theta) | foil_gauge.py:358 (Loop.sensitivity) | T only: T_test_foil_gauge | Smith-predictor form of the foil gauge loop; needs foil_gauge_control.smith_predictor; no example sets it. no-spot case of the same line |
| EQ-331 | 6168 | \|S\| < 1 | foil_gauge.py:482 (analyse_loop) | T only: T_test_foil_gauge | attenuation band \|S\| < 1 of the gauge loop; computed only when foil_gauge_control has a loop; no example reaches this line. attenuation band |
| EQ-362 | 6364 | W_bar = W*E_R*/(R*Y_s^2) | benchmarks.py:491,942 (_half_space, _mattress) | T only: T_test_benchmarks | benchmark module (BT-S1 published cases); called by tests/test_benchmarks only, not by the engine. dimensionless load (benchmark) |
| EQ-364 | 6518 | g = g0 + x^2/R - (4/(pi*E_R*)) Int p ln\|x - x'\| dx' | halfspace_bite.py:346 (hertz_self_check) | T only: T_test_halfspace_bite | self-check of the half-space bite; tests only. half-space roll gap |
| EQ-365 | 6584 | h_p = g + c_s*p | halfspace_bite.py:438 (_Problem.__init__) | T only: T_test_band_friction_identification, T_test_band_rate_temperature, T_test_benchmarks (+1 more) | option of the solver: rows of spray headers with their own coolant temperature (roll_thermal) or the strip thickness spring (halfspace_bite, half-space bite not selected in any example). strip thickness spring |
| EQ-366 | 6584 | c_s = (h0 + h1)/2/E_s* | halfspace_bite.py:438 (_Problem.__init__) | T only: T_test_band_friction_identification, T_test_band_rate_temperature, T_test_benchmarks (+1 more) | option of the solver: rows of spray headers with their own coolant temperature (roll_thermal) or the strip thickness spring (halfspace_bite, half-space bite not selected in any example).  |
| EQ-393 | 6808 | beta_rate = F_Y*Y*m/(Q*h_mean*ln(h0/h1)) | band_process.py:890 (rate_sensitivity_damping) | T only: T_test_band_rate_temperature | needs hardening.rate_temperature (rate sensitivity m); no example sets it; reported only, never enters the stability calculation by design. rate-sensitivity damping (reported only) |
| EQ-394 | 6808 | F_Y = dF/dY | mill_dynamics.py:606 (_central_bite) | T only: T_test_mill_dynamics | mill_dynamics.flow_stress_sensitivity; reached only from tests/test_mill_dynamics (mill_dynamics.flow_stress_sensitivity is not called on any traced engine path). central difference dF/dY (mill_dynamics._central_bite) |
| EQ-395 | 6809 | Q = -F_h | band_process.py:888 (rate_sensitivity_damping) | T only: T_test_band_rate_temperature | needs hardening.rate_temperature (rate sensitivity m); no example sets it; reported only, never enters the stability calculation by design.  |
| EQ-396 | 6853 | f > 1/(2*dt) | band_sensors.py:311 (gauge_row) | T only: T_test_band_sensors_gauge | thickness-gauge spot averaging; needs measurement.thickness_gauge; no example sets it. aliasing |
| EQ-397 | 6856 | G = 0.5 | band_sensors.py:351 (resolvable_pitch) | T only: T_test_band_sensors_gauge | thickness-gauge resolvable pitch; needs measurement.thickness_gauge; no example sets it. resolvable pitch (bisection on G = 0.5) |
| EQ-418 | 4454 | sigma(z) = sigma_T + lambda*sigma_res(z) | strip_buckling.py:196 (_count_positive) | T only: T_test_band_buckling_fe, T_test_benchmarks, T_test_strip_buckling | wavelength search eigenproblem (strip_buckling); needs buckling_model sine_mode_and_fe; no example sets it. scaled residual stress of the eigenproblem |
| EQ-419 | 4461 | A(k)*a = lambda*G(k)*a | strip_buckling.py:196 (_count_positive) | T only: T_test_band_buckling_fe, T_test_benchmarks, T_test_strip_buckling | wavelength search eigenproblem (strip_buckling); needs buckling_model sine_mode_and_fe; no example sets it. eigenproblem |
| EQ-421 | 4556 | N - R - R_s >= (2/(t*k^2))*(3*g1*sqrt(3*c4/2))^(2/3) | strip_buckling.py:550 (dead_load_lift); strip_buckling.py:549 (dead_load_lift) | T only: T_test_band_buckling_fe, T_test_strip_buckling | lift on a table (strip_buckling); part of the wavelength search option; no example sets it. lift on a table |
| EQ-423 | 4699 | eps_r = d_sigma_r/E_r - nu*d_sigma_t/E_t | wound_roll.py:221 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | coil winding model; needs width_model.coil_winding; no example sets it. radial constitutive law inside the lap ODE coefficients |
| EQ-425 | 5005 | p = p_c - Q*(h - 0.12 mm) | benchmarks.py:1703 (_jia11_state) | T only: T_test_benchmarks | benchmark module (P3-JIA11 roll stack); tests only. benchmark strip law of P3-JIA11 (linear, evaluated by roll_stack._residual) |
| EQ-431 | 6141 | L1 = (w_c/s)*1/(1 + s/w_T)* 1/(1 + s*tau_g) | foil_gauge.py:349 (Loop.open_loop) | T only: T_test_foil_gauge | Smith-predictor form of the foil gauge loop; needs foil_gauge_control.smith_predictor; no example sets it. Smith model loop |
| EQ-433 | 6806 | F_hdot_rate = -F_Y*Y*m*l_d/(h_mean*u* ln(h0/h1)) | band_process.py:889 (rate_sensitivity_damping) | T only: T_test_band_rate_temperature | needs hardening.rate_temperature (rate sensitivity m); no example sets it; reported only, never enters the stability calculation by design. rate damping term (reported only) |

### (f) written in the document, no code found that evaluates it: 20

| id | doc line | formula | code | executed | finding |
|---|---|---|---|---|---|
| EQ-003 | 765 | D*w'''' + N*w'' + (E*t/R^2)*w = 0 | none found | never | derivation step: the shell equation is not integrated; only its dispersion minimum (EQ for k^4, the wavelength in strip_shape.shell_buckling_wavelength_m) is evaluated |
| EQ-056 | 3166 | -k_r*dT/dr = h*T | none found | never | derivation step: the mantle condition of the fall-off derivation is not evaluated; only its consequence beta*J1 = Bi*J0 (roll_thermal.falloff_beta) is |
| EQ-073 | 3376 | eps -> n*dR/(2*C*N_x'*E_strip) | none found | never | limit of the transfer when feedback dominates: stated, not evaluated as such (the full transfer EQ for T is evaluated) |
| EQ-101 | 3462 | I = t*W^3/12 | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (tau = E*W^2*theta/(6*a^2) in strip_shape.misalignment_shear_stress_pa) |
| EQ-102 | 3464 | v(0) = v'(0) = 0 | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (tau, misalignment_shear_stress_pa) |
| EQ-103 | 3464 | v'(a) = theta | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (tau, misalignment_shear_stress_pa) |
| EQ-104 | 3465 | v''(a) = 0 | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (tau, misalignment_shear_stress_pa) |
| EQ-105 | 3465 | v = theta*x^2/a - theta*x^3/(3*a^2) | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (tau, misalignment_shear_stress_pa) |
| EQ-106 | 3466,7334 | V = 2*E*I*theta/a^2 | none found | never | shear force of the span beam: not evaluated by the package (only by tests/test_strip_shape.py per section 13); the code uses tau |
| EQ-114 | 3511 | w = -beta*E*r*(l_d^2/k_f)*d2eps/dz2 | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (the lateral-flow filter F, strip_shape._filter) |
| EQ-115 | 3513 | eps + w = eps_h | none found | never | derivation step: the code does not evaluate it; only its consequence is evaluated (the lateral-flow filter F, strip_shape._filter) |
| EQ-178 | 4537 | Pi(a) = -(t*k^2/4)*(N - R)*a^2 + (E*t*k^4*Phi/32)*a^4 | none found | never | derivation step: not evaluated itself; the code evaluates its consequence (the minimiser a^2 = 4*(N - R)/(E*k^2*Phi), strip_buckling.post_buckling) |
| EQ-182 | 4541 | (pi*H/(2*L_w))^2 = (sigma_c - sigma_cr)/(E*(1 - m)) | none found | never | derivation step: not evaluated itself; the code evaluates its consequence (a^2 and wave_i_units in strip_buckling.post_buckling; this identity is stated, not computed) |
| EQ-183 | 4542 | sigma = -sigma_cr | none found | never | derivation step: not evaluated itself; the code evaluates its consequence (the saturated stress list of strip_buckling.post_buckling) |
| EQ-213 | 4704 | E_c = E_core*wall/r_c | none found | never | core stiffness E_c is an input (width_model.coil_winding.core_stiffness_pa); the thin-tube formula is guidance, not evaluated |
| EQ-310 | 6009 | dh -> 0 | none found | never | a limit (property) of the model, stated in the text; not a separate relation the code evaluates (the full relation is evaluated; checked in tests) |
| EQ-311 | 6009 | dh -> (h1/h0)*dh_in | none found | never | a limit (property) of the model, stated in the text; not a separate relation the code evaluates (the full relation is evaluated; checked in tests) |
| EQ-380 | 6703 | u_crit = C*(K+Q_s)*L*h0/(M*N*E) | none found | never | single-DOF benchmark: evaluated only inside tests/test_chatter.py, not in physicroll/ |
| EQ-381 | 6704 | omega = sqrt((K+Q_s)/M) | none found | never | single-DOF benchmark frequency: evaluated only inside tests/test_chatter.py, not in physicroll/ |
| EQ-420 | 4555 | Pi_t(a) = -(c2/2)*a^2 + (c4/4)*a^4 + g1*a | none found | never | derivation step: not evaluated itself; the code evaluates its consequence (the lift condition and the table root in strip_buckling.dead_load_lift) |

### For reference: (a) and (b)

Listed with the parts of the result that moved, in `equations.csv` (columns executed_P, executed_D, reaches). Breakdown of reaches over the coded records (None = not executed in P or D, or no code): None: 104, error under perturbation: 1, none: 20, numbers: 226, shortlist: 7.

## 4. Method, limits, reproduction

**Step 1, extraction.** `extract.py` takes every line of a fenced block that holds a relation
marker (`=`, `≈`, `∝`, `<`, `>`, `≤`, `≥`, `->`, `integral`, `Int `) and every inline code span
holding one, including spans that wrap over a line break (19 hits a line-by-line count misses). The
hand classification is in `spec1.py` … `spec6.py`: one entry per hit with the kind, the code
location (file, a regular expression for the evaluating line, optionally the function) and a
note. `classify.py build` merges exact duplicate texts into one record (`records.json`).
One record = one distinct hit text; a fenced line that states two or three relations
(e.g. `U_mean = …, theta0 = …, Y_ps = …`) stays one record.

**Step 2, mapping.** Each regular expression was written after reading the function; it must
resolve to executable lines outside docstrings and comments (`codemap.py`), otherwise
`classify.py` reports it. "Derivation steps" (boundary conditions of a beam, an energy
functional whose minimiser is coded, a constitutive assumption whose closed-form consequence is
coded) are recorded as `code: none found` with the consequence named; they are honest (f)
entries, not missing physics. Where a relation has more than one implementation (half and
full roll-stack model; pitch laws in `band_signatures` and inline in `band_diagnosis`) all are
listed.

**Step 3, execution.** `trace_runs.py` records executed lines of `physicroll/` with
`sys.monitoring` (LINE events, each location disabled after its first hit, so the overhead is
negligible). The engine's spawn pools (`setup_check.run_jobs`, `setup_sensitivity.run_states`,
`band_survey._parallel_rows`) are forced serial by making `multiprocessing.get_context` raise
`OSError` in the harness: every pool already falls back to running the same jobs in the calling
process (documented as giving identical results), so the tracer sees the workers' lines. Runs:
P1 foil mill (quick, detailed), P2 sheet mill (quick, detailed), P3 blank set-up check on the
foil mill with the battery current-collector product (quick); D: the nine `scenarios/` examples
as `band_cli` runs them (`diagnose(case)`), the product survey (`survey_with_mills()`), and the
three set-up examples as the app runs them (table run and the "what moves it" sensitivity run,
quick profile, `path='setup'`). T: 26 test modules picked by grepping `tests/` for the functions
of records not executed in P or D (`t_modules.txt`). A record counts as executed when one of its
evaluating statements ran (`exec_analysis.py`, `exec.json`).

**Step 4, contribution.** `perturb.py` rewrites, in the harness process only, the outermost
function holding the record's executed statements (parsed from the source, instrumented,
compiled with the module's globals, swapped in through `__code__`; no file changes): the value
an assignment produces, a return value, the arguments of an `append`-style call, or the
compared quantities of an `if` (criteria) are multiplied by 1.05; when that changes nothing,
by 2 and by 0.5. Module constants are replaced on the module. The run used is the cheapest
traced run that executed the statement, preferring a cause-finding run (its result carries the
shortlist) when it costs at most twice the cheapest. The canonical result text is compared with
the unperturbed traced run; the unperturbed repeats were byte-identical (`perturb/BASE__*.json`).
`shortlist` = a hypothesis score, standing or rank (or the leading hypotheses / survey
rankings) moved; `numbers` = any other value of the result moved; `none` = identical at all
three factors. A crash under perturbation is recorded as such and counted as reaching the
result. Criteria were run a second time in threshold mode (`perturb.py criteria`, factors
`c1.05`, `c2`, `c0.5`): every comparison inside the statement has its right-hand operand scaled
(for the one chained comparison, EQ-265, the two outer bounds: factors `t…`), because scaling the
value an `ev.append(...)` produces does not move the threshold inside it. A record counts as
reaching the result if any of its runs changed it. Unperturbed repeats were made for
P1_foil_quick, P3_foil_setup_blank_quick, D_cli_bearing_order, D_cli_realistic_header and
D_app_setup_check_table_quick (the runs most perturbations use). Records whose statements are identical share one perturbation.

**Limits.**
- Statement-level scaling is a proxy: it moves the value the statement produces, which for a
  returned dict or an `out.update(...)` moves several quantities at once (records sharing such a
  statement share the answer).
- A criterion moves the result only when a case sits near its threshold; `none` for a
  criterion means "no measured case is near the threshold", not "the rule is dead".
- "Executed" is per statement, not per branch value; one plain run per mill is one case of
  many. Records that act only with optional inputs are in (b) with the example that exercises
  them; a record in (e) can still be reached by a case with the right inputs: "never executed"
  is not "dead code".
- `none` can also mean the value is reported in a part of the result that the scaled
  statement does not feed (e.g. a value recomputed later), or that a value is rounded in text.
- The T set traces only the listed test modules, not the whole suite.
- Scaling cannot move a value used only for its sign, the root of a residual, a boolean, or a
  constant copied into a dataclass default at import; those records carry a note
  (`by_reading.json`), and three of them (EQ-041, EQ-236, EQ-242) are answered by reading.
- Comparison is of the result JSON only; the HTML report is rendered from it, except for a
  few values `band_report` reads elsewhere.

**Reproduce** (from this folder, Python 3.12, `PYTHONPYCACHEPREFIX=$PWD/pycache` keeps byte
code out of the repository):

```
python3.12 extract.py /home/user/PhysicRollModel/docs/band-diagnosis.md raw_hits.json
python3.12 classify.py build            # records.json (classify.py check prints the mapping)
python3.12 trace_runs.py all            # traces/ and results/ for every P and D run
cat t_modules.txt | xargs -P 2 -I{} python3.12 trace_runs.py tests {}
python3.12 exec_analysis.py             # exec.json
python3.12 perturb.py plan && python3.12 perturb.py all
python3.12 build_report.py && python3.12 make_report.py
```
Logs: `trace_runs.log`, `t_runs.log`, `perturb.log`, `base.log`, `perturb/*.json`.


## 5. Spot check (15 records, `random.Random(20261201).sample`)

| id | doc line | kind | formula | code | executed | reaches |
|---|---|---|---|---|---|---|
| EQ-039 | 2978 | model | rho*c*dT/dt = k_r*(1/r)*d/dr(r*dT/dr) + k_z*d2T/dz2                      [V] | roll_thermal.py:653 (_Problem.__init__); roll_thermal.py:651 (_Problem.__init__) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | numbers (width, thermal_check) |
| EQ-063 | 3335 | model | sigma_res = -E*(eps - mean(eps)) | strip_shape.py:1132 (flatness_from_elongation) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+2 more) | numbers (width) |
| EQ-074 | 3381 | model | dP'_max = N_x'*(sigma_T + sigma_cr) | strip_shape.py:1500 (thermal_stripe_flatness) | P: P1_foil_detailed, P1_foil_quick, P2_sheet_detailed (+1 more) | numbers (width) |
| EQ-108 | 3467 | model | m = dR/(R*W) | strip_shape.py:1892 (taper_equivalent_misalignment_rad) | T only: T_test_strip_shape | - |
| EQ-109 | 3470 | model | sigma_2 = sigma_x/2 - sqrt(sigma_x^2/4 + tau^2) | strip_shape.py:1899 (second_principal_stress_pa) | T only: T_test_band_foil, T_test_strip_shape | - |
| EQ-113 | 3496 | definition | I_r = pi*(D^4 - (D - 2*w)^4)/64 | strip_shape.py:1924 (roller_deflection) | T only: T_test_strip_shape | - |
| EQ-123 | 3798 | definition | u_j = m_j - m_bar | band_sensors.py:539 (readings) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+9 more) | numbers (measurement) |
| EQ-129 | 3917 | model | dp0'(z) = M_mu*dmu(z) | band_width.py:2659 (_friction_row); band_width.py:2761 (friction_stripes_section) | D: D_cli_battery_foil | numbers (width) |
| EQ-140 | 4141 | definition | dT_r = T_r,actual - T_r,healthy | band_local.py:422 (local_state_section) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+9 more) | numbers (width, measurement) |
| EQ-161 | 4203 | model | dh_X,k = G(lam_k)*dp0'_X,k,   G = 2*C/(1 + 2*C*Q_eff)                   (with th | strip_shape.py:734 (transfer_force_profile) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+9 more) | numbers (width, measurement) |
| EQ-163 | 4205 | model | I_T = thermal_flatness_term(z, T_x)                                     (first p | band_local.py:595 (source_terms) | D: D_app_along_coil_sens_quick, D_app_along_coil_table_quick, D_app_setup_check_sens_quick (+9 more) | numbers (width, measurement) |
| EQ-172 | 4325 | model | u* <- clip(u* - 0.1*d, lowest, highest level) | flatness_control.py:348 (ZoneController.step) | D: D_cli_battery_foil | numbers (width, flags) |
| EQ-215 | 4705 | model | += y + r*y' | wound_roll.py:244 (WoundLane.add_layer) | T only: T_test_band_coil_winding, T_test_wound_roll | - |
| EQ-292 | 5826 | model | mu_c = (mu - (1 - A)*mu_v)/A | band_process.py:2376 (implied_contact_friction) | T only: T_test_band_friction_identification | - |
| EQ-394 | 6808 | definition | F_Y = dF/dY | mill_dynamics.py:606 (_central_bite) | T only: T_test_mill_dynamics | - |

## 6. Can a relation move the ranking of a worked example?

Method: every record of categories (a), (b) and (c) (254) was perturbed on each cause-path worked example that carries observations and executes it (battery_foil, lengthwise_bands, thin_gauge_chatter, bearing_order, realistic_header, mill_data, run as `band_cli` runs them), at factors 2 and 0.5; at 1.05 only where 2 or 0.5 moved a hypothesis (`perturb2.py`, `plan2.json`, `perturb2/`). Criteria with a comparison were scaled at their thresholds. Records with the same statements on one example share a run (787 record-example pairs). 216 of the 254 records execute on at least one of the six examples.

| effect on at least one example | records |
|---|---|
| a hypothesis score changes | 56 |
| a standing changes | 8 |
| the order of the shortlist changes | 28 |
| the leading cause changes | 6 |
| no score changes at factor 2 or 0.5 (executed on the examples) | 160 |

### Records that changed the leading cause (6 records, 9 cases)

| id | formula | example | factor | leader before | leader after |
|---|---|---|---|---|---|
| EQ-043 | h = background_htc + spray_mean_htc * weight(z,t)                      | lengthwise_bands | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-044 | W_eff = 2*standoff*tan(angle/2)*cos(offset) | battery_foil | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-044 | W_eff = 2*standoff*tan(angle/2)*cos(offset) | mill_data | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-075 | \|dh\| = (n*dR_peak - 2*C(2b)*dP'_max)/(1 + 2*C(2b)*Q) | lengthwise_bands | 0.5 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-273 | w_pl = (2/sqrt(3))*Y_mean*ln(h_entry/h_exit)        [D]   (homogeneous | lengthwise_bands | 0.5 | nozzle_thermal_stripe | cooling_zone_switching_transient, nozzle_thermal_stripe |
| EQ-369 | f = u_x/V_r - 1 | lengthwise_bands | 1.05 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-369 | f = u_x/V_r - 1 | lengthwise_bands | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-391 | W_eff = W*cos(offset) | battery_foil | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |
| EQ-391 | W_eff = W*cos(offset) | mill_data | 2 | nozzle_thermal_stripe | cooling_zone_switching_transient |

A 5 % change was enough to move a score or standing for 8 records: EQ-071, EQ-191, EQ-244, EQ-347, EQ-369, EQ-385, EQ-388, EQ-389.

The 160 records that run on these examples but moved no score at 2 or 0.5 feed the cards and the report, not the ranking. The result sections they move (first pass and this pass; number of these records moving each): width 101, measurement 45, flags 40, gauge_control 33, mill_limits 26, foil_regime 23, levers 21, hypotheses 17, process 14, drive 13, chatter 11, schedule_sweep 9.

Per record and example, `equations.csv` column `shortlist_effect` says which of score, standing, order, leader moved; `equations.json` keeps the before/after score, standing and rank of every hypothesis that moved.

Not complete: 0 records lack a factor-2 or 0.5 run on some example (); runs that failed or timed out: 16.

**Limits.** Six synthetic examples, four of them lengthwise cases on nearly the same battery-foil pass; a factor of 2 or 0.5 on one relation is a probe of whether the ranking can react, not an uncertainty estimate. A relation that moves no score here can still move one in a case whose observations sit near its thresholds.


## 7. Proposed actions for categories (c) and (f) (proposals only, nothing changed)

| id | cat | formula | action | detail |
|---|---|---|---|---|
| EQ-026 | c | h0/R <= 0.05 | leave | guard of the bite model; rightly inactive on these cases |
| EQ-027 | c | width/h0 >= 20 | leave | guard of the bite model; rightly inactive on these cases |
| EQ-034 | c | red > 0.02 | leave | evidence rule; acts when a case is near a 2 % reduction |
| EQ-080 | c | q = -(sigma_T + sigma_res) | leave | used for its sign only (net compression or not); correct as coded |
| EQ-089 | c | N(R) = (R - R_i)/h | wire it or drop it | coil build-up always called with ridge height 0 in the per-pass coil check (band_width line 3448): either pass the ridge (or drop the call) or say in 7.2 that only r_crit is used without an incoming ridge |
| EQ-090 | c | dRad = c*N*r | wire it or drop it | as EQ-089 |
| EQ-091 | c | dRad/R > (sigma_y - sigma_T)/E | wire it or drop it | as EQ-089: the yield test is always false with a zero ridge |
| EQ-153 | c | dT_b = 0.5*eta_x*dT_r | wire it or drop it | mid-bite temperature list computed but not copied to the result; the flow-stress change recomputes 0.5*dT_x inline: copy it to width.local_state or remove it |
| EQ-238 | c | h = 0 | leave | active-set logic of the kiss; correct as coded |
| EQ-239 | c | s = 0 | leave | active-set logic of the kiss; correct as coded |
| EQ-240 | c | delta(0) = 0 | leave | zero-load guard of the approach |
| EQ-255 | c | dsigma > 0 | leave | edge status; every traced edge is slack (consider a worked example with a tight edge) |
| EQ-256 | c | -sigma_x < dsigma < 0 | leave | edge status; as EQ-255 |
| EQ-258 | c | sigma_x + dsigma >= k_f | leave | edge status; as EQ-255 |
| EQ-307 | c | (entry thickness dF0 = F_hin*dh_in; flow stress dF/dY*dY; fr | wire it or drop it | analytic static check (flow-stress input) computed but not in the engine result: report it beside the state-space value or drop it |
| EQ-322 | c | dh/dS = M_eff/den | wire it or drop it | dh/dS computed on the set-up path but not in its result: copy it or drop it there |
| EQ-349 | c | h' = [ (2x/R)*h + s*4*mu*p/K_p ] / (h - 2K/K_p)   (s = +1 en | leave | sign test guarding the domain; correct as coded |
| EQ-352 | c | h > 2K/K_p | leave | guard (mattress limiting gauge); rightly inactive on these cases |
| EQ-354 | c | t_min = 3.58*mu*D*(Y - sigma_mean)/E_roll | wire it or drop it | Stone's minimum thickness returned by the mattress bite but not copied into the result (only a flag below it): copy it to the bite block or drop the [M] formula from 10.2 |
| EQ-357 | c | tau_f = -mu*p | leave | residual of a root search; the method cannot perturb it, the zone it defines is used |
| EQ-003 | f | D*w'''' + N*w'' + (E*t/R^2)*w = 0 | fix the document | mark as derivation: 'from which the wavelength 2*pi/k follows (evaluated)'; not an evaluated equation |
| EQ-056 | f | -k_r*dT/dr = h*T | fix the document | mark the mantle condition as the assumption of the fall-off derivation, not a computed relation |
| EQ-073 | f | eps -> n*dR/(2*C*N_x'*E_strip) | fix the document | word as a limit: 'in the limit of dominant feedback the transfer tends to …' (not evaluated) |
| EQ-101 | f | I = t*W^3/12 | fix the document | move the beam derivation (I, boundary conditions, v(x)) to a derivation note; only tau is evaluated |
| EQ-102 | f | v(0) = v'(0) = 0 | fix the document | as EQ-101 |
| EQ-103 | f | v'(a) = theta | fix the document | as EQ-101 |
| EQ-104 | f | v''(a) = 0 | fix the document | as EQ-101 |
| EQ-105 | f | v = theta*x^2/a - theta*x^3/(3*a^2) | fix the document | as EQ-101 |
| EQ-106 | f | V = 2*E*I*theta/a^2 | fix the document | say the shear force V is a test check, not computed by the tool |
| EQ-114 | f | w = -beta*E*r*(l_d^2/k_f)*d2eps/dz2 | fix the document | mark the lateral-flow relation as the assumption from which F is derived |
| EQ-115 | f | eps + w = eps_h | fix the document | as EQ-114 |
| EQ-178 | f | Pi(a) = -(t*k^2/4)*(N - R)*a^2 + (E*t*k^4*Phi/32)*a^4 | fix the document | word as 'minimising the energy Pi(a) gives' (Pi itself is not evaluated) |
| EQ-182 | f | (pi*H/(2*L_w))^2 = (sigma_c - sigma_cr)/(E*(1 - m)) | fix the document | state as a consequence (narrow-band identity); the code computes a^2 and the wave I-units |
| EQ-183 | f | sigma = -sigma_cr | fix the document | state as a consequence of the saturated stress, not a separate relation |
| EQ-213 | f | E_c = E_core*wall/r_c | fix the document | say E_c is entered; the thin-tube formula is guidance for the entry |
| EQ-310 | f | dh -> 0 | fix the document | word as a tested limit of the model |
| EQ-311 | f | dh -> (h1/h0)*dh_in | fix the document | word as a tested limit of the model |
| EQ-380 | f | u_crit = C*(K+Q_s)*L*h0/(M*N*E) | fix the document | say the single-DOF benchmark is a unit test (tests/test_chatter.py), not part of the tool |
| EQ-381 | f | omega = sqrt((K+Q_s)/M) | fix the document | as EQ-380 |
| EQ-420 | f | Pi_t(a) = -(c2/2)*a^2 + (c4/4)*a^4 + g1*a | fix the document | word as 'the sheet lifts when the lowest Pi_t is below 0, i.e. …' (Pi_t not evaluated) |

Counts: fix the document: 20, leave: 13, wire it or drop it: 7.


## 8. Category (d) by the feature that would switch it on

| feature | records | guided app can switch it on? | ids |
|---|---|---|---|
| wavelength search (model_options.buckling_model = sine_mode_and_fe, detailed runs only) | 18 | app: buckling_model (dropped by the quick profile) | EQ-078, EQ-173, EQ-174, EQ-175, EQ-176, EQ-177, EQ-179, EQ-180, EQ-181, EQ-184, EQ-185, EQ-186, EQ-187, EQ-188, EQ-189, EQ-418, EQ-419, EQ-421 |
| width_model.coil_winding | 18 | app: coil_winding.* | EQ-208, EQ-209, EQ-210, EQ-211, EQ-212, EQ-214, EQ-215, EQ-216, EQ-217, EQ-218, EQ-220, EQ-221, EQ-225, EQ-226, EQ-228, EQ-229, EQ-230, EQ-423 |
| width_model.span_alignment | 5 | app: span_alignment.* | EQ-107, EQ-108, EQ-109, EQ-110, EQ-111 |
| width_model.circumferential_layout (spray arcs) | 4 | app: spray_arcs | EQ-134, EQ-135, EQ-136, EQ-138 |
| foil_gauge_control.smith_predictor | 4 | app: smith_predictor | EQ-327, EQ-328, EQ-329, EQ-431 |
| full-length roll stack (screw tilt, entry wedge or off-centre strip) | 3 | app: screw_position_difference, entry_wedge, strip_centre | EQ-246, EQ-247, EQ-249 |
| hardening.rate_temperature | 3 | app: hardening.rate_temperature.* | EQ-393, EQ-395, EQ-433 |
| width_model.incoming_ridges | 2 | app: incoming_ridges | EQ-093, EQ-095 |
| width_model.span_alignment (roller data) | 2 | app: span_alignment.* | EQ-112, EQ-113 |
| none: closed-form check called by tests only | 2 | no input reaches it | EQ-223, EQ-224 |
| tribology.speed_law | 2 | app: tribology.speed_law.* | EQ-271, EQ-272 |
| none: benchmarks module (published cases), tests only | 2 | no input reaches it | EQ-362, EQ-425 |
| half-space roll-gap model (model_options.bite_model half_space / auto_half_space): the strip thickness spring | 2 | app: bite_model | EQ-365, EQ-366 |
| measurement.thickness_gauge | 2 | app: measurement.thickness_gauge.* | EQ-396, EQ-397 |
| width_model.incoming_ridges on a pass without a bite | 1 | app: incoming_ridges (and a pass outside the bite models) | EQ-001 |
| width_model.spray_wetted_arc_rad | 1 | app: spray_wetted_arc | EQ-005 |
| none (a pass without a bite slip; no switch) | 1 | case-dependent | EQ-008 |
| none (a case operating below u_crit(0); no switch) | 1 | case-dependent | EQ-033 |
| width_model.spray_rows with their own coolant temperature | 1 | app: spray_rows | EQ-055 |
| width_model.gap_crown_m / entry_crown_m | 1 | app: gap_crown, entry_crown | EQ-088 |
| tribology.lubricant.pressure_law = roelands | 1 | app: tribology.lubricant.pressure_law | EQ-269 |
| load-sharing friction closure | 1 | app: tribology.friction_closure.model | EQ-270 |
| hardening.law = power | 1 | app: hardening_law | EQ-284 |
| hardening.law = tome_voce | 1 | app: hardening_law | EQ-288 |
| load-sharing friction closure with a logged roll force | 1 | app: tribology.friction_closure.model + logged force questions | EQ-292 |
| setup_check.targets.weighed_piece_length_m | 1 | app: weighed_piece_length | EQ-300 |
| foil gauge control loop: attenuation band (\|S\| < 1) line | 1 | app: foil_gauge_control.* (no example reaches the line) | EQ-331 |
| none: self-check, tests only | 1 | no input reaches it | EQ-364 |
| none: mill_dynamics.flow_stress_sensitivity, tests only | 1 | no input reaches it | EQ-394 |
