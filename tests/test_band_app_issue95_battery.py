"""Issue 95 rank 9 (items 3A, 3B and 3C of plant-gaps-equipment-automation-downstream.md): "Surface
for coating" (battery collector foil) and "After the mill: final anneal" (annealed products) of the
set-up check: the published rule by hand, which product shows what, the lines the answers choose,
the caveats, the questions with their data sheet, and that nothing else in the result reads the two
blocks."""
import copy
import json
import re
import types
import unittest
from pathlib import Path
from unittest import mock

from physicroll import after_mill as am
from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import setup_check as sc
from tests.test_band_app_issue95_history import screen_strings
from tests.test_setup_check import fixture

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
KEYS = ('surface_for_coating', 'final_anneal')
DEMOS = ('setup_check', 'along_coil', 'setup_check_forces', 'recipe', 'machine_today')
RESULTS = {n: n.replace('_', '-') + '-demo' for n in DEMOS}
ROUGH = 'last_pass_roughness'
IDS = ('corona_treated', 'days_to_coating', 'oil_end_point', 'anneal_temperature', 'anneal_time')
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
SOURCE_ID = re.compile(r'\b(?:PT|GP|BF|P[34]|PK|SS|OD|JA|HX|PQ[FS]|WE)-[A-Z]*\d+|\bRG\d+')
LIMIT_WORDS = re.compile(r'\b(?:within the limit|close to|outside|WITHIN|CLOSE|OUTSIDE)\b')
HAND = {'corona_at_slitter': True, 'time_to_coating_s': 30 * am.DAY_S,
        'oil_distillation_end_point_k': 533.15, 'anneal_temperature_k': 573.15,
        'anneal_time_s': 24 * 3600.0, 'last_pass_roll_roughness_rq_m': 0.1e-6,
        'provenance': 'test'}


def committed(name):
    return json.loads((ART / f'{RESULTS[name]}.result.json').read_text(encoding='utf-8'))


def scenario(name='setup_check'):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json').read_text())


def context(product='battery_collector_foil', temper='H18', width=1.2, roll=0.15e-6,
            strip=0.2e-6, notes=(), gauge=18e-6, doubled=None):
    case = {'material': {'temper': temper, 'final_pass_doubled': doubled}, 'pass': {'width_m': width}, 'notes': list(notes),
            'tribology': None, 'lubrication': {'roll_roughness_rq_m': roll,
                                               'strip_roughness_rq_m': strip}}
    return types.SimpleNamespace(case=case, product_id=product,
                                 checked=[{'src': {'exit_thickness_m': gauge}}])


def anneal(after=None, **kw):
    return am.anneal_section(context(**dict({'product': 'household_foil', 'temper': 'O'}, **kw)),
                             {'after_mill': after})


def coating(after=None, **kw):
    return am.coating_section(context(**kw), {'after_mill': after})


