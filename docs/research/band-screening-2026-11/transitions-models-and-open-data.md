# Threading, acceleration, deceleration and tail-out: what can be built from published models and checked against open data

Desk research, 2026-11-25, for the owner's question "why can we not research the transitions and
build them from open-source data?". Nothing here was checked on a mill. It does not repeat the
survey in `phase4-literature.md` Part 2; it asks one narrower thing: which equations are printed
well enough to code, and which open numbers exist to check them.

Short answer. The equations exist and most can be coded from print. Open data to check them exist
for one piece only: the steady speed effect on force and forward slip, on steel, on a pilot mill.
No public time series of any cold or foil mill through a thread, a ramp or a tail-out was found.
So three of the four phases can be built as screens but cannot be checked for aluminium foil; two
sub-problems (head-end gauge at thread speed, tail pinching) cannot be built without plant data.

In the repository: written for the owner's decision on whether and how to build the transitions,
before anything of them was built. The check scripts the report calls `scripts/...` are in
`docs/dev/gap-implementation/prototypes/transitions-research/`; the downloads are not kept.

## How to read the tags

| tag | meaning |
|---|---|
| `FT` | full text read; the part read is in the source list |
| `EX` | excerpt, or an extract returned by a search reader |
| `AB` | abstract only |
| `VP` | vendor, trade or teaching page |
| `CIT` | seen only as a citation in another source |
| `[from memory]` | recalled, not verified |
| `[derived]` | my own inference or algebra, shown in place |
| `[computed]` | my own calculation; `scripts/tr_checks.py` or `scripts/d4ascr_speed_scan.py` in this folder |

New sources have ids starting `TR-`. Earlier sources keep their ids (`P4-`, `PK-`, `TM-`, `BF-`,
`P3-`, `SS-`, `LC`, `LA`, `D1` to `D10`). "Model output" marks a number computed in the source.
"Steel" or "aluminium" and the mill type are given with each source in the source list.

---

## The findings that matter most

1. **No open time series of a cold or foil mill through a speed change was found.** The one large
   real aluminium set (D1, Zenodo 10685675) was sampled here: in 184 338 rows from twelve places in
   the file the speed column is constant inside each block and jumps between blocks; the longest
   run of rising or falling speed is one row `[computed, scripts/d4ascr_speed_scan.py]`. It holds
   set speeds per segment, not ramps. D2 is steady windows by its own description. A new 2025
   record of a steel tandem mill (TR-RAL, IEEE DataPort) could not be opened; its content is
   known only from one paragraph. A new 2026 Mendeley record is simulated (TR-MEN).
2. **The steady speed effect is checkable, on steel.** One thesis prints, in tables, force per
   width, forward slip, torque and strip temperatures at six to seven speeds from 22 to 498 m/min,
   at constant elongation and tensions, with roll diameter, hardening laws, oil laws and
   roughness [TR-BOE20 FT, appendix E]. Thin hard strip (0.75 mm): force falls 34 % and forward
   slip falls from 8.7 % to 3.6 %. Thick soft strip (2.8 mm): force **rises** 12 % while slip
   falls. The author's reading: friction falls with speed, flow stress rises with rate; which
   wins depends on the product.
3. **The exponential law fits those measurements; the effect saturates at low speed.** A fit
   `y = c + a exp(-v/v0)` gives 0.2 to 3.1 % rms error on the four force and four slip curves;
   a power law without offset gives 0.2 to 8.3 % `[computed]`. The fitted `v0` is 44 to 195 m/min
   (0.7 to 3.3 m/s). Between 300 and 500 m/min the force of the thin strip still falls by 1.5 to
   2.7 % per 100 m/min with the thin oil; with the more viscous oil it rises again. The
   repository's placeholder law steepens toward run speed; its force elasticity to speed is
   -0.27 to -1.07 on the foil pass against -0.07 to -0.20 measured on thin steel (test 5B)
   `[computed]`. Regime, metal and oil differ,
   so this is a warning about the form, not a correction.
4. **Printed friction-against-speed laws exist in three forms, all for steel.** Exponential with
   offset, attributed to a 1952 measurement paper [TR-ZEN15 EX, CIT for the original]; a power law
   `mu = 1.9526 (60 v)^-0.653` for 0.4 to 2.5 m/s fitted to vendor plant data that are not
   released [TR-MIK26 EX]; a ten-term regression with printed coefficients in which the speed
   term is small and the rate term of the flow stress carries the speed dependence
   [TR-OZA12 FT]. None is for aluminium in kerosene.
5. **The bearing oil-film term has a printed formula and no printed coefficients.**
   `h_f = a (V/F) / ((V/F) + b)` [TR-KUC FT] and a variant [TR-TIE16 EX]; mills store it as a speed
   curve times a force modifier, measured with the rolls kissing and no strip [TR-IJCA9 EX;
   TR-ZHA05 AB]. It applies only if the backup rolls run in oil-film bearings. That is a plant
   fact, and a twenty-minute plant test.
6. **Tension and reel equations are complete in print.** Span as a spring between two speeds,
   mass flow through the gap, reel torque balance with coil inertia `0.5 pi rho b (R^4 - r^4)`
   [TR-OZA12 FT; TR-SOL08 FT; TR-ALV12 FT; TR-ABBAN VP]. The repository already has every piece
   except the gap as a boundary of the span transient. No measured tension through a ramp is
   public.
7. **Threading rules are published as practice, not as a model.** Thread at a heavier gauge and
   ramp the gauge to target after tension is established [TR-SOL08 FT]; tension only after 1.5
   turns with a gripper [TR-ATA EX] or two to three turns under a belt wrapper running a few per
   cent fast [TR-PARK17 EX; TR-SON VP; TR-US835 EX]; thread at 10 to 20 m/min on a foil mill
   [TR-DHM VP] and about 40 m/min on a strip line [TR-US412 EX]. The roll gap at thread speed is
   the part that cannot be built: both foil roll-gap models of the repository refuse the pass
   there (L-BITE-11), and no measured thread-speed force or gauge was found for any cold mill.
