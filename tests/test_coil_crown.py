"""Roll crown and bending along the coil (SPEC25 package 6): the engine run, the identity with
the width section, the heat, the force through the ramps, the statuses, the words and the report.
The refinement tests (time step, ramp parts, stack sampling, cold against steady start) and the
kiss change are in ``tests/test_coil_crown_refinement.py`` (split so each module stays under 50 s).

Engine fixture: the along-coil demo cut to F1 and F2 (``tests/test_along_coil.fixture``: the
quick roll-stack slices 0.04 / 0.02 / 0.02, 64 bite cells, F2 the pass under study, F1 without
its own state) with the 10 mm / 12-cell thermal grid at the engine's time step of 1 s, and the
thread and tail speed at 5 m/s so that the placeholder law has a state at every speed of F2's
coil (the foil model refuses it below 4 m/s). One engine run; the tests that need more solve it
from the run's own context (captured).

Measured on this fixture (development machine, 4 cores, Python 3.13, 2026-11-26):

- the crown at the end of a run of 66 min against the steady crown at run heat: 0.0148 nm
  (tolerance ten times that, L13);
- the heat per width over the speed with friction held: 2.2e-16 relative off constant (the
  heating row's arithmetic is not a product of the speed and a constant: 1e-12);
- a straight line between the speed states' grid speeds misses the heat solved at the ramp
  parts' middle speeds by up to 0.85 % at the placeholder end (the heat is solved there);
- the package text's force approximation (the law's force with the run state's strip stiffness
  and bite half-length) at F2's thread speed of 5 m/s against the bite derived at that speed:
  8.2 kN per chock at the pointwise level and -8.6 kN at the kernel level (13.4 and -22.9 kN at
  4 m/s), above the 1 kN of the package text, so the bite is derived at every stack time.

Exact equality (``==``) where the two sides run the same arithmetic in the same order: the
roll stack on the pass's steady growth against the width section (L9), the steady growth and
the run heat against the main result, the transient formed again from the same inputs."""
import copy
import json
import re
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import band_roll_stack as brs
from physicroll import coil_crown as cr
from physicroll import coil_states as cs
from physicroll import coil_tail as ct
from physicroll import setup_check as sc
from tests import run_time
from tests.run_time import Reference
from tests.test_along_coil import ART, F1, F2, fixture

GRID = {'axial_cell_m': 0.01, 'radial_cells': 12, 'time_step_s': 1.0}
# measured on the development machine (4 cores, Python 3.13): the run with the crown about 22 s
# (record; R11 set a budget of three times that, 70 s). The guard is a ratio
# to a reference workload, not seconds: tests/run_time.py, GUARDS['along-coil run with the
# roll crown'].
RUN_END_STEADY_TOL_M = 0.15e-9   # 10 x 0.0148 nm
HEAT_SPEED_REL = 1e-12           # measured 2.2e-16
FORCE_APPROX_MIN_N = 1e3         # the package text's threshold
R = {}
SCREAM = re.compile(r'\b[A-Z]{2,}_[A-Z_]+\b')
VERDICT = re.compile(r'\b(OK|safe|will be rejected|will not be rejected)\b'
                     r'|\b(pass|strip) (passes|fails)\b')
LONG_NUMBER = re.compile(r'\d\.\d{4,}|\d{5,}\.\d')


def setUpModule():
    seen = []
    orig = cr.add_to_block

    def capture(block, case, checked, ctx):
        seen.append((case, checked, ctx))
        return orig(block, case, checked, ctx)
    c = fixture()
    c['width_model']['numerics'] = dict(GRID)
    c['setup_check']['along_coil'].update(thread_speed_m_s=5.0, tail_speed_m_s=5.0)
    # the tail estimate (SPEC25 package 7) is left out of this run: its own module
    # (tests/test_coil_tail.py) runs it
    with mock.patch.object(cr, 'add_to_block', capture), \
            mock.patch.object(ct, 'add_to_block', lambda block, *a: block), \
            Reference('along-coil run with the roll crown') as ref:
        res = bd.diagnose(c, path='setup')
    R['run'] = ref.record()
    R['result'] = json.loads(bd.result_json(res))
    R['case'], R['checked'], R['ctx'] = seen[0]
    R['p'] = {p['label']: p for p in R['checked']}


def block():
    return R['result']['setup_check']['along_coil']


