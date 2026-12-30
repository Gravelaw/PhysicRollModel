"""Two rules a person with plant experience questioned: the yield-point rule for annealed strip
outside 5xxx, and the words of two set-up rows that state what the model gives.

Every branch of the yield-point rule is read on both sides of each of its limits, down to the
evidence the cause gets; the committed results keep theirs. The rows "work rolls outside the
strip" and "gauge chatter" read in their own words, take a neutral kind and are not counted as
outside. Software verification only: nothing here was compared with a mill.
"""
import copy
import re
import types
import unittest
from unittest import mock

from physicroll import after_mill
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as breport
from physicroll import band_signatures as bsig
from physicroll import setup_check as scheck
from tests_browser import fixtures

SETUPS = [n for n, (_, way) in fixtures.DEMOS.items() if way == 'setup']
OWN = ('roll_kiss', 'chatter_marks')
STATUSES = (*bd.LUDERS_EVIDENCE, bd.LUDERS_COARSE_GRAIN, bd.LUDERS_NOT_IN_THIS_PASS)


def scored(alloy, temper, first_seen=None, reduction=0.4, **kw):
    """(status, verdict, weight) of the alloy and temper item, from the engine's own function."""
    ctx = types.SimpleNamespace(
        obs={'orientation': None, 'first_seen': first_seen, 'worse_at_thinner_gauge': None},
        reduction=reduction,
        screens={'luders_susceptibility': bsig.luders_susceptibility(alloy, temper, **kw),
                 'bending_windows': [], 'pass_reduction_vs_luders': {'status': 'x'}})
    with mock.patch.object(bd, '_law_ev', lambda *a: bd._ev('law', 'x', 'y', 'NOT_OBSERVED')):
        ev, _ = bd._h_yield(ctx)
    e = next(x for x in ev if x['criterion'] == 'Lueders susceptibility')
    return e['observed'], e['verdict'], e['weight']