8. **Tail-out is published as sequence and as off-gauge length.** Automatic slow-down by strip
   length to a tail-out speed, 1.5 wraps left on the reel, a press board closed before tension
   is lost [TR-US580 EX; TR-SPT15 FT]. Off-gauge 2.1 % conventional against 0.7 % with a welded
   leader on a steel reversing mill [TR-SPT15 FT; the 2.1 % is `[derived]` from "0.7 %, improved
   by 1.4 %"]; head and tail deviation lengths of 70.3 m and 36.9 m cut to 16.9 m and 16.3 m on
   a steel tandem mill [TR-CMEMO AB]. No tail-pinching or fold-over model for cold strip or foil
   was found.
9. **The two theses behind closed hosts do not hold start-up cambers for a cold mill.** The 1975
   London thesis is now read in full: it treats thermal crown as a steady function of roll force
   and says only that changing it has "a long time constant of several minutes"; no measurement
   [TR-SPO75 FT]. The 2012 Cardiff engineering doctorate is on hot strip mill work rolls
   [TR-WRI12 AB]; its host still refuses. Measured thermal crown against time for an aluminium
   cold or foil mill remains not found.
10. **No open-source code simulates a cold-mill transient in a way that could serve as a
    cross-check.** One unlicensed browser tool for a six-stand steel tandem mill claims a
    threading sequence [TR-GH1, README only]. Vendor simulators that cover thread, ramp and
    tail-out are described but closed [TR-ABBSIM VP].

---

## Part 1. Models that can be written down

Symbols used throughout. `H`, `h`: entry and exit gauge [m]. `v_R`: roll surface speed [m/s].
`f`: forward slip [-]. `v_in`, `v_out`: strip speed into and out of the gap [m/s]. `sigma_e`,
`sigma_x`: entry and exit tension stress [Pa]. `F_e`, `F_x`: entry and exit tension force [N].
`b`: width [m]. `R`: work roll radius [m]. `R'`: flattened radius [m]. `mu`: friction
coefficient [-]. `P`: roll force [N]. `S`: unloaded gap or cylinder position [m]. `M`: mill
modulus [N/m]. `E`: strip modulus [Pa]. `L`: span length [m]. `R_u`, `R_c`: unwind and rewind
coil radius [m]. `r`: core radius [m]. `J`: inertia at the reel shaft [kg m2]. `a`: strip
acceleration [m/s2].

### 1.1 Threading

**(a) Draw-in condition.** The rolls pull the head in unaided if the bite angle is below the
friction angle `[from memory, textbook]`:

```
tan(alpha) <= mu,   alpha ~ sqrt((H - h)/R)   =>   (H - h)_max = mu^2 R
```

With R = 0.13 m: 117 um at mu = 0.03, 325 um at 0.05, 1300 um at 0.10 `[computed]`. Foil drafts
are 10 to 30 um. Draw-in never limits a foil pass; the head is laid through an open gap and the
gap is closed on the strip.

**(b) Gap and gauge at thread speed.** The same roll-gap equations as at speed, with the low-speed
friction and the tensions of that moment, in the stand equation [TR-ALV12 FT eq. 4; TR-TIE16 EX
eq. 3 for the film term]:

```
h = S + P(H, h, sigma_e, sigma_x, mu(v), k(v)) / M - O(v, P)
```

`O` is the bearing film term of 1.2 (c). What makes this hard at foil gauge is not the equation
but `mu` at 0.2 to 0.3 m/s. The only aluminium number is an abstract: about 0.09 at the slowest
speeds, below 0.01 at the highest, transition at a film of the order of 3 nm [Tabary et al. 1996,
AB, already in `gap-open-data-codes.md` 2.1]. With mu near 0.05 the repository's foil models
reach the shear yield and stop (L-BITE-11); the half-space model runs with a capped shear stress
and gives 10 MN [repo: `phase4-repo-and-framing.md` 5.2]. Mills avoid the problem by not rolling
the product gauge at thread speed:

- "Usually the strip thickness is larger during threading and is then changed to its reference
  value over a ramp after strip tension has been established" [TR-SOL08 FT, steel tandem].
- Foil: begin with a low stress target and a heavier gauge target, set ironing roll and
  steering, then raise tension [PK-S16 FT, as recorded in `phase4-literature.md` 2.3].

**(c) Tension build-up in a span.** Three sources print the same relation [TR-OZA12 FT eq. 23;
TR-ALV12 FT eq. 3; TR-SOL08 FT eq. 7, 17, 18]:

```
d(sigma)/dt = (E / L) (v_downstream_entry - v_upstream_exit)

entry span:  dF_e/dt = c_e (v_in - v_u),      c_e = E b H / L_e
exit span:   dF_x/dt = c_x (v_c - v_out),     c_x = E b h / L_x

gap (mass flow, TR-OZA12 FT eq. 24):   v_out = v_R (1 + f),    v_in = v_out h / H
f = f(H, h, sigma_e, sigma_x, mu)      (forward slip from the roll-gap model)
```

`v_u`, `v_c`: strip speed at the unwind and rewind coil. For 50 um by 1.2 m foil on an assumed
3 m span the stiffness is 1.4 MN/m; the set tension of 2100 N is 1.5 mm of stretch; a 1 % speed
mismatch at 0.3 m/s builds it in 0.5 s `[computed; span length assumed]`. Tension from zero is
therefore set by torque control of the reels, not by speed difference; the span equation only
describes how fast an error shows.

**(d) Reels.** [TR-SOL08 FT eq. 11, 12, linearised there; TR-MIT VP; TR-ABBAN VP for the
inertia]:

```
rewind:  d(J_c w_c)/dt = M_c - F_x R_c - M_loss,c
unwind:  d(J_u w_u)/dt = F_e R_u - M_u - M_loss,u
J = J_fixed + 0.5 pi rho b (R^4 - r^4),        w = v / R
dR_c/dt = + h v_c / (2 pi R_c),    dR_u/dt = - H v_u / (2 pi R_u)          [derived]
M_loss = M_static + k_dyn w                    (static and speed-proportional loss, TR-ABBAN VP)
```

`M_c`, `M_u`: motor torque at the reel shaft [N m]. `w`: angular speed [rad/s]. The coil term
with rho 2700 kg/m3, b 1.2 m, r 0.15 m is 315.5 kg m2 at R 0.5 m, 38.6 at 0.3 m and 0.8 at
0.16 m `[computed]`; with the 50 kg m2 assumed for the motor this reproduces the 365.5 kg m2
of the repository. Near the bare core the fixed inertia dominates.

**(e) First wraps.** No coiling-start model for aluminium foil on a spool was found. What is
printed:

- Gripper slot: tension "can only be started after ... at least 1.5 turns"; the resisting torque
  is a function of hoop stress and of strip-to-mandrel and strip-to-strip friction [TR-ATA EX,
  stainless steel, cluster mill].
- Belt wrapper on a sleeve: 2 to 3 turns between sleeve and belt, then tension, then the belt
  opens [TR-PARK17 EX; TR-US835 EX]. Belt and mandrel run "a few percent" fast so that the slack
  is out by two to three wraps; tightening needs more friction sleeve-to-strip than
  strip-to-strip; a short tension spike occurs where the drive changes from speed to tension
  control; strip-to-strip friction 0.12 to 0.24 and sleeve-to-strip 0.20 (oily) to 0.80 (clean)
  for galvanised steel [TR-SON VP].
- One finite-element study: slippage after the belt opens when the tension is below a critical
  value, 2.5 MPa in its example (model output, steel) [TR-PARK17 EX].
- The holding ratio of n wraps by rope friction `[from memory: Euler-Eytelwein]`:
  `F_hold / F_free = exp(mu_s 2 pi n)`: 2.6 for 1.5 wraps at mu_s 0.10, 4.8 for 2.5 wraps, 23 for
  2.5 wraps at 0.20, and only 2.2 for 2.5 wraps at 0.05 `[computed]`. For oily foil on a steel
  spool mu_s is a plant value.
- Foil: the ironing roll is the tool that takes the air out and holds the first laps
  (Part 6).

**(f) Head-end off-gauge length.** No formula is published. A bound `[derived]`:

```
L_head >= L_gap-to-reel + n_wraps pi D_spool + L_until gauge in tolerance
```

The last term is the ramp or part of it. Printed sizes: 46 m of acceleration and 49.5 m off
gauge on one foil-stock pass [TM-LC20 VP]; on reversing steel mills the unrolled ends are the
loss and a welded leader strip removes most of it [TR-SPT15 FT].

### 1.2 Acceleration and deceleration

**(a) Friction against speed, as mills model it.**

```
(i)   mu = a exp(-b v) + c            v > 0.25 m/s, a, b, c > 0, values not printed
                                       [TR-ZEN15 EX; TR-GAO16 EX; original 1952 paper CIT]
(ii)  mu = 1.9526 (60 v_R)^-0.653      0.4 <= v_R <= 2.5 m/s (v_R in m/s)   [TR-MIK26 EX]
(iii) mu* = A_V exp(B_V V) + A_W exp(B_W W) + A_Q exp(B_Q Q) + A_r r + A_H H + A_h h
            + A_b sigma_b + A_f sigma_f + A_K K + A_0                       [TR-OZA12 FT eq. 34]
```

Law (ii) gives 0.245 at 0.4 m/s, 0.135 at 1 m/s and 0.074 at 2.5 m/s `[computed]`; steel tandem
mill, fitted to plant data "covered by non-disclosure". In (iii) `V` is roll speed [mm/s], `W`
rolled weight on the roll [kN], `Q` oil supply [l/m2], `r` reduction, `sigma_b`, `sigma_f` back
and front tension [MPa], `K` deformation resistance [MPa]. Printed coefficients [TR-OZA12 FT,
Table 2]: A_V -1.69e-3, B_V -4.637e-5 s/mm, A_W 1.443e-2, B_W -4.24e-5 /kN, A_Q 6.88e-3,
B_Q -2.990e-2 m2/l, A_r -6.2e-3, A_H -4.112e-2 /mm, A_h 5.148e-2 /mm, A_b 2.43e-5 /MPa,
A_f -6.94e-6 /MPa, A_K -6.04e-5 /MPa, A_0 4.049e-2. The speed term moves mu* by only 0.001
between standstill and 20 m/s, and upward `[computed]`; as printed, the speed dependence of that
model sits in the flow stress (next item), not in friction. Steel, five-stand tandem mill.

**(b) Rate term of the flow stress** [TR-OZA12 FT eq. 30]:

```
K = alpha_1 C_eq + alpha_2 F_T + alpha_3 C_T + alpha_4 eps + alpha_5 V + alpha_6
alpha_5 = 9.864e-4 MPa s/mm     (4.9 MPa at 5 m/s, 19.7 MPa at 20 m/s [computed])
```

`eps = -ln(h/H_1)`; the other terms are steel chemistry and hot-mill temperatures. The measured
counterpart is finding 2: force rising with speed on soft thick strip [TR-BOE20 FT]. For
aluminium foil the repository holds m about 0.027 for 1235-H18 [LB1 in
`gap-thermal-material-dynamics.md`]; a tenfold speed change is then 6 % of flow stress
`[derived: 10^0.027 = 1.064]`. This is of the same order as the friction part of the speed effect
in finding 2 and has the opposite sign. The engine sets the rate term only with a rate law
(L-DYN-10).

**(c) Roll force and slip with mu as the speed-dependent input.** The control-oriented formulas
of the standard tandem-mill text, as printed in [TR-ALV12 FT eq. 1, 2; not checked against the
1973 original]:

```
P/b = [ (0.2 k_in + 0.8 k_out) - (2/3 sigma_in + 1/3 sigma_out) ] sqrt(R' d)
      * { 1 + 4 [ sqrt(h_out/h_in) exp( mu sqrt(R' d) / (0.28 h_in + 0.72 h_out) ) - 1 ] }
k = 0.819 (0.002 + r)^0.27  [kN/mm2],   r = (H_a - h)/H_a,   d = h_in - h_out
m = 0.28 h_in + 0.72 h_out
f = (d/h_out) * { [ (1/2)(h_out/m) sqrt(d/R') - (1/4) h_out d / (m mu R')
                    + (1/4) (h_out/(mu R')) (sigma_out/k_out - sigma_in/k_in) ] / sqrt(d/R') }^2
```

`H_a`: annealed gauge. `k_in`, `k_out`: yield stress at entry and exit. `f`: forward slip.

and of [TR-OZA12 FT eq. 28, 29, 32, 35]:

```
P = gamma b ( K - (0.7 sigma_b + 0.3 sigma_f) ) sqrt( R' (H - h) ) D_p
D_p = 1.08 + 1.79 r sqrt(1 - r) mu sqrt(R'/h) - 1.02 r
f = tan^2( sqrt(h/R') H_n / 2 )
H_n = sqrt(R'/h) atan( sqrt(H/h - 1) ) - (1/(2 mu*)) ln( H (K - sigma_f) / ( h (K - sigma_b) ) )
mu  = mu* [ atan sqrt(H/h - 1) - 2 atan sqrt(f) ] / [ atan sqrt(H/h - 1) - 2 atan sqrt(f_s - C) ]
      f_s = f if f >= C, else C;   C = 5 % ("sliding ratio", Table 1)          [eq. 33]
```

`gamma` is a fitting factor not given a value in the part read. These are sheet formulas (circular
arc). They are useful as an independent slab-type cross-check at strip gauge; they are not foil
models.

**(d) Backup-roll oil-film bearing.**

```
h_f = a (V/F) / ( (V/F) + b )                               [TR-KUC FT eq. 5]
Q_f = xi_5 V / ( xi_4 V + xi_4 P V + xi_6 P )               [TR-TIE16 EX eq. 9; layout garbled
                                                             in the extract, do not code from it]
h = S + P/M - Q_f                                           [TR-TIE16 EX eq. 3]
compensation = speed curve(V) * force modifier(P),  modifier = 1 at the zeroing force
                                                            [TR-IJCA9 EX]
```

`V` roll speed, `F` or `P` roll force, `a`, `b`, `xi` constants of the bearing. Sign: the rolls
close as speed rises, less so at high force [TR-IJCA9 EX]. The curve in [TR-KUC FT, Fig. 4] runs
to about 0.25 mm at V/F = 2 m/min per tonne, for a hot mill; it shows the shape only. Coefficients
come from a test with the rolls kissing at constant force over a speed sweep, read on the
cylinder position [TR-ZHA05 AB; TR-ZHQ07 AB]; makers supply curves "in graphical form"
[TR-COBEM EX]. At closed-gap foil rolling this term acts like a gap change: with a mill 38 times
softer than the strip in the gap [repo: 5.2] it moves the kiss force more than the gauge
`[derived]`.

**(e) Gauge at constant gap through a ramp.** From the stand equation, with `Q = -dP/dh` the
strip stiffness `[derived; the same algebra as TR-IJU13 EX eq. 5-6]`:

```
dh = [ (dP/dmu)(dmu/dv) + (dP/dK)(dK/dv) ] dv / (M + Q)  -  M dO / (M + Q)
feed-forward of the gap:   dS = - (1/M) (dP/dv) dv + dO          (holds h)
```

Published practice is exactly this: a gap or force trim against speed with the gain from the
model's sensitivity of force to speed [P4-ABB09 FT; TR-COBEM EX: "producing a reference that
causes the roll gap to open as the mill is accelerated"], and a sixth-power gap ramp on a hot
reversing mill [BF-S52]. The repository computes the first bracket already (p07 sweep).

**(f) Mass-flow gauge and the loop delay.**

```
h = H v_in / v_out                       [TR-OZA12 FT eq. 24; TR-POLY VP]
T_d = l / v                              [TR-KUC FT eq. 7]
```

`l`: distance from gap to gauge. A gauge 2.6 m behind the gap sees the strip 8.7 s late at
0.3 m/s, 1.3 s at 2 m/s and 0.26 s at 10 m/s `[computed]`. A fixed-gain feedback loop tuned at
speed is unstable at one third of the speed in a measured hot-mill record [TR-KUC FT, Fig. 9,
real measurement: speed cut to about 30 % near 150 s, gauge then oscillates]; the cure is gain
and integration time scheduled with speed [TR-KUC FT; P4-ASA81 AB]. Mass flow removes the delay
but needs strip speeds: speed from rolls or motors slips "at the leading and trailing ends ...
and during periods of acceleration or deceleration" [TR-POLY VP, a sensor maker]. A 0.4 % error
of the speed ratio is a 0.4 % gauge error, 0.07 um at 18 um `[computed]`; 0.4 % is the listed
speed accuracy of a foil mill while accelerating [TR-DHM VP].

**(g) Tension disturbance from inertia and its compensation.** From 1.1 (d), for a rewind in
torque control with a compensation that covers a share `(1 - e)` of the inertia torque
`[derived]`:

```
dF_x = - e J_c a / R_c^2          (rewind, accelerating: tension low)
dF_e = + e J_u a / R_u^2          (unwind, accelerating: tension high)
```

Signs reverse in deceleration. With `e = 1` (no compensation) these are the numbers of
`phase4-repo-and-framing.md` 5.4: 7 to 44 % of set tension on the 50 to 30 um pass and 8 to 70 %
on the 30 to 18 um pass. The listing value of +-3 % while accelerating [TR-DHM VP; P3-M2] then
means `e` of roughly 0.04 to 0.4 `[derived: 3 % / (8 to 70 %)]`. Published compensation: fixed
plus diameter-dependent inertia, friction as a static plus a speed-proportional torque
[TR-ABBAN VP; P4-INE EX]; a decentralised observer of the torque disturbance to hold roll speed
at low speed [TR-SOL08 FT, simulation]. A simulated single stand under a nonlinear controller
kept gauge within +-0.2 um and tension within +-0.2 MPa through an 8 s ramp, +-0.1 um and
+-0.15 MPa with rounded ramp corners; deviations were largest "when the rolling speed varies at
a low speed" [TR-OZA12 FT, model output, steel strip of millimetre gauge].

**(h) Flatness through the ramp.** No new model. The chain is force change with speed (e), roll
deflection, bending demand; mills pre-control the bender from the model "especially at the strip
head and the strip tail end" [TM-LC28 EX]. In symbols `[derived]`:
`dF_B = - (dC/dP) / (dC/dF_B) dP(v)`, with `C` the loaded crown and `F_B` the bending force; the
repository's roll stack gives both derivatives for the case pass. The thermal part is the
repository's own transient (`roll_thermal.simulate`); see Part 5.

### 1.3 Tail-out

**(a) Slow-down rule.** Published as words: "the mill decelerates automatically, in accordance
with strip length, to tail out speed" [TR-US580 EX]; equations for the start-of-deceleration
diameter exist in a winder paper whose formulas are images in the copy read [TR-BOU03 EX]. The
kinematics `[derived]`:

```
L_rem = pi (R_u^2 - r^2) / H                         entry strip left on the spool
L_dec = (h/H) (v^2 - v_t^2) / (2 a)                  entry strip used while slowing v -> v_t (exit speeds)
start slowing when  L_rem <= L_dec + L_tail + L_heel
R_trigger = sqrt( r^2 + H (L_dec + L_tail + L_heel) / pi )
```

`v_t`: tail-out speed. `L_heel`: wraps left on the spool. `L_tail`: length run at `v_t`. For the
30 to 18 um pass from 10 m/s in 75 s: 375 m of exit strip, 225 m of entry strip, trigger at 7.0 mm
of build above a 0.15 m core, 233 wraps `[computed]`. The trigger is a few millimetres of coil
build: the diameter measurement and the entered gauge decide the stop point.

**(b) Loss of back tension.** Either re-solve the roll gap as the entry tension falls, or use the
elasticity of gauge to entry tension, -0.06 in the repository's case: +6 % gauge at the same gap
when the entry tension goes to zero `[computed, linear]`. The quasi-static sweep of the
repository shows the same size from the other side (doubling the tension offsets +7 %). In the
foil regime entry tension is the gauge actuator [P4-SMS98 EX], so the tail without tension is off
gauge by construction, and the entry span loses its trough margin (L-COIL-16).

**(c) Holding tension without the reel.** A press board closed "before losing tension"
[TR-US580 EX]; a strip press on the entry side [TR-SPT15 FT]; 1.5 wraps left on the reel "as a
compromise between yield and productivity" [TR-US580 EX]. All steel reversing mills. Whether a
foil mill rolls the tail through, or stops with a heel on the spool and cuts, was not found in
print; one mill listing has the emptied unwind spool carried under the mill to the rewind
[TR-DHM VP], which says the spool is emptied but not how.

**(d) Tail-end off-gauge length.** Finding 8. For foil: no number.

**(e) Tail pinching, fold-over.** Nothing found for cold strip or foil. The published pinching
work is on hot strip mill tails `[from memory]`; not searched further.

### 1.4 Sequence logic as published

| step | rule | number | source, mill |
|---|---|---|---|
| preset | gap, force, tensions, speeds, bending for threading, rolling and unthreading are separate set-ups | - | P4-ABB09 FT, cold mills |
| thread | low speed through open or light gap | 10-20 m/min; about 40 m/min | TR-DHM VP foil; TR-US412 EX strip line |
| thread | heavier gauge while threading | - | TR-SOL08 FT steel tandem; PK-S16 FT foil |
| coil start | wraps before tension | 1.5 (gripper); 2-3 (belt wrapper) | TR-ATA EX; TR-PARK17 EX; TR-US835 EX |
| coil start | belt and mandrel over-speed | "a few percent" | TR-SON VP |
| tension on | reels to torque control, tension ramped; tension spike at the mode change | - | TR-SON VP; TR-PIT08 FT ("after ... tension is established at the rewind, the speed is increased") |
| gauge on | gauge ramped to target after tension | - | TR-SOL08 FT |
| ramp up | speed feed-forward to gap; gauge loop gain scheduled with speed | - | P4-ABB09 FT; TR-KUC FT |
| ramp up, foil | speed raised until tension reaches its control limit or speed its limit; variable acceleration in the speed gauge loop | - | TM-LC18 VP; LC19 AB |
| stops | emergency, quick, normal | 25 s, 28 s, 75 s | TR-DHM VP foil |
| slow-down | by remaining length or diameter | 1.3 (a) | TR-US580 EX; TR-BOU03 EX |
| tail | tail-out speed; press board before tension loss; wraps left | 1.5 wraps; under 10 m left at the reel | TR-US580 EX; TR-SPT15 FT |

Interlocks (which signal blocks which step) were not found in print for any cold mill.

---

## Part 2. Open data to check the models against

### 2.1 Downloadable data

| id | what | metal, gauge, mill | signals | sampling, length | licence | speed change inside? | inputs for a model given? |
|---|---|---|---|---|---|---|---|
| D1 | D4ASCR, Zenodo 10685675 | aluminium strip; gauge, alloy, width not given; looks like a two-stand six-high mill | speed, two forces, two positions, three tensions, bending, shifting, gauge deviations | no time base; 8.37 million rows | CC BY 4.0 | **No.** Speed constant inside blocks of thousands of rows, 10.4 to 16.2 (unit not stated; 15.8333 equals 950 m/min in m/s), jumps between blocks; 184 338 rows sampled `[computed]` | no (no units, gauge, alloy, roll size); the repository page of the authors adds nothing [TR-GH2, README] |
| D2 | Zenodo 8085933 | metal not stated | not listed; "steady state" windows along the strip | distance windows | CC BY 4.0 | no, by its description | unknown; a Python pickle, not opened here |
| TR-RAL | "RAL_TCM", IEEE DataPort, DOI 10.21227/6gd8-2s52 (2025) | steel, tandem cold mill | "almost all critical process parameters", from level 2 and the fast data logger | not stated | CC BY 4.0 as registered | **not known**; landing page refused (403) and the reader timed out; one-paragraph registry description only | not known |
| TR-MEN | Mendeley Data, DOI 10.17632/rbgr77wbwy (2026) | steel, five-stand tandem, **simulated** | 3000 trajectories of 20 s at 0.01 s; 2.5 GB | - | CC BY 4.0 | simulated disturbances; "raw industrial measurement data are excluded" | not a measurement |
| TR-GAO22 | PLOS ONE supplement, Figshare file 34183933 | cold mill, metal not stated | roll force and strip thickness, 1000 rows, no speed, no time | - | CC BY 4.0 | no speed column `[computed, scripts/xlsx_peek.py]` | no |
| D6 | six-high reversing cold mill, national data centre (China) | not stated | 23 items incl. speed, force, gap, torque, tensions | 5.6 MB, spreadsheet | not read | not known; portal not opened (aggregator page only, EX) | not known |
| S1 | TCM, Zenodo 11469702 | steel, simulated | per coil | - | CC BY 4.0 | no (one row per coil) | simulated |

Searched again here without a new hit: Zenodo (8 queries by API), DataCite (12 queries, datasets
only), Figshare (4), Hugging Face (7), GitHub repository search (20 queries), one web search for
Kaggle. Terms are in Part 8.

### 2.2 Tabulated measurements with a speed change (the usable find)

**TR-BOE20, appendix E** `FT`. Semi-industrial pilot mill, two-high, work rolls 391 mm diameter,
barrel 300 mm, up to 1500 m/min, tension by bridles. Steel strip S1 (2.8 mm, from the hot mill),
S2 (0.75 mm) and S3 (0.634 mm), width 75 or 100 mm. Hardening laws printed
(`sigma_Y = A + B eps^n`: S1 263, 338 MPa, 0.356; S2 776, 147, 1.52; S3 638, 180, 1.31). Oil
viscosity laws against pressure and temperature printed for three lubricants. Roll and strip
roughness printed per test. Each row: steady or not, roll speed, elongation, reduction, exit
gauge, both tensions, strip temperatures, force per width, forward slip, torque. Examples, pure
oil applied directly at 60 C (not emulsion):

| test | strip, oil | speed [m/min] | force [N/mm] | forward slip [%] |
|---|---|---|---|---|
| 5B | S2 0.75 -> 0.578 mm, oil L3 | 22.5 / 47.6 / 98.0 / 197.5 / 297.8 / 398.8 / 498.2 | 10713 / 9836 / 8801 / 7655 / 7372 / 7172 / 7061 | 8.69 / 7.75 / 6.69 / 5.31 / 4.56 / 3.97 / 3.59 |
| 10B | S2, oil L1 (more viscous) | 22.4 / 47.5 / 97.4 / 197.8 / 297.8 / 397.9 / 498.7 | 8768 / 7885 / 7034 / 6587 / 6555 / 6679 / 6756 | 7.84 / 6.59 / 4.93 / 3.18 / 2.62 / 2.65 / 2.69 |
| 6 | S1 2.8 -> 2.16 mm, oil L3 | 22.7 / 47.5 / 97.7 / 197.8 / 298.3 / 398.6 | 6138 / 6361 / 6566 / 6767 / 6816 / 6885 | 4.29 / 4.24 / 3.73 / 3.59 / 3.39 / 3.39 |
| 11 | S1, oil L1 | 22.2 / 47.4 / 97.2 / 197.7 / 298.4 | 5977 / 6170 / 6380 / 6555 / 6636 | 3.52 / 3.32 / 2.84 / 2.46 / 2.47 |

Further speed series in the same appendix: tests 1, 2, 4A, 4B (emulsion, with starvation), 9,
10A, 12A, 12B, 13; test 9 reaches 1195 m/min. These are steady points at several speeds, not a
ramp. Licence of the thesis file: open repository copy; no data licence stated. Inputs to run a
slab model against it: all given except the mill modulus (not needed at prescribed exit gauge).

### 2.3 Published figures and single records with printed numbers

| source | what is printed | use |
|---|---|---|
| TM-LC20 VP | one foil-stock pass, 0.152 -> 0.128 mm, 20 677 m: 46 m acceleration, 46 m deceleration, 49.5 m off gauge | the only foil record; lengths only |
| BF-S52 EX | hot reversing mill for foil stock: head thinning 2.4 % and 1.8 % for 10 -> 130 m/min; 0.5 % and 0.2 % with a gap ramp | sign and size of an uncompensated ramp, hot |
| TR-KUC FT, Fig. 9 | hot mill, real record: time axis 0-300 s, speed axis 0-2 m/s, gauge deviation axis +-0.3 mm; speed cut to about 30 % near 150 s | loop instability with dead time; not cold |
| TR-OZA12 FT, Fig. 4-7 | simulated ramps, 8 s, gauge +-0.1 to +-0.6 um, tension +-0.15 to +-0.2 MPa | model-to-model only |
| TR-CMEMO AB | head and tail deviation lengths 70.3 m and 36.9 m -> 16.9 m and 16.3 m, two steel grades | size of head and tail on a tandem mill |
| TR-SPT15 FT | off-gauge 0.7 % against 2.1 % | reversing steel mill |

---

## Part 3. Open-source codes

| code | language, licence | what it models | cross-check value |
|---|---|---|---|
| TR-GH1 `cold-rolling-mill-simulator` (GitHub) | HTML and JavaScript; README shows an MIT badge, no licence file (404) | six-stand, six-high tandem mill for electrical steel; README lists temperature, tension loops, mass flow, "threading simulation: strip entry sequence through stands" | none shown; single author, no validation stated; README only was read |
| TR-GH3 `Roll-to-Roll-Simulation-GUI` (GitHub) | not stated; no licence file | tension and register error of a roll-to-roll web line, up to 12 spans | README is a screenshot; web handling, no roll gap |
| TR-GH4 `timc-rolling-replay` (GitHub) | Python; no licence file | audit package of a control study on archived ultra-thin strip passes; "raw production archive cannot be released" | no data, no mill model |
| vendor simulators | closed | "rolling a complete coil including threading, acceleration, deceleration, tail-out", coiler with variable radius, strip with speed-dependent delay, at 1 ms | none; described only [TR-ABBSIM VP] |
| research simulators | not released | five-stand models in a block-diagram tool after the standard tandem text [TR-ALV12 FT; TR-PIT08 FT; TR-MIK26 EX]; C/C++ threading simulation of a tandem mill [TR-WAN03 EX] | equations are printed (Part 1); codes are not |
| earlier list (`gap-open-data-codes.md` section 3) | - | no transient among them | unchanged |

Not found: any open code, in any language, that simulates threading, a speed ramp with a roll
gap, tail-out, or reel-span-gap tension dynamics of a cold mill. The GitHub programming interface
was closed for third-party repositories in this session; README files were read from the raw
host, code was not.

---

## Part 4. The speed effect, measured

**Steel pilot mill** [TR-BOE20 FT; fits `[computed, scripts/tr_checks.py]`].

| curve | change 22 -> 498 m/min (or last point) | best exponential fit | rms: exp / power / log |
|---|---|---|---|
| 5B force | -34 % | `7078 + 4528 exp(-v/99)` N/mm | 0.5 / 1.6 / 2.1 % |
| 5B forward slip | 8.69 -> 3.59 % | `3.16 + 6.02 exp(-v/195)` % | 1.5 / 5.8 / 2.3 % |
| 10B force | -23 %, minimum at 298 m/min then +3 % | `6638 + 3566 exp(-v/44)` | 1.0 / 3.9 / 4.3 % |
| 10B forward slip | 7.84 -> 2.69 % | `2.59 + 7.00 exp(-v/83)` | 3.1 / 8.3 / 12.7 % |
| 6 force (thick, soft) | +12 % | `6867 - 932 exp(-v/85)` | 0.3 / 0.4 / 0.4 % |
| 6 forward slip | 4.29 -> 3.39 % | `3.36 + 1.23 exp(-v/99)` | 1.8 / 2.1 / 2.1 % |
| 11 force | +11 % | `6647 - 872 exp(-v/82)` | 0.2 / 0.2 / 0.2 % |
| 11 forward slip | 3.52 -> 2.47 % | `2.40 + 1.55 exp(-v/78)` | 1.8 / 2.9 / 3.0 % |

`v` in m/min. Reading:

- The form "plateau plus exponential" describes all eight curves. A pure power law fails where
  the curve flattens. This supports form (i) of 1.2 (a) for force and slip; it does not give
  `mu` itself (that needs a roll-gap model run against the tables, which is the proposed check).
- The e-folding speed is 0.7 to 3.3 m/s. The more viscous oil shifts it down (44 against
  99 m/min in force). By the inlet film law the film scales with viscosity times speed, so an
  oil ten times thinner would shift the same curve to ten times the speed `[derived]`. Kerosene
  at about 2.5 mPa s [repo: S11 case] against a steel rolling oil is such a shift; the viscosity
  of the two test oils at 60 C was not extracted. So the pilot data fix the form, not the
  speed scale for a foil mill.
- Force elasticity to speed, measured, between neighbouring speeds: -0.07 to -0.20 on thin strip
  with the thin oil (test 5B), -0.16 to +0.07 with the viscous oil (10B), +0.02 to +0.05 on
  thick strip. The repository's foil sweep: -0.27 at 2 to 4 m/s rising to -1.07 at 11 to 13 m/s,
  -0.54 overall `[computed from the table in phase4-repo-and-framing.md 5.2]`. The measured
  curve flattens with speed; the placeholder steepens. A foil pass in the closed-gap regime is
  more sensitive to friction than a sheet pass, so the sizes cannot be compared; the opposite
  curvature can, and it points at the placeholder's form.
- Author's statement: "the rolling force can either increase or decrease with the rolling
  speed, while the forward slip decreases" [TR-BOE20 FT, 3.2.1]. Forward slip is the cleaner
  friction signal.

**Aluminium.** No table found in open text. Abstracts only: friction about 0.09 at the slowest
speeds and below 0.01 at the highest on an experimental mill, the transition at a film of the
order of 3 nm [Tabary et al. 1996 AB]; speed "the most important parameter" for friction on 1100
and 5052 strip [TR-LIM84 AB]; higher speed or viscosity lowers forward slip and friction
[TR-ZHL92 AB, via a citing paper]. Against the repository's own film values (2 nm at thread
speed, 7 nm at 1 m/s, 95 nm at 13 m/s), a transition "at about 3 nm" would put most of the
friction drop below 1 to 2 m/s `[derived]`. Foil practice says the opposite at run speed: gauge
depends "essentially" on speed [P4-SUL86 EX]. Both can hold if a closed-gap pass amplifies a
small residual friction slope; only a plant speed step can tell.

