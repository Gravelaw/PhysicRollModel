"""Issue 100, item 14: a mark at one work-roll turn was not put on the work roll.

At foil gauge the forward slip of the roll-gap model can be far too large (the page says "Do not
use the forward slip"). A spacing then fits a turning part anywhere between no slip and that slip,
with less weight than a spacing at the one expected value (``band_signatures.spacing_fit``). With a
slip that is trusted nothing changes: compared with evidence stored from the code before. Since the
council review of 2026-12-29 (finding 3) a spacing at the untrusted slip itself has that lower
weight too: such a slip gives no one expected value.
"""
import copy
import gzip
import json
import math
import multiprocessing
import os
from pathlib import Path
import re
import types
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import band_signatures as bs
from physicroll import foil_bite
from tests.test_band_app_issue95_kinds import case_of
from tests.test_band_single_source import case as single_source_case

ROOT = Path(__file__).resolve().parents[1]
D_W = 0.27
TURN = math.pi * D_W                    # 848.2 mm
F = 0.2374                              # the half-space foil model's slip at friction 0.03
UNTRUSTED = {'used': F, 'model': F, 'trusted': False}
WORK, BACKUP = 'work_roll_borne_marks', 'backup_roll_borne_marks'
ORDER = 'order_locked_drive_or_bearing_excitation'
FIFTH = 'fifth_octave_roll_stack_resonance'
RAW = re.compile(r'[a-z]+_[a-z]+|[A-Z]{3,}_|\bpi\b|\(1\+f\)|slip_range|None|SUPPORTS')
# (friction, spacings in mm at 600 and 740 m/min) -> the runs of the table of the issue
RUNS = {'848': (0.03, 848, 848), '848 at 0.02': (0.02, 848, 848), '848 at 0.01': (0.01, 848, 848),
        '1009': (0.03, 1009, 1009), '933': (0.03, 933, 933), '800': (0.03, 800, 800),
        '1100': (0.03, 1100, 1100), 'mixed': (0.03, 950, 1009)}


NO_RULE = ' without the tie-break'
TIE = ('Listed before the mark on a backup roll, which has the same score: it needs one mark per '
       'turn, the other three.')


def reviewer_case(friction, *spacings_mm):
    """The reviewer's case: 30 um foil on the typical mill, 270 mm work roll."""
    c = case_of('foil_mill')
    assert c['pass']['exit_thickness_m'] == 30e-6
    c['pass'].update(work_roll_radius_m=D_W / 2, friction_coefficient=friction)
    c['observation'].update(orientation='transverse', pitch_observations=[
        {'exit_speed_m_s': u / 60, 'pitch_m': mm / 1e3} for u, mm in zip((600, 740), spacings_mm)])
    c['width_model'] = None             # nothing of the mark rules reads it; faster
    return bpl.apply_profile(c, 'quick')[0]


def _run(item):
    name, args = item
    if name.endswith(NO_RULE):              # the order as it was, for the comparison of scores
        bd._fewer_marks_first = lambda hyps: None
    return name, json.loads(bd.result_json(bd.diagnose(reviewer_case(*args))))


def hyp(r, hid):
    return next(h for h in r['hypotheses'] if h['id'] == hid)


def spacing_ev(r, hid):
    return next(e for e in hyp(r, hid)['evidence']
                if e['criterion'].startswith(('pitch = pi*D', 'best gear')))


def source(pitch_m, group='work_roll'):
    return {'strip_pitch_m': pitch_m, 'source_group': group}