class AnnealRule(unittest.TestCase):
    def test_by_hand(self):
        # 1.2 m, Ra 0.2 um, 20 h: 1.2 / sqrt(4) = 0.6, the upper end; 720 h: 1.2 / 12 = 0.1
        self.assertAlmostEqual(am.anneal_ratio(1.2, 0.2, 20.0), 0.6, places=12)
        self.assertAlmostEqual(am.anneal_ratio(1.2, 0.2, 720.0), 0.1, places=12)
        lo, hi = am.anneal_hours(1.2, 0.2)
        self.assertAlmostEqual(lo, 20.0, places=9)
        self.assertAlmostEqual(hi, 720.0, places=8)

    def test_the_numbers_of_the_note(self):
        for w, ra, t in ((0.5, 0.24, 2.9), (1.0, 0.24, 11.6), (1.5, 0.24, 26.0), (1.6, 0.1, 71)):
            self.assertAlmostEqual(am.anneal_hours(w, ra)[0], t, delta=0.12)

    def test_the_block(self):
        b = anneal()
        self.assertEqual(b['rule_range'], [0.1, 0.6])
        lo, hi = b['time_range']['time_s']
        self.assertAlmostEqual(lo, 20 * 3600.0, places=5)
        self.assertAlmostEqual(hi, 720 * 3600.0, places=4)
        self.assertIn('at least 20 hours, at most 720 hours', b['time_range_sentence'])
        self.assertIsNone(b['temperature'])
        self.assertIsNone(b['time'])

    def test_the_time_beside_the_range(self):
        for h, st, word in ((19.0, 'SHORTER', 'shorter than'), (20.0, 'INSIDE', 'inside'),
                            (720.0, 'INSIDE', 'inside'), (721.0, 'LONGER', 'longer than')):
            t = anneal({'anneal_time_s': h * 3600.0})['time']
            self.assertEqual(t['status'], st, h)
            self.assertIn(word, t['sentence'])
            self.assertAlmostEqual(t['ratio'], 1.2 / (0.2 * h) ** 0.5, places=9)
        t = anneal({'anneal_time_s': 3600.0}, roll=None, strip=None)['time']
        self.assertEqual((t['status'], t['ratio']), ('NO_RANGE', None))

    def test_the_temperature_beside_the_end_point(self):
        def at(t, end=573.15):
            return anneal({'anneal_temperature_k': t, 'oil_distillation_end_point_k': end})[
                'temperature']
        x = at(553.15)                                       # the 80 um example that failed
        self.assertEqual(x['status'], 'BELOW_THE_END_POINT')
        self.assertIn('280 °C is below the 300 °C', x['sentence'])
        self.assertEqual(at(573.15)['status'], 'AT_OR_ABOVE_THE_END_POINT')
        self.assertEqual(at(673.15)['status'], 'AT_OR_ABOVE_THE_END_POINT')
        self.assertEqual(at(674.15)['status'], 'MORE_THAN_100_K_ABOVE')
        for one in ('anneal_temperature_k', 'oil_distillation_end_point_k'):
            self.assertEqual(anneal({one: 550.0})['temperature']['status'], 'ONE_NOT_ENTERED')

    def test_which_roughness(self):
        self.assertEqual(anneal()['time_range']['roughness_from'], 'STRIP_ROUGHNESS')
        r = anneal(strip=None)['time_range']
        self.assertEqual((r['roughness_from'], r['roughness_m']), ('ROLL_ROUGHNESS', 0.15e-6))
        b = anneal(strip=None, roll=None)
        self.assertIsNone(b['time_range'])
        self.assertEqual(b['time_range_sentence'], am.ANNEAL_MISSING)
        note = 'Band app: value origins; anything not named here was entered. Preset values: x'
        keys = {'lubrication.strip_roughness_rq_m': 'preset',
                'lubrication.roll_roughness_rq_m': 'preset', 'pass.width_m': 'preset'}
        with mock.patch.object(bpl, 'value_origins', lambda c: keys):
            self.assertIsNone(anneal(notes=[note])['time_range'])
            self.assertEqual(coating(notes=[note])['roughness']['status'], 'NOT_ENTERED')
        with mock.patch.object(bpl, 'value_origins', lambda c: {'pass.width_m': 'preset'}):
            r = anneal(notes=[note])['time_range']
        self.assertEqual(r['width_from'], 'STARTING_POINT')
        self.assertIn('the starting point\'s width, not yours', r['sentence'])

    def test_beyond_the_examples_is_said(self):
        self.assertEqual(anneal()['time_range']['not_in_the_examples'], [])
        r = anneal(width=1.8, strip=0.4e-6, gauge=200e-6)['time_range']
        self.assertEqual(r['not_in_the_examples'], ['gauge', 'width', 'roughness'])
        self.assertIn('lie beyond them', r['examples_sentence'])

    def test_caveats_always_there(self):
        for b in (anneal(), anneal(strip=None, roll=None), anneal(HAND)):
            for word in ('one patent', 'machine translation', 'tables missing',
                         'Not a furnace recipe', 'does not compute how the coil heats up'):
                self.assertIn(word, b['caveat'])
            self.assertFalse(b['counted_in_the_table'])


