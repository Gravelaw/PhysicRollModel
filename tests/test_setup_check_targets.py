"""Product targets and the missing comparisons of the set-up check (SPEC24 package 6): the
target record, the gauge-tolerance budget per pass, flatness against the product's limits.

Engine fixture: the set-up check demo with the coarse numerics of
``tests/test_band_lengthwise.py``, the quick roll-stack slices of ``tests/test_band_roll_stack.py``,
64 bite cells, no gauge control or drive section, the route cut to the two foil passes F1 and F2
(F2 the pass under study; F1 computed on its own, in this process). One engine run (about 12 s
alone on the development machine); every other test calls ``setup_check.section`` on that result
with an edited case and the F1 sub-state replayed (no further engine run), or the pure helpers of
``physicroll/setup_targets.py`` on hand numbers.

Tolerances (L13): exact equality where the two sides run the same arithmetic in the same order
(the chain with one pass more after, or with its first pass's exit entered as the carry-in;
a replayed sub-state); hand numbers to 1e-12 relative (sums of a few terms); the linear
elasticities against the research's re-solved ones to 1e-3 (the largest difference measured,
SPEC24 package 6: 1.0e-4 at 2 % steps, 1.0e-3 at 5 %); the reassociated carry of the section
identity to 1e-12 relative (a*(p + o) against a*p + a*o: rounding only)."""
import copy
import json
import math
import re
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_products as bpr
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll import setup_targets as stg
from physicroll.band_plain import FORBIDDEN
from tests.test_band_lengthwise import COARSE
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json'
RESEARCH = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'prototypes' / 'phase4-research' / \
    'repo' / 'out'
KEEP = ('F1', 'F2')
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|setup_check\.|_m\b|_pa\b|\[|\]|->')
PCT = re.compile(r'([\d.]+) % of the limit')
R = {}


def fixture():
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in KEEP]
    # Part B (package 7) is the demo's; not run here
    c['setup_check'].update(route_labels=None, per_pass='all', per_pass_workers=1, sensitivity=None)
    return c


def setUpModule():
    states = []
    orig_run, orig_section = sc.run_sub_states, sc.section

    def keep(subs, workers):
        out = orig_run(subs, workers)
        states.extend(copy.deepcopy(out))
        return out

    def keep_forces(case, result, gauge_forces=None):
        R['forces'] = copy.deepcopy(gauge_forces())
        return orig_section(case, result, gauge_forces=gauge_forces)
    with mock.patch.object(sc, 'run_sub_states', keep), \
            mock.patch.object(sc, 'section', keep_forces):
        R['res'] = json.loads(bd.result_json(bd.diagnose(fixture(), path='setup')))
    R['states'] = states


def replay(n=None):
    """A stand-in for ``run_sub_states``: the F1 sub-state of the engine run."""
    def run(subs, workers):
        assert len(subs) <= 1, len(subs)
        return [copy.deepcopy(R['states'][0]) for _ in subs]
    return run


def section(**kw):
    """``setup_check.section`` on the engine result with an edited set-up check (validated as
    ``diagnose`` validates it); the force derivatives of F2 recomputed from the stored ones."""
    c = fixture()
    targets = kw.pop('targets', None)
    dist = kw.pop('disturbances', None)
    product = kw.pop('product', None)
    mutate = kw.pop('mutate', None)
    c['setup_check'].update(targets=targets, disturbances=dist, product=product, **kw)
    if mutate:
        mutate(c)
    eff = bd.validate_case(c)
    with mock.patch.object(sc, 'run_sub_states', replay()):
        return sc.section(eff, R['res'], gauge_forces=lambda: R['forces'])


def rows(sec, code):
    p = next(p for p in sec['passes'] if p['label'].startswith(code))
    return {r['class_id']: r for r in p['rows']}


def gauge_pass(sec, code):
    return next(e for e in sec['gauge_tolerance']['passes'] if e['label'].startswith(code))


def every_row(sec):
    return [r for p in sec['passes'] for r in p['rows']] + sec['route_rows']