class TheRule(unittest.TestCase):
    def fit(self, mm, slip=UNTRUSTED, group='work_roll', tol=0.03):
        return bs.spacing_fit(source(TURN * (1 + slip['used']), group), slip, mm / 1e3, tol)

    def test_untrusted_slip(self):
        for mm, want in ((1009, 'within_slip_range'), (1035, 'within_slip_range'),
                         (848, 'within_slip_range'),
                         (933, 'within_slip_range'), (825, 'within_slip_range'),
                         (800, 'none'), (1100, 'none')):
            with self.subTest(mm=mm):
                f = self.fit(mm)
                self.assertEqual(f['fit'], want)
                self.assertAlmostEqual(f['expected_range_m'][0], TURN)
                self.assertAlmostEqual(f['expected_range_m'][1], TURN * (1 + F))
                self.assertEqual(f['reason'], bs.FIT_REASONS[want])
        self.assertEqual(self.fit(933)['deviation'], 0.0)
        self.assertAlmostEqual(self.fit(800)['deviation'], (TURN - 0.8) / 0.8)
        self.assertAlmostEqual(self.fit(1100)['deviation'], (1.1 - TURN * (1 + F)) / 1.1)

    def test_trusted_slip_has_one_expected_spacing(self):
        t = dict(UNTRUSTED, trusted=True)
        for mm, want in ((1050, 'sharp'), (848, 'none'), (933, 'none')):
            f = self.fit(mm, t)
            self.assertEqual((f['fit'], f['expected_range_m']), (want, None))
            self.assertEqual(f['deviation'], f['mismatch'])

    def test_only_what_turns_with_the_rolls_carries_the_slip(self):
        mill = bs.MillKinematics(
            work_roll_diameter_m=D_W, backup_roll_diameter_m=0.75,
            deflector_roll_diameters_m=(0.25,), exit_coil_diameter_m=1.0,
            gear_meshes=({'name': 'pinion', 'teeth': 30, 'shaft_speed_ratio_to_work_roll': 1.0},))
        a, b = ({e['id']: e for e in bs.source_catalogue(mill, 10.0, f)} for f in (0.0, F))
        for i, e in a.items():
            with self.subTest(source=i):
                self.assertEqual(e['source_group'] in bs.SLIP_CARRYING_GROUPS,
                                 abs(b[i]['strip_pitch_m'] / e['strip_pitch_m'] - 1) > 0.1)

    def test_the_mark_of_an_untrusted_slip(self):
        bite = types.SimpleNamespace(flags=(foil_bite.LARGE_SLIP_FLAG,), forward_slip_fraction=0.6)
        self.assertEqual(bd.slip_basis(bite, 0.0), {'used': 0.0, 'model': 0.6, 'trusted': False})
        self.assertIsNone(bd.slip_basis(types.SimpleNamespace(
            flags=(), forward_slip_fraction=0.19), 0.19))
        self.assertIsNone(bd.slip_basis(None, 0.0))
        self.assertIn('Do not use the forward slip', bpl.FLAGS[foil_bite.LARGE_SLIP_FLAG][1])


def ctx(*spacings_m, slip=F, trusted=False, marks=()):
    return types.SimpleNamespace(
        case={'kinematics': {'grinder_marks': list(marks)}}, kin_slip=slip, slope=0.0,
        slip_basis=None if trusted else {'used': slip, 'model': slip, 'trusted': False},
        pitches=[{'pitch_m': p, 'exit_speed_m_s': 10.0 + i} for i, p in enumerate(spacings_m)])


