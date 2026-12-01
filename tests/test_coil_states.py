"""Speed states through the coil and the bearing oil-film term (SPEC25 packages 3 and 4).

Engine fixture: the along-coil demo cut to F1 and F2 (the fixture of ``tests/test_along_coil.py``:
coarse width and roll-stack numerics, 64 bite cells; the foil passes use the mattress model's own
floor of cells), every checked pass computed on its own (``per_pass`` 'all'), the block for both
passes. One engine run; the speed states of the block are read from it, and the tests that need
more states (the refined grid, the p07 row, an entered law, a bearing film) solve them from the
run's own pass states (the context the block was formed from, captured).

Tolerances: exact equality (``==``) where the two sides run the same arithmetic in the same order
(the run state against the set-up state: same friction, same cache key; friction held at every
speed: the bite has no speed in it, so every speed is the same solve); the heat per width over
the speed with friction held to 1e-12 relative (measured: 2e-16, the product of the speed and a
constant); the p07 row within the five figures the prototype printed (measured: at most 2.6e-5
relative, the printing); the refinement of the speed grid against its measured interpolation
error (see the test)."""
import copy
import json
import math
import re
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import coil_course as cc
from physicroll import coil_crown as cr
from physicroll import coil_states as cs
from physicroll import setup_check as sc
from tests import run_time
from tests.run_time import Reference
from tests.test_along_coil import F1, F2, fixture

# measured on the development machine (4 cores, Python 3.12): the run 18 s alone (the module about
# 32 s; record: R11 set a budget of three times the run, 60 s). The guard is a ratio
# to a reference workload, not seconds: tests/run_time.py, GUARDS['speed states run'].
R = {}
# SPEC25 package 3: p07's F1 row at 9 m/s at the placeholder end [P4R 5.2, p07_F1.log] (friction,
# force, gauge change with the gap open, printed to five figures)
P07_F1_9 = (0.036956, 1653700.0, 0.13385)
P07_REL = 5e-5
# the fixture's own values, pinned (REL 1e-6) on 2026-11-26, on commit 8e76fd8 plus this package
PIN_F1_9 = {'friction_coefficient': 0.03695625159297963, 'force_n': 1653657.3021417637,
            'gap_open': 0.13384937979568368, 'rolls_touch': 0.10136497129930795}
PIN_REL = 1e-6
FILM = {'form': 'saturating', 'a_m': 20e-6, 'b_m_s_per_n': 4e-6,
        'provenance': 'unit test fixture, not a mill (no coefficients are published for a cold '
                      'mill)'}
SCREAM = re.compile(r'\b[A-Z]{2,}_[A-Z_]+\b')
VERDICT = re.compile(r'\b(OK|safe|will be rejected|will not be rejected)\b'
                     r'|\b(pass|strip) (passes|fails)\b')


def setUpModule():
    seen = []
    orig = cs.add_to_block

    def capture(block, case, checked, ctx):
        seen.append((case, checked, ctx))
        return orig(block, case, checked, ctx)
    c = fixture()
    c['setup_check']['per_pass'] = 'all'
    # the roll crown along the coil (SPEC25 package 6) is left out of this run: its own modules
    # (tests/test_coil_crown*.py) run it
    with mock.patch.object(cs, 'add_to_block', capture), \
            mock.patch.object(cr, 'add_to_block', lambda block, *a: block), \
            Reference('speed states run') as ref:
        res = bd.diagnose(c, path='setup')
    R['run'] = ref.record()
    R['result'] = json.loads(bd.result_json(res))
    R['case'], R['checked'], R['ctx'] = seen[0]
    R['p'] = {p['label']: p for p in R['checked']}


def block():
    return R['result']['setup_check']['along_coil']


def states(lab):
    return block()['passes'][lab]['speed_states']