**Copper.** Force and forward slip against speed for four schedules, seven to ten coils each, on
a production mill with oil; data in the paper, not open [TR-PAW03 AB].

**Bearing term.** Formula in 1.2 (d). No measured curve with coefficients for a cold mill was
found in open text; two abstracts describe the kiss-roll measurement [TR-ZHA05 AB; TR-ZHQ07 AB]
and one thesis outline a regression on a 1450 mm five-stand mill [TR-ABS, contents list only].

---

## Part 5. Thermal crown through a start-up

Nothing new with printed numbers for an aluminium cold or foil mill.

- **London thesis, 1975** [TR-SPO75 FT, now open on the library's own host, 173 pages]. Steel
  tandem mills. Section 3.3 models thermal crown as a steady function of roll force: heat
  `Q = b p^((n+1)/n)` (convex in the specific roll force `p`), crown difference centre to edge
  "approximately independent of strip width" and linear in heat, citing an unpublished analysis
  of thermal camber in cold rolling. On dynamics only: "a long time constant of several minutes
  involved in changing the thermal crown"; "when rolling aluminium, the thermal crown is
  comparatively large and a coolant spray control will usually be required". No measured camber,
  no curve against time.
- **Cardiff engineering doctorate, 2012** [TR-WRI12 AB]. "Thermal behaviour of work rolls in the
  hot mill rolling process": hot strip mill, steel, roll stress. Host still returns 403; the
  national thesis service was not reachable by search. Off the subject for a cold mill.
- **A 1989 thesis on spray cooling** [TR-COL89 FT file, text layer scrambled]: measured cambers,
  but on a hot aluminium reversing mill (one reading of about 190 um at the roll centre after
  the first slab, low confidence because of the text layer). It is the source the repository
  already cites as LA8.
- A second thesis extract repeats "a long time constant, sometimes several minutes" for spray
  control of thermal camber [TR-GUN82 EX, cluster mill, steel].
- Still abstracts only: three thermal effects with separate time constants on a high-speed
  aluminium mill [SS-S35 AB, seen again]; cold-mill crown models "validated" on steel
  [P4-SON13 AB; P4-LI14 AB]; a fast model with skin and bulk time scales [Tec3, AB; the paper
  file could not be fetched].

What stands: the repository's own transient (95 % of the steady crown after about 17 min,
`phase4-repo-and-framing.md` 5.3), "several minutes" in two theses, and "5 to 10 coils" in one
patent [P4-US121 EX]. They are not in conflict (a time to 95 % is about three time constants)
`[derived]`, and none is a measurement on a foil mill.

