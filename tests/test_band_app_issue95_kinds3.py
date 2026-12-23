"""Issue 95 (rank 8): the last four kinds of fault in "Find causes".

"What kind of fault is it?" gets four answers after the first six: spots, dirt or stains; wrinkles
or creases; the matt side of doubled foil; faults after annealing. Its ten answers stand under
three small headings. They follow the kinds before them (``test_band_app_issue95_kinds`` and
``_kinds2``): rule rows held as data, a few questions, published rules and no band screening.

Pinned here: the ten answers in their groups; the rows, their sources and notes; what speaks
against each cause; the standings with an unanswered question never against; the computed line of
wrinkles (the same numbers as the engine's own trough check, never touching a standing); the anneal
rule stated and not worked out; the summary, report, data sheet and its round trip; the label
"Repeat length" of thickness; one run of each kind through the app. Software verification of the
interface; nothing here is a claim about the physics.
"""
import copy
import itertools
import json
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
from tests.test_band_app import ServerCase
from tests.test_band_app_issue95_history import screen_strings
from tests.test_band_app_issue95_kinds import PRESETS, SOURCE_KEY, START, ans, answers, case_of

ROOT = Path(__file__).resolve().parents[1]
NOTES = ROOT / 'docs' / 'research' / 'band-screening-2026-11'
KINDS = ('spots', 'wrinkle', 'matt_side', 'after_anneal')
BRIGHT = ('bright_roll_print', 'bright_film_break', 'bright_lap_contact', 'bright_stain',
          'bright_dent', 'bright_stock')                              # issue 101
IDS = {
    'spots': ('smudge', 'machine_debris', 'drips', 'rolled_in', 'water_stain', 'oil_carried',
              'casting_streak', 'dirt_line', 'oil_residue') + BRIGHT,
    'wrinkle': ('span_troughs', 'rolled_over', 'fine_wrinkles', 'heat_wrinkles',
                'lengthwise_bulge', 'core_waves', 'entry_fold_split'),
    'matt_side': ('bright_load', 'bright_surface', 'gloss_oil', 'grain_stripes'),
    'after_anneal': ('oil_stain', 'oil_left', 'anneal_long', 'wound_hard', 'sticky_oil',
                     'uneven_oxidation', 'chilled_laps', 'cooled_bulge', 'oil_blister')}
QUESTIONS = {
    'spots': ('spot_look', 'spot_is_dent', 'wipes_off', 'under_drip', 'wiper_cleaning', 'faces',
              'pitch_observations', 'gone_after_wr_change', 'mirror_image', 'tracks_speed',
              'warm_oil', 'follows_mother'),
    'wrinkle': ('fold_direction', 'fold_ironed', 'changes_with_tension', 'ironing_roll',
                'worse_outer_wraps', 'only_after_anneal'),
    'matt_side': ('matt_look', 'matt_both_sheets', 'follows_oil_applicator', 'tracks_speed',
                  'follows_mother'),
    'after_anneal': ('anneal_look', 'anneal_place', 'coil_tightness', 'under_drip',
                     'ironing_roll')}
NEW_IDS = ('spot_look', 'wipes_off', 'under_drip', 'follows_mother', 'fold_direction',
           'fold_ironed', 'only_after_anneal', 'matt_look', 'matt_both_sheets',
           'follows_oil_applicator', 'anneal_look', 'anneal_place', 'coil_tightness')
GROUPS = (('On the surface', ('bands', 'scratch', 'spots', 'matt_side')),
          ('Holes, shape and thickness', ('holes', 'edge', 'thickness', 'wrinkle')),
          ('The coil and after', ('coil', 'stuck_laps', 'after_anneal')))


def _pairs(key, *vals):
    return {(key, v) for v in vals}


FOLD, LOOK, MATT, AFTER = 'fold_direction', 'spot_look', 'matt_look', 'anneal_look'
SURFACE = ('oil_stain', 'oil_left', 'anneal_long', 'wound_hard', 'sticky_oil',
           'uneven_oxidation')
