# Phase 3 research: roll stack, closed gap, width coupling, edges, spray rows and mill limits

Written 2026-11-21 for the owner's Phase 3 decision, before anything of Phase 3 was built. The
prototype scripts named beside `[computed]` numbers (`prototypes/...`) are in
`docs/dev/gap-implementation/prototypes/phase3-research/`; the downloaded papers are not kept in
the repository. This report builds on [gap-shape-stack-winding.md](gap-shape-stack-winding.md)
(source ids `SS-S..`), [gap-bite-tribology.md](gap-bite-tribology.md) (`BT-S..`) and
[spray-nozzles.md](spray-nozzles.md) (`SN..`); what those established is cited, not repeated.
Part 4 lists statements of the guide and of the limitations register that this reading
contradicts; they are not yet corrected there (see the README of this folder).

## How to read the tags

Every number, equation and claim carries how it was seen. Never upgraded.

| tag | meaning |
|---|---|
| `FT` | full text read (the part read is stated in the source list) |
| `EX` | excerpt or search-reader extract of the full text |
| `AB` | abstract only |
| `VP` | vendor, trade or sales page |
| `[from memory]` | not verified in this session |
| `[derived]` | my own derivation, shown |
| `[computed]` | my own calculation; the script is named |

Source ids start with `P3-`; the list is in section 5. "Demo pass" means the repository's
battery-foil case pass (50 -> 30 um, 1.2 m wide, work roll 270 mm, backup roll 750 mm, barrel 1.5 m,
0.9586 kN/mm, `scenarios/band_diagnosis_battery_foil.json` and its result artifact).

