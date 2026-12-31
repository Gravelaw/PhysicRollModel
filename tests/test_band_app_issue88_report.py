"""Issue 88, family 8: the report's first page, its plain headings and what it keeps.

``fixtures/report_text/before-95faf67.json.gz`` holds every sentence of the reports as they were at
commit 95faf67 (the set-up rows of family 3 in, before the first page): the eleven worked examples, the five set-up examples as the
app reports them, and one run per rule-based kind. Each must still be in the report, on the first
page or in an appendix; a label that was given a plain name is in ``RENAMED``. Made from an untouched
checkout of the commit, this file copied into its ``tests``:
``BAND_REPORT_TEXT_WRITE=<file> python -m unittest tests.test_band_app_issue88_report``."""
import copy
import gzip
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import report_front as front
from tests import before_a12
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests' / 'fixtures' / 'report_text' / 'before-95faf67.json.gz'
WRITE = os.environ.get('BAND_REPORT_TEXT_WRITE')
INLINE = {'a', 'b', 'strong', 'em', 'i', 'code', 'span', 'sub', 'sup', 'tspan', 'small'}
VOID = {'br', 'col', 'path', 'rect', 'circle', 'img', 'input', 'meta', 'line', 'polyline',
        'polygon', 'ellipse', 'use', 'hr'}


class _Blocks(HTMLParser):
    """The text of each block of a page, in order."""

    def __init__(self):
        super().__init__()
        self.out, self.now, self.skip = [], '', 0

    def _end(self):
        t = re.sub(r'\s+', ' ', self.now).strip()
        if t:
            self.out.append(t)
        self.now = ''

    def handle_starttag(self, tag, attrs):
        if tag == 'style':
            self.skip += 1
        if tag not in INLINE:
            self._end()

    def handle_endtag(self, tag):
        if tag == 'style':
            self.skip -= 1
        if tag not in INLINE and tag not in VOID:
            self._end()

    def handle_data(self, data):
        if not self.skip:
            self.now += data


def blocks(html):
    p = _Blocks()
    p.feed(html)
    p._end()
    return p.out


def sentences(html):
    out = {}
    for b in blocks(html):
        for s in re.split(r'(?<=[.!?:;]) ', b):
            if re.search(r'[A-Za-z0-9]', s):
                out[s] = True
    return list(out)


def fault_results():
    presets = {p['id']: p for p in bpl.presets(fixtures.worked_examples())}
    return {f'fault-{k}': bd.diagnose(fixtures.fault_case(k, presets)[1])
            for k in fixtures.FAULT_LOOKS}


def results():
    """{name: result} of every report compared. The foil examples are read as they were before
    SPEC29 A12, which changed their numbers: what is compared here is the page."""
    out = {}
    for name, (_, way) in fixtures.DEMOS.items():
        if (before_a12.RESULTS / f'{name}.result.json.gz').exists():
            out[name] = before_a12.result(name)
        else:
            out[name] = json.loads((fixtures.ARTIFACTS / f'{name}.result.json').read_text('utf-8'))
        if way == 'setup':
            out[name + '--app'] = dict(out[name], path='setup')      # as fixtures.committed
    out.update(fault_results())
    return out


A12_TEXTS = {
    # SPEC29 A12: the first estimates of a thickness fault with friction by gauge, one more
    # entered value, the chatter score of the thin-gauge example, and the heat table computed
    'about 0.18 % thinner.': 'about 0.25 % thinner.',
    'about 3.7 % thinner.': 'about 5.4 % thinner.', 'about 0.71 % at the exit.':
    'about 0.6 % at the exit.', 'about 0.61 % thicker.': 'about 0.88 % thicker.',
    'A 2 % swing in hardness gives about 1.7 % in exit gauge (2 % is one supplier\'s example).':
        'A 2 % swing in flow stress gives about 2 % in exit gauge (2 % is one supplier\'s example '
        'of hardness variation).',
    "81 left at the starting point's values.": "82 left at the starting point's values.",
    '18 / 0': '16 / 0', 'score 18;': 'score 16;'}
