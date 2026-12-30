"""Issue 95 (rank 6): three more kinds of fault in "Find causes".

"What kind of fault is it?" gets three answers after "Edge faults": a badly wound coil (loose,
stepped, towered, collapsed), thickness that varies, scratches or rub marks. They follow the first
two kinds (``test_band_app_issue95_kinds``): rule rows held as data, a few questions, published
rules and no band screening.

Pinned here: the rows, their sources and notes; what speaks against each cause (only what a source
or a definition says); the standings with an unanswered question never against; the computed parts
(a repeat length against rolls and coils; the hoop compression and the air of the winding model,
the same numbers as the engine's own functions, never touching a standing); the summary, report,
data sheet and its round trip; one run of each kind through the app. Software verification of the
interface; nothing here is a claim about the physics.
"""
import copy
import itertools
import json
import math
from pathlib import Path
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_history as bh
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import band_width as bw
from physicroll import wound_roll as wr
from tests.test_band_app import ServerCase
from tests.test_band_app_issue95_history import screen_strings
from tests.test_band_app_issue95_kinds import PRESETS, SOURCE_KEY, START, ans, answers, case_of

ROOT = Path(__file__).resolve().parents[1]
KINDS = ('coil', 'thickness', 'scratch')
IDS = {
    'coil': ('air_wound_in', 'low_tension', 'alignment', 'ironing_roll', 'lap_slip_tower',
             'hoop_compression', 'collapse'),
    'thickness': ('roll_eccentricity', 'coil_locked', 'speed_effect', 'slow_drift', 'incoming',
                  'stop_mark', 'gauge_or_control', 'pack_unequal'),
    'scratch': ('fixed_point', 'lap_slip', 'anneal_rub', 'earlier_step', 'dirty_roll',
                'wrapped_roll_slip', 'coil_weave', 'roll_scratch', 'backup_roll_line',
                'grit_scratches', 'edge_line', 'transit_fretting', 'crosswise_streak')}
QUESTIONS = {
    'coil': ('coil_look', 'coil_when', 'ironing_roll', 'worse_at_higher_speed', 'followed_stop',
             'near_core'),
    'thickness': ('thickness_pattern', 'repeat_changes', 'pitch_observations', 'in_entry_trace',
                  'followed_stop'),
    'scratch': ('line_felt', 'scratch_look', 'line_edge_fixed', 'gone_after_wr_change',
                'first_seen', 'mirror_image', 'ladder_inside', 'near_core',
                'pitch_observations')}
NEW_IDS = ('coil_look', 'coil_when', 'followed_stop', 'near_core', 'thickness_pattern',
           'repeat_changes', 'in_entry_trace', 'scratch_look', 'mirror_image', 'ladder_inside')
IRREGULAR, CROSSWISE = ('thickness_pattern', 'irregular'), ('scratch_look', 'crosswise')
FELT, NOT_FELT = ('line_felt', True), ('line_felt', False)
GONE = ('disappears_after_work_roll_change', True)
LINE, ANGLED = ('scratch_look', 'continuous_line'), ('scratch_look', 'angled')
# every answer that speaks against a cause, by hand; anything more needs a source
AGAINST = {
    'lap_slip_tower': {('coil_look', 'steps')},
    'collapse': {('coil_look', 'steps'), ('coil_look', 'tower')},
    'roll_eccentricity': {('repeat_changes_through_coil', True),
                          ('thickness_pattern', 'head_tail'), ('thickness_pattern', 'drift'),
                          IRREGULAR},
    'coil_locked': {('repeat_changes_through_coil', False),
                    ('thickness_pattern', 'head_tail'), ('thickness_pattern', 'drift'),
                    IRREGULAR},
    'speed_effect': {('thickness_pattern', 'regular'), ('thickness_pattern', 'drift'), IRREGULAR},
    'slow_drift': {('thickness_pattern', 'regular'), ('thickness_pattern', 'head_tail'), IRREGULAR},
    'incoming': {('in_entry_gauge_trace', False)},
    'fixed_point': {ANGLED, CROSSWISE, NOT_FELT},
    'lap_slip': {LINE, ANGLED, CROSSWISE},
    'anneal_rub': {('scratch_look', 'continuous_line')},
    'earlier_step': {('first_seen', 'after_bending_or_levelling')},
    'coil_weave': {LINE, ('scratch_look', 'short_dashes'), CROSSWISE},
    # issue 101
    'gauge_or_control': {('in_entry_gauge_trace', True)},
    'pack_unequal': {(bf.DOUBLED, False)},
    'roll_scratch': {FELT, ('first_seen', 'incoming_strip'), ('line_edge_fixed', True), ANGLED,
                     CROSSWISE},
    'backup_roll_line': {FELT, ('first_seen', 'incoming_strip'), ANGLED, CROSSWISE},
    'grit_scratches': {('first_seen', 'incoming_strip'), LINE},
    'edge_line': {GONE, ANGLED, CROSSWISE}, 'transit_fretting': {LINE},
    'crosswise_streak': {FELT, LINE}}
