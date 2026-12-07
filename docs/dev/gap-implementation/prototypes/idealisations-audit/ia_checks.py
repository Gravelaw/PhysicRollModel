"""Check arithmetic for the note idealisations-against-real-mills.md (2026-12-07). Read-only.

Run from the repository root:
    PYTHONDONTWRITEBYTECODE=1 python3 docs/dev/gap-implementation/prototypes/idealisations-audit/ia_checks.py

No engine run and no import of the tool. Every number tagged [computed] in the note that does not
come from ``ia_runs.py`` is printed here. Values of the base run R0 of ``ia_runs.py`` (the
along-coil worked example, pass F2: 30 -> 18 um, 1.2 m wide, 10 m/s) are copied in as constants
and named so; values tagged [assumed] are picked to make an example and have no source.
"""
import math

# ----- from R0 of ia_runs.py (the tool's own numbers of the worked example)
H_EXIT = 18e-6                  # m
WIDTH = 1.2                     # m
ENTRY_TENSION_N = 1368.0        # 38 MPa x 30 um x 1.2 m
EXIT_TENSION_N = 907.2          # 42 MPa x 18 um x 1.2 m
E_ENTRY_TENSION = {'gap_open': 0.0428, 'rolls_touch': 0.0293}    # |(T/h) dh/dT|
E_EXIT_TENSION = {'gap_open': 0.1446, 'rolls_touch': 0.0990}
RAMP_M_S2 = 0.5                 # the worked example's ramp
REEL_INERTIA_ERROR_N = 1106.6   # rewind, speeding up, no inertia compensation (stored result)
E_AL = 70e9                     # Pa
RHO_AL = 2700.0                 # kg/m3
RHO_STEEL = 7850.0

print('=== 1. Rolls the strip has to turn: inertia in a ramp  [ID-SHE07 eq. 13; ID-LYN17 eq. 5]')
print('dT = (J / R^2) a; a thin shell has J/R^2 = its mass, a solid roll half its mass')
print(f'ramp {RAMP_M_S2} m/s2 (the worked example); set tensions {ENTRY_TENSION_N:.0f} N entry,'
      f' {EXIT_TENSION_N:.0f} N exit [R0]')


def shell_mass(d_out, wall, face, rho):
    ro, ri = d_out / 2, d_out / 2 - wall
    return math.pi * (ro ** 2 - ri ** 2) * face * rho


def shell_j_over_r2(d_out, wall, face, rho):
    ro, ri = d_out / 2, d_out / 2 - wall
    return 0.5 * shell_mass(d_out, wall, face, rho) * (ro ** 2 + ri ** 2) / ro ** 2


ROLLS = (
    ('steel shell, 250 mm, wall 10 mm, face 1.5 m [assumed]',
     shell_j_over_r2(0.25, 0.010, 1.5, RHO_STEEL)),
    ('aluminium shell, 250 mm, wall 8 mm, face 1.5 m [assumed]',
     shell_j_over_r2(0.25, 0.008, 1.5, RHO_AL)),
    ('solid steel roll, 200 mm, face 1.5 m [assumed: a solid flatness roll]',
     0.5 * math.pi * 0.1 ** 2 * 1.5 * RHO_STEEL),
)
for name, m_eff in ROLLS:
    dt = m_eff * RAMP_M_S2
    print(f'  {name}: J/R^2 = {m_eff:.1f} kg; dT = {dt:.1f} N = '
          f'{dt / EXIT_TENSION_N * 100:.1f} % of the exit tension, '
          f'{dt / ENTRY_TENSION_N * 100:.1f} % of the entry tension')
    print(f'      gauge through the exit-tension elasticity: '
          f'{dt / EXIT_TENSION_N * E_EXIT_TENSION["gap_open"] * 100:.2f} % (gap open), '
          f'{dt / EXIT_TENSION_N * E_EXIT_TENSION["rolls_touch"] * 100:.2f} % (rolls touch)')
print(f'  for scale: the coil\'s own inertia error of the rewind without compensation in the'
      f' stored result is {REEL_INERTIA_ERROR_N:.0f} N; the listing band the tool uses with'
      f' compensation is 3 % = {0.03 * EXIT_TENSION_N:.0f} N')

print('\n=== 2. Tension made from reel torque at foil tension  [ID-GIL VP; ID-ZHD11 AB]')
for r in (0.15, 0.30, 0.45):
    t = EXIT_TENSION_N * r
    print(f'  coil radius {r:.2f} m: tension torque at the reel shaft {t:.0f} N m; a loss torque'
          f' of 10 N m not compensated is {10 / t * 100:.1f} % of the tension')
for acc in (0.01, 0.02):
    print(f'  published accuracy of a foil-mill tension control after friction and inertia tests,'
          f' {acc * 100:.0f} %: gauge {acc * E_EXIT_TENSION["gap_open"] * 100:.2f} % (exit, gap'
          f' open), {acc * E_ENTRY_TENSION["gap_open"] * 100:.3f} % (entry, gap open)')