class WhichProducts(unittest.TestCase):
    def test_annealed(self):
        for t in ('O', 'o', 'soft', 'Soft', 'dead-soft', ' annealed '):
            self.assertEqual(am.annealed('household_foil', t), 'ENTERED_TEMPER', t)
            self.assertEqual(am.annealed(None, t), 'ENTERED_TEMPER', t)
        for t in ('H18', 'H19', 'hard', 'H0'):
            self.assertIsNone(am.annealed('household_foil', t), t)
        # partly annealed: none before the judgement on tempers, the short form since
        self.assertEqual(am.annealed('household_foil', 'H22'), 'ENTERED_PARTIAL_TEMPER')
        for t in (None, '', '  '):
            self.assertEqual(am.annealed('household_foil', t), 'CATALOGUE')
            self.assertIsNone(am.annealed('pharma_blister_foil', t))
            self.assertIsNone(am.annealed(None, t))
        for p in am.BATTERY:
            for t in ('O', None, 'H18', 'H24', 'partly annealed'):
                self.assertIsNone(am.annealed(p, t))

    def test_the_temper_table(self):
        soft, partial = 'ENTERED_TEMPER', 'ENTERED_PARTIAL_TEMPER'
        for t, want in (('O', soft), ('soft', soft), ('H22', partial), ('H24', partial),
                        ('H26', partial), ('H28', partial), ('H21', partial), ('h24', partial),
                        ('H-24', partial), ('H241', partial), ('partly annealed', partial),
                        ('Partially annealed', partial), ('H14', None), ('H18', None),
                        ('H19', None), ('H32', None), ('H48', None), ('H2', None), ('H20', None),
                        ('H29', None), ('H2411', None), ('hard', None), ('semi-hard', None)):
            for product in ('household_foil', 'hvac_fin_stock', None):
                with self.subTest(temper=t, product=product):
                    self.assertEqual(am.annealed(product, t), want)
                    b = anneal(product=product, temper=t)
                    self.assertEqual(b and b['form'], {soft: 'FULL', partial: 'SHORT'}.get(want))
        # none entered: soft only, soft or partly annealed only, and with a hard temper too
        for product, want in (('household_foil', 'CATALOGUE'),
                              ('hvac_fin_stock', 'CATALOGUE_PARTIAL'),
                              ('brazing_sheet_tube', None)):
            self.assertEqual(am.annealed(product, None), want)

    def test_the_products_of_soft_or_partly_annealed_tempers_only(self):
        self.assertEqual(am.always_partly_annealed(),
                         ('container_foil_wrinkle_wall', 'container_foil_smooth_wall',
                          'hvac_fin_stock'))

    def test_why_it_is_shown(self):
        def why(product, temper):
            return anneal(product=product, temper=temper)['annealed_sentence']
        self.assertEqual(why('household_foil', 'O'), 'Shown because the temper entered is O: the '
                         'coil is annealed soft after the last pass.')
        self.assertEqual(why('household_foil', None), 'Shown because the catalogue lists this '
                         'product in the soft temper only.')
        self.assertIn('in short form because the temper entered is H24. An H2 temper is rolled '
                      'harder than wanted', why('hvac_fin_stock', 'H24'))
        self.assertIn('is partly annealed: the coil is annealed part of the way',
                      why('hvac_fin_stock', 'partly annealed'))
        s = why('hvac_fin_stock', None)
        self.assertIn('(O, H22, H24, H26)', s)
        self.assertIn('Enter the temper O', s)
        s = why('container_foil_wrinkle_wall', None)
        self.assertIn('(H21, H22, H24)', s)
        self.assertNotIn('Enter the temper O', s)

    def test_the_products_of_the_soft_temper_only(self):
        ids = am.always_annealed()
        self.assertEqual(len(ids), 12)
        for p in ('household_foil', 'converter_foil', 'battery_pouch_laminate_foil',
                  'transformer_strip', 'pharma_cold_form_foil'):
            self.assertIn(p, ids)
        for p in bprod.products():
            if p.id in ids:
                self.assertTrue(all(am.is_soft(t.name) for t in p.tempers))

    def test_absent_where_it_does_not_apply(self):
        self.assertIsNone(coating(product='household_foil'))
        self.assertIsNone(coating(product=None))
        self.assertIsNone(anneal(product='battery_collector_foil'))
        self.assertIsNone(anneal(temper='H18'))
        for name in DEMOS:                        # hard battery foil: no anneal block at all
            s = committed(name)['setup_check']
            self.assertNotIn('final_anneal', s)
            self.assertEqual(s['surface_for_coating']['status'], am.STATUS)


class ShortForm(unittest.TestCase):
    """A partly annealed temper: the temperature and the published facts, nothing on the time."""

    def short(self, after=None, **kw):
        return anneal(after, **dict({'product': 'hvac_fin_stock', 'temper': 'H24'}, **kw))

    def test_no_time_range_and_no_time_verdict(self):
        for after in (None, HAND, {'anneal_time_s': 3600.0}):
            b = self.short(after)
            self.assertEqual([b[k] for k in ('time_range', 'time', 'rule_sentence', 'rule_range')],
                             [None] * 4)
            self.assertEqual(b['time_range_sentence'], am.NO_RANGE_SHORT)
            self.assertIn('is not worked out for a partly annealed temper', am.NO_RANGE_SHORT)
            text = json.dumps(b, ensure_ascii=False)
            for word in ('at least', 'Your anneal time', 'the patent asks'):
                self.assertNotIn(word, text)
            self.assertIn('Not a furnace recipe', b['caveat'])
            self.assertFalse(b['counted_in_the_table'])

    def test_the_temperature(self):
        def at(t):
            return self.short({'anneal_temperature_k': t, 'oil_distillation_end_point_k': 533.15})[
                'temperature']
        self.assertEqual(at(523.15)['status'], 'BELOW_THE_END_POINT')
        self.assertIn('250 °C is below the 260 °C', at(523.15)['sentence'])
        self.assertIn('drives the oil out at or above that temperature', at(523.15)['sentence'])
        self.assertEqual(at(533.15)['status'], 'AT_OR_ABOVE_THE_END_POINT')
        self.assertIn('one patent on soft foil advises against', at(640.0)['sentence'])
        self.assertIsNone(self.short()['temperature'])

    def test_the_facts(self):
        ids = [f['id'] for f in self.short()['facts']]
        self.assertEqual(ids, ['practice', 'sticking', 'causes', 'stains', 'partial_cycles',
                               'partial_too_short', 'fin_standard', 'vacuum_furnace',
                               'other_ways'])
        full = {f['id'] for f in anneal()['facts']}
        self.assertEqual(full, set(ids[:4]))
        text = ' '.join(f['text'] for f in self.short()['facts'])
        for word in ('Practice for a full anneal', '10 to 15 hours', '25 to 120 hours',
                     'A to F for H22, H24 and H26', '180 to 220 °C for 8 to 16 hours'):
            self.assertIn(word, text)

    def test_between_passes_is_said_in_both_forms(self):
        for b in (anneal(), self.short()):
            self.assertIn(am.BETWEEN_PASSES, b['limitations'])