---

## Part 6. What a foil mill does differently in these phases

| subject | foil mill | number | source |
|---|---|---|---|
| thread speed | lower than strip lines | 10-20 m/min, adjustable | TR-DHM VP |
| strip path | bridle rolls before and after the gap, ironing roll at the rewind | - | TR-DHM VP |
| reels | small tensions, so inertia weighs more | unwind max 1000 kgf, rewind max 750 kgf | TR-DHM VP |
| accuracy listed | steady / accelerating | speed +-0.1 % / +-0.4 %; tension +-1.5 % / +-3 % | TR-DHM VP |
| stop times | emergency / quick / normal | 25 / 28 / 75 s | TR-DHM VP |
| ironing roll | squeezes air out of the laps, adds lap friction at the tangent point, stops weaving | contact 35-70 mm from the tangent point; foil 0.0003-0.030 inch | TR-US595 EX (patent) |
| ironing roll load | line load | 2 N/mm in use; above 4.3 N/mm risk of breaks (model output, a cleaning line for high-purity foil, not a mill) | TR-ZUO24 EX |
| ironing roll schedule | air pressure against coil diameter | model said to exist; no numbers | TR-WQ07 AB |
| gauge actuators | entry tension fast, speed slow; position control "useless" | - | P4-SMS98 EX; TM-LC18 VP |
| start | low stress target and heavier gauge target, then raise tension | - | PK-S16 FT |
| ramp | "variable acceleration" inside the speed gauge loop; speed raised until tension is at its limit | - | LC19 AB; TM-LC18 VP |
| mass flow at low speed | gauge delay 8.7 s at 0.3 m/s for a gauge 2.6 m away `[computed]`; speed from rolls slips at coil ends | - | TR-POLY VP |
| tension measured or calculated | calculated (torque and diameter) better at low speed, measured better at speed; combined | - | TM-LC28 EX (aluminium cold mill) |
| roll kiss | the higher force at low speed raises the kiss force, so the measured load is not the foil load | repository numbers, 5.3 | TM-LA36 FT; repo |

