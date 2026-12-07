"""SPEC30 item 13 prototype: a coil that starts after a stop of N minutes, between the two ends
the tool has today (rolls cold, rolls at their steady run temperature). Read-only; the engine
change is prototyped by a patch applied inside the spawned run process only.

The patch (``coil_crown.transient_job``): with ``roll_start`` 'steady' the roll starts from its
steady state at run heat (as today), then runs one segment of the stop (no bite heat; the
coolant sprays on, every nozzle at 1, or off, every nozzle at 0 so only the header's background
coefficient cools the roll), then the coil's segments as today. Nothing else changes. The roll
model's sink is the coolant temperature in both cases (it has no separate air temperature).

Runs [by run, quick profile]: the along-coil example cut to F1 and F2 (as the audit), friction
held, stops of 5, 15, 60 and 240 minutes with the coolant off and 15 and 60 minutes with it on.
Printed: the crown and the bending for a flat strip (pointwise level) at the start of the coil
and their recovery, beside the audit's cold start (R0: 354.7 kN per chock at 0 um) and warm
start (R9: 303.2 kN per chock at 5.30 um).
"""
import argparse
import copy
import sys

from rm_common import ac_cut, run_cases, load, work_dir, get, F2

VARIANTS = {'off_5': (300.0, 'off'), 'off_15': (900.0, 'off'), 'off_60': (3600.0, 'off'),
            'off_240': (14400.0, 'off'), 'on_15': (900.0, 'on'), 'on_60': (3600.0, 'on')}


def _patch(stop_s, coolant):
    from physicroll import coil_crown as ccr, roll_thermal as rt

    def transient_job(args):
        case, segs, run_heat, roll_start, records, numerics = (
            args[k] for k in ('case', 'segments', 'run_heat', 'roll_start', 'records',
                              'numerics'))
        th, levels, steady = ccr.thermal(case, run_heat)
        dt = (numerics or {}).get('time_step_s') or th.numerics['time_step_s']
        # the stop: no bite heat, sprays on (levels 1) or off (levels 0)
        th.bite_heat, th.fraction = 0.0, run_heat[1]
        stop_levels = levels if coolant == 'on' else [0.0] * th.count
        stopped = rt.simulate(th.roll, th.header, [th.segment(stop_levels, stop_s)],
                              initial=steady, time_step_s=dt, record_times_s=[stop_s], **th.kw)
        pieces = []
        for duration, q, f in segs:
            th.bite_heat, th.fraction = q, f
            pieces.append(th.segment(levels, duration))
        th.bite_heat, th.fraction = run_heat
        total = sum(s.duration_s for s in pieces)
        sim = rt.simulate(th.roll, th.header, pieces, initial=stopped, time_step_s=dt,
                          record_times_s=[min(t, total) for t in records], **th.kw)
        return {'z_m': list(sim['z_m']), 'strip_centre_m': th.centre,
                'times_s': list(records),
                'crowns_m': [s['thermal_crown_m'] for s in sim['snapshots']],
                'growths_m': [s['radius_growth_m'] for s in sim['snapshots']],
                'steady_crown_m': steady['thermal_crown_m'],
                'steady_growth_m': steady['radius_growth_m'],
                'relative_energy_residual': sim['relative_energy_residual'],
                'time_step_s': dt, 'internal_time_step_cap_s':
                    sim['solver']['internal_time_step_cap_s'],
                'steps': sim['solver']['steps'],
                'stop_end_crown_m': stopped['snapshots'][-1]['thermal_crown_m']}
    ccr.transient_job = transient_job


for _k, (_s, _c) in VARIANTS.items():
    setattr(sys.modules[__name__], f'patch_{_k}', (lambda s, c: (lambda: _patch(s, c)))(_s, _c))


def case_steady():
    c = ac_cut()
    c['setup_check']['along_coil']['roll_start'] = 'steady'
    return c


def rows(r):
    cr = get(r, 'setup_check', 'along_coil', 'passes', F2, 'crown', 'by_end', 'friction_held') or {}
    return get(cr, 'levels', 'pointwise', 'rows') or []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=None)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    work = work_dir(a.work)
    jobs = [(f'ac_stop_{k}', case_steady(), 'setup', f'patch_{k}') for k in VARIANTS]
    times = {} if a.report else run_cases(jobs, work, patch_module='rm13_stop')
    print('=== Item 13 [by run, quick profile]: a coil after a stop; F2 of the along-coil '
          'example, friction held, pointwise level')
    print('  the two ends today (audit): cold start 354.7 kN per chock at a crown of 0 um; warm '
          'start 303.2 kN per chock at 5.304 um')
    for k, (s, c) in VARIANTS.items():
        r = load(work, f'ac_stop_{k}')
        rr = rows(r)
        if not rr:
            print(f'  {k}: no crown rows ({get(r, "setup_check", "along_coil", "passes", F2, "crown", "status")})')
            continue
        h = rr[0]
        low = min(rr, key=lambda x: x['crown_m'])
        hi = max(rr, key=lambda x: x['bending_for_flat_n_per_chock'] or 0)
        t100 = next((x['time_s'] for x in rr if x['crown_m'] >= 0.95 * 5.304e-6), None)
        print(f'  stop {s / 60:g} min, coolant {c}: head of the coil crown {h["crown_m"] * 1e6:.3f} um, '
              f'bending for flat {h["bending_for_flat_n_per_chock"] / 1e3:.1f} kN per chock; lowest crown '
              f'{low["crown_m"] * 1e6:.3f} um at {low["time_s"]:g} s; highest bending '
              f'{hi["bending_for_flat_n_per_chock"] / 1e3:.1f} kN; crown back to 95 % of steady at '
              f'{t100 if t100 is None else format(t100, ".0f") + " s"}'
              + (f' (run {times[f"ac_stop_{k}"]:.1f} s)' if times else ''))


if __name__ == '__main__':
    main()
