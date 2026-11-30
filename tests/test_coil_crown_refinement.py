"""Roll crown and bending along the coil (SPEC25 package 6): refinement (L18), cold against
steady start and a kiss change, split from ``tests/test_coil_crown.py`` so that each module
stays under 50 s.

Fixture: the engine fixture of ``tests/test_coil_crown`` (the along-coil demo cut to F1 and F2,
quick roll-stack slices, 64 bite cells, the 10 mm / 12-cell thermal grid at the engine's time
step of 1 s, thread and tail speed 5 m/s), run once with the crown part left out (its context
captured); every transient and stack here is formed by the part's own pieces
(``coil_crown.end_heat``, ``transient_job``, ``stack_times``, ``law_bites``,
``band_roll_stack.along_history``) on F2 with friction held, the pointwise level.

Measured on this fixture (development machine, 4 cores, Python 3.13, 2026-11-26), from which
the tolerances are set (L13: ten times the measured difference):

- the transient's time step halved (1 s to 0.5 s): crown at most 1.61 nm apart over the records
  (the placeholder end 1.41 nm); the bending for a flat strip 0.0099 kN per chock (0.0088);
- the ramps in 20 parts instead of 10: crown 1.13 nm (1.05 nm); bending 0.0072 kN (0.0054);
- stack times at each sixteenth of the crown's range instead of each eighth (17 times instead
  of 13): at the times both rules pick, the bending is the same to 1.9e-6 N (the warm start
  differs); at the other times it is within 0.035 kN (the placeholder end 0.050 kN) of the
  straight line in crown between the eighth-sampled times around it;
- cold against steady start at the end of the run: crown 0.0142 nm apart.

The kiss change: F2's kiss is large (510 to 650 kN), so a parabolic ground camber of 80 um on the
work-roll radius (SPEC25 names 15 um on F1, P4R 5.3; F1 has no state of its own in this fixture)
makes the work rolls touch at the cold start and not at the end of the run."""
import copy
import json
import time
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_roll_stack as brs
from physicroll import coil_crown as cr
from physicroll import coil_tail as ct
from tests.test_along_coil import F2, fixture
from tests.test_coil_crown import GRID

CROWN_DT_TOL_M = 16e-9           # 10 x 1.61 nm
CROWN_SEGMENT_TOL_M = 12e-9      # 10 x 1.13 nm
BEND_DT_TOL_N = 100.0            # 10 x 9.9 N
BEND_SEGMENT_TOL_N = 75.0        # 10 x 7.2 N
SAMPLING_COMMON_TOL_N = 1e-2     # measured 1.9e-6 N; the bending search itself ends at 10 N
SAMPLING_LINE_TOL_N = 500.0      # 10 x 50 N
COLD_STEADY_TOL_M = 0.15e-9      # 10 x 0.0142 nm
KISS_CAMBER_M = 80e-6
R = {}


def setUpModule():
    seen = []

    def capture(block, case, checked, ctx):
        seen.append((block, case, checked, ctx))
        return block
    c = fixture()
    c['width_model']['numerics'] = dict(GRID)
    c['setup_check']['along_coil'].update(thread_speed_m_s=5.0, tail_speed_m_s=5.0)
    # the tail estimate (SPEC25 package 7) is left out of this run (tests/test_coil_tail.py)
    with mock.patch.object(cr, 'add_to_block', capture), \
            mock.patch.object(ct, 'add_to_block', lambda block, *a: block):
        bd.diagnose(c, path='setup')
    block, case, checked, ctx = seen[0]
    p = next(x for x in checked if x['label'] == F2)
    R['ent'] = block['passes'][F2]
    R['tl'] = R['ent']['timeline']
    R['prep'] = cr.prepare(case, p, ctx, R['ent'])
    R['run_end'] = next(x['end_time_s'] for x in R['tl']['phases'] if x['phase'] == 'steady')


def transient(roll_start='cold', dt=None, n=cr.RAMP_SEGMENTS):
    key = ('tr', roll_start, dt, n)
    if key not in R:
        ps = R['prep'][0]
        h = cr.end_heat(ps, R['ent']['speed_states'], 'friction_held', R['tl'], n)
        t = time.perf_counter()
        R[key] = cr.transient_job({
            'case': ps.case, 'roll_start': roll_start, 'records': cr.record_times(R['tl']),
            'numerics': {'time_step_s': dt} if dt else None, 'run_heat': h['run_heat'],
            'segments': [(d, h['heat'][u]['bite_heat_per_width_w_m'],
                          h['heat'][u]['roll_heat_fraction_per_roll'])
                         for _, d, u in h['segments']]})
        R[key]['seconds'] = time.perf_counter() - t
    return R[key]


def bending(tr, times, case=None):
    """The pointwise level's stack at ``times`` of the transient ``tr`` (friction held)."""
    ps, _, sp, k, _ = R['prep']
    c = case or ps.case
    ah = brs.along_history(c, c['width_model'], sp, {'pointwise': k['pointwise']},
                           brs.Force(ps.f_run), tr['z_m'],
                           [tr['growths_m'][tr['times_s'].index(t)] for t in times],
                           tr['strip_centre_m'])
    return ah['levels']['pointwise']['rows']