# every answer that speaks against a cause, by hand; anything more needs a source
AGAINST = {
    'smudge': _pairs(LOOK, 'white_stain', 'bright_spots'),
    'machine_debris': _pairs(LOOK, 'white_stain', 'bright_spots'),
    **{k: _pairs(LOOK, 'bright_spots') for k in ('water_stain', 'dirt_line', 'oil_residue')},
    'casting_streak': _pairs(LOOK, 'black_spots', 'drop_shapes', 'pressed_points',
                             'bright_spots'),
    'span_troughs': _pairs(FOLD, 'across_strip'),
    'rolled_over': _pairs(FOLD, 'along_strip', 'across_strip')
    | _pairs('fold_ironed_bright', False),
    'fine_wrinkles': _pairs(FOLD, 'across_strip'),
    'heat_wrinkles': _pairs(FOLD, 'across_strip', 'at_angle')
    | _pairs('only_after_annealing', False) | _pairs('worse_toward_outer_wraps', False),
    'lengthwise_bulge': _pairs(FOLD, 'across_strip', 'at_angle'),
    'core_waves': _pairs(FOLD, 'along_strip', 'at_angle')
    | _pairs('worse_toward_outer_wraps', True),
    'bright_load': _pairs(MATT, 'two_gloss', 'matt_stripes'),
    'bright_surface': _pairs(MATT, 'two_gloss', 'matt_stripes'),
    'gloss_oil': _pairs(MATT, 'bright_spots'), 'grain_stripes': _pairs(MATT, 'bright_spots'),
    **{k: _pairs(AFTER, 'raised_lane', 'outer_wrinkles', 'blisters') for k in SURFACE},
    'chilled_laps': _pairs(AFTER, 'stain_marks', 'wets_badly', 'stuck_laps', 'raised_lane',
                           'blisters'),
    'cooled_bulge': _pairs(AFTER, 'stain_marks', 'wets_badly', 'stuck_laps', 'outer_wrinkles',
                           'blisters'),
    # issue 101
    'oil_blister': _pairs(AFTER, 'stain_marks', 'wets_badly', 'stuck_laps', 'outer_wrinkles',
                          'raised_lane'),
    'entry_fold_split': _pairs(FOLD, 'across_strip'),
    **{k: _pairs(LOOK, *(v for v, _ in bf.SPOT_LOOKS if v != 'bright_spots')) for k in BRIGHT}}
for _k, _more in (('bright_roll_print', _pairs('wipes_off', True)),
                  ('bright_film_break', _pairs('wipes_off', True)
                   | _pairs('follows_mother_coil', True)),
                  ('bright_lap_contact', _pairs('disappears_after_work_roll_change', True)),
                  ('bright_dent', _pairs('spot_is_dent', False)),
                  ('bright_stock', _pairs('disappears_after_work_roll_change', True))):
    AGAINST[_k] = AGAINST[_k] | _more
AGAINST['wound_hard'] = AGAINST['wound_hard'] | _pairs('coil_tightness', 'loosely_wound')


