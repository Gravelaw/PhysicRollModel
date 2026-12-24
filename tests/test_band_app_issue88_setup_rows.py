"""Issue 88, family 3: the first line of a row of "Check a set-up", held to its budget, and the
three rows that are compared only where their limit applies (owner's decision of 2026-12-22).

The first line says what is checked, the value against the limit with where it comes from, and the
status, in at most 18 words; a tag has at most 8. Everything else is in the row's fold, from the
same summary: no sentence of the engine is lost. Pinned over the five set-up worked examples and
the made set-up results. The page itself is measured in ``tests_browser/test_setup_rows.py``.
Software verification of the interface only.
"""
import json
import re
import unittest
from types import SimpleNamespace

from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import band_signatures as bsig
from physicroll import foil_bite
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from tests_browser import fixtures

DEMOS = ('setup-check-demo', 'setup-check-forces-demo', 'along-coil-demo', 'recipe-demo',
         'machine-today-demo')
MADE = ('waits-and-stop', 'thin-setup', 'doubled-setup', 'off-centre')
PRODUCT = 'converter_foil'
NUMBER = re.compile(r'\d+(?:,\d{3})*(?:\.\d+)?')


def words(text):
    return len([w for w in text.split() if re.search(r'[A-Za-z0-9]', w)])


def views():
    if not hasattr(views, 'made'):
        views.made = {n: bpl.setup_summary(fixtures.committed(n))['setup_view']
                      for n in DEMOS + MADE}
    return views.made


def all_rows():
    for name, v in views().items():
        for p in v['passes']:
            for g in p['groups']:
                for r in g['rows']:
                    yield f'{name} {p["label"]}', r
        for r in v['route_rows']:
            yield f'{name} route', r


def fold_text(r):
    """What the row's fold draws (``rowFullHtml`` and ``rowHtml`` of ``06c_setup.js``)."""
    return ' '.join([r['name'], r['status_words'], r['value'], r['limit'], r['origin_words'],
                     r['margin'], r['condition'], r['short']['units']]
                    + [e['text'] for e in r.get('ends') or []] + r['details'])