NIP = dict(ironing_roll_load=2.0, ironing_roll_traction=0.1, ironing_roll_diameter=200.0,
           ironing_roll_cover='steel')


def by_id(view):
    return {x['id']: x for x in view['rows']}


class Rules(unittest.TestCase):
    def test_rows(self):
        for kind in KINDS:
            self.assertEqual(tuple(r.id for r in bf.rules_of(kind)), IDS[kind])
        self.assertEqual({r.id: r.computed for k in KINDS for r in bf.rules_of(k) if r.computed},
                         {'air_wound_in': 'coil_air', 'hoop_compression': 'coil_hoop',
                          'collapse': 'coil_hoop', 'roll_eccentricity': 'roll_pitch',
                          'coil_locked': 'coil_pitch', 'dirty_roll': 'roll_pitch',
                          'speed_effect': 'gauge_speed', 'slow_drift': 'gauge_oil',     # issue 101
                          'incoming': 'gauge_entry'})

    def test_every_contradiction_is_one_of_the_list(self):
        self.assertEqual({r.id: set(r.contradicts) for k in KINDS for r in bf.rules_of(k)
                          if r.contradicts}, AGAINST)

    def test_sources(self):
        ids = {s for k in KINDS for r in bf.rules_of(k) for s, _ in r.sources}
        self.assertEqual(ids, {'OD-AA', 'OD-GB3', 'OD-GB4', 'OD-EAFA', 'OD-EP481', 'OD-US448',
                               'OD-ZHJY05', 'OD-ROI19', 'OD-GOOD05', 'OD-TOY13', 'OD-ABB',
                               'OD-INN', 'OD-ZHF16', 'OD-JON01', 'OD-WAN21', 'PQF-TZZB1203',
                               'OD-GAG', 'DG-CAT92', 'DG-DAL11', 'DG-REN05'})     # issue 101
        self.assertLessEqual(ids, set(bprod.sources()))
        note = (ROOT / 'docs' / 'research' / 'band-screening-2026-11'
                / 'other-defects-and-nip.md').read_text(encoding='utf-8')
        note += (ROOT / 'docs' / 'research' / 'band-screening-2026-11'
                 / 'defect-names-and-gaps.md').read_text(encoding='utf-8')
        for sid in ids - {'PQF-TZZB1203'}:
            self.assertIn(sid, note)

    def test_notes_name_a_narrow_basis(self):
        for rid, words in (('air_wound_in', 'patent'), ('ironing_roll', 'our reading'),
                           ('lap_slip_tower', 'plastic film and paper'),
                           ('lap_slip_tower', 'not published'),
                           ('hoop_compression', 'film and paper'), ('hoop_compression', 'reading'),
                           ('collapse', 'No limit is published'), ('alignment', '10 to 16 µm'),
                           ('roll_eccentricity', 'supplier'), ('coil_locked', 'supplier'),
                           ('speed_effect', 'no number for foil'), ('lap_slip', 'our reading'),
                           ('earlier_step', 'our reading'), ('wrapped_roll_slip', 'steel'),
                           ('wrapped_roll_slip', 'angle of wrap')):
            with self.subTest(rule=rid, words=words):
                self.assertIn(words, bf.RULE_BY_ID[rid].note)
        self.assertIn('Check a set-up', bf.RULE_BY_ID['speed_effect'].check)
        self.assertIn('Thickness change at a speed change', bf.RULE_BY_ID['speed_effect'].check)


