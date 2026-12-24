"""Engine texts corrected at their source after the role reviews (owner's decision of 2026-12-24,
SPEC29 amendment A8): the new sentences stand in the engine and in the regenerated results, the old
ones are gone from them, and a result stored before still reads the same on the page."""
import copy
import gzip
import json
from pathlib import Path
import re
import unittest

from physicroll import after_mill as am
from physicroll import band_diagnosis as bd
from physicroll import band_history as bhist
from physicroll import band_plain as bpl
from physicroll import band_products as bp
from physicroll import band_report as brep
from physicroll import band_signatures as bsig
from physicroll import band_thermal as bt
from physicroll import band_width as bw
from physicroll import recipe_record as rec
from physicroll import recipe_search as rs
from physicroll import setup_check as sc

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
DEMOS = ('battery-foil', 'lengthwise-bands', 'thin-gauge-chatter', 'bearing-order', 'mill-data',
         'realistic-header', 'setup-check', 'along-coil', 'setup-check-forces', 'recipe',
         'machine-today')
# not fixtures/thin: made before SPEC29 A7, so remaking them changes statuses and numbers too; they
# keep the old texts, as a result stored by a user does
FIXTURES = ('between_passes/waits-and-stop',
            'header_feed/one-sided-header', 'header_feed/centre-fed-header',
            'header_feed/off-centre', 'roll_set/two-backup-rolls')
AL_MG = 'Al-Mg alloys with 2 % Mg or more'

# old wording, which stands in no regenerated result
OLD = re.compile('|'.join((
    r'Catalogue: ±3 to ±5 %', r'Wetting tension the product must have', r'wetting value',
    r'\bhard (?:Al-Mg|aluminium-magnesium)', r'the standard minimum tensile strength of the',
    r'(?<!metal )interface opens above 38 % cumulative reduction \(8021', r'iron-bearing particles',
    r'light pre-stretch', r'viscous lubricant', r'raise lubricant viscosity',
    r'adjust lubricant concentration', r'friction \(lubricant change\)', r'a matte surface\.',
    r'matte patches', r'after a > 2 % reduction', r'Lambda = [\d.e-]+ \([A-Z_]+\)',
    r'the outer wraps', r'the first wraps', r'loss of inner wraps', r'water test',
    r'600-1200 Hz class', r'within the blocking limits is', r'is within the blocking limits',
    r'(?:: |transfer gauges, )within the blocking limits',
    r'hanging length ≤ 2 m \(EN 546-4, 7\.3\)')))

# an old sentence of a stored result -> the engine's sentence now: one wording on the page
SAME_ON_THE_PAGE = {
    'The tool does not predict the wetting value.': am.NO_PREDICTION,
    'a published screen for hard Al-Mg alloys': rs.TIER['herringbone_band']['origin'],
    'a published screen for hard aluminium-magnesium alloys: the recipe marks it, it does not '
    'block':
        'the tool applies it only to aluminium-magnesium alloys with 2 % Mg or more; the recipe '
        'marks it, it does not stop a pass',
    'the band is for hard Al-Mg alloys': f'the band is for {AL_MG}',
    'the standard minimum tensile strength of the >15–20 µm band':
        sc._min_strength_words('>15–20 µm'),
    'the standard minimum tensile strength of the ≤10 µm band': sc._min_strength_words('≤10 µm'),
    'Al-Fe particles of 2-3 µm do not; the interface opens above 38 % cumulative reduction (8021 '
    'pilot rolling).':
        'Al-Fe particles of 2-3 µm do not; the particle-to-metal interface opens above 38 % '
        'cumulative reduction (8021 pilot rolling).',
    'while iron-bearing particles of 2 to 3 µm did not perforate':
        'while Al-Fe particles of 2 to 3 µm did not perforate',
    'temper / light pre-stretch (about 1-2 %) before bending':
        'light skin pass or stretch (about 1 to 2 %) before bending',
    'raise friction / adjust lubricant concentration or viscosity':
        'raise friction / adjust oil additive level or viscosity',
    'raise lubricant viscosity / concentration': 'raise oil viscosity or additive level',
    'raise friction (lubricant change)': 'raise friction (change of rolling oil)',
    'repeat the pass at lower reduction or with a more viscous lubricant.':
        'repeat the pass at lower reduction or with a more viscous rolling oil.',
    'look for irregular skid marks and matte patches.':
        'look for irregular skid marks and matt patches.',
    'not at bite exit after a > 2 % reduction': 'not at bite exit after more than 2 % reduction',
    'Lambda = 0.142 (MIXED_SUBSTANTIAL_CONTACT)':
        'oil film ÷ roughness = 0.142 (MIXED_SUBSTANTIAL_CONTACT)',
    'a tight-then-loose band, worse toward the outer wraps.':
        'a tight-then-loose band, worse toward the outer laps.',
    'the tension build-up in the spans and the first wraps':
        'the tension build-up in the spans and the first laps',
    'Up to 53 % reduction from this entry gauge is within the blocking limits; the rule ends it.':
        'Up to 53 % reduction from this entry gauge is within the limits that stop a pass; the '
        'rule ends it.'}


