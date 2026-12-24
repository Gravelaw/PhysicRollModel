"""SPEC23 package 10: two recipe rules (softening of the coil, pinhole limit by gauge). The
sourced tables as encoded, the look-ups and their boundaries, the product mapping, the softening
statuses on hand temperatures, the battery 90 C row from an entered temperature and from a
computed cooling curve, plain sentences for every status, the report block, the product guide,
and that the section is additive (one coarse diagnose with and one without it)."""
import copy
import json
from pathlib import Path
import re
import unittest

from physicroll import band_products as bpr
from physicroll import band_width as bw
from physicroll import recipe_rules as rr
from physicroll import wound_roll as wr
from physicroll.band_diagnosis import _recipe_checks, diagnose, validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.band_report import _recipe_block, render_band_report
from physicroll.limitations import FLAG_REGISTER
from tests.json_close import first_difference
from tests.test_mill_limits import _case

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = ROOT / 'scenarios'
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a|\bnan\b|\binf\b')
K = bpr.C_TO_K
UM = 1e-6
GBT3198, GBT33143, TZZB, IS16011, TZZB1203 = bpr.PINHOLE_LIMITS
RC_EMPTY = {'coil_temperature_k': None, 'hold_time_s': None, 'pinhole_standard': None,
            'pinhole_grade': None, 'final_gauge_m': None, 'provenance': 'unit test'}


def _rc(**kw):
    out = dict(RC_EMPTY)
    out.update(kw)
    return rr.validate(out)


def _hand_case(alloy='AA1235', product='battery_collector_foil', exits=(30e-6,), temper=None,
               **kw):
    """The keys the rules read: material, pass and schedule (exit gauges), recipe_checks."""
    sched = [{'label': f'P{i}', 'exit_thickness_m': h} for i, h in enumerate(exits[1:], 1)]
    return {'material': {'alloy': alloy, 'product': product, 'temper': temper},
            'pass': {'exit_thickness_m': exits[0]}, 'schedule': sched,
            'recipe_checks': _rc(**kw)}


def _ordinary(table, gauge_m):
    band, rows = rr.pinhole_lookup(table, gauge_m, 'ordinary' if len(table['grades']) == 3
                                   else None)
    return rows[0]['status'], rows[0]['limit_per_m2']


