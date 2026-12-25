"""Issue 95 (rank 4): the flatness target, flat or set for loose edges, in the flatness control
group of "Your mill".

Foil is often rolled with loose edges on purpose. One number (how much looser the edges are than
the middle) becomes one target per shapemeter zone in the engine. Pinned here: the curve and its
sign (positive = longer, loose); the loop measures its error against the target, not against
flat, and the bender moves toward loose edges; a smooth target leaves the sprays as they are; no
answer or "flat" gives the case and the result of before; no score moves; the wording of the
card, the cause, the set-up rows and the report; the data sheet's round trip; the counts.
Software verification of a simulation; nothing here is a claim about a mill.
"""
import copy
import json
import math
from pathlib import Path
import unittest

from physicroll import band_app as ba
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import band_width as bw
from physicroll import flatness_control as flc
from physicroll import setup_check as sc
from tests.test_band_app import EXAMPLES
from tests.test_band_flatness_loop import WEAK, _section, _short
from tests.test_band_stack_couplings import PAR, _fake_stack, _resolver, _run_short, _short_bending

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
FOIL = 'example_battery_foil'                  # its case has a flatness control
CEN = [0.025 + 0.05 * j - 0.25 for j in range(10)]          # the short roll's zone middles
WORDS = 'loose edges, 30 I-units at the edge'


