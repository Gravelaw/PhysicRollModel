"""Speed made to act (SPEC24 package 8): the settings that act through the oil film run at
friction ends, the speed term of the gauge budget from re-solved states.

Two engine fixtures, both the set-up check demo with the coarse numerics of
``tests/test_band_lengthwise``, no roll stack (the speed term reads the gap-open response), 64 bite
cells, no gauge control or drive section, and the route cut to F1 (50 -> 30 um, 13 m/s) as the
pass under study, with the exit speed as the one setting and two workers (at most two processes):
(1) friction as entered: the base, the accuracy state, four stencil states with friction held,
four at the placeholder law's end and at most four window checks (14 states), then one state in
this process at the placeholder end with the speed not moved (the identity, L8); (2) the
load-sharing law with a computed friction and an edge heater: three ends (the law's fixed point,
friction held, the placeholder law), the base at the table's own fixed-point tolerance (21
states). About 36 s alone on the development machine (Python 3.13; 41 s on 3.11); every other
test reads these results or calls the pure parts of ``setup_sensitivity`` with stated windows.
The full demo is not run here. With a placeholder law computed friction the F1 pass has no roll
gap (the closure gives 0.062, beyond the foil model), so the computed-friction fixture uses the
load-sharing law; the placeholder wording of that sentence is tested on stated values.

Tolerances (L13): the research's force elasticity to speed at the placeholder slope on F1 (P4R
3.4: -1.14) is met within the method's linearity tolerance (15 %); the fixture's own figures are
pinned to 1e-3 relative (package 7 measured below 1e-6 between two coarse runs with the solver
tolerances tightened tenfold). The chatter scan's friction is compared exactly with the committed
mill-data result (the same arithmetic in the same order). The roll-force cell and the speed term
of the budget come from the same states and are compared within the roll force's measured
accuracy (``speed_terms[].ends[].agrees_with_force_margin_cell``). A declared missing link holds
within four floating-point spacings (the 1-spacing pair is the one measured on fixture 2 before
the review)."""
import copy
import json
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import foil_gauge
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll import setup_sensitivity as ss
from physicroll.band_plain import FORBIDDEN
from tests.test_band_lengthwise import COARSE

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
MILL = ROOT / 'scenarios' / 'band_diagnosis_mill_data.json'
MILL_RESULT = ROOT / 'artifacts' / 'band_diagnosis' / 'mill-data-demo.result.json'
VERIFY = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh'
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|setup_check\.|_m\b|_pa\b|\[|\]|->|'
                       r'[A-Z]{3,}_[A-Z_]+')
# A2: no sentence presents the two ends as bracketing what a mill does
BRACKET = re.compile(r'\b(bracket\w*|(?<!not )bound\w*|enclos\w*|envelope|between the two ends|'
                     r'from friction held to|range of the mill)\b', re.I)
RESEARCH_F1 = -1.14                    # P4R 3.4: force elasticity to speed, placeholder slope
PINNED_F1 = (-1.1429, -1.1434)         # the fixture's own (small step, large step)
PINNED_DMU_DU = -0.0016394             # d mu/du of the placeholder law on F1 (per m/s)


LOAD_SHARING = {'mu_b': 0.09, 'mu_v': 0.008, 'lambda0': 1.0, 'model': 'load_sharing_curve',
                'contact_friction': 0.04}
HEATERS = {'heaters': [{'start_m': 0.0, 'end_m': 0.1, 'power_w': 1000.0}],
           'provenance': 'test: one edge heater'}
# the 1-spacing pair measured on the computed-friction fixture at the default fixed-point
# tolerance (strip exit temperature against the exit speed, friction held; before the review)
ROUNDING_PAIR = (333.0136572080038, 333.01365720800374)