class TableTests(unittest.TestCase):
    """The tables as encoded, row by row against the research text (values, source, tag)."""

    def test_pinhole_rows_as_in_the_research(self):
        # SPEC29 package 2: GB/T 3198-2020 from 4.0 to 20 µm from Table 8 of the standard's
        # own text [TF-GB3198 EX in thin-foil-4-to-8-micron.md, 3.6; the same copy as PK-S14],
        # 4.0 to below 6.0 µm by agreement, the band 20-40 µm still the transcription [V];
        # GB/T 33143 from its scope, 8 µm [BF-S1]. Before: products-packaging-foil.md (GB/T
        # 3198-2020 [S14 V, third-party transcription]), products-battery-foil.md (GB/T 33143
        # [EX S2]), battery-foil-grades-by-gauge.md (T/ZZB 2638 [G3], read FT per its source
        # list)
        want = {
            'GB/T 3198-2020': ('PK-S14', 'EX', [((4.0, 6.0), (None, None, None)),
                                                ((6.0, 6.0), (500, 1000, 1500)),
                                                ((6.0, 6.5), (400, 600, 1000)),
                                                ((6.5, 7.0), (150, 300, 500)),
                                                ((7.0, 9.0), (100, 150, 200)),
                                                ((9.0, 12.0), (20, 50, 100)),
                                                ((12.0, 18.0), (10, 30, 50)),
                                                ((18.0, 20.0), (3, 20, 30)),
                                                ((20.0, 40.0), (0, 5, 10))]),
            'GB/T 33143-2022': ('BF-S2', 'EX', [((8.0, 10.0), (15, 20, 30)),
                                                ((10.0, 13.0), (6, 10, 15)),
                                                ((13.0, 15.0), (3, 5, 10)),
                                                ((15.0, 20.0), (0, 3, None))]),
            'T/ZZB 2638-2022': ('BG-G3', 'FT', [((8.0, 10.0), (20,)), ((10.0, 13.0), (10,)),
                                                ((13.0, 15.0), (5,)), ((15.0, 20.0), (0,))]),
            # product-requirements-foil.md: IS 16011 guideline 25 / 20 / 10 / 5 per m² at 20 /
            # 25 / 30 / above 40 µm [PQF-IS16011 FT]; T/ZZB 1203 none at 15 µm and above, at
            # most 5 per m² below, scope 10 to 16 µm [PQF-TZZB1203 FT]
            'IS 16011:2012': ('PQF-IS16011', 'FT', [((20.0, 20.0), (25,)), ((25.0, 25.0), (20,)),
                                                    ((30.0, 30.0), (10,)),
                                                    ((40.0, 60.0), (5,))]),
            'T/ZZB 1203-2019': ('PQF-TZZB1203', 'FT', [((10.0, 15.0), (5,)),
                                                       ((15.0, 16.0), (0,))])}
        self.assertEqual(bpr.PINHOLE_STANDARDS, tuple(want))
        for t in bpr.PINHOLE_LIMITS:
            src, tag, bands = want[t['standard']]
            self.assertEqual((t['source'], t['read_tag']), (src, tag))
            self.assertEqual(len(t['bands']), len(bands))
            for b, ((lo, hi), lim) in zip(t['bands'], bands):
                if lo is None:
                    self.assertIsNone(b['low_m'])
                else:
                    self.assertAlmostEqual(b['low_m'], lo * UM, delta=1e-18)
                self.assertAlmostEqual(b['high_m'], hi * UM, delta=1e-18)
                self.assertEqual(b['limits_as_stated'], lim)
        self.assertIn('third-party transcription', GBT3198['read_note'])   # the 20-40 band
        self.assertIn('TF-GB3198 EX', GBT3198['read_note'])
        self.assertEqual(GBT3198['uncovered'],
                         ('below 4.0 µm (the standard starts at 4.0 µm)', 'above 40 µm'))
        self.assertTrue(GBT3198['bands'][0]['by_agreement'])
        self.assertTrue(GBT3198['bands'][0]['high_exclusive'])

    def test_units_converted_once(self):
        self.assertEqual(bpr.pinholes_per_m2(1, 'per_dm2'), 100.0)     # 1 dm² = 0.01 m²
        self.assertEqual(bpr.pinholes_per_m2(15, 'per_m2'), 15.0)
        self.assertIsNone(bpr.pinholes_per_m2(None, 'per_m2'))
        with self.assertRaises(ValueError):
            bpr.pinholes_per_m2(1, 'per_cm2')
        for t in bpr.PINHOLE_LIMITS:
            self.assertEqual(t['unit_as_stated'], 'per_m2')       # all three state per m²
        # temperatures: Celsius in the sources, kelvin in the table
        on = {r['group']: r for r in bpr.SOFTENING_ONSETS}
        self.assertAlmostEqual(on['8079 and 8021']['onset_low_k'], 473.15, places=9)
        self.assertAlmostEqual(on['8079 and 8021']['onset_high_k'], 493.15, places=9)
        self.assertAlmostEqual(on['1050']['onset_low_k'], 533.15, places=9)
        self.assertIsNone(on['1050']['onset_high_k'])
        self.assertAlmostEqual(on['8021 foil, 40 µm']['onset_low_k'], 453.15, places=9)
        self.assertAlmostEqual(bpr.BATTERY_ELONGATION_DECAY['threshold_k'], 363.15, places=9)

    def test_softening_rows_and_tags(self):
        rows = [(r['alloys'], r['source'], r['read_tag']) for r in bpr.SOFTENING_ONSETS]
        self.assertEqual(rows, [(('8079', '8021'), 'TM-LB6', 'EX (figure values partly '
                                 'unreadable)'),
                                (('1050',), 'TM-LB6', 'EX (figure values partly unreadable)'),
                                (('8021',), 'TM-LB18', 'EX'),
                                (('1235',), 'BG-G43', 'VP')])
        # battery-foil-grades-by-gauge.md: "one vendor page says 1235-H18 softens fast above
        # 220 °C [G43]" (G43 [VP]): alloy and temper as stated, a vendor statement
        g43 = bpr.SOFTENING_ONSETS[-1]
        self.assertEqual((g43['temper'], g43['kind'], g43['onset_high_k']),
                         ('H18', 'vendor statement', None))
        self.assertAlmostEqual(g43['onset_low_k'], 493.15, places=9)
        self.assertIn('softens fast above 220 °C', g43['as_stated'])
        self.assertEqual([r['kind'] for r in bpr.SOFTENING_ONSETS[:3]], ['published test'] * 3)
        self.assertEqual(bpr.BATTERY_ELONGATION_DECAY['source'], 'PT-T1 PT-T2')
        self.assertIn('figures not seen', bpr.BATTERY_ELONGATION_DECAY['read_tag'])
        ref = bpr.recipe_tables_reference()
        json.dumps(ref, allow_nan=False)
        self.assertIn('no softening or recovery kinetics', ref['softening_missing'])
        self.assertIn('filtration', ref['pinhole_missing'])

    def test_generated_product_guide_equals_the_generator(self):
        doc = (ROOT / 'docs' / 'thin-gauge-products.md').read_text(encoding='utf-8')
        self.assertEqual(doc, bpr.render_reference_markdown())
        self.assertIn('### Pinhole acceptance limits by gauge and grade', doc)
        self.assertIn('### Softening onsets by alloy group', doc)
        self.assertIn('| T/ZZB 2638-2022 | 8-10 µm | 20 (one limit for every grade)', doc)