def answers(pid=FOIL, **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['values'].update(values)
    return a


def build(pid=FOIL, way_in=None, **values):
    a = answers(pid, **values)
    if way_in:
        a['way_in'] = way_in
    return bpl.case_from_answers(a, PRESETS[pid])


def loose(edge=30.0, **more):
    return dict(more, flatness_target='loose_edges', flatness_target_edge=edge)


class Curve(unittest.TestCase):
    def test_parabola_edge_against_middle_mean_removed(self):
        w = [1.0] * 10
        t = flc.loose_edge_target(CEN, w, 0.0, 0.5, 30.0)
        self.assertAlmostEqual(math.fsum(t), 0.0, places=12)
        for x, v in zip(CEN, t):
            self.assertAlmostEqual(v - t[4], 30.0 * (x * x - CEN[4] ** 2) / 0.25 ** 2, places=12)
        # the edge itself (x = half the width) lies 30 above the middle
        full = flc.loose_edge_target([-0.25, 0.0, 0.25], [1.0] * 3, 0.0, 0.5, 30.0)
        self.assertAlmostEqual(full[0] - full[1], 30.0, places=12)
        self.assertAlmostEqual(full[2] - full[1], 30.0, places=12)

    def test_sign_loose_is_positive(self):
        """The engine's own sign: a longer (loose) fibre reads positive, so a loose edge is a
        positive target at the edges and a negative one in the middle."""
        t = flc.loose_edge_target(CEN, [1.0] * 10, 0.0, 0.5, 30.0)
        self.assertGreater(t[0], 0)
        self.assertGreater(t[-1], 0)
        self.assertLess(t[4], 0)
        self.assertIn('longer, loose', bpl.FLATNESS['title'])
        # the engine's sign: a larger roll radius rolls the strip longer there and reads loose
        _, (case, w, th, sp, healthy, actual) = _section(_short())
        from physicroll import band_sensors as bsn
        z = actual['z_m']
        idx = bw._inside(z, sp['strip_centre_m'], sp['strip_width_m'])
        zs = [z[i] for i in idx]
        a0 = sp['strip_centre_m'] - sp['strip_width_m'] / 2
        op = bw._ReadingOperator(zs, sp, a0, a0 + sp['strip_width_m'],
                                 bsn.zone_edges(th.centre, 0.05, 10), 0.0)
        c = sp['strip_centre_m']
        rd = op.readings([1e-6 * ((x - c) / 0.25) ** 2 for x in zs])
        self.assertGreater(rd[0], rd[4])

    def test_zones_beside_the_strip_and_off_centre(self):
        t = flc.loose_edge_target(CEN, [0.0] + [1.0] * 8 + [0.0], 0.0, 0.4, 20.0)
        self.assertEqual((t[0], t[-1]), (0.0, 0.0))
        self.assertAlmostEqual(math.fsum(t), 0.0, places=12)
        s = flc.loose_edge_target(CEN, [1.0] * 10, 0.05, 0.5, 20.0)
        self.assertEqual(min(range(10), key=lambda j: s[j]), 5)     # lowest nearest the centre
        with self.assertRaises(ValueError):
            flc.loose_edge_target(CEN, [1.0] * 10, 0.0, 0.0, 20.0)

    def test_registered_as_an_analyst_choice(self):
        reg = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| `LOOSE_EDGE_TARGET_SHAPE` |', reg)
        self.assertIn('| L-LOOP-09 |', reg)
        self.assertIn('SS-S31', flc.loose_edge_target.__doc__)


class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat, _ = _section(_short(WEAK))
        cls.loose, _ = _section(_short(WEAK, target_edge_i_units=30.0))

    def test_no_target_no_key(self):
        c = bd.validate_case(_short(WEAK))
        self.assertNotIn(bw.FC_TARGET_EDGE, c['width_model']['flatness_control'])
        self.assertNotIn('target', self.flat)
        raw = _short(WEAK, target_edge_i_units=None)
        self.assertEqual(bd.validate_case(raw), c)

    def test_validation(self):
        for kw, msg in (({'target_edge_i_units': 0.0}, 'must be in (0, 200]'),
                        ({'target_edge_i_units': -5.0}, 'must be in (0, 200]'),
                        ({'target_edge_i_units': 300.0}, 'must be in (0, 200]'),
                        ({'target_edge_i_units': 10.0, 'target_i_units': [0.0] * 10},
                         'not both')):
            with self.assertRaises(ValueError) as cm:
                bd.validate_case(_short(**kw))
            self.assertIn(msg, str(cm.exception))

    def test_the_residual_is_against_the_target(self):
        """With nothing left to bending (``low_order_removed`` -1) the zone error is the reading
        minus the target, zone by zone, and not the reading (the error against flat)."""
        r, _ = _section(_short(target_edge_i_units=10.0, low_order_removed=-1,
                               initial_level=0.5))
        t = r['target']['i_units']
        self.assertGreater(t[0] - t[4], 9.0 * 0.8)
        for k in ('initial', 'final'):
            for rd, res, tg in zip(r[k]['readings_i_units'], r[k]['residual_i_units'], t):
                self.assertAlmostEqual(res, rd - tg, places=9)
        # and the sprays then roll the strip toward it: the edges end looser than the middle
        end = r['final']['readings_i_units']
        self.assertGreater((end[0] + end[-1]) / 2 - (end[4] + end[5]) / 2, 1.0)
        self.assertLess(math.fsum(v * v for v in r['final']['residual_i_units']),
                        math.fsum(v * v for v in r['initial']['residual_i_units']))
        # the edge zone's middle at 0.9 of the half width: 10 (0.81 - 0.33) = 4.8
        self.assertAlmostEqual(r['target']['left_to_sprays_i_units'], 4.8, places=9)
        self.assertIn('are left to the sprays', r['target']['split_sentence'])

    def test_a_smooth_target_leaves_the_sprays_alone(self):
        """The parabola is what the loop leaves to bending and tilt, so without the bender the
        valves do the same; the part left to bending carries the target."""
        a, b = self.flat, self.loose
        self.assertEqual(a['valve_log'], b['valve_log'])
        self.assertAlmostEqual(a['final']['max_abs_residual_i_units'],
                               b['final']['max_abs_residual_i_units'], places=8)
        t = b['target']
        self.assertEqual((t['kind'], t['words'], t['edge_i_units']), ('loose_edges', WORDS, 30.0))
        self.assertLess(t['left_to_sprays_i_units'], 1e-9)
        self.assertIn('the sprays do the same as for a flat target', t['split_sentence'])
        edge = t['i_units'][0] - t['i_units'][5]
        self.assertAlmostEqual(b['low_order']['edge_to_centre_i_units'],
                               a['low_order']['edge_to_centre_i_units'] - edge, delta=0.5)

    def test_the_bender_moves_toward_loose_edges(self):
        """A bender whose +1 kN per chock loosens the edges by 1 I-unit against the middle: a
        target of 10 asks +10 kN, a flat one nothing."""
        kw = dict(j0=500.0, rng=[-20e3, 20e3])
        flat = _run_short(_short_bending(**kw), _fake_stack(PAR, j0=500.0), _resolver(1.0))
        on = _run_short(_short_bending(target_edge_i_units=10.0, **kw),
                        _fake_stack(PAR, j0=500.0), _resolver(1.0))
        self.assertAlmostEqual(flat['bending']['setting_end_n_per_chock'], 0.0, delta=50.0)
        self.assertAlmostEqual(on['bending']['setting_end_n_per_chock'], 10e3, delta=100.0)
        self.assertIn('The bender aims at this target', on['target']['split_sentence'])

    def test_a_target_per_zone_still_works(self):
        r, _ = _section(_short(target_i_units=[5.0] * 10))
        self.assertEqual((r['target']['kind'], r['target']['words']),
                         ('per_zone', 'one value per zone'))

    def test_no_score_reads_the_target(self):
        a = bd.diagnose(_short(WEAK))
        b = bd.diagnose(_short(WEAK, target_edge_i_units=30.0))
        self.assertEqual(json.dumps(a['hypotheses']), json.dumps(b['hypotheses']))
        self.assertEqual(a['flags'], b['flags'])
        s, t = bpl.plain_summary(a), bpl.plain_summary(b)
        self.assertEqual(s['trust'], t['trust'])
        for x, y in zip(s['causes'], t['causes']):
            lines = y.pop('roll_lines', None)
            x.pop('roll_lines', None)
            self.assertEqual(x, y)
            self.assertEqual(lines is not None, x['id'] == 'profile_flatness_mismatch')
        # the card says what the error is against; without a target nothing of it is said
        v, w = s['control_loop_view'], t['control_loop_view']
        self.assertTrue(v['error_text'].startswith('The zone error went from'))
        self.assertNotIn('target_text', v)
        self.assertTrue(w['error_text'].startswith(f'Against your target ({WORDS}) the zone '
                                                   'error went from'))
        card = next(c for c in t['addon_cards'] if c['id'] == 'loop')
        self.assertIn('largest zone error against your target, I-units', json.dumps(card))
        self.assertIn(w['target_text'], card['details'])
        old, new = brep.render_band_report(a), brep.render_band_report(b)
        self.assertNotIn('your target', old)
        self.assertIn('largest zone error against the target', new)
        self.assertIn(f'The loop aims at your target ({WORDS})', new)
        self.assertIn('Your flatness target is loose on purpose', new)
        self.assertIn('is not in these readings', new)


class Questions(unittest.TestCase):
    def test_the_two_questions(self):
        q, e = (bpl.QUESTION_BY_ID[i] for i in ('flatness_target', 'flatness_target_edge'))
        self.assertEqual(q.wording, 'Is the flatness target flat, or set for loose edges?')
        self.assertEqual(e.wording, 'How loose are the edges in the target?')
        self.assertEqual([w for _, w in q.choices], ['Flat', 'Loose edges'])
        self.assertEqual(e.show_if, ('flatness_target', ('loose_edges',)))
        self.assertEqual(bpl.UNITS[e.unit][0], 'I-units')
        for x in (q, e):
            self.assertEqual((x.step, x.unknown, x.ask_first), ('mill', 'null', False))
            self.assertEqual(bpl.ADDON_BY_QUESTION[x.id], 'flatness_control')
            self.assertNotIn(x.id, bpl.SETUP_ONLY_IDS)
        g = bpl.ADDON_QUESTIONS['flatness_control']
        self.assertEqual(g.index('flatness_target_edge'), g.index('flatness_target') + 1)

    def test_counts(self):
        """233 mill questions (230 before; 232 before the mill modulus of the whole stand), 147 group questions (145); 29 asked first."""
        only = set(bpl.SETUP_ONLY_IDS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.step == 'mill' and q.id not in only),
                         233)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)
        self.assertEqual(len(bpl.ADDON_QUESTIONS['flatness_control']), 14)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)

    def test_unanswered_or_flat_is_the_case_of_before(self):
        for pid in PRESETS:
            a = answers(pid)
            for k in ('flatness_target', 'flatness_target_edge'):
                a['values'].pop(k, None)
            want = bpl.case_from_answers(a, PRESETS[pid])
            for more in ({'flatness_target': None, 'flatness_target_edge': None},
                         {'flatness_target': 'flat'},
                         # the page still sends a hidden answer
                         {'flatness_target': 'flat', 'flatness_target_edge': 30.0},
                         {'flatness_target': None, 'flatness_target_edge': 30.0}):
                self.assertEqual(build(pid, **more), want, (pid, more))
            self.assertNotIn('target_edge_i_units', json.dumps(want))

    def test_loose_edges_reach_the_case_and_come_back(self):
        c = build(**loose())
        fc = c['width_model']['flatness_control']
        self.assertEqual(fc['target_edge_i_units'], 30.0)
        self.assertNotIn(bpl.TARGET_SHAPE_KEY, fc)
        back = bpl.answers_from_case(c)['values']
        self.assertEqual((back['flatness_target'], back['flatness_target_edge']),
                         ('loose_edges', 30.0))
        self.assertIn('a target with loose edges',
                      bpl.addon_status(c)['flatness_control']['summary'])
        plain = copy.deepcopy(c)
        plain['width_model']['flatness_control'].pop('target_edge_i_units')
        self.assertEqual(plain, build())

    def test_loose_edges_need_the_number(self):
        with self.assertRaises(bpl.AnswerError) as cm:
            build(flatness_target='loose_edges')
        self.assertEqual(cm.exception.question, 'flatness_target_edge')
        self.assertIn('How loose are the edges in the target', str(cm.exception))

    def test_an_opened_target_per_zone(self):
        """Kept while the question is not answered; an answer replaces it."""
        case = copy.deepcopy(PRESETS[FOIL]['case'])
        n = case['measurement']['shapemeter']['zone_count']
        case['width_model']['flatness_control']['target_i_units'] = [1.0] * n
        pre = bpl.file_preset(case)
        for more, zones, edge in (({}, [1.0] * n, None), ({'flatness_target': 'flat'}, None, None),
                                  (loose(20.0), None, 20.0)):
            a = bpl.answers_from_case(case)
            a['values'].update(more)
            fc = bpl.case_from_answers(a, pre)['width_model']['flatness_control']
            self.assertEqual((fc.get('target_i_units'), fc.get('target_edge_i_units')),
                             (zones, edge), more)

    def test_sheet_round_trip(self):
        p = PRESETS[FOIL]
        sheet = bs.make('causes', p, None, ['flatness_control'], answers(), tool_version='t',
                        made='2026-12-22')
        by = {r['id']: r for r in sheet['rows']}
        self.assertEqual(by['flatness_target']['choices'], ['Flat', 'Loose edges'])
        self.assertIn('only if', by['flatness_target_edge']['only_if'])
        by['flatness_target']['value'] = 'loose_edges'
        by['flatness_target_edge']['value'] = 30.0
        for data in (bs.to_json(sheet), bs.to_xlsx(sheet)):
            got = bs.judge(bs.read(data), answers(), p, 'causes')
            acc = {x['id']: x['value'] for x in got['accepted']}
            self.assertEqual((acc['flatness_target'], acc['flatness_target_edge']),
                             ('loose_edges', 30.0))

    def test_words_are_plain(self):
        qs = [bpl.QUESTION_BY_ID[i] for i in ('flatness_target', 'flatness_target_edge')]
        for t in [q.wording + ' ' + q.full_help for q in qs] + [
                bw.LOOSE_TARGET_CAUSE.format(words=WORDS),
                bw.LOOSE_TARGET_READINGS.format(words=WORDS)] + list(sc.TARGET_NOTE_TAILS.values()):
            self.assertEqual([w for w in bpl.FORBIDDEN if w in t.lower()], [], t)


class SetupRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((ARTIFACTS / 'setup-check-demo.result.json').read_text())

    def rows(self, edge):
        case = copy.deepcopy(self.result['inputs'])
        # the pass under study only: the other passes, Part B and the coil take minutes and read
        # the target the same way
        case['setup_check'].update(per_pass='case_pass_only', sensitivity=None, along_coil=None,
                                   recipe=None)
        if edge:
            case['width_model']['flatness_control'] = {'target_edge_i_units': edge}
        sec = sc.section(case, copy.deepcopy(self.result))
        return sec, [r for p in sec['passes'] for r in p['rows']]

    def test_only_the_words_change(self):
        (s0, a), (s1, b) = self.rows(None), self.rows(30.0)
        noted = set()
        for x, y in zip(a, b):
            self.assertNotIn('target_note', x)
            note = y.pop('target_note', None)
            if note is None:
                self.assertEqual(x, y)
                continue
            noted.add(y['class_id'])
            self.assertIn(f'loose on purpose ({WORDS})', note)
            self.assertIn(note, y['sentence'])
            for r in (x, y):
                r.pop('sentence')
                r.pop('sentence_if_single', None)
            self.assertEqual(x, y)                 # the value, the limit and the status stay
        self.assertEqual(noted, set(sc.TARGET_NOTE_TAILS))
        self.assertEqual(s0['closest_to_computed_limits'], s1['closest_to_computed_limits'])

    def test_the_status_cell_names_it(self):
        _, b = self.rows(30.0)
        row = next(r for r in b if r['class_id'] == 'flatness' and r.get('target_note'))
        self.assertIn('your target has loose edges on purpose', brep._sc_condition(row, {}, 'x'))
        row.pop('target_note')
        self.assertNotIn('your target', brep._sc_condition(row, {}, 'x'))

    def test_the_set_up_path_takes_the_answers(self):
        c = build('example_setup_check', 'setup', valve_levels_kind=[0.0, 1.0], valve_min_on=10.0,
                  valve_min_off=10.0, flatness_dead_band=2.0, **loose())
        self.assertEqual(bw.loose_edge_target_of(bd.validate_case(c)), 30.0)


class Assets(unittest.TestCase):
    def test_the_page_draws_the_questions_from_the_table(self):
        """No page source names the two questions: they come with the question table."""
        self.assertTrue(ba.load_worked_examples())
        d = bpl.QUESTION_BY_ID['flatness_target_edge'].to_dict()
        self.assertEqual(d['show_if'], {'question': 'flatness_target', 'values': ['loose_edges']})


if __name__ == '__main__':
    unittest.main()