Symbols used throughout: `x` position along the barrel from the mill centre [m]; `B` strip width;
`h` exit gauge, `H` entry gauge; `p` strip force per unit width [N/m]; `q` work-roll / backup-roll
force per unit length; `k` roll-to-roll (kiss) force per unit length; `J` bending force per chock,
positive when it opens the gap at the barrel ends; `D_w`, `D_b` work-roll and backup-roll diameters;
`E`, `nu` roll modulus and Poisson ratio; `a` half the bite length; `Q = -dp/dh` strip stiffness
per width [Pa]; `K_fb` tension-feedback stiffness per width [Pa]; `N_x'` exit-tension force
sensitivity [m] (the repository's names).

## The findings that matter most

1. **The local transfer of a narrow roll stripe is not decided by the roll stack or by the roll
   kiss.** In a slit-beam stack model of the demo mill, the profile part of the transfer of a
   50 mm stripe differs from the half-space formula the repository already uses by under 2 % in
   the body of the strip and by 5-10 % within 50 mm of the edge, with the kiss active or not
   `[computed, prototypes/bump_transfer.py, bump_transfer_profile.py]`. The ten-fold spread
   (pointwise feedback against kernel) is a strip question: how much of the far-field tension
   deviation acts at the bite. It needs the strip model of section 1.3, a three-dimensional
   computed case, or a plant step test. No published computed case of a narrow stripe at foil
   gauge was found.
2. **Published mill models use the pointwise tension feedback in the repository's form.** Three
   industrial stack models with roll kiss use `sigma_f(x) = mean + E*(dh/h - dH/H)` and feed it
   into the local roll force [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19; P3-MAS83 FT flow chart].
   This contradicts the repository's sentence that the literature "neither supports nor
   contradicts" the feedback. The form is supported; its size for a narrow band at foil gauge is
   not validated by any of them. One source says outright that the classical strip models assume
   the stress at the bite exit equals the far-field stress [P3-ZHA23 EX], which is the assumption
   the repository's kernel removes.
3. **A published aluminium foil kiss case exists** with mill dimensions: work roll 270 mm, backup
   roll 635 mm, barrel 1683 mm, foil 30 -> 15 um, 1100 mm wide, 300 tf, kiss force "about 22 % of
   the whole" at -40 tf bending, the bender acting on the barrel ends and little on the strip
   [P3-MAS83 FT p.852]. Flow stress, friction and roll cambers are not given. The prototype gives
   35 % at -40 tf and 17.5 % at zero bending with assumed strip stiffness and cambers
   `[computed, prototypes/bench_masui.py]`: same order, not a validation.
4. **Kiss onset on the demo mill**: with flat rolls the work rolls touch below about 90-110 um exit
   gauge; with 20 um of radius camber below 50-70 um; with 37.6 um below 15-30 um. At 30 um and
   flat rolls 13.8 % of the screw load passes roll to roll, 71 % of a load increment still reaches
   the strip, and negative bending is carried almost entirely by the kiss
   `[computed, prototypes/kiss_onset.py, kiss_gauge_edge.py]`. The onset is a property of the
   ground camber, the bending and the strip width, not of the gauge alone.
5. **Foil work rolls are slender, not short and stiff.** Barrel-to-diameter ratios of 5.8-7.1 for
   work rolls and 2.1-2.7 for backup rolls in six mill descriptions [P3-M2, M3, M4 VP; P3-MAS83 FT;
   P3-IHI09 FT]. The work roll lies on the backup roll like a beam on an elastic foundation with a
   characteristic length of 0.30 m `[computed, prototypes/check_kernel.py]`, shorter than the half
   barrel. A beam model with the backup-roll contact is the simplest adequate model; a rigid work
   roll is not.

---

## Part 0. What a recipe check needs from Phase 3

A recipe check works backwards from a product: gauge and tolerance, flatness, profile, strength
and elongation, surface, pinholes, coil size. For each pass it must say whether the mill can do
it and what may go wrong. The quantities, per pass and per phase of the coil (threading,
acceleration, steady running, deceleration, tail-out):

| quantity | given by Phases 0-2 | given by 3a | needs something else |
|---|---|---|---|
| Separating force | yes: sheet bite, foil bites (`foil_bite`, `halfspace_bite`), order of magnitude at foil gauge (L-BITE-02, -05) | the share that by-passes the strip (kiss); the screw load the load cell reads is strip force + kiss force + 2J | a measured force per pass to calibrate friction and flow stress |
| Torque | yes: torque is an output of the sheet and both foil bites (`slab`, `foil_bite`, `halfspace_bite`); at foil gauge with their stated limits | no | drive losses, bearing friction: plant values |
| Motor power | torque x speed and pass heating exist | margin against the mill's power curve needs the limit data of 1.6 | the motor's base speed and field-weakening curve |
| Exit gauge and its response | gauge sensitivities to tension, speed, friction (`foil_gauge`, C1), kiss stiffness an input | the kiss stiffness as an output (1.2) | the plant's AGC mode per pass |
| Profile (crown, edge drop) | crown heredity with a supplied gap crown only | yes: gap profile from stack, cambers, bending, thermal camber (1.1, 1.4) | entry profile of the coil (previous pass or supplier) |
| Flatness (low order) | no (bending and tilt "assumed to remove it", L-LOOP-02) | yes: stack + strip coupling (1.1, 1.3); bending and tilt needed and their margins | shapemeter target curve of the plant |
| Flatness (local bands) | yes, with the ten-fold spread (L-SHAPE-02, -19) | only if 1.3 settles the feedback | a plant step test |
| Roll and strip temperature | yes: `roll_thermal`, pass heating, coil temperature | roll ends and edge rows (1.4, 1.5) | spray calibration (A5 routine exists) |
| Cooling capacity at the planned speed | partly (one row, one coefficient) | total flow by rows (1.5) | pump flow, header drawing |
| Friction regime, film | yes (`bite_tribology`, load-sharing closure) | no | oil data, a forward-slip measurement |
| Margins against mill limits | no limit data in the tool | the limit record and rule checks (1.6) | nameplate data |
| Chatter onset speed | yes (`chatter`, C1, C2, C8) | kiss as a parallel stiffness (small change) | 3b items C3-C6 only for severity |
| Buckling, coil ridges, troughs | yes (G4, G9, G11 in reduced form) | edge tension from 1.4 | stack law of the coil |
| Strip break risk at the edges | no | edge tension from stack + thermal fall-off (1.4) | a notch-sensitive tension limit; break statistics |
| Mechanical properties after the pass | hardening law per pass, no softening (L-MAT-03, -10) | no | **3b item B7 in a light form** |
| Pinholes | no | no | **3b item B5 as a rule** |
| Surface (brightness, roughness) | regime labels only | no | 3b items BT-G9..11; for a recipe a roll-roughness rule per pass is enough |
| Transients: threading, acceleration, deceleration, tail-out | speed effect on gauge through friction (C1); roll temperature in time (`roll_thermal.simulate`) | bending needed against force and thermal camber as they change; kiss on and off with force | tension build-up and loss at head and tail: a sequence model (Phase 4 itself) |

**The 3a / 3b split holds, with three corrections.**

- **B7 (softening and recovery) is needed for recipes in a light form.** Battery foil is sold on
  tensile strength and elongation; a schedule that runs a coil too hot fails the product, not a
  band test. A rule check against a temperature-time limit per alloy is enough; the creep and
  stress model of A8 stays in 3b. Reason: the repository already carries the elongation decay
  above 90 C as a literature statement (L-MAT-10) with nothing computed.
- **B5 (pinholes) is needed as a rule only**: a gauge-against-pinhole-class table per alloy and
  filtration grade. No model.
- **Two items of 3a are not needed for recipes and could move down**: settling the local
  stripe transfer (finding 1; it is a band-diagnosis question and the stack does not settle it),
  and the detail of barrel necks and chocks in A7 beyond a simple end condition. The mill limits
  and the stack are needed first by Phase 4; the multi-row header is needed only for its total
  flow per row and what stays on.

BT-G14 (pack rolling) is not needed for the battery-foil recipe (single-sheet passes) but would
be for any product below about 10 um; BT-G16 and BT-G15 stay in 3b.

---

## Part 1. 3a in depth

### 1.1 Roll stack of a four-high mill

**Physical statement.** The strip pushes the work rolls apart over its width. The work roll (WR)
is held by the backup roll (BUR) along the barrel and by the bending cylinders at its necks; the
backup roll is held at its bearings by the screws or cylinders. Four deformations set the loaded
gap across the width: bending and shear of the two rolls as beams; the local approach of work
roll and backup roll at their contact line; the local indentation of the work roll by the strip;
and the ground and thermal cambers. The gap profile, with the entry profile of the strip, sets the
elongation across the width and so the flatness. The earlier survey listed the model families
[SS-S1, S2, S5, S7, S8]; this section gives one in implementable form.

**Method chosen: slit beam with influence functions** (Shohet and Townsend 1968 `[from memory]`;
the form below follows P3-JIA11 FT and P3-OGA91 FT). The barrel is cut into `m` slices of width
`dx`; each force distribution is a set of forces at the slice centres; beam deflections and local
flattenings are sums of influence coefficients; contact sets are found by iteration.

**Beams.** For a mill symmetric about its centre the half roll is a cantilever clamped at `x = 0`.
Deflection at `x_i` from a unit force at `x_j`, bending plus shear:

```
c(x_i, x_j) = x_<^2 (3 x_> - x_<) / (6 E I)  +  (1 + nu) D^2 x_< / (6 E I)        [P3-JIA11 eq. 4, FT]
x_< = min(x_i, x_j),  x_> = max(x_i, x_j),  I = pi D^4 / 64
```

The operators of eq. 4 were lost in the text extraction of the chapter; the signs here are restored
by derivation: the first term is the textbook cantilever, the second equals `(4/3) x_< / (G A)`
with `G = E / (2 (1 + nu))`, `A = pi D^2 / 4` `[derived]`, a shear factor 4/3. The backup roll is
the same cantilever with the screw reaction subtracted: a force at `x_j` contributes
`c_b(x_i, x_j) - c_b(x_i, L_s/2)`, `L_s` the distance between the screws `[derived; P3-JIA11 eq. 7
gives a closed form whose signs were lost]`.

**Work roll / backup roll contact.** Approach of the two axes under a line force `q`:

```
delta_wb(q) = (2 q (1 - nu^2) / (pi E)) * ( 2/3 + ln(2 D_w / b) + ln(2 D_b / b) )
b^2 = 8 (1 - nu^2) q R_w R_b / (pi E (R_w + R_b))                                   [P3-IHI09 eq. 14, FT; P3-JIA11 eq. 16-17, FT]
```

The two sources disagree on the constant: P3-IHI09 prints `ln[2 pi (R1 + R2) E / (q (1 - nu^2))]`,
which is the form with diameters above `[derived]`; P3-JIA11 as extracted has `2 R / b` in the
logarithms, smaller by `ln 4` in the bracket. A third value `[from memory]`, Johnson's compression
of a cylinder, has `-1` where these have `+2/3`. The constant shifts the mill stretch, not the
profile; the derivative `d delta / dq` (the foundation modulus) differs by under 15 %.

**Work roll / strip indentation with axial coupling.** The surface displacement of the work roll
under the strip load, relative to a reference depth `d`, from the half-space solution as modified
by Nakajima and Matsumoto:

```
v(x) = ((1 - nu^2) / (pi E)) * Int Int [ 1/sqrt((x - x')^2 + xi^2) - 1/sqrt((x - x')^2 + d^2) ] p'(xi, x') dxi dx'
d = D / e                                                                            [P3-OGA91 eq. 6, FT page image]
```

`p'` is the contact pressure, `xi` the rolling direction. For a pressure uniform over the bite
length `2a` and over one slice `[s1, s2]` of axial offsets, on the bite centre line, the integral is
closed `[derived; checked against brute-force integration to 1e-6, prototypes/check_kernel.py]`:

```
K(s1, s2) = ((1 - nu^2) / (pi E)) * ( F(s2) - F(s1) - 2a (asinh(s2/d) - asinh(s1/d)) ) / (2a)     per unit line force
F(s) = sign(s) * 2 ( a asinh(|s|/a) + |s| asinh(a/|s|) )
```

Its two-dimensional limit is `(2 (1 - nu^2) p / (pi E)) (ln(d/a) + 1) = c p ln(D/a)`
`[derived; checked numerically]`. P3-OGA91 eq. 7-8 give an equivalent closed form with a factor
that converts the uniform to an elliptical pressure along the bite, accurate to 1 % against
numerical integration on their test case (strip 1344 mm, work roll 526 mm, 17.48 MN, arc 25.6 mm)
[P3-OGA91 FT p.601]. P3-JIA11 eq. 12 is a third closed form (rectangle solution minus a term at
depth `R_w`), unusable from the extraction. The kernel replaces the repository's
`C(lam)`: for a cosine load it gives the same logarithm, and it also gives the relief at the strip
edge that the Fourier form cannot.

**Cambers.** `c_w(x)`, `c_b(x)`: radius deviations from the nominal radius, ground plus thermal.
The thermal camber is `roll_thermal`'s radius growth per axial station; a measured roll profile
(G13, already an input) enters the same way.

**Bending and tilt.** Bending force `J` per chock at the bending cylinder centre `L_J/2`: a point
force on the work-roll beam and, with opposite sign, on the backup-roll chock or the housing
(the usual design reacts it in the backup chock `[from memory]`; the prototype reacts it through
the roll contact, as P3-JIA11 eq. 21 does). Tilt and any wedge need the full-length model: two
rigid-body unknowns per roll (translation and rotation), force and moment balance per roll, the
same influence coefficients taken from one end `[derived]`. Shifting, CVC and roll crossing are not
relevant to a plain four-high foil mill; variable-crown backup rolls (VC, DSR, DVC) are, as the
actuator that still works at closed gap [P3-MAS83 FT; SS-S27, S28], and enter as a commanded
backup-roll camber.

**Discretised system (symmetric half, upper roll pair; the strip mid-plane is a symmetry plane).**
Unknowns: `q_i`, `i = 1..m` (WR-BUR); `s_i` (gap side: strip force `p_i` for slices under the
strip, kiss force `k_i` outside it); `Y` (work-roll axis height at the centre minus nominal
radius); `D` (backup axis minus work axis minus both radii, at the centre). `2m + 2` unknowns.

```
half gap at slice i:   g_i/2 = Y + sum_j c_w(i,j) (s_j - q_j) dx + c_w(i, L_J/2) J - c_w,i + sum_j K_ij s_j
                       (K_ij includes the mirror slice at -x_j; under the strip g_i = h_i)

(A) WR-BUR, slice in contact:   D + sum_j [c_b'(i,j) + c_w(i,j)] q_j dx - sum_j c_w(i,j) s_j dx
                                 - c_w(i, L_J/2) J - c_b,i - c_w,i + delta_wb(q_i) = 0
    slice not in contact:        q_i = 0                       (c_b' = backup influence with screw reaction)
(B) strip slice:                 s_i = p(h_i) - K_fb [ (h_i - mean h) - (h/H)(H_i - mean H) ]
    kiss slice, touching:        g_i = 0
    kiss slice, open:            s_i = 0
(C) work-roll balance:           sum_i (s_i - q_i) dx + J = 0                               [P3-JIA11 eq. 21, FT]
(D) one of:                      sum_i q_i dx = P/2  (screw load given)   or   h at the centre given
```

`delta_wb` and `p(h)` are linearised about the last iterate (Newton); after each solve a slice
with negative contact force is released and an open slice with negative gap is closed
[P3-OGA91 FT p.600: "If there are negative contact force components, the corresponding roll
elements are to be treated as non-contact elements and then repeat"]. The term with `K_fb` is the
tension feedback of 1.3. P3-OGA91 solves the same system with the strip linearised as
`p = G (h_ref - g) + p_ref` (eq. 14-17) and re-linearises until the force distribution changes by
under 0.5 % of the mean.

**Cost in the standard library** `[computed, prototypes/stack4h.py]`: 75 slices (10 mm on a
1.5 m barrel), 152 unknowns, dense elimination: about 1 s per converged case; 150 slices: 15-25 s.
Newton with full steps converges in 3-4 solves when the contact sets are stable; the residual then
sits near 1e-6 of the largest line force (round-off of the unscaled dense solve; scale the
equations before using it for derivatives).

**Alternatives.** Simplified mixed FEM (Timoshenko beam elements on Winkler foundations, Malik
[SS-S1, S2, S3]): sparse, easier for six-high and CVC, but the Winkler strip has no axial coupling
and so no edge drop from flattening. Guo's linear system of beams on half-space contact
[P3-GUO97 AB]: the same content as above in one linear solve when the contact sets are known.
Transport matrices, 3D FEM: not suited to the standard library. A foil four-high mill needs none
of the features that make SM-FEM attractive.

**What is the simplest adequate model for foil?** The brief asked to check whether foil mills
have short, stiff barrels. They do not:

| mill | WR dia x barrel mm | L/D WR | BUR dia x barrel mm | L/D BUR | source |
|---|---|---|---|---|---|
| foil mill, kiss case | 270 x 1683 | 6.2 | 635 x 1683 | 2.7 | P3-MAS83 FT |
| 1450 foil mill | 260 x 1500 | 5.8 | 700 x 1450 | 2.1 | P3-M2 VP |
| foil mill SA008 | 280 x 2000 | 7.1 | 800 x 1850 | 2.3 | P3-M4 VP |
| used foil roughing mill | 230 x 1400 | 6.1 | 550 x 1400 | 2.5 | P3-M3 VP |
| "company B", aluminium thin strip and foil | 280 x 1950 | 7.0 | 820 x 1950 | 2.4 | P3-IHI09 FT Table 1 |
| used foil mill (narrow; the listing gives the work roll as both 228.6 and 280 mm) | 280 x 1100 | 3.9 | 559 x 1100 | 2.0 | P3-M5 VP |

P3-MAS83 says it directly: "the aluminum foil mill is a slim mill of which WR barrel/WR dia. ratio
is relatively large, so that the roll bender effects largely on work roll deflection at barrel
sides but has little effect at the strip portion" [FT p.852]. Magnitudes for the demo mill
`[computed, prototypes/check_kernel.py]`:

| quantity | value |
|---|---|
| WR-BUR approach at the demo load | 31.5 um |
| WR-BUR foundation modulus `dq/d delta` | 2.7e10 Pa |
| work-roll `E I` | 5.5e7 N m2 |
| beam-on-foundation length `(4 E I / k)^(1/4)` | 0.30 m |
| strip-side indentation per roll at 0.96 kN/mm, `a` = 1.19 mm | 14.3 um (two rolls 28.7 um, against 30 um of gauge) |
| compliance to a cosine load, wavelength 0.05 / 0.1 / 0.3 / 1.0 m: local flattening | 8.3e-12 / 1.0e-11 / 1.3e-11 / 1.7e-11 m2/N |
| same wavelengths: work-roll beam on the backup-roll foundation | 1.8e-14 / 7.4e-14 / 7.4e-13 / 1.3e-11 m2/N |

So: for wavelengths under about 0.3 m the roll surface indentation is the whole compliance (this is
why finding 1 holds); from 0.3 m up to the barrel length the beam and the backup-roll contact matter
as much. The simplest adequate model is therefore: both rolls as beams with shear, a pointwise
non-linear WR-BUR spring, the axial half-space kernel on the strip side, the kiss contact of 1.2,
and a linearised strip with tension feedback. Leaving out the axial kernel loses edge drop and
kiss onset; leaving out the work-roll beam loses the bender.

**Inputs and where a plant gets them.** Roll drawings: diameters (current, they change with
grinding), barrel lengths, bearing centre distance, bending cylinder positions, neck diameters,
backup-roll chamfers. Grinding records: camber height and form of work and backup rolls. Mill
data sheet: bending range and its sign convention. Pass log: screw load, bending, tilt.

**Not known.** The barrel-end correction of the half-space kernel (Hacquin's
`2.4 (1 - r_neck/R_barrel)` [SS-S8 EX]) was not re-read; near the barrel end the half-space is too
stiff. How the plant's bender is reacted. Whether top and bottom halves differ (one roll carrying
a stripe breaks the symmetry; the model then needs both halves).

### 1.2 Closed gap (roll kiss)

**Physical statement.** Under the strip the roll surfaces are pressed in; outside the strip they
recover, and the work-roll ends are bent toward each other by the backup rolls. When the exit
gauge is of the order of these two displacements the roll surfaces touch outside the strip. From
then on part of the screw load passes roll to roll.

**Onset condition** `[derived]`. With `f(x)` the strip-side indentation of one roll, `y_w(x)` the
work-roll axis deflection toward the pass line relative to the strip edge and `c_w` the radius
camber, the gap at a distance `s` outside the strip edge `x_e` is

```
g(x_e + s) = h(x_e) - 2 [ f(x_e) - f(x_e + s) ] - 2 y_w(x_e + s) + 2 [ c_w(x_e) - c_w(x_e + s) ]
kiss where g <= 0
```

At the edge of a wide loaded strip the indentation is half its interior value and it decays over a
distance of the order `D/e` (0.1 m for a 270 mm roll), so indentation alone closes the gap when
`h < c p ln(D/a)`, the two-dimensional flattening of one roll: 14.3 um for the demo pass, 29.8 um
at 2.2 kN/mm `[computed, prototypes/kiss_onset.py]`. The work-roll bending term is of the same size
or larger on a slender roll, and the camber term works against both. Hence the onset is not a
gauge: on the demo mill at 0.96 kN/mm and zero bending `[computed, prototypes/kiss_onset.py]`:

| exit gauge um | flat rolls: kiss kN / % of load / length per side mm | radius camber 20 um | radius camber 37.6 um |
|---|---|---|---|
| 15 | 217 / 18.9 / 150 | 119 / 10.3 / 150 | 35 / 3.0 / 150 |
| 30 | 159 / 13.8 / 150 | 64 / 5.5 / 140 | 0 |
| 50 | 90 / 7.8 / 120 | 8 / 0.7 / 60 | 0 |
| 70 | 35 / 3.1 / 70 | 0 | 0 |
| 90 | 2 / 0.2 / 20 | 0 | 0 |
| 110 | 0 | 0 | 0 |

(150 mm is the whole barrel overhang beyond the strip.) Strip width at 30 um, flat rolls: 1.0 m
23.6 %, 1.2 m 13.8 %, 1.3 m 8.3 %, 1.4 m 3.0 %. This reproduces the trade range the repository
quotes (50-200 um) and the patent statement "less than 100 um" [P3-US0488 EX]; the strip law was
held fixed while the gauge was moved, so the table shows the geometry only.

**Kiss contact law.** Two equal cylinders: Hertz half-width `b_k^2 = 4 k R_w (1 - nu^2) / (pi E)`
`[derived]`; approach of the axes `(2 k (1 - nu^2) / (pi E)) (2/3 + 2 ln(2 D_w / b_k))`
[P3-JIA11 eq. 16-17 FT; P3-IHI09 eq. 14 FT]. P3-JIA11 argues that the half-space kernel is not
suited to the short kiss length and uses this pointwise form; P3-OGA91 uses a second kernel matrix
(its eq. 8) so that strip and kiss indentations interact; the prototype uses the kernel of 1.1 with
the Hertz width. The contact set is found by the active-set rule of 1.1. P3-IHI09 instead
classifies each slice as no contact, direct contact or rolling contact from the centre distance
and iterates on the force distribution (its 2.6-2.8).

**Share of the load, published.**

| case | kiss force | source |
|---|---|---|
| Aluminium foil 30 -> 15 um, 1100 mm, WR 270, BUR 635, barrel 1683, 300 tf, tensions 10 kgf/mm2, bending -40 tf | "about 22 % of the whole"; kiss at every bending from -40 to +20 tf | P3-MAS83 FT p.852, computed |
| Steel 0.2 -> 0.12 mm, 160 mm wide, WR 63, BUR 228, barrels 249 mm, no bending | 65.30 kN of 595.99 kN rolling force (11.0 %), length 36.0 mm, crown 36.54 against 45.56 um | P3-JIA11 FT Table 2, computed |
| same mill: no kiss below 15.8 % reduction (entry under 0.1425 mm for 0.12 mm exit) | 0 | P3-JIA11 FT 4.2 |
| 6-high, WR 140, 900 mm barrel, 0.07 -> 0.05 mm, 785 kN, decrease bender 9.8 kN/chock | 1.0 kN | P3-IHI09 FT Table 4 |
| 10-high, steel 0.209 mm entry, 200 mm wide, 211 kN, bender 0 / -9.8 kN/chock | 0.6 / 16.1 kN | P3-IHI09 FT Table 6 |
| 12-high, 0.05 -> 0.03 mm, 200 mm, 98 kN | "quite large roll-kiss force" (figure only) | P3-OGA91 FT Fig. 7 |

No measured kiss force in an aluminium foil mill was found. P3-IHI09 states that splitting the load
into rolling and kiss parts is why its thickness predictions hold down to foil ("companies A and
B", four-high aluminium mills; a calculated-against-measured thickness plot from 0.03 to 0.2 mm,
no kiss numbers) [FT 3.1].

**What it does to the gauge response** `[computed, prototypes/kiss_gauge_edge.py]`, demo mill, flat
rolls, kiss active:

| screw load kN | strip kN | kiss kN | centre gauge um |
|---|---|---|---|
| 1035 | 909 | 127 | 35.42 |
| 1150 | 991 | 159 | 34.63 |
| 1265 | 1073 | 192 | 33.84 |
| 1380 | 1154 | 226 | 33.06 |

71-72 % of a load step reaches the strip, 28-29 % goes into the kiss; the gauge moves 0.0068 um/kN
against 0.0113 um/kN with an open gap. The kiss stiffness `dF_kiss / d(-h)` is 4.1-4.3e10 N/m,
against 8.9e10 N/m for the strip (`Q B`) and 6e9 N/m for the demo's housing. This is the number
`foil_gauge.gauge_sensitivities(..., kiss_stiffness_n_m)` asks for and sets to zero (L-DYN-09).
So the kiss alone does not make the load useless; the strip's own stiffness (38 times the mill's in
the guide's 3.2) does most of that, and the kiss takes a further third. "Speed and tension control
the gauge" follows from the bite (Phase 1 and C1), with the kiss as a parallel spring. P3-MAS83
Fig. 18 shows the same: at closed gap +-50 tf of load still moves the thickness distribution.

**What it does to the bender** `[computed, same script]`, demo mill with 37.6 um radius camber (flat
strip, gap just open at zero bending), strip-side load held:

| tension feedback | +100 kN/chock (opens the ends) | -100 kN/chock (closes them) | kiss force at -100 |
|---|---|---|---|
| none | crown -10.5 um | +3.3 um | 208 kN |
| kernel level (1.5e12 Pa) | -0.62 um = -2073 I-units | +0.21 um = +665 I-units | 202 kN |
| pointwise (1.47e13 Pa) | -0.067 um = -222 I-units | +0.023 um = +72 I-units | 202 kN |

Negative bending of 200 kN in total puts 202 kN into the kiss: it is reacted roll to roll, and its
effect on the strip is a third of the same force applied positively. This is the mechanism behind
"work roll bending force is not effective" [P3-OGA91 FT, Table 1: control range of the tension
distribution for 4.9 kN/chock, 51 N/mm2 in normal rolling against 30 N/mm2 at roll kiss; backup
crown 228 against 183; intermediate bending 217 against 153] and behind P3-MAS83's sentence quoted
in 1.1. Two sources report the sign of the bender effect reversing at closed gap: more decrease
bending makes the strip edges thicker [P3-IHI09 FT 3.2.2; P3-MAS83 FT "a slight concave ... a
phenomenon peculiar to the kiss rolling"]. The prototype shows the reversal on the P3-MAS83
geometry (centre minus edge -0.57 um at -40 tf, no feedback) and not on the demo geometry: it
depends on the mill.

**What it does to sprays.** Nothing published. By the model: a thermal stripe inside the strip is
transferred as before (finding 1); the thermal camber as a whole changes the kiss force like a
ground camber does, so zone cooling near the strip edges moves load between kiss and strip.

**The transfer of a local roll bump** `[computed, prototypes/bump_transfer.py,
bump_transfer_profile.py]`. Gaussian bump of 50 mm full width at half height on both rolls, demo
mill, `T = -dh / (2 dR)`:

| model | feedback | bump at 0.30 m | bump at 0.55 m (edge at 0.60 m) |
|---|---|---|---|
| half-space indentation only, straight roll axes | none / kernel / pointwise | 0.3328 / 0.0242 / 0.0026 | 0.3311 / 0.0241 / 0.0026 |
| full stack, gap open | none / kernel / pointwise | 0.3280 / 0.0235 / 0.0026 | 0.3077 / 0.0217 / 0.0024 |
| full stack, flat rolls, kiss active (150-165 kN): profile part | none / kernel / pointwise | 0.3259 / 0.0234 / 0.0025 | 0.3238 / 0.0229 / 0.0025 |
| same: including the uniform gauge shift | none / kernel / pointwise | 0.3300 / 0.0268 / 0.0059 | 0.3324 / 0.0340 / 0.0137 |
| repository closed form, cosine of 0.10 m | none / kernel / pointwise | 0.398 / 0.030 / 0.0033 | - |

The closed form is for a cosine, the rows above for a Gaussian, hence the 20 % offset. With the
kiss active a bump also shifts the whole gauge a little, because the kiss holds the rolls like a
position stop while an open gap under load control holds the mean force; that shift makes no band.
The repository's rule "the mean component keeps `Q`" stays right for the profile.

**What would settle the ten-fold uncertainty, precisely.** The quantity is `A_x h / E`: the
tension deviation at the bite exit per unit relative gauge deviation, for a gap disturbance of
50-100 mm wavelength at foil gauge (the kernel says 0.086, the pointwise form 1; guide 7.14). It is
decided by three things the stack does not contain: how the neutral point and the slip of each
fibre respond to its own entry and exit tension; how fast the tension deviation develops in the
spans (P3-ZHA23: about one strip width for low-order shapes, proportional to the lateral scale);
and how much metal moves sideways in the bite. To settle it one of these is needed:

1. a strip model across the width that solves the bite per fibre with its own tensions and couples
   the fibres through the plane-stress spans (1.3), checked against
2. a three-dimensional computed case with a prescribed narrow gap disturbance (Lam3/Tec3 class;
   none published for foil), or
3. a plant test: one spray zone closed for a known time, the roll growth from a roll temperature
   scan or the thermal model, the strip response from the shapemeter (the repository's A6 emulation
   exists for this).

**Published cases to check a closed-gap model against**: P3-JIA11 Table 2 and P3-MAS83 Fig. 17-18
(section 1.7). Neither contains a local bump.

### 1.3 The width-coupled strip model in full

**What the classical coupling is.** Cut the strip into fibres. A fibre reduced more than its
neighbours is longer; held in the same strip it carries less tension at the exit and, by the same
argument on the entry side, more or less at the entry; lower tension raises its roll force; the
roll yields; the reduction difference shrinks. The models differ in what else they allow.

| piece | published form | what the repository has |
|---|---|---|
| Exit tension from the gauge profile | `sigma_f,i = mean + E (dh_i/h - dH_i/H)` [P3-IHI09 eq. 17 FT] | the same with `xi` (`strip_shape`, pointwise feedback) |
| Entry tension too | `sigma_b = mean - E eps`, `sigma_f = mean - E eps`, the same strain difference `eps` on both sides [P3-OGA91 eq. 19 FT] | exit only in the standard levels; entry in the kernel (`N_e'`) |
| Lateral flow in the bite | `w = -beta E r (l_d^2 / k_f) d2 eps / dx2`, `beta` = 0.05, `r` reduction, `l_d` arc of contact, `k_f` mean yield stress, attributed to Matsumoto et al. [P3-OGA91 eq. 18 FT; the original not read]; or a plastic-flow coefficient `eta`, 1 = no lateral flow [P3-KON81 AB]; or a shape-disturbing coefficient [P3-KIM10 EX]; or variational / strip-element models (Lian, Liu) [SS-S21, S22] | one constant `xi` (L-SHAPE-15) |
| Force from local tensions | the two-dimensional bite formula evaluated per fibre with its tensions (Hill's equation in P3-OGA91; Stone or Hill-Misaka in P3-IHI09) | the bite sensitivities `Q`, `N_x'`, `N_e'` |
| Stress at the bite exit against far downstream | assumed equal by the variational and strip-element methods; in fact they differ, and the difference decays over about one strip width for parabolic and quartic shapes (98.8 % at one width) [P3-ZHA23 EX]; the coupling of entry / exit tension and velocity "studied by the authors in previous research" (their ref. 27, not read) | the width-coupling kernel (K1-K5), half-infinite spans |
| Buckled bands | stress capped near zero, in-bite fields hardly changed [SS-S8; P3-ABD08 EX] | band-wise cap; wavelength search beside |

**The lateral-flow relation as a wavelength filter** `[derived from P3-OGA91 eq. 18]`. With
volume constancy the length strain difference is the thickness strain difference minus the
lateral strain, `eps + w = eps_h`. For a component `cos(kappa x)`:

```
eps(kappa) = eps_h(kappa) / ( 1 + beta E r (l_d kappa)^2 / k_f )
```

For the demo pass (`E` 70 GPa, `k_f` 175 MPa, `r` 0.4, `l_d` 2.38 mm): 0.98 at 0.3 m, 0.85 at
0.1 m, 0.58 at 0.05 m, 0.18 at 0.02 m `[computed, prototypes/kiss_onset.py]`. This is a published
wavelength dependence where the repository's kernel found none (a different mechanism: plastic
flow in the bite, not elastic spans). It is "ad hoc" in the source's own word, written for steel
(`E` = 206 GPa there), and unverified for aluminium foil; S21 of the earlier survey found lateral
displacement confined to the edges at 40-50 um. It would lower a 50 mm band by roughly 0.6 on top
of whichever feedback level holds.

**How strip and stack are iterated.** Three published loops:

- P3-IHI09: assume the gap at the edges and the force distribution; compute deflections; compute
  the force per slice from the local centre distance; correct the exit tension by eq. 17; repeat
  until the force distribution converges; adjust the edge gap to meet the load (its 2.8).
- P3-OGA91: linearise the strip (eq. 14), solve stack and strip in one matrix equation including the
  kiss forces, recompute the linearisation from the non-linear bite with the new tensions, repeat
  to 0.5 %.
- P3-MAS83: give force and reduction at the centre, compute crown and tension distribution, with
  kiss load where the gap closes (its Fig. 8).

The prototype follows P3-OGA91 with `K_fb` constant. With the feedback 20-200 times `Q` the
system is stiff: the thickness profile is nearly pinned and the roll takes up the mismatch. The
solve handles this without relaxation because the feedback is inside the matrix.

**What "G3 in full" would add to the repository, in order of value.**

1. The entry profile and entry flatness of the coil as inputs (`H_i`, an entry length deviation),
   so that crown heredity comes out of the model and is not a coefficient. Needed by recipes.
2. The entry-tension term in the standard feedback (P3-OGA91 eq. 19): `K_fb = (N_x' + N_e') E xi / h`
   in place of `N_x' E xi / h` `[derived]`.
3. The lateral-flow filter above as an option beside `xi`.
4. Finite spans in the kernel (bite to shapemeter, bite to coil): a boundary condition change in
   K4-K5.
5. A per-fibre non-linear bite in place of the linear sensitivities, for large deviations (edges).

None of these settles which feedback level holds. Finding 2 changes the wording only: the
pointwise form is what published mill models use, and those models reproduce measured thickness
and crown, not narrow bands.

**Benchmarks.** P3-OGA91 Fig. 7-12: delivery and entry tension distributions of 100-200 N/mm2
range across a 200 mm strip at 0.03 mm, figures only. P3-ZHA23: strain gauges on aluminium strip on
a 265 mm two-high mill, stress against time as the gauge leaves the bite (the model's fitted decay
only). P3-WAN14 AB: a "self-correction coefficient" of front tension and an "attenuation
coefficient" of back tension computed with an influence-function stack; numbers not seen.

### 1.4 Edge drop, roll ends and strip edges

**Mechanism of edge drop.** Three parts are named in the literature: work-roll bending beyond the
strip edge by the overhanging backup-roll contact, relief of the roll indentation at the strip
edge, and lateral metal flow at the edge [P3-WEI23 EX; P3-LI18 AB]. Edge drop is quoted as the
gauge at 115 mm minus the gauge at 15 mm from the edge [P3-WEI23 EX]. Higher force, reduction or
gauge increase it; tension reduces it, back tension more than front tension [P3-WEI23 EX].

**Size at foil gauge** `[computed, prototypes/kiss_gauge_edge.py]`, demo mill, camber for a flat
strip, 5 mm slices:

| distance from the edge mm | 2.5 | 12.5 | 22.5 | 32.5 |
|---|---|---|---|---|
| gauge minus centre gauge um, no feedback | -2.93 | -0.71 | -0.16 | +0.13 |
| same, kernel feedback | -0.26 | -0.05 | -0.01 | +0.01 |
| same, pointwise feedback | -0.029 | -0.005 | -0.001 | +0.001 |
| line force over centre value (pointwise) | 1.43 | 1.08 | 1.02 | 0.99 |

The drop zone is about 20 mm wide (about 17 bite half-lengths). At foil gauge the
tension feedback suppresses the gauge drop and turns it into a force peak at the edge (40 % above
the body in the last 5 mm) and a loose edge fibre of about 100 I-units (pointwise) to 900 I-units
(kernel) in that last slice. No lateral flow is in the model, and the edge is where flow happens
[SS-S21], so these are upper values. The force peak is what wears the roll at the strip edge
[P3-JIA11 FT 4.3] and explains two-tone bands at old strip edges. P3-LEE14 EX reports measured
profiles of copper foil rolled to 12 um on a six-high mill with edge drop "accurately predicted",
figures only.

**Thermal camber beyond the strip edge.** Heat enters only under the strip; the roll growth falls
off outside it by conduction along the barrel, and sprays cannot raise it [SS-S36 VP]. Length of
the fall-off `[derived]`: for a roll cooled weakly at its surface (Biot number `h R / k` well below
1) the section is isothermal and the mean temperature decays as `exp(-x / l)`, `l = sqrt(k R / (2 h))`
(a fin of section `pi R^2` and perimeter `2 pi R`); for strong cooling the slowest radial mode
decays as `exp(-2.405 x / R)`. For `R` 0.135 m, `k` 40 W/mK: 232 mm at 50 W/m2K (unsprayed,
Biot 0.2), 56 mm in the strong-cooling limit (the demo's 3400 W/m2K has Biot 11.5)
`[computed, prototypes/kiss_onset.py]`. So whether the roll outside the strip is sprayed decides
whether the camber falls off over 50 mm or over 200 mm. `roll_thermal` already solves this field
with adiabatic barrel ends; what is missing is the end loss and the edge rows.

**Tight edges and their size.** One patent gives numbers from a cold mill: edge zones 1 and 20
of the shapemeter above the body by "in excess of 1000 psi" (6.9 MPa, about 10 I-units), with loose
zones 2 and 19 beside them; with induction heating of the roll at the strip edges the edge tension
came down "to approximately 500 psi or less"; the roll diameter change needed "on the order of
about 0.005 inch" (127 um) [P3-EP199 EX]. Tight edge with a loose pocket beside it, and strip
breaks from it: SS-S32.

**Edge actuators.**

| actuator | what is published | source |
|---|---|---|
| Hot-edge sprays | oil up to 120 C on both header ends in 26 mm zones | SN6 VP (P3-LEC VP) |
| Hot-edge inductors | two inductors on slides following the strip edges, air gap held to 1 mm, "90 % efficiency", "uses <10 % of the energy used by hot edge sprays", used for thin strip, foil and can stock | P3-PRI VP |
| Flatness system support | spot cooling, hot-edge sprays and inductive heaters, each with on/off, multi-step or pulse-length control | P3-ABB VP |
| Edge thermal spraying, modelled | a finite-difference study for aluminium cold rolling exists; only its title was seen | P3-WANG23 (title only) |

Power, temperature rise and distance from the edge for any of them: not found.

**Barrel ends and necks.** No source beyond the earlier survey's (A7 row: TM-LA8, LA26, LA37). For
the stack the neck matters as the lever arm of the bending force and as beam length to the
bearing; for the thermal model as a loss path. Both are inputs, not models.

**What this gives the tool.** With the stack: edge drop and the edge force peak as outputs (G15
"falls out of G1" is confirmed, but only with the axial kernel). With an end condition and edge
heat sources in `roll_thermal`: the fall-off slope. With both and the strip coupling: an edge
tension, to compare with a limit the plant has to supply.

### 1.5 The multi-row spray header

The earlier report settled pitches, zone widths, valve types and data (SN1-SN46). This section
answers the open question behind L-FRIC-10 and adds what the stack needs.

**Does a lubrication flow stay on when a cooling zone closes? What published descriptions say.**

| statement | applies to | source |
|---|---|---|
| "Basic cooling/lubricating ensures that the rolls never run dry, while selective cooling influences profile and flatness. ... the 'basic cooling' nozzles are activated according to the strip width being rolled, while the 'selective nozzles' are activated in accordance to the flatness deviations." | cold, hot and foil mills, vendor general | P3-LEC VP |
| "Normally, two rows of nozzles are used in one header. The row of nozzles directed to the roll gap is for the basic cooling and lubricating of the rolls. It can be adjusted from the centre outwards to match the strip width ... approx. 20-30 % of the header flow rate. The second row ... selective cooling utilizing 70-80 %" | selective cooling in cold mills | P3-WEN EX (= SN2) |
| "banks of spray nozzles apply the fluid directly to the rolls in order to effectively cool them, whilst further separately controlled spray nozzles direct fluid on to the rolls nearer to the roll nip in order to lubricate the rolling process"; "for the purpose of lubrication alone, flow rates of less that 10 litre/minute can suffice" against "up to several thousand litres per minute" for cooling | aluminium cold strip and foil mills with kerosene | P3-EP237 EX (= SN23) |
| With direct application the entry coolant headers "must not impair the entry rolling lubrication" | cold steel | P3-LLO EX (= SN3) |
| In the 80/20 scheme "up to a third of the basic spray is being used to spray into the bite to assist in the roll bite lubrication"; the scheme is "normally" for steel mills and aluminium hot mills; cold aluminium has 2 or 3 rows | cold steel example; table for cold aluminium | P3-TUC EX (= SN1) |
| "The zone cooling control also monitors the overall spray pattern to maintain a specified average level of coolant flow" | flatness controller, general | P3-TEL VP |
| Pulsing mode drawn with pulse-width ratios of 10 % and 90 % | vendor general | P3-LEC VP |
| Level control drawn with levels 1 to 7 (5 to 35 l/min); no level zero in the table as extracted | aluminium hot and cold mills | P3-HOB EX (= SN13) |

Reading: every published description that separates the functions keeps a basic or lubrication
flow on over the strip width and switches only the selective rows; none is specific to a named
foil mill; none gives a minimum flow per zone for a single-row pulsed header. The earlier report
also found a cold mill with two rows of 34 nozzles per work roll on the entry side only [SN14].
For the repository this supports "supply held" as the default bound for a header with a basic row,
and leaves both bounds for a single-row header until the plant says which it has.

**Rows, roles and what stays on (for the header input of `spray-nozzles.md` 3(b)).**

| row role | zone-controlled? | typical share | stays on when a zone closes |
|---|---|---|---|
| basic / lubrication, aimed toward the bite | set to the strip width, not to flatness | 20-30 % of header flow [P3-WEN EX]; lubrication alone under 10 l/min [P3-EP237 EX] | yes |
| selective, one or more rows per zone | yes, at the shapemeter pitch | 70-80 % | no |
| level rows 1 : 2 : 4 | yes, in steps | 5 / 10 / 20 l/min [P3-HOB EX] | the lowest level may be the floor: not stated |
| edge rows at 26 mm | yes | - | - |
| hot-edge rows | yes, outside the strip edge | - | - |

**Valve types and times.** On/off; pulse-width (ten levels per valve [SN10 VP]; ratios 10-90 %
drawn [P3-LEC VP]); multi-step; proportional. Response 30 ms, pulse rates 5-10 Hz [SN6, SN11 VP].
A minimum on or off time used by a flatness controller: still not found in any open source.

**What the stack adds to the header question.** The low-order thermal camber is now an actuator
in the model: the basic row's width setting and the average spray level change the camber and so
the bending needed and the kiss force. A header model that knows only stripes misses that.

### 1.6 Mill limits for a foil or thin-strip cold mill

All `VP` unless marked; sales listings and vendor pages, one mill each. Ranges, not a mill.

| quantity | values found | sources |
|---|---|---|
| Work roll diameter | 230, 254 (max), 260, 270, 280 mm; range offered 140-280 mm | P3-M3, M1, M2, MAS83 FT, M4, M5, IHI09 FT; M6 |
| Backup roll diameter | 550, 559, 635, 670, 700, 800, 820 mm; offered 440-1000 mm | P3-M3, M5, MAS83 FT, M1, M2, M4, IHI09 FT; M6 |
| Barrel length | 1100, 1400, 1450-1500, 1683, 1700, 1850-2000, 1950 mm | P3-M5, M3, M2, MAS83 FT, M8, M4, IHI09 FT |
| Strip width | 600-1280; 700-1400; up to 1300; 1000-1700; up to 1500; 950-1670 mm | P3-M3, M1, M2, M4, M8, IHI09 FT |
| Separating force (maximum) | 5490 kN (560 t); 5970 kN; 8000 kN; "up to 8000 kN" | P3-M3, M1, M4, M7 |
| Force used in a foil pass | 300 tf (2940 kN) at 1100 mm, 30 -> 15 um, computed case | P3-MAS83 FT |
| Bending force | -250 to +400 kN per side; in use on aluminium four-high mills: +510 to -157 and +608 to -29 kN/chock (table garbled in extraction, assignment to mills uncertain) | P3-M1; P3-IHI09 FT Table 2 |
| Tilt | 950 kN per side (as listed; probably the differential load) | P3-M1 |
| Speed (maximum) | 600 (roughing, old); 1200; 1200; 1440; 1500; 1500; 1500 m/min | P3-M3, M2, M4, M5, M1, M6, M7 |
| Threading speed | 10-20 m/min; 18 m/min | P3-M2, M4 |
| Main drive power | 300 kW (400 hp, roughing); 520 kW (2 x 260); 650 kW; up to 1500 kW | P3-M3, M5, M1, M7 |
| Reduction per pass | 30-60 %; 20-60 %; 35-60 % in use | P3-M2, M4, IHI09 FT |
| Forward slip allowed for | 0-20 %; 0-15 % | P3-M2, M4 |
| Unwind tension | 1125-4355 N; max 9.8 kN (1000 kgf); max 22 kN (2260 kg); 0.8-15.7 kN | P3-M1, M2, M4, M3 |
| Rewind tension | 1875-2485 N; max 7.4 kN (750 kgf); max 13.7 kN; 0.55-11 kN | P3-M1, M2, M4, M3 |
| Tension stress in use | entry 20-48 MPa, delivery 18-36 MPa (aluminium four-high; assignment uncertain); 98 MPa in the P3-MAS83 foil case | P3-IHI09 FT Table 2; P3-MAS83 FT |
| Reel motors | 2 x 40 kW; 80 + 80 and 80 + 118 kW; 2 x 60 and 60 + 75 kW | P3-M1, M2, M5 |
| Coil | 5-10 t, outside diameter 1350-1810 mm, spool 505/565 mm; up to 20-25 t offered | P3-M1, M2, M4, M8; M6, M7 |
| Entry and exit gauge | entry up to 0.1-0.7 mm; exit to 12 um single, 2 x 6 um doubled | P3-M1, M2, M4, M8 |
| Accuracy quoted | speed +-0.1 % steady, +-0.4-0.5 % accelerating; tension +-1.5 % steady, +-3 % accelerating; gauge +-2 % above 50 um, +-3 % below; flatness 10-14 I-units on line | P3-M2, M4 |
| Stop times | emergency 25 s, quick 28 s, normal 75 s | P3-M2 |
| Coolant | 1200 l/min at 6 bar (oil) | P3-M1 |

Checks `[computed, prototypes/kiss_onset.py]`: 4355 N on 1.2 m x 50 um is 73 MPa and 1125 N is
19 MPa; the 750 kgf rewind limit on 1.3 m x 12 um would be 471 MPa, far above any foil tension, so
at foil gauge the reel's lower tension limit and its control accuracy bind, not its maximum. A
recipe check therefore needs the minimum controllable tension, which no listing gives except P3-M1
(1125 N unwind, 1875 N rewind) and P3-M3 (0.55-0.8 kN with one motor).

For the tool: a mill-limit record (maximum force, bending range, power against speed, speed range,
tension ranges per reel with their minima, coil and spool limits, roll diameter range) and a rule
check per pass. No physics.

### 1.7 Validation: what could check a stack and closed-gap model

| case | given | missing | use |
|---|---|---|---|
| **P3-JIA11 Table 2**, thin steel strip, laboratory four-high (FT) | all mill dimensions (WR 63 mm, BUR 228 mm, both barrels 249 mm, screw and bending centres 340 mm, `E` 22000 kg/mm2, `nu` 0.3), strip 0.2 -> 0.12 mm x 160 mm, friction 0.1, no tension, no bending, flat rolls, flow stress `740 (eps + 0.01)^0.23` MPa from 0.5 mm; results with and without kiss: rolling force 595.99 / 620.25 kN, WR-BUR force 661.29 / 620.25 kN, kiss 65.30 kN, kiss length 36.0 mm, crown 36.54 / 45.56 um at 10 mm from the edge; tables for reduction, width, friction | the rolling-force formula; whether 0.12 mm is the centre gauge; the modified half-space constants as used | code benchmark for the kiss; steel, narrow strip |
| **P3-MAS83 Fig. 17-18**, aluminium foil, production-size mill (FT p.849, 852) | WR 270, BUR 635, barrel 1683, screw centres 2184, bending centres 2123 mm; 30 -> 15 um x 1100 mm; 300 tf; tensions 10 kgf/mm2; bending -40 / 0 / +20 tf; VC roll expansion 0.133 mm at 500 kgf/cm2; thickness profiles across the half width for each bending, each VC pressure and for 250 / 300 / 350 tf; kiss share 22 % at -40 tf | flow stress, friction, roll cambers, entry profile, the strip formula (in its refs 4 and 11); values must be read off small figures | the only aluminium foil kiss case; shape of the bender and load effects |
| **P3-IHI09**, four-high aluminium mills A and B (FT) | roll sizes, product ranges, bender ranges; calculated against measured centre gauge over 0.03-2 mm (plots); six-high and ten-high kiss examples with all inputs (Tables 3-6) | per-pass inputs of the aluminium cases; the garbled tables need the PDF | gauge prediction with kiss; cluster examples are not four-high |
| **P3-OGA91**, 12-high, 0.05 -> 0.03 mm (FT) | mill drawing, loads, tension and force distributions for five actuator settings, control ranges (Table 1), indentation test case | cluster geometry is outside a four-high model; strip data in its refs 7-8 | indentation kernel check (its Fig. 2-4 case); qualitative actuator ranking |
| **P3-LEE14**, copper foil to 12 um, six-high (EX) | roll sizes, pass schedule, measured profiles (figures) | six-high; figures only | edge drop at foil gauge, qualitative |
| Earlier survey: SS-S3 (measured roll profile through SM-FEM, 6061 at 0.236 mm), SS-S20 (integrated deflection and buckling), SS-S5 | as recorded there | no tension feedback in S3 | open-gap stack |
| **P3-EP199**, tight edge with and without edge heating (EX) | edge-zone tensions before and after (over 1000 psi, under 500 psi), 20 zones | mill, gauge, heater power | order of magnitude for an edge indicator |

**What the prototype did with the first two** `[computed]`:

- P3-JIA11 (`prototypes/bench_jiang.py`). With Stone's formula and Hitchcock flattening the case
  lies near Stone's limiting gauge and the coupled iteration did not converge. With a linear strip
  law calibrated on the open-gap force (one calibrated number, the stiffness `Q` assumed as
  0.5 / 1 / 2 times `p / (H - h)`): kiss force 129 / 114 / 101 kN against 65.3; kiss length
  40.5 / 39.0 / 36.0 mm against 36.0; rolling force with kiss 590 / 582 / 575 kN against 596; crown
  open 53.5 / 39.2 / 25.9 um against 45.6 and with kiss 32.5 / 24.7 / 16.8 um against 36.5. Same
  order, the kiss force 1.5-2 times the published one. Not reproduced; the missing force formula
  and the different flattening constants are enough to explain it, which is not the same as
  showing it.
- P3-MAS83 (`prototypes/bench_masui.py`), with assumed strip stiffness, bite length and cambers:
  kiss at every bending from -40 to +20 tf (as the source says), 35.4 / 26.4 / 17.5 / 9.1 % of the
  load at -40 / -20 / 0 / +20 tf against "about 22 %" at -40 tf; bender effect on the profile
  0.57 um between -40 and 0 tf without feedback, with the edges thicker under decrease bending
  (the source's "slight concave").

**Not found:** a measured kiss force; a measured bender influence function on an aluminium foil
mill; a measured edge-drop profile of aluminium foil; any case with a known local roll bump and
the strip's response.

---

## Part 2. 3b, one paragraph per item

**Surface generation (BT-G9, G10, G11).** Best sources: the asperity-crushing and inlet set already
transcribed in `phase1-equations.md` section 2 (E5, E6 FT) and Le and Sutcliffe [SS-S72 EX].
Building it means carrying the roughness state of strip and roll through each bite and adding a
transfer rule from roll to strip; data for foil rolls are the gap.

**Chatter extensions (C3-C6).** Best source: the benchmark set of `phase1-equations.md` 6.1 (E9 FT).
Building them means a non-linear bite inside the chatter model and, from this report, the kiss as a
spring of about half the strip's stiffness in parallel with it (1.2); the grinder part (C4) is done.

**Coil creep and recovery (A8, B7).** No new source here; the earlier reports' PT and TM sets
stand. A light rule (temperature-time limit per alloy against the coil temperature model) is what
recipes need (Part 0); the stress-and-creep model needs a creep law for H18 foil that was not found.

**Pack rolling (BT-G14).** Best source found in passing: P3-US0488 EX, which states the practice
(split pass, doubling pass with a release oil, strain mismatch between the two sheets causing slip
or buckling). Building it means a bite with a sheet-to-sheet interface of its own friction; no
published model was read.

**Elastic zones of the strip (BT-G15, B6).** Best source found in passing: Liu and Lee 2005
[P3-LIU05 AB], an influence-function bite with elastic entry and exit zones for thin strip and
temper rolling. Building it means adding the two zones to the half-space bite; it matters for
light passes only.

**In-bite hardening (BT-G16).** No new source. Building it means a flow stress varying along the
bite in the half-space bite; small once B1 data exist.

**Pinholes (B5).** No model source found; trade statements only (earlier reports). A rule table
per gauge and filtration class is what can be built.

**Downstream steps (G14).** No new source; slitting and separating remain catalogue descriptions
[SS survey section 7].

---

## Part 3. A ranked plan for 3a

Sizes are relative to a Phase 2 package such as the lane winding model.

| # | work package | what it adds | modules touched | register rows and gaps | plant data it needs to mean anything | published check | size |
|---|---|---|---|---|---|---|---|
| 1 | **Mill limits and pass margins** | a mill-limit record and rule checks per pass (force, power against speed, bending range, tension ranges with minima, coil and spool) | `equipment.py`, `schedule.py` / `checked_schedule.py`, case schema, `limitations.py` | new rows; none lifted | nameplate data | none (rules) | small |
| 2 | **Roll stack, symmetric, open gap** | loaded gap profile from cambers, thermal camber, bending and force; bending influence vector; WR-BUR and strip force distributions; edge drop | new `roll_stack.py`; `strip_shape.crown_heredity` (gap crown becomes an output); `flatness_control` (`supplied_actuators` becomes computed); `band_width` shape chain; `roll_thermal` output as camber | G1, G15; L-LOOP-02, L-SHAPE-01 (in part), L-SHAPE-15 (in part) | roll drawings, ground cambers, bending and its sign, screw load per pass | kernel test of P3-OGA91; open-gap row of P3-JIA11; SS-S3, S20 | medium |
| 3 | **Kiss contact in the same solver** | kiss onset, force share, length, kiss stiffness; bender authority at closed gap; strip force net of the kiss | `roll_stack.py`; `foil_gauge.gauge_sensitivities` (kiss stiffness from the model); `foil_regime` block; `chatter` (parallel spring, optional) | G2, BT-G2; L-BITE-15, L-DYN-09 (in part) | strip width against barrel, whether operators see the rolls touch, load at which gauge stops responding | P3-JIA11 Table 2; P3-MAS83 Fig. 17-18 | small on top of 2 |
| 4 | **Benchmarks encoded** (with 2 and 3) | P3-JIA11, P3-MAS83, the indentation case as harness entries with their missing inputs recorded | `benchmarks.py`, tests | L-DATA-12 pattern | none | themselves | small |
| 5 | **Full-length stack: tilt, wedge, off-centre strip, one roll carrying a stripe** | asymmetric shape, tilt influence vector, top and bottom separately | `roll_stack.py`, `flatness_control` | G1 (rest); L-LOOP-02 (rest) | tilt values, drive and operator side loads | none found | small to medium |
| 6 | **Strip coupling in full** | entry profile and entry flatness; entry-tension term; lateral-flow filter as an option; finite spans in the kernel; the stack run at each feedback level | `strip_shape` (`transfer_radius_profile`, `differential_elongation`, `width_coupling_kernel`), `band_width.width_coupling_section`, `roll_stack.py` | G3; L-SHAPE-02, -19 (reworded, not lifted), L-SHAPE-15 | entry profile scan, span lengths, a zone step test with a roll temperature scan | P3-OGA91 tension figures; P3-ZHA23 decay | medium |
| 7 | **Roll ends and edges** | end loss and edge heat sources in the thermal model; fall-off length; edge tension indicator from stack + strip | `roll_thermal` (end condition, heat-source segments), `roll_stack.py`, `band_width` | G7, A7 (simple form); L-HEAT-01 (adiabatic ends) | roll temperature scan past the strip edge, hot-edge system data, break statistics, a tension limit | P3-EP199 order of magnitude | small to medium |
| 8 | **Multi-row spray header** | rows with roles, flows and what stays on; valve types; hot-edge rows; default for the oil-supply bound | `roll_thermal.SprayHeader`, `flatness_control`, `band_local` / local coupling, schema | L-HEAT-16, L-FRIC-10 (default chosen by header type; both bounds kept for single-row) | header drawing, zone map, valve type and minimum times | none | medium |

**Dependencies.** 2 before 3, 5, 7 (edge part). 3 with 2 if the owner agrees (below). 6 needs 2
for the gap profile but its kernel parts are independent. 8 is independent of the stack; 7 needs
8 only for hot-edge rows. 1 is independent and is the first thing Phase 4 will ask for.

**Recommended order:** 1, 2 + 3 + 4 together, 6, 5, 7, 8.

**Open decisions for the owner.**

1. *How simple a stack to start with.* Recommended: the symmetric slit beam of 1.1, one new
   module, about 250 lines by the prototype. The alternative (beam elements on Winkler
   foundations) is no smaller and loses the edge.
2. *Closed gap before, with or after the stack.* Recommended: with it. In the prototype the kiss is
   one more contact set in the same matrix (about 40 lines), and without it the stack is wrong
   below about 100 um on a flat-ground mill.
3. *Which tension feedback the stack uses.* Published models use the pointwise form; the
   repository's kernel says a tenth of it at foil gauge. Bending authority differs ten times
   between them (1.2). Options: run both and print both (as the shape chain does now), or adopt the
   pointwise form for low-order shape on the strength of finding 2 and keep the spread for narrow
   bands only. This is a judgement the literature does not make.
4. *What is held when an actuator moves*: screw load, screw position, or centre gauge. It changes
   every sensitivity (1.2 tables). The plant's mode per pass decides.
5. *Re-solve the bite with the strip's own share of the load, or keep linear sensitivities.* The
   first couples `roll_stack` to the foil bites in a loop; the second is what the prototype does.
6. *Flattening constants*: which of the published forms (1.1) is the reference; the benchmarks will
   not decide between them.
7. *Whether the local-stripe question stays in 3a at all* (Part 0): the stack does not settle it.
8. *Whether B7 and B5 rules join 3a* for the sake of recipes.

**What to ask the plant for, in plain words.**

- The roll drawings: diameters when new and at scrap size, barrel lengths, the distance between
  the backup-roll bearings, where the bending cylinders push, the neck sizes.
- How the rolls are ground: how much camber, on which rolls, what curve.
- For a few typical passes: the load on the screws, the bending force and its direction, the tilt,
  speed, tensions, gauges in and out, strip width.
- Whether the work rolls touch outside the strip in the thin passes, and how the operators know.
  What happens to the gauge when they add load in those passes.
- What the bender does to the shapemeter picture: a step of known size and the picture before and
  after. The same for one spray zone closed for a known time.
- The spray bar drawing: how many rows per roll, which rows follow the flatness control, which
  stay on, whether there is a separate lubrication row, what the valves are and how short a pulse
  the control allows. Whether there are hot-edge sprays or heaters and where they sit.
- The mill's limits from its data sheet: highest load, motor power and speed, the lowest and
  highest tension each reel can hold, biggest coil.
- A thickness scan across the strip near the edges, and the shape of the incoming coil.
- A roll temperature scan right after a roll change, continued past the strip edge to the barrel
  end.
- How often the strip breaks and where across the width.

---

## Part 4. Not found or not verified; contradictions with the repository

**Could not open or verify.**

- The originals behind the method: Shohet and Townsend 1968, Edwards and Spooner 1973, Nakajima
  and Matsumoto, Matsumoto et al. (P3-OGA91 refs 7-8, the lateral flow and tension feedback
  model), Shimotsuchibashi's four-high kiss model (P3-OGA91 ref. 5), P3-MAS83 refs 4 and 11 (the
  model behind the foil case). All cited from the papers that use them.
- P3-JIA11: the operators of eq. 4, 5, 7, 12, 15, 16 were lost in text extraction; eq. 4, 16, 17
  were restored by derivation and by comparison with P3-IHI09; eq. 12 and 15 were not used. Its
  section 4.2 onward was read through a search reader only.
- P3-IHI09 Tables 1-2 came through garbled; the roll sizes are clear, the assignment of thickness,
  tension and bender ranges to companies A and B is not.
- Numbers of Wang et al. 2014 (self-correction coefficient), Wang, Zhang and Ai 2023 (edge thermal
  spraying), the IEEE paper "Mathematical models and flatness control of an aluminum foil rolling
  mill" (title only), Kono and Misaka 1981 beyond the English synopsis, the Abdelkhalek thesis
  beyond its abstract.
- Johnson's formula for the compression of a cylinder is `[from memory]`.
- `www.mdpi.com`, `patents.justia.com` and `ieeexplore.ieee.org` could not be reached by the fetch
  tool in this session; the first two were read through the search reader, the third not at all.
- Not found at all: a measured kiss force or kiss stiffness on an aluminium foil mill; a computed
  or measured transfer of a narrow roll stripe at foil gauge; bender influence functions for a
  foil mill; a minimum flow or minimum valve time in a foil-mill flatness controller; power or
  temperature of hot-edge sprays or inductors; a foil-mill statement that a lubrication row stays
  on, with numbers; minimum reel tensions of modern foil mills.

**Prototype limits.** Symmetric mill and symmetric loads; top and bottom alike; linear strip law
except in the abandoned Stone attempt; no lateral flow; half-space kernel without barrel-end
correction; the bender reacted through the roll contact; bearing and bending centres of the demo
mill assumed (2.2 m and 2.0 m); the demo's bite numbers come from the experimental mattress model
(L-BITE-02). Nothing compared with a mill.

**Statements in the repository that this reading contradicts or qualifies** (nothing was edited).

1. `docs/limitations.md` L-SHAPE-02: "The exit-tension feedback that dominates every thin-gauge
   result is not supported or contradicted by the literature"; L-SHAPE-19: "The literature neither
   supports nor contradicts the feedback"; `docs/band-diagnosis.md` 7.14: "the literature neither
   supports nor contradicts it (gap study X17)". **Contradicted in part.** The pointwise form is
   printed and used in P3-IHI09 eq. 17, P3-OGA91 eq. 19 (on entry and exit) and in P3-MAS83's flow
   chart; steel research (P3-WAN14 AB) quantifies it as a "self-correction effect of front
   tension". What remains unsupported is its size for a narrow band at foil gauge, and P3-ZHA23
   names the assumption (bite-exit stress equals far-field stress) that the kernel questions.
2. `docs/band-diagnosis.md` 7.14: "No wavenumber remains ... for bands the kernel is a factor on
   the feedback". **Qualified.** True for the elastic spans; the published lateral-flow relation
   (P3-OGA91 eq. 18) is a wavelength filter in the bite: 0.58 at 50 mm for the demo pass
   `[derived, computed]`.
3. `docs/simulation-coverage-gaps.md` row G2: "the bender acts on the barrel ends and hardly on
   the strip", and `docs/band-diagnosis.md` 3.2: "In closed gap more screw-down only bends the
   rolls and changes flatness". **Qualified.** In the prototype 71 % of a load step still reaches
   the strip at a 14 % kiss share, positive bending keeps its authority, and only negative bending
   is shunted `[computed]`; P3-MAS83 Fig. 18 shows the load still moving the thickness at closed
   gap. The trade statements describe the limit of a long, hard kiss.
4. `docs/limitations.md` L-BITE-15 and gap row G2: "22 % in one computed case". **Qualified.** That
   figure is at the largest decrease bending of the range (-40 tf); the source gives no share at
   zero bending [P3-MAS83 FT].
5. `gap-shape-stack-winding.md` 2.1: "a computed aluminium foil case (30 um x 1100 mm, 300 tf, 50 %
   reduction ...)". **Clarified.** 30 um is the entry gauge; the figure caption reads "15 um
   thickness" [P3-MAS83 FT Fig. 17].
6. `gap-bite-tribology.md` row V11: "work rolls 63 mm, backup 228 mm, barrel 254 mm".
   **Discrepancy.** The simulation conditions of the chapter print "Work roll barrel: 249 mm" and
   "Backup roll barrel: 249 mm" [P3-JIA11 FT section 3]; 254 mm was not seen in the part read here.
7. `physicroll/foil_gauge.py` default `kiss_stiffness_n_m=0.0` (L-DYN-09: "zero when not given").
   **Qualified.** For the demo mill with flat rolls the prototype gives 4.1-4.3e10 N/m, about half
   the strip's own stiffness and seven times the housing's `[computed]`; zero is right only when
   the camber keeps the gap open.
8. `docs/band-diagnosis.md` 3.2 gives the onset of closed-gap rolling as a gauge range from three
   trade sources. **Qualified.** The onset moves from about 100 um to under 30 um with 38 um of
   radius camber on the same mill `[computed]`; a gauge threshold (the `foil_regime` block's
   100 um) cannot stand in for it.
9. The brief's working assumption that many foil mills have short, stiff barrels (not a repository
   statement): not supported, section 1.1.

---

## 5. Sources

| id | reference | URL or DOI | read |
|---|---|---|---|
| P3-JIA11 | Jiang Z.Y. (2011) "Mechanics of cold rolling of thin strip", in Numerical Analysis - Theory and Application, InTech, pp. 439-462 (= BT-S24) | https://cdn.intechopen.com/pdfs/19449/InTech-Mechanics_of_cold_rolling_of_thin_strip.pdf | FT for sections 1-3 and Table 2 (PDF text; equation operators partly lost); EX for 4.2-5 |
| P3-OGA91 | Ogawa S., Hamauzu S., Matsumoto H., Kawanami T. (1991) "Prediction of flatness of fine gauge strip rolled by 12-high cluster mill", ISIJ Int. 31(6):599-606 (= BT-S26) | https://doi.org/10.2355/isijinternational.31.599 | FT for pp. 600-603 and 605 (page images); EX for the rest |
| P3-MAS83 | Masui T., Yamada J., Nagai T., Nishino T. (1983) "Strip shape and crown [profile] control with a new variable crown roll" (title words scrambled in the extraction; exact wording not verified), Trans. ISIJ 23:846-853 (= SS-S26) | https://doi.org/10.2355/isijinternational1966.23.846 | FT for pp. 849 and 852 (page images); EX for the rest |
| P3-IHI09 | Tazoe N., Kakoi K., Ishii H., Matsuzawa T., Ishizuka H. (2009) "Development of cluster mill simulator for thin strip and foil rolling (I) - outline of simulator", IHI Engineering Review 42(1) | https://www.ihi.co.jp/en/technology/techinfo/contents_no/__icsFiles/afieldfile/2023/06/18/978de805a935824a430d5682daca6a9a.pdf | FT (vendor journal; tables garbled) |
| P3-ZHA23 | Zhang K., Wang D., Xu Y., Liu H. (2023) "Tensile stress evolution outside deformation zone of cold rolled strip", Appl. Sci. 13:6781 (= SS-S22) | https://www.mdpi.com/2076-3417/13/11/6781 | EX (sections 1-5.2 through a reader; equations garbled) |
| P3-KON81 | Kono T., Misaka Y. (1981) "A mathematical model on strip profile and shape in cold tandem rolling", Tetsu-to-Hagane 67(15):2542 | https://www.jstage.jst.go.jp/article/tetsutohagane1955/67/15/67_15_2542/_pdf | AB (English synopsis; body in Japanese, not extracted) |
| P3-WAN14 | Wang X., Yang Q., Jiang Z., Xu J. (2014) "Research on the improvement effect of high tension on flatness deviation in cold strip rolling", steel research int. 85(11):1560-1570 | https://doi.org/10.1002/srin.201400048 | AB |
| P3-KIM10 | Kim Y.K., Kwak W.J., Shin T.J., Hwang S.M. (2010) "A new model for the prediction of roll force and tension profiles in flat rolling", ISIJ Int. 50:1644 | https://doi.org/10.2355/isijinternational.50.1644 | EX |
| P3-GUO97 | Guo R.-M. (1997) "Prediction of strip profile in rolling process using influence coefficients and Boussinesq's equations", J. Manuf. Sci. Eng. 119 | https://doi.org/10.1115/1.2831098 | AB |
| P3-LIU05 | Liu Y., Lee W. (2005) "Mathematical model for the thin strip cold rolling and temper rolling process with the influence function method", ISIJ Int. 45:1173 | https://doi.org/10.2355/isijinternational.45.1173 | AB |
| P3-LEE14 | Lee S.-H., Lee K.-H., Ko D.-C., Lee S.-B., Kim B.-M. (2014) "Development of three-dimensional strip profile model for thin-foil cold rolling", Adv. Mech. Eng., art. 312382 (= SS-S24; authors now captured) | https://doi.org/10.1155/2014/312382 | EX |
| P3-WEI23 | Wei Z., Wang G., Sun J., Peng W., Zhang D. (2023) "Development of cold-rolling edge-drop control technology for electrical steel: a review", steel research int. | https://doi.org/10.1002/srin.202200919 | EX |
| P3-LI18 | Li H., Zhao Z., Dong D., Han G., Zhang J., Liu H., You X. (2018) "Edge-drop control behavior for silicon strip cold rolling with a Sendzimir mill", Metals 8:783 | https://doi.org/10.3390/met8100783 (DOI `[from memory]`; read at mdpi-res.com) | AB |
| P3-ABD08 | Abdelkhalek S., Montmitonnet P., Legrand N., Buessler P. (2008) "Manifested flatness predictions in thin strip cold rolling", ESAFORM | https://minesparis-psl.hal.science/hal-00510326/document | EX |
| P3-US0488 | US 2004/0088840 A1, "Aluminium foil rolling method" (applicant not captured) | https://patents.justia.com/patent/20040088840 | EX (background) |
| P3-EP237 | EP 2376241 A1, "Rolling mill temperature control" (= SN23) | https://patents.google.com/patent/EP2376241A1 | EX (background) |
| P3-EP199 | EP 1991375 A1, "Application of induction heating to control sheet flatness in cold rolling mills" | https://patents.google.com/patent/EP1991375A1 | EX |
| P3-PRI | Primetals Technologies, "Hot edge induction heating for aluminum cold rolling mills"; news item on Hulamin (10 Jan 2024) (= SS-S36) | https://www.primetals.com/en/portfolio/solutions/cold-rolling/non-ferrous/aluminum/hot-edge-induction-heating/ | VP |
| P3-ABB | ABB, flatness control brochure 3BSE025058R0401 rev E | https://library.e.abb.com/public/b99f174a13f54d81b3a91101325c2e6a/3BSE025058R0401_E001.pdf | VP (extract) |
| P3-LEC | Lechler, SELECTOSPRAY brochure (EN and US editions) (= SN6) | https://www.lechler.com/fileadmin/media/kataloge/pdfs/metallurgy/EN/lechler_brochure_selectospray_en.pdf | VP (extract) |
| P3-WEN | Wenig H. (Lechler), "General aspects of roll cooling for hot and cold rolling mills" (= SN2) | https://www.lechler.com/fileadmin/media/fachberichte/metallurgy/lechler_fachbericht_walzenkuehlung_general-aspects-of-roll-cooling-for-hot-and-cold-rolling-mills_hwenig_en.pdf | EX |
| P3-TUC | Tucker D. (Lechler), "Flatness and profile - the problems that can exist in the design of the spray actuators" (2006) (= SN1) | https://www.lechler.com/fileadmin/media/fachberichte/metallurgy/lechler_fachbericht_walzenkuehlung_01-2006_flatness-and-profile-the-problems-that-can-exist-in-the-design-of-the-spray-actuators_dtucker_en.pdf | EX |
| P3-LLO | Lloyd D. (Lechler), "Fundamentals of roll cooling and control of flatness at primary cold reduction" (2010) (= SN3) | https://www.lechler.com/fileadmin/media/fachberichte/metallurgy/lechler_fachbericht_walzenkuehlung_09-2010_fundamentals-of-roll-cooling-and-control-of-flatness-at-primary-cold-reduction_dlloyd_en.pdf | EX |
| P3-HOB | Hobbis A. (Novelis), "Roll cooling in Novelis aluminum hot and cold rolling mills", STLE 2017 (= SN13) | https://www.stle.org/images/pdf/STLE_ORG/AM2017%20Presentations/Nonferrous%20Metals/STLE2017_Nonferrous%20Metals%20II_Session%206L_A.%20Hobbis_Roll%20Cooling%20in%20Novelis%20Aluminum%20Hot%20and%20Cold%20Rolling%20Mills.pdf | EX |
| P3-TEL | TelePro Inc., "Rolling mill automatic flatness control (AFC)" | https://www.tpri.com/projects/rolling-mill-automatic-flatness-control-afc-2/ | VP |
| P3-WANG23 | Wang X., Zhang W., Ai Y. (2023) "Influence of edge thermal spraying on the temperature field and thermal crown of work roll during cold rolling of aluminum alloy strip", Int. J. Adv. Manuf. Technol. (= SS-S73) | https://doi.org/10.1007/s00170-023-11830-2 | title and reference list only |
| P3-M1 | Sales listing, second-hand four-high foil mill (built 1966, revamped 1990) (related to SN22) | https://www.alcirclebiz.com/alcircle-pte-products/15875/second-hand-aluminium-foil-rolling-mill | VP |
| P3-M2 | Dalian Highland Metals, "1450 4-H non-reversing aluminum foil mill" | https://www.dhm-aluminum.com/aluminum-foil-semi-finishing-mill1 | VP |
| P3-M3 | Dalian Highland Metals, second-hand foil roughing mill | https://www.dhm-aluminum.com/aluminum-foil-semi-finishing-mill/secondhand-aluminum-foil-rolling-mill.html | VP |
| P3-M4 | Sales listing, foil rolling mill model SA008 | https://www.machineto.com/aluminum-foil-rolling-mill-machine-10169252 | VP |
| P3-M5 | Sales listing, 1100 mm four-high aluminium foil mill | https://www.usedequip.com/listings/3684 | VP |
| P3-M6 | Hengzhong Heavy Industry, aluminium foil rolling mill models | https://www.hengzhongheavy.com/products_details_1/Aluminum_foil_rolling_mill.html | VP |
| P3-M7 | VIG, rolling mills page (foil mills) | https://vigaluminyumsistemleri.com/en/urunler/detay/rolling-mills | VP |
| P3-M8 | International Aluminium Journal (8 Nov 2024), "The all-under-one-roof plant manufacturer, Part II" (battery foil finishing mill) | https://aluminium-journal.com/the-all-under-one-roof-plant-manufacturer-part-ii | VP |

Seen as search results only and not used for any number: Hwang and Kan (2011) AIP Conf. Proc.
1315:587 (roll shape design for foil on a four-high mill, AB); Bai et al. (2011) Engineering 3,
doi:10.4236/eng.2011.37088 (roller-end forced contact on a UCM temper mill, EX); a doctoral
abstract on foil flatness control (globethesis, AB); Wang, Liu and Liu (2017) Chin. J. Mech. Eng.
review of shape control (EX: "industrial data ... showed that the strip tension feedback mechanism
exerts a significant effect on strip shape"); the Abdelkhalek thesis (pastel-00560048, AB).

## 6. Prototype index

| script | what it computes | section |
|---|---|---|
| `prototypes/stack4h.py` | the solver: symmetric four-high slit-beam stack with kiss, linearised strip with tension feedback | 1.1, 1.2 |
| `prototypes/check_kernel.py` | closed-form kernel against brute-force integration, two-dimensional limit, magnitudes | 1.1 |
| `prototypes/demo_foil.py` | demo mill: flat rolls with and without the kiss model, camber for a flat strip, bending sweep at fixed screw load | 1.2 |
| `prototypes/kiss_onset.py` | kiss against gauge, camber and width; small derived numbers (fin length, tensions, lateral-flow filter) | 1.2, 1.3, 1.4, 1.6 |
| `prototypes/kiss_gauge_edge.py` | load steps with an active kiss, bending at fixed strip-side load, edge drop | 1.2, 1.4 |
| `prototypes/bump_transfer.py`, `bump_transfer_profile.py` | transfer of a 50 mm roll bump: half-space only, full stack, kiss; total and profile part | 1.2 |
| `prototypes/bench_jiang.py` | P3-JIA11 Table 2 with a calibrated linear strip law | 1.7 |
| `prototypes/bench_masui.py` | P3-MAS83 foil case with assumed strip and cambers | 1.7 |

Run from `prototypes/` with `python3 <script>`; run times 1 s to 6 min.