class YieldPointRule(unittest.TestCase):
    def check(self, args, kw, want):
        with self.subTest(args=args, **kw):
            self.assertEqual(scored(*args, **kw), want)

    def test_a_measured_strain_decides_for_any_alloy_and_temper(self):
        want = ('SUSCEPTIBLE_MEASURED', 'SUPPORTS', 'moderate')
        for args in (('8011', 'O'), ('8011', 'H18'), ('3104', 'H19'), ('1235', 'H24'),
                     ('5182', 'O'), ('mystery', 'O')):
            self.check(args, {'luders_strain': 1e-4}, want)
        # an entered zero may stand for "not known": the rule reads as without it
        for args in (('8011', 'O'), ('8011', 'H18'), ('5182', 'O')):
            self.assertEqual(bsig.luders_susceptibility(*args, luders_strain=0.0),
                             bsig.luders_susceptibility(*args))

    def test_partly_annealed_tempers_stay_open(self):
        want = ('INDETERMINATE_PARTLY_ANNEALED', 'NEUTRAL', None)
        for t in ('H21', 'H22', 'H24', 'H26', 'H28', 'h24', 'H244', 'H 22', 'partly annealed',
                  'Partially annealed', 'semi-hard', 'half-hard'):
            for alloy in ('1200', '3003', '8011', '5052'):
                self.check((alloy, t), {}, want)
        cold = ('NOT_SUSCEPTIBLE_COLD_WORKED', 'CONTRADICTS', 'strong')
        for t in ('H12', 'H18', 'H19', 'H29', 'H32', 'H34', 'H111', 'H112', 'H116', 'H321', 'H2',
                  'hard'):
            self.check(('8011', t), {}, cold)
        self.assertEqual(bsig.luders_susceptibility('8011', 'H24', prior_cold_work_fraction=0.02)
                         ['status'], 'NOT_SUSCEPTIBLE_COLD_WORKED')

    def test_grain_size_outside_5xxx(self):
        possible = ('POSSIBLE_VERY_FINE_GRAIN', 'SUPPORTS', 'weak')
        middle = ('UNLIKELY_FINE_GRAIN_SOURCES_DISAGREE', 'CONTRADICTS', 'weak')
        coarse = ('NOT_SUSCEPTIBLE_COARSE_GRAIN', 'CONTRADICTS', 'strong')
        for alloy in ('1050', '3003', '8011', '8079'):
            self.check((alloy, 'O'), {}, ('UNLIKELY_GRAIN_SIZE_NOT_ENTERED', 'CONTRADICTS',
                                          'weak'))
            for gs, want in ((2.9e-6, possible), (3e-6, middle), (3 * 1e-6, middle),
                             (14.9e-6, middle), (15e-6, coarse), (15 * 1e-6, coarse),
                             (40e-6, coarse)):
                self.check((alloy, 'O'), {'grain_size_m': gs}, want)
        reason = ' '.join(bsig.luders_susceptibility('8011', 'O')['reasons'])
        self.assertIn('grain size', reason)
        self.assertIn('yield-point elongation', reason)

    def test_the_reason_says_whose_temper_it_is(self):
        """The answer is the delivered temper; the strip in the last pass is strain hardened."""
        for args, kw in ((('8011', 'O'), {}), (('8011', 'O'), {'grain_size_m': 2e-6}),
                         (('8011', 'O'), {'grain_size_m': 8e-6}), (('8006', 'H24'), {}),
                         (('3104', 'O'), {'grain_size_m': 30e-6})):
            self.assertIn(bsig.DELIVERED_TEMPER_REASON,
                          bsig.luders_susceptibility(*args, **kw)['reasons'])
        q = next(q for q in bpl.QUESTIONS if q.id == 'temper')
        self.assertIn('delivered', q.help)

    def test_annealed_al_mg_says_it_too(self):
        for gs in (None, 20e-6, 50e-6):
            r = bsig.luders_susceptibility('5182', 'O', grain_size_m=gs)
            self.assertIn(bsig.DELIVERED_TEMPER_REASON, r['reasons'])

    def test_coarse_grain_says_why(self):
        r = bsig.luders_susceptibility('8011', 'O', grain_size_m=15e-6)
        self.assertEqual(r['status'], 'NOT_SUSCEPTIBLE_ALLOY')
        said = ' '.join(r['reasons'])
        self.assertIn('grain size 15 um', said)
        self.assertIn("the 15 um line is this tool's choice", said)
        self.assertNotIn('Not a 5xxx', said)
        self.assertIn(bsig.DELIVERED_TEMPER_REASON, r['reasons'])
        self.assertIn('Outside 5xxx', r['threshold_basis'])
        self.assertEqual(len(r['sources']), 10)

    def test_words_of_a_temper(self):
        for word in ('soft', 'Dead soft', 'annealed', '0', ' o '):
            for alloy, kw in (('8011', {}), ('8011', {'grain_size_m': 2e-6}),
                              ('8011', {'grain_size_m': 30e-6}), ('5182', {})):
                self.assertEqual(scored(alloy, word, **kw), scored(alloy, 'O', **kw), word)
        for word in after_mill.SOFT_WORDS:
            self.assertEqual(bsig.temper_state(word), 'annealed')
        for word in after_mill.PARTIAL_WORDS:
            self.assertEqual(bsig.temper_state(word), 'partly_annealed')
        for word in bsig.SEMI_HARD_WORDS:            # L-SET-23: no anneal block for these
            self.assertIsNone(after_mill.annealed('household_foil', word))
            self.assertIn('does not say', ' '.join(
                bsig.luders_susceptibility('8011', word)['reasons']))
        for word in ('T4', 'F', 'H18', 'H19', 'H34', 'H111', 'H112', 'H116', 'H321', 'H29', 'hard',
                     None):
            self.assertIsNone(bsig.temper_state(word), word)

    def test_lacquer_cured_tempers_stay_open(self):
        for t in ('H41', 'H44', 'H48', 'H 44'):
            for alloy in ('3102', '5182'):
                self.check((alloy, t), {}, ('INDETERMINATE_LACQUER_CURED', 'NEUTRAL', None))
        self.check(('5182', 'H49'), {}, ('NOT_SUSCEPTIBLE_COLD_WORKED', 'CONTRADICTS', 'strong'))

    def test_marks_made_in_the_pass(self):
        """The item of a temper that is heated after the last pass says nothing of that pass."""
        apart = ('NOT_APPLICABLE_IN_THIS_PASS', 'NEUTRAL', None)
        for args in (('8011', 'O'), ('5182', 'O'), ('8006', 'H24'), ('5182', 'H48')):
            self.assertEqual(scored(*args, first_seen='bite_exit'), apart)
            for kw in ({'first_seen': 'bite_exit', 'reduction': 0.02},
                       {'first_seen': 'incoming_strip'},
                       {'first_seen': 'after_bending_or_levelling'}):
                self.assertEqual(scored(*args, **kw), scored(*args), (args, kw))
        self.assertEqual(scored('8011', 'H18', first_seen='bite_exit'), scored('8011', 'H18'))
        self.assertEqual(scored('8011', 'O', first_seen='bite_exit', luders_strain=0.01)[0],
                         'SUSCEPTIBLE_MEASURED')

    def test_the_page_shows_the_words_of_a_partly_annealed_temper(self):
        """Scored neutral, the item is read, and nothing that cannot change it is asked for."""
        ev = {'criterion': 'Lueders susceptibility', 'expected': 'SUSCEPTIBLE', 'basis': 'input'}
        for temper, seen in (('H24', None), ('H48', None), ('H24', 'bite_exit')):
            obs, verdict, weight = scored('8006', temper, first_seen=seen)
            h = next(h for h in fixtures.committed('setup-check-demo')['hypotheses']
                     if h['id'] == 'yield_point_bending_marks')
            h = dict(h, evidence=[dict(ev, observed=obs, verdict=verdict, weight=weight)])
            c = bpl._cause(h)
            self.assertEqual(c['not_looked_at'], [])
            self.assertEqual([x['observed_words'] for x in c['neutral']], [bpl.STATE_WORDS[obs]])

    def test_some_magnesium_is_never_a_strong_mismatch(self):
        weak = ('UNLIKELY_SOME_MAGNESIUM', 'CONTRADICTS', 'weak')
        coarse = ('NOT_SUSCEPTIBLE_COARSE_GRAIN', 'CONTRADICTS', 'strong')
        for mg, want in ((0.49, coarse), (0.5, weak), (1.99, weak)):
            self.check(('3105', 'O'), {'grain_size_m': 30e-6, 'magnesium_wt_pct': mg}, want)
        self.check(('3105', 'O'), {'grain_size_m': 30e-6, 'magnesium_wt_pct': 2.0},
                   ('SUSCEPTIBLE_FINE_GRAIN', 'SUPPORTS', 'moderate'))
        for alloy in ('3004', 'AA3104'):               # by their nominal magnesium
            self.check((alloy, 'O'), {'grain_size_m': 30e-6}, weak)
            self.check((alloy, 'O'), {'grain_size_m': 30e-6, 'magnesium_wt_pct': 0.1}, coarse)

    def test_everything_else_as_before(self):
        for args, kw, status in (
                (('5182', 'O'), {}, 'SUSCEPTIBLE'),
                (('5182', 'O'), {'grain_size_m': 2e-6}, 'SUSCEPTIBLE_FINE_GRAIN'),
                (('5182', 'O'), {'grain_size_m': 50e-6}, 'SUSCEPTIBLE_WEAKENED_COARSE_GRAIN'),
                (('5182', 'T4'), {}, 'INDETERMINATE_TEMPER'),
                (('8011', 'T4'), {}, 'NOT_SUSCEPTIBLE_ALLOY'),
                (('mystery', 'O'), {'grain_size_m': 2e-6}, 'INDETERMINATE_ALLOY')):
            r = bsig.luders_susceptibility(*args, **kw)
            self.assertEqual(r['status'], status, args)
            self.assertNotIn('luders_strain', r)
            self.assertEqual(len(r['sources']), 4)
            self.assertNotIn('Outside 5xxx', r['threshold_basis'])

    def test_no_prefix_catches_a_new_status(self):
        """Every status of the rule outside the Al-Mg branch is scored by name, and has words of
        at most 16."""
        for s in STATUSES:
            self.assertLessEqual(len(bpl.STATE_WORDS[s].split()), 16, s)
        self.assertFalse([s for s in bd.LUDERS_EVIDENCE if s.startswith('NOT_SUSCEPTIBLE')])

    def test_the_committed_results_keep_theirs(self):
        n = 0
        for name in fixtures.DEMOS:
            r = fixtures.committed(name)
            got = (r.get('screens') or {}).get('luders_susceptibility')
            if not got:
                continue
            n += 1
            m = r['inputs']['material']
            self.assertEqual(bsig.luders_susceptibility(
                m['alloy'], m['temper'], m['magnesium_wt_pct'], m['grain_size_m'],
                luders_strain=m['luders_strain']), got, name)
            self.assertEqual(got['status'], 'NOT_SUSCEPTIBLE_COLD_WORKED')
        self.assertGreater(n, 5)