class Rules(unittest.TestCase):
    def test_kinds_in_three_groups(self):
        self.assertEqual(bf.KIND_IDS[6:], KINDS + ('stuck_laps',))
        self.assertEqual([lab for _, lab in bf.KINDS[6:]],
                         ['Spots, dirt or stains', 'Wrinkles or creases',
                          'Matt side of doubled foil',
                          'After annealing (stain, sticking, poor wetting)',
                          'Laps that stick before annealing'])
        self.assertEqual(bf.KIND_GROUPS, GROUPS)
        self.assertEqual(sorted(k for _, ks in bf.KIND_GROUPS for k in ks), sorted(bf.KIND_IDS))
        # what the page draws: the choices' own values, bands stored as nothing
        d = bpl.QUESTION_BY_ID['fault_kind'].to_dict()
        self.assertEqual([(g['title'], tuple(g['values'])) for g in d['choice_groups']],
                         [(t, tuple(ks)) for t, ks in GROUPS])
        drawn = [v for g in d['choice_groups'] for v in g['values']]
        self.assertEqual(sorted(drawn), sorted(c['value'] for c in d['choices']))
        self.assertNotIn('choice_groups', bpl.QUESTION_BY_ID['faces'].to_dict())

    def test_rows(self):
        for kind in KINDS:
            self.assertEqual(tuple(r.id for r in bf.rules_of(kind)), IDS[kind])
        self.assertEqual({r.id: r.computed for k in KINDS for r in bf.rules_of(k) if r.computed},
                         {'span_troughs': 'span_troughs', 'bright_roll_print': 'roll_pitch',
                          'bright_lap_contact': 'lap_pressure'})
        checks = [r.check for r in bf.RULES]
        for a, b in itertools.permutations(checks, 2):
            self.assertNotIn(a, b)
        for r in bf.RULES:
            self.assertLessEqual(len(r.mechanism.split()), 45, r.id)

    def test_every_contradiction_is_one_of_the_list(self):
        self.assertEqual({r.id: set(r.contradicts) for k in KINDS for r in bf.rules_of(k)
                          if r.contradicts}, AGAINST)

    def test_sources(self):
        ids = {s for k in KINDS for r in bf.rules_of(k) for s, _ in r.sources}
        self.assertEqual(ids, {'OD-AA', 'OD-GB3', 'OD-GB4', 'OD-EAFA', 'OD-REI96', 'OD-MEK20',
                               'OD-ZHU11', 'OD-SCHE04', 'OD-LU00', 'OD-ZHJ08', 'OD-US830',
                               'OD-TOY13', 'SS-S55', 'SS-S74', 'GP-D2', 'PQF-PTP10',
                               'PQF-TZZB1203'} | {                           # issue 101
            'OD-GAG', 'PG-MAK', 'PG-ALC26', 'PG-YAL10', 'GP-R13', 'DG-SEM', 'DG-DAL11',
            'DG-SATO1', 'DG-SATO2', 'DG-CAT92'})
        self.assertLessEqual(ids, set(bprod.sources()))
        text = ''.join((NOTES / n).read_text(encoding='utf-8')
                       for n in ('other-defects-and-nip.md', 'defect-names-and-gaps.md',
                                 'plant-gaps-changes-breaks-yield.md'))
        for sid in ids - {'GP-D2', 'PQF-TZZB1203'}:
            self.assertIn(sid, text)
        self.assertIn('GP-D2', (NOTES / 'plant-gaps-equipment-automation-downstream.md')
                      .read_text(encoding='utf-8'))

    def test_notes_say_what_is_our_reading(self):
        for rid, words in (
                ('smudge', 'wipes off is our reading'), ('machine_debris', 'our reading'),
                ('drips', 'our reading'), ('rolled_in', 'our reading'),
                ('water_stain', 'can also be black'), ('casting_streak', 'our reading'),
                ('span_troughs', 'our reading'), ('span_troughs', 'Check a set-up'),
                ('rolled_over', 'our reading'), ('heat_wrinkles', 'One producer'),
                ('lengthwise_bulge', 'our reading'), ('bright_load', 'catalogues disagree'),
                ('bright_surface', 'our reading'), ('gloss_oil', 'our reading'),
                ('grain_stripes', 'our reading'), ('wound_hard', 'One producer'.lower()),
                ('oil_left', 'Not worked out here'), ('anneal_long', 'laboratory'),
                ('sticky_oil', 'patent')) + tuple((r, 'our reading')
                                                  for r in IDS['after_anneal']):
            with self.subTest(rule=rid, words=words):
                self.assertIn(words, bf.RULE_BY_ID[rid].note)

    def test_the_anneal_rule_is_stated_not_worked_out(self):
        """GP-D2: 0.1 <= W / sqrt(Ra t) <= 0.6; the app asks neither the hours nor Ra."""
        long_, short = bf.RULE_BY_ID['anneal_long'], bf.RULE_BY_ID['oil_left']
        self.assertIn('below 0.1', long_.check)
        self.assertIn('above 0.6', short.check)
        for w in ('the width is in m', 'Ra in µm', 'the mean of both faces', 'the time in h'):
            self.assertIn(w, short.note)
        for r in (long_, short):
            self.assertIn(('GP-D2', 'EX'), r.sources)
            self.assertFalse(r.computed)