Three consequences for a model `[derived]`:

1. With bridle rolls the reel is not the boundary of the gap span. The inertia error of 1.2 (g)
   reaches the gap only through the bridle's own speed and tension loops. Whether the plant mill
   has bridles decides which inertia to use.
2. The winding start is governed by the ironing roll and air entrainment, not by a belt wrapper
   model for steel. Air entrainment against speed has no aluminium data in the repository
   (L-COIL-09 covers the stack law only).
3. Because speed and tension are the gauge actuators, the ramp is inside the gauge loop: the
   acceleration is itself controlled by gauge. A prescribed linear ramp is the wrong input for a
   foil pass; the right one is the plant's rule.

---

## The judgement, phase by phase

| phase | part | verdict | reasons |
|---|---|---|---|
| **Threading** | times, lengths, sequence, draw-in limit | buildable, not checkable for foil | kinematics; rules of 1.4. Check instead: none open. A plant recipe sheet would do. |
| | tension build-up, first wraps | buildable from 1.1 (c)-(e), not checkable | equations complete; spool friction, wraps and ironing load are plant values. Could be checked only for internal consistency (energy, limits). |
| | gap closing and head gauge at thread speed, foil | **not buildable without plant data** | roll-gap models stop at thread-speed friction (L-BITE-11); no measured low-speed friction, force or gauge for foil. Needs: force, gap, gauge and tensions logged through one thread; the thread gauge or mode. |
| **Ramp up** | quasi-static force, slip, gauge at constant gap against speed | buildable; **checkable on steel** (TR-BOE20), not for foil | the check proves: sign, size and saturation form of the friction and rate effects with the sheet slab model, pure oil, 0.5 to 2.8 mm, 391 mm rolls. It does not prove: foil regime, kerosene speed scale, roll kiss, aluminium rate term. |
| | bearing film term | formula buildable; coefficients **not without plant data** | needs bearing type and a kiss-roll speed sweep. |
| | inertia, tension error, torque margin | buildable, not checkable | 1.2 (g); needs reel motor data even to form a margin; check only against listing accuracies. |
| | gauge loop with changing delay, mass flow | buildable as the tool's own loop, not checkable | the plant's controller is not known (L-DYN-09 to 12). |
| | thermal crown, bending through the ramp | built already (thermal); stack along the history buildable; not checkable | no measured start-up crown for a cold aluminium mill. |
| **Ramp down** | all of ramp up, reversed | same verdicts | quasi-static part has no memory; differences are the hot roll, the coil radii (small unwind, large rewind) and the trigger rule. |
| **Tail-out** | slow-down trigger, heel, lengths | buildable, not checkable | 1.3 (a). |
| | gauge at loss of back tension | buildable (re-solve or elasticity), not checkable | +6 % linear estimate; in the foil regime the tail is off gauge by construction. |
| | pinching, fold-over, tail through the gap | **not buildable without plant data** | no cold-mill model found; plant practice (roll through or stop with a heel) unknown. |