def crown(lab=F2):
    return block()['passes'][lab]['crown']


def prep():
    """The F2 pass's context, bite, shape parameters and levels (``coil_crown.prepare``)."""
    if 'prep' not in R:
        ent = block()['passes'][F2]
        R['prep'] = cr.prepare(R['case'], R['p'][F2], R['ctx'], ent)
    return R['prep']


def heat(end, n=cr.RAMP_SEGMENTS):
    ps = prep()[0]
    ent = block()['passes'][F2]
    return cr.end_heat(ps, ent['speed_states'], end, ent['timeline'], n)


def transient(end, roll_start='cold', dt=None, n=cr.RAMP_SEGMENTS):
    key = ('tr', end, roll_start, dt, n)
    if key not in R:
        ps = prep()[0]
        h = heat(end, n)
        tl = block()['passes'][F2]['timeline']
        R[key] = cr.transient_job({
            'case': ps.case, 'roll_start': roll_start, 'records': cr.record_times(tl),
            'numerics': {'time_step_s': dt} if dt else None, 'run_heat': h['run_heat'],
            'segments': [(d, h['heat'][u]['bite_heat_per_width_w_m'],
                          h['heat'][u]['roll_heat_fraction_per_roll'])
                         for _, d, u in h['segments']]})
    return R[key]


def run_end(tl):
    return next(p['end_time_s'] for p in tl['phases'] if p['phase'] == 'steady')