class OneCountForEverySpacing(unittest.TestCase):
    def verdict(self, *spacings, d=D_W, roll='work_roll', **kw):
        e = bd._roll_mark(ctx(*spacings, **kw), d, roll, 'w' if roll == 'work_roll' else 'b')
        return e['verdict'], e['weight']

    def test_least_favourable_of_two_decides(self):
        sharp, inside, out = TURN * (1 + F), TURN * 1.1, TURN * 1.4
        self.assertEqual(self.verdict(sharp, sharp), ('SUPPORTS', 'weak'))
        self.assertEqual(self.verdict(sharp, sharp, trusted=True), ('SUPPORTS', 'strong'))
        self.assertEqual(self.verdict(sharp, inside), ('SUPPORTS', 'weak'))
        self.assertEqual(self.verdict(inside, out), ('CONTRADICTS', 'moderate'))
        # two spacings that fit two different counts have no common source
        self.assertEqual(self.verdict(TURN, TURN / 2), ('CONTRADICTS', 'moderate'))

    def test_a_count_that_fits_sharply_is_preferred(self):
        # 4 marks per turn sharply; 5 marks per turn would lie in its range too
        self.assertEqual(bd._mark_count(ctx(TURN * (1 + F) / 5), D_W, 'work_roll')[0], 5)
        n, _, how, _ = bd._mark_count(ctx(TURN * 1.1 / 2), D_W, 'work_roll')
        self.assertEqual((n, how), (2, 'best single count for all pitches'))

    def test_an_entered_grinder_count(self):
        marks = [{'roll': 'work_roll', 'marks_per_circumference': 100}]
        self.assertEqual(self.verdict(TURN * 1.1 / 100, marks=marks), ('SUPPORTS', 'weak'))
        self.assertEqual(self.verdict(TURN * 1.4 / 100, marks=marks), ('CONTRADICTS', 'moderate'))

    def test_the_backup_roll(self):
        turn = math.pi * 0.75
        for k, want in ((1.0, ('SUPPORTS', 'weak')), (1.1, ('SUPPORTS', 'weak')),
                        (1 + F, ('SUPPORTS', 'weak')), (1.3, ('CONTRADICTS', 'moderate'))):
            self.assertEqual(self.verdict(turn * k, d=0.75, roll='backup_roll'), want)
        self.assertEqual(self.verdict(turn, d=0.75, roll='backup_roll', trusted=True),
                         ('CONTRADICTS', 'moderate'))

    def test_a_marked_backup_roll_of_the_fifth_octave_rule(self):
        turn = math.pi * 0.75

        def got(p, **kw):
            e = bd._fifth_marked(ctx(p, p, **kw), 0.75)
            return e['verdict'], e['weight']
        self.assertEqual(got(turn * (1 + F) / 3), ('SUPPORTS', 'weak'))
        self.assertEqual(got(turn * (1 + F) / 3, trusted=True), ('SUPPORTS', 'moderate'))
        self.assertEqual(got(turn * 1.08 / 3), ('SUPPORTS', 'weak'))
        self.assertEqual(got(turn * 1.08 / 3, trusted=True), ('NEUTRAL', None))
        # 100 marks per turn: the range spans 19 counts, every spacing lies in it, no sign
        self.assertEqual(got(turn * (1 + F) / 100.4), ('NEUTRAL', None))