def fixture(workers=2, computed=False):
    """The coarse F1 fixture without the roll stack (the speed term reads the gap-open response
    only); ``computed``: the load-sharing law with a computed friction and an edge heater."""
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack'] = None
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].startswith('F1')]
    for k in sc.SUB_PASS_KEYS:
        c['pass'][k] = c['schedule'][0][k]
    c['setup_check'].update(route_labels=None, per_pass='all',
                            sensitivity={'settings': ['exit_speed'], 'workers': workers})
    if computed:
        c['tribology'].update(friction_closure=dict(LOAD_SHARING), use_computed_friction=True)
        c['width_model']['roll_ends'] = copy.deepcopy(HEATERS)
    return c


def _run(computed=False):
    spy = {}
    orig = ss.assemble

    def assemble(mctx, passes, states, **kw):
        out = orig(mctx, passes, states, **kw)
        if kw.get('other_ends', True):
            spy['final'] = (mctx, passes, dict(states))
        return out
    with mock.patch.object(ss, 'assemble', assemble):
        t = time.time()
        r = json.loads(bd.result_json(bd.diagnose(fixture(computed=computed), path='setup',
                                                  lean=True)))
        spy['seconds'] = time.time() - t
    return r, spy


class SpeedEnds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, cls.spy = _run()
        cls.sv = cls.r['setup_check']['sensitivity']
        cls.mctx, cls.passes, cls.states = cls.spy['final']
        cls.ent = next(e for e in cls.passes if e['status'] == 'COMPUTED')
        cls.lab = cls.ent['label']
        lc = cls.ent['_law']
        # the identity state: the placeholder end with the speed not moved (L8)
        cls.job, cls.set_ = ss.end_job(lc, 'placeholder_law', copy.deepcopy(cls.ent['sub']),
                                       ss._BY_NAME['exit_speed'])
        cls.identity = ss.run_states([cls.job], 1)[0]

    def cells(self, cid, end, quantity='margin'):
        return [c for c in self.sv['cells'] if c['setting'] == 'exit_speed'
                and c['class_id'] == cid and c['quantity'] == quantity and c.get('end') == end]

    # ---------------------------------------------------------------- the run
    def test_run_and_state_count(self):
        """Base, accuracy, four stencil states at each of the two ends, at most two window
        checks per end."""
        sv = self.sv
        self.assertEqual(sv['status'], ss.STATUS)
        self.assertEqual(sv['failed_states'], [])
        self.assertLessEqual(sv['state_count'], 2 + 4 + 4 + 2 + 2)
        self.assertGreaterEqual(sv['state_count'], 2 + 4 + 4)
        self.assertEqual(sv['state_count_by_end']['other_ends'] + sv['state_count_by_end'][
            'own_end'], sv['state_count'])
        s = next(x for x in sv['passes'][0]['settings'] if x['name'] == 'exit_speed')
        self.assertEqual(s['ends'], ['friction_held', 'placeholder_law'])
        json.dumps(sv, allow_nan=False)

    # ---------------------------------------------------------------- the shared law
    def test_offset_friction_gives_the_chatter_scan_exactly(self):
        """The extracted law reproduces every friction of the committed mill-data chatter scan
        exactly (same arithmetic, same order); the committed results are unchanged (R.4)."""
        r = json.loads(MILL_RESULT.read_text(encoding='utf-8'))
        case = bd.validate_case(bd.load_case(MILL))
        scan = r['chatter']['speed_consistent']
        law, held = bp.offset_friction_law(case['tribology'], case, ss._BiteView(r['bite']))
        self.assertEqual(held['closure_friction_at_operating_speed'],
                         scan['placeholder_closure_friction_at_operating_speed'])
        self.assertEqual(held['friction_used'], scan['friction_used_at_operating_speed'])
        self.assertGreater(len(scan['scan']), 5)
        for row in scan['scan']:
            mu, raw = law(row['exit_speed_m_s'])
            self.assertEqual(mu, row['friction_coefficient'])
            self.assertEqual(raw, row['placeholder_closure_friction_coefficient'])
        u = case['pass']['exit_speed_m_s']
        self.assertEqual(bp.offset_friction(case['tribology'], case, ss._BiteView(r['bite']), u,
                                            grouped=True), held['friction_used'])

    # ---------------------------------------------------------------- the ends
    def test_speed_cells_carry_two_ends(self):
        """Every exit-speed cell exists at both ends; with friction held the roll force has no
        link (exactly equal states); at the placeholder law it moves, linearly."""
        held = self.cells('mill_force', 'friction_held', 'value')
        law = self.cells('mill_force', 'placeholder_law', 'value')
        self.assertEqual([c['status'] for c in held], ['NO_LINK_IN_MODEL'])
        self.assertTrue(held[0]['exact_zero'])
        self.assertEqual([c['status'] for c in law], ['LINEAR'])
        self.assertLess(law[0]['d_per_unit'][0], 0)       # friction falls with speed
        self.assertIn(ss.FRICTION_LAW, law[0]['words'])
        n_held = len([c for c in self.sv['cells'] if c.get('end') == 'friction_held'])
        n_law = len([c for c in self.sv['cells'] if c.get('end') == 'placeholder_law'])
        self.assertEqual(n_held, n_law)
        self.assertNotIn(ss.LINK_FLAG, self.sv['flags'])

    def test_fixed_end_is_package_7(self):
        """The first end is package 7's cell: assembling the same states without the other end
        gives the same cells exactly."""
        own = ss.assemble(self.mctx, copy.deepcopy(self.passes), self.states, other_ends=False)
        both = [c for c in self.sv['cells'] if c.get('end') == 'friction_held']
        self.assertEqual(len(own['cells']), len(both))
        for a, b in zip(own['cells'], both):
            self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_force_elasticity_at_the_placeholder_end(self):
        """P4R 3.4, F1: force elasticity to speed at the placeholder slope -1.14."""
        t = self.sv['speed_terms'][self.lab]['ends']['placeholder_law']
        el = t['force_elasticity']
        for g, pin in zip(el, PINNED_F1):
            self.assertAlmostEqual(g / pin, 1.0, delta=1e-3)
        self.assertLessEqual(abs(el[0] - RESEARCH_F1), ss.LINEARITY_TOLERANCE * abs(RESEARCH_F1))
        fe = self.sv['pass_statements'][0]['friction_ends']
        self.assertAlmostEqual(fe['laws']['placeholder_law']['dmu_du_per_m_s'] / PINNED_DMU_DU,
                               1.0, delta=1e-3)

    def test_identity_at_the_operating_point(self):
        """L8: at the placeholder end with nothing moved, the friction is exactly the one used,
        the heat-share offset is exactly zero, and every row equals the base state's."""
        self.assertEqual(self.set_['friction_coefficient'], self.ent['_law']['friction_used'])
        self.assertEqual(self.identity['status'], 'COMPUTED')
        heat = self.identity['state']['process']['heating']['operating']
        self.assertEqual(heat['strip_heat_fraction_offset_status'], 'APPLIED')
        self.assertEqual(heat['strip_heat_fraction_offset'], 0.0)
        base = self.states[f'{self.lab}|base']['state']
        self.assertEqual(heat['strip_heat_fraction'],
                         base['process']['heating']['operating']['strip_heat_fraction'])
        a, _ = ss.table_of(self.mctx, self.ent, {f'{self.lab}|x': self.identity}, ('x',),
                           self.job['sub'])
        b, _ = ss.table_of(self.mctx, self.ent, self.states, ('base',), self.ent['sub'])
        self.assertEqual(json.dumps(a['rows'], sort_keys=True),
                         json.dumps(b['rows'], sort_keys=True))

    def test_heat_share_follows_at_the_law_end(self):
        """A moved state at the placeholder end carries the offset share; with friction held it
        keeps the entered share."""
        lab = self.lab
        law = self.states[f'{lab}|exit_speed|placeholder_law|0|1']['state']
        held = self.states[f'{lab}|exit_speed|0|1']['state']
        h = law['process']['heating']['operating']
        self.assertEqual(h['strip_heat_fraction_offset_status'], 'APPLIED')
        self.assertNotEqual(h['strip_heat_fraction_offset'], 0.0)
        self.assertNotIn('strip_heat_fraction_offset', held['process']['heating']['operating'])
        self.assertEqual(held['process']['heating']['operating']['strip_heat_fraction'],
                         self.mctx.case['tribology']['strip_heat_fraction'])

    # ---------------------------------------------------------------- the speed term
    def test_speed_term_agrees_with_the_force_cell(self):
        """The speed term of the budget is the run's own roll-force cell over the budget's gauge
        response; the roll-force margin cell gives the same slope."""
        t = self.sv['speed_terms'][self.lab]
        e = t['ends']['placeholder_law']
        self.assertEqual(e['agrees_with_force_margin_cell']['status'], 'AGREES')
        c = self.cells('mill_force', 'placeholder_law', 'value')[0]
        self.assertEqual(e['dforce_du_n_per_m_s'], c['d_per_unit'][0])
        forces = self.states[f'{self.lab}|base']['state']['setup_gauge_forces']['forces']
        u = self.ent['sub']['pass']['exit_speed_m_s']
        h = self.ent['sub']['pass']['exit_thickness_m']
        g = foil_gauge.gauge_sensitivities(forces, t['mill_modulus_n_m'], 0.0)
        self.assertAlmostEqual(e['elasticities']['gap_open'],
                               g['dh_dfriction_m'] / forces['mu'] * c['d_per_unit'][0] * u / h,
                               delta=1e-12)
        self.assertEqual(t['ends']['friction_held']['status'], 'NO_LINK_IN_MODEL')
        self.assertEqual(t['ends']['friction_held']['elasticities'], {})
        self.assertIn('budget\'s own estimate', t['sentence'])

    def test_speed_change_row(self):
        """Without a size: needs your value, and says where its term will come from. With a
        size: the placeholder end gives the value; the held end gives none and is named; without
        re-solved states the row says that its term is the budget's own estimate."""
        row = next(r for r in self.r['setup_check']['passes'][0]['rows']
                   if r['class_id'] == 'off_gauge_speed_change')
        self.assertEqual(row['status'], 'NOT_ASSESSED_NEEDS_YOUR_VALUE')
        self.assertEqual(row['speed_term_source'], 'resolved_states')
        self.assertIn('re-solved states', row['sentence'])
        reg = next(x for x in self.mctx.per_pass_reg if x['id'] == 'off_gauge_speed_change')
        p = self.mctx.checked[0]
        ctx = copy.copy(self.mctx)
        ctx.gauge = dict(self.mctx.gauge, sizes=dict(self.mctx.gauge['sizes'],
                                                     exit_speed_fraction=0.05))
        ctx.speed_resolved = self.sv['speed_terms']
        got = sc._pass_row(ctx, reg, p, ctx.doubled)
        e = self.sv['speed_terms'][self.lab]['ends']['placeholder_law']['elasticities']
        self.assertAlmostEqual(got['value'], abs(e['gap_open']) * 0.05, delta=1e-15)
        self.assertIsNone(got['estimates'])      # one end with a number, one gauge response
        self.assertIn('placeholder law', got['sentence'])
        self.assertIn('no link from the speed to the roll gap', got['sentence'])
        self.assertIn('not bounds of what the mill does', got['sentence'])
        ctx.speed_resolved = {}
        own = sc._pass_row(ctx, reg, p, ctx.doubled)
        self.assertEqual(own['speed_term_source'], 'budget_own_estimate')
        self.assertIn('budget\'s own estimate', own['sentence'])
        self.assertIn('not re-solved states', own['sentence'])

    # ---------------------------------------------------------------- the words
    def test_line_per_setting_names_each_end(self):
        line = next(x for x in self.sv['setting_windows'] if x['setting'] == 'exit_speed')
        self.assertEqual(line['ends'], ['friction_held', 'placeholder_law'])
        self.assertIn('with friction held, ', line['sentence'])
        self.assertIn('With friction from the tool\'s unfitted placeholder law, ',
                      line['sentence'])
        self.assertEqual(line['sentence'].count('One setting at a time'), 1)
        for st in line['statuses_by_end'].values():
            for x in st:
                self.assertIn(x, ss.WINDOW_STATUSES)

    def test_sentences_plain_and_not_bracketing(self):
        """L2 / R13 and A2: no engine token, null word or bracket; no sentence presents the
        ends as bounds; the ends sentence once per pass says what they are and are not."""
        texts = ss.all_sentences(self.sv) + sc.all_sentences(self.r['setup_check'])
        for t in texts:
            self.assertFalse(BAD_WORDS.search(t), t)
            self.assertFalse(BRACKET.search(t), t)
            for w in FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)
        ps = self.sv['pass_statements'][0]['sentence']
        self.assertEqual(ps.count('a mill can lie outside both ends'), 1)
        self.assertIn('not fitted', ps)
        self.assertIn('steel', ps)
        self.assertIn(ss.NO_SUCH_MEASUREMENT, ps)
        self.assertIn('Friction at this pass is your value 0.03', ps)