class Standings(unittest.TestCase):
    def test_nothing_answered_everything_open(self):
        for kind in KINDS:
            for r in bf.rules_of(kind):
                self.assertEqual(bf.standing(r, ans())[0], 'open', r.id)

    def test_unanswered_never_counts_against(self):
        """Over every combination of the answers a rule reads: "does not fit" always names an
        answer given, and forgetting one answer never makes a cause stand worse."""
        values = {k: [None] + [c for c, _ in ch] if typ == 'choice' else [None, True, False]
                  for k, (_, typ, ch) in bf.KIND_QUESTIONS.items()}
        values.update({k: [None, True, False] for k in bf.REUSED})
        values['faces'] = [None] + list(bpl.FACES_VALUES)
        values['pitch_observations'] = [None, bf.GIVEN]
        rank = {'fits': 0, 'open': 1, 'does_not_fit': 2}
        for kind in KINDS:
            for r in bf.rules_of(kind):
                keys = sorted({c[0] for c in r.supports + r.contradicts})
                for combo in itertools.product(*(values[k] for k in keys)):
                    a = ans(**dict(zip(keys, combo)))
                    st, pro, con = bf.standing(r, a)
                    self.assertEqual(st == 'does_not_fit', bool(con))
                    self.assertTrue(all(a[k] is not None for k, _ in pro + con))
                    for k in keys:
                        if st == 'does_not_fit' and a[k] is not None:
                            less = bf.standing(r, dict(a, **{k: None}))[0]
                            self.assertLessEqual(rank[less], rank[st])

    def test_examples(self):
        for kind, given, best in (
                ('spots', dict(spot_look='dark_film'), 'smudge'),
                ('spots', dict(spot_look='black_spots', wiper_cleaning=True), 'machine_debris'),
                ('spots', dict(spot_look='drop_shapes', under_drip=True), 'drips'),
                ('spots', dict(spot_look='pressed_points'), 'rolled_in'),
                # issue 101: the look alone fits water and residue from the oil alike
                ('spots', dict(spot_look='white_stain'), None),
                ('spots', dict(spot_look='oily_film'), 'oil_carried'),
                ('spots', dict(spot_look='light_stripes', follows_mother=True),
                 'casting_streak'),
                ('wrinkle', dict(fold_direction='across_strip'), 'core_waves'),
                ('wrinkle', dict(fold_direction='at_angle', fold_ironed=True), 'rolled_over'),
                ('wrinkle', dict(fold_direction='along_strip'), None),
                ('wrinkle', dict(only_after_anneal=True, worse_outer_wraps=True),
                 'heat_wrinkles'),
                ('matt_side', dict(matt_look='bright_spots'), None),
                ('matt_side', dict(matt_look='bright_spots', tracks_speed=True), 'bright_load'),
                ('matt_side', dict(matt_look='bright_spots', matt_both_sheets=True),
                 'bright_surface'),
                ('matt_side', dict(matt_look='two_gloss'), 'gloss_oil'),
                ('matt_side', dict(matt_look='matt_stripes'), 'grain_stripes'),
                ('after_anneal', dict(anneal_look='wets_badly'), 'oil_left'),
                ('after_anneal', dict(anneal_look='stain_marks', anneal_place='at_edges'),
                 'oil_stain'),
                ('after_anneal', dict(anneal_look='stuck_laps', anneal_place='in_lane'),
                 'wound_hard'),
                ('after_anneal', dict(anneal_look='outer_wrinkles'), 'chilled_laps'),
                ('after_anneal', dict(anneal_look='raised_lane'), 'cooled_bulge')):
            with self.subTest(kind=kind, given=given):
                self.assertEqual(bf.evaluate(case_of(fault_kind=kind, **given))['best_id'], best)

    def test_no_against_from_a_plain_no(self):
        """A "no" that no source reads against a cause leaves every cause open."""
        for kind, given in (
                ('spots', dict(under_drip=False, follows_mother=False, wiper_cleaning=False)),
                ('wrinkle', dict(changes_with_tension=False, ironing_roll=False)),
                ('matt_side', dict(matt_both_sheets=False, follows_oil_applicator=False,
                                   tracks_speed=False, follows_mother=False)),
                ('after_anneal', dict(under_drip=False, ironing_roll=False))):
            v = bf.evaluate(case_of(fault_kind=kind, **given))
            self.assertEqual({x['standing'] for x in v['rows']}, {'open'}, kind)