class LookupTests(unittest.TestCase):
    def test_worked_lookups_ordinary_grade(self):
        # SPEC23 package 10, worked numbers (p3a/recipe_tables.out)
        # SPEC29 package 2: GB/T 3198 from the standard's text ("above a to b": 20 µm is in
        # "above 18 to 20", 6.2 in "above 6.0 to 6.5", 15 and 18 in "above 12 to 18"; 5.5 µm
        # by agreement, no number); GB/T 33143 from 8 µm (6.0 and 6.2 are not covered)
        for g, want in ((6.0, (rr.LIMIT_FOUND, 1500)), (9.0, (rr.LIMIT_FOUND, 200)),
                        (10.0, (rr.LIMIT_FOUND, 100)), (12.0, (rr.LIMIT_FOUND, 100)),
                        (20.0, (rr.LIMIT_FOUND, 30)), (30.0, (rr.LIMIT_FOUND, 10)),
                        (6.2, (rr.LIMIT_FOUND, 1000)), (15.0, (rr.LIMIT_FOUND, 50)),
                        (18.0, (rr.LIMIT_FOUND, 50)), (5.5, (rr.BY_AGREEMENT, None)),
                        (3.9, (rr.NOT_COVERED, None)), (45.0, (rr.NOT_COVERED, None))):
            self.assertEqual(_ordinary(GBT3198, g * UM), want, g)
        for g in (8.0, 9.0, 10.0):
            self.assertEqual(_ordinary(GBT33143, g * UM), (rr.LIMIT_FOUND, 30), g)
        for g in (6.0, 6.2, 7.0):
            self.assertEqual(_ordinary(GBT33143, g * UM), (rr.NOT_COVERED, None), g)
        self.assertEqual(_ordinary(GBT33143, 12 * UM), (rr.LIMIT_FOUND, 15))
        self.assertEqual(_ordinary(GBT33143, 15 * UM), (rr.LIMIT_FOUND, 10))
        for g in (18.0, 20.0):
            self.assertEqual(_ordinary(GBT33143, g * UM), (rr.NOT_CAPTURED, None), g)
            band, rows = rr.pinhole_lookup(GBT33143, g * UM, 'high')
            self.assertEqual((rows[0]['status'], rows[0]['limit_per_m2']), (rr.LIMIT_FOUND, 3))
        self.assertEqual(_ordinary(GBT33143, 30 * UM), (rr.NOT_COVERED, None))
        for g, v in ((9, 20), (10, 20), (12, 10), (15, 5), (18, 0), (20, 0)):
            self.assertEqual(_ordinary(TZZB, g * UM), (rr.LIMIT_FOUND, v), g)
        for g in (6.0, 30.0):
            self.assertEqual(_ordinary(TZZB, g * UM), (rr.NOT_COVERED, None), g)

    def test_boundaries_belong_to_the_lower_band(self):
        # 10, 13 and 15 um: the band that ends there; the closed lower end of the first band
        for table, g, label in ((TZZB, 10, '8-10 µm'), (TZZB, 13, '10-13 µm'),
                                (TZZB, 15, '13-15 µm'), (TZZB, 8, '8-10 µm'),
                                (TZZB, 20, '15-20 µm'),
                                (GBT33143, 10, '8-10 µm'), (GBT33143, 13, '10-13 µm'),
                                (GBT33143, 15, '13-15 µm'), (GBT33143, 8, '8-10 µm'),
                                (GBT3198, 7, 'above 6.5 to 7 µm'), (GBT3198, 9, 'above 7 to 9 µm'),
                                (GBT3198, 6.5, 'above 6.0 to 6.5 µm'),
                                (GBT3198, 40, '20-40 µm (transcription, V)'),
                                (GBT3198, 20, 'above 18 to 20 µm'),
                                (GBT3198, 18, 'above 12 to 18 µm'),
                                (GBT3198, 4, '4.0 to below 6.0 µm'),
                                (GBT3198, 6, '6.0 µm')):
            self.assertEqual(rr.pinhole_band(table, g * UM)['label'], label, (g, label))
        # the tolerance: within 1e-12 m of the end it is the end; beyond, the next band
        self.assertEqual(rr.pinhole_band(TZZB, 10e-6 + 5e-13)['label'], '8-10 µm')
        self.assertEqual(rr.pinhole_band(TZZB, 10e-6 + 2e-12)['label'], '10-13 µm')
        self.assertEqual(rr.pinhole_band(GBT3198, 6e-6 + 2e-12)['label'], 'above 6.0 to 6.5 µm')
        self.assertEqual(rr.pinhole_band(GBT3198, 6e-6 - 2e-12)['label'], '4.0 to below 6.0 µm')
        self.assertIsNone(rr.pinhole_band(GBT33143, 8e-6 - 2e-12))
        self.assertIsNone(rr.pinhole_band(TZZB, 8e-6 - 2e-12))

    def test_grades_and_single_limit_table(self):
        band, rows = rr.pinhole_lookup(GBT33143, 12 * UM)
        self.assertEqual([(r['grade'], r['limit_per_m2']) for r in rows],
                         [('ultra_high', 6.0), ('high', 10.0), ('ordinary', 15.0)])
        band, rows = rr.pinhole_lookup(GBT33143, 12 * UM, 'high')
        self.assertEqual([(r['grade'], r['limit_per_m2']) for r in rows], [('high', 10.0)])
        band, rows = rr.pinhole_lookup(TZZB, 12 * UM, 'ultra_high')
        self.assertEqual([(r['grade'], r['limit_per_m2']) for r in rows],
                         [('single_limit', 10.0)])
        self.assertIn('ultra-high grade entered is not used', rows[0]['sentence'])
        for r in rows:
            self.assertIn('does not predict pinholes', r['sentence'])

    def test_product_mapping_and_final_gauge(self):
        exits = (30e-6, 18e-6, 12e-6, 25e-6, 12e-6)
        sec = rr.section(_hand_case(exits=exits), {})
        p = sec['pinholes']
        self.assertEqual([s['standard'] for s in p['standards']],
                         ['GB/T 33143-2022', 'T/ZZB 2638-2022'])
        self.assertEqual(p['final_gauge_m'], 12e-6)
        self.assertEqual(p['final_gauge']['row_index'], 2)         # first of the tie
        self.assertEqual(p['final_gauge']['label'], 'P2')
        for pid in ('battery_thick_collector_foil', 'battery_carbon_coated_base_foil'):
            self.assertEqual(len(rr.section(_hand_case(product=pid), {})['pinholes'][
                'standards']), 2)
        hh = rr.section(_hand_case(product='household_foil', exits=(9e-6,)), {})['pinholes']
        self.assertEqual([s['standard'] for s in hh['standards']], ['GB/T 3198-2020'])
        self.assertEqual(hh['standards'][0]['rows'][2]['limit_per_m2'], 200.0)
        for pid, st in (('litho_sheet', rr.NO_TABLE), ('battery_pouch_laminate_foil',
                                                         rr.NO_TABLE), (None, rr.NO_PRODUCT)):
            p = rr.section(_hand_case(product=pid), {})['pinholes']
            self.assertEqual((p['status'], p['standards']), (st, []), pid)
        # SPEC29 package 2: 15 µm is now in GB/T 3198's "above 12 to 18 µm"; 45 µm is not
        # covered
        p = rr.section(_hand_case(product=None, pinhole_standard='GB/T 3198-2020',
                                  final_gauge_m=45e-6), {})
        self.assertEqual(p['pinholes']['status'], rr.CHECKED)
        self.assertEqual(p['pinholes']['final_gauge']['basis'], 'entered')
        self.assertEqual(p['pinholes']['standards'][0]['gauge_status'], rr.NOT_COVERED)
        self.assertIn(rr.GAUGE_FLAG, p['flags'])
        self.assertIn('no published limit for this gauge', p['pinholes']['standards'][0][
            'rows'][0]['sentence'])


