"""SPEC30 item 7 prototype: the rolls the strip turns between a reel and the roll gap.
Read-only; no engine run.

A roll turned by the strip takes a tension difference across its wrap [ID-SHE07 EX eq. 13;
ID-LYN17 EX eq. 5; drag: ID-DOB97 AB]:
    dT = (J / R^2) a + M_drag / R
J the roll's inertia about its axis, R its radius, a the strip acceleration there, M_drag the
bearing (and seal) drag torque. Exit side: the rewind reel pulls, so the strip at the roll gap
carries the reel's tension minus dT; entry side: the roll gap pulls, so the strip at the roll
gap carries the unwind's tension plus dT (h/H times the exit acceleration on the entry strip).
J / R^2 is the mass for a thin shell and half the mass for a solid roll; for a tube of wall t,
J = m (R^2 + (R - t)^2) / 2.

Numbers from the committed along-coil worked example (F2: set tensions 1368 N entry, 907 N exit;
ramps 0.5 m/s2 of the exit strip, 0.3 m/s2 of the entry strip) and the audit's three ASSUMED
rolls; the drag torques are ASSUMED. Printed beside: the coil's own inertia error the reel
budget already shows, the 3 % listing band, and the gauge each tension error leaves through the
example's gauge elasticities to the exit and entry tension.
"""
from rm_common import stored, get, F2

ROLLS = (('aluminium shell, 250 mm, wall 8 mm, face 1.5 m', 23.1),
         ('steel shell, 250 mm, wall 10 mm, face 1.5 m', 82.0),
         ('solid steel roll, 200 mm, face 1.5 m (a solid flatness roll)', 185.0))
DRAG_N_M = (0.1, 1.0)


def tube_j_over_r2(mass_kg, radius_m, wall_m):
    return mass_kg * (radius_m ** 2 + (radius_m - wall_m) ** 2) / 2 / radius_m ** 2


def main():
    r = stored('along-coil-demo')
    inp = r['inputs']
    p = inp['pass']
    b = p['width_m']
    F_e = p['entry_tension_pa'] * p['entry_thickness_m'] * b
    F_x = p['exit_tension_pa'] * p['exit_thickness_m'] * b
    a_x = inp['setup_check']['along_coil']['ramp_up_m_s2']
    a_e = a_x * p['exit_thickness_m'] / p['entry_thickness_m']
    g = next(x for x in r['setup_check']['gauge_tolerance']['passes'] if x['label'] == F2)
    el = g['elasticities']
    print('=== Item 7: rolls the strip turns [computed]; rolls and drag ASSUMED')
    print(f'F2 set tensions: entry {F_e:.1f} N, exit {F_x:.1f} N; ramp {a_x} m/s2 (exit strip), '
          f'{a_e:.3g} m/s2 (entry strip); gauge elasticity to the exit tension '
          f'{el["gap_open"]["exit_tension"]:.4g} (gap open), {el["rolls_touch"]["exit_tension"]:.4g} '
          f'(rolls touch); to the entry tension {el["gap_open"]["entry_tension"]:.4g}, '
          f'{el["rolls_touch"]["entry_tension"]:.4g}')
    print(f'  check of the tube formula: a steel tube 250 mm, wall 10 mm, 1.5 m, 7850 kg/m3: '
          f'mass {7850 * 3.141592653589793 * (0.125 ** 2 - 0.115 ** 2) * 1.5:.1f} kg, J/R^2 '
          f'{tube_j_over_r2(7850 * 3.141592653589793 * (0.125 ** 2 - 0.115 ** 2) * 1.5, 0.125, 0.01):.1f} kg')
    for words, jr in ROLLS:
        for side, F, a, e_open, e_touch in (
                ('exit', F_x, a_x, el['gap_open']['exit_tension'], el['rolls_touch']['exit_tension']),
                ('entry', F_e, a_e, el['gap_open']['entry_tension'], el['rolls_touch']['entry_tension'])):
            dT = jr * a
            print(f'  {words} on the {side} side: inertia term {dT:.1f} N = {dT / F * 100:.2f} % of '
                  f'the set tension; gauge {abs(e_open * dT / F) * 100:.3f} % (gap open), '
                  f'{abs(e_touch * dT / F) * 100:.3f} % (rolls touch) while the speed changes')
    R = 0.125
    for m in DRAG_N_M:
        for side, F, e in (('exit', F_x, el['gap_open']['exit_tension']),
                           ('entry', F_e, el['gap_open']['entry_tension'])):
            dT = m / R
            print(f'  drag torque {m} N m on a 250 mm roll, {side} side: {dT:.2f} N = '
                  f'{dT / F * 100:.2f} % of the set tension at every speed; gauge '
                  f'{abs(e * dT / F) * 100:.3f} % (gap open)')
    # the reel budget's own numbers of the coil for scale
    reels = get(r, 'setup_check', 'along_coil', 'passes', F2, 'reels', 'reels') or {}
    print('  for scale, the listing band with inertia compensation: 3 % = '
          f'{0.03 * F_x:.1f} N (exit), {0.03 * F_e:.1f} N (entry)')
    for side, reel in (('exit', 'rewind'), ('entry', 'unwind')):
        rl = reels.get(reel) or {}
        pts = [x for x in rl.get('points') or [] if x['phase'] == 'ramp_up']
        if pts:
            e0 = pts[0]['tension_error']['without_compensation']['tension_error_n']
            e1 = pts[-1]['tension_error']['without_compensation']['tension_error_n']
            print(f'  the coil\'s own inertia error of the {side} reel without compensation in the '
                  f'ramp up: {e0:.1f} N at the start, {e1:.1f} N at the end (stored result)')
        else:
            pw = rl.get('points_without_drive') or []
            print(f'  {side} reel: {rl.get("status")} (motor inertia not entered in the example); '
                  f'{len(pw)} points without the drive')


if __name__ == '__main__':
    main()