class Spans(unittest.TestCase):
    """The computed line of "Tension troughs or creases in a free span"."""

    def row(self, case):
        view = bpl.plain_summary(bd.diagnose(case))['fault_view']
        return next(r for r in view['rows'] if r['id'] == 'span_troughs')

    def test_threshold_is_the_trough_checks_own(self):
        case = bd.validate_case(case_of(fault_kind='wrinkle'))
        got = bf.span_troughs(bw.spans_beside_fault(case))
        own = bw._troughs(case, case['width_model'], case['observation'])
        self.assertEqual(
            [(r['span'], r['trough_critical_lateral_stress_pa']) for r in got['rows']],
            [(k, own[k]['trough_critical_lateral_stress_pa'])
             for k in ('entry_span', 'exit_span')])
        self.assertEqual(len(got['lines']), 1)
        self.assertIn('No sideways stress is entered to compare with', got['lines'][0])
        for w in ('Check a set-up', 'changes no standing', 'does not say that your wrinkles are '
                  'troughs', 'about 15 times'):
            self.assertIn(w, got['note'])

    def test_entered_and_alignment_stress(self):
        for frac, word in ((.5, 'below the'), (2., 'at or above the')):
            case = case_of(fault_kind='wrinkle')
            crit = min(abs(r['trough_critical_lateral_stress_pa']) for r in bf.span_troughs(
                bw.spans_beside_fault(bd.validate_case(case)))['rows'])
            case['width_model']['lateral_compressive_stress_pa'] = frac * crit
            got = bf.span_troughs(bw.spans_beside_fault(bd.validate_case(case)))
            exit_ = next(x for x in got['lines'] if 'after the roll gap' in x)
            self.assertIn('you entered', exit_)
            self.assertIn(word, exit_)
        spans = bw.spans_beside_fault(bd.validate_case(case_of(fault_kind='wrinkle')))
        spans['exit_span'].update(
            lateral_compressive_stress_pa=1e9,
            lateral_stress_basis=bw.SPAN_LATERAL_BASIS_COMPUTED)
        got = bf.span_troughs(spans)
        self.assertIn('from the roller alignment you entered', got['lines'][0])
        self.assertIn('before the roll gap', got['lines'][1])

    def test_no_width_inputs_no_line(self):
        case = bd.validate_case(case_of('example_bearing_order', fault_kind='wrinkle'))
        self.assertIsNone(case.get('width_model'))
        self.assertIsNone(bw.spans_beside_fault(case))
        self.assertIsNone(bf.span_troughs(None))
        self.assertEqual(self.row(case_of('example_bearing_order', fault_kind='wrinkle'))
                         ['computed_lines'], [])

    def test_the_line_changes_no_standing(self):
        case = bd.validate_case(case_of(fault_kind='wrinkle', fold_direction='along_strip'))
        a = bf.evaluate(case)
        b = bf.evaluate(case, spans=bw.spans_beside_fault(case))
        self.assertEqual([(r['id'], r['standing']) for r in a['rows']],
                         [(r['id'], r['standing']) for r in b['rows']])
        self.assertEqual(a['best_id'], b['best_id'])

    def test_the_other_kinds_never_call_it(self):
        with mock.patch.object(bw, 'spans_beside_fault', side_effect=AssertionError):
            for kind in ('holes', 'edge', 'coil', 'thickness', 'scratch', 'spots', 'matt_side',
                         'after_anneal'):
                bd.diagnose(case_of(fault_kind=kind))


FULL = (
    dict(fault_kind='spots', spot_look='pressed_points', wipes_off=False, under_drip=False,
         wiper_cleaning=False, faces='both', follows_mother=False),
    dict(fault_kind='wrinkle', fold_direction='at_angle', fold_ironed=True,
         changes_with_tension=True, ironing_roll=False, worse_outer_wraps=False,
         only_after_anneal=False),
    dict(fault_kind='matt_side', matt_look='two_gloss', matt_both_sheets=False,
         follows_oil_applicator=True, tracks_speed=False, follows_mother=True),
    dict(fault_kind='after_anneal', anneal_look='stuck_laps', anneal_place='in_lane',
         coil_tightness='hard_wound', under_drip=False, ironing_roll=True))


class Case(unittest.TestCase):
    def test_round_trip(self):
        for given in FULL:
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
        for obs in ({'spot_look': 'round'}, {'wipes_off': 'yes'}, {'fold_direction': True},
                    {'matt_look': 'dull'}, {'anneal_look': 1}, {'coil_tightness': 'hard'},
                    {'fault_kind': 'stains'}):
            with self.subTest(obs=obs):
                c = copy.deepcopy(base)
                c['observation'].update(obs)
                with self.assertRaises(ValueError):
                    bd.validate_case(c)