def _onset(alloy, t_c):
    sec = rr.section(_hand_case(alloy=alloy, product=None, coil_temperature_k=t_c + K), {})
    return sec['softening']['onset'], sec


class SofteningTests(unittest.TestCase):
    def test_onset_statuses_on_hand_temperatures(self):
        B, I, A = rr.BELOW_ONSET, rr.INSIDE_ONSET, rr.ABOVE_ONSET
        want = {'8021': (B, A, A, A, A),        # 180 C at 40 C/h [TM-LB18]; 200-220 [TM-LB6]
                '8079': (B, B, I, A, A),        # 200-220 C [TM-LB6]
                '1050': (B, B, B, B, I),        # above 260 C, no upper end [TM-LB6]
                '3104': (rr.NO_ONSET,) * 5}
        for alloy, sts in want.items():
            for t_c, st in zip((179, 181, 205, 221, 265), sts):
                on, sec = _onset('AA' + alloy, t_c)
                self.assertEqual(on['status'], st, (alloy, t_c))
                self.assertEqual(rr.ONSET_FLAG in sec['flags'], st in (I, A), (alloy, t_c))
        on, _ = _onset('EN AW-8021', 205)
        self.assertEqual([x['status'] for x in on['rows']], [I, A])
        self.assertEqual([x['source'] for x in on['rows']], ['TM-LB6', 'TM-LB18'])
        on, _ = _onset('8021B', 300)
        self.assertEqual(on['status'], rr.NO_ONSET)            # not matched to 8021

    def test_onset_boundaries(self):
        for alloy, t_c, st in (('8079', 200, rr.INSIDE_ONSET), ('8079', 220, rr.INSIDE_ONSET),
                               ('8079', 220.001, rr.ABOVE_ONSET), ('1050', 260, rr.BELOW_ONSET),
                               ('1050', 260.001, rr.INSIDE_ONSET)):
            self.assertEqual(_onset(alloy, t_c)[0]['status'], st, (alloy, t_c))
        on, _ = _onset('8021', 180)
        self.assertEqual([x['status'] for x in on['rows']],
                         [rr.BELOW_ONSET, rr.INSIDE_ONSET])

    def test_1235_vendor_statement_by_temper(self):
        def onset(temper, t_c, stated=None):
            c = _hand_case(alloy='AA1235', product=None, temper=temper,
                           coil_temperature_k=None if t_c is None else t_c + K)
            if stated is not None:
                c['material']['alloy_temper_stated'] = stated
            return rr.section(c, {})
        for t_c, st in ((219, rr.BELOW_ONSET), (220, rr.BELOW_ONSET),
                        (221, rr.INSIDE_ONSET), (300, rr.INSIDE_ONSET)):
            sec = onset('H18', t_c)
            on = sec['softening']['onset']
            self.assertEqual(on['status'], st, t_c)
            self.assertEqual(on['rows'][0]['kind'], 'vendor statement')
            self.assertIn('[BG-G43 VP; a vendor statement]', on['rows'][0]['sentence'])
            self.assertIn('vendor statement only', on['sentence'])
            self.assertEqual(rr.ONSET_FLAG in sec['flags'], st == rr.INSIDE_ONSET)
        self.assertEqual(onset(' h18 ', 230)['softening']['onset']['status'], rr.INSIDE_ONSET)
        for temper, words in (('H19', "the case's temper is H19"),
                              (None, "the case's temper is not entered")):
            sec = onset(temper, 300)
            on = sec['softening']['onset']
            self.assertEqual(on['status'], rr.OTHER_TEMPER)
            self.assertEqual(on['rows'][0]['status'], rr.OTHER_TEMPER)
            self.assertIn('covers 1235-H18 only', on['rows'][0]['sentence'])
            self.assertIn(words, on['rows'][0]['sentence'])
            self.assertNotIn(rr.ONSET_FLAG, sec['flags'])
        on = onset('H18', None)['softening']['onset']
        self.assertEqual(on['status'], rr.NO_TEMPERATURE)
        on = onset('H18', 230, stated=False)['softening']['onset']
        self.assertIn('literature proposal', on['rows'][0]['sentence'])
        on = onset('H18', 230, stated=True)['softening']['onset']
        self.assertNotIn('literature proposal', on['rows'][0]['sentence'])
        # an alloy with nothing in the research keeps its own status
        sec = rr.section(_hand_case(alloy='AA3104', temper='H19', coil_temperature_k=500.0), {})
        self.assertEqual(sec['softening']['onset']['status'], rr.NO_ONSET)

    def test_one_rule_for_the_90_c_limit(self):
        # the thermal check, the coil temperature section and the recipe rule share
        # band_products.exceeds_published_maximum: at exactly the limit all three say within
        self.assertFalse(bpr.exceeds_published_maximum(90.0, 90.0))
        self.assertTrue(bpr.exceeds_published_maximum(90.001, 90.0))
        f = bpr._limit_finding('coil_temperature_leaving_final_pass', 90.0, 'C',
                               bpr.COIL_OUT_FINAL_LIMIT_LOOSE, 'test')
        self.assertEqual(f['verdict'], 'WITHIN_PUBLISHED_RANGE')
        f = bpr._limit_finding('coil_temperature_leaving_final_pass', 90.001, 'C',
                               bpr.COIL_OUT_FINAL_LIMIT_LOOSE, 'test')
        self.assertEqual(f['verdict'], 'ABOVE_PUBLISHED_LIMIT')

    def test_battery_row_from_entered_temperature(self):
        def row(**kw):
            sec = rr.section(_hand_case(**kw), {})
            return sec['softening']['battery_90_c'], sec
        r, sec = row(coil_temperature_k=371.15, hold_time_s=86400.0)
        self.assertEqual(r['status'], rr.ABOVE_90)
        self.assertEqual(r['time_above_90_c'], {'status': 'ENTERED_HOLD_TIME',
                                                'value_s': 86400.0, 'words': r[
                                                    'time_above_90_c']['words']})
        self.assertIn('for 24 h, as entered', r['sentence'])
        self.assertIn('over 60 days', r['sentence'])
        self.assertIn(rr.DECAY_FLAG, sec['flags'])
        # exactly 90 C: the source does not settle the boundary; the one strict rule shared
        # with the thermal check and the coil temperature section says within
        r, _ = row(coil_temperature_k=363.15)
        self.assertEqual(r['status'], rr.NOT_ABOVE_90)
        self.assertIn('at exactly 90 °C the source does not say', r['sentence'])
        r, _ = row(coil_temperature_k=363.15 + 1e-6)
        self.assertEqual(r['status'], rr.ABOVE_90)
        self.assertEqual(r['time_above_90_c']['status'], 'HOLD_TIME_NOT_ENTERED')
        r, _ = row(coil_temperature_k=371.15, hold_time_s=0.0)        # a hold time of zero
        self.assertEqual((r['status'], r['time_above_90_c']['value_s']), (rr.ABOVE_90, 0.0))
        r, sec = row(coil_temperature_k=340.0, hold_time_s=3600.0)    # already below
        self.assertEqual(r['status'], rr.NOT_ABOVE_90)
        self.assertEqual(r['time_above_90_c']['value_s'], 0.0)
        self.assertNotIn(rr.DECAY_FLAG, sec['flags'])
        r, _ = row(product='household_foil', coil_temperature_k=371.15)
        self.assertEqual(r['status'], rr.NOT_BATTERY)
        # thermal_check's own decision is read when present
        sec = rr.section(_hand_case(coil_temperature_k=371.15),
                         {'thermal_check': {'battery_coil_limits_apply': False}})
        self.assertEqual(sec['softening']['battery_90_c']['status'], rr.NOT_BATTERY)

    def test_no_coil_temperature_is_its_own_status(self):
        sec = rr.section(_hand_case(alloy='AA8079'), {})
        s = sec['softening']
        self.assertEqual(s['status'], rr.NOT_ASSESSABLE)
        self.assertEqual(s['coil_temperature']['status'], 'MISSING')
        self.assertEqual(s['battery_90_c']['status'], rr.NO_TEMPERATURE)
        self.assertEqual(s['onset']['status'], rr.NO_TEMPERATURE)
        self.assertIn('needs a coil temperature', s['reason'])
        self.assertNotIn(rr.DECAY_FLAG, sec['flags'])
        self.assertNotIn(rr.ONSET_FLAG, sec['flags'])
        # a coil temperature section that could not run gives its reason
        sec = rr.section(_hand_case(), {'width': {'coil_temperature': {
            'status': 'NOT_ASSESSABLE', 'reason': 'needs width_model.coil (the coil radii)'}}})
        self.assertIn('needs width_model.coil', sec['softening']['coil_temperature']['sentence'])


