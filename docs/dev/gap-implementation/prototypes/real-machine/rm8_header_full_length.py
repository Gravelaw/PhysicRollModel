"""SPEC30 item 8 prototype: a spray header fed from one end, and what the set-up table can read
of the full-length roll model. Read-only; engine runs on the quick profile, at most three at once.

Part A [computed]: the flow factor of each nozzle of a header fed from one end, from the
pressure fall along it. Pressure [derived in SPEC30 from Darcy-Weisbach with a flow that falls
linearly along a header of uniform take-off, momentum recovery left out]:
    p(xi) = p_feed - dp * (1 - (1 - xi)^3),  xi = distance from the fed end / fed-end-to-last-nozzle
flow per nozzle q ~ sqrt(p) [SN8 VP; SN5 VP]; the header's layout normalises the flow factors
to a mean of 1 (SPEC29 package 9), so only the shape counts. The one published worked example
of a bar fed from one end loses 6.8 % of the pressure at the far nozzle [ID-BJ VP].

Part B [by run]: the along-coil example cut to F1 and F2 (as the audit), five runs:
  ac_base           as committed (half model)
  ac_feed_6p8_half  header fed at the near end, far nozzle 6.8 % below in pressure; half model
  ac_feed_6p8_full  the same, with the full-length model made to apply (a tilt of 0.001 um)
  ac_feed_36_full   far nozzle 36 % below (the audit's R10 header, about -20 % flow), full model
  ac_offcentre_10   strip 10 mm off the mill centre (the audit's R5): what the set-up rows say
Run times are wall-clock seconds of runs made three at a time on four cores.
"""
import argparse
import copy
import math

from rm_common import ac_cut, run_cases, load, work_dir, get, F2

TILT_TRIGGER_M = 1e-9
EDGE_SAMPLE_M = 0.03


def equal_positions(barrel, pitch):
    n = int(math.floor(barrel / pitch + 1e-9))
    x0 = (barrel - (n - 1) * pitch) / 2
    return [x0 + i * pitch for i in range(n)]


def feed_factors(positions, fall_fraction, feed='near_end'):
    """Flow factor per nozzle (mean 1) of a header fed at ``feed`` with the pressure at the far
    end ``fall_fraction`` below the fed end (friction form; centre-fed: from the centre out)."""
    a, b = positions[0], positions[-1]
    out = []
    for x in positions:
        if feed == 'near_end':
            xi = (x - a) / (b - a)
        elif feed == 'far_end':
            xi = (b - x) / (b - a)
        elif feed == 'centre':
            xi = abs(x - (a + b) / 2) / ((b - a) / 2)
        else:
            raise ValueError(feed)
        p = 1.0 - fall_fraction * (1 - (1 - xi) ** 3)
        out.append(math.sqrt(p))
    m = sum(out) / len(out)
    return [q / m for q in out]


def with_feed(c, fall, feed='near_end'):
    h = c['width_model']['spray_header']
    xs = equal_positions(c['width_model']['roll']['barrel_length_m'], h['nozzle_pitch_m'])
    h['nozzle_positions_m'] = xs
    h['flow_factors'] = feed_factors(xs, fall, feed)
    return c


def trigger(c):
    c['width_model']['roll_stack']['screw_position_difference_m'] = TILT_TRIGGER_M
    return c


def offcentre(c):
    c['width_model']['strip_centre_m'] = c['width_model']['roll']['barrel_length_m'] / 2 + 0.010
    return c


def _at(z, v, x):
    for i in range(len(z) - 1):
        if z[i] <= x <= z[i + 1]:
            t = (x - z[i]) / (z[i + 1] - z[i])
            return v[i] + t * (v[i + 1] - v[i])
    return None


def part_a():
    print('=== Item 8, part A [computed]: flow factors of a header fed from one end (28 nozzles at '
          '52 mm, the example header)')
    xs = equal_positions(1.5, 0.052)
    for fall in (0.068, 0.20, 0.36):
        q = feed_factors(xs, fall)
        print(f'  far nozzle {fall * 100:g} % below in pressure: flow factors first {q[0]:.4f}, '
              f'middle {q[len(q) // 2]:.4f}, last {q[-1]:.4f}; first to last {(q[-1] / q[0] - 1) * 100:+.2f} %')
    q = feed_factors(xs, 0.068, 'centre')
    print(f'  centre-fed, ends 6.8 % below: ends {q[0]:.4f} and {q[-1]:.4f}, centre '
          f'{q[len(q) // 2]:.4f} (symmetric: the half model takes all of it)')