class LastPassRoll(unittest.TestCase):
    """The roughness of the last pass's roll: its order, each fallback said, the doubled face."""
    LAST = {'last_pass_roll_roughness_rq_m': 0.1e-6}

    def test_the_order_of_the_anneal_rule(self):
        r = anneal(self.LAST)['time_range']                     # the strip roughness first
        self.assertEqual((r['roughness_from'], r['roughness_m']), ('STRIP_ROUGHNESS', 0.2e-6))
        self.assertIsNone(r['doubled_sentence'])
        r = anneal(self.LAST, strip=None)['time_range']         # then the last pass's roll
        self.assertEqual((r['roughness_from'], r['roughness_m']), ('LAST_PASS_ROLL', 0.1e-6))
        self.assertIn('the roughness of the last pass\'s work roll (0.1 µm', r['sentence'])
        r = anneal(strip=None)['time_range']                    # then the mill's
        self.assertEqual((r['roughness_from'], r['roughness_m']), ('ROLL_ROUGHNESS', 0.15e-6))
        self.assertIn('entered for the mill (0.15 µm; no value was entered for the last pass\'s '
                      'rolls)', r['sentence'])
        r = anneal(self.LAST, strip=None, roll=None)['time_range']
        self.assertEqual(r['roughness_from'], 'LAST_PASS_ROLL')

    def test_a_doubled_last_pass(self):
        for product, doubled, want in (('household_foil', None, True),
                                       ('household_foil', False, False),
                                       ('transformer_strip', None, False),
                                       ('transformer_strip', True, True), (None, None, False),
                                       (None, True, True)):
            for after in (None, self.LAST):
                r = anneal(after, strip=None, product=product, doubled=doubled)['time_range']
                self.assertEqual(r['doubled_sentence'], am.DOUBLED_SENTENCE if want else None,
                                 (product, doubled))
            self.assertIsNone(anneal(product=product, doubled=doubled)['time_range'][
                'doubled_sentence'])                            # the strip's own roughness
        note = 'Band app: value origins; anything not named here was entered. Preset values: x'
        with mock.patch.object(bpl, 'value_origins',
                               lambda c: {'material.final_pass_doubled': 'preset'}):
            r = anneal(strip=None, doubled=False, notes=[note])['time_range']
        self.assertEqual(r['doubled_sentence'], am.DOUBLED_SENTENCE)   # the catalogue's yes

    def test_the_coating_line(self):
        r = coating(self.LAST)['roughness']
        self.assertEqual((r['status'], r['foil_roughness_m'], r['relation'], r['hint']),
                         ('LAST_PASS_ROLL', 0.1e-6, 'BELOW', None))
        self.assertIn('the work roll of the last pass has Rq 0.1 µm', r['sentence'])
        self.assertNotIn(am.ROUGHNESS_ROLL_SETS, r['caveats'])
        r = coating()['roughness']
        self.assertEqual((r['status'], r['foil_roughness_m']), ('MILL_ROLL', 0.15e-6))
        self.assertIn('no value was entered for the rolls of the last pass', r['sentence'])
        self.assertIn('If the last pass runs on these rolls', r['sentence'])
        self.assertIn(am.ROUGHNESS_ROLL_SETS, r['caveats'])
        for v, want in ((0.17e-6, None), (0.18e-6, am.ROUGHNESS_HINT)):
            self.assertEqual(coating(roll=v)['roughness']['hint'], want)
        self.assertIsNone(coating({'last_pass_roll_roughness_rq_m': 0.3e-6})['roughness']['hint'])

    def test_the_direction_is_always_said(self):
        for after in (None, self.LAST):
            for v in (0.05e-6, 0.3e-6, 2.5e-6):
                r = coating(after and {'last_pass_roll_roughness_rq_m': v}, roll=v)['roughness']
                for word in ('cross the rolling direction', '2.0 µm along and across rolling',
                             am.ALONG_WORDS):
                    self.assertIn(word, r['sentence'])
                self.assertIn(am.ROUGHNESS_DIRECTION, r['caveats'])
                self.assertEqual(r['reference'], am.ROUGHNESS_REFERENCE)
        self.assertIsNone(coating(roll=None)['roughness']['reference'])
        self.assertIn('inside the window across', am.COATING_BASIS[-1])

    def test_the_matt_face_of_a_doubled_foil(self):
        self.assertNotIn(am.ROUGHNESS_MATT, coating()['roughness']['caveats'])
        self.assertEqual(coating(doubled=True)['roughness']['caveats'][-1], am.ROUGHNESS_MATT)

    def test_a_preset_value_would_not_count(self):
        note = 'Band app: value origins; anything not named here was entered. Preset values: x'
        with mock.patch.object(bpl, 'value_origins', lambda c: {'.'.join(am.LAST_PASS_KEY):
                                                                'preset'}):
            self.assertEqual(coating(self.LAST, notes=[note])['roughness']['status'], 'MILL_ROLL')