**Smallest set of plant measurements that turns "not checkable" into "checkable":**

1. **One coil logged from thread to stop**, 10 Hz or faster, on one foil pass, three times: after
   a roll change (cold rolls), on warm rolls, and a repeat. Signals: exit speed and entry speed
   (or roll speed plus one strip speed), force both sides, cylinder position, entry and exit
   tension as measured and as reference, both reel torques or currents and reel speeds, exit
   gauge, entry gauge if there is one, bending, coolant state, flatness channels if recorded.
   This alone checks ramp, inertia, gauge and thermal trajectory, and gives thread and tail data.
2. **A speed step at steady state** with the gauge trims frozen or logged: two or three steps of
   +-10 % at constant tension. Gives `dh/dv` and `dP/dv` at run speed (BT-G13 in the register).
3. **A kiss-roll speed sweep without strip** at two forces, cylinder position against speed, or
   simply the bearing type. Gives the film term or removes it.
4. **The recipe as numbers**: thread speed; thread gauge or gap mode; tension reference against
   time or wraps; wraps before tension; ironing roll load against diameter; ramp rates; the
   slow-down trigger; tail-out speed; heel wraps; metres scrapped at head and tail.
5. **Reel and path data**: motor inertia and gear ratio, torque limits, direct or calculated
   tension control, inertia compensation on or off, bridle rolls or not, span lengths.

Items 4 and 5 are a form to fill in, not a measurement campaign.

---

## What could be built, ranked

Ranked by value for the owner's question per unit of work and by how little each rests on
unverified inputs.

| rank | build | reuses | new | checkable with open data? |
|---|---|---|---|---|
| 1 | **Coil timeline**: phases with times and lengths per pass (thread, tension-on, ramp, run, slow-down, tail, heel), trigger radius, share of coil per phase | `transient_t1` (prescribed transport), `operating.py` phase names, `mill_limits` | the trigger rule of 1.3 (a), heel and head lengths, phase table in the result | arithmetic only; one foil record for lengths (TM-LC20) |
| 2 | **Reel torque and tension budget through the ramps** (fills L-LIM-02) | `mill_dynamics.reel_inertia_kg_m2`, `mill_limits` reel checks, gauge elasticities of `foil_gauge` | torque balance per phase with a compensation-error share `e`, loss torque, lowest steady tension checked during ramps, gauge error from tension error | no; listing accuracies only |
| 3 | **Speed-effect benchmark and selectable speed law** | sheet slab (`chatter.derive_bite_response`, `slab`), `bite_tribology.friction_at_speed`, prototype `p07_coil_sweep.py` | benchmark case from TR-BOE20 tables (four tests); law forms plateau-plus-exponential and power; optional rate term; report of `mu(v)` backed out from slip | **yes, on steel**; says nothing final on foil |
| 4 | **Bearing film term as an optional input** | stand equation in `mill_dynamics` | `O(v, P)` in the two printed forms; off unless coefficients are entered | no |
| 5 | **Crown and bending trajectory along the coil** | `roll_thermal.simulate`, `roll_stack`, prototype `p11_states_along_coil.py` | stack re-run on the crown of each time step; bending demand against time against the bender range | no |
| 6 | **Tail estimate**: gauge and trough margin as entry tension falls to zero | roll-gap solvers at zero tension, `band_width._troughs` | a tension sweep to zero; L-COIL-16 turned from "not assessable" into a stated loss of margin | no |
| 7 | **Span-reel-gap transient**: tension from zero and through a ramp with the gap as the element between two spans | `transient_t2_two_reel`, slip and gauge sensitivities of `BiteResponse` | gap as a speed-ratio element (1.1 c), real span stiffness, torque-mode reels, first-wrap holding check | no; code-to-equation only (TR-OZA12, TR-SOL08 forms) |
| 8 | **Gauge loop with speed-dependent delay** and a mass-flow estimate | `foil_gauge.simulate` | time-varying delay, gain schedule, speed-measurement error | no |

Not worth building now: head gauge at thread speed for foil (needs a sticking-friction roll gap
and low-speed friction data); belt-wrapper or first-wrap slippage mechanics; tail pinching.

---

## Part 8. Looked for and not found

Search terms are given so the searches can be repeated. Bibliographic and technical terms only.

1. **An open time series of a cold or foil mill through acceleration, deceleration, threading or
   tail-out.** Zenodo: "cold rolling mill time series", "rolling mill acceleration thickness
   tension", "aluminium foil rolling", "cold rolling strip thickness speed tension dataset",
   "tandem cold mill data", "reversing mill coil data", "strip break cold rolling", "rolling mill
   threading". DataCite (datasets): "cold rolling mill", "rolling mill strip thickness tension
   speed", "aluminium foil rolling", "tandem cold mill", "reversing cold mill", "strip rolling
   acceleration", and titles with "cold rolling", "rolling mill", "rolling force prediction",
   "aluminum strip rolling", "strip flatness", "cold rolled strip process data". Figshare: "cold
   rolling mill", "rolling mill strip", "aluminium foil rolling", "tandem cold mill". Hugging
   Face: "rolling mill", "cold rolling", "tandem cold", "strip rolling", "aluminum foil", "steel
   coil process", "winding tension". Web: "kaggle dataset cold rolling mill time series rolling
   speed thickness tension roll force coil acceleration".
2. **The content of TR-RAL** (variables, sampling, whether ramps are kept): host refused.
3. **An open-source cold-mill transient simulator.** GitHub repository search: "rolling mill
   simulation", "cold rolling simulator", "rolling mill control", "cold rolling model", "tandem
   mill", "web handling tension", "winding tension control", "rolling mill simulink", "strip
   rolling", "roll-to-roll tension", "rolling mill digital twin", "reversing mill", and eight
   longer phrases with no hits. Web: "open source simulation code tandem cold rolling mill
   dynamics tension thickness acceleration".
