"""Check numbers of docs/research/band-screening-2026-11/what-else-to-simulate.md.

Read-only: calls the repository's roll-gap models with the inputs printed below and does a few
lines of arithmetic. Run from the repository root:  python3.12 docs/dev/gap-implementation/
prototypes/what-else-research/we_checks.py   (with PYTHONPATH=. )
Nothing here is a prediction for a mill: roll radius, friction and flow stress are assumed
(the demo mill's values) wherever the cited source does not print them.
"""
import math
import time

from physicroll import foil_bite, halfspace_bite


def pack_as_one_strip():
    """A doubled pass taken as one strip of twice the gauge (symmetry: no shear on the mid-plane
    of a symmetric roll gap, so two equal sheets that do not slip act as one in a slab model)."""
    print('== 1. doubled pass as one strip of double gauge (mattress model, R = 0.135 m assumed)')
    # columns: name, entry gauge, exit gauge, entry (unwind) stress, exit (rewind) stress, published load
    # stresses inside the printed ranges of phase4-literature.md section 1.3 (entry 37-52, exit 34-39 MPa
    # for the doubled pass; entry 49-54, exit about 49 MPa for 29 -> 14 um); CN101: 40-50 MPa
    cases = (
        ('PK-S16 2x14 -> 2x6.5 um', 28e-6, 13e-6, 45e6, 37e6, 'about 4903 kN on 0.84-1.48 m: 3.3-5.8 kN/mm'),
        ('PQF-CN101 2x38 -> 2x20 um', 76e-6, 40e-6, 45e6, 45e6, '1471-1961 kN, width not printed'),
        ('PK-S16 29 -> 14 um single', 29e-6, 14e-6, 52e6, 50e6, 'about 4511 kN on 0.84-1.48 m: 3.0-5.4 kN/mm'),
    )
    for name, h0, h1, tb, tf, published in cases:
        for mu in (0.02, 0.03, 0.04):
            for y in (150e6, 175e6):
                t0 = time.time()
                try:
                    r = foil_bite.solve_mattress_bite(h0, h1, 1.0, 0.135, y, mu, tb, tf)
                    out = '%.2f kN/mm, slip %.1f %%' % (r['force_per_width_n_m'] / 1e6,
                                                         100 * r['forward_slip_fraction'])
                except ValueError as exc:
                    out = 'refused: ' + str(exc)[:70]
                print('  %-28s mu %.2f Y %3.0f MPa: %s  (%.2f s)  [published: %s]'
                      % (name, mu, y / 1e6, out, time.time() - t0, published))


def break_stress():
    """Critical gross stress of a foil with a through crack of length 2a, linear elastic,
    centre crack in a wide sheet: sigma_c = K_c / sqrt(pi a). K_c = 6.1 MPa m^0.5 is the value
    printed for annealed 6.4 um AA1200 foil; the source says the linear form fails below
    a = 10 mm, where the strength (60 MPa there) governs."""
    print('== 2. tension at which a crack of length 2a runs, K_c = 6.1 MPa m^0.5 (annealed 6.4 um)')
    for two_a_mm in (2, 5, 10, 20, 40):
        a = two_a_mm / 2e3
        print('  2a = %2d mm: %.0f MPa' % (two_a_mm, 6.1e6 / math.sqrt(math.pi * a) / 1e6))
    # the source's own table, read as half length a in a panel of width 2W = 95 mm:
    # measured peak stress 46.5 MPa at a = 2.5 mm and 17.0 MPa at a = 25 mm
    for a_mm, measured in ((2.5, 46.5), (25.0, 17.0)):
        a = a_mm / 1e3
        plain = 6.1e6 / math.sqrt(math.pi * a) / 1e6
        finite = plain / math.sqrt(1 / math.cos(math.pi * a / 0.095))
        print('  a = %4.1f mm: formula %.1f MPa, with finite width %.1f MPa, measured %.1f MPa'
              % (a_mm, plain, finite, measured))
    print('  crack length at which 35, 45, 59 MPa is critical (2a, mm):',
          ', '.join('%.0f' % (2e3 * (6.1e6 / s) ** 2 / math.pi) for s in (35e6, 45e6, 59e6)))


def energy():
    """Plastic work per tonne, sigma * ln(H/h) / rho, the lower bound of the main-drive energy."""
    print('== 3. plastic work per tonne, 260 -> 18 um')
    for y in (120e6, 150e6, 175e6):
        e = y * math.log(260 / 18) / 2700          # J/kg
        print('  mean flow stress %3.0f MPa: %.0f kJ/kg = %.0f kWh/t' % (y / 1e6, e / 1e3, e / 3600))
    print('  sector figure for aluminium cold rolling, all energy on site: 0.64 kWh/kg = 640 kWh/t')
    print('  share of the plastic work at 150 MPa: %.0f %%'
          % (100 * 150e6 * math.log(260 / 18) / 2700 / 3600 / 640))


def roughness_decay():
    """Printed fit for a steel temper-mill roll: Ra = Ra0 (1/3 + 2/3 exp(-0.00802 P L)),
    P in kN/mm, L in km."""
    print('== 4. printed roughness decay of a steel temper roll (not aluminium foil)')
    for p, l in ((1.0, 50), (1.0, 200), (3.0, 200)):
        print('  P %.1f kN/mm, L %3d km: Ra/Ra0 = %.2f'
              % (p, l, 1 / 3 + 2 / 3 * math.exp(-0.00802 * p * l)))


def output_rate():
    """Tonnes per hour of a pass at steady speed."""
    print('== 5. output of the last pass, 1.2 m wide')
    for h, v in ((18e-6, 10.0), (18e-6, 12.0), (12e-6, 10.0)):
        print('  %2.0f um at %4.1f m/s: %.2f t/h' % (h * 1e6, v, 2700 * 1.2 * h * v * 3.6))


if __name__ == '__main__':
    pack_as_one_strip()
    break_stress()
    energy()
    roughness_decay()
    output_rate()