# ============================================================================== pure helpers
E = {'entry_thickness': 0.5, 'flow_stress': 1.0, 'friction': 0.4, 'entry_tension': -0.2,
     'exit_tension': -0.1, 'exit_speed': None}
SIZES = {k: None for k in stg.DISTURBANCE_KEYS}
SIZES.update(flow_stress_fraction=0.02, friction_fraction=0.01)


class BudgetArithmeticTests(unittest.TestCase):
    def test_sum_and_rss_on_hand_numbers(self):
        b = stg.pass_budget(E, SIZES, stg.stock_carry(0.05))
        # carried 0.5 * 0.05 = 0.025; hardness 1.0 * 0.02; friction 0.4 * 0.01
        self.assertAlmostEqual(b['sum'], 0.025 + 0.02 + 0.004, delta=1e-15)
        self.assertAlmostEqual(b['rss'], math.sqrt(0.025 ** 2 + 0.02 ** 2 + 0.004 ** 2),
                               delta=1e-15)
        self.assertEqual([t['key'] for t in b['terms']],
                         ['entry_thickness', 'flow_stress', 'friction'])
        self.assertEqual(b['missing'], [])

    def test_the_chain_carries_the_exit_of_the_pass_before(self):
        steps = [{'e': E}, {'e': dict(E, entry_thickness=0.6)}]
        a, b = stg.chain(steps, SIZES, stg.stock_carry(0.05))
        self.assertAlmostEqual(b['carried_in'], 0.6 * a['sum'], delta=1e-15)
        self.assertAlmostEqual(b['sum'], 0.6 * a['sum'] + 0.02 + 0.004, delta=1e-15)
        self.assertAlmostEqual(b['rss'], math.sqrt((0.6 * a['rss']) ** 2 + 0.02 ** 2
                                                   + 0.004 ** 2), delta=1e-15)

    def test_one_pass_more_or_fewer_gives_the_same_numbers(self):
        """L8 identity of the carry rule: a route given with one pass more after a pass, or
        with its first pass left out and that pass's exit entered as the carry-in, gives the
        same numbers exactly (the same arithmetic in the same order)."""
        lf = 0.7
        steps = [{'e': E}, {'e': dict(E, entry_thickness=0.6), 'loop': lf},
                 {'e': dict(E, entry_thickness=0.4, flow_stress=0.9)}]
        full = stg.chain(steps, SIZES, stg.stock_carry(0.05))
        self.assertEqual(stg.chain(steps[:2], SIZES, stg.stock_carry(0.05)), full[:2])
        fewer = stg.chain(steps[1:], SIZES, full[0]['exit'])
        self.assertEqual(fewer, full[1:])
        # nothing stated: exactly zero everywhere
        zero = stg.chain(steps, {k: None for k in SIZES}, stg.stock_carry(None))
        self.assertEqual([(b['sum'], b['rss']) for b in zero], [(0.0, 0.0)] * 3)

    def test_a_pass_without_elasticities_stops_the_chain_until_a_carry_is_stated(self):
        steps = [{'e': E}, {'e': None}, {'e': E}, {'e': E, 'carry_in': stg.stock_carry(0.01)}]
        out = stg.chain(steps, SIZES, stg.stock_carry(0.05))
        self.assertIsNotNone(out[0])
        self.assertEqual(out[1:3], [None, None])
        self.assertAlmostEqual(out[3]['carried_in'], 0.5 * 0.01, delta=1e-15)

    def test_the_periodic_part_alone_takes_the_loop_and_the_piece(self):
        b = stg.pass_budget(E, SIZES, stg.stock_carry(0.05), 0.5)
        self.assertAlmostEqual(b['exit']['periodic_sum'], 0.5 * 0.02, delta=1e-15)
        self.assertAlmostEqual(b['exit']['other_sum'], 0.025 + 0.004, delta=1e-15)
        t = stg.totals(b['exit'], averaging=0.5, added=0.001)
        self.assertAlmostEqual(t['sum'], 0.5 * 0.01 + 0.029 + 0.001, delta=1e-15)
        # without a loop or a piece the two parts add up to the brief's rule exactly
        plain = stg.pass_budget(E, SIZES, stg.stock_carry(0.05))
        self.assertEqual(stg.totals(plain['exit'])['sum'], plain['sum'])

    def test_a_disturbance_without_its_elasticity_is_named_missing(self):
        b = stg.pass_budget(E, dict(SIZES, exit_speed_fraction=0.1), stg.stock_carry(None))
        self.assertEqual(b['missing'], ['exit_speed_fraction'])

    def test_averaging_factor(self):
        lam = 45.0
        self.assertAlmostEqual(stg.averaging_factor(1e-9, lam), 1.0, delta=1e-15)
        self.assertAlmostEqual(stg.averaging_factor(lam / 2, lam), 2 / math.pi, delta=1e-15)
        self.assertAlmostEqual(stg.averaging_factor(lam, lam), 0.0, delta=1e-15)
        for bad in (0.0, -1.0):
            with self.assertRaises(ValueError):
                stg.averaging_factor(bad, lam)
        self.assertAlmostEqual(stg.wavelength_m(1.0, 260e-6, 18e-6),
                               math.pi * 260 / 18, delta=1e-12)

    def test_absolute_class_at_the_pass_gauge(self):
        """L7: an absolute class (m) over the exit gauge (m) is a share of the gauge."""
        c = {'kind': 'absolute', 'plus_minus': 5e-6}
        self.assertAlmostEqual(sc._limit_fraction(c, 250e-6), 0.02, delta=1e-15)
        self.assertEqual(sc._limit_fraction({'kind': 'relative', 'plus_minus': 0.03}, 1.0), 0.03)

    def test_a_contribution_below_the_accuracy_prints_no_effect(self):
        t = {'key': 'entry_tension', 'elasticity': 0.5 * sc.ELASTICITY_ACCURACY,
             'contribution': 1e-6}
        self.assertEqual(sc.term_words(t), 'entry tension: ' + sc.NO_EFFECT)
        t = {'key': 'flow_stress', 'elasticity': 0.9, 'contribution': 0.018}
        self.assertEqual(sc.term_words(t), 'hardness: 1.8 % of the gauge')

    def test_gauge_loop_credit(self):
        fgc = bd.validate_case(fixture())['foil_gauge_control']
        ctx = type('C', (), {})()
        ctx.case, ctx.loops = {'foil_gauge_control': fgc}, {}
        src = {'exit_speed_m_s': 10.0, 'exit_thickness_m': 18e-6, 'entry_tension_pa': 38e6}
        p = {'label': 'x', 'src': src}
        g = {'dh_dentry_tension_m_per_pa': -2e-14}
        decide = sc._loop_decider(ctx, p, g, 45.0)
        f, info = decide(1e-4)          # a trim of 0.09 MPa, inside 10 % of 38 MPa
        self.assertEqual(info['status'], 'CREDITED')
        self.assertEqual(f, info['magnitude'])
        self.assertAlmostEqual(f, stg.gauge_loop(fgc, None, 10.0, 10.0 / 45.0)['magnitude'],
                               delta=0.0)
        self.assertEqual(decide(0.05)[1]['status'], 'NOT_CREDITED_TRIM_SATURATES')
        self.assertEqual(decide(0.0)[1]['status'], 'NOT_CREDITED_NOTHING_PERIODIC')
        self.assertEqual(sc._loop_decider(ctx, p, g, None)(1e-4)[1]['status'],
                         'NOT_CREDITED_PERIOD_NOT_KNOWN')
        self.assertEqual(sc._loop_decider(ctx, p, {'dh_dentry_tension_m_per_pa': 0.0}, 45.0)(
            1e-4)[1]['status'], 'NOT_CREDITED_NO_TENSION_LEVER')
        ctx.case = {'foil_gauge_control': None}
        self.assertEqual(sc._loop_decider(ctx, p, g, 45.0)(1e-4),
                         (1.0, {'status': 'NO_GAUGE_LOOP_ENTERED'}))