class Standings(unittest.TestCase):
    def test_nothing_answered_everything_open(self):
        for kind in KINDS:
            for r in bf.rules_of(kind):
                self.assertEqual(bf.standing(r, ans())[0], 'open', r.id)

    def test_unanswered_never_counts_against(self):
        """Over every combination of answers: "does not fit" always names an answer given, and
        forgetting one answer never makes a cause stand worse."""
        values = {k: [None] + [c for c, _ in ch] if typ == 'choice' else [None, True, False]
                  for k, (_, typ, ch) in bf.KIND_QUESTIONS.items()}
        values.update({k: [None, True, False] for k in bf.REUSED})
        values['pitch_observations'] = [None, bf.GIVEN]
        values['first_seen'] = [None] + list(bd.FIRST_SEEN)
        values[bf.DOUBLED] = [None, True, False]
        rank = {'fits': 0, 'open': 1, 'does_not_fit': 2}
        for kind in KINDS:
            rules = bf.rules_of(kind)
            keys = sorted({c[0] for r in rules for c in r.supports + r.contradicts})
            for combo in itertools.product(*(values[k] for k in keys)):
                a = ans(**dict(zip(keys, combo)))
                for r in rules:
                    st, pro, con = bf.standing(r, a)
                    self.assertEqual(st == 'does_not_fit', bool(con))
                    self.assertTrue(all(a[k] is not None for k, _ in pro + con))
                    if st != 'does_not_fit':
                        continue
                    for k in keys:
                        if a[k] is not None:
                            less = bf.standing(r, dict(a, **{k: None}))[0]
                            self.assertLessEqual(rank[less], rank[st])

    def test_examples(self):
        for kind, given, best in (
                ('coil', dict(coil_look='soft_loose', worse_at_higher_speed=True), 'air_wound_in'),
                ('coil', dict(coil_look='soft_loose'), None),
                ('coil', dict(coil_look='tower'), None),
                ('coil', dict(coil_look='steps', ironing_roll=True), 'ironing_roll'),
                ('coil', dict(coil_look='v_or_bulge', followed_stop=True), 'hoop_compression'),
                ('coil', dict(coil_look='out_of_round', coil_when='later'), 'collapse'),
                ('thickness', dict(thickness_pattern='regular'), None),
                ('thickness', dict(thickness_pattern='regular', repeat_changes=False),
                 'roll_eccentricity'),
                ('thickness', dict(thickness_pattern='regular', repeat_changes=True),
                 'coil_locked'),
                ('thickness', dict(thickness_pattern='head_tail'), 'speed_effect'),
                ('thickness', dict(thickness_pattern='drift'), 'slow_drift'),
                ('thickness', dict(in_entry_trace=True), 'incoming'),
                ('thickness', dict(followed_stop=True), 'stop_mark'),
                ('scratch', dict(scratch_look='continuous_line'), 'fixed_point'),
                ('scratch', dict(scratch_look='short_dashes', mirror_image=True), 'lap_slip'),
                ('scratch', dict(scratch_look='fine_patch', near_core=True), 'anneal_rub'),
                ('scratch', dict(ladder_inside=True), 'earlier_step'),
                ('scratch', dict(first_seen='incoming_strip'), 'earlier_step'),
                ('scratch', dict(first_seen='after_bending_or_levelling'), 'wrapped_roll_slip'),
                ('scratch', dict(scratch_look='angled'), 'coil_weave')):
            with self.subTest(kind=kind, given=given):
                self.assertEqual(bf.evaluate(case_of(fault_kind=kind, **given))['best_id'], best)

    def test_no_against_from_a_plain_no(self):
        """A "no" to the stop, the core, the mirror image, the ladder, the ironing roll or the
        speed speaks against nothing: no source says it does."""
        for kind, given in (
                ('coil', dict(followed_stop=False, near_core=False, ironing_roll=False,
                              worse_at_higher_speed=False, coil_when='winding')),
                ('thickness', dict(followed_stop=False)),
                ('scratch', dict(mirror_image=False, ladder_inside=False, near_core=False))):
            v = bf.evaluate(case_of(fault_kind=kind, **given))
            self.assertEqual({x['standing'] for x in v['rows']}, {'open'}, kind)