class CoolingCurveTests(unittest.TestCase):
    """The battery 90 C row from a computed cooling curve: width.coil_temperature (Phase 2) on
    the committed battery-foil result with the coil cooling inputs of its tests."""
    @classmethod
    def setUpClass(cls):
        cls.res = json.loads((ART / 'battery-foil-demo.result.json').read_text(encoding='utf-8'))
        raw = json.loads((SCEN / 'band_diagnosis_battery_foil.json').read_text(encoding='utf-8'))
        raw['width_model']['coil_thermal'] = {
            'surface_htc_w_m2k': 8.0, 'ambient_temperature_k': 298.15,
            'strip_conductivity_w_mk': 200.0, 'gap_medium': 'oil', 'interlayer_gap_m': 0.5e-6,
            'hold_times_s': [3600.0, 86400.0, 2592000.0], 'provenance': 'unit test'}
        raw['recipe_checks'] = dict(RC_EMPTY)
        cls.case = validate_case(raw)

    def run_at(self, t_wind, ambient=298.15):
        res, case = copy.deepcopy(self.res), copy.deepcopy(self.case)
        res['process']['heating']['operating']['exit_temperature_k'] = t_wind
        case['width_model']['coil_thermal']['ambient_temperature_k'] = ambient
        ct = bw.coil_temperature_section(case, res)
        res['width']['coil_temperature'] = ct
        return rr.section(case, res), ct

    def test_time_above_90_from_the_cooling_curve(self):
        sec, ct = self.run_at(380.0)
        r = sec['softening']['battery_90_c']
        self.assertEqual(sec['softening']['coil_temperature']['status'],
                         'FROM_COIL_TEMPERATURE_SECTION')
        self.assertEqual(sec['softening']['coil_temperature']['value_k'], 380.0)
        self.assertEqual(r['status'], rr.ABOVE_90)
        t = r['time_above_90_c']
        theta = (363.15 - 298.15) / (380.0 - 298.15)
        want = wr.time_to_fall_below(
            wr.coil_cooling(inner_radius_m=0.15, outer_radius_m=0.6, width_m=1.2,
                            surface_htc_w_m2k=8.0,
                            k_radial_w_mk=ct['conductivities']['radial_w_mk'],
                            k_axial_w_mk=ct['conductivities']['axial_w_mk'],
                            rho_c_j_m3k=ct['conductivities']['volumetric_heat_capacity_j_m3k'],
                            hold_times_s=[3600.0, 86400.0, 2592000.0])['hottest_history'],
            theta)
        self.assertEqual(t['status'], 'FOUND')
        self.assertAlmostEqual(t['value_s'] / want, 1.0, places=12)
        self.assertGreater(t['value_s'], 0.0)
        self.assertIn(bw.CT_FLAG_UPPER, sec['flags'])
        self.assertIn(rr.DECAY_FLAG, sec['flags'])
        # the existing coil-limit rows are not changed by the rule
        self.assertEqual(json.dumps(ct, sort_keys=True),
                         json.dumps(self.run_at(380.0)[1], sort_keys=True))

    def test_exactly_90_c_in_both_places(self):
        sec, ct = self.run_at(363.15)
        row = next(r for r in ct['limit_rows'] if r['limit'] == 'elongation_decay_above')
        self.assertEqual(row['at_winding'], 'BELOW')
        self.assertEqual(row['time_to_fall_below_status'], 'BELOW_AT_WINDING')
        self.assertEqual(sec['softening']['battery_90_c']['status'], rr.NOT_ABOVE_90)
        sec, ct = self.run_at(363.16)
        row = next(r for r in ct['limit_rows'] if r['limit'] == 'elongation_decay_above')
        self.assertEqual(row['at_winding'], 'ABOVE')
        self.assertEqual(sec['softening']['battery_90_c']['status'], rr.ABOVE_90)

    def test_regimes(self):
        sec, _ = self.run_at(350.0)                                 # winds below 90 C
        self.assertEqual(sec['softening']['battery_90_c']['status'], rr.NOT_ABOVE_90)
        self.assertEqual(sec['softening']['battery_90_c']['time_above_90_c']['status'],
                         'BELOW_AT_WINDING')
        sec, _ = self.run_at(395.0, ambient=370.0)                  # surroundings above 90 C
        tim = sec['softening']['battery_90_c']['time_above_90_c']
        self.assertEqual((tim['status'], tim['value_s']), ('LIMIT_BELOW_AMBIENT', None))
        sec, ct = self.run_at(330.0, ambient=380.0)                 # a coil that warms
        temp = sec['softening']['coil_temperature']
        self.assertEqual(temp['regime'], 'warming')
        self.assertEqual(temp['value_k'], max(r['hottest_k'] for r in ct['cooling']))
        self.assertGreater(temp['value_k'], 363.15)
        r = sec['softening']['battery_90_c']
        self.assertEqual(r['status'], rr.ABOVE_90)
        self.assertEqual(r['time_above_90_c']['status'], 'COIL_WARMS_NOT_COOLS')
        self.assertIsNone(r['time_above_90_c']['value_s'])
        sec, _ = self.run_at(360.0, ambient=360.0)                  # at ambient
        self.assertEqual(sec['softening']['battery_90_c']['time_above_90_c']['status'],
                         'AT_AMBIENT_ALREADY')
        # an entered temperature wins over the computed one
        case = copy.deepcopy(self.case)
        case['recipe_checks']['coil_temperature_k'] = 340.0
        res = copy.deepcopy(self.res)
        res['width']['coil_temperature'] = self.run_at(380.0)[1]
        sec = rr.section(case, res)
        self.assertEqual(sec['softening']['coil_temperature']['status'], 'ENTERED')
        self.assertNotIn(bw.CT_FLAG_UPPER, sec['flags'])


