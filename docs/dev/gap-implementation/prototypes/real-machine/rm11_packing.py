"""SPEC30 item 11 prototype: a coil that is not solid metal. Read-only; no engine run.

Packing factor phi = metal volume / coil volume. From a lap gap g at gauge h: phi = h / (h + g)
(the coil temperature section already uses this ratio for the coil's heat capacity,
``band_width.coil_temperature_section``). From a weighed coil: phi = m / (rho pi (R^2 - r^2) b).
With phi the entry strip on the spool is phi pi (R^2 - r^2) / H; a solid coil of the same strip
length has the radius R' = sqrt(r^2 + phi (R^2 - r^2)), so the timeline of
``coil_course.timeline`` with R' gives the lengths and times exactly; the reel's coil inertia is
phi times the solid value at the same radius; the exit coil mass of the mill-limit check is phi
times the solid value.

Printed: phi for the gaps of the worked example and the tool's own entrained-air upper bound at
winding (``wound_roll.entrained_air_film_m``, an UPPER BOUND before the laps press the air out);
the F2 coil of the along-coil example: strip length, run time and mass with each phi.
"""
import copy
import math

from rm_common import stored, get, F2

from physicroll import coil_course as cc, wound_roll as wr

RHO = 2700.0


def main():
    r = stored('along-coil-demo')
    inp = r['inputs']
    ac = inp['setup_check']['along_coil']
    p = inp['pass']
    tl0 = get(r, 'setup_check', 'along_coil', 'passes', F2, 'timeline')
    print('=== Item 11: packing of the coil [computed]')
    gaps = (0.25e-6, 0.5e-6, 1.0e-6)
    for h in (30e-6, 18e-6, 9e-6, 6e-6):
        print(f'  gauge {h * 1e6:g} um: phi ' + ', '.join(
            f'{h / (h + g):.4f} at a lap gap of {g * 1e6:g} um' for g in gaps))
    u = p['exit_speed_m_s']
    t_w = p['exit_tension_pa'] * p['exit_thickness_m']
    for R in (0.15, 0.5):
        f = wr.entrained_air_film_m(R, 2 * u, t_w)
        print(f'  entrained air film at winding, F2 ({u} m/s, {t_w:.0f} N/m), radius {R} m: '
              f'{f * 1e6:.3g} um (the tool\'s upper bound before the laps press it out; phi '
              f'{p["exit_thickness_m"] / (p["exit_thickness_m"] + f):.3f} if all of it stayed)')
    R_u, r_u = ac['entry_coil_radius_m'], ac['entry_core_radius_m']
    H, h = p['entry_thickness_m'], p['exit_thickness_m']
    vals = {k: ac[k] for k in ('thread_speed_m_s', 'thread_length_m', 'tension_on_time_s',
                               'tail_speed_m_s', 'tail_length_m', 'heel_wraps')}
    vals['ramp_up'] = ('rate', ac['ramp_up_m_s2'])
    vals['ramp_down'] = ('rate', ac['ramp_down_m_s2'])
    row = {'label': F2, 'src': p, 'run_speed_m_s': p['exit_speed_m_s'], 'is_case_pass': True}
    solid_mass = RHO * math.pi * (R_u ** 2 - r_u ** 2) * p['width_m']
    print(f'  F2 entry coil {R_u} m on a {r_u} m core, {p["width_m"]} m wide: solid mass '
          f'{solid_mass:.1f} kg (rho {RHO:g} kg/m3, the tool\'s value from memory)')
    base = None
    for phi, words in ((1.0, 'solid (today)'),
                       (h / (h + 0.5e-6), 'lap gap 0.5 um at the exit gauge (the example\'s coil '
                                          'cooling gap)'),
                       (H / (H + 0.5e-6), 'lap gap 0.5 um at the entry gauge (the coil being '
                                          'unwound)'),
                       (0.98, 'a weighed coil 2 % lighter than solid [assumed]')):
        Rp = math.sqrt(r_u ** 2 + phi * (R_u ** 2 - r_u ** 2))
        coil = {'entry_coil_radius_m': Rp, 'entry_core_radius_m': r_u,
                'exit_core_radius_m': ac['exit_core_radius_m']}
        t = cc.timeline(row, vals, coil)
        run = next(x for x in t['phases'] if x['phase'] == 'steady')
        if base is None:
            base = t
            check = abs(t['total_time_s'] - tl0['total_time_s'])
        print(f'  phi {phi:.4f} ({words}): entry strip {t["coil"]["entry_length_m"]:.0f} m, exit '
              f'strip {t["coil"]["exit_length_m"]:.0f} m ({(t["coil"]["exit_length_m"] / base["coil"]["exit_length_m"] - 1) * 100:+.2f} %), '
              f'coil time {t["total_time_s"]:.0f} s ({(t["total_time_s"] / base["total_time_s"] - 1) * 100:+.2f} %), '
              f'run {run["duration_s"]:.0f} s; coil mass {phi * solid_mass:.1f} kg')
    print(f'  check: the solid timeline here equals the committed one to {check:.3g} s')


if __name__ == '__main__':
    main()