class CoatingLines(unittest.TestCase):
    def shown(self, after=None, **kw):
        return [m['id'] for m in coating(after, **kw)['wetting']['movers'] if m['applies']]

    def test_the_answers_choose_the_lines(self):
        every = [m[0] for m in am.MOVERS]
        self.assertEqual(self.shown(), every)
        self.assertEqual(self.shown({'corona_at_slitter': True}), every)
        self.assertEqual(self.shown({'corona_at_slitter': False}),
                         [i for i in every if i != 'corona'])
        self.assertEqual(self.shown({'time_to_coating_s': 0.0}),
                         [i for i in every if not i.startswith('storage')])
        self.assertEqual(self.shown({'time_to_coating_s': am.DAY_S}),
                         [i for i in every if i != 'storage_100'])
        self.assertEqual(self.shown({'time_to_coating_s': 30 * am.DAY_S}), every)
        self.assertEqual(coating()['wetting']['answers_sentence'], '')
        s = coating({'corona_at_slitter': False, 'time_to_coating_s': 120 * am.DAY_S})[
            'wetting']['answers_sentence']
        self.assertIn('no corona treatment', s)
        self.assertIn('120 days between rolling and coating, longer than the 100 days', s)
        self.assertIn('1 day between', coating({'time_to_coating_s': am.DAY_S})['wetting'][
            'answers_sentence'])

    def test_the_two_movers_of_a_hard_coil(self):
        m = {x['id']: x for x in coating()['wetting']['movers']}
        for word in ('hard coil at 80 to 160 °C', '47°', '43° (100 °C, 30 hours)',
                     '35° (120 °C, 30 hours)', '32° (160 °C, 1 hour)', '180, 175 and 160 MPa',
                     'cannot cure it'):
            self.assertIn(word, m['coil_hold']['text'])
        self.assertEqual((m['coil_hold']['sources'], m['lamps']['sources']),
                         (['JA-11', 'GP-D6'], ['JA-12']))
        for word in ('at the slitter', '60 to 80 °C', 'corona', '34 to 35 mN/m'):
            self.assertIn(word, m['lamps']['text'])
        for i in ('coil_hold', 'lamps'):
            self.assertIn('patent', m[i]['read'])
            self.assertIn('read in full', m[i]['read'])
        self.assertIn('not the coil temperature limit', am.COIL_HOLD_BASIS)
        self.assertIn(am.COIL_HOLD_BASIS, coating()['basis'])

    def test_no_value_is_predicted(self):
        for after in (None, HAND):
            w = coating(after)['wetting']
            self.assertEqual(w['no_prediction'], 'The tool does not predict the wetting value.')
            self.assertIn('Test pens of three makes read differently', w['pens'])
            self.assertIn('patents', w['note'])
            self.assertEqual({k for k, v in w.items() if isinstance(v, (int, float))}, set())

    def test_the_requirement_is_the_products_own(self):
        req = {p: coating(product=p)['wetting']['requirement'] for p in am.BATTERY}
        self.assertIn('30 mN/m below 12 µm', req['battery_collector_foil'])
        self.assertIsNone(req['battery_thick_collector_foil'])
        self.assertIsNone(req['battery_carbon_coated_base_foil'])

    def test_every_size_is_in_the_note(self):
        note = (ROOT / 'docs/research/band-screening-2026-11/'
                'plant-gaps-equipment-automation-downstream.md').read_text(encoding='utf-8')
        for word in ('29–30', '32 → 31', '33 → 32', '35 → 35', '28 → 25', '25 → 20', '30 → 27',
                     '29 → 23', '30 → 26', '40–45', 'above 36'):
            self.assertIn(word, note)

    def test_the_roughness(self):
        for v, rel in ((0.05e-6, 'BELOW'), (0.15e-6, 'INSIDE'), (2.0e-6, 'INSIDE'),
                       (2.1e-6, 'ABOVE')):
            r = coating(roll=v)['roughness']
            self.assertEqual((r['relation'], r['foil_roughness_m']), (rel, v))
            self.assertIn(am.RELATIONS[rel] + ' the window one patent claims', r['sentence'])
            text = ' '.join(r['caveats'])
            for word in ('Rq is never the smaller', 'along and across', 'not a requirement'):
                self.assertIn(word, text)
        r = coating(roll=None)['roughness']
        self.assertEqual((r['sentence'], r['foil_roughness_m'], r['caveats']),
                         (am.ROUGHNESS_MISSING, None, []))