class SummaryAndReport(unittest.TestCase):
    CASES = (dict(FULL[0], changed_before=['work_rolls_changed']),) + FULL[1:]
    BEST = ('rolled_in', 'rolled_over', 'gloss_oil', 'wound_hard')

    def test_summary_schema_and_plain_words(self):
        schemas = ROOT / 'physicroll' / '_resources' / 'schemas'
        schema = json.loads((schemas / 'band-app-summary-v1.schema.json')
                            .read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 13)          # same shape: not raised
        for name in ('summary', 'run', 'runs'):
            text = (schemas / f'band-app-{name}-v1.schema.json').read_text(encoding='utf-8')
            for kind in KINDS:
                self.assertIn(f'"{kind}"', text, name)
        try:
            from jsonschema import Draft202012Validator
            v = Draft202012Validator(schema)
        except ImportError:
            v = None
        for given, best in zip(self.CASES, self.BEST):
            kind = given['fault_kind']
            with self.subTest(kind=kind):
                r = bd.diagnose(case_of(**given))
                s = bpl.plain_summary(r)
                self.assertEqual((s['schema_revision'], s['fault_kind'], s['fault_kind_words']),
                                 (13, kind, bf.KIND_WORDS[kind]))
                self.assertEqual(s['fault_view']['best_id'], best)
                self.assertEqual(s['trust']['level'], 'LOW')
                self.assertEqual([x['text'] for x in s['trust']['reasons']],
                                 [bf.trust_reason(kind)])
                self.assertEqual(r['limitations'], list(bf.LIMITATIONS_OF[kind]))
                self.assertEqual({x['id'] for x in s['fault_view']['rows']
                                  if x['computed_lines']},
                                 {'span_troughs'} if kind == 'wrinkle' else set())
                for t in screen_strings({k: x for k, x in s.items() if k != 'history_view'}):
                    self.assertIsNone(SOURCE_KEY.search(t), t)
                json.dumps(s, allow_nan=False)
                if v:
                    self.assertEqual([e.message[:200] for e in v.iter_errors(s)], [])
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
        by = {r['id']: r for r in self.see(fault_kind='after_anneal')[1]}
        self.assertEqual(by['under_drip']['wording'], 'Is it under a known drip?')

    def test_band_sheet_names_both_kinds_of_a_shared_question(self):
        _, see = self.see()
        ids = [r['id'] for r in see]
        for qid in NEW_IDS:
            self.assertEqual(ids.count(qid), 1, qid)
        for qid, kinds in (('under_drip', ('spots', 'after_anneal')),
                           ('follows_mother', ('spots', 'matt_side'))):
            only = next(r for r in see if r['id'] == qid)['only_if']
            for k in kinds:
                self.assertIn(bf.KIND_WORDS[k], only)

    def test_round_trip(self):
        for full in FULL:
            kind, given = full['fault_kind'], {k: v for k, v in full.items()
                                               if k != 'fault_kind'}
            sheet, see = self.see(fault_kind=kind)
            by = {r['id']: r for r in see}
            for k, v in full.items():
                by[k]['value'] = v
            for data in (bs.to_json(sheet), bs.to_xlsx(sheet)):
                got = bs.judge(bs.read(data), answers(), PRESETS[START], 'causes')
                acc = {x['id']: x['value'] for x in got['accepted']}
                self.assertEqual({k: acc.get(k) for k in given}, given)
                self.assertEqual(acc['fault_kind'], kind)
            self.assertIn(bf.KIND_WORDS[kind], bs.to_html(sheet).decode('utf-8'))

    def test_repeat_length_of_thickness(self):
        """The column "Mark spacing" is "Repeat length" for thickness, in the page's data, the
        sheet and its refusal; the stored key and the other kinds keep theirs."""
        d = bpl.QUESTION_BY_ID['pitch_observations'].to_dict()
        self.assertEqual(d['kind_words']['thickness']['fields'], {'pitch_m': 'Repeat length'})
        self.assertEqual([k for k, w in d['kind_words'].items() if 'fields' in w], ['thickness'])
        for kind, label in ((None, 'Mark spacing'), ('scratch', 'Mark spacing'),
                            ('thickness', 'Repeat length')):
            sheet, see = self.see(fault_kind=kind)
            row = next(r for r in see if r['id'] == 'pitch_observations')
            self.assertEqual({f['name']: f['label'] for f in row['fields']}['pitch_m'], label)
            row['values'] = [{'exit_speed_m_s': 5.0}]
            got = bs.judge(bs.read(bs.to_json(sheet)), answers(fault_kind=kind), PRESETS[START],
                           'causes')
            bad = next(x for x in got['look'] if x['id'] == 'pitch_observations')
            self.assertIn(f'{label}: empty', json.dumps(bad, ensure_ascii=False))