# old label: the plain name it has now
RENAMED = {
    'Leading hypotheses': 'The causes that fit best',
    # issue 88, family 4: no "rejected" and no dash in a heading
    'what the product is rejected on': 'the closest limits',
    'closed-gap rolling likely — not modelled': 'closed-gap rolling likely, not modelled',
    'Next measurements': 'What to check next',
    'Key model numbers': 'Main numbers of the roll-gap model',
    'Chatter stability': 'Chatter: the speed where vibration starts to grow',
    'Pass-schedule sweep': 'The chatter check for every pass of the route',
    'Same passes at the case friction (gauge effect alone)':
        'Every pass at one friction (the effect of gauge alone)',
    'Frequency-speed map': 'Vibration sources against speed',
    'Resonant crossings (order-locked source meets a stand mode, ':
        'Speeds where a source meets a natural frequency of the stand (',
    'Forced response and time trace': 'How much roll run-out shows on the strip',
    'Simulated exit thickness trace': 'Computed exit thickness over time',
    'Other screens': 'Other checks',
    'Which family of causes': 'Along or across the strip',
    'Transverse-band (chatter) screening': 'Marks across the strip (chatter)',
    'Levers if this is the cause.': 'What to change if this is the cause.',
    'Computed lever directions.': 'Which way to change it, as computed.',
    'hypothesis (click for evidence)': 'cause, with its evidence',
    'Lueders susceptibility': 'yield-point (Lüders) marks: is the metal prone',
    'pass reduction vs Lueders': 'yield-point (Lüders) marks: does the pass suppress them',
    'bite source': 'roll-gap model used',
    'Standing CONTRADICTED = at least one strong contradiction;':
        'Does not fit: at least one strong contradiction.',
    'CONSISTENT_LEADING = highest non-contradicted score, at least 3;':
        'Fits best: the highest score without one, at least 3.',
    'NOT_ASSESSABLE = no supporting or contradicting evidence.':
        'Cannot tell: no evidence for or against.'}
# the metallurgy review of 2026-12-23: corrected or named the one way
RENAMED.update({
    'A 2 % swing in hardness gives about 1.7 % in exit gauge (2 % is one supplier\'s example).':
        'A 2 % swing in flow stress gives about 1.7 % in exit gauge (2 % is one supplier\'s example '
        'of hardness variation).',
    'the strip strength': 'the flow stress',
    'Uneven cooling and settling in casting leave bands':
        'Segregation and settled grain refiner in the cast strip, or uneven cooling, leave bands',
    'Work out coil width in m': 'Then work out coil width in m',
    'the standard for annealed foil allows 2 m of hanging foil to pull the laps apart;':
        'EN 546-4 passes fully annealed foil of 6 to 50 µm if at most 2 m of hanging foil unwinds '
        'it;'})
# engine texts corrected at the source (owner's decision of 2026-12-24, SPEC29 A8): words only
# SPEC29 A10: outside Al-Mg alloys with 2 % Mg or more the reduction is no longer set beside the
# herringbone band, so its reading, its count of evidence and its rank words are other ones
_NOT_SET_BESIDE = 'not compared: the tool applies its band only to Al-Mg alloys with 2 % Mg or more;'
TENTH_CELLS = {
    '3 / 6': '1 / 6', 'ELEVATED': _NOT_SET_BESIDE, 'HIGH': _NOT_SET_BESIDE,
    '>= 0.40 (< 0.25 contradicts)': _NOT_SET_BESIDE,
    'evidence (2 supports, 1 contradicts, 0 neutral, 2 not observed)':
        'evidence (1 supports, 1 contradicts, 1 neutral, 2 not observed)',
    'raise lubricant viscosity / concentration;':
        'raise the oil additive level; change the oil viscosity (sources disagree on the direction '
        'for foil);',
    'repeat the pass at lower reduction or with a more viscous lubricant.':
        'repeat the pass at lower reduction.'}