class Repeat(unittest.TestCase):
    def pitch(self, kind, pitch_m, **kin):
        c = bd.validate_case(case_of(fault_kind=kind))
        c['observation']['pitch_observations'] = [{'exit_speed_m_s': 5.0, 'pitch_m': pitch_m}]
        c['kinematics'].update(kin)
        return c

    def test_a_roll(self):
        c = self.pitch('thickness', 1.0)
        d = 2 * c['pass']['work_roll_radius_m']
        c['observation']['pitch_observations'][0]['pitch_m'] = math.pi * d
        mill = bd._mill(c, (), with_outside_rolls=True)
        self.assertTrue(bf.roll_pitch(c, mill)['lines'][0].startswith(
            f'A repeat length of {math.pi * d * 1e3:.4g} mm fits one turn of the work roll'))
        c['observation']['fault_kind'] = 'scratch'
        self.assertIn('A mark spacing of', bf.roll_pitch(c, mill)['lines'][0])

    def test_every_roll_that_fits_is_named(self):
        c = self.pitch('thickness', 1.0)
        db = c['kinematics']['backup_roll_diameter_m']
        c['kinematics']['deflector_roll_diameters_m'] = [db * 1.03]
        c['observation']['pitch_observations'][0]['pitch_m'] = math.pi * db
        line = bf.roll_pitch(c, bd._mill(c, (), with_outside_rolls=True))['lines'][0]
        self.assertIn('the backup roll', line)
        self.assertIn(', and also of a deflector roll', line)

    def test_only_an_outside_roll_fits(self):
        c = self.pitch('thickness', 0.785)             # the typical mill's deflector roll
        mill = bd._mill(c, (), with_outside_rolls=True)
        line = bf.roll_pitch(c, mill)['lines'][0]
        self.assertIn('fits one turn of a deflector roll', line)
        self.assertTrue(line.endswith(bf.NO_GAP_ROLL))
        c['observation']['fault_kind'] = 'scratch'      # there any roll can mark
        self.assertNotIn(bf.NO_GAP_ROLL, bf.roll_pitch(c, mill)['lines'][0])

    def test_a_coil_over_its_range(self):
        c = self.pitch('thickness', math.pi * 0.8)
        coil = c['width_model']['coil']
        self.assertEqual((coil['inner_radius_m'], coil['outer_radius_m']), (0.15, 0.6))
        out = bf.coil_pitch(c)
        self.assertIn('fits one turn of the rewind coil when it is about 800 mm across (it runs '
                      'from 300 mm to 1200 mm)', out['lines'][0])
        self.assertIn('measure at two coil sizes', out['note'])
        self.assertAlmostEqual(out['rows'][0]['matches'][0]['diameter_m'], 0.8)
        self.assertIn('fits no coil', bf.coil_pitch(self.pitch('thickness', 0.05))['lines'][0])
        self.assertIsNone(bf.coil_pitch(bd.validate_case(case_of(fault_kind='thickness'))))

    def test_the_unwind_coil_is_stretched(self):
        c = self.pitch('thickness', 1.0)
        c['width_model'].pop('coil', None)
        c['kinematics'].update(exit_coil_diameter_m=None, entry_coil_diameter_m=1.0)
        c.pop('foil_gauge_control', None)
        ratio = c['pass']['entry_thickness_m'] / c['pass']['exit_thickness_m']
        c['observation']['pitch_observations'][0]['pitch_m'] = math.pi * ratio
        c['notes'] = []                 # issue 100: an entered diameter, not the typical mill's
        self.assertIn('the unwind coil (entered as 1000 mm across)',
                      bf.coil_pitch(c)['lines'][0])
        c['kinematics']['entry_coil_diameter_m'] = None
        self.assertIsNone(bf.coil_pitch(c))