class ClassTests(unittest.TestCase):
    def test_every_thickness_class_note_is_read(self):
        """Every gauge and width band the catalogue's thickness classes name is read; a class
        without a band applies at every gauge."""
        bands = {}
        for p in bpr.products():
            for c in stg.thickness_classes(p.id):
                bands[(p.id, c['name'])] = (c['gauge_band'], c['width_band'], c['judged_by'])
                self.assertIn(c['kind'], ('relative', 'absolute', 'areal'))
                self.assertGreater(c['plus_minus'], 0.0)
        def um(b):
            return None if b is None else (round(b['low_m'] * 1e6, 3), None if b[
                'high_m'] is None else round(b['high_m'] * 1e6, 3), b['low_open'])
        expect = {
            ('capacitor_anode_foil_high_voltage', 'above 50 to 150 µm; GB/T 3615 Table 2'):
                ((50.0, 150.0, True), None, 'by_weight'),
            ('capacitor_cathode_foil', 'above 50 µm'): ((50.0, None, True), None, 'not_stated'),
            ('brazing_sheet_tube', '0.25 mm and below, 450 to 900 mm wide'):
                ((0.0, 250.0, False), (450000.0, 900000.0, True), 'not_stated'),
            ('can_body_stock', 'producer, above 0.0130 to 0.0200 in, printed ±0.0003 in'):
                ((330.2, 508.0, True), None, 'local'),
            ('household_foil', 'lot average 3 to 10 t'): (None, None, 'average'),
            ('converter_foil', 'GB/T 22647-2008, local'): (None, None, 'local'),
            ('pharma_strip_pack_foil', 'foil, and foil plus laminate; IS 16011 clause 13.1'):
                (None, None, 'by_weight'),
        }
        for k, want in expect.items():
            g, w, jb = bands[k]
            self.assertEqual((um(g), um(w), jb), want, k)
        self.assertTrue(stg.in_band(50e-6, {'low_m': 15e-6, 'high_m': 50e-6, 'low_open': False}))
        self.assertFalse(stg.in_band(50e-6, {'low_m': 50e-6, 'high_m': 150e-6,
                                             'low_open': True}))

    def test_flatness_conditions(self):
        got = {(c['unit'], c['condition']) for c in stg.flatness_classes('can_body_stock')}
        self.assertTrue({('I_units', 'off_line_levelled'), ('I_units', 'off_line_unlevelled'),
                         ('I_units', 'on_line_under_tension'), ('m', 'not_stated')} <= got)
        self.assertEqual([c['condition'] for c in stg.flatness_classes('pharma_blister_lidding')],
                         ['in_mill'])

    def test_products_with_a_gauge_row_and_a_flatness_comparison(self):
        """Register level: which of the 29 products get a thickness row, a flatness row with
        an I-unit limit and a flatness row "in another unit" (the hand-back counts)."""
        gauge = [p.id for p in bpr.products()
                 if any(c['kind'] in ('relative', 'absolute') for c in
                        stg.thickness_classes(p.id))]
        flat_i = [p.id for p in bpr.products()
                  if any(c['unit'] == 'I_units' and c['condition'] != 'off_line_levelled'
                         for c in stg.flatness_classes(p.id))]
        other = [p.id for p in bpr.products() if stg.flatness_classes(p.id) and p.id not in
                 flat_i]
        # 25 of the first 27; SPEC29 package 8 adds plain capacitor foil (its ±6 % at 5 µm and
        # below); aseptic carton foil has no published thickness limit
        self.assertEqual(len(gauge), 26)
        self.assertIn('plain_capacitor_foil', gauge)
        self.assertNotIn('aseptic_carton_foil', gauge)
        self.assertEqual(sorted(flat_i), ['can_body_stock', 'hvac_fin_stock', 'litho_sheet',
                                          'pharma_blister_lidding'])
        self.assertEqual(sorted(other), ['battery_carbon_coated_base_foil',
                                         'battery_collector_foil', 'can_end_stock',
                                         'closure_sheet'])

    def test_no_comparison_waits_for_a_later_version(self):
        self.assertNotIn('COMPARISON_NOT_IN_THIS_VERSION', rr.ROW_STATUSES)
        self.assertNotIn('WAITING_FOR_PACKAGE_6', rr.ROW_STATUSES)
        for p in bpr.products():
            for r in rr.register(p.id):
                self.assertNotIn('COMPARISON_NOT_IN_THIS_VERSION', r['statuses_allowed'])
        self.assertEqual(rr.PATHS_FROM_LATER_PACKAGES, {})