def page(text):
    return bpl.screen_text(bpl.clean(text))


def strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    elif isinstance(x, str):
        yield x


def demo(name):
    return json.loads((ARTIFACTS / f'{name}-demo.result.json').read_text(encoding='utf-8'))


class TheEngineSaysIt(unittest.TestCase):
    def cause(self, cid):
        return next(h for h in bd.HYPOTHESES if h[0] == cid)

    def test_the_thickness_line(self):                                                  # 1
        r = next(r for r in bp.product('battery_collector_foil').reject_limits
                 if r.reject_class == 'thickness')
        self.assertEqual(r.limit_text, '±3 % (ultra-high precision), ±4 % (high) or ±5 % '
                         '(ordinary), GB/T 33143; for 10 to 16 µm only: ±2 % of nominal and ±1.0 '
                         'g/m² (T/ZZB 1203-2019, 6.3)')
        # the words say the numbers of the record, which did not change
        self.assertEqual([(round(x.high, 6), x.unit) for x in r.limits],
                         [(0.02, 'fraction'), (0.001, 'kg/m^2'), (0.03, 'fraction'),
                          (0.04, 'fraction'), (0.05, 'fraction')])

    def test_the_wetting_requirement_names_its_standard_and_gauges(self):               # 2, 3
        w = am._wetting('battery_collector_foil', {})
        self.assertEqual(w['requirement'],
                         '≥ 30 mN/m below 12 µm, ≥ 32 mN/m from 12 µm (T/ZZB 1203, 6.4)')
        self.assertEqual(w['requirement_sentence'],
                         'Wetting tension asked for by one group standard for 10 to 16 µm foil '
                         '(T/ZZB 1203, 6.4): at least 30 mN/m below 12 µm and 32 mN/m from 12 '
                         'µm. GB/T 33143 recommends at least 30 mN/m.')
        self.assertIn('GB/T 33143: ≥30 mN/m, recommended.',
                      [s.text for s in bp.product('battery_collector_foil').wettability])
        self.assertEqual(am._wetting('battery_thick_collector_foil', {})['requirement_sentence'],
                         am.NO_REQUIREMENT)
        self.assertEqual(am.NO_PREDICTION, 'The tool does not predict the wetting tension.')

    def test_the_alloys_of_the_herringbone_band(self):                                  # 4
        s = bsig.herringbone_screen(0.42, 0.003)
        for t in (s['reasons'][0], s['threshold_basis'], s['limitations'][0],
                  brep.SETUP_STATUS_WORDS['NO_COMPARISON_OTHER_ALLOY'],
                  rs.TIER['herringbone_band']['origin']):
            self.assertIn(AL_MG, t)

    def test_the_strength_row_names_its_table(self):                                    # 5
        self.assertEqual(sc._min_strength_words('>10–13 µm'),
                         'minimum tensile strength, GB/T 33143 Table 9, above 10 up to 13 µm')
        self.assertEqual(sc._min_strength_words(None),
                         'minimum tensile strength, GB/T 33143 Table 9')
        for b in bp.COLLECTOR_BANDS:
            for o in b.options:
                if o.standard_min_rm_pa is not None:
                    self.assertIn('Table 9', o.standard_min_rm_pa.note)

    def test_the_pinhole_context(self):                                                 # 6
        self.assertIn('the particle-to-metal interface opens above 38 %',
                      bp.PINHOLE_CONTEXT[0].text)
        self.assertIn('while Al-Fe particles', bp.PINHOLE_POUCH_FOIL_CONTEXT['text'])

    def test_the_causes(self):                                                          # 7, 9 to 11
        self.assertIn('light skin pass or stretch (about 1 to 2 %) before bending',
                      self.cause('yield_point_bending_marks')[4])
        self.assertIn('raise oil viscosity or additive level',
                      self.cause('herringbone_lubricant_film_breakdown')[4])
        self.assertIn('more viscous rolling oil',
                      self.cause('herringbone_lubricant_film_breakdown')[3])
        self.assertIn('raise friction / adjust oil additive level or viscosity',
                      self.cause('third_octave_self_excited_chatter')[4])
        skid = self.cause('skidding_loss_of_forward_slip')
        self.assertIn('raise friction (change of rolling oil)', skid[4])
        self.assertIn('matt surface', skid[2])
        self.assertIn('outer laps', self.cause('incoming_ridge_coil_buildup')[2])
        self.assertIn("(pattern paper and the mill's own coolant, at standstill)",
                      self.cause('nozzle_thermal_stripe')[3])
        self.assertIn('(500-1200 Hz)', self.cause('fifth_octave_roll_stack_resonance')[3])

    def test_no_old_sentence_in_the_causes_and_rules(self):
        for t in strings(json.loads(json.dumps([bd.HYPOTHESES, sc.BASIS, am.COATING_LIMITATIONS,
                                                rs.TIERS, rec.NO_MODEL_CELLS, rec.OUT_OF_SCOPE,
                                                [(r.defects, r.mechanism, r.check)
                                                 for r in bhist.RULES]]))):
            self.assertNotRegex(t, OLD)

    def test_the_stickiness_limit_has_its_scope(self):                                  # 13
        for pid in ('household_foil', 'household_foil_heavy_duty'):
            r = next(r for r in bp.product(pid).reject_limits if r.reject_class == 'stickiness')
            self.assertEqual(r.limit_text,
                             'hanging length ≤ 2 m (EN 546-4, 7.3; fully annealed foil, 6 to 50 µm)')

    def test_compared_strings_are_left(self):
        """Two texts are looked up as strings by the summary layer, so they stay as they were."""
        self.assertIn('worse toward outer wraps', bpl.CRITERIA)
        self.assertTrue(any(t.startswith('Measure the dyne level')
                            for t in bt.THERMAL_MEASUREMENTS))
        self.assertTrue(any(k == 'Measure the dyne level' for k, _ in bpl.SHORT_LINES))


class TheStoredResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {n: demo(n) for n in DEMOS}
        for n in FIXTURES:
            p = ROOT / 'tests' / 'fixtures' / f'{n}.result.json.gz'
            cls.results[n] = json.loads(gzip.decompress(p.read_bytes()))

    def test_no_old_text_is_left(self):
        for name, r in self.results.items():
            for t in strings({k: v for k, v in r.items() if k != 'inputs'}):   # the case's notes
                self.assertNotRegex(t, OLD, name)

    def test_the_new_texts_are_there(self):
        def has(name, *parts):
            text = json.dumps(self.results[name], ensure_ascii=False)
            for p in parts:
                self.assertIn(p, text, name)
        for n in DEMOS:
            has(n, "(pattern paper and the mill's own coolant, at standstill)", '(500-1200 Hz)',
                'worse toward the outer laps', 'raise friction (change of rolling oil)',
                f'(onset typically ~0.40-0.45 on {AL_MG})')
        has('setup-check', '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T 33143',
            'Wetting tension asked for by one group standard for 10 to 16 µm foil',
            'does not predict the wetting tension', 'oil film ÷ roughness = ',
            'minimum tensile strength, GB/T 33143 Table 9, above 15 up to 20 µm',
            f'the tool applies the band only to {AL_MG}', 'the particle-to-metal interface opens above 38 %')
        has('recipe', 'is within the limits that stop a pass;', 'and the first laps needs',
            'only to Al-Mg alloys with 2 % Mg or more, and AA1235 is not one')
        has('thin-gauge-chatter', 'after more than 2 % reduction')

    def test_no_old_text_in_the_reports(self):
        for n in DEMOS:
            t = (ARTIFACTS / f'{n}-demo.report.html').read_text(encoding='utf-8')
            for part in ('hard Al-Mg', 'water test', 'the outer wraps', '600-1200 Hz class',
                         'wetting value', 'Catalogue: ±3'):
                self.assertNotIn(part, t, n)