class ComputedFriction(unittest.TestCase):
    """The case computes its friction (``use_computed_friction``, the load-sharing law) with an
    edge heater: the case's own end is the law's fixed point, "friction held" and the
    placeholder law are added ends (three ends in one run)."""

    @classmethod
    def setUpClass(cls):
        cls.r, cls.spy = _run(computed=True)
        cls.sv = cls.r['setup_check']['sensitivity']
        cls.mctx, cls.passes, cls.states = cls.spy['final']
        cls.ent = next(e for e in cls.passes if e['status'] == 'COMPUTED')
        cls.lab = cls.ent['label']

    def st(self, *suffix):
        return self.states['|'.join([self.lab] + [str(x) for x in suffix])]['state']

    def test_ends_and_the_own_end(self):
        s = next(x for x in self.sv['passes'][0]['settings'] if x['name'] == 'exit_speed')
        self.assertEqual(s['end'], 'load_sharing_law')
        self.assertEqual(s['ends'], ['load_sharing_law', 'friction_held', 'placeholder_law'])
        line = next(x for x in self.sv['setting_windows'] if x['setting'] == 'exit_speed')
        self.assertEqual(line['ends'], s['ends'])
        self.assertTrue(line['sentence'].count('With friction') == 2)
        self.assertEqual(self.sv['failed_states'], [])
        self.assertNotIn(ss.LINK_FLAG, self.sv['flags'])

    def test_held_end_holds_friction_and_heat_share(self):
        """The added end holds friction (and the heat share) at the base state's values; the
        own end's friction moves with speed (the fixed point)."""
        base = self.st('base')
        mu0 = base['process']['friction']['operating']['used_friction_coefficient']
        share0 = base['process']['heating']['operating']['strip_heat_fraction']
        for k in (0, 1):
            for sign in (1, -1):
                sub, set_ = self.ent['_end_subs'][
                    f'{self.lab}|exit_speed|friction_held|{k}|{sign}']
                self.assertFalse(sub['tribology']['use_computed_friction'])
                self.assertEqual(sub['pass']['friction_coefficient'], mu0)
                h = self.st('exit_speed', 'friction_held', k, sign)
                self.assertEqual(h['process']['heating']['operating']['strip_heat_fraction'],
                                 share0)
                own = self.st('exit_speed', k, sign)
                self.assertNotEqual(own['process']['friction']['operating'][
                    'used_friction_coefficient'], mu0)
        held = [c for c in self.sv['cells'] if c.get('end') == 'friction_held'
                and c['class_id'] == 'mill_force' and c['quantity'] == 'value']
        self.assertEqual([c['status'] for c in held], ['NO_LINK_IN_MODEL'])

    def test_force_against_speed_is_resolved(self):
        """Review item 2: with the fixed point solved at the tightened tolerance in every state
        (the accuracy state once more), the force change over each speed step is above what the
        model resolves, so the own end gives a slope, never "no effect"; the table-to-state
        agreement uses the table's own convergence."""
        c = next(c for c in self.sv['cells'] if c.get('end') == 'load_sharing_law'
                 and c['class_id'] == 'mill_force' and c['quantity'] == 'value')
        self.assertEqual(c['status'], 'LINEAR')
        self.assertGreater(min(abs(x) for x in c['change_per_step']), c['accuracy'])
        self.assertLess(c['d_per_unit'][0], 0)
        tol = bp.FRICTION_FIXED_POINT_TOL
        self.assertAlmostEqual(self.st('base')['process']['friction']['operating']['tolerance'],
                               tol / ss.TIGHTEN_FACTOR, delta=1e-18)
        self.assertAlmostEqual(self.st('tight')['process']['friction']['operating'][
            'tolerance'], tol / ss.TIGHTEN_FACTOR ** 2, delta=1e-18)
        self.assertEqual(self.st('base_default')['process']['friction']['operating'][
            'tolerance'], tol)
        self.assertEqual(self.sv['passes'][0]['table_tolerance_state'], 'COMPUTED')
        for a in self.sv['base_agreement']:
            self.assertEqual(a['status'], 'AGREES', a)
        self.assertIn('fixed point', ' '.join(self.sv['basis']))

    def test_heaters_flag_on_the_law_ends(self):
        law = [c for c in self.sv['cells'] if c.get('end') in ('placeholder_law',)]
        self.assertTrue(law)
        self.assertTrue(all(c.get('flags') == [ss.HEATERS_FLAG] for c in law))
        self.assertIn(ss.HEATERS_FLAG, self.sv['flags'])
        self.assertFalse(any(c.get('flags') for c in self.sv['cells']
                             if c.get('end') == 'friction_held'))

    def test_sentence_for_a_computed_friction(self):
        ps = self.sv['pass_statements'][0]['sentence']
        self.assertIn('Friction at this pass comes from the load-sharing law you entered (', ps)
        self.assertIn('three ends', ps)
        self.assertIn('a mill can lie outside all of them', ps)
        self.assertIn(ss.NO_SUCH_MEASUREMENT, ps)
        for t in ss.all_sentences(self.sv):
            self.assertFalse(BAD_WORDS.search(t), t)
            self.assertFalse(BRACKET.search(t), t)
            for w in FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)