TENTH_SCREEN = re.compile(r'^HERRINGBONE_RISK_(?:LOW|ELEVATED|HIGH)(?=, contact length (?!6\.995 ))')   # 6.995 mm: AA5052, still compared
ENGINE_TEXTS = {
    '±2 % of nominal;': '±2 % of nominal and ±1.0 g/m² (T/ZZB 1203-2019, 6.3)',
    'Catalogue:': '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T 33143;',
    '±3 to ±5 % (GB/T 33143).': '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T '
                                '33143;',
    'Wetting tension the product must have:':
        'Wetting tension asked for by one group standard for 10 to 16 µm foil (T/ZZB 1203, 6.4):',
    '≥ 30 mN/m below 12 µm, ≥ 32 mN/m from 12 µm (T/ZZB 1203, 6.4).':
        'at least 30 mN/m below 12 µm and 32 mN/m from 12 µm.',
    'wetting value': 'wetting tension',
    'hard Al-Mg alloys': 'Al-Mg alloys with 2 % Mg or more',
    'hard aluminium-magnesium alloys': 'aluminium-magnesium alloys with 2 % Mg or more',
    'the standard minimum tensile strength of the >15–20 µm band':
        'minimum tensile strength, GB/T 33143 Table 9, above 15 up to 20 µm',
    'the interface opens above': 'the particle-to-metal interface opens above',
    'iron-bearing particles': 'Al-Fe particles',
    'temper / light pre-stretch (about 1-2 %)': 'light skin pass or stretch (about 1 to 2 %)',
    'a more viscous lubricant': 'a more viscous rolling oil',
    'raise lubricant viscosity / concentration': 'raise oil viscosity or additive level',
    'adjust lubricant concentration or viscosity': 'adjust oil additive level or viscosity',
    'raise friction (lubricant change)': 'raise friction (change of rolling oil)',
    'marks and a matte surface.': 'marks and a matt surface.',
    'marks and matte patches.': 'marks and matt patches.',
    'after a > 2 % reduction': 'after more than 2 % reduction',
    'the outer wraps': 'the outer laps', 'the first wraps': 'the first laps',
    '(pattern paper or water test)': "(pattern paper and the mill's own coolant, at standstill)",
    '(600-1200 Hz class)': '(500-1200 Hz)',
    'within the blocking limits': 'within the limits that stop a pass'}
# the last old words, renamed at the source (SPEC29 A9, the seventh recorded exception)
SEVENTH_TEXTS = {
    'Lambda < 1': 'oil film ÷ roughness below 1', 'Lambda > 3': 'oil film ÷ roughness above 3',
    'Lambda = ': 'oil film ÷ roughness = ', ' um, Lambda ': ' um, oil film ÷ roughness ',
    'no matte sheet': 'no matt sheet', 'bright/matte': 'bright/matt',
    'wrap by wrap': 'lap by lap', 'fixed to the mother coil': 'fixed to the incoming coil',
    'laps and follows the mother coil.': 'laps and follows the incoming coil.',
    'first-wrap holding': 'how the first laps hold', '1.5 wraps': '1.5 laps',
    ' wraps': ' laps', 'Wraps ': 'Laps ',
    'Closest to a blocking limit:': 'Closest to a limit that stops a pass:',
    'the blocking tiers': 'the limits that stop a pass',
    'published product limit blocking:': 'published product limit stopping a pass:',
    'H / phi a wrap [D': 'H / phi a lap [D', 'herringbone band (marks, does not block)': 'herringbone band',
    ' (marks, does not block)': ' (only marks)',
    'marks a pass and does not block it': 'marks a pass and does not stop it',
    'A step, wrap or mandrel feature': 'A step, a lap or a mandrel feature',
    # the herringbone band is the tool's reading, not a published limit
    'the bands are for Al-Mg alloys with 2 % Mg or more, read as CIT':
        'the tool applies the band only to Al-Mg alloys with 2 % Mg or more, read as FT',
    'the published onset band, 40 to 45 % reduction, is for ':
        'the onset band, 40 to 45 % reduction (our reading of one laboratory series), is applied only '
        'to ',
    'the published onset band of 0.40 to 0.45 reduction':
        'the onset band of 0.40 to 0.45 reduction, our reading of one laboratory series',
    '2020 and Alcoa citing Schey;': '2020, 5754-O at sheet gauge;',
    'the band is for Al-Mg': 'the tool applies the band only to Al-Mg',
    'against the published bands)': "against the tool's band)"}