def setup_rows(view):
    for p in view['passes']:
        for g in p['groups']:
            for r in g['rows']:
                yield p, r


class TwoRows(unittest.TestCase):
    def engine_rows(self, result):
        return {(p['label'], r['class_id']): r for p in result['setup_check']['passes']
                for r in p['rows']}

    def test_words_kind_and_counts_on_the_five_examples(self):
        self.assertEqual(len(SETUPS), 5)
        seen = set()
        for name in SETUPS:
            res = fixtures.committed(name)
            src = self.engine_rows(res)
            v = bpl.setup_view(res)
            for p, r in setup_rows(v):
                e = src[p['label'], r['id']] if (p['label'], r['id']) in src else None
                if e is None or r['id'] not in OWN:
                    self.assertNotEqual(r['kind'], bpl.SETUP_STATE_KIND)
                    continue
                with self.subTest(result=name, on=p['label'], row=r['id']):
                    if breport.sc_status_kind(e) == 'depends':
                        # the published dampings lie either side of the onset (SPEC29 A12 fix 8)
                        seen.add((r['id'], 'depends'))
                        self.assertEqual((r['kind'], r['status_words']),
                                         ('depends', breport.sc_status_words(e)[1]))
                        continue
                    out = breport.sc_status_kind(e) == 'outside'
                    words = {'roll_kiss': ('touching', 'clear'),
                             'chatter_marks': ("above the model's onset speed",
                                               "below the model's onset speed")}[r['id']]
                    seen.add((r['id'], out))
                    self.assertEqual(r['status'], e['status'])          # the stored code
                    self.assertEqual(r['kind'], bpl.SETUP_STATE_KIND)
                    self.assertEqual(r['status_words'], words[0 if out else 1])
                    self.assertEqual(r['short']['status'], r['status_words'])
                    said = ' '.join([r['status_words'], r['short']['line'], r['margin'], r['tip']]
                                    + r['details'])
                    self.assertNotRegex(said, r'(?i)(outside|within) the limit|outside by')
                    if r['id'] == 'roll_kiss':
                        self.assertEqual(r['short']['name'], 'Work rolls outside the strip')
                        self.assertIn(bpl.ROLLS_TOUCH_LINE, r['details'])
                    else:
                        self.assertEqual(r['short']['tag'],
                                         'damping not measured, not checked on a mill')
            for p, ep in zip(v['passes'], res['setup_check']['passes']):
                kinds = [breport.sc_status_kind(r) for r in ep['rows']]
                own = [breport.sc_status_kind(r) for r in ep['rows'] if r['class_id'] in OWN]
                n = {c['kind']: c['count'] for c in p['counts']}
                for k in ('outside', 'close', 'within'):
                    self.assertEqual(n.get(k, 0), kinds.count(k) - own.count(k), (name, k))
                self.assertEqual(n.get(bpl.SETUP_STATE_KIND, 0),
                                 sum(k in ('outside', 'close', 'within') for k in own))
                self.assertNotIn((p['closest'] or {}).get('id'), OWN)
            self.assertIn(bpl.SETUP_STATE_KIND, [x['kind'] for x in v['legend']])
        self.assertEqual(seen, {('roll_kiss', True), ('roll_kiss', False),
                                ('chatter_marks', True), ('chatter_marks', 'depends')})

    def row(self, cid, name='setup-check-demo', label=0):
        res = fixtures.committed(name)
        return copy.deepcopy(next(r for r in res['setup_check']['passes'][label]['rows']
                                  if r['class_id'] == cid))

    def test_other_statuses_keep_their_words(self):
        for cid in OWN:
            for st in ('DEPENDS_ON_THE_ESTIMATE', 'NOT_ASSESSABLE'):
                r = dict(self.row(cid), status=st)
                self.assertEqual(bpl._sv_kind_words(r), breport.sc_status_words(r))
                self.assertEqual(bpl._own_sentence(r, 'Within the limit for one.'),
                                 'Within the limit for one.')
        r = self.row('thickness')
        self.assertEqual(bpl._sv_kind_words(r), breport.sc_status_words(r))

    def test_the_other_side_of_the_onset_speed(self):
        for st in ('WITHIN_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE'):
            r = dict(self.row('chatter_marks'), status=st, margin=1.0, margin_fraction=0.5,
                     margin_range=None, margin_fraction_range=None)
            self.assertEqual(bpl._sv_kind_words(r), ('state', "below the model's onset speed"))

    def test_a_measured_damping_changes_the_tag_only(self):
        r = self.row('chatter_marks')
        self.assertEqual(bpl._sv_kind_words(r), ('state', "above the model's onset speed"))
        both = 'damping not measured, not checked on a mill'
        for origin, tag in (('measured', 'not checked on a mill'), ('estimated', both),
                            ('preset', both)):
            self.assertEqual(bpl._row_short(r, {bpl.STAND_DAMPING: origin})['tag'], tag)
        res = fixtures.committed('setup-check-demo')
        before = [p['counts'] for p in bpl.setup_view(res)['passes']]
        with mock.patch.object(bpl, '_case_origins',
                               lambda r: {bpl.STAND_DAMPING: 'measured'}):
            self.assertEqual([p['counts'] for p in bpl.setup_view(res)['passes']], before)
        self.assertTrue(any(q.key == bpl.STAND_DAMPING and q.origin_tracked
                            for q in bpl.QUESTIONS))

    def test_touching_rolls_at_sheet_gauge_are_counted(self):
        """Up to 200 um exit gauge the row is not judged; above it, it is counted and warns."""
        touch = self.row('roll_kiss', label=4)
        for g, kind in ((18e-6, 'state'), (200e-6, 'state'), (200 * 1e-6, 'state'),
                        (0.201e-3, 'outside'), (None, 'outside')):
            self.assertEqual(bpl._sv_kind_words(touch, g), (kind, 'touching'), g)
        self.assertEqual(bpl._sv_kind_words(self.row('roll_kiss'), 0.3e-3), ('within', 'clear'))
        for exit_m, judged in ((0.135e-3, False), (0.21e-3, True)):
            res = copy.deepcopy(fixtures.committed('setup-check-demo'))
            p = res['setup_check']['passes'][0]
            i = p['row_index']
            src = res['inputs']['schedule'][i - 1]
            self.assertEqual(src['exit_thickness_m'], 0.135e-3)
            src['exit_thickness_m'] = exit_m
            p['rows'] = [dict(copy.deepcopy(touch), label=r.get('label'))
                         if r['class_id'] == 'roll_kiss' else r for r in p['rows']]
            v = bpl.setup_view(res)
            r = next(r for q, r in setup_rows(v) if q is v['passes'][0] and r['id'] == 'roll_kiss')
            self.assertEqual(r['kind'], 'outside' if judged else 'state')
            self.assertEqual(r['status_words'], 'touching')
            self.assertEqual(bpl.SHEET_TOUCH_LINE in r['details'], judged)
            self.assertEqual(bpl.ROLLS_TOUCH_LINE in r['details'], not judged)
            # the note follows: with nothing else outside, the sheet pass is a value past a limit
            for q in res['setup_check']['passes']:
                for x in q['rows']:
                    if breport.sc_status_kind(x) == 'outside' and x['class_id'] != 'roll_kiss':
                        x['status'] = 'WITHIN_LIMIT'
            f = next(f for f in bpl._page_flags(res) if f['flag'] == scheck.OUTSIDE_FLAG)
            self.assertEqual(f['text'], bpl.OUTSIDE_COMPUTED_WORDS[0] if judged else
                             bpl.OUTSIDE_STATE_WORDS['roll_kiss',])

    def test_a_status_that_changes_over_the_friction_range(self):
        r = self.row('roll_kiss', label=4)
        near = dict(r, status='WITHIN_FOR_EVERY_ESTIMATE')
        for x in (r, near):
            x.pop('class_id')                       # an end's row carries none
        row = dict(r, class_id='roll_kiss', status=scheck.RANGE_STATUS, friction_range={
            'ends': [{'friction': 0.02, 'row': near}, {'friction': 0.05, 'row': r}]})
        self.assertEqual(bpl._row_short(row)['tag'], 'clear at 0.0200, touching at 0.0500')
        self.assertEqual([e['kind'] for e in bpl._ends_lines(row, 18e-6)], ['state', 'state'])
        self.assertEqual([e['kind'] for e in bpl._ends_lines(row, 0.3e-3)], ['close', 'outside'])
        self.assertEqual(bpl._sv_kind(row, 18e-6), 'depends')