class EngineCrownTests(unittest.TestCase):
    def test_run_time_and_statuses(self):
        run_time.check(self, 'along-coil run with the roll crown', R['run'])
        c = crown()
        self.assertEqual(c['status'], 'COMPUTED')
        self.assertEqual(c['ends'], ['friction_held', 'placeholder_law'])
        for e in c['ends']:
            self.assertEqual(c['by_end'][e]['status'], 'COMPUTED')
            for lvl in cr.LEVELS:
                lv = c['by_end'][e]['levels'][lvl]
                self.assertEqual(lv['status'], 'COMPUTED')
                self.assertEqual(len(lv['rows']), len(c['by_end'][e]['stack_times_s']))
        # F1 has no state of its own in this fixture (per_pass case_pass_only)
        self.assertEqual(crown(F1)['status'], 'NOT_COMPUTED_NO_STATE')
        json.dumps(block(), allow_nan=False)

    def test_identity_with_the_width_section(self):
        """L9: the stack of ``along_history`` on the pass's steady growth at run heat gives the
        width section's kiss force and bending for a flat strip exactly (same arithmetic): the
        steady growth and the run heat are the main result's exactly."""
        ps, bite, sp, k, _ = prep()
        w = R['result']['width']
        h = heat('friction_held')
        self.assertEqual(h['run_heat'], (w['inputs_used']['bite_heat_per_width_w_m'],
                                         w['inputs_used']['roll_heat_fraction_per_roll']))
        th, _, steady = cr.thermal(ps.case, h['run_heat'])
        self.assertEqual(steady['radius_growth_m'],
                         w['thermal_steady']['healthy_radius_growth_m'])
        self.assertEqual(steady['thermal_crown_m'], w['thermal_steady']['healthy_thermal_crown_m'])
        ah = brs.along_history(ps.case, ps.case['width_model'], sp, k, bite, steady['z_m'],
                               [steady['radius_growth_m']], th.centre)
        for lvl in cr.LEVELS:
            sec = w['roll_stack']['levels'][lvl]
            row = ah['levels'][lvl]['rows'][0]
            self.assertEqual(row['base']['kiss_force_n'], sec['base']['kiss_force_n'])
            self.assertEqual(row['bending_for_flat_low_order']['bending_n_per_chock'],
                             sec['bending_for_flat_low_order']['bending_n_per_chock'])
            self.assertEqual(k[lvl], sec['feedback_stiffness_per_width_pa'])
        self.assertEqual(ah['held'], w['roll_stack']['held_when_actuator_moves']['value'])

    def test_the_transient_reaches_the_steady_crown(self):
        """A run of 66 min ends at the steady crown at run heat (measured 0.0148 nm off)."""
        tl = block()['passes'][F2]['timeline']
        self.assertGreater(run_end(tl) - tl['phases'][3]['start_time_s'], 3600.0)
        for e in ('friction_held', 'placeholder_law'):
            x = crown()['by_end'][e]
            c = x['crown']
            self.assertLess(abs(c['crown_at_run_end_m'] - c['steady_crown_at_run_heat_m']),
                            RUN_END_STEADY_TOL_M)
            self.assertEqual(c['crown_at_start_m'], 0.0)
        # the run's records (in the pool) are the transient formed again here, exactly
        x = crown()['by_end']['friction_held']
        self.assertEqual(x['records']['crowns_m'], transient('friction_held')['crowns_m'])

    def test_heat_with_friction_held_and_at_a_law_end(self):
        """Friction held: the heat per width over the speed is constant to rounding (not the
        same arithmetic, so 1e-12 relative; measured 2.2e-16). Law end: the heat of each part is
        the state solved at its speed (the speed states' own helper), not a straight line
        between the grid speeds, which misses it by up to 0.85 % here."""
        h = heat('friction_held')
        tl = block()['passes'][F2]['timeline']
        q_run, u_run = h['run_heat'][0], tl['run_speed_m_s']
        for u, x in h['heat'].items():
            self.assertAlmostEqual(x['bite_heat_per_width_w_m'] / u / (q_run / u_run), 1.0,
                                   delta=HEAT_SPEED_REL)
        ps = prep()[0]
        hist = crown()['by_end']['placeholder_law']['heat_history']
        ramp = [x for x in hist if x['phase'] == 'ramp_up']
        self.assertEqual(len(ramp), cr.RAMP_SEGMENTS)
        u0, u1 = 5.0, 10.0
        self.assertAlmostEqual(ramp[0]['exit_speed_m_s'], u0 + (u1 - u0) * 0.05, places=12)
        x = ramp[3]
        self.assertEqual(x['bite_heat_per_width_w_m'],
                         ps.heat('placeholder_law', x['exit_speed_m_s'])['bite_heat_per_width_w_m'])
        grid = block()['passes'][F2]['speed_states']['states']['placeholder_law']
        worst = max(abs(cs.interpolate(grid, y['exit_speed_m_s'], 'bite_heat_per_width_w_m')
                        / y['bite_heat_per_width_w_m'] - 1) for y in ramp)
        self.assertGreater(worst, 0.005)            # a straight line would be off
        self.assertLess(worst, 0.02)
        # the law end's roll share follows the computed heat share (offset form)
        self.assertNotEqual(ramp[0]['roll_heat_fraction_per_roll'], h['run_heat'][1])

    def test_a_law_end_derives_the_bite_at_each_stack_time(self):
        """SPEC25 package 6 item 5: the run state's strip stiffness and bite half-length with the
        law's force would move the bending by more than 1 kN per chock at F2's thread speed
        (measured 8.2 / -8.6 kN), so the stack at a law end takes the bite derived there."""
        ps, _, sp, k, _ = prep()
        x = cr.law_bites(ps, 'placeholder_law', [5.0, 10.0])
        self.assertNotEqual(x[0]['sp']['strip_stiffness_per_width_pa'],
                            sp['strip_stiffness_per_width_pa'])
        self.assertEqual(x[1]['sp'], sp)                       # the run state at run speed
        self.assertEqual(x[1]['bite'].separating_force_n, ps.f_run)
        th, _, steady = cr.thermal(ps.case, heat('friction_held')['run_heat'])
        wide = copy.deepcopy(ps.case)
        wide['mill_limits']['bending_force_range_n_per_chock'] = [-3e6, 3e6]
        w = wide['width_model']
        g = [[0.0] * len(steady['z_m'])]                       # the cold roll
        for lvl in cr.LEVELS:
            a = brs.along_history(wide, w, sp, {lvl: k[lvl]}, x[0]['bite'], steady['z_m'], g,
                                  th.centre)
            b = brs.along_history(wide, w, x[0]['sp'], {lvl: k[lvl]}, x[0]['bite'],
                                  steady['z_m'], g, th.centre)
            ja = a['levels'][lvl]['rows'][0]['bending_for_flat_low_order']['bending_n_per_chock']
            jb = b['levels'][lvl]['rows'][0]['bending_for_flat_low_order']['bending_n_per_chock']
            self.assertGreater(abs(ja - jb), FORCE_APPROX_MIN_N)
        rows = crown()['by_end']['placeholder_law']['levels']['pointwise']['rows']
        self.assertEqual(rows[0]['roll_force_n'], x[0]['bite'].separating_force_n)