def pstates(lab):
    """One ``PassStates`` per pass for the tests that solve more states (its bite cache is
    shared between them)."""
    ps = R.setdefault('ps', {})
    if lab not in ps:
        p = R['p'][lab]
        base, _ = sc._state_of(R['ctx'], p)
        ps[lab] = cs.PassStates(R['case'], p, base, sc._level_words(R['ctx'], p))
    return ps[lab]


def get(d, key):
    for k in key.split('.'):
        d = d.get(k) if isinstance(d, dict) else None
    return d


class EngineStatesTests(unittest.TestCase):
    def test_run_time_and_grid(self):
        run_time.check(self, 'speed states run', R['run'])
        st = states(F2)
        self.assertEqual(st['status'], 'COMPUTED')
        self.assertEqual(st['speeds_m_s'], [0.3, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0])
        self.assertEqual(states(F1)['speeds_m_s'], [0.3, 1.3, 2.6, 5.2, 7.8, 10.4, 13.0])
        self.assertEqual(st['ends'], ['friction_held', 'placeholder_law'])
        self.assertEqual(cs.speed_grid(0.3, 10.0, refine=True)[:3], [0.3, 0.65, 1.0])
        json.dumps(block(), allow_nan=False)

    def test_identity_at_run_speed(self):
        """L9: at the run speed every end's state is the pass's set-up state (exact: the same
        friction, the same cache key, the same heating row)."""
        r = R['result']
        ml = r['mill_limits']['passes'][0]
        heat = r['process']['heating']['operating']
        film = r['process']['friction']['operating']['film_thickness_m']
        st = states(F2)
        for end in st['ends']:
            x = st['states'][end][-1]
            self.assertEqual(x['exit_speed_m_s'], r['inputs']['pass']['exit_speed_m_s'])
            self.assertEqual(x['friction_coefficient'], r['inputs']['pass']['friction_coefficient'])
            self.assertEqual(x['force_n'], ml['force_n'])
            self.assertEqual(x['force_n'], r['bite']['separating_force_n'])
            self.assertEqual(x['forward_slip_fraction'], ml['forward_slip_fraction'])
            self.assertEqual(x['torque_per_work_roll_nm'], ml['torque_per_work_roll_nm'])
            self.assertEqual(x['motor_power_w'], ml['motor_power_w'])
            self.assertEqual(x['bite_heat_per_width_w_m'], heat['bite_heat_per_width_w_m'])
            self.assertEqual(x['strip_exit_temperature_k'], heat['exit_temperature_k'])
            self.assertEqual(x['film_thickness_m'], film)
            for e in cs.ESTIMATES:
                self.assertEqual(x['held_screw'][e]['change_fraction'], 0.0)
                self.assertEqual(x['held_screw'][e]['exit_thickness_m'],
                                 r['inputs']['pass']['exit_thickness_m'])
            for e in cs.ESTIMATES:
                m = x['held_gauge']['screw_move_m'][e]
                self.assertEqual(m, 0.0)
                self.assertEqual(math.copysign(1.0, m), 1.0)
                self.assertEqual(x['held_screw'][e]['force_n'], ml['force_n'])
            self.assertEqual(x['held_gauge']['force_n'], ml['force_n'])
            t = x['entry_tension_to_hold_gauge_and_screw']
            self.assertEqual((t['status'], t['entry_tension_pa']),
                             ('FOUND', r['inputs']['pass']['entry_tension_pa']))
        # F1 from its own state (package 5's sub-state)
        base, _ = sc._state_of(R['ctx'], R['p'][F1])
        for end in states(F1)['ends']:
            x = states(F1)['states'][end][-1]
            self.assertEqual(x['force_n'], base['bite']['separating_force_n'])
            self.assertEqual(x['strip_exit_temperature_k'],
                             base['process']['heating']['operating']['exit_temperature_k'])

    def test_friction_held_gives_the_same_roll_gap_at_every_speed(self):
        """Speed does not reach the roll gap with friction held (P4R 3.4): every speed is the
        same solve, so force, slip, torque and gauge are exactly equal; the heat per width is
        the speed times a constant (1e-12 relative)."""
        for lab in (F1, F2):
            xs = states(lab)['states']['friction_held']
            for x in xs:
                self.assertEqual(x['status'], 'COMPUTED')
                for k in ('force_n', 'forward_slip_fraction', 'torque_per_work_roll_nm',
                          'held_screw.gap_open.change_fraction',
                          'held_screw.rolls_touch.change_fraction'):
                    self.assertEqual(get(x, k), get(xs[-1], k), (lab, k))
                a = x['bite_heat_per_width_w_m'] / x['exit_speed_m_s']
                b = xs[-1]['bite_heat_per_width_w_m'] / xs[-1]['exit_speed_m_s']
                self.assertLess(abs(a / b - 1), 1e-12)

    def test_placeholder_end_reproduces_p07_F1_at_9_m_s(self):
        x = pstates(F1).state('placeholder_law', 9.0)
        self.assertEqual(x['status'], 'COMPUTED')
        got = (x['friction_coefficient'], x['force_n'], x['held_screw']['gap_open']['change_fraction'])
        for a, b in zip(got, P07_F1_9):
            self.assertLess(abs(a / b - 1), P07_REL, (a, b))
        for k, v in PIN_F1_9.items():
            g = x['held_screw'][k]['change_fraction'] if k in cs.ESTIMATES else x[k]
            self.assertLess(abs(g / v - 1), PIN_REL, k)

    def test_refinement_of_the_speed_grid(self):
        """L18: the midpoints added. Interpolated in speed between the grid's states, the force
        and the gauge change at a midpoint differ from the state solved there by at most 4.25 %
        of the force (F2 at 5 m/s, the steep part of the placeholder end just above the speed
        the roll gap refuses) and 0.0015 of the gauge (F1 at 11.7 m/s), measured; the test
        holds 5 % and 0.002. With friction held the interpolation is exact."""
        for lab in (F1, F2):
            coarse = states(lab)
            us = coarse['speeds_m_s']
            fine = cs.speed_grid(us[0], us[-1], refine=True)
            self.assertEqual(len(fine), 2 * len(us) - 1)
            for end in coarse['ends']:
                for u in fine:
                    if u in us:
                        continue
                    x = pstates(lab).state(end, u)
                    if x['status'] != 'COMPUTED':
                        continue
                    f = cs.interpolate(coarse['states'][end], u, 'force_n')
                    if f is None:
                        continue
                    tol = 0.0 if end == 'friction_held' else 0.05
                    self.assertLessEqual(abs(f / x['force_n'] - 1), tol, (lab, end, u))
                    for e in cs.ESTIMATES:
                        k = f'held_screw.{e}.change_fraction'
                        g = cs.interpolate(coarse['states'][end], u, k)
                        self.assertLessEqual(abs(g - get(x, k)),
                                             0.0 if end == 'friction_held' else 0.002)

    def test_a_refused_state_reads_refused_and_leaves_the_others(self):
        """L6, L15: the foil model refuses the placeholder law's friction at thread speed; the
        state says so with its reason and no number; the other end and the faster states stand."""
        st = states(F2)
        x = st['states']['placeholder_law'][0]
        self.assertEqual(x['status'], 'BITE_REFUSED')
        self.assertIn('shear strength', x['reason'])
        self.assertNotIn('force_n', x)
        self.assertNotIn('gauge', x)
        self.assertEqual(st['states']['placeholder_law'][3]['status'], 'COMPUTED')
        self.assertEqual(st['states']['friction_held'][0]['status'], 'COMPUTED')
        self.assertGreater(st['states']['placeholder_law'][3]['held_screw']['gap_open'][
            'change_fraction'], 0.0)
        self.assertEqual(st['state_count'], 14)

    def test_sentences_once_per_pass_and_plain(self):
        for lab in (F1, F2):
            ss_ = states(lab)['sentences']
            self.assertEqual(sum(cs.STEADY_SENTENCE in t for t in ss_), 1)
            self.assertEqual(sum(t == cs.HEAD_SENTENCE for t in ss_), 1)
            self.assertTrue(any('a mill can lie outside all of them' in t for t in ss_))
            thread = [t for t in ss_ if t.startswith('At thread speed')]
            self.assertEqual(len(thread), len(states(lab)['ends']) - 1)   # friction held: one
            self.assertEqual(sum(t.startswith('With friction held, speed does not reach the '
                                              'roll gap: the same state at every speed')
                                 for t in ss_), 1)
            for t in thread:
                self.assertTrue(('if the screw stays at its run position, as if the roll gap '
                                 'ran steady at that speed' in t
                                 and 'if the gauge is held at the run gauge, the roll force '
                                 'would be' in t) or ': not computed: ' in t, t)
        texts = cc.all_sentences(block()) + cs.all_sentences(block())
        self.assertEqual(sum(t == cs.FILM_NOT_ENTERED for t in block()['sentences']), 1)
        self.assertTrue(set(cs.all_sentences(block())) <= set(block()['sentences']))
        for t in texts:
            self.assertIsNone(SCREAM.search(t), t)
            self.assertIsNone(VERDICT.search(t), t)
            self.assertIsNone(re.search(r'\bNone\b|\bn/a\b|\bnan\b|-0\b', t), t)
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, t.lower())

    def test_thread_speed_state_and_the_out_of_scope_statement_agree(self):
        """The thread-speed state is not the head gauge: the statement of what is not computed
        stays, and every thread-speed sentence gives the two readings, each labelled ("if the screw
        stays at its run position, as if the
        roll gap ran steady at that speed" with its end and gauge responses named."""
        self.assertIn('Not computed: the gauge of the strip head at thread speed on foil',
                      block()['out_of_scope'][0])
        ss_ = states(F2)['sentences']
        self.assertIn(cs.HEAD_SENTENCE, ss_)
        held = next(t for t in ss_ if t.startswith('With friction held'))
        self.assertIn('the same state at every speed from 0.3 m/s (18 m/min) to 10 m/s', held)
        self.assertIn('whether the gauge or the screw is held, the gauge, the screw and the roll '
                      'force stay at their run values', held)
        law = next(t for t in ss_ if t.startswith('At thread speed') and 'placeholder' in t)
        self.assertIn('not computed', law)
        self.assertIn('lowest speed with a state at this end is 4 m/s (240 m/min)', law)
        self.assertIn('if the gauge is held at the run gauge, the roll force would be 5.38 MN '
                      'and the screw would close the gap by 1.53 mm', law)
        self.assertIn('26 % thicker with the gap open (roll force 1.85 MN)', law)
        move = next(t for t in ss_ if t.startswith('The screw moves are those of the reading'))
        self.assertIn('not a set-up value', move)
        self.assertIn('the same move with the work rolls touching', move)

    def test_pass_statuses_without_a_state_or_an_input(self):
        def run(case, ctx):
            b = cc.section(case, R['checked'])
            with mock.patch.object(cs, 'pass_states', return_value={'status': 'COMPUTED',
                                                                     'sentences': []}):
                return cs.add_to_block(b, case, R['checked'], ctx)['passes']
        out = run(R['case'], None)
        for lab in (F1, F2):
            self.assertEqual(out[lab]['speed_states']['status'], 'NOT_COMPUTED_NO_STATE')
        c = copy.deepcopy(R['case'])
        c['setup_check']['along_coil']['thread_speed_m_s'] = None
        out = run(c, R['ctx'])
        self.assertEqual(out[F2]['speed_states']['status'], 'NOT_COMPUTED_NEEDS_INPUT')
        self.assertIn('the strip speed while threading', out[F2]['speed_states']['sentence'])
        c = copy.deepcopy(R['case'])
        c['setup_check']['along_coil']['thread_speed_m_s'] = 5.0
        c['pass']['exit_speed_m_s'] = 4.0
        self.assertEqual(run(c, R['ctx'])[F2]['speed_states']['status'],
                         'NOT_COMPUTED_SPEED_ABOVE_RUN')
        ctx = copy.copy(R['ctx'])
        ctx.states = dict(ctx.states, **{F1: {'label': F1, 'status': 'NOT_SELECTED'}})
        st = run(R['case'], ctx)[F1]['speed_states']
        self.assertEqual(st['status'], 'NOT_COMPUTED_NO_STATE')
        self.assertIn('does not select it', st['sentence'])

    def test_a_fault_in_the_speed_states_leaves_the_timeline(self):
        with mock.patch.object(cs, 'pass_states', side_effect=ArithmeticError('broken')):
            out = sc.along_coil_block(R['case'], R['checked'], R['ctx'])
        self.assertEqual(out['status'], cc.STATUS)
        self.assertEqual(out['passes'][F2]['speed_states']['status'], 'FAILED')
        self.assertEqual(out['passes'][F2]['timeline']['status'], 'COMPUTED')

    def test_an_entered_law_is_one_more_end(self):
        c = copy.deepcopy(R['case'])
        c['tribology']['speed_law'] = {'form': 'power', 'exponent': 0.2, 'valid_from_m_s': 2.0,
                                       'e_folding_speed_m_s': None, 'standstill_excess': None,
                                       'provenance': 'unit test, not a mill'}
        p = R['p'][F2]
        base, _ = sc._state_of(R['ctx'], p)
        ps = cs.PassStates(c, p, base, {})
        self.assertEqual(cs.ss.friction_ends(c, 'exit_speed'),
                         ['friction_held', 'placeholder_law', 'entered_law'])
        xs = [ps.state('entered_law', u) for u in (0.3, 1.0, 4.0, 10.0)]
        self.assertEqual([x['status'] for x in xs[:2]], ['OUTSIDE_LAW_RANGE'] * 2)
        self.assertIn('valid from 2 m/s', xs[0]['reason'])
        self.assertNotIn('force_n', xs[0])
        self.assertEqual(xs[2]['friction_coefficient'], 0.03 * 0.4 ** -0.2)
        self.assertEqual(xs[-1]['force_n'], states(F2)['states']['friction_held'][-1]['force_n'])
        t = cs._ends_sentence({'ends': cs.ss.friction_ends(c, 'exit_speed'),
                               'entered_law': {'provenance': ps.lc['entered']['law'][
                                   'provenance']}})
        self.assertIn('"friction from the law you entered" is your statement about the mill, '
                      'from: unit test, not a mill', t.replace('"F', '"f'))

    def test_with_a_bearing_film_entered(self):
        """Package 4 through the engine (fixture coefficients, not a mill): at run the film adds
        exactly nothing; with friction held the gauge with the film is thinner as speed rises
        and the gauge without it does not move (sign, TR-IJCA9 EX)."""
        film = cs.validate_film(FILM)
        xs = [pstates(F2).state('friction_held', u, film) for u in states(F2)['speeds_m_s']]
        R['film_states'] = xs
        for e in cs.ESTIMATES:
            g = [x['held_screw_with_bearing_film'][e]['change_fraction'] for x in xs]
            self.assertEqual(g[-1], 0.0)
            self.assertTrue(all(a > b for a, b in zip(g, g[1:])), g)
            self.assertEqual({x['held_screw'][e]['change_fraction'] for x in xs}, {0.0})
        o = dict(states(F2), ends=['friction_held'], states={'friction_held': xs})
        self.assertTrue(any(t.startswith('With the bearing oil film you entered')
                            for t in cs._sentences(o, 'F2', film)))
        st = dict(o, bearing_film='ENTERED', sentences=cs._sentences(o, 'F2', film))
        b = cc.section(R['case'], R['checked'])
        c = copy.deepcopy(R['case'])
        c['setup_check']['along_coil']['bearing_oil_film'] = film
        with mock.patch.object(cs, 'pass_states', return_value=st):
            out = cs.add_to_block(b, c, R['checked'], R['ctx'])
        self.assertTrue(out['bearing_film_sentence'].startswith('The bearing oil film is '
                                                                'included'))
        self.assertNotIn(cs.FILM_NOT_ENTERED, out['sentences'])

    def test_each_reading_carries_its_own_force(self):
        """The roll force beside a held-screw gauge is the force at that gauge: it satisfies the
        response's own gauge equation, (M + K)(h - h_run) = F - F_run, within the residual the
        search accepts; the held-gauge force is the force at the run gauge (a different number
        wherever the gauge moves)."""
        n = 0
        for lab in (F1, F2):
            st = states(lab)
            M, h0, f0 = st['mill_modulus_n_m'], st['run_state']['exit_thickness_m'], \
                st['run_state']['force_n']
            for end in st['ends']:
                for x in st['states'][end]:
                    if x['status'] != 'COMPUTED':
                        continue
                    for e in cs.ESTIMATES:
                        g = x['held_screw'][e]
                        if g['status'] != 'COMPUTED':
                            continue
                        r = (M + g['kiss_stiffness_n_m']) * (g['exit_thickness_m'] - h0) - (
                            g['force_n'] - f0)
                        self.assertLessEqual(abs(r), cs.RESIDUAL_FRACTION * f0)
                        if g['change_fraction'] > 1e-3:
                            n += 1
                            self.assertLess(g['force_n'], x['held_gauge']['force_n'])
        self.assertGreater(n, 4)

    def test_table_never_puts_the_held_gauge_force_in_a_held_screw_cell(self):
        # SPEC25 package 8: each reading in its own table (a row never holds a number of the
        # other reading); the held-screw table's force is that response's own
        html = brep._speed_states_block(states(F2))

        def table(label):
            t = html[html.index(f'<p class="lab2 rd">{label}</p>'):]
            t = t[:t.index('</table>')]
            rows = [[re.sub(r'<[^>]+>', '', c) for c in re.findall(r'<td>(.*?)</td>', tr)]
                    for tr in re.findall(r'<tr>(.*?)</tr>', t)]
            return re.findall(r'<th scope="col">(.*?)</th>', t), [r for r in rows if r]
        gh, grows = table('If the gauge is held at the run gauge')
        sh, srows = table('If the screw stays at its run position')
        self.assertEqual(gh[3:], ['Roll force', 'Screw move'])
        self.assertTrue(sh[2].startswith('Exit gauge with the gap open'))
        held = [r for r in grows if r[1].startswith('friction held')]
        self.assertEqual(len(held), 1)                     # one row for the friction-held end
        xs = {x['exit_speed_m_s']: x for x in states(F2)['states']['placeholder_law']}
        checked = 0
        for r in grows:
            if r[1].startswith('friction held') or 'not computed' in r[3]:
                continue
            x = next(v for k, v in xs.items() if cc.speed_words(k) == r[0])
            hg = sc.q(x['held_gauge']['force_n'], 'N')
            self.assertEqual(r[3], hg)
            s = next(q for q in srows if q[0] == r[0] and q[1] == r[1])
            for cell, e in zip(s[2:], cs.ESTIMATES):
                g = x['held_screw'][e]
                self.assertIn(f'roll force {sc.q(g["force_n"], "N")}', cell)
                if g['change_fraction'] > 1e-3:
                    self.assertNotIn(hg, cell)
                    checked += 1
        self.assertEqual(checked, 6)

    def test_report_table(self):
        html = brep.render_band_report(R['result'])
        part = html[html.index('<h3>Along the coil</h3>'):]
        part = part[:part.index('Not covered along the coil')]
        self.assertEqual(part.count('The roll gap at each speed, as if steady</summary>'), 2)
        self.assertIn('Friction end', part)
        self.assertIn('not computed: refused by the roll-gap model', part)
        self.assertIn(cs.FILM_NOT_ENTERED.replace("'", '&#x27;'), part)
        text = re.sub(r'<[^>]+>', ' ', part)
        self.assertIsNone(SCREAM.search(text))