class OrderLocked(unittest.TestCase):
    PINION = TURN / 30

    def evidence(self, *spacings, vibration=None, **kw):
        c = ctx(*spacings, **kw)
        c.u_op, c.law = 10.0, None
        c.case['kinematics'].update(gear_meshes=[
            {'name': 'pinion', 'teeth': 30, 'shaft_speed_ratio_to_work_roll': 1.0}], bearings=[])
        c.obs = dict.fromkeys(('measured_vibration_hz', 'faces', 'orientation',
                               'disappears_after_work_roll_change',
                               'disappears_after_backup_roll_change'))
        c.obs['measured_vibration_hz'] = vibration
        c.catalogue = bs.source_catalogue(bs.MillKinematics(
            work_roll_diameter_m=D_W, backup_roll_diameter_m=0.75,
            gear_meshes=tuple(c.case['kinematics']['gear_meshes'])), 10.0, c.kin_slip)
        ev, pred = bd._h_order(c)
        return next(e for e in ev if e['criterion'].startswith('best gear')), pred

    def test_a_gear_mesh(self):
        for k, want in ((1 + F, ('SUPPORTS', 'weak')), (1.0, ('SUPPORTS', 'weak')),
                        (1.1, ('SUPPORTS', 'weak')), (1.4, ('CONTRADICTS', 'weak'))):
            e, pred = self.evidence(self.PINION * k)
            self.assertEqual((e['verdict'], e['weight']), want, k)
            self.assertEqual(pred['best_match']['id'], 'gear_mesh:pinion')
        e, _ = self.evidence(self.PINION, trusted=True)
        self.assertEqual((e['verdict'], e['weight']), ('CONTRADICTS', 'weak'))
        self.assertNotIn('slip_range', e)

    def test_a_vibration_is_the_spacing_it_leaves(self):
        e, _ = self.evidence(vibration=10.0 / (self.PINION * 1.1))
        self.assertEqual((e['verdict'], e['weight']), ('SUPPORTS', 'weak'))
        w = bs.slip_range_words(e['slip_range'])
        self.assertEqual(w['seen'], 'Vibration 321.5 Hz.')
        self.assertIn('What you measured lies in between', w['model'])
        e, _ = self.evidence(self.PINION * 1.1, vibration=10.0 / (self.PINION * 1.5))
        self.assertEqual(e['verdict'], 'CONTRADICTS')       # the least favourable decides

    def test_the_row_and_its_words_agree_at_the_edge_of_the_tolerance(self):
        f_model = 10.0 / (self.PINION * (1 + F))
        for k in (0.94, 0.951, 0.9525, 1.0, 1.0499, 1.0526, 1.06):
            e, _ = self.evidence(vibration=f_model * k)
            want = {('SUPPORTS', 'strong'): 'sharp', ('SUPPORTS', 'weak'): 'within_slip_range',
                    ('CONTRADICTS', 'weak'): 'none'}[(e['verdict'], e['weight'])]
            self.assertEqual(e['slip_range']['fit'], want, k)
        e, _ = self.evidence(vibration=0.01)        # a spacing of 1 km: judged, not refused
        self.assertEqual(e['verdict'], 'CONTRADICTS')

    def test_the_words_name_the_part(self):
        for part, want in (('work_roll_2x', 'a spindle or coupling'),
                           ('gear_mesh:pinion', 'the gear mesh pinion'),
                           ('bearing:WR_1:bpfo', 'the bearing WR 1 (outer race)'),
                           ('bearing:BUR:2x_bpfi:top', 'the bearing BUR (inner race, twice per '
                                                       'pass of a roller, top backup roll)')):
            self.assertIn(want, bs._part_words(part))
        # every bearing order of the catalogue has its words
        mill = bs.MillKinematics(work_roll_diameter_m=D_W, backup_roll_diameter_m=0.75, bearings=(
            {'name': 'B', 'shaft': 'work_roll', 'elements': 20, 'element_diameter_m': 0.02,
             'pitch_diameter_m': 0.2, 'contact_angle_rad': 0.0},))
        for e in bs.source_catalogue(mill, 10.0, F):
            if e['source_group'] == 'bearing':
                self.assertNotRegex(bs._part_words(e['id']), RAW)