class EngineRun(unittest.TestCase):
    """One coarse set-up run; its section formed again with the key and for an annealed
    product."""

    @classmethod
    def setUpClass(cls):
        full = json.loads(bd.result_json(bd.diagnose(fixture(), path='setup')))
        cls.res = {k: v for k, v in full.items() if k != 'setup_check'}
        cls.plain = cls.run_section({})
        cls.full = cls.run_section(HAND)

    @classmethod
    def run_section(cls, after, product=None, temper=None):
        c = fixture()
        if after:
            c['setup_check']['after_mill'] = after
        if product:
            c['material']['product'] = product
        if temper:
            c['material']['temper'] = temper
        case = bd.validate_case(c)
        return json.loads(json.dumps(sc.section(case, copy.deepcopy(cls.res))))

    def test_with_the_new_keys_removed_nothing_changes(self):
        a = {k: v for k, v in self.plain.items() if k not in KEYS}
        self.assertEqual({k: v for k, v in self.full.items() if k not in KEYS}, a)
        with mock.patch.object(sc, 'coating_block', lambda *x: None), \
                mock.patch.object(sc, 'anneal_block', lambda *x: None):
            self.assertEqual(self.run_section(HAND), a)

    def test_formed_last(self):
        self.assertEqual(list(self.plain)[-1], 'surface_for_coating')
        self.assertNotIn('final_anneal', self.full)

    def test_an_annealed_product(self):
        hard = self.run_section(HAND, 'household_foil', 'H18')
        soft = self.run_section(HAND, 'household_foil', 'O')
        self.assertFalse(set(hard) & set(KEYS))
        self.assertEqual([k for k in KEYS if k in soft], ['final_anneal'])
        b = soft.pop('final_anneal')
        self.assertEqual(b['time']['status'], 'INSIDE')
        self.assertEqual(b['temperature']['status'], 'AT_OR_ABOVE_THE_END_POINT')
        self.assertEqual(soft, hard)

    def test_a_failure_stays_in_its_block(self):
        with mock.patch.object(am, 'coating_section', side_effect=ValueError('x')), \
                mock.patch.object(am, 'anneal_section', side_effect=ValueError('x')):
            s = self.run_section(HAND)
        self.assertEqual({s[k]['status'] for k in KEYS}, {'FAILED'})
        self.assertEqual({k: v for k, v in s.items() if k not in KEYS},
                         {k: v for k, v in self.full.items() if k not in KEYS})
        r = dict(copy.deepcopy(self.res), setup_check=s)
        v = bpl.setup_view(r)
        self.assertTrue(all('could not be formed' in v[k]['reason'] for k in KEYS))
        html = brep.render_band_report(r)
        self.assertIn(am.COATING_TITLE, html)
        self.assertIn(am.ANNEAL_TITLE, html)


class CaseKey(unittest.TestCase):
    def test_kept_only_with_a_value(self):
        c = scenario()
        plain = bd.validate_case(c)
        for empty in (None, {}, {'provenance': 'x'}, {'corona_at_slitter': None}):
            c['setup_check']['after_mill'] = empty
            self.assertEqual(bd.validate_case(c), plain)
        c['setup_check']['after_mill'] = {'corona_at_slitter': False, 'provenance': 'x'}
        got = bd.validate_case(c)['setup_check']['after_mill']
        self.assertEqual((got['corona_at_slitter'], got['anneal_time_s']), (False, None))

    def test_refused(self):
        c = scenario()
        for bad in (3, {'x': 1}, {'corona_at_slitter': 1, 'provenance': 'x'},
                    {'corona_at_slitter': True}, {'time_to_coating_s': -1, 'provenance': 'x'},
                    {'anneal_time_s': 0, 'provenance': 'x'},
                    {'anneal_time_s': True, 'provenance': 'x'},
                    {'anneal_temperature_k': 20, 'provenance': 'x'},
                    {'last_pass_roll_roughness_rq_m': 0, 'provenance': 'x'},
                    {'last_pass_roll_roughness_rq_m': 0.1, 'provenance': 'x'},
                    {'oil_distillation_end_point_k': 900, 'provenance': 'x'}):
            c['setup_check']['after_mill'] = bad
            with self.assertRaises(ValueError, msg=str(bad)):
                bd.validate_case(c)