def summary(r):
    s = {}
    ts = get(r, 'width', 'thermal_steady') or {}
    if ts.get('z_m'):
        a, e = ts['strip_start_m'], ts['strip_end_m']
        g = ts['healthy_radius_growth_m']
        s['near'] = _at(ts['z_m'], g, a + EDGE_SAMPLE_M)
        s['far'] = _at(ts['z_m'], g, e - EDGE_SAMPLE_M)
        s['crown'] = ts.get('healthy_thermal_crown_m')
    for lv in ('pointwise', 'kernel'):
        L = get(r, 'width', 'roll_stack', 'levels', lv) or {}
        s[lv + '.status'] = L.get('status')
        s[lv + '.bending_for_flat'] = get(L, 'bending_for_flat_low_order', 'bending_n_per_chock')
        fl = L.get('full_length') or {}
        if fl and not fl.get('not_supplied'):
            st = fl.get('state') or {}
            s[lv + '.full'] = {'kiss_near': st.get('kiss_force_near_side_n'),
                               'kiss_far': st.get('kiss_force_far_side_n'),
                               'edge_near': st.get('edge_slice_i_units_near'),
                               'edge_far': st.get('edge_slice_i_units_far'),
                               'tilt': get(fl, 'tilt_for_level_strip', 'screw_position_difference_m'),
                               'tilt_status': get(fl, 'tilt_for_level_strip', 'status')}
    for p in get(r, 'setup_check', 'passes') or []:
        if p['label'] != F2:
            continue
        for row in p['rows']:
            if row['class_id'] in ('flatness', 'bending_range', 'roll_kiss', 'edge_tension',
                                   'thickness', 'profile'):
                s['row.' + row['class_id']] = (row.get('status'), row.get('value'),
                                               (row.get('reason') or '')[:160])
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=None)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    work = work_dir(a.work)
    part_a()
    jobs = [('ac_base', ac_cut(), 'setup', None),
            ('ac_feed_6p8_half', with_feed(ac_cut(), 0.068), 'setup', None),
            ('ac_feed_6p8_full', trigger(with_feed(ac_cut(), 0.068)), 'setup', None),
            ('ac_feed_36_full', trigger(with_feed(ac_cut(), 0.36)), 'setup', None),
            ('ac_offcentre_10', offcentre(ac_cut()), 'setup', None)]
    times = {}
    if not a.report:
        times = run_cases(jobs, work)
    print('\n=== Item 8, part B [by run, quick profile]: along-coil example, route F1 and F2')
    base = summary(load(work, 'ac_base'))
    for name, *_ in jobs:
        s = summary(load(work, name))
        t = f'{times[name]:.1f} s' if name in times else ''
        print(f'--- {name} {t}')
        if 'near' in s:
            print(f'    healthy growth 30 mm inside the near / far strip edge: {s["near"] * 1e6:.4g} / '
                  f'{s["far"] * 1e6:.4g} um (far minus near {(s["far"] - s["near"]) * 1e6:+.4g} um); '
                  f'healthy crown {s["crown"] * 1e6:.4g} um')
        for lv in ('pointwise', 'kernel'):
            bf = s.get(lv + '.bending_for_flat')
            print(f'    {lv}: level {s.get(lv + ".status")}; bending for flat '
                  f'{"none" if bf is None else format(bf / 1e3, ".4g") + " kN per chock"}')
            f = s.get(lv + '.full')
            if f:
                print(f'      full length: kiss near {f["kiss_near"] / 1e3:.4g} / far {f["kiss_far"] / 1e3:.4g} kN; '
                      f'edge I-units near {f["edge_near"]:.4g} / far {f["edge_far"]:.4g}; tilt for a '
                      f'level strip {f["tilt"] * 1e6 if f["tilt"] is not None else float("nan"):.4g} um '
                      f'({f["tilt_status"]})')
        for k in sorted(x for x in s if x.startswith('row.')):
            st, v, why = s[k]
            print(f'    F2 {k[4:]}: {st}; value {v}' + (f'; reason: {why}' if why else ''))


if __name__ == '__main__':
    main()