def base():
    """The package's stack times and bending of the cold transient."""
    if 'base' not in R:
        tr = transient()
        times = cr.stack_times(tr['times_s'], tr['crowns_m'], cr.boundaries(R['tl']))
        rows = bending(tr, times)
        R['base'] = (times, {t: r['bending_for_flat_low_order']['bending_n_per_chock']
                             for t, r in zip(times, rows)}, rows)
    return R['base']


class RefinementTests(unittest.TestCase):
    def test_time_step_and_ramp_parts(self):
        """L18: the time step halved and the ramps in twice the parts move the crown by less
        than ten times the measured difference; the bending at the three stack times where the
        crown moved most, likewise."""
        tr = transient()
        times, b0, _ = base()
        for ref, tol_c, tol_b in ((transient(dt=0.5), CROWN_DT_TOL_M, BEND_DT_TOL_N),
                                  (transient(n=2 * cr.RAMP_SEGMENTS), CROWN_SEGMENT_TOL_M,
                                   BEND_SEGMENT_TOL_N)):
            self.assertEqual(ref['times_s'], tr['times_s'])
            d = [abs(a - b) for a, b in zip(ref['crowns_m'], tr['crowns_m'])]
            self.assertLess(max(d), tol_c)
            self.assertGreater(max(d), 0.0)
            worst = sorted(sorted(times, key=lambda t: -d[tr['times_s'].index(t)])[:3])
            for t, r in zip(worst, bending(ref, worst)):
                self.assertLess(abs(r['bending_for_flat_low_order']['bending_n_per_chock']
                                    - b0[t]), tol_b)

    def test_stack_sampling(self):
        """L18: stack times at each sixteenth of the crown's range: at the times both rules pick
        the bending is the same (the warm start differs), at the others it lies on the straight
        line in crown between the eighth-sampled times around it."""
        tr = transient()
        t8, b8, _ = base()
        t16 = cr.stack_times(tr['times_s'], tr['crowns_m'], cr.boundaries(R['tl']), 16)
        self.assertGreater(len(t16), len(t8))
        b16 = {t: r['bending_for_flat_low_order']['bending_n_per_chock']
               for t, r in zip(t16, bending(tr, t16))}
        cmap = dict(zip(tr['times_s'], tr['crowns_m']))
        common = [t for t in t16 if t in b8]
        self.assertGreater(len(common), 6)
        for t in common:
            self.assertLess(abs(b16[t] - b8[t]), SAMPLING_COMMON_TOL_N)
        checked = 0
        for t in t16:
            if t in b8:
                continue
            lo, hi = max(q for q in t8 if q < t), min(q for q in t8 if q > t)
            s = (cmap[t] - cmap[lo]) / (cmap[hi] - cmap[lo])
            self.assertLess(abs(b8[lo] + s * (b8[hi] - b8[lo]) - b16[t]), SAMPLING_LINE_TOL_N)
            checked += 1
        self.assertGreater(checked, 2)

    def test_cold_against_steady_start(self):
        """At the end of the run the cold and the steady start give the same crown (measured
        0.0142 nm apart) and the same bending within the time-step tolerance; the steady start
        begins at the steady crown at run heat."""
        cold, warm = transient(), transient('steady')
        i = cold['times_s'].index(R['run_end'])
        self.assertLess(abs(cold['crowns_m'][i] - warm['crowns_m'][i]), COLD_STEADY_TOL_M)
        self.assertEqual(warm['crowns_m'][0], warm['steady_crown_m'])
        a, b = (bending(x, [R['run_end']])[0]['bending_for_flat_low_order']
                ['bending_n_per_chock'] for x in (cold, warm))
        self.assertLess(abs(a - b), BEND_DT_TOL_N)


class KissChangeTests(unittest.TestCase):
    def test_kiss_change_is_an_interval(self):
        """With a ground camber that ends the kiss as the roll warms, the change is reported
        between two consecutive stack times, never as a root (L3), and said so."""
        ps = R['prep'][0]
        times, _, _ = base()
        tr = transient()
        c = copy.deepcopy(ps.case)
        c['width_model']['roll_stack']['work_roll_ground_camber'] = {
            'form': 'parabolic', 'radius_amplitude_m': KISS_CAMBER_M}
        brange, bsrc = brs.bending_range(c)
        rows = [cr._row(R['tl'], t, tr['crowns_m'][tr['times_s'].index(t)], r, brange, bsrc)
                for t, r in zip(times, bending(tr, times, case=c))]
        s = cr.level_summary(rows, brange, bsrc, R['run_end'])
        self.assertEqual(s['kiss'], 'CHANGES')
        self.assertTrue(rows[0]['kiss_on'])
        k = s['kiss_transitions'][0]
        self.assertEqual(k['change'], 'stop_touching')
        i = times.index(k['from_time_s'])
        self.assertEqual(times[i + 1], k['to_time_s'])
        self.assertTrue(rows[i]['kiss_on'])
        self.assertFalse(rows[i + 1]['kiss_on'])
        t = cr._level_sentences({'level': 'pointwise', 'summary': s, 'rows': rows},
                                {'pointwise': 'if strip tension acts strongly on the gauge'},
                                brange, bsrc, cr.START_WORDS['cold'])
        self.assertTrue(any('stop touching outside the strip between' in y for y in t), t)
        json.dumps(s, allow_nan=False)


if __name__ == '__main__':
    unittest.main()