class Questions(unittest.TestCase):
    def answers(self, **values):
        p = PRESETS['example_setup_check']
        a = bpl.answers_from_case(p['case'])
        a['way_in'] = 'setup'
        a['values'].update(values)
        return a, p

    def test_six_questions_with_their_rule(self):
        (_, _, _, qs), = bpl.SETUP_ADDON_GROUPS
        self.assertEqual(qs[-5:], IDS)
        self.assertEqual([bpl.QUESTION_BY_ID[q].show_rule for q in IDS],
                         ['battery_foil'] * 2 + ['annealed'] * 3)
        self.assertEqual(bpl.SETUP_ADDON_SUBHEADINGS['product_targets'][2:],
                         (('The rolls of the last pass', (ROUGH,)), ('Before coating', IDS[:2]), ('Final anneal', IDS[2:])))
        self.assertEqual(qs[-6], ROUGH)
        self.assertEqual(bpl.QUESTION_BY_ID[ROUGH].show_rule, 'battery_or_annealed')
        self.assertEqual(bpl.QUESTION_BY_ID[ROUGH].wording,
                         'Work-roll roughness Rq in the last pass')
        for q in (ROUGH,) + IDS:
            x = bpl.QUESTION_BY_ID[q]
            self.assertEqual((x.ask_first, x.unknown), (False, 'null'))
        # every other question is sent as before
        self.assertEqual([q.id for q in bpl.QUESTIONS if 'show_rule' in q.to_dict()],
                         [ROUGH] + list(IDS))

    def test_the_last_pass_is_never_preset(self):
        for pid, p in PRESETS.items():
            a = bpl.answers_from_case(p['case'])
            self.assertIsNone(a['values'].get(ROUGH), pid)

    def test_the_rule_and_the_page(self):
        for vals, origins, want in (
                ({'product': 'battery_collector_foil', 'temper': 'O'}, {}, (True, False)),
                ({'product': 'household_foil', 'temper': 'O'}, {}, (False, True)),
                ({'product': 'household_foil', 'temper': 'H18'}, {}, (False, False)),
                ({'product': 'household_foil', 'temper': 'H18'}, {'temper': 'preset'},
                 (False, True)),
                ({'product': 'pharma_blister_foil', 'temper': None}, {}, (False, False)),
                ({'product': 'household_foil', 'temper': 'H24'}, {}, (False, True)),
                ({'product': 'hvac_fin_stock', 'temper': None}, {}, (False, True)),
                ({'product': None, 'temper': 'soft'}, {}, (False, True))):
            self.assertEqual(tuple(bpl.show_rule_holds(r, vals, origins)
                                   for r in ('battery_foil', 'annealed')), want, vals)
            self.assertEqual(bpl.show_rule_holds('battery_or_annealed', vals, origins), any(want))
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = PRESETS
        g, = band_app.page_meta(store)['setup_addon_groups']
        self.assertEqual(g['show_rules'], {
            'battery': list(am.BATTERY), 'always_annealed': list(am.always_annealed()),
            'always_partly_annealed': list(am.always_partly_annealed()),
            'soft_tempers': list(am.SOFT_WORDS), 'partial_tempers': list(am.PARTIAL_WORDS),
            'partial_pattern': am.PARTIAL_PATTERN})

    def test_answers_to_the_case_and_back(self):
        a, p = self.answers()
        self.assertNotIn('after_mill', bpl.case_from_answers(a, p)['setup_check'])
        given = dict(corona_treated=True, days_to_coating=30, oil_end_point=260,
                     anneal_temperature=300, anneal_time=24, last_pass_roughness=0.1)
        a, p = self.answers(**given)
        case = bpl.case_from_answers(a, p)
        got = case['setup_check']['after_mill']
        for k in am.KEYS:
            self.assertAlmostEqual(got[k], HAND[k], places=6, msg=k)
        bd.validate_case(case)
        back = bpl.answers_from_case(case)['values']
        for k, v in given.items():
            self.assertAlmostEqual(back[k], v, places=6)
        line = bpl.setup_input_model(case)['product_targets']['summary']
        self.assertIn('before coating', line)
        self.assertNotIn('the final anneal', line)               # hard battery foil

    def test_the_data_sheet_round_trip(self):
        a, p = self.answers()
        sheet = bs.make('setup', p, a['values'].get('product'), [], a)
        rows = {r['id']: r for r in sheet['rows']}
        self.assertEqual([i for i in IDS if i in rows], list(IDS[:2]))
        self.assertIn(ROUGH, rows)
        self.assertIn('only for battery collector foil', rows['corona_treated']['only_if'])
        rows['corona_treated']['value'] = 'yes'
        rows['days_to_coating']['value'] = '30'
        rows[ROUGH]['value'] = '0.1'
        for data in (bs.to_xlsx(sheet), bs.to_json(sheet)):
            rv = bs.judge(bs.read(data), a, p, 'setup')
            case = bpl.case_from_answers(bs.apply(a, rv, 'setup'), p)
            got = case['setup_check']['after_mill']
            self.assertIs(got['corona_at_slitter'], True)
            self.assertAlmostEqual(got['time_to_coating_s'], 30 * am.DAY_S)
            self.assertAlmostEqual(got['last_pass_roll_roughness_rq_m'], 0.1e-6)

    def test_the_data_sheet_of_an_annealed_product(self):
        a, p = self.answers(product='household_foil', temper='O')
        sheet = bs.make('setup', p, 'household_foil', [], a)
        rows = {r['id']: r for r in sheet['rows']}
        self.assertEqual([i for i in IDS if i in rows], list(IDS[2:]))
        self.assertIn(ROUGH, rows)
        rows['anneal_time']['value'] = '24'
        rv = bs.judge(bs.read(bs.to_json(sheet)), a, p, 'setup')
        self.assertIn('anneal_time', {x['id'] for x in rv['accepted']})
        case = bpl.case_from_answers(bs.apply(a, rv, 'setup'), p)
        self.assertAlmostEqual(case['setup_check']['after_mill']['anneal_time_s'], 86400.0)