class ShortLines(unittest.TestCase):
    def test_every_line_keeps_its_budget(self):
        n = 0
        for where, r in all_rows():
            with self.subTest(at=where, row=r['id'], line=r['short']['line']):
                n += 1
                self.assertLessEqual(words(r['short']['line']), bpl.ROW_WORDS)
                self.assertLessEqual(words(r['short']['tag']), bpl.ROW_TAG_WORDS)
                self.assertLessEqual(words((r.get('thin') or {}).get('tag', '')),
                                     bpl.ROW_TAG_WORDS)
        self.assertGreater(n, 250)
        self.assertEqual((bpl.ROW_WORDS, bpl.ROW_TAG_WORDS), (18, 8))

    def test_a_line_says_the_limit_its_origin_and_the_status(self):
        for where, r in all_rows():
            s = r['short']
            with self.subTest(at=where, row=r['id'], line=s['line']):
                self.assertTrue(s['name'] and s['status'])
                self.assertTrue(s['line'].endswith(': ' + s['status']))
                if s['limit']:
                    self.assertIn(s['origin'], ('entered', 'typical', 'published', 'computed',
                                                'tool threshold'))
                    self.assertIn(s['limit'], s['line'])
                self.assertNotRegex(s['line'], '\u2014|_|\u2192')

    def test_every_number_of_a_line_is_in_the_fold(self):
        for where, r in all_rows():
            text = fold_text(r).replace(',', '')
            have = NUMBER.findall(text)
            for x in NUMBER.findall((r['short']['line'] + ' ' + r['short']['tag'])
                                    .replace(',', '')):
                with self.subTest(at=where, row=r['id'], number=x):
                    self.assertIn(x, have)

    def test_no_engine_sentence_is_lost(self):
        for name in DEMOS + MADE:
            result = fixtures.committed(name)
            v, secs = views()[name], result['setup_check']
            self.assertEqual(len(v['passes']), len(secs['passes']))
            for shown, p in zip(v['passes'], secs['passes']):
                drawn = {r['id']: r for g in shown['groups'] for r in g['rows']}
                for row in p.get('rows') or []:
                    if row['status'] not in bpl.SETUP_DRAWN:
                        continue
                    r = drawn[row['class_id']]
                    with self.subTest(result=name, at=p['label'], row=row['class_id']):
                        # the page writes the pass name its own way; the rest is the engine's
                        # and writes a source's code in words
                        said = re.sub(r'\b[A-Z]{2}-[A-Z]*\d+', '', row['sentence'].split(': ', 1)[1])
                        # the engine's "hard Al-Mg alloys" is said with what the code takes as
                        # one, so the page has that one number more
                        page = r['details'][0].split(': ', 1)[1].replace(' with 2 % Mg or more', '')
                        self.assertEqual(NUMBER.findall(page),
                                         NUMBER.findall(said))

    def test_the_page_draws_all_of_it(self):
        js = assets.APP_JS
        code = js[js.index('function rowFullHtml('):js.index('function frictionHtml(')]
        for part in ('r.name', 'r.status_words', 'r.value', 'r.limit', 'r.origin_words',
                     'r.margin', 'r.condition', 's.units', 'endsHtml(r)', 'r.details.map',
                     'thinRowHtml(r.thin', 'noiseHtml(r.noise)', 's.note', 's.tag'):
            self.assertIn(part, code)
        self.assertIn('v.rows_caveat', js)

    def test_the_caveat_is_said_once(self):
        for name, v in views().items():
            self.assertEqual(v['rows_caveat'], bpl.ROWS_CAVEAT)
            rows = json.dumps([v['passes'], v['route_rows']])
            self.assertNotIn(json.dumps(bpl.ROWS_CAVEAT), rows, name)

    def test_entered_quantities_in_the_unit_they_are_entered_in(self):
        for where, r in all_rows():
            unit = {'mill_speed': 'm/min', 'mill_force': 'kN', 'reel_tension_entry': ' N',
                    'reel_tension_exit': ' N'}.get(r['id'])
            if unit and r['short']['value']:
                with self.subTest(at=where, row=r['id']):
                    self.assertTrue(r['short']['value'].endswith(unit), r['short']['value'])
                    self.assertTrue(r['short']['limit'].endswith(unit), r['short']['limit'])

    def test_a_typical_limit_is_named_typical(self):
        row = {'class_id': 'mill_force', 'status': 'WITHIN_LIMIT', 'plain_name': 'roll force',
               'value': 851e3, 'value_unit': 'N', 'limit': 5.97e6, 'limit_unit': 'N',
               'limit_kind': 'maximum', 'limit_origin': 'entered', 'margin': 5.119e6,
               'margin_fraction': 0.857, 'margin_fraction_status': 'COMPUTED'}
        key = 'mill_limits.max_separating_force_n'
        self.assertEqual(bpl._row_short(row, {key: 'preset'})['origin'], 'typical')
        self.assertEqual(bpl._row_short(row, {key: 'you'})['origin'], 'entered')


def blank(cid):
    """An empty row of one check, as ``setup_check`` starts it."""
    reg = next(c for c in rr.register(PRODUCT) if c['id'] == cid)
    return sc._blank(reg, 'this_pass', 'P')


def gauge_pass(r=0.45, index=1, case=False):
    return {'label': 'P', 'row_index': index, 'is_case_pass': case,
            'src': {'entry_thickness_m': 100e-6, 'exit_thickness_m': 100e-6 * (1 - r)}}