class StatusTests(unittest.TestCase):
    def test_without_the_thermal_camber(self):
        case = copy.deepcopy(R['case'])
        case['width_model']['roll_stack']['include_thermal_camber'] = False
        with self.assertRaises(cr._Not) as e:
            cr.prepare(case, R['p'][F2], R['ctx'], block()['passes'][F2])
        self.assertEqual(e.exception.status, 'NOT_ASSESSABLE')
        self.assertIn('the roll stack does not include the thermal camber '
                      '(width_model.roll_stack.include_thermal_camber)', e.exception.sentence)
        ps = prep()[0]
        out = brs.along_history(case, case['width_model'], prep()[2], prep()[3], ps.f_run, [],
                                [], 0.0)
        self.assertEqual(out['status'], 'NOT_ASSESSABLE')

    def test_an_entered_bite_heat(self):
        case = copy.deepcopy(R['case'])
        case['width_model']['bite_heat_per_width_w_m'] = 5e4
        with self.assertRaises(cr._Not) as e:
            cr.prepare(case, R['p'][F2], R['ctx'], block()['passes'][F2])
        self.assertIn('width_model.bite_heat_per_width_w_m', e.exception.sentence)

    def test_an_end_refused_at_low_speed_is_not_formed(self):
        """A friction end whose state the roll gap refuses anywhere on the timeline is not
        formed, its speeds named; no other end's heat stands in (L15). The along-coil demo's
        placeholder end is the engine case (``CommittedDemoTests``)."""
        ent = copy.deepcopy(block()['passes'][F2])
        st = ent['speed_states']
        st['states']['placeholder_law'][0] = dict(st['states']['placeholder_law'][0],
                                                  status='BITE_REFUSED')
        out = cr.end_heat(prep()[0], st, 'placeholder_law', ent['timeline'])
        self.assertEqual(out['status'], 'NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED')
        self.assertEqual(out['refused_speeds_m_s'], [5.0])
        self.assertIn('5 m/s (300 m/min)', out['reason'])
        self.assertNotIn('heat', out)

    def test_row_and_summary_rules(self):
        """The set-up table's rule: within the entered range with its room; beyond it, outside
        by an amount not known; beyond the roll model's own range, no value; no range entered, no
        margin."""
        tl = block()['passes'][F2]['timeline']
        rng = [-250e3, 400e3]

        def lv(status, j=None, kiss=1.0):
            return {'converged': True, 'base': {'kiss_force_n': kiss,
                                                'kiss_length_per_side_m': 0.1},
                    'bending_for_flat_low_order': {'status': status, 'bending_n_per_chock': j,
                                                   'sentence': 'not found'}}
        r = cr._row(tl, 0.0, 0.0, lv('FOUND', 350e3), rng, 'mill_limits')
        self.assertEqual((r['bending_status'], r['margin_to_range_n_per_chock'],
                          r['nearer_end']), ('WITHIN_RANGE', 50e3, 'upper'))
        r2 = cr._row(tl, 100.0, 0.0, lv('BEYOND_MAXIMUM_BENDING'), rng, 'mill_limits')
        self.assertEqual((r2['bending_status'], r2['margin_to_range_n_per_chock']),
                         ('OUTSIDE_AMOUNT_NOT_KNOWN', None))
        r3 = cr._row(tl, 0.0, 0.0, lv('BEYOND_MAXIMUM_BENDING'), [-5e5, 5e5],
                     'default_search_range')
        self.assertEqual(r3['bending_status'], 'NOT_ASSESSABLE')
        r4 = cr._row(tl, 0.0, 0.0, lv('FOUND', 1e3), [-5e5, 5e5], 'default_search_range')
        self.assertEqual((r4['bending_status'], r4['margin_to_range_n_per_chock']),
                         ('NO_RANGE_ENTERED', None))
        s = cr.level_summary([r, r2], rng, 'mill_limits', 0.0)
        self.assertEqual((s['status'], s['outside_times_s']), ('OUTSIDE_RANGE_AT_SOME_TIME',
                                                              [100.0]))
        self.assertEqual(cr.level_summary([r], rng, 'mill_limits', 0.0)['status'],
                         'WITHIN_RANGE_THROUGHOUT')
        self.assertEqual(cr.level_summary([r4, r3], [-5e5, 5e5], 'default_search_range',
                                          0.0)['status'], 'NOT_ASSESSED_AT_SOME_TIME')
        self.assertEqual(cr.level_summary([r4], [-5e5, 5e5], 'default_search_range',
                                          0.0)['status'], 'NO_RANGE_ENTERED')
        r5 = cr._row(tl, 0.0, 0.0, lv('FOUND', 1e3, kiss=0.0), rng, 'mill_limits')
        s = cr.level_summary([r, r5, r], rng, 'mill_limits', 0.0)
        self.assertEqual([k['change'] for k in s['kiss_transitions']],
                         ['stop_touching', 'start_touching'])

    def test_timeline_pieces(self):
        tl = block()['passes'][F2]['timeline']
        segs = cr.segments(tl)
        ph = {p['phase']: p for p in tl['phases']}
        self.assertAlmostEqual(sum(d for _, d, _ in segs), tl['total_time_s'], places=9)
        self.assertEqual(len([s for s in segs if s[0] == 'deceleration']), cr.RAMP_SEGMENTS)
        rec = cr.record_times(tl)
        for b in cr.boundaries(tl):
            self.assertIn(b, rec)
        steady = [t for t in rec if ph['steady']['start_time_s'] < t < ph['steady']['end_time_s']]
        self.assertAlmostEqual(steady[1] - steady[0], cr.RUN_RECORD_STEP_S)
        self.assertEqual(cr.phase_at(tl, 0.0)[:2], ('threading', 'start'))
        t_up = ph['ramp_up']
        mid = (t_up['start_time_s'] + t_up['end_time_s']) / 2
        self.assertEqual(cr.phase_at(tl, mid)[:2], ('ramp_up', 'inside'))
        self.assertAlmostEqual(cr.phase_at(tl, mid)[2], 7.5)
        self.assertEqual(cr.phase_at(tl, t_up['end_time_s']), ('ramp_up', 'end', 10.0))
        self.assertEqual(cr.stack_times([0.0, 1.0, 2.0, 3.0], [0.0, 0.0, 0.0, 0.0], [0.0, 3.0]),
                         [0.0, 3.0])
        self.assertEqual(cr.stack_times([0.0, 1.0, 2.0, 3.0], [0.0, 1.0, 1.1, 2.0], [0.0, 3.0], 2),
                         [0.0, 1.0, 3.0])