# the herringbone band of the recipe search, not for the AA1235 of the example (SPEC29 A9): an old
# sentence of the recipe part, and what stands there now
_BAND = 'the herringbone band of 40 % reduction (a published screen for hard Al-Mg alloys)'
_NO_COMPARISON = ('no comparison: the onset band, 40 to 45 % reduction (our reading of one laboratory '
                  'series), is applied only to Al-Mg alloys with 2 % Mg or more, and AA1235 is not one.')
_LIMITS = ('for an Al-Mg alloy with 2 % Mg or more, the herringbone band only mark it unless you make '
           'them stop it')
HERRINGBONE = {
    'published band 40 to 45 % published': 'band 40 to 45 % our reading',
    '38 with no window, 8 outside the window the tool computes, 24 inside the window the tool '
    'computes (a comparison, not a verdict).':
        '42 with no window, 6 outside the window the tool computes, 21 inside the window the tool '
        'computes (a comparison, not a verdict).',
    '8 with no window, 2 outside the window the tool computes, 4 inside the window the tool '
    'computes.':
        '9 with no window, 2 outside the window the tool computes, 3 inside the window the tool '
        'computes.',
    '8 with no window, 3 outside the window the tool computes, 3 inside the window the tool '
    'computes.':
        '9 with no window, 2 outside the window the tool computes, 3 inside the window the tool '
        'computes.',
    '8 with no window, 5 inside the window the tool computes, 1 outside the window the tool '
    'computes.':
        '9 with no window, 4 inside the window the tool computes, 1 outside the window the tool '
        'computes.',
    # your pass S3 has no proposed pass beside it: only values with a window are listed
    '5 inside the window the tool computes, 1 outside the window the tool computes.':
        '5 inside the window the tool computes.',
    '41.2 %': '5 inside the window the tool computes.',
    '4 marks outside a marking tier on the proposed passes (each pass says which);':
        'The reduction is shown beside the herringbone band of 40 % and is not compared: the tool '
        'applies the band only to Al-Mg alloys with 2 % Mg or more (its own reading), and AA1235 is '
        'not one.',
    'a marking tier does not block.':
        'No published limit on the reduction per pass was found for foil alloys, so the search does '
        'not judge it.',
    'Outside a marking tier (it marks, it does not block):': _NO_COMPARISON,
    _BAND + '.': _NO_COMPARISON,
    'inside the window the tool computesfrom ' + _BAND: _NO_COMPARISON,
    'outside the window the tool computesfrom ' + _BAND + ' (a marking tier:': _NO_COMPARISON,
    'it marks, it does not block)': _NO_COMPARISON,
    'a published screen for hard aluminium-magnesium alloys:': _NO_COMPARISON,
    'the recipe marks it, it does not block.': _NO_COMPARISON,
    'against the published herringbone band of 40 % (published);':
        'beside the herringbone band of 40 % (our reading of one laboratory series);',
    'The published herringbone band of 40 % (published)':
        'eside the herringbone band of 40 % (our reading of one laboratory series)',
    'Entered mill limits and the published product limit block;':
        'Entered mill limits and the published product limit stop a pass;',
    "the roll-gap model's range and the herringbone band mark unless you make them block;": _LIMITS,
    'the count under each tier set the search ran is shown (L-RECIPE-04).':
        'the count under each set of limits the search ran is shown (L-RECIPE-04).',
    "the entered mill limits, the published product limit, the roll-gap model's range and the "
    'herringbone band blocking:':
        "the entered mill limits, the published product limit and the roll-gap model's range "
        'stopping a pass:'}