class TheTable(unittest.TestCase):
    """The rows of the issue, through the engine."""

    @classmethod
    def setUpClass(cls):
        # one process per run, so that a run without the tie-break leaves no trace in another
        todo = {**RUNS, **{k + NO_RULE: RUNS[k] for k in ('848', '933', '1100')}}
        with multiprocessing.get_context('spawn').Pool(
                min(4, os.cpu_count() or 1), maxtasksperchild=1) as pool:
            cls.r = dict(pool.map(_run, list(todo.items()), chunksize=1))
        cls.s = {k: bpl.plain_summary(r) for k, r in cls.r.items()}

    def test_the_outcomes(self):
        want = {'848': (4, 1, 'SUPPORTS', 'weak'), '848 at 0.02': (4, 1, 'SUPPORTS', 'weak'),
                '848 at 0.01': (6, 1, 'SUPPORTS', 'strong'), '1009': (4, 1, 'SUPPORTS', 'weak'),
                '933': (4, 1, 'SUPPORTS', 'weak'), '800': (1, 3, 'CONTRADICTS', 'moderate'),
                '1100': (1, 3, 'CONTRADICTS', 'moderate'), 'mixed': (4, 1, 'SUPPORTS', 'weak')}
        for name, w in want.items():
            with self.subTest(run=name):
                h, e = hyp(self.r[name], WORK), spacing_ev(self.r[name], WORK)
                self.assertEqual((h['score'], h['rank'], e['verdict'], e['weight']), w)

    def test_the_reviewers_case_no_longer_leads_with_the_bearings(self):
        r = self.r['848']
        self.assertAlmostEqual(r['bite']['forward_slip_fraction'], F, places=3)
        self.assertEqual(hyp(r, WORK)['standing'], 'CONSISTENT_LEADING')
        # three marks per turn of the 750 mm backup roll lie in their range too: a tie, said in
        # the register (L-BITE-19); the roll that needs one mark is listed first
        h = hyp(r, BACKUP)
        self.assertEqual((h['standing'], h['score'], h['rank']), ('CONSISTENT_LEADING', 4, 2))
        self.assertEqual(r['hypotheses'][0]['id'], WORK)
        self.assertEqual(r['hypotheses'][0]['order_tie_break'], {
            'marks_per_turn': 1, 'before': BACKUP, 'before_marks_per_turn': 3})
        self.assertNotIn('order_tie_break', h)
        self.assertEqual(r['leading_hypotheses'], [WORK, BACKUP])
        self.assertEqual(hyp(r, ORDER)['rank'], 3)

    def test_the_tie_break_changes_no_score(self):
        for name in ('848', '933', '1100'):
            a, b = self.r[name]['hypotheses'], self.r[name + NO_RULE]['hypotheses']
            with self.subTest(run=name):
                self.assertEqual(len(a), 20)
                self.assertEqual(*({h['id']: (h['score'], h['standing'], h['tallies'])
                                    for h in x} for x in (a, b)))
                same = [h['id'] for h in a] == [h['id'] for h in b]
                self.assertEqual(same, name == '1100')
                self.assertEqual(any('order_tie_break' in h for h in a), name != '1100')

    def test_the_sentence_on_the_page_and_in_the_report(self):
        causes = self.s['848']['causes']
        self.assertEqual((causes[0]['id'], causes[0]['tie_break_words']), (WORK, TIE))
        self.assertFalse(any('tie_break_words' in c for c in causes[1:]))
        self.assertNotRegex(TIE, RAW)
        html = brep.render_band_report(self.r['848'])
        self.assertEqual(html.count(TIE), 2)            # the leading list and the table
        for name in ('1100', '1009'):
            self.assertFalse(any('tie_break_words' in c for c in self.s[name]['causes']))
            self.assertNotIn('Listed before', brep.render_band_report(self.r[name]))

    def test_the_slip_below_the_mark(self):
        for name in ('848 at 0.02', '848 at 0.01'):
            self.assertNotIn(foil_bite.LARGE_SLIP_FLAG, self.r[name]['flags'])
        # a spacing at the one expected value is judged as before
        self.assertNotIn('slip_range', spacing_ev(self.r['848 at 0.01'], WORK))
        # on foil the slip is known only as a range (SPEC29 A12): no slip to the planned slip
        w = bs.slip_range_words(spacing_ev(self.r['848 at 0.02'], WORK)['slip_range'])
        self.assertIn('with the 23 % a producer plans with at this thickness, 1,045 mm.',
                      w['model'])

    def row(self, name, hid=WORK):
        c = next(c for c in self.s[name]['causes'] if c['id'] == hid)
        return next(e for k in ('fits_because', 'speaks_against') for e in c[k]
                    if e['criterion'].startswith('pitch = pi*D'))

    def test_the_words_of_the_row(self):
        e = self.row('933')
        self.assertEqual((e['verdict_words'], e['weight_words']),
                         ('Partly matches', 'counts a little'))
        self.assertEqual(e['seen_words'],
                         'You saw: mark spacings 933 mm at 600 m/min and 933 mm at 740 m/min.')
        self.assertEqual(e['model_words'],
                         'One turn of the work roll is 848 mm; with the model\'s forward slip (24 '
                         '%, not reliable at this thickness) it would be 1,050 mm. Your spacings '
                         'lie in between: partly matches.')
        self.assertEqual(e['expects_words'],
                         'This cause expects: A spacing from 848 mm (no slip) to 1,050 mm (the '
                         'model\'s slip), within 3 % at each end, with the same number of marks '
                         'per turn for every spacing.')
        e = self.row('1100')
        self.assertEqual(e['verdict_words'], 'Does not match')
        self.assertTrue(e['model_words'].endswith(
            'Your spacings lie outside 848 mm to 1,050 mm, by more than 3 %.'))
        self.assertIn('Your spacings lie in between: partly matches.',
                      self.row('1009')['model_words'])
        self.assertIn('Your spacings lie in between: partly matches.',
                      self.row('mixed')['model_words'])

    def test_one_measurement(self):
        sr = copy.deepcopy(spacing_ev(self.r['848'], WORK)['slip_range'])
        del sr['observations'][1]
        w = bs.slip_range_words(sr)
        self.assertEqual(w['seen'], 'Mark spacing 848 mm at 600 m/min.')
        self.assertTrue(w['model'].endswith('Your spacing lies in between: partly matches.'))

    def test_no_engine_key_in_the_words(self):
        for name in ('848', '1009', '933', '800', '1100', 'mixed'):
            for h in self.r[name]['hypotheses']:
                for e in h['evidence']:
                    if 'slip_range' in e:
                        for t in bs.slip_range_words(e['slip_range']).values():
                            self.assertNotRegex(t, RAW)

    def test_the_report_says_the_same(self):
        html = brep.render_band_report(self.r['848'])
        self.assertIn('One turn of the work roll is 848 mm; with the model&#x27;s forward slip (24 '
                      '%, not reliable at this thickness) it would be 1,050 mm. Your spacings lie in '
                      'between: partly matches.', html)
        self.assertIn('within the range of the forward slip: work_roll_1x', html)