class Questions(unittest.TestCase):
    def test_questions_of_each_kind(self):
        see = [q.id for q in bpl.QUESTIONS if q.step == 'see']
        self.assertEqual(see[-24:-11], list(NEW_IDS))         # then issue 101's, "Before it started"
        self.assertEqual(see[-4:], list(bpl.HISTORY_IDS))
        for kind in KINDS:
            self.assertEqual(bpl.FAULT_KIND_ORDER[kind], QUESTIONS[kind])
            for qid in QUESTIONS[kind]:
                q = bpl.QUESTION_BY_ID[qid]
                self.assertIn(kind, bpl.fault_kinds_of(q))
                if 'bands' in bpl.fault_kinds_of(q):         # reused: the kind's own words
                    w = q.to_dict()['kind_words'][kind]
                    self.assertNotIn('band', (w['wording'] + w['help'] + w.get('help_more', '')).lower())
        for qid in NEW_IDS:
            q = bpl.QUESTION_BY_ID[qid]
            self.assertFalse(q.ask_first)
            self.assertEqual(q.unknown, 'null')
            self.assertLessEqual(len(q.help.split()), 30)
            self.assertIsNone(SOURCE_KEY.search(q.wording + ' ' + q.full_help))
            self.assertNotIn(qid, bpl.ADDON_BY_QUESTION)

    @staticmethod
    def _shown(kind, look):
        """The kind's questions shown with this answer to its look (None: not answered)."""
        return [q for q in QUESTIONS[kind] if look in dict(
            (k, vs) for k, _, vs in bpl.QUESTION_BY_ID[q].kind_show).get(kind, (look,))]

    def test_budget_six_before_a_look_is_chosen_nine_with_any_look(self):
        """Issue 101: three to six questions while the look is not answered. A look may bring its
        own (bright spots ask six of their own instead of three of the others), so a second count
        holds for every look: at most nine in total, the number bright spots reach."""
        for kind in KINDS:
            self.assertTrue(3 <= len(self._shown(kind, None)) <= 6, kind)
        n = {look: len(self._shown('spots', look)) for look, _ in bf.SPOT_LOOKS}
        self.assertLessEqual(max(n.values()), 9, n)
        self.assertEqual([k for k, v in n.items() if v > 6], ['bright_spots'])
        # no other kind of this module has questions that wait for a look
        self.assertEqual({k for q in bpl.QUESTIONS for k, _, _ in q.kind_show if k in KINDS},
                         {'spots'})

    def test_every_answer_a_rule_reads_is_asked(self):
        for kind in KINDS:
            keys = {bpl.QUESTION_BY_ID[q].key.split('.', 1)[1] for q in QUESTIONS[kind]}
            read = {c[0] for r in bf.rules_of(kind) for c in r.supports + r.contradicts}
            self.assertEqual(read, keys)

    def test_counts(self):
        """73 / 44 / 232 (66 in step 1 before issue 101, 53 before); nothing is asked first that was not."""
        self.assertEqual(sum(q.step == 'see' for q in bpl.QUESTIONS), 73)
        self.assertEqual(sum(q.ask_first for q in bpl.QUESTIONS), 29)
        self.assertEqual(len(bpl.SETUP_QUESTIONS), 23)         # 16 before rank 9

    def test_front_page(self):
        _, title, text = bpl.WAYS_IN[0][:3]
        self.assertEqual(title, 'Find causes of a fault on the strip or coil')
        self.assertEqual(text.count('. ') + text.endswith('.'), 1, 'one short sentence')
        # issue 99: the kinds are the card's buttons, drawn from the kind question
        labels = ' '.join(w for _, w in bpl.QUESTION_BY_ID['fault_kind'].choices).lower()
        for w in ('stains', 'wrinkles'):
            self.assertIn(w, labels)


class AppRun(ServerCase):
    def test_a_run_of_each_kind(self):
        for given, best in zip(SummaryAndReport.CASES, SummaryAndReport.BEST):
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