class ValidationTests(unittest.TestCase):
    def check(self, text, **kw):
        c = fixture()
        c['setup_check'].update(kw)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        tt = {'kind': 'relative', 'plus_minus': 0.03, 'judged_by': 'local', 'provenance': 'x'}
        self.check('setup_check.disturbances.friction_fraction must be null or a share',
                   disturbances={'friction_fraction': 0.0})
        self.check('setup_check.disturbances.friction_fraction must be null or a share',
                   disturbances={'friction_fraction': 0.6})
        self.check('setup_check.disturbances has unknown keys', disturbances={'oil': 0.1})
        self.check('setup_check.targets.weighed_piece_length_m must be > 0',
                   targets={'weighed_piece_length_m': 0.0})
        self.check('setup_check.targets.thickness_tolerance.plus_minus must be > 0',
                   targets={'thickness_tolerance': dict(tt, plus_minus=0.0)})
        self.check('setup_check.targets.thickness_tolerance.kind must be one of',
                   targets={'thickness_tolerance': dict(tt, kind='spot')})
        self.check('setup_check.targets.thickness_tolerance.judged_by must be one of',
                   targets={'thickness_tolerance': dict(tt, judged_by='visual')})
        self.check('setup_check.targets.thickness_tolerance.provenance must be given',
                   targets={'thickness_tolerance': {k: v for k, v in tt.items()
                                                    if k != 'provenance'}})
        self.check('setup_check.targets.thickness_class must name a tolerance class',
                   targets={'thickness_class': 'no such class'})
        self.check('setup_check.targets.thickness_class must be null when',
                   targets={'thickness_class': 'ordinary', 'thickness_tolerance': tt})
        self.check('setup_check.targets.flatness_limit.measured_as must be one of',
                   targets={'flatness_limit': {'value_i_units': 10, 'measured_as': 'x',
                                               'provenance': 'x'}})
        self.check('setup_check.targets.flatness_limit.value_i_units must be > 0',
                   targets={'flatness_limit': {'value_i_units': 0, 'measured_as': 'in_mill',
                                               'provenance': 'x'}})
        self.check('setup_check.targets.pinhole_standard must be one of',
                   targets={'pinhole_standard': 'x'})
        self.check('setup_check.targets.confirmed must be true or false',
                   targets={'confirmed': 'yes'})
        self.check('setup_check.targets has unknown keys', targets={'flatness': 1})

    def test_normalised(self):
        c = fixture()
        c['setup_check'].update(targets={}, disturbances={})
        s = bd.validate_case(c)['setup_check']
        self.assertEqual(set(s['targets']), set(stg.TARGET_KEYS))
        self.assertIs(s['targets']['confirmed'], False)
        self.assertEqual(set(s['disturbances']), set(stg.DISTURBANCE_KEYS) | {'provenance'})