class Winding(unittest.TestCase):
    """The coil's computed lines come from the engine's own winding functions."""

    def case(self, **kw):
        return bd.validate_case(case_of(fault_kind='coil', **kw))

    def test_no_winding_inputs_no_hoop_line(self):
        c = self.case()
        self.assertIsNone(c['width_model'].get('coil_winding'))
        w = bw.coil_beside_fault(c)
        self.assertIsNone(w['winding'])
        self.assertIsNone(bf.coil_hoop(w))
        self.assertEqual(by_id(bf.evaluate(c, None, w))['hoop_compression']['computed'], None)

    def test_no_coil_nothing(self):
        c = self.case()
        c['width_model'].pop('coil')
        self.assertEqual(bw.coil_beside_fault(c), {'winding': None, 'air': None})
        self.assertIsNone(bf.coil_air(bw.coil_beside_fault(c)))
        self.assertEqual(bw.coil_beside_fault(dict(c, width_model=None)),
                         {'winding': None, 'air': None})

    def test_air_bounds_are_the_entrained_film(self):
        c = self.case()
        a = bw.coil_beside_fault(c)['air']
        coil, p = c['width_model']['coil'], c['pass']
        self.assertEqual(a['kind'], 'bounds')
        want = wr.entrained_air_film_m(
            coil['inner_radius_m'], 2 * p['exit_speed_m_s'],
            coil['winding_tension_pa'] * p['exit_thickness_m'])
        self.assertAlmostEqual(a['film_at_core_m'] / want, 1.0, places=6)
        self.assertGreater(a['film_at_outer_radius_m'], a['film_at_core_m'])
        out = bf.coil_air({'air': a})
        self.assertIn('between none (all pressed out)', out['lines'][0])
        self.assertIn('not checked on aluminium foil', out['note'])

    def test_hoop_compression_is_the_sections_own(self):
        c = self.case(stack_law_kind='published_law')
        w = bw.coil_beside_fault(c)['winding']
        self.assertEqual((w['status'], w['strip']), ('COMPUTED', 'even across the width'))
        self.assertEqual([x['air'] for x in w['cases']], ['none'])
        x = w['cases'][0]
        # the section called with an even strip and its own lane width gives the same coil
        width = c['pass']['width_m']
        cw = dict(c['width_model']['coil_winding'], thickness_profile={
            'positions_m': [0.0, width], 'thickness_deviation_m': [0.0, 0.0]})
        sec = bw.coil_winding_section(c, dict(c['width_model'], coil_winding=cw), {}, width / 2,
                                      width, _air='none')
        self.assertEqual(x['inner_laps_in_hoop_compression'], bw.CW_FLAG_HOOP in sec['flags'])
        low = min(v['min_hoop_stress_pa'] for v in sec['per_lane'])
        self.assertAlmostEqual(x['min_hoop_stress_pa'] / low, 1.0, places=6)
        self.assertTrue(x['inner_laps_in_hoop_compression'])
        self.assertLess(x['from_radius_m'], x['to_radius_m'])
        line = bf.coil_hoop({'winding': w})
        self.assertIn('squeezed along their length', line['lines'][0])
        self.assertIn('no limit is published', line['note'])

    def test_ironing_roll_gives_the_film_past_the_nip(self):
        c = self.case(stack_law_kind='published_law', **NIP)
        w = bw.coil_beside_fault(c)
        self.assertEqual(w['air']['kind'], 'nip_formula')
        self.assertEqual([x['air'] for x in w['winding']['cases']], ['none', 'nip'])
        bounds = bw.coil_beside_fault(self.case())['air']
        self.assertLess(w['air']['film_at_outer_radius_m'], bounds['film_at_outer_radius_m'])
        out = bf.coil_air(w)
        self.assertIn('Air past the ironing roll', out['lines'][0])
        self.assertIn('Outside what the source computed', out['note'])
        # without its diameter: the two bounds, and the winding once per bound
        less = {k: v for k, v in NIP.items() if k in ('ironing_roll_load',
                                                      'ironing_roll_traction')}
        w = bw.coil_beside_fault(self.case(stack_law_kind='published_law', **less))
        self.assertEqual(w['air']['kind'], 'bounds')
        self.assertEqual([x['air'] for x in w['winding']['cases']], ['none', 'all'])

    def test_a_section_that_gives_nothing_says_so(self):
        c = self.case(stack_law_kind='published_law')
        for fake in ({'status': 'NOT_ASSESSABLE', 'reason': 'x', 'stack_law': {'a': 1}},
                     {'status': 'NOT_ASSESSABLE', 'reason': 'x'}):
            with mock.patch.object(bw, 'coil_winding_section', return_value=dict(fake)):
                w = bw.coil_beside_fault(c)
            self.assertEqual(w['winding']['cases'], [])
            line = bf.coil_hoop(w)['lines'][0]
            self.assertIn('gives no result', line)
            self.assertEqual('stiffness of the foil stack' in line, 'stack_law' in fake)
        with mock.patch.object(bw, 'coil_winding_section', side_effect=ValueError('bad')):
            self.assertEqual(bw.coil_beside_fault(c)['winding']['status'], 'NOT_ASSESSABLE')

    def test_the_computed_lines_change_no_standing(self):
        for look in (None,) + tuple(v for v, _ in bf.COIL_LOOKS):
            kw = {'coil_look': look} if look else {}
            c = self.case(stack_law_kind='published_law', **kw)
            with_, without = bf.evaluate(c, None, bw.coil_beside_fault(c)), bf.evaluate(c)
            self.assertEqual([(r['id'], r['standing']) for r in with_['rows']],
                             [(r['id'], r['standing']) for r in without['rows']])
            self.assertEqual(with_['best_id'], without['best_id'])

    def test_the_other_kinds_never_call_the_winding(self):
        with mock.patch.object(bw, 'coil_beside_fault', side_effect=AssertionError):
            for kind in ('holes', 'edge', 'thickness', 'scratch'):
                self.assertEqual(bd.diagnose(case_of(fault_kind=kind))['fault_kind'], kind)