4. **Printed coefficients of a friction-against-speed law for aluminium in kerosene**, and the
   values of a, b, c of the 1952 law. Terms: "tandem cold mill friction coefficient as a function
   of rolling speed empirical formula", "Sims and Arthur 1952 speed-dependent variables in cold
   strip rolling", "measured coefficient of friction versus rolling speed cold rolling aluminium
   lubricated experimental results table".
5. **The friction law of the 2006 Pittsburgh thesis** (friction against draft, roll speed and a
   friction characteristic, after the 1973 tandem-mill text): the repository host answered 403.
   Seen as a citation only [TR-PIT06 CIT].
6. **Coefficients of a bearing oil-film compensation for a cold mill.** Terms: "backup roll oil
   film bearing thickness compensation formula rolling speed roll force AGC cold mill
   acceleration".
7. **Measured tension, force or gauge through a thread or the first wraps on any cold mill**, and
   any coiling-start model for foil on a spool. Terms: "single stand reversing cold rolling mill
   threading sequence thread speed tension build-up belt wrapper first wraps", "belt wrapper
   tension reel first wraps strip head friction capstan number of wraps".
8. **Tail-out mechanics for cold strip or foil** (gauge at loss of back tension measured, tail
   pinching, fold-over). Terms: "tandem cold mill threading tail-out model equations stand
   without back tension thickness deviation tail end rolling tension loss".
9. **Head and tail off-gauge length on a single-stand cold or foil mill, measured.** Terms: "head
   end tail end thickness control single stand reversing cold mill low speed mass flow AGC laser
   velocimeter off-gauge length measured metres acceleration". Tandem and reversing steel
   figures only.
10. **Measured thermal crown against time after a start on a cold aluminium mill.** Terms: "work
    roll thermal crown evolution during start-up cold rolling mill aluminium measured or simulated
    crown versus time minutes time constant after roll change", "cold rolling work roll thermal
    crown transient simulation results reaches steady after minutes".
11. **Foil-mill practice with numbers for the ironing roll load on a mill, speed-dependent
    tension, heel wraps and the slow-down trigger.** Terms: "aluminium foil rolling mill automatic
    deceleration tail end stop remaining wraps on spool coil diameter calculation speed
    optimisation thread speed ironing roll", "aluminium foil mill ironing roll pressure rewind
    coil density air entrainment start of coil speed dependent tension taper".
12. **Interlock logic of a cold mill** in any published form.

**Hosts.** Opened this time: the London university repository (thesis downloaded). Still
refused: the Cardiff repository (403), the Pittsburgh thesis repository (403), IEEE DataPort
(403, reader time-out), one Brazilian proceedings download (returned a web page). GitHub's
programming interface refuses third-party repositories; only search and raw README files work.

---

## Sources

### Earlier ids used here (not re-described)

P4-ABB09, P4-ASA81, P4-INE, P4-LI14, P4-SMS98, P4-SON13, P4-SUL86, P4-US121, PK-S16, TM-LA36,
TM-LC18, TM-LC20, TM-LC28, BF-S52, P3-M2, SS-S35, LC19, LB1, LA8, D1, D2, D6, S1, S11, and
Tabary et al. 1996 (J. Tribol. 118:629, AB): as listed in `phase4-literature.md`,
`gap-open-data-codes.md` and `gap-thermal-material-dynamics.md`. D1 was read further here (twelve
byte ranges of the file, 30 MB).

### New sources