class StripMap(unittest.TestCase):
    """The strip map of a cause that fits only between no slip and the model's slip."""
    CAPTION = ('Shaded bands: between no slip (848 mm) and the model\'s slip (1,050 mm, not '
               'reliable at this thickness).')

    @classmethod
    def setUpClass(cls):
        cls.r = _run(('848', RUNS['848']))[1]
        cls.maps = json.loads((ROOT / 'tests' / 'fixtures' / 'pitch' / 'one-spacing-maps.json')
                              .read_text(encoding='utf-8'))['maps']

    def test_the_page_draws_a_range(self):
        av = bpl.plain_summary(self.r)['along_view']
        self.assertTrue(av['available'])
        self.assertEqual((av['hypothesis_id'], av['observed_pitch_m']), (WORK, 0.848))
        self.assertIsNone(av['predicted_pitch_m'])
        self.assertIsNone(av['predicted_basis'])
        rg = av['predicted_range']
        self.assertAlmostEqual(rg['range_m'][0], TURN)
        self.assertAlmostEqual(rg['range_m'][1], TURN * (1 + F), places=3)
        self.assertEqual(rg['range_words'], '848 mm to 1,050 mm')
        self.assertEqual(rg['caption'], self.CAPTION)
        self.assertEqual(len(rg['bands_m']), 5)
        for k, (a, b) in enumerate(rg['bands_m'], 1):
            self.assertAlmostEqual(a, k * rg['range_m'][0])
            self.assertAlmostEqual(b, k * rg['range_m'][1])
        self.assertTrue(rg['text_alternative'].startswith(
            'Measured marks every 848 mm. Expected marks, counted from the first: mark 1 from '
            '848 mm to 1,050 mm; mark 2 from 1,696 mm to 2,099 mm; '))
        self.assertTrue(rg['text_alternative'].endswith(self.CAPTION))
        self.assertNotRegex(rg['text_alternative'], RAW)
        # the engine's own block is as it was: the range is a view of the result
        self.assertAlmostEqual(self.r['strip_map']['predicted_pitch_m'], rg['range_m'][1])

    def test_the_report_draws_the_same_range(self):
        html = brep.render_band_report(self.r)
        words = self.CAPTION.replace('\'', '&#x27;')
        self.assertEqual(html.count(words), 2)          # the line below and the description
        self.assertEqual(html.count('class="slip-range"'), 5)
        self.assertIn('<desc>Measured marks every 848 mm.', html)
        self.assertIn('predicted bands: a range, 848 mm to 1,050 mm', html)
        self.assertNotIn('predicted bands, pitch', html)

    def test_bands_stop_where_they_overlap(self):
        def bands(lo, hi, length=1.0, fit='within_slip_range'):
            return bs.strip_map_range({
                'strip_map': {'hypothesis_id': WORK, 'strip_length_m': length},
                'hypotheses': [{'id': WORK, 'evidence': [{'slip_range': {
                    'fit': fit, 'pitch_zero_slip_m': lo, 'pitch_model_slip_m': hi}}]}]})
        out = bands(0.040, 0.0476)
        self.assertEqual(len(out['bands_m']), 6)
        self.assertTrue(all(a[1] < b[0] for a, b in zip(out['bands_m'], out['bands_m'][1:])))
        self.assertIn('Only the first 6 are drawn: after that they overlap.', out['caption'])
        self.assertIn('Only the first is drawn: after that they overlap.',
                      bands(0.1, 0.25)['caption'])
        self.assertIsNone(bands(0.040, 0.0476, fit='sharp'))
        self.assertIsNone(bands(0.040, 0.0476, fit='none'))
        self.assertIsNone(bs.strip_map_range({'strip_map': {'status': 'FAILED'}}))

    def test_one_spacing_is_drawn_as_before(self):
        """A sharp match (1009), a cause outside the range (1100) and a slip below the mark
        (848 at friction 0.01): byte for byte as drawn by the code before the range."""
        self.assertEqual(set(self.maps), {'1009', '1100', '848 at 0.01'})
        for name, m in self.maps.items():
            with self.subTest(run=name):
                got = bpl._along_view(m['result'], {WORK: 'Mark on a work roll'})
                self.assertEqual(json.dumps(got, sort_keys=True),
                                 json.dumps(m['page'], sort_keys=True))
                self.assertEqual(brep._strip_section(m['result']), m['report'])


