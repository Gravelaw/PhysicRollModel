"""SPEC30 item 1 prototype: the coil enters each pass at the temperature the tool's own coil
cooling gives after a wait, not at one entered value. Read-only; no engine run.

Inputs: the committed along-coil worked example (route S1 to F2, full profile): its per-pass
strip temperature rise (``process.heating``, every row entered at 313.15 K) and its coil and
coil-cooling inputs (``width_model.coil``, ``width_model.coil_thermal``). For each pass the coil
wound at its exit is cooled with ``wound_roll.coil_cooling`` exactly as
``band_width.coil_temperature_section`` forms it (the lap gap and its medium, the pass's own
exit gauge, the coil radii of the case, the pass width), and the next pass of the route enters at
the coil MEAN after the wait (the hottest point and the outer surface beside it). The pass then
leaves at its entry temperature plus its own rise: exact when the strip heat share is entered
(the audit's run R2: +20 K in, +20 K out, nothing else moved).

Printed: the chain for uniform waits, the audit's R0e case redone with the F1 coil's own gauge,
and the battery-foil limits (entering the final pass 75 C [PT-T1 EX], leaving it 80 C [PT-T1,
PT-T2], elongation decay above 90 C), and the wait needed before F2 to enter at 75 C.
"""
import math

from rm_common import stored, get, F2

from physicroll import wound_roll as wr, bite_tribology as bt

LIMIT_IN_K, LIMIT_OUT_K, LIMIT_90_K = 348.15, 353.15, 363.15
HOURS = (0.0, 0.5, 1.0, 2.0, 4.0, 10.0, 24.0)


def cooling_fractions(inp, h, times_s):
    """theta (0 at ambient, 1 at winding) of the coil wound at gauge ``h``: mean, hottest and
    outer surface mid width after each time (the code of coil_temperature_section)."""
    w = inp['width_model']
    ct, coil = w['coil_thermal'], w['coil']
    gap = ct['interlayer_gap_m']
    k_g = bt.DEFAULT_OIL_CONDUCTIVITY_W_MK if ct['gap_medium'] == 'oil' else wr.AIR_CONDUCTIVITY_W_MK
    lub = (inp.get('tribology') or {}).get('lubricant') or {}
    if ct['gap_medium'] == 'oil' and lub.get('conductivity_w_mk') is not None:
        k_g = lub['conductivity_w_mk']
    ks = ct['strip_conductivity_w_mk']
    kr = wr.radial_conductivity_w_mk(h, gap, ks, k_g)
    kz = wr.axial_conductivity_w_mk(h, gap, ks)
    rc = bt.ALUMINIUM_VOLUMETRIC_HEAT_CAPACITY_J_M3K * h / (h + gap)
    ts = sorted({t for t in times_s if t > 0})
    out = {0.0: {'mean': 1.0, 'hottest': 1.0, 'outer': 1.0}}
    if ts:
        cool = wr.coil_cooling(inner_radius_m=coil['inner_radius_m'],
                               outer_radius_m=coil['outer_radius_m'], width_m=inp['pass']['width_m'],
                               surface_htc_w_m2k=ct['surface_htc_w_m2k'], k_radial_w_mk=kr,
                               k_axial_w_mk=kz, rho_c_j_m3k=rc, hold_times_s=ts)
        for r in cool['rows']:
            out[r['time_s']] = {'mean': r['mean'], 'hottest': max(r['hottest'], r['coldest']),
                                'outer': r['outer_surface_mid_width']}
    return out, {'k_radial_w_mk': kr, 'k_axial_w_mk': kz, 'gap_m': gap}