FILM_NOTE = re.compile(r'(?<= um, )Lambda (?=[\d.]+ \([A-Z_]+\))')
FILM_RATIO = re.compile(r'\bLambda (?== [\d.]+ \(MIXED_SUBSTANTIAL_CONTACT\))')
# the case's own note keeps its words
NOT_THE_ENGINE = 'setup_check.recipe in propose mode'
# a whole cell or heading
RENAMED_WHOLE = {
    'Levers': 'What moves the chatter speed, and other checks',
    'Hypotheses': 'Every cause, with its evidence', 'screen': 'check',
    'criterion': 'what is compared', 'verdict': 'reading',
    'CONSISTENT_LEADING': 'fits best', 'CONSISTENT': 'fits', 'CONTRADICTED': 'does not fit',
    'WEAKENED': 'weakened', 'NOT_ASSESSABLE': 'cannot tell',
    'derived_slab_hitchcock': 'derived slab hitchcock', 'SUPPORTS': 'speaks for it',
    'CONTRADICTS': 'speaks against it', 'NEUTRAL': 'neutral', 'NOT_OBSERVED': 'not observed'}
# said by the first page or the appendix "About this report" in other words
GONE = {
    'Band / chatter-mark root-cause screening', 'A screening result on synthetic inputs.',
    'This is an unvalidated screening result on synthetic inputs.',
    'Nothing here has been compared with plant data.',
    "Not marked as the person's own mill values:", 'the case is synthetic.', 'synthetic.',
    # SPEC29 A12 fix 6: the lengthwise-bands example now computes these rows
    'spray-coefficient rows not computed:',
    'set model_options.thermal_sensitivity to "full" (a few seconds)'}


CODE = re.compile(r'\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b')


# what the council review of 2026-12-29 changed (SPEC29 amendment A11): the skidding cause of eight
# examples and the drive vibration of one, a remedy, checks by hand with the mill stopped, the power
# of a foil pass and the row without a flash point
COUNCIL = {
    '0 / 8': '0 / 6',
    'evidence (0 supports, 2 contradicts, 1 neutral, 1 not observed)':
        'evidence (0 supports, 1 contradicts, 2 neutral, 1 not observed)',
    'evidence (0 supports, 1 contradicts, 3 neutral, 0 not observed)':
        'evidence (0 supports, 2 contradicts, 2 neutral, 0 not observed)',
    'raise reduction slightly':
        'lower the reduction, or raise the exit tension or lower the entry tension',
    'At foil gauge the roll-gap model has a large forward slip that overstates the friction power:':
        'At foil gauge the roll-gap model has a large forward slip, which overstates the friction '
        'power,',
    'the mill drive is an upper estimate there.':
        'the mill drive may be too high or too low there.',
    'no oil flash point entered.': 'no oil flash point entered (data sheets of three foil-rolling',
    'Clean the roll wipers and note whether the bands change.':
        'Clean the roll wipers with the mill stopped and locked out, and note whether the bands '
        'change.',
    'Feel the coil edge;': 'Feel the edge of the standing coil;',
    'Look at the guides and wipers for black deposits, clean them, and look again.':
        'Look at the guides and wipers for black deposits, clean them with the mill stopped and '
        'locked out, and look again.',
    'Step the ironing-roll load, then the speed, one at a time, and feel the coil.':
        'feel the coil once the reel stands still.',
    'Strike a straight line from core to outside on the coil end while winding;':
        'Stop the reel part-way, strike a straight line from core to outside on the coil end and '
        'wind on;',
    'Walk the line at that place across the width;':
        'With the mill stopped and locked out, walk the line at that place across the width;'}