def row(hid, score, count=None, fits=True, standing='CONSISTENT'):
    e = {'criterion': 'pitch = pi*D(1+f)/n', 'verdict': 'SUPPORTS' if fits else 'CONTRADICTS'}
    return {'id': hid, 'score': score, 'standing': standing, 'evidence': [e] if count else [],
            'tallies': {'observation_supports': 1},
            'model_prediction': {'mark_count_used': count} if count else {}}


class FewerMarksFirst(unittest.TestCase):
    def order(self, *rows):
        hyps = list(rows)
        bd.rank_hypotheses(hyps)
        self.assertEqual([h['rank'] for h in hyps], list(range(1, len(hyps) + 1)))
        return ([h['id'] for h in hyps],
                [bs.tie_break_words(h.get('order_tie_break')) for h in hyps])

    def test_fewer_marks_first(self):
        self.assertEqual(self.order(row(BACKUP, 4, 3), row(WORK, 4, 1)),
                         ([WORK, BACKUP], [TIE, '']))
        ids, words = self.order(row(WORK, 4, 3), row(BACKUP, 4, 1))
        self.assertEqual(ids, [BACKUP, WORK])
        self.assertEqual(words[0], TIE.replace('a backup roll', 'a work roll'))
        ids, words = self.order(row(BACKUP, 4, 120.5), row(WORK, 4, 2))
        self.assertIn('it needs two marks per turn, the other 120.5.', words[0])

    def test_the_order_of_before(self):
        for rows in ((row(BACKUP, 4, 2), row(WORK, 4, 2)),              # equal counts
                     (row(BACKUP, 5, 3), row(WORK, 4, 1)),              # not a tie
                     (row(BACKUP, 4, 3), row(WORK, 4, 1, fits=False)),  # explains nothing
                     (row(BACKUP, 4, 3), row(WORK, 4))):                # no count
            self.assertEqual(self.order(*rows), ([BACKUP, WORK], ['', '']))

    def test_a_cause_without_a_count_keeps_its_place(self):
        self.assertEqual(self.order(row(WORK, 4, 1), row(ORDER, 4), row(BACKUP, 4, 3))[0],
                         [WORK, ORDER, BACKUP])

    def test_the_committed_results_keep_their_order(self):
        paths = sorted((ROOT / 'artifacts' / 'band_diagnosis').glob('*-demo.result.json'))
        self.assertEqual(len(paths), 11)
        found = [json.loads(p.read_text(encoding='utf-8')) for p in paths]
        with gzip.open(ROOT / 'tests/fixtures/roll_set/two-backup-rolls.result.json.gz') as f:
            found.append(json.load(f))
        ties = 0
        for r in found:
            hyps = copy.deepcopy(r['hypotheses'])
            bd.rank_hypotheses(hyps)
            self.assertEqual(hyps, r['hypotheses'])
            ties += sum(a['score'] == b['score'] for a, b in zip(hyps, hyps[1:]))
        self.assertGreater(ties, 12)
        # equal scores without a count: by id, as before
        self.assertEqual([h['id'] for h in found[-1]['hypotheses'] if h['score'] == 1],
                         ['herringbone_lubricant_film_breakdown',
                          'torsional_or_low_frequency_drive_vibration'])