class BearingFilmTests(unittest.TestCase):
    """Package 4 without the engine: the two forms, validation, identity at run, the curve not
    extrapolated, and the sign on a stated force law."""
    CURVE = {'form': 'speed_curve_times_force_modifier',
             'speed_curve': [{'roll_surface_speed_m_s': 0.2, 'film_m': 2e-6},
                             {'roll_surface_speed_m_s': 10.0, 'film_m': 12e-6}],
             'force_modifier': [{'force_n': 1e6, 'factor': 1.2}, {'force_n': 2e6, 'factor': 1.0},
                                {'force_n': 4e6, 'factor': 0.8}],
             'zeroing_force_n': 2e6, 'provenance': 'unit test'}

    def test_formula_values(self):
        f = cs.validate_film(FILM)
        x = 8.0 / 2e6
        self.assertEqual(cs.film_thickness(f, 8.0, 2e6), 20e-6 * x / (x + 4e-6))
        c = cs.validate_film(self.CURVE)
        # speed 5.1 m/s: half way, 7 um; force 1.5 MN: factor 1.1
        self.assertAlmostEqual(cs.film_thickness(c, 5.1, 1.5e6), 7e-6 * 1.1, delta=1e-18)
        self.assertEqual(cs.film_thickness(c, 10.0, 2e6), 12e-6)

    def test_validation(self):
        for bad, msg in (
                (dict(FILM, b_m_s_per_n=0.0), 'b_m_s_per_n must be above zero'),
                (dict(FILM, a_m=0.0), 'a_m must be'), (dict(FILM, a_m=2e-3), 'a_m must be'),
                (dict(FILM, provenance=''), 'provenance'), (dict(FILM, form='x'), 'form'),
                (dict(FILM, zeroing_force_n=1.0), 'must be null for the form'),
                (dict(FILM, bogus=1), 'unknown keys'),
                (dict(self.CURVE, speed_curve=[{'roll_surface_speed_m_s': 0.0, 'film_m': 1e-6},
                                               {'roll_surface_speed_m_s': 1.0, 'film_m': 2e-6}]),
                 'a point of zero is refused'),
                (dict(self.CURVE, force_modifier=[{'force_n': 1e6, 'factor': 0.0},
                                                  {'force_n': 2e6, 'factor': 1.0}]),
                 'a point of zero is refused'),
                (dict(self.CURVE, speed_curve=[{'roll_surface_speed_m_s': 2.0, 'film_m': 1e-6},
                                               {'roll_surface_speed_m_s': 1.0, 'film_m': 2e-6}]),
                 'increasing'),
                (dict(self.CURVE, speed_curve=[{'roll_surface_speed_m_s': 2.0, 'film_m': 1e-6}]),
                 'a list of 2 to 20 points'),
                (dict(self.CURVE, zeroing_force_n=3e6), 'factor 1 at the zeroing force'),
                (dict(self.CURVE, zeroing_force_n=None), 'zeroing_force_n must be')):
            with self.assertRaises(ValueError) as cm:
                cs.validate_film(bad)
            self.assertIn(msg, str(cm.exception))
            self.assertIn('setup_check.along_coil.bearing_oil_film', str(cm.exception))
        self.assertIsNone(cs.validate_film(None))
        route = [F1, F2]
        ok = cc.validate({'provenance': 'x', 'bearing_oil_film': FILM}, route)
        self.assertEqual(ok['bearing_oil_film']['a_m'], 20e-6)
        self.assertIsNone(ok['bearing_oil_film']['speed_curve'])

    def test_identity_at_run_and_not_extrapolated(self):
        for spec in (FILM, self.CURVE):
            f = cs.validate_film(spec)
            d = cs.film_change(f, 7.0, 2e6)
            self.assertEqual(d(7.0, 2e6), 0.0)
            g = cs.solve_gauge(lambda h: 2e6 - 3e11 * (h - 18e-6), 18e-6, 2e6, 2.3e9, 0.0,
                               30e-6, lambda F: d(7.0, F))
            self.assertEqual((g['status'], g['change_fraction']), ('COMPUTED', 0.0))
        c = cs.validate_film(self.CURVE)
        with self.assertRaises(cs.OutsideCurve):
            cs.film_thickness(c, 0.1, 2e6)
        with self.assertRaises(cs.OutsideCurve):
            cs.film_thickness(c, 5.0, 5e6)
        d = cs.film_change(c, 7.0, 2e6)
        g = cs.solve_gauge(lambda h: 2e6 - 3e11 * (h - 18e-6), 18e-6, 2e6, 2.3e9, 0.0, 30e-6,
                           lambda F: d(0.1, F))
        self.assertEqual(g['status'], 'OUTSIDE_ENTERED_CURVE')
        self.assertIn('not extrapolated', g['reason'])

    def test_sign_the_film_thins_the_strip_as_speed_rises(self):
        """With a force law that has no speed in it (friction held), the gauge without the film
        is the run gauge at every speed and the gauge with it falls as the roll speed rises."""
        h_run, F_run, M = 18e-6, 1.84e6, 2.3e9
        for spec in (FILM, self.CURVE):
            f = cs.validate_film(spec)
            d = cs.film_change(f, 7.6, F_run)
            g = []
            for v in (0.3, 1.0, 3.0, 5.0, 7.6):
                r = cs.solve_gauge(lambda h: F_run - 3e11 * (h - h_run), h_run, F_run, M, 0.0,
                                   30e-6, lambda F, v=v: d(v, F))
                self.assertEqual(r['status'], 'COMPUTED')
                g.append(r['exit_thickness_m'])
                self.assertLessEqual(abs(r['residual_n']), cs.RESIDUAL_FRACTION * F_run)
            self.assertTrue(all(a > b for a, b in zip(g, g[1:])), g)
            self.assertEqual(g[-1], h_run)

    def test_root_finders_verify(self):
        """L3: a bracket that cannot be found has its own status with the side named."""
        g = cs.solve_gauge(lambda h: 1e7, 18e-6, 1e6, 2.3e9, 0.0, 30e-6)
        self.assertEqual(g['status'], 'NOT_FOUND')
        self.assertIn('entry gauge', g['reason'])
        t = cs.solve_tension(lambda T: 2e6 - 1e-3 * T, 38e6, 1e6, 180e6)
        self.assertEqual((t['status'], t['side']), ('NOT_ATTAINABLE_BELOW_FLOW_STRESS',
                                                    'flow_stress'))
        t = cs.solve_tension(lambda T: 5e5 - 1e-3 * T, 38e6, 1e6, 180e6)
        self.assertEqual((t['status'], t['side']), ('NOT_ATTAINABLE_ABOVE_ZERO', 'zero'))
        t = cs.solve_tension(lambda T: 1e6 + 1e-2 * (38e6 - T) + 1e-10 * (38e6 - T) ** 2, 38e6,
                             1.1e6, 180e6)
        self.assertEqual(t['status'], 'FOUND')

        def refuse(h):
            raise ValueError('outside the model')
        self.assertEqual(cs.solve_gauge(refuse, 18e-6, 1e6, 2.3e9, 0.0, 30e-6)['status'],
                         'BITE_REFUSED')


if __name__ == '__main__':
    unittest.main()