def renamed(s):
    """The sentence with today's labels; a code of the result file in plain words."""
    if s in COUNCIL:
        return COUNCIL[s]
    if s in RENAMED_WHOLE:
        return RENAMED_WHOLE[s]
    if s in HERRINGBONE:
        return HERRINGBONE[s]
    if s in TENTH_CELLS:
        return TENTH_CELLS[s]
    if TENTH_SCREEN.search(s):
        return TENTH_SCREEN.sub('no comparison other alloy', s)
    if FILM_NOTE.search(s):
        return FILM_NOTE.sub('oil film ÷ roughness ', s)
    if FILM_RATIO.search(s):                              # the code of the regime stands as it was
        return FILM_RATIO.sub('oil film ÷ roughness ', s)
    for a, b in {**RENAMED, **({} if NOT_THE_ENGINE in s else ENGINE_TEXTS), **A12_TEXTS}.items():
        s = s.replace(a, b)
    for a, b in ({} if NOT_THE_ENGINE in s else SEVENTH_TEXTS).items():
        s = s.replace(a, b)
    return CODE.sub(lambda m: brep._txt(m.group(0)), s)


R = {}


def every():
    if not R:
        R.update({n: (r, brep.render_band_report(r)) for n, r in results().items()})
    return R


class NothingLost(unittest.TestCase):
    maxDiff = None

    def test_every_sentence_is_still_in_the_report(self):
        if WRITE:
            got = {n: sentences(h) for n, (_, h) in every().items()}
            pool = sorted({s for x in got.values() for s in x})
            at = {s: i for i, s in enumerate(pool)}
            text = json.dumps({'commit': '95faf67', 'sentences': pool,
                               'pages': {n: [at[s] for s in x] for n, x in got.items()}},
                              ensure_ascii=False, separators=(',', ':'))
            Path(WRITE).write_bytes(gzip.compress(text.encode('utf-8'), 9, mtime=0))
            self.skipTest('the fixture was written, nothing compared')
        old = json.loads(gzip.decompress(FIXTURE.read_bytes()))
        self.assertEqual(sorted(old['pages']), sorted(every()))
        lost = {}
        for name, at in old['pages'].items():
            here = set(sentences(every()[name][1]))
            text = ' '.join(blocks(every()[name][1]))
            for s in (old['sentences'][i] for i in at):
                if name.startswith('fault-'):         # entered by a person: not "synthetic"
                    s = s.replace('SYNTHETIC_INPUTS, ', '')
                if s in here or s in text or s in GONE:
                    continue
                if renamed(s) not in text and renamed(s).rstrip(':') + '.' not in text:
                    lost.setdefault(s, []).append(name)
        self.assertEqual({k: v[:3] for k, v in list(lost.items())[:60]}, {}, len(lost))


    def test_every_corrected_engine_text_was_in_the_reports(self):
        pool = json.loads(gzip.decompress(FIXTURE.read_bytes()))['sentences']
        self.assertEqual([a for a in ENGINE_TEXTS if not any(a in s for s in pool)], [])
        self.assertEqual(len(ENGINE_TEXTS), 24)
        self.assertEqual(sum(bool(FILM_RATIO.search(s)) for s in pool), 7)


def first(html):
    return html[html.index('<h1>'):html.index('<div class="report-body">')]


def appendices(html):
    return html[html.index('<div class="appendices">'):]


def made(answers, preset='foil_mill'):
    """The first page of a set-up or fault run a person entered, without a band run."""
    p = next(x for x in bpl.presets(band_app.load_worked_examples()) if x['id'] == preset)
    a = bpl.answers_from_case(p['case'])
    a.update({k: v for k, v in answers.items() if k != 'values'})
    a['values'].update(answers.get('values') or {})
    case, _ = bpl.apply_profile(bpl.case_from_answers(a, p), 'quick')
    return bd.diagnose(case)