def main():
    r = stored('along-coil-demo')
    inp = r['inputs']
    route = r['setup_check']['route']['labels'] if isinstance(get(r, 'setup_check', 'route'), dict) \
        and get(r, 'setup_check', 'route', 'labels') else inp['setup_check']['route_labels']
    sched = {x['label']: x for x in inp['schedule']}
    heat = {x['label']: x for x in r['process']['heating']['schedule']}
    t_entered = inp['tribology']['strip_entry_temperature_k']
    ta = inp['width_model']['coil_thermal']['ambient_temperature_k']
    print('=== Item 1: the coil enters each pass from the tool\'s own coil cooling [computed]')
    print(f'along-coil worked example (committed result, full profile); entered strip entry '
          f'{t_entered} K; surroundings {ta} K; coil {inp["width_model"]["coil"]["inner_radius_m"]}'
          f' to {inp["width_model"]["coil"]["outer_radius_m"]} m; lap gap '
          f'{inp["width_model"]["coil_thermal"]["interlayer_gap_m"] * 1e6} um of '
          f'{inp["width_model"]["coil_thermal"]["gap_medium"]}; surface coefficient '
          f'{inp["width_model"]["coil_thermal"]["surface_htc_w_m2k"]} W/m2K (all ASSUMED in the '
          'example)')
    rise = {}
    for lab in route:
        h = heat[lab]
        rise[lab] = h['exit_temperature_k'] - h['entry_temperature_k']
        print(f'  {lab.split()[0]}: {sched[lab]["entry_thickness_m"] * 1e6:.4g} -> '
              f'{sched[lab]["exit_thickness_m"] * 1e6:.4g} um, entered entry {h["entry_temperature_k"]:.2f} K, '
              f'exit {h["exit_temperature_k"]:.2f} K, rise {rise[lab]:.2f} K')
    times = [x * 3600 for x in HOURS]
    fr = {lab: cooling_fractions(inp, sched[lab]['exit_thickness_m'], times) for lab in route}
    print('\n--- cooling of the coil wound at each pass (fraction of the excess over the '
          'surroundings left; mean / hottest / outer surface mid width)')
    for lab in route:
        f, k = fr[lab]
        parts = '; '.join(f'{hh:g} h {f[hh * 3600]["mean"]:.3f}/{f[hh * 3600]["hottest"]:.3f}/'
                          f'{f[hh * 3600]["outer"]:.3f}' for hh in HOURS if hh > 0)
        print(f'  {lab.split()[0]} coil (gauge {sched[lab]["exit_thickness_m"] * 1e6:.3g} um, '
              f'k_r {k["k_radial_w_mk"]:.4g} W/mK): {parts}')
    print('\n--- the chain, the same wait before every pass after the first; each pass enters at '
          'the coil MEAN of the pass before, the hottest point beside')
    for hh in HOURS:
        t_in, t_hot = {}, {}
        prev = None
        for lab in route:
            if prev is None:
                t_in[lab] = t_hot[lab] = t_entered
            else:
                t_out_prev = t_in[prev] + rise[prev]
                t_in[lab] = ta + fr[prev][0][hh * 3600]['mean'] * (t_out_prev - ta)
                t_hot[lab] = ta + fr[prev][0][hh * 3600]['hottest'] * (t_out_prev - ta)
            prev = lab
        cells = '; '.join(f'{lab.split()[0]} in {t_in[lab]:.2f} (hottest {t_hot[lab]:.2f}) '
                          f'out {t_in[lab] + rise[lab]:.2f}' for lab in route)
        f2_in, f2_out = t_in[F2], t_in[F2] + rise[F2]
        verdict = (f'F2 entering {"above" if f2_in > LIMIT_IN_K else "within"} 348.15 K, leaving '
                   f'{"above" if f2_out > LIMIT_OUT_K else "within"} 353.15 K'
                   f'{", above 363.15 K" if f2_out > LIMIT_90_K else ""}')
        print(f'  wait {hh:g} h: {cells} K; {verdict}')
    print('\n--- R0e of the audit redone: F1 coil (its own 30 um gauge) waits, then F2 (entered '
          f'{t_entered} K)')
    f1 = next(x for x in route if x.startswith('F1'))
    t1 = t_entered + rise[f1]
    for hh in (1.0, 4.0, 24.0):
        th = fr[f1][0][hh * 3600]
        tin = ta + th['mean'] * (t1 - ta)
        print(f'  after {hh:g} h: F1 coil mean {tin:.2f} K ({th["mean"] * 100:.1f} % of the excess '
              f'left; hottest {ta + th["hottest"] * (t1 - ta):.2f} K); F2 enters {tin:.2f} K '
              f'({tin - t_entered:+.2f} K against the entered value) and leaves '
              f'{tin + rise[F2]:.2f} K')
    # the wait before F2 for the F1 coil to enter at 75 C (348.15 K), and to leave F2 at 80 C
    print('\n--- the wait before F2 (F1 left at its entered-entry exit temperature) for the coil '
          'mean to reach a value')
    fine = [600.0 * i for i in range(1, 6 * 48 + 1)]
    f, _ = cooling_fractions(inp, sched[f1]['exit_thickness_m'], fine)
    for target, words in ((LIMIT_OUT_K - rise[F2], 'F2 leaves at 353.15 K (80 C)'),
                          (t_entered, 'the coil is back at the entered 313.15 K')):
        th_t = (target - ta) / (t1 - ta)
        hit = next((t for t in fine if f[t]['mean'] <= th_t), None)
        print(f'  {words}: F1 coil mean {target:.2f} K, fraction {th_t:.3f}: '
              f'{"after " + format(hit / 3600, ".3g") + " h" if hit else "not within 48 h"}')


if __name__ == '__main__':
    main()