class Pure(unittest.TestCase):
    """Words and flags on stated ends (no engine)."""

    def window(self, status, end, direction='raise'):
        return {'label': 'P', 'pass_name': 'P', 'setting': 'oil_inlet_temperature',
                'direction': direction, 'value': 318.15, 'unit': 'K', 'range': [298.15, 338.15],
                'range_from': 'a search range of 20 K either way', 'friction': None,
                'held': 'one setting at a time, the others held', 'already_outside': [],
                'linear_change': None, 'linear_change_fraction': None, 'ending': None,
                'ending_estimates': [], 'beside': None, 'only_no_effect': False,
                'not_counted': [], 'check': None, 'status': status, 'window_status': status,
                'end': end}

    def setting(self, end):
        s = {'name': 'oil_inlet_temperature', 'kind': 'abs', 'unit': 'K', 'value': 318.15,
             'words': 'the oil inlet temperature', 'steps': [2.0, 5.0], 'steps_si': [2.0, 5.0],
             'end': 'friction_held', 'ends': ['friction_held', 'placeholder_law'],
             'friction': ss.FRICTION_HELD, 'status': 'COMPUTED'}
        return ss.end_setting({'_law': {'heaters': True,
                                        'heat_share': 'OFFSET_FROM_THE_COMPUTED_SHARE'}}, s, end)

    def test_no_link_at_one_end_is_not_a_clean_window(self):
        """Oil temperature: no link with friction held, no margin used up at the law end; the
        line says both, end by end, and the held end keeps its own words."""
        by = [('friction_held', self.window('NO_LINK_IN_MODEL', 'friction_held'),
               self.window('NO_LINK_IN_MODEL', 'friction_held', 'lower')),
              ('placeholder_law', self.window('NO_MARGIN_USED_UP_IN_RANGE', 'placeholder_law'),
               self.window('NO_MARGIN_USED_UP_IN_RANGE', 'placeholder_law', 'lower'))]
        t = ss.ends_sentence(by, {e: self.setting(e) for e in ('friction_held',
                                                              'placeholder_law')})
        held, law = t.split('With friction from')
        self.assertIn('no link', held)
        self.assertIn('says nothing about the mill', held)
        self.assertIn('acts only through friction', held)
        self.assertNotIn('without using up', held)
        self.assertIn('without using up', law)
        self.assertFalse(BAD_WORDS.search(t), t)
        self.assertFalse(BRACKET.search(t), t)

    def test_heaters_flag_and_words(self):
        """L14: with roll-end heaters the computed share does not hold their heat: the law end
        carries the flag and the words; the held end does not."""
        law = self.setting('placeholder_law')
        self.assertEqual(law['flags'], [ss.HEATERS_FLAG])
        self.assertNotIn('flags', self.setting('friction_held') or {})
        c = {'status': 'NO_LINK_IN_MODEL', 'friction': law['friction'],
             'heaters_words': law['heaters_words']}
        self.assertIn(ss.HEATERS_WORDS, ss.cell_words(c, law))
        case = bd.load_case(SCEN)
        self.assertFalse(ss.heaters_entered(bd.validate_case(case)))
        case['width_model']['roll_ends'] = {
            'heaters': [{'start_m': 0.0, 'end_m': 0.1, 'power_w': 1000.0}],
            'provenance': 'test'}
        self.assertTrue(ss.heaters_entered(bd.validate_case(case)))
        held = ss.end_setting({'_law': {'heaters': True,
                                        'heat_share': 'HELD_NO_COMPUTED_SHARE'}},
                              dict(law, end='friction_held'), 'placeholder_law')
        self.assertEqual(held['flags'], [])

    def _fe(self, own='friction_held'):
        ends = ['friction_held', 'placeholder_law'] if own == 'friction_held' else [
            'placeholder_law', 'friction_held']
        return {'ends': ends, 'own_end': own, 'law_status': 'FORMED', 'law_reason': '',
                'friction_used': 0.03, 'heat_share': 'OFFSET_FROM_THE_COMPUTED_SHARE',
                'heaters_entered': True,
                'laws': {'placeholder_law': {'dmu_du_per_m_s': -0.00204}}}

    def test_friction_sentence_entered_and_computed(self):
        """The sentence beside the speed results, with an entered friction and with a computed
        one; both say what the ends are and are not (A2)."""
        m = type('M', (), {'case': {'tribology': {'use_computed_friction': False}}})()
        t = ss.friction_ends_sentence(m, self._fe())
        self.assertTrue(t.startswith('Friction at this pass is your value 0.03; how it changes '
                                     'with speed is not known.'))
        self.assertIn('"friction does not change with speed"', t)
        self.assertIn('"friction changes as the tool\'s unfitted placeholder law" (-0.00204 per '
                      'm/s at this pass)', t)
        m.case = {'tribology': {'use_computed_friction': True}}
        t2 = ss.friction_ends_sentence(m, self._fe('placeholder_law'))
        self.assertTrue(t2.startswith('Friction at this pass comes from the tool\'s unfitted '
                                      'placeholder law (0.03)'))
        for x in (t, t2):
            self.assertIn('not a limit of what the mill does', x)
            self.assertIn('a mill can lie outside both ends', x)
            self.assertIn('edge heaters', x)
            self.assertFalse(BRACKET.search(x), x)
            self.assertFalse(BAD_WORDS.search(x), x)
        fail = dict(self._fe(), law_status='NOT_FORMED', law_reason='no roll-gap result')
        self.assertIn('could not be formed', ss.friction_ends_sentence(m, fail))

    def test_ends_of_a_case(self):
        trib = {'friction_closure': None, 'use_computed_friction': False}
        self.assertEqual(ss.friction_ends({'tribology': trib}),
                         ['friction_held', 'placeholder_law'])
        ls = dict(trib, friction_closure={'model': 'load_sharing_curve'})
        self.assertEqual(ss.friction_ends({'tribology': ls}),
                         ['friction_held', 'placeholder_law', 'load_sharing_law'])
        self.assertEqual(ss.friction_ends({'tribology': dict(ls, use_computed_friction=True)}),
                         ['load_sharing_law', 'friction_held', 'placeholder_law'])
        self.assertEqual(ss.friction_ends({'tribology': None}), ['friction_held'])
        self.assertIsNone(ss.end_tribology({'friction_closure': {'m': 1}},
                                           'placeholder_law')['friction_closure'])

    def test_links_by_end(self):
        for s in rr.FILM_SETTINGS:
            self.assertFalse(rr.linked(s, 'mill_force', end='friction_held'))
            self.assertTrue(rr.linked(s, 'mill_force', end='placeholder_law'))
            self.assertTrue(rr.linked(s, 'fire', end='load_sharing_law'))
        self.assertFalse(rr.linked('exit_speed', 'mill_force',
                                   {'tribology': {'use_computed_friction': True}},
                                   end='friction_held'))

    def test_speed_term_sentence_statuses(self):
        """L2: every end status worded; an elasticity below the budget's accuracy prints the
        words, never a number (L17)."""
        for st in ss.CELL_STATUSES + ('NOT_FORMED',):
            ent = {'pass_name': 'P', 'budget_own_elasticities': {'gap_open': -0.45},
                   'ends': {'placeholder_law': {
                       'words': ss.END_WORDS['placeholder_law'], 'status': st,
                       'dforce_du_n_per_m_s': -2.7e5,
                       'elasticities': {'gap_open': -0.5, 'rolls_touch': 1e-5}}}}
            t = ss.speed_term_sentence(ent)
            self.assertFalse(BAD_WORDS.search(t), t)
            if st == 'LINEAR':
                self.assertIn(sc.NO_EFFECT, t)

    def _link_cell(self, values):
        """One declared-unlinked value cell (exit speed against the strip exit temperature with
        friction held) from stated states: the base value and the four moved values."""
        m = {'bite_model': 'experimental_mattress', 'stack': {}}
        row = {'class_id': 'fire', 'status': 'LIMIT_NOT_ENTERED', 'value': values[0],
               'value_unit': 'K', 'plain_name': 'Strip exit temperature', 'limit': None,
               'limit_origin': 'none'}
        pts = {key: ({'rows': {'P': {'fire': dict(row, value=v)}}, 'markers': {'P': m}}, '')
               for key, v in zip([(0, 1), (0, -1), (1, 1), (1, -1)], values[1:])}
        s = {'name': 'exit_speed', 'steps_si': [0.26, 0.65], 'steps': [0.02, 0.05],
             'end': 'friction_held', 'friction': ss.FRICTION_HELD, 'unit': 'm/s',
             'words': 'the exit speed', 'kind': 'rel'}
        mctx = type('M', (), {'case': {'tribology': {'use_computed_friction': False}}})()
        flags = []
        cells = ss._cells_of(mctx, {'label': 'P'}, s, 'P', 'P', 'fire', row,
                             {'rows': {'P': {'fire': row}}, 'markers': {'P': m}}, pts,
                             {'threshold': 0.5}, False, flags)
        return cells[0], flags

    def test_link_check_within_rounding(self):
        """Review item 1: the measured 1-spacing pair is not exactly equal (the check of
        package 7 flagged the table of links), and now counts as no link; a real change still
        contradicts the table and is flagged."""
        a, b = ROUNDING_PAIR
        self.assertNotEqual(a, b)
        c, flags = self._link_cell([a, b, a, b, a])
        self.assertFalse(c['exact_zero'])
        self.assertEqual(c['status'], 'NO_LINK_IN_MODEL')
        self.assertEqual(c['link_within_rounding']['spacings'], 1.0)
        self.assertNotIn(ss.LINK_FLAG, flags)
        c, flags = self._link_cell([a, a, a, a, a])
        self.assertTrue(c['exact_zero'])
        self.assertNotIn('link_within_rounding', c)
        c, flags = self._link_cell([a, a + 1e-6, a - 1e-6, a + 2e-6, a - 2e-6])
        self.assertTrue(c.get('link_declared_absent_but_changed'))
        self.assertIn(ss.LINK_FLAG, flags)

    def test_verify_helper_lists_this_module(self):
        self.assertRegex(VERIFY.read_text(encoding='utf-8'), r'tests\.test_setup_check_speed\b')


if __name__ == '__main__':
    unittest.main()