class FirstPage(unittest.TestCase):
    HEADS = ('The result', 'What this is, and what it is not', 'What was entered',
             'Key to the source codes')

    def test_every_report_has_it_first_and_whole(self):
        for name, (r, html) in every().items():
            with self.subTest(name=name):
                page = first(html)
                self.assertTrue(html.index('<h1>') < html.index('<div class="repfront">')
                                < html.index('<div class="report-body">')
                                < html.index('<div class="appendices">'))
                at = [page.index(f'<h2>{h}</h2>') for h in self.HEADS]
                self.assertEqual(at, sorted(at))
                for label in ('Case', 'Date of the run', 'Version', 'Inputs'):
                    self.assertIn(f'<dt>{label}</dt>', page)
                text = ' '.join(blocks(page))
                self.assertEqual(text.count('compared with plant data'), 1)
                self.assertNotIn('\u2014', text)
                self.assertIsNone(re.search(r'\b(None|nan|null|verdict)\b', text))

    def test_the_result_is_the_one_of_the_page(self):
        for name, (r, html) in every().items():
            with self.subTest(name=name):
                s, page = bpl.plain_summary(r), first(html)
                if r.get('path') == 'setup':
                    v = s['setup_view']
                    said = [v['headline'].get('short') or v['headline']['text'],
                            v['closest_counts'], v['trust_line']]
                    said += [p['closest']['margin'] for p in v['passes'][-front.MAX_ROWS:]
                             if p['closest']]
                else:
                    said = [s['headline'].get('lead') or s['headline']['text'],
                            s['headline']['screened'], s['trust'].get('short') or '']
                for t in said:
                    self.assertIn(brep._e(t), page)

    def test_no_code_word_on_it(self):
        for name, (_, html) in every().items():
            text = ' '.join(blocks(first(html)))
            text = text.replace(_name(html), '')
            self.assertEqual(CODE.findall(text), [], name)
            self.assertEqual(re.findall(r'\b[a-z]+_[a-z_]+\b', text), [], name)

    def test_the_date_and_the_version_are_the_run_s(self):
        r = every()['fault-holes'][0]
        page = first(brep.render_band_report(
            r, {'date': '2026-03-04T05:06:07+00:00', 'version': '9.8.7'}))
        self.assertIn(front.run_date('2026-03-04T05:06:07+00:00'), page)
        self.assertRegex(front.run_date('2026-03-04T05:06:07+00:00'),
                         r'^2026-03-0[345] \d\d:\d\d \(UTC[+-]\d\d:\d\d\)$')
        self.assertIn('PhysicRoll 9.8.7', page)
        self.assertIn('from a source checkout, no version', first(brep.render_band_report(
            r, {'version': 'source checkout'})))

    def test_without_a_run_it_says_so_and_never_changes(self):
        r, html = every()['bearing-order-demo']
        self.assertIn(front.NO_DATE, first(html))
        self.assertIn(front.NO_VERSION, first(html))
        self.assertEqual(html, brep.render_band_report(copy.deepcopy(r)))


def _name(html):
    return re.search(r'<dt>Case</dt><dd><strong>(.*?)</strong>', html).group(1)