class ThreeRows(unittest.TestCase):
    """Each row once where the comparison applies and once where it does not."""
    def herringbone(self, alloy, mg=None, r=0.46):
        ctx = SimpleNamespace(case={'material': {'alloy': alloy, 'magnesium_wt_pct': mg}})
        return sc._fill_herringbone(ctx, blank('herringbone'), gauge_pass(r))

    def test_herringbone(self):
        row = self.herringbone('AA5182')
        self.assertEqual((row['status'], row['risk_level']), ('OUTSIDE_LIMIT', 'HIGH'))
        self.assertEqual(self.herringbone('AA5182', r=0.3)['status'], 'WITHIN_LIMIT')
        self.assertIn('Al-Mg from 2 % Mg', bpl._row_short(row)['line'])
        row = self.herringbone('AA1235 H18', 0.0)
        self.assertEqual((row['status'], row['margin'], row['risk_level']),
                         ('NO_COMPARISON_OTHER_ALLOY', None, None))
        self.assertEqual((round(row['value'], 9), row['limit_band']), (0.46, [0.40, 0.45]))
        self.assertEqual(bpl._row_short(row)['line'],
                         'Herringbone: 46 % beside band 40 to 45 % (published, Al-Mg from 2 % '
                         'Mg only): no comparison')
        self.assertIn('AA1235 H18 is not one', sc.sentence(row))
        self.assertIn('the tool does not know whether house alloy is one',
                      sc.sentence(self.herringbone('house alloy')))

    def test_the_alloys_of_the_band(self):
        for alloy, mg, want in (
                ('AA5182', None, 'yes'), ('EN AW-5754 [AlMg3]', None, 'yes'),
                ('5052-H18', 2.5, 'yes'), ('5005', None, 'not_known'), ('5005', 0.8, 'no'),
                ('8011A', None, 'no'), ('AA1235 H18', 0.0, 'no'), ('3004', 1.0, 'no'),
                ('6061', 2.5, 'no'), ('AlMg3', None, 'yes'), ('AlMg0.5', None, 'no'),
                ('house alloy', None, 'not_known'), ('house alloy', 3.0, 'yes'),
                ('', None, 'not_known'), (None, None, 'not_known')):
            with self.subTest(alloy=alloy, mg=mg):
                self.assertEqual(bsig.hard_al_mg(alloy, mg), want)

    def skidding(self, slip, flags=(), model=None):
        case = model is None
        ctx = SimpleNamespace(result={
            'bite': {'flags': list(flags)},
            'screens': {'forward_slip': {'forward_slip_fraction': slip}},
            'schedule_sweep': {'rows': [{'label': 'P', 'forward_slip_fraction': slip,
                                         'bite_model': model}]}})
        return sc._fill_skidding(ctx, blank('skidding'), gauge_pass(case=case))

    def test_skidding(self):
        self.assertEqual(self.skidding(0.045)['status'], 'WITHIN_LIMIT')
        self.assertEqual(self.skidding(0.001)['status'], 'OUTSIDE_LIMIT')
        self.assertEqual(self.skidding(0.10, model='experimental_mattress')['status'],
                         'WITHIN_LIMIT')
        self.assertEqual(self.skidding(0.20, model='hitchcock')['status'], 'WITHIN_LIMIT')
        for row in (self.skidding(0.308, [foil_bite.LARGE_SLIP_FLAG]),
                    self.skidding(0.19, model='experimental_mattress'),
                    self.skidding(0.19, model='reduced_half_space')):
            self.assertEqual((row['status'], row['margin']), ('FORWARD_SLIP_NOT_USED', None))
            self.assertEqual(brep.sc_status_kind(row), 'not_assessed')
            self.assertIn('not used', sc.sentence(row))

    def strength(self, measured=None):
        ctx = SimpleNamespace(
            product_id='foil', sc={'measured_strength': measured},
            result={'material_selection': {'status': 'COMPUTED', 'product_id': 'foil',
                    'comparison': {'passes': [{'label': 'P', 'mean_flow_stress_pa': 180e6,
                                               'standard_min_pa': 175e6, 'sources': []}]}}})
        return sc._fill_strength(ctx, blank('strength_elongation'), [gauge_pass()], None)

    def test_strength(self):
        row = self.strength()
        self.assertEqual((row['status'], row['margin'], row['value'], row['limit']),
                         ('NO_COMPARISON_NEEDS_TENSILE_STRENGTH', None, 180e6, 175e6))
        self.assertIn('enter the tensile strength', bpl._row_short(row)['line'])
        self.assertIn('flow stress', bpl._row_short(row)['value'])
        for rm, want in ((190e6, 'WITHIN_LIMIT'), (160e6, 'OUTSIDE_LIMIT')):
            row = self.strength({'tensile_strength_pa': rm, 'provenance': 'test'})
            self.assertEqual((row['status'], row['value']), (want, rm))

    def test_the_tensile_strength_is_kept_only_when_entered(self):
        self.assertIsNone(sc._measured_strength({'tensile_strength_pa': None,
                                                 'provenance': 'x'}))
        for bad in (0, -1.0, 'x', True, float('nan')):
            with self.assertRaises(ValueError):
                sc._measured_strength({'tensile_strength_pa': bad, 'provenance': 'x'})
        q = next(q for q in bpl.SETUP_QUESTIONS if q.id == 'tensile_strength')
        self.assertEqual(q.key, 'setup_check.measured_strength.tensile_strength_pa')

    def test_a_row_not_compared_is_drawn_and_not_counted_outside(self):
        seen = set()
        for where, r in all_rows():
            if r['status'] in brep.SC_SIDE_BY_SIDE:
                seen.add(r['status'])
                self.assertIn(r['kind'], ('no_comparison', 'not_assessed'))
                self.assertIsNone(r['bar'])
                self.assertFalse(r['closest'])
        self.assertEqual(seen, set(brep.SC_SIDE_BY_SIDE))


if __name__ == '__main__':
    unittest.main()