class Case(unittest.TestCase):
    def test_round_trip(self):
        for given in (
                dict(fault_kind='coil', coil_look='tower', coil_when='later', followed_stop=True,
                     near_core=False, ironing_roll=True, worse_at_higher_speed=False),
                dict(fault_kind='thickness', thickness_pattern='regular', repeat_changes=True,
                     in_entry_trace=False, followed_stop=False),
                dict(fault_kind='scratch', scratch_look='angled', mirror_image=True,
                     ladder_inside=False, near_core=True, first_seen='bite_exit')):
            with self.subTest(kind=given['fault_kind']):
                case = case_of(**given)
                back = bpl.answers_from_case(case)
                for k, val in given.items():
                    self.assertEqual(back['values'][k], val, k)
                self.assertEqual(bpl.case_from_answers(dict(back, way_in='causes'),
                                                       PRESETS[START]), case)
                self.assertEqual(bd.validate_case(case)['observation']['fault_kind'],
                                 given['fault_kind'])

    def test_blank_answers_write_nothing(self):
        ob = case_of()['observation']
        self.assertEqual([k for k in bf.OBS_KEYS if k in ob], [])

    def test_refusals(self):
        base = bd.validate_case(case_of())
        for obs in ({'coil_look': 'round'}, {'coil_fault_when': True},
                    {'thickness_pattern': 'wavy'}, {'scratch_look': 1},
                    {'mirror_image_facing_lap': 'yes'}, {'followed_stop_or_break': 1}):
            with self.subTest(obs=obs):
                c = copy.deepcopy(base)
                c['observation'].update(obs)
                with self.assertRaises(ValueError):
                    bd.validate_case(c)