class PageAndReport(unittest.TestCase):
    def annealed(self, after=None, **kw):
        r = committed('setup_check')
        r['setup_check'].pop('surface_for_coating')
        r['setup_check']['final_anneal'] = json.loads(json.dumps(anneal(after, **kw)))
        return r

    def test_the_view_apart_from_everything_else(self):
        """Tallies, headline, closest lines, the whole-route table: the same with the blocks,
        without them (an older result) and with other words in them."""
        for name in DEMOS:
            with self.subTest(demo=name):
                old = committed(name)
                b = old['setup_check'].pop('surface_for_coating')
                v0 = bpl.setup_view(old)
                self.assertEqual([v0.pop(k) for k in KEYS], [None, None])
                other = copy.deepcopy(b)
                other['roughness'].update(relation='ABOVE', sentence='x')
                for x in (b, other):
                    r = committed(name)
                    r['setup_check'].update(
                        surface_for_coating=x, final_anneal=json.loads(json.dumps(anneal(HAND))))
                    v = bpl.setup_view(r)
                    self.assertTrue(all(v.pop(k)['available'] for k in KEYS))
                    self.assertEqual(v, v0)

    def test_the_words_on_the_page(self):
        v = [bpl.setup_view(committed('setup_check'))['surface_for_coating'],
             bpl.setup_view(self.annealed(HAND))['final_anneal'],
             bpl.setup_view(self.annealed())['final_anneal'],
             bpl.setup_view(self.annealed(HAND, temper='H24'))['final_anneal'],
             bpl.setup_view(self.annealed(strip=None))['final_anneal']]
        for x in v:
            for t in screen_strings(x):
                self.assertNotRegex(t, SOURCE_ID)
                self.assertNotRegex(t, LIMIT_WORDS)
                self.assertNotRegex(t, r'[A-Z]{3,}_[A-Z]')
        # one name on the page (review of 2026-12-23); the result keeps the engine's word
        self.assertEqual(v[0]['no_prediction'],
                         am.NO_PREDICTION.replace('wetting value', 'wetting tension'))
        self.assertEqual(v[1]['caveat'], am.ANNEAL_CAVEAT)
        self.assertEqual((len(v[1]['beside']), v[2]['beside']), (2, []))
        self.assertEqual((v[3]['short'], v[3]['rule'], v[3]['doubled'], len(v[3]['beside'])),
                         (True, None, None, 1))
        self.assertEqual((v[4]['short'], v[4]['doubled']), (False, am.DOUBLED_SENTENCE))
        for x in v[1:]:
            self.assertIn(am.BETWEEN_PASSES, x['notes'])

    def test_no_mark_and_no_export(self):
        js = assets.APP_JS
        part = js[js.index('function afterMillPart('):js.index('function afterMillPassHtml(')]
        for word in ('scMark', 'chip(', 'csv', 'data-row'):
            self.assertNotIn(word, part)
        self.assertIn("if (limitsFiltered()) { return ''; }", part)

    def test_the_report(self):
        r = committed('setup_check')
        html = brep.render_band_report(r)
        self.assertNotIn(am.ANNEAL_TITLE, html)
        i = html.index(f'<h3>{am.COATING_TITLE}</h3>')
        part = html[i:html.index('</details>', i)]
        self.assertIn(am.NO_PREDICTION, part)
        for s in am.COATING_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        html = brep.render_band_report(self.annealed(HAND))
        self.assertNotIn(f'<h3>{am.COATING_TITLE}</h3>', html)
        i = html.index(f'<h3>{am.ANNEAL_TITLE}</h3>')
        part = html[i:html.index('</details>', i)]
        self.assertIn(am.ANNEAL_CAVEAT, part)
        for s in am.ANNEAL_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        html = brep.render_band_report(self.annealed(HAND, temper='H24'))
        i = html.index(f'<h3>{am.ANNEAL_TITLE}</h3>')
        part = html[i:html.index('</details>', i)]
        self.assertIn(am.NO_RANGE_SHORT, part)
        self.assertNotIn(brep._e(am.RULE_WORDS), part)
        for s in am.SHORT_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        self.assertIn(brep._e(am.DOUBLED_SENTENCE),
                      brep.render_band_report(self.annealed(strip=None)))

    def test_sources_and_register(self):
        known = bprod.sources()
        cited = {i for m in am.MOVERS for i in m[3]} | {i for f in am.SHORT_FACTS
                                                         for i in f['sources']}
        listed = {s['id'] for s in am.COATING_SOURCES + am.ANNEAL_SOURCES
                  + am.SHORT_SOURCES}
        self.assertLessEqual(cited, listed)
        self.assertLessEqual(listed, set(known))
        want = {'GP-D2': 'excerpt', 'GP-D6': 'excerpt', 'GP-D7': 'excerpt',
                'GP-D10': 'abstract_or_snippet', 'GP-D11': 'abstract_or_snippet',
                'GP-D13': 'abstract_or_snippet', 'GP-R4': 'vendor_or_trade_page',
                'SS-S74': 'excerpt', 'P4-US974': 'excerpt', 'JA-1': 'excerpt',
                'JA-3': 'full_text', 'JA-4': 'excerpt', 'JA-5': 'excerpt',
                'JA-9': 'vendor_or_trade_page', 'JA-11': 'full_text', 'JA-12': 'full_text'}
        self.assertEqual({i: known[i].read_status for i in want}, want)
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        for i in ('L-SET-20', 'L-SET-21', 'L-SET-22', 'L-SET-23', 'L-SET-24'):
            self.assertIn(f'| {i} | ', text)

    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue95_battery')
        self.assertLess(i, t.index('&\n', i))
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])      # in a run, not behind its end


if __name__ == '__main__':
    unittest.main()