class WhoseInputs(unittest.TestCase):
    def test_a_run_a_person_entered_is_not_called_synthetic(self):
        for name, (r, html) in every().items():
            if name.startswith('fault-'):
                with self.subTest(name=name):
                    self.assertIn('Entered by the user: ', first(html))
                    # the typical mill's oil has the word in its name
                    self.assertNotIn('synthetic', html.lower().replace('oil (synthetic)', ''))

    def test_a_worked_example_says_so(self):
        for name, (_, html) in every().items():
            if name.endswith('-demo'):
                self.assertIn('A worked example or a test case: its file marks', first(html))

    def test_own_values_are_the_user_s_word(self):
        r = made({'own_mill': True, 'values': {'fault_kind': 'holes'}})
        line = front.inputs_line(r)
        self.assertIn('marked as the mill\'s own; the app has not checked them', line)

    def test_a_case_file_given_as_real(self):
        r = {'inputs': {'notes': []}, 'synthetic': False}
        self.assertIn('given as real ones', front.inputs_line(r))


class Appendices(unittest.TestCase):
    def test_what_was_entered_is_there_in_full(self):
        for name, (r, html) in every().items():
            with self.subTest(name=name):
                out = appendices(html)
                self.assertIn(f'<h2>{front.ENTERED_TITLE}</h2>', out)
                for _, words, value, _, _ in front._answers(r):
                    self.assertIn(f'<td>{brep._e(words)}</td><td>{brep._e(value)}', out)

    def test_every_source_code_is_in_the_key(self):
        known = bprod.sources()
        for name, (_, html) in every().items():
            with self.subTest(name=name):
                key = html[html.index(front.SOURCES_TITLE):] if front.SOURCES_TITLE in html else ''
                text = re.sub(r'<style.*?</style>|<[^>]+>', ' ', html, flags=re.S)
                for code in known:
                    if re.search(rf'(?<![\w-]){re.escape(code)}(?![\w-])', text):
                        self.assertIn(f'<code>{brep._e(code)}</code>', key)

    def test_no_heading_is_a_code_word(self):
        for name, (_, html) in every().items():
            for h in re.findall(r'<h[1-4][^>]*>(.*?)</h[1-4]>', html):
                self.assertIsNone(CODE.search(h), (name, h))
                self.assertNotRegex(h, r'(?i)hypothes|lever|root-cause|verdict')

    def test_the_standings_are_the_page_s_words(self):
        for k, v in brep.STANDING_LABELS.items():
            self.assertEqual(v.lower(), bpl.STANDING_WORDS[k].lower())


class CasesTheFormCannotShow(unittest.TestCase):
    """A report is also made from results the app's form does not produce."""

    def test_a_value_per_roll_end_is_named_not_listed(self):
        r = copy.deepcopy(fixtures.committed('battery-foil-demo'))
        r['inputs']['width_model']['roll_ends'] = {'end_htc_w_m2k': [0.0, 0.0],
                                                   'end_temperature_k': 400.0}
        with self.assertRaises(TypeError):                 # the form's own reading still refuses it
            bpl.answers_from_case(r['inputs'])
        html = brep.render_band_report(r)
        self.assertIn('<div class="repfront">', html)
        out = appendices(html)
        self.assertIn('Not listed, because the case file gives them in a form the questions '
                      'cannot show', out)
        self.assertIn(bpl.QUESTION_BY_ID['re_end_loss'].wording.rstrip('?'), out)

    def test_a_lean_set_up_run_has_the_first_page(self):
        r = copy.deepcopy(fixtures.committed('setup-check-demo'))
        self.assertEqual(r['path'], 'setup')
        r['path'] = 'setup_lean'
        r['hypotheses'] = []
        page = first(brep.render_band_report(r))
        self.assertIn(front.title(r), page)
        self.assertIn('Closest to an entered or published limit', page)


class ThePrintedPage(unittest.TestCase):
    def test_the_app_prints_the_first_page_of_the_report(self):
        from physicroll.band_app_assets import APP_JS
        self.assertIn("querySelector('.repfront')", APP_JS)
        self.assertIn("getElementById('front-css')", APP_JS)
        html = every()['fault-holes'][1]
        self.assertIn('<style id="front-css">', html)
        self.assertEqual(APP_JS.count('>Print a one-page summary</button>'), 3)


if __name__ == '__main__':
    unittest.main()