def _every_status_sections():
    out = []
    for kw in ({}, {'coil_temperature_k': 371.15, 'hold_time_s': 0.0},
               {'coil_temperature_k': 371.15}, {'coil_temperature_k': 340.0},
               {'coil_temperature_k': 480.0, 'pinhole_grade': 'ordinary'},
               {'final_gauge_m': 18e-6}, {'final_gauge_m': 30e-6},
               {'final_gauge_m': 12e-6, 'pinhole_grade': 'high'}):
        for alloy, temper in (('AA8079', None), ('AA8021', 'O'), ('AA1050', None),
                              ('AA1235', None), ('AA1235', 'H18'), ('AA3104', 'H19')):
            for pid in ('battery_collector_foil', 'household_foil', 'litho_sheet', None):
                out.append(rr.section(_hand_case(alloy=alloy, product=pid, temper=temper,
                                                 **kw), {}))
    return out


class SentenceTests(unittest.TestCase):
    def test_every_sentence_is_plain(self):
        seen = set()
        for sec in _every_status_sections():
            json.dumps(sec, allow_nan=False)
            s = sec['softening']
            seen |= {s['battery_90_c']['status'], s['onset']['status'], sec['pinholes']['status']}
            seen |= {x['status'] for st in sec['pinholes']['standards'] for x in st['rows']}
            for t in rr.all_sentences(sec):
                self.assertTrue(t)
                self.assertIsNone(BAD_TOKENS.search(t), t)
                for w in FORBIDDEN:
                    self.assertNotIn(w, t.lower(), t)
                self.assertNotRegex(t, r'\d\.\d{5,}')            # at most 4 significant digits
            html = _recipe_block({'recipe_checks': sec})
            self.assertIsNone(BAD_TOKENS.search(re.sub(r'<[^>]+>', ' ', html)), html[:200])
        for st in (rr.ABOVE_90, rr.NOT_ABOVE_90, rr.NOT_BATTERY, rr.NO_TEMPERATURE,
                   rr.BELOW_ONSET, rr.INSIDE_ONSET, rr.ABOVE_ONSET, rr.NO_ONSET,
                   rr.OTHER_TEMPER,
                   rr.LIMIT_FOUND, rr.NOT_COVERED, rr.NOT_CAPTURED, rr.NO_TABLE, rr.NO_PRODUCT):
            self.assertIn(st, seen)

    def test_flags_have_plain_sentences_and_register_rows(self):
        for f in rr.TOP_FLAGS:
            self.assertIn(f, FLAGS)
            self.assertIn(f, FLAG_REGISTER)
        self.assertEqual(FLAGS[rr.DECAY_FLAG][0], 'The coil stays above 90 °C. Two patents of '
                         'one applicant report that battery-foil elongation then falls for weeks.')

    def test_report_block_states(self):
        self.assertEqual(_recipe_block({'recipe_checks': {'status': 'NOT_SUPPLIED',
                                                          'not_supplied': True}}), '')
        html = _recipe_block({'recipe_checks': {'status': 'FAILED', 'not_supplied': False,
                                                'error': 'recipe_checks: broken'}})
        self.assertIn('failed: recipe_checks: broken', html)