class TrustedSlipUnchanged(unittest.TestCase):
    def test_an_entered_slip_gives_the_evidence_of_before(self):
        """A supplied roll-gap response with a slip of 0.19: stored from the code before."""
        c = single_source_case([(6, 1.2566), (12, 1.2566)])
        c['model_options']['bite_response_override']['forward_slip_fraction'] = 0.19
        c['kinematics']['bearings'] = [
            {'name': 'WR', 'shaft': 'work_roll', 'elements': 20, 'element_diameter_m': 0.02,
             'pitch_diameter_m': 0.2, 'contact_angle_rad': 0.0}]
        c['kinematics']['grinder_marks'] = [{'roll': 'work_roll', 'marks_per_circumference': 100}]
        c['observation']['measured_vibration_hz'] = 20.0
        r = json.loads(bd.result_json(bd.diagnose(c)))
        want = json.loads((ROOT / 'tests' / 'fixtures' / 'pitch' / 'entered-slip.json')
                          .read_text(encoding='utf-8'))
        self.assertEqual(r['signatures']['observations'], want['signatures']['observations'])
        self.assertEqual({h['id'] for h in want['hypotheses']}, {WORK, BACKUP, ORDER, FIFTH})
        for w in want['hypotheses']:
            got = {k: hyp(r, w['id'])[k] for k in w}
            self.assertEqual(json.dumps(got, sort_keys=True), json.dumps(w, sort_keys=True))


class RuleBasedLine(unittest.TestCase):
    def line(self, mm, slip=None):
        c = bd.validate_case(case_of(fault_kind='holes'))
        c['pass']['work_roll_radius_m'] = D_W / 2
        c['observation']['pitch_observations'] = [{'exit_speed_m_s': 10.0, 'pitch_m': mm / 1e3}]
        return bf.roll_pitch(c, bd._mill(c, (), with_outside_rolls=True), slip)

    def test_no_slip_computed(self):
        out = self.line(848)
        self.assertIn('fits one turn of the work roll (848.2 mm without forward slip, 0.0 % off',
                      out['lines'][0])
        self.assertEqual(out['note'], bf.SLIP_NOTE)
        self.assertNotIn('the work roll', self.line(1009)['lines'][0])

    def test_with_the_slip_of_the_model(self):
        for mm in (848, 933, 1009):
            out = self.line(mm, UNTRUSTED)
            self.assertIn('the work roll (848.2 mm without forward slip to 1050 mm with the '
                          'model\'s slip', out['lines'][0])
            self.assertIn('(24 %) is not reliable', out['note'])
            self.assertNotIn('% off', out['short'])         # never against an untrusted slip
        t = self.line(848, dict(UNTRUSTED, trusted=True))
        self.assertNotIn('the work roll', t['lines'][0])
        self.assertIn('Forward slip 23.7 %', t['note'])


class Listed(unittest.TestCase):
    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue100_pitch')
        self.assertLess(i, t.index('&\n', i))
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])      # in a run, not behind its end

    def test_in_the_register(self):
        t = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| L-BITE-19 |', t)
        self.assertIn('| `SLIP_RANGE_WEIGHT` |', t)
        self.assertEqual(bd.SLIP_RANGE_WEIGHT, 'weak')


if __name__ == '__main__':
    unittest.main()