# ============================================================================== the section
class SectionTests(unittest.TestCase):
    def test_engine_result_rows(self):
        s = R['res']['setup_check']
        self.assertNotIn('COMPARISON_NOT_IN_THIS_VERSION', s['status_counts'])
        f2 = rows(s, 'F2')
        self.assertIn(f2['thickness']['status'], sc.MARGIN_STATUSES)
        self.assertEqual(f2['thickness']['limit_origin'], 'published')
        self.assertEqual(f2['flatness']['status'], 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED')
        self.assertIn('wave height', f2['flatness']['sentence'])
        self.assertEqual(f2['off_gauge_speed_change']['status'], 'NOT_ASSESSED_NEEDS_YOUR_VALUE')
        f1 = rows(s, 'F1')
        self.assertEqual(f1['thickness']['status'], 'NO_PUBLISHED_LIMIT')
        self.assertEqual(f1['thickness']['computed_from'], 'setup_lean')
        g = s['gauge_tolerance']
        st = {d['key']: d['status'] for d in g['disturbances']}
        self.assertEqual(st['flow_stress_fraction'], 'TYPICAL_SIZE_FROM_THE_LITERATURE')
        self.assertEqual(st['stock_thickness_fraction'], 'TYPICAL_SIZE_FROM_THE_LITERATURE')
        self.assertEqual(st['friction_fraction'], 'NOT_ASSESSED_NEEDS_YOUR_VALUE')
        self.assertEqual(st['entry_thickness_fraction'], 'CARRIED_FROM_THE_PASS_BEFORE')
        hard = next(d for d in g['disturbances'] if d['key'] == 'flow_stress_fraction')
        self.assertEqual((hard['sources'], hard['read_tag']), (['TM-LC18'], 'VP'))
        for t in sc.all_sentences(s) + sc.gauge_words(s):
            self.assertIsNone(BAD_WORDS.search(t), t)
            for w in FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)
            for m in PCT.finditer(t):
                self.assertLessEqual(float(m.group(1)), 100.0, t)
        sent = f2['thickness']['sentence']
        for words in ('if every stated disturbance acts at once in the worst direction',
                      'if they are independent', 'not a prediction of the mill',
                      'Not counted, as no typical size is published', 'with the gap open',
                      'read as a local limit'):
            self.assertIn(words, sent)
        json.dumps(s, allow_nan=False)

    def test_the_chain_reads_each_pass_and_carries_f1(self):
        s = R['res']['setup_check']
        f1, f2 = gauge_pass(s, 'F1'), gauge_pass(s, 'F2')
        for est in ('gap_open', 'rolls_touch'):
            b1, b2 = f1['budgets'][est], f2['budgets'][est]
            carried = next(t for t in b2['terms'] if t['key'] == 'entry_thickness')
            self.assertAlmostEqual(carried['contribution'],
                                   abs(f2['elasticities'][est]['entry_thickness']) * b1['sum'],
                                   delta=1e-15)
        # the section recomputed with the replayed F1 state equals the engine's own
        again = section()
        self.assertEqual(again['gauge_tolerance']['passes'], s['gauge_tolerance']['passes'])

    def test_one_pass_more_after_leaves_a_pass_unchanged(self):
        """The section on the route F1 alone gives F1 the numbers of the route F1, F2 exactly;
        F2 alone with F1's exit entered as the stock gives F2's numbers (sum; reassociated
        carry: rounding only, 1e-12 relative)."""
        full = R['res']['setup_check']
        f1_full = gauge_pass(full, 'F1')
        alone = section(route_labels=[fixture()['schedule'][0]['label']])
        self.assertEqual(gauge_pass(alone, 'F1')['budgets'], f1_full['budgets'])
        f1_exit = f1_full['budgets']['gap_open']['sum']
        f2_only = section(route_labels=[fixture()['schedule'][1]['label']],
                          disturbances={'stock_thickness_fraction': f1_exit})
        a = gauge_pass(f2_only, 'F2')['budgets']['gap_open']['sum']
        b = gauge_pass(full, 'F2')['budgets']['gap_open']['sum']
        self.assertAlmostEqual(a, b, delta=1e-12 * b)

    def test_entered_confirmed_and_catalogue_targets(self):
        tt = {'kind': 'relative', 'plus_minus': 0.08, 'judged_by': 'local',
              'provenance': 'test: an entered tolerance'}
        ent = section(targets={'thickness_tolerance': tt})
        r = rows(ent, 'F2')['thickness']
        self.assertEqual((r['limit_origin'], r['limit']), ('entered', 0.08))
        self.assertIn('entered by you', r['sentence'])
        self.assertEqual({t['origin'] for t in ent['targets_used']
                          if t['class'] == 'thickness'}, {'entered'})
        conf = section(targets={'confirmed': True})
        self.assertEqual({t['origin'] for t in conf['targets_used']},
                         {'catalogue_confirmed'})
        self.assertIn('which you marked as your target',
                      rows(conf, 'F2')['thickness']['sentence'])
        cat = section(targets=None)
        self.assertEqual({t['origin'] for t in cat['targets_used']}, {'catalogue'})
        for sec in (ent, conf, cat):
            for t in sc.all_sentences(sec) + sc.gauge_words(sec):
                self.assertIsNone(BAD_WORDS.search(t), t)
                for w in FORBIDDEN:
                    self.assertNotIn(w, t.lower(), t)
        ordinary = section(targets={'thickness_class': 'ordinary'})
        self.assertEqual(rows(ordinary, 'F2')['thickness']['limit'], 0.05)
        used = {t['name']: t['status'] for t in ordinary['targets_used']
                if t['class'] == 'thickness'}
        self.assertEqual(used['GB/T 33143 ultra-high precision (catalogue)'], 'NOT_SELECTED')
        # T/ZZB 1203's thickness class is for 10 to 16 µm, the areal weight is another unit
        self.assertEqual(used['thickness, of nominal; T/ZZB 1203-2019 clause 6.3.1 (10 to 16 '
                              'µm)'], 'NOT_SELECTED')
        self.assertEqual({t['name']: t['status'] for t in cat['targets_used']
                          if t['class'] == 'thickness'}[
            'thickness, of nominal; T/ZZB 1203-2019 clause 6.3.1 (10 to 16 µm)'],
            'NOT_AT_THIS_GAUGE')

    def test_by_weight_with_and_without_the_piece(self):
        anode = section(product='capacitor_anode_foil_high_voltage')
        r = rows(anode, 'F2')['thickness']
        self.assertIn('counted at full size (an upper bound)', r['sentence'])
        piece = section(product='capacitor_anode_foil_high_voltage',
                        targets={'weighed_piece_length_m': 0.1})
        r2 = rows(piece, 'F2')['thickness']
        lam = gauge_pass(piece, 'F2')['wavelength_m']
        self.assertAlmostEqual(r2['judged_how']['averaging_factor'],
                               stg.averaging_factor(0.1, lam), delta=0.0)
        self.assertIn('the mean keeps', r2['sentence'])
        strip = section(product='pharma_strip_pack_foil')
        self.assertEqual(rows(strip, 'F2')['thickness']['judged_how']['piece_length_m'],
                         math.sqrt(0.01))

    def test_flatness_against_each_condition(self):
        def lim(cond, value=1e4):
            return {'flatness_limit': {'value_i_units': value, 'measured_as': cond,
                                       'provenance': 'test'}}
        words = {'in_mill': 'measured in the mill', 'on_line_under_tension': 'on-line',
                 'off_line_unlevelled': 'may relax'}
        for cond, w in words.items():
            r = rows(section(targets=lim(cond)), 'F2')['flatness']
            self.assertIn(r['status'], sc.MARGIN_STATUSES, cond)
            self.assertIsNone(BAD_WORDS.search(r['sentence']), r['sentence'])
            for f in FORBIDDEN:
                self.assertNotIn(f, r['sentence'].lower(), r['sentence'])
            self.assertIn(w, r['sentence'], cond)
            self.assertEqual(r['limit_origin'], 'entered')
        r = rows(section(targets=lim('off_line_levelled')), 'F2')['flatness']
        self.assertEqual(r['status'], 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED')
        self.assertIn('levelling is not modelled', r['sentence'])
        tight = rows(section(targets=lim('in_mill', 1.0)), 'F2')['flatness']
        self.assertIn(tight['status'], ('OUTSIDE_LIMIT', 'OUTSIDE_FOR_EVERY_ESTIMATE'))
        r = rows(section(product='can_body_stock'), 'F2')['flatness']
        self.assertIn(r['flatness_class'], ('on-line under strip tension, 95 % of readings',
                                            'off-line without levelling'))
        self.assertIn('not a statistic of readings', r['sentence'])
        self.assertIn('not the whole flatness of the strip', r['sentence'])

    def test_a_doubled_last_pass_is_not_compared(self):
        def doubled(c):
            c['material']['final_pass_doubled'] = True
        s = section(mutate=doubled)
        self.assertEqual([p['label'][:2] for p in s['passes']], ['F1'])
        self.assertEqual(rows(s, 'F1')['thickness']['status'], 'NOT_ASSESSABLE')
        self.assertIn('after the doubled last pass', rows(s, 'F1')['thickness']['sentence'])

    def test_a_stated_speed_change_is_compared(self):
        s = section(disturbances={'exit_speed_fraction': 0.1})
        r = rows(s, 'F2')['off_gauge_speed_change']
        self.assertIn(r['status'], sc.MARGIN_STATUSES)
        el = gauge_pass(s, 'F2')['elasticities']['gap_open']['exit_speed']
        self.assertIn(abs(el) * 0.1, [e['value'] for e in r['estimates'] or [r]])
        self.assertIn('placeholder law of friction against speed', r['sentence'])
        self.assertEqual(rows(s, 'F1')['off_gauge_speed_change']['status'],
                         'NO_PUBLISHED_LIMIT')

    def test_every_row_status_is_allowed_by_the_register(self):
        for kw in ({}, {'product': 'can_body_stock'},
                   {'disturbances': {'exit_speed_fraction': 0.1}}):
            s = section(**kw)
            pid = kw.get('product') or 'battery_collector_foil'
            allowed = {r['id']: r['statuses_allowed'] for r in rr.register(pid)}
            for r in every_row(s):
                self.assertIn(r['status'], allowed[r['class_id']], (pid, r['class_id']))


class DemoTests(unittest.TestCase):
    """The committed demo (the mill-data route S1 to F2): its F2 elasticities against the
    research's re-solved ones, and the planner's worked budget (SPEC24 section 0 item 11)
    recomputed from them."""

    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(DEMO.read_text(encoding='utf-8'))['setup_check']

    def test_elasticities_equal_the_re_solved_ones_to_the_third_digit(self):
        names = {'entry_thickness': 'entry_thickness_m', 'flow_stress': 'mean_flow_stress_pa',
                 'friction': 'friction_coefficient', 'entry_tension': 'entry_tension_pa',
                 'exit_tension': 'exit_tension_pa'}
        for code in ('F1', 'F2'):
            res = json.loads((RESEARCH / f'p05_{code}.json').read_text(encoding='utf-8'))
            e = gauge_pass(self.s, code)['elasticities']['gap_open']
            for k, inp in names.items():
                ref = next(r['elasticity_gauge'] for r in res['rows'] if r['input'] == inp
                           and r['hold'] == 'position_open_gap' and r['step'] == 0.02)
                self.assertAlmostEqual(e[k], ref, delta=1e-3, msg=(code, k))

    def test_the_planners_worked_budget(self):
        """Hardness 2 % on F2 and carried from F1 only: 2.87 % / 1.77 % summed, 2.11 % / 1.36 %
        root-sum-square (g01_budget.out), from the demo's own elasticities."""
        f1, f2 = gauge_pass(self.s, 'F1'), gauge_pass(self.s, 'F2')
        sizes = {k: None for k in stg.DISTURBANCE_KEYS}
        sizes['flow_stress_fraction'] = 0.02
        got = {}
        for est in ('gap_open', 'rolls_touch'):
            out = stg.chain([{'e': f1['elasticities'][est]}, {'e': f2['elasticities'][est]}],
                            sizes, stg.stock_carry(None))
            got[est] = (100 * out[1]['sum'], 100 * out[1]['rss'])
        # the planner's numbers from the re-solved elasticities (third digit, as they agree)
        for est, (s_, r_) in {'gap_open': (2.867, 2.105), 'rolls_touch': (1.768, 1.356)}.items():
            self.assertAlmostEqual(got[est][0], s_, delta=0.003, msg=est)
            self.assertAlmostEqual(got[est][1], r_, delta=0.003, msg=est)

    def test_the_fifteen_rows_have_their_result(self):
        self.assertNotIn('COMPARISON_NOT_IN_THIS_VERSION', self.s['status_counts'])
        self.assertEqual(self.s['status_counts'].get('NOT_ASSESSED_NEEDS_YOUR_VALUE'), 5)
        self.assertEqual(self.s['weakest']['class_id'], 'reel_tension_exit')


if __name__ == '__main__':
    unittest.main()