class ValidationTests(unittest.TestCase):
    def bad(self, text, **kw):
        sec = dict(RC_EMPTY)
        sec.update(kw)
        with self.assertRaises(ValueError) as cm:
            rr.validate(sec)
        self.assertIn(text, str(cm.exception))
        self.assertTrue(str(cm.exception).startswith('recipe_checks'))

    def test_refusals(self):
        self.bad('recipe_checks.coil_temperature_k must be a number in [250, 600] K',
                 coil_temperature_k=249.0)
        self.bad('recipe_checks.coil_temperature_k', coil_temperature_k=True)
        self.bad('recipe_checks.hold_time_s must be a number in [0, 1e+08] s',
                 coil_temperature_k=300.0, hold_time_s=-1.0)
        self.bad('recipe_checks.hold_time_s needs recipe_checks.coil_temperature_k',
                 hold_time_s=10.0)
        self.bad('recipe_checks.pinhole_standard must be one of', pinhole_standard='GB 3198')
        self.bad('recipe_checks.pinhole_grade must be one of', pinhole_grade='premium')
        self.bad('recipe_checks.final_gauge_m must be a number in (0, 0.001] m',
                 final_gauge_m=0.0)
        self.bad('recipe_checks.final_gauge_m', final_gauge_m=float('nan'))
        self.bad('recipe_checks.provenance must be a nonempty text', provenance=' ')
        self.bad('recipe_checks has unknown keys', grade='high')
        with self.assertRaises(ValueError):
            rr.validate(None)
        out = rr.validate({'provenance': 'x'})              # absent optional keys are null
        self.assertEqual({k: out[k] for k in rr.OPTIONAL_KEYS},
                         {k: None for k in rr.OPTIONAL_KEYS})
        self.assertEqual(rr.validate(dict(RC_EMPTY, hold_time_s=0, coil_temperature_k=300))[
            'hold_time_s'], 0.0)