print('\n=== 3. Rolling oil on the strip under the thickness gauge  [ID-NIST FT tables]')
# mass attenuation coefficients, cm2/g: aluminium (Z = 13) and polyethylene (CH2), the stand-in
# for a hydrocarbon oil [assumed: an oil is close to CH2 in composition]
MU = {10: (26.23, 2.088), 15: (7.955, 0.7452), 20: (3.441, 0.4315)}
RHO_OIL = 800.0     # kg/m3 [assumed: a kerosene-type rolling oil]
print('  aluminium-equivalent thickness of 1 um of oil (both faces together):')
for kev, (mu_al, mu_oil) in MU.items():
    eq = mu_oil * RHO_OIL / (mu_al * RHO_AL)
    print(f'    X-ray at {kev} keV: {eq:.4f} um of aluminium = '
          + ', '.join(f'{eq / g * 100:.2f} % at {g:g} um' for g in (18, 9, 6)))
eq = RHO_OIL / RHO_AL
print(f'    a gauge that reads mass per area (isotope, weighing): {eq:.3f} um of aluminium = '
      + ', '.join(f'{eq / g * 100:.1f} % at {g:g} um' for g in (18, 9, 6)))
print('  alloy: 0.1 % of zinc or copper changes an X-ray reading by 1 % [ID-ABB14 EX];'
      ' air temperature in the gap +30 K: about 0.15 % [ID-ZIP10 EX]')

print('\n=== 4. Force on one zone of a flatness roll at foil tension  [ID-IHIS EX eq. 2, 4]')
print('  F = 2 sigma w h sin(wrap/2); per I-unit dF = 2 x 1e-5 E w h sin(wrap/2)')
for h in (18e-6, 9e-6, 6e-6):
    for w in (0.052, 0.026):
        for wrap in (10.0, 20.0):
            s = math.sin(math.radians(wrap) / 2)
            f = 2 * 42e6 * w * h * s
            df = 2 * 1e-5 * E_AL * w * h * s
            print(f'    {h * 1e6:g} um, zone {w * 1e3:g} mm, wrap {wrap:g} deg, 42 MPa: '
                  f'F = {f:.2f} N; 1 I-unit = {df:.3f} N')
print('  published: 0.02 to 0.03 N dynamically measurable per zone, range from 3 N, wrap at least'
      ' 10 degrees (a low-force roll) [ID-ABBR VP]; "smaller than 0.1 N" (air-bearing rotors)'
      ' [ID-IHIS EX]')

print('\n=== 5. Coil length when the laps do not touch  [computed from the worked example]')
print('  the coil timeline takes L = pi (R^2 - r^2) / H; with a gap g between laps the coil holds'
      ' L H / (H + g)')
for h_um, g_um in ((30, 0.5), (18, 0.5), (6, 0.5), (18, 1.0)):
    pack = h_um / (h_um + g_um)
    print(f'    gauge {h_um} um, gap {g_um} um: packing {pack:.4f}; length and run time '
          f'{(pack - 1) * 100:+.1f} %')
print('  0.5 um is the oil gap of the worked example\'s own coil temperature input [assumed there]')

print('\n=== 6. Top and bottom rolls that differ')
d_w, d_pair = 0.27, 50e-6
print(f'  work-roll pair, diameters {d_pair * 1e6:.0f} um apart [RG5 EX] on {d_w * 1e3:.0f} mm:'
      f' surface speeds {d_pair / d_w * 1e2:.4f} % apart on one pinion stand; mark spacing'
      f' {d_pair / d_w * 100:.4f} % apart (the rule\'s tolerance is 3 %)')
dT = 2.0
print(f'  work rolls {dT:g} K apart in mean temperature: diameters '
      f'{1.17e-5 * d_w * dT * 1e6:.1f} um apart')
for d1, d2 in ((0.75, 0.72), (0.75, 0.7275), (0.75, 0.74)):
    print(f'  backup rolls {d1 * 1e3:g} and {d2 * 1e3:g} mm: mark spacings '
          f'{(d1 / d2 - 1) * 100:.2f} % apart (tolerance 3 %)')

print('\n=== 7. A spray header fed from one end  [ID-BJ VP worked example; nozzle law Q ~ sqrt(p)]')
for loss in (0.03, 0.10, 0.20, 0.36):
    print(f'  pressure at the far nozzle {loss * 100:.0f} % lower: flow '
          f'{(math.sqrt(1 - loss) - 1) * 100:+.1f} %')
print('  new nozzles: flow within 5 % of nominal; replaced at +10 % [ID-TJ VP; ID-LEA VP]')

print('\n=== 8. Mill modulus against strip width  [ID-COO83 EX: 15 to 25 % from widest to'
      ' narrowest]')
M, Q, K = 2.308e9, 3.01e11, 1.397e11
for f in (0.85, 0.75, 0.70):
    a0, a1 = M / (M + Q), f * M / (f * M + Q)
    print(f'  modulus x {f}: gauge per unit of screw move {a0:.5f} -> {a1:.5f} '
          f'({(a1 / a0 - 1) * 100:+.1f} %); 1/(M + Q) changes by '
          f'{((M + Q) / (f * M + Q) - 1) * 100:+.2f} %')
print('  the strip in the roll gap is about 130 times stiffer than the stand [R0]: the stand'
      ' modulus sets how far the screw must move, not how the gauge answers a disturbance')