class WordingTests(unittest.TestCase):
    def test_sentences(self):
        """The L19 sentence once per computed pass; plain words, three figures, no engine token,
        no verdict word, no forbidden word; times above two minutes with minutes beside."""
        for lab in (F1, F2):
            c = crown(lab)
            t = c['sentences']
            n = sum(x.count(cr.TIME_SENTENCE) for x in t)
            self.assertEqual(n, 1 if c['status'] == 'COMPUTED' else 0, lab)
        alltext = cr.all_sentences(block())
        self.assertTrue(any('bender range you entered, -250 kN to 400 kN per chock,' in t
                            for t in alltext))
        self.assertTrue(any('outside the bender range by an amount not known' in t
                            for t in alltext))
        for t in alltext:
            self.assertIsNone(SCREAM.search(t), t)
            self.assertIsNone(VERDICT.search(t), t)
            self.assertIsNone(LONG_NUMBER.search(t), t)
            self.assertNotIn('None', t)
            low = t.lower()
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, low, t)
            for m in re.finditer(r'(\d[\d.]*) s\b( \(\d[\d.]* min\))?', t):
                if float(m.group(1)) > 120.0:
                    self.assertTrue(m.group(2), t)
        self.assertEqual(sum(t.count(cr.TIME_SENTENCE) for t in block()['sentences']), 1)

    def test_report_part(self):
        """One chart per formed end and one table per level; every mark of the chart comes from
        a computed value (a time without a value breaks the line); a block without the part
        renders as before."""
        html = brep._crown_block(crown())
        c = crown()
        self.assertEqual(html.count('class="acs"'), 2)
        self.assertEqual(html.count('<table'), 4)
        for e in c['ends']:
            x = c['by_end'][e]
            svg = brep._crown_svg(x, c['estimate_names'])
            vals = sum(1 for lv in x['levels'].values() for r in lv['rows']
                       if r['bending_for_flat_n_per_chock'] is not None)
            # SPEC25 package 8: a point per computed bending and per table time of the crown,
            # the crown at every record as one line
            crowns = len(next(iter(x['levels'].values()))['rows'])
            self.assertEqual(svg.count('class="pt"'), vals + crowns)
            line = svg[svg.index('class="crl" points="') + 20:]
            self.assertEqual(len(line[:line.index('"')].split()), len(x['records']['times_s']))
        text = re.sub(r'<[^>]+>', ' ', html)
        self.assertIsNone(SCREAM.search(text))
        self.assertNotIn('None', text)
        ac = copy.deepcopy(block())
        for p in ac['passes'].values():
            p.pop('crown')
        ac['sentences'] = [t for t in ac['sentences'] if t not in cr.all_sentences(block())]
        self.assertNotIn('Roll crown', brep._along_coil_block(ac))
        self.assertEqual(brep._crown_block(None), '')

    def test_failure_stays_in_the_part(self):
        """L6: an error forming the part is its own failed status; the timeline, speed states
        and reels stand."""
        case, checked, ctx = R['case'], R['checked'], R['ctx']
        skip_tail = mock.patch.object(ct, 'add_to_block', lambda block, *a: block)
        with mock.patch.object(cr, 'pass_crown', side_effect=ArithmeticError('broken')), \
                skip_tail:
            out = sc.along_coil_block(copy.deepcopy(case), checked, ctx)
        self.assertEqual(out['passes'][F2]['crown']['status'], 'FAILED')
        self.assertEqual(out['passes'][F2]['speed_states']['status'], 'COMPUTED')
        self.assertEqual(out['passes'][F2]['reels']['status'], 'COMPUTED')
        with mock.patch.object(cr, 'add_to_block', side_effect=KeyError('x')), skip_tail:
            out = sc.along_coil_block(copy.deepcopy(case), checked, ctx)
        self.assertEqual(out['passes'][F2]['crown']['status'], 'FAILED')
        self.assertEqual(out['passes'][F2]['timeline']['status'], 'COMPUTED')