class MillDataDemoTests(unittest.TestCase):
    """The committed mill-data demo (regenerated by the band CLI; reading it is cheap)."""
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((ART / 'mill-data-demo.result.json').read_text(encoding='utf-8'))
        cls.s = cls.r['recipe_checks']

    def test_demo(self):
        # worked numbers: smallest exit gauge 12 um (row ALT2); GB/T 33143 6 / 10 / 15 per m²,
        # T/ZZB 2638 10 per m²; no coil temperature in the demo: not assessable, said so
        p = self.s['pinholes']
        self.assertAlmostEqual(p['final_gauge_m'], 12e-6, delta=1e-18)
        self.assertTrue(p['final_gauge']['label'].startswith('ALT2'))
        got = {(s['standard'], x['grade']): x['limit_per_m2'] for s in p['standards']
               for x in s['rows']}
        self.assertEqual(got, {('GB/T 33143-2022', 'ultra_high'): 6.0,
                               ('GB/T 33143-2022', 'high'): 10.0,
                               ('GB/T 33143-2022', 'ordinary'): 15.0,
                               ('T/ZZB 2638-2022', 'single_limit'): 10.0})
        s = self.s['softening']
        self.assertEqual(s['status'], rr.NOT_ASSESSABLE)
        self.assertEqual(s['battery_90_c']['status'], rr.NO_TEMPERATURE)
        # AA1235 with temper H18 entered (a literature proposal): the 1235-H18 vendor
        # statement applies, not compared without a coil temperature
        self.assertEqual(s['onset']['status'], rr.NO_TEMPERATURE)
        self.assertEqual([(x['source'], x['status']) for x in s['onset']['rows']],
                         [('BG-G43', rr.NO_TEMPERATURE)])
        self.assertIn('a vendor statement', s['onset']['rows'][0]['sentence'])
        self.assertIn('literature proposal', s['onset']['rows'][0]['sentence'])
        self.assertEqual(self.s['flags'], [rr.CHECKED_FLAG])
        self.assertIn(rr.CHECKED_FLAG, self.r['flags'])
        html = (ART / 'mill-data-demo.report.html').read_text(encoding='utf-8')
        i = html.index('<h2>Recipe rules')
        block = html[i:html.index('</section>', i)]
        self.assertIn('no coil temperature', block)
        self.assertNotIn('n/a', block)

    def test_other_demos_carry_the_entry_and_v1_renders_the_same(self):
        for name in ('battery-foil-demo', 'thin-gauge-chatter-demo', 'bearing-order-demo'):
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            self.assertEqual(r['recipe_checks']['status'], 'NOT_SUPPLIED')
            self.assertIsNone(r['inputs']['recipe_checks'])
            old = copy.deepcopy(r)
            del old['recipe_checks'], old['inputs']['recipe_checks']
            html = (ART / f'{name}.report.html').read_text(encoding='utf-8')
            self.assertNotIn('Recipe rules', html)
            self.assertEqual(render_band_report(r), render_band_report(old), name)


class AdditiveTests(unittest.TestCase):
    """One coarse diagnose with the section and one without (derived bites, one schedule
    pass; the small case's alloy AA3104 has no published onset and no product)."""
    @classmethod
    def setUpClass(cls):
        cls.without = diagnose(_case(None))
        c = _case(None)
        c['recipe_checks'] = dict(RC_EMPTY, coil_temperature_k=371.15, hold_time_s=3600.0,
                                  pinhole_standard='GB/T 3198-2020')
        cls.with_ = diagnose(c)

    def test_only_the_new_entry_and_its_flags_differ(self):
        a, b = self.without, self.with_
        self.assertEqual(a['recipe_checks']['status'], 'NOT_SUPPLIED')
        self.assertEqual(b['recipe_checks']['status'], rr.STATUS)
        self.assertEqual(sorted(set(a) ^ set(b)), [])
        for k in a:
            if k in ('inputs', 'recipe_checks', 'flags'):
                continue
            self.assertIsNone(first_difference(a[k], b[k]), k)
        self.assertEqual(sorted(set(b['flags']) - set(a['flags'])),
                         sorted(f for f in b['recipe_checks']['flags'] if f in rr.TOP_FLAGS))
        self.assertEqual([(h['id'], h['score'], h['standing'], h['rank'])
                          for h in a['hypotheses']],
                         [(h['id'], h['score'], h['standing'], h['rank'])
                          for h in b['hypotheses']])
        json.dumps(b, allow_nan=False)

    def test_content(self):
        s = self.with_['recipe_checks']
        self.assertEqual(s['softening']['battery_90_c']['status'], rr.NOT_BATTERY)
        self.assertEqual(s['softening']['onset']['status'], rr.NO_ONSET)
        p = s['pinholes']
        self.assertAlmostEqual(p['final_gauge_m'], 0.42e-3)         # the case pass (smallest)
        self.assertEqual(p['standards'][0]['gauge_status'], rr.NOT_COVERED)
        self.assertEqual(s['flags'], [rr.CHECKED_FLAG, rr.GAUGE_FLAG])
        html = render_band_report(self.with_)
        self.assertIn('NO PUBLISHED LIMIT AT THIS GAUGE', html)

    def test_failure_stays_in_the_section(self):
        case = validate_case(_case(None))
        case['recipe_checks'] = dict(RC_EMPTY)
        bad = copy.deepcopy(self.without)
        bad['width'] = {'coil_temperature': {'winding_temperature_k': 'hot', 'regime': 'cooling',
                                             'cooling': [{'hottest_k': None}]}}
        sec = _recipe_checks(case, bad)
        self.assertEqual(sec['status'], 'FAILED')
        self.assertTrue(sec['error'].startswith('recipe_checks: TypeError'))


if __name__ == '__main__':
    unittest.main()