class TheNote(unittest.TestCase):
    def text(self, keep):
        """The page's note with only the rows of ``keep`` left outside; the flag as raised."""
        res = copy.deepcopy(fixtures.committed('setup-check-demo'))
        sc = res['setup_check']
        for r in [r for p in sc['passes'] for r in p['rows']] + (sc.get('route_rows') or []):
            if breport.sc_status_kind(r) == 'outside' and r['class_id'] not in keep:
                r['status'] = 'WITHIN_LIMIT'
        f = next(f for f in bpl._page_flags(res) if f['flag'] == scheck.OUTSIDE_FLAG)
        self.assertEqual(next(f for f in bpl._flags_plain(res)
                              if f['flag'] == scheck.OUTSIDE_FLAG)['text'],
                         bpl.FLAGS[scheck.OUTSIDE_FLAG][0])      # the report's own text
        return f['text'], f['what_to_do']

    def test_an_entered_or_published_limit(self):
        self.assertEqual(self.text(('reel_tension_exit',) + OWN), bpl.FLAGS[scheck.OUTSIDE_FLAG])

    def test_only_the_two_rows(self):
        for keep in (OWN, OWN[:1], OWN[1:]):
            text, do = self.text(keep)
            self.assertNotRegex(text, r'limit|outside a')
            self.assertEqual('touch' in text, 'roll_kiss' in keep)
            self.assertEqual('onset speed' in text, 'chatter_marks' in keep)
            self.assertNotIn('limit', do)

    def test_only_a_limit_the_tool_computes(self):
        res = copy.deepcopy(fixtures.committed('setup-check-demo'))
        for p in res['setup_check']['passes']:
            for r in p['rows']:
                if breport.sc_status_kind(r) == 'outside' and r['class_id'] not in OWN:
                    r['limit_origin'] = 'computed'
        f = next(f for f in bpl._page_flags(res) if f['flag'] == scheck.OUTSIDE_FLAG)
        self.assertIn('a limit the tool computes itself', f['text'])

    def test_plain_words(self):
        for t in [bpl.ROLLS_TOUCH_LINE, bpl.SETUP_STATE_LEGEND, bpl.OUTSIDE_STATE_DO,
                  *bpl.OUTSIDE_COMPUTED_WORDS, *bpl.OUTSIDE_STATE_WORDS.values(),
                  bpl.SHEET_TOUCH_LINE, *(bpl.STATE_WORDS[s] for s in STATUSES)]:
            self.assertFalse(re.search('[\u2014\u2192]|verdict|[A-Z]_[A-Z]', t), t)


if __name__ == '__main__':
    unittest.main()