class SummaryAndReport(unittest.TestCase):
    CASES = (dict(fault_kind='coil', coil_look='soft_loose', worse_at_higher_speed=True,
                  stack_law_kind='published_law', changed_before=['work_rolls_changed']),
             dict(fault_kind='thickness', thickness_pattern='regular', repeat_changes=False,
                  pitch_observations=[{'exit_speed_m_s': 600.0, 'pitch_m': 785.0}]),
             dict(fault_kind='scratch', scratch_look='short_dashes', mirror_image=True))

    def test_summary_schema_and_plain_words(self):
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 17)
        try:
            from jsonschema import Draft202012Validator
            v = Draft202012Validator(schema)
        except ImportError:
            v = None
        for given in self.CASES:
            kind = given['fault_kind']
            with self.subTest(kind=kind):
                r = bd.diagnose(case_of(**given))
                s = bpl.plain_summary(r)
                self.assertEqual((s['schema_revision'], s['fault_kind'], s['fault_kind_words']),
                                 (17, kind, bf.KIND_WORDS[kind]))
                self.assertEqual(s['trust']['level'], 'LOW')
                self.assertEqual([x['text'] for x in s['trust']['reasons']],
                                 [bf.trust_reason(kind)])
                self.assertEqual(r['limitations'], list(bf.LIMITATIONS_OF[kind]))
                self.assertTrue(s['fault_view']['rows'][0]['computed_lines']
                                or kind == 'scratch')
                for t in screen_strings({k: x for k, x in s.items() if k != 'history_view'}):
                    self.assertIsNone(SOURCE_KEY.search(t), t)
                json.dumps(s, allow_nan=False)
                if v:
                    self.assertEqual([e.message[:200] for e in v.iter_errors(s)], [])
        # "Before it started" joins the checks as for the first kinds
        s = bpl.plain_summary(bd.diagnose(case_of(**self.CASES[0])))
        self.assertEqual(s['history_view']['rows'][0]['id'], 'work_rolls_changed')
        self.assertIn(bh.RULE_BY_ID['work_rolls_changed'].check,
                      [c['text'] for c in s['next_checks'] if c.get('from_history')])

    def test_report(self):
        for given in self.CASES:
            kind = given['fault_kind']
            with self.subTest(kind=kind):
                r = bd.diagnose(case_of(**given))
                h = brep.render_band_report(r)
                self.assertEqual(h, brep.render_band_report(r))
                self.assertIn(f'<h1>{bf.KIND_WORDS[kind]}: causes from published rules</h1>', h)
                self.assertIn(bf.trust_reason(kind), h)
                for rule in bf.rules_of(kind):
                    for sid, lvl in rule.sources:
                        self.assertIn(f'{sid} {lvl}', h)
                for lim in bf.LIMITATIONS_OF[kind]:
                    self.assertIn(lim.replace('"', '&quot;').replace("'", '&#x27;'), h)


class Sheet(unittest.TestCase):
    def see(self, **values):
        sheet = bs.make('causes', PRESETS[START], None, [], answers(**values), tool_version='t',
                        made='2026-12-22')
        return sheet, [r for r in sheet['rows'] if r['sheet'] == 'What do you see']

    def test_each_kind_lists_its_questions(self):
        for kind in KINDS:
            _, see = self.see(fault_kind=kind)
            self.assertEqual([r['id'] for r in see],
                             ['fault_kind'] + list(QUESTIONS[kind]) + list(bpl.HISTORY_IDS))
        by = {r['id']: r for r in self.see(fault_kind='scratch')[1]}
        self.assertEqual(by['first_seen']['wording'], 'Where do the scratches first appear?')

    def test_band_sheet_names_both_kinds_of_a_shared_question(self):
        _, see = self.see()
        ids = [r['id'] for r in see]
        for qid in NEW_IDS:
            self.assertEqual(ids.count(qid), 1, qid)
        only = next(r for r in see if r['id'] == 'followed_stop')['only_if']
        self.assertIn(bf.KIND_WORDS['coil'], only)
        self.assertIn(bf.KIND_WORDS['thickness'], only)

    def test_round_trip(self):
        for kind, given in (('coil', {'coil_look': 'v_or_bulge', 'followed_stop': True}),
                            ('thickness', {'thickness_pattern': 'regular',
                                           'repeat_changes': True, 'followed_stop': False}),
                            ('scratch', {'scratch_look': 'fine_patch', 'near_core': True,
                                         'first_seen': 'incoming_strip'})):
            sheet, see = self.see(fault_kind=kind)
            by = {r['id']: r for r in see}
            for k, v in dict(given, fault_kind=kind).items():
                by[k]['value'] = v
            for data in (bs.to_json(sheet), bs.to_xlsx(sheet)):
                got = bs.judge(bs.read(data), answers(), PRESETS[START], 'causes')
                acc = {x['id']: x['value'] for x in got['accepted']}
                self.assertEqual({k: acc.get(k) for k in given}, given)
                self.assertEqual(acc['fault_kind'], kind)
            self.assertIn(bf.KIND_WORDS[kind], bs.to_html(sheet).decode('utf-8'))