| id | reference | URL or DOI | metal, mill | read |
|---|---|---|---|---|
| TR-BOE20 | Boemer D. (2020) "Numerical modeling of friction in lubricated cold rolling", PhD thesis, University of Liège | https://orbi.uliege.be/handle/2268/245441 | steel, pilot mill, two-high | FT of sections 3.1, 3.2.1 (start), 3.2.1.2 and appendix E tables E.19-E.45; the rest not read |
| TR-OZA12 | Ozaki K., Ohtsuka T., Fujimoto K., Kitamura A., Nakayama M. (2012) "Nonlinear receding horizon control of thickness and tension in a tandem cold mill with a variable rolling speed", ISIJ Int. 52(1):87-95 | https://www.jstage.jst.go.jp/article/isijinternational/52/1/52_1_87/_pdf | steel, tandem (one stand simulated) | FT of sections 3, 4.1 and 5 (pages 89-90 as page images, results text) |
| TR-ALV12 | Alves P.G., Moreira L.P., de Castro J.A. (2012) "Dynamic simulator for control of tandem cold metal rolling", ABCM Symposium Series in Mechatronics 5; and Alves, de Castro, Moreira, Hemerly (2012) Materials Research 15(6):928 | https://abcm.org.br/symposium-series/SSM_Vol5/Section_II_Control_Systems/12431.pdf ; https://doi.org/10.1590/S1516-14392012005000137 | steel, five-stand tandem | FT of page 41 (equations 1-7); EX of the journal version |
| TR-SOL08 | Soler N., Isermann R., Feldmann F. (2008) "Improved drive control for multi-stand cold rolling mills", IFAC World Congress | https://skoge.folk.ntnu.no/prost/proceedings/ifac2008/data/papers/1051.pdf | steel, tandem | FT of sections 3 and 5 (text layer) |
| TR-PIT08 | Pittner J., Simaan M.A. (2008) "Optimum feedback controller design for tandem cold metal rolling", IFAC World Congress | https://skoge.folk.ntnu.no/prost/proceedings/ifac2008/data/papers/0289.pdf | steel, tandem | FT of the introduction and model summary |
| TR-PIT06 | Pittner J.R. (2006) "Pointwise linear quadratic optimal control of a tandem cold rolling mill", PhD thesis, University of Pittsburgh | https://d-scholarship.pitt.edu/concern/etds/3d944642-5b7d-47aa-b51f-8fed158b2354 | steel, tandem | CIT (record page only; file refused) |
| TR-MIK26 | Mikhaylyuk A., Bazzaro G., Gasparetto A. (2026) "Predictive hybrid model for process optimization and chatter control in tandem cold-rolling", Appl. Sci. 16:1262 | https://air.uniud.it/retrieve/4cd6c6ad-21fc-4bdc-aef5-c69056a3df20/applsci-16-01262-v3%20%281%29.pdf | steel, five-stand | EX (section 2 with equation 2) |
| TR-ZEN15 | Zeng L., Zang Y., Gao Z., Liu K., Liu X. (2015) "Stability analysis of the rolling mill multiple-modal-coupling vibration under nonlinear friction", J. Vibroengineering | https://www.extrica.com/article/16133 | steel, tandem | EX (section 2.1); cites Sims R.B., Arthur D.F. (1952) J. Iron Steel Inst. 172:285 (CIT) |
| TR-GAO16 | Gao Z., Zeng L., Zang Y. (2016) "Effect of rolling process parameters on stability of rolling mill vibration with nonlinear friction", J. Vibroengineering | https://www.extrica.com/article/16569 | steel | EX |
| TR-KUC | Kucsera P., Béres Z., "Hot rolling mill hydraulic gap control (HGC) thickness control improvement", Acta Polytechnica Hungarica (year not captured) | https://acta.uni-obuda.hu/Kucsera_Beres_62.pdf | steel, hot mill | FT of sections 1.4 and 2 (page 98 as an image) |
| TR-TIE16 | Tie M., Bi J., Ding J. (2016) "Hybrid intelligent modelling and simulation for cold tandem rolling process", IET Control Theory Appl. 10(12):1420 | https://doi.org/10.1049/iet-cta.2015.0842 | steel, 2030 mm five-stand | EX (section 2) |
| TR-IJCA9 | Zhang F., Zhang Y., Chen H. (2016) "Automatic gauge control of plate rolling mill", Int. J. Control and Automation 9(2):143 | http://article.nadiapub.com/IJCA/vol9_no2/14.pdf | steel, plate mill | EX (section 5) |
| TR-IJU13 | Yin Y., Cao L., Wang Y., Fu H. (2013) "Research and design of hydraulic AGC system model of cold rolling mill", IJUNESST 6(5):89 | http://article.nadiapub.com/IJUNESST/vol6_no5/9.pdf | steel, cold mill | EX |
| TR-COBEM | "Output thickness and rolling force models in cold rolling steel", COBEM 2007 paper 2342 (authors not captured) | https://abcm.org.br/app/webroot/anais/cobem/2007/pdf/COBEM2007-2342.pdf | steel, five-stand | EX (list of control loops) |
| TR-ZHA05 | Zhang W. (2005) "Analysis and compensation of oil film thickness in hydrostatic-dynamic bearing for cold rolling", Machine Tool and Hydraulics | https://en.cnki.com.cn/Article_en/CJFDTOTAL-JCYY200508027.htm | steel, cold mill | AB |
| TR-ZHQ07 | Zhang Q., Hu X., Zhao Z., Wang G. (2007) "Developing mathematical model for relative thickness of oil film in support roll bearing of plate mill", J. Northeastern Univ. 28(1):68 | https://xuebao.neu.edu.cn/natural/CN/Y2007/V28/I1/68 | steel, plate mill | AB |
| TR-ABS | Thesis outline, oil-film compensation in acceleration and deceleration, 1450 mm five-stand cold mill (author not captured) | http://www.abslw.com/48/abs1784648.html | steel | contents list and summary only |
| TR-SPT15 | "New rolling method of reversing cold rolling mill", METEC 2015 paper (authors not captured) | https://steelplantech.com/assets/pdf/technology/New-Rolling-Method-Of-Reversing-Cold-Rolling-METEC2015.pdf | steel, reversing | FT (text layer; vendor paper) |
| TR-US580 | US 5,806,359 (1998) "Optimized operation of a two stand reversing rolling mill" | https://www.freepatentsonline.com/5806359.html | steel, two-stand reversing | EX |
| TR-US412 | US 4,123,011, "Coil unwind and wind-up method and apparatus therefor" | https://patents.google.com/patent/US4123011A/en | strip line | EX |
| TR-US835 | US 8,353,190, "Method and device for winding metal strips onto a coiling mandrel" | https://www.freepatentsonline.com/8353190.html | strip | EX (one sentence) |
| TR-US595 | US 5,957,404 (1999) "Ironing roll with cam for following coil/strip tangent point" | https://exa.ai/library/legal/patent/g1nyf39bgs9 | aluminium foil and strip | EX |
| TR-PARK17 | Park Y., Park H. (2017) "Quantification of coil slippage during initial coiling with belt wrapper", Int. J. Automotive and Mechanical Engineering 14(2) | https://doi.org/10.15282/ijame.14.2.2017.11.0340 | steel | EX |
| TR-ATA | Ataíde A.C., Oliveira F.C., Pertence A.E.M., Cetlin P.R., method for measuring strip-to-mandrel friction on a cluster-mill coiler, REM (year not captured) | https://www.scielo.br/j/rem/a/Rv5YpgfKzR3tG6sgBz6dQ7d/?lang=pt | stainless steel, cluster mill | EX (abstract and introduction) |
| TR-SON | "Galvanising line coil winding: stress and failure modes" (2026), trade page | https://www.steelonthenet.com/resources/technical/coil-winding-galvanising-lines.html | galvanised steel, process line | VP |
| TR-CMEMO | "Comprehensive thickness control technology of 1180 MPa grade ultra-high strength steels in cold tandem rolling", China Mechanical Engineering (2024) (authors not captured) | https://www.cmemo.org.cn/EN/10.3969/j.issn.1004-132X.2024.02.019 | steel, tandem | AB |
| TR-WAN03 | Wang D.D., Tieu A.K., Lu C., D'Alessio G., Yuen W.Y.D. (2003) "Modeling and optimization of threading process for shape control in tandem cold rolling", J. Mater. Process. Technol. 140:562 | https://doi.org/10.1016/S0924-0136(03)00834-3 | steel, tandem | EX (section snippets) |
| TR-BOU03 | Boulter B.T. (2003) "Winder/unwinder scheduling equations", IEEE IAS Annual Meeting | https://apicsllc.com/apics/Ie_ias03/IAS4p5a.htm | web and strip lines | EX (text; equations are images) |
| TR-ABBAN | Drive maker's application note on web tension control (reel inertia, friction compensation) | https://assets.markallengroup.com/article-images/59551/Tension-Control-Application-Guide.pdf | web winding | VP |
| TR-MIT | Tension control guide of a drive maker (torque balance of a reel) | https://dl.mitsubishielectric.co.jp/dl/fa/document/catalog/clutch/sh-170011eng/sh170011eng-d.pdf | web winding | VP |
| TR-POLY | Laser velocimeter application note, mass-flow gauge control | https://www.polytec.com/en/velocimetry/solutions/industries/steel-aluminum-metals/mass-flow-control (and the maker's note "Enhanced speed measurement for AGC mass flow, tandem cold mills") | cold mills | VP |
| TR-ABBSIM | Vendor article "Rolling mill simulator" and brochure on nonlinear simulation of cold rolling | https://library.e.abb.com/public/0ea6d06526ab010ec1257288004f8b82/75-78%20SRAS21_72dpi.pdf | steel, tandem | VP |
| TR-DHM | Mill listing, 1450 mm four-high non-reversing aluminium foil mill (probably the listing cited earlier as P3-M2) | https://www.dhm-aluminum.com/aluminum-foil-semi-finishing-mill1 | aluminium foil | VP |
| TR-ZUO24 | Zuo X., Lv Z. (2024) "Influence of ironing roller on the wrinkling of a 4N6 aluminum foil during the coiling process of cleaning line", Metals 14:1073 | https://doi.org/10.3390/met14091073 | aluminium foil, cleaning line | EX |
| TR-WQ07 | Wang Q. (2007) "Design of ironing roll of aluminum strip and foil rolling mill" | http://en.cnki.com.cn/Article_en/CJFDTOTAL-YSJF200702014.htm | aluminium | AB |
| TR-LIM84 | Lim L.-S., Lenard J.G. (1984) "Study of friction in cold strip rolling", J. Eng. Mater. Technol. | https://doi.org/10.1115/1.3225688 | aluminium 1100, 5052, laboratory mill | AB |
| TR-ZHL92 | Zhang S., Lenard J.G. (1992) "The effects of the reduction, speed and lubricant viscosity on friction in cold rolling", J. Mater. Process. Technol. 30:197 | https://doi.org/10.1016/0924-0136(92)90346-T | aluminium, laboratory mill | AB (a citing sentence) |
| TR-PAW03 | Pawelski H. (2003) "An analytical model for dependence of force and forward slip on speed in cold rolling", steel research int. | https://doi.org/10.1002/srin.200300189 | copper, production mill | AB |
| TR-SPO75 | Spooner P.D. (1975) "Analysis and control of strip rolling mills", PhD thesis, Imperial College London | http://hdl.handle.net/10044/1/22817 | steel, tandem | FT of sections 3.3, 4.1.3, 4.3 (start) and the reference list; whole text searched for "thermal" |
| TR-WRI12 | Wright B.P. (2012) "Thermal behaviour of work rolls in the hot mill rolling process", EngD thesis, Cardiff University | https://orca.cardiff.ac.uk/id/eprint/36081/ | steel, hot strip mill | AB |
| TR-COL89 | Collins D.St.P. (1989) "Mill roll profile control by means of spray cooling", PhD thesis, Dorset Institute | https://eprints.bournemouth.ac.uk/318/ | aluminium, hot reversing mills | file opened; contents list and two passages (text layer scrambled) |
| TR-GUN82 | Gunawardene G.W.D.M. (1982) "A static model of a Sendzimir mill for use in shape control", PhD thesis, Sheffield City Polytechnic | https://shura.shu.ac.uk/19734/ | steel, cluster mill | EX |
| TR-RAL | "RAL_TCM" (2025), IEEE DataPort | https://doi.org/10.21227/6gd8-2s52 | steel, tandem | registry description only |
| TR-MEN | "Synthetic tandem cold rolling dataset and paired closed-loop control results" (2026), Mendeley Data | https://doi.org/10.17632/rbgr77wbwy | steel, simulated | registry description and file list |
| TR-GAO22 | Gao, Xu, Li, Ji (2022) "Roll eccentricity extraction and compensation based on MPSO-WTD and ITD", PLOS ONE; supplement S1 | https://doi.org/10.1371/journal.pone.0259810 | cold mill | AB; supplement opened (two columns, 1000 rows) |
| TR-GH1 | GitHub `pjkang2023-hub/cold-rolling-mill-simulator` | (repository) | steel, six-stand | README only |
| TR-GH2 | GitHub `D4ASCR/D4ASCR` | (repository) | aluminium | README only (three lines) |
| TR-GH3 | GitHub `Zerohertz/Roll-to-Roll-Simulation-GUI` | (repository) | web line | README only |
| TR-GH4 | GitHub `1500ssp-oss/timc-rolling-replay` | (repository) | ultra-thin strip | README, first part |

## Scripts and downloads

- `scripts/tr_checks.py` (standard library): fits of three speed-law forms to the TR-BOE20
  tables, elasticities, printed laws evaluated, ramp and trigger kinematics, rope-friction
  ratios, span stiffness, coil inertia, delay and mass-flow estimates. Run
  `python3 -I scripts/tr_checks.py`.
- `scripts/d4ascr_speed_scan.py`: scan of byte-range samples of D1 for speed changes. Run
  `python3 -I scripts/d4ascr_speed_scan.py downloads/d4ascr/part_*.csv`.
- `scripts/xlsx_peek.py`: lists a spreadsheet's sheets and first rows with `zipfile` and `xml`
  only.
- `downloads/`: one folder per file fetched (papers, two theses, the D1 samples, one
  spreadsheet). Nothing in it was executed. `notes_working.txt` is a working file, not part of
  the report.