class AResultStoredBefore(unittest.TestCase):
    def test_old_and_new_read_the_same(self):
        for old, new in SAME_ON_THE_PAGE.items():
            with self.subTest(old=old):
                self.assertNotEqual(old, new)
                self.assertEqual(page(old), page(new))

    def test_the_names_change_nothing_in_the_new_texts(self):
        for new in SAME_ON_THE_PAGE.values():
            for a, b in bpl._ENGINE_NAMES:
                self.assertEqual(a.sub(b, new), new)
            self.assertNotIn('blocking limits', new)

    def test_the_summary_of_a_result_with_the_old_texts(self):
        """The set-up worked example with the renamed texts put back as they were stored."""
        new = demo('setup-check')
        back = (('The tool does not predict the wetting tension.',
                 'The tool does not predict the wetting value.'),
                ('minimum tensile strength, GB/T 33143 Table 9, above 15 up to 20 µm',
                 'the standard minimum tensile strength of the >15–20 µm band'),
                (sc.HERRINGBONE_NOTE,
                 'Szucs et al. 2020 and Alcoa citing Schey; the bands are for hard Al-Mg alloys'),
                (f'the onset band, 40 to 45 % reduction ({sc.HERRINGBONE_BASIS}), is applied only to '
                 f'{AL_MG}, and',
                 'the published onset band, 40 to 45 % reduction, is for hard Al-Mg alloys, and'),
                (f'the onset band of 0.40 to 0.45 reduction, {sc.HERRINGBONE_BASIS}',
                 'the published onset band of 0.40 to 0.45 reduction'),
                ("against the tool's band)", 'against the published bands)'),
                ('the particle-to-metal interface opens', 'the interface opens'),
                ('while Al-Fe particles', 'while iron-bearing particles'),
                ('raise friction (change of rolling oil)', 'raise friction (lubricant change)'),
                ('raise oil viscosity or additive level',
                 'raise lubricant viscosity / concentration'),
                ('light skin pass or stretch (about 1 to 2 %)',
                 'temper / light pre-stretch (about 1-2 %)'),
                ('oil film ÷ roughness = ', 'Lambda = '), ('outer laps', 'outer wraps'))
        text = json.dumps(new, ensure_ascii=False)
        for a, b in back:
            self.assertIn(a, text)
            text = text.replace(a, b)
        old = json.loads(text)
        for make in (bpl.setup_summary, bpl.plain_summary):
            a, b = (json.loads(json.dumps(make(copy.deepcopy(r)))) for r in (old, new))
            self.assertEqual(shown(a), shown(b), make.__name__)


def shown(x):
    """The summary without the engine's raw fields, which the page does not show."""
    if isinstance(x, dict):
        return {k: shown(v) for k, v in x.items() if k not in bpl.SCREEN_RAW_KEYS}
    return [shown(v) for v in x] if isinstance(x, list) else x


if __name__ == '__main__':
    unittest.main()