class Questions(unittest.TestCase):
    def test_questions_of_each_kind(self):
        see = [q.id for q in bpl.QUESTIONS if q.step == 'see']
        # the thirteen of rank 8 and the seven of issue 101 follow them, then "Before it started"
        self.assertEqual(see[-34:-24], list(NEW_IDS))
        for kind in KINDS:
            self.assertEqual(bpl.FAULT_KIND_ORDER[kind], QUESTIONS[kind])
            # issue 101: line marks bring three to the scratches, one of them only for a line
            self.assertTrue(3 <= len(QUESTIONS[kind]) <= (9 if kind == 'scratch' else 6))
            for qid in QUESTIONS[kind]:
                q = bpl.QUESTION_BY_ID[qid]
                self.assertIn(kind, bpl.fault_kinds_of(q))
                if 'bands' in bpl.fault_kinds_of(q):         # reused: the kind's own words
                    w = q.to_dict()['kind_words'][kind]
                    self.assertNotIn('band', w['wording'].lower())
        for qid in NEW_IDS:
            q = bpl.QUESTION_BY_ID[qid]
            self.assertFalse(q.ask_first)
            self.assertEqual(q.unknown, 'null')
            self.assertLessEqual(len(q.help.split()), 30)
            self.assertIsNone(SOURCE_KEY.search(q.wording + ' ' + q.full_help))
            self.assertNotIn(qid, bpl.ADDON_BY_QUESTION)
        self.assertEqual(bpl.QUESTION_BY_ID['repeat_changes'].show_if,
                         ('thickness_pattern', ('regular',)))

    def test_every_answer_a_rule_reads_is_asked(self):
        for kind in KINDS:
            keys = {bpl.QUESTION_BY_ID[q].key.split('.', 1)[1] for q in QUESTIONS[kind]}
            read = {c[0] for r in bf.rules_of(kind) for c in r.supports + r.contradicts}
            keys |= {bpl.QUESTION_BY_ID[q].key for q in bpl.FAULT_KIND_BORROWS.get(kind, {})}
            # the repeat length of thickness is matched, not a standing (it fits rolls and coils)
            self.assertEqual(read, keys - ({'pitch_observations'} if kind == 'thickness'
                                           else set()))

    def test_front_page_names_the_kinds(self):
        # issue 99: the card draws the kinds from the kind question, no longer in its sentence
        self.assertEqual(bpl.way_front('causes')['kinds_question'], 'fault_kind')
        text = ' '.join(w for _, w in bpl.QUESTION_BY_ID['fault_kind'].choices).lower()
        for w in ('bands', 'marks', 'scratches', 'holes', 'edge faults', 'thickness', 'coil'):
            self.assertIn(w, text)


class AppRun(ServerCase):
    def test_a_run_of_each_kind(self):
        for given, best in zip(SummaryAndReport.CASES,
                               ('air_wound_in', 'roll_eccentricity', 'lap_slip')):
            kind = given['fault_kind']
            with self.subTest(kind=kind):
                st, out = self.client.json('POST', '/api/runs', {
                    'preset': START, 'profile': 'quick', 'answers': answers(**given)})
                self.assertEqual(st, 202, out)
                done, _ = self.wait(out['id'])
                self.assertEqual(done['run']['status'], 'done', done['run'].get('error'))
                self.assertEqual(done['run']['fault_kind'], kind)
                self.assertEqual([x['id'] for x in done['run']['leaders']], [best])
                resp, html = self.client.request('GET', f'/api/runs/{out["id"]}/report.html')
                self.assertEqual(resp.status, 200)
                self.assertIn(b'causes from published rules', html)


if __name__ == '__main__':
    unittest.main()