class CommittedDemoTests(unittest.TestCase):
    def test_along_coil_demo(self):
        """The demo's F2: friction held formed (section 0 item 5 of SPEC25 within its rounding),
        the placeholder end not formed with the speeds it is refused at named."""
        r = json.loads((ART / 'along-coil-demo.result.json').read_text(encoding='utf-8'))
        c = r['setup_check']['along_coil']['passes'][F2]['crown']
        self.assertEqual(c['status'], 'COMPUTED')
        held = c['by_end']['friction_held']
        self.assertEqual(held['status'], 'COMPUTED')
        pl = c['by_end']['placeholder_law']
        self.assertEqual(pl['status'], 'NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED')
        self.assertEqual(pl['refused_speeds_m_s'], [0.3, 1.0, 2.0])
        rows = {lvl: held['levels'][lvl]['rows'] for lvl in cr.LEVELS}
        self.assertAlmostEqual(rows['pointwise'][0]['kiss_force_n'] / 1e3, 648.1, delta=0.1)
        self.assertAlmostEqual(rows['kernel'][0]['kiss_force_n'] / 1e3, 654.9, delta=0.1)
        self.assertAlmostEqual(rows['pointwise'][0]['bending_for_flat_n_per_chock'] / 1e3,
                               354.4, delta=0.1)
        self.assertAlmostEqual(held['crown']['crown_at_run_end_m'] * 1e6, 5.316, places=3)
        self.assertAlmostEqual(rows['pointwise'][-1]['bending_for_flat_n_per_chock'] / 1e3,
                               316.4, delta=0.1)
        self.assertEqual(sum(t.count(cr.TIME_SENTENCE) for t in c['sentences']), 1)
        html = (ART / 'along-coil-demo.report.html').read_text(encoding='utf-8')
        self.assertEqual(html.count('aria-label="bending for a flat strip and roll crown '
                                    'against time"'), 1)

    def test_feedback_stiffness_in_the_sub_states(self):
        """C5 (added key): every sub-state's roll-stack level carries the feedback stiffness the
        roll stack along the coil is solved with."""
        for name in ('along-coil-demo', 'setup-check-demo'):
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            for e in r['setup_check']['per_pass_engine']['passes']:
                if e['status'] != 'COMPUTED':
                    continue
                for v in e['values']['roll_stack_levels'].values():
                    self.assertGreater(v['feedback_stiffness_per_width_pa'], 0.0)


if __name__ == '__main__':
    unittest.main()
