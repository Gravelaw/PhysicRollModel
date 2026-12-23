"""Issue 95 (rank 2): "What kind of fault is it?" with holes and edge faults in "Find causes".

Step 1 "What do you see?" starts with one question, "What kind of fault is it?": bands,
stripes or repeating marks (nothing chosen counts as this: the band path, byte for byte as
before), holes (light shows through) or edge faults (cracks, burr, raised edge). A hole or edge
case asks its own few questions (some reused in the kind's words), is answered from published
rule rows held as data (``physicroll.band_faults``) and never runs the band screening.

Pinned here: the rule rows, their sources and read levels; the standings (an unanswered
question never counts against a cause); the band path unchanged when the kind is absent or
"bands" (the case, the validated case, one engine run, the summaries of the committed results);
case validation; the engine bypass; the summary (revision 10), the report, the data sheet and
its round trip; the counts of the cause-finding path (73 / 44 / 232, 66 in step 1
before the names and gaps of issue 101, 53
before the four kinds of rank 8, 43 before the three of rank 6, 35 before rank 2; 29
ask-first, 14 groups, 147 group questions); one run of each kind through the app. Software
verification of the interface; nothing here is a claim about the physics. The three kinds of rank
6 (the coil, thickness that varies, scratches) are in ``test_band_app_issue95_kinds2``,
the four of rank 8 in ``test_band_app_issue95_kinds3``.
"""
import copy
import itertools
import json
import math
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_history as bh
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from tests.test_band_app import EXAMPLES, ServerCase
from tests.test_band_app_issue95_history import causes_artifacts, screen_strings

ROOT = Path(__file__).resolve().parents[1]
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
FAST = 'example_bearing_order'
START = 'foil_mill'          # a typical mill: no observation of a worked example to reuse
SOURCE_KEY = re.compile(r'\b[A-Z]{1,4}\d*-[A-Z]{0,6}\d+[a-z]?\b|\bread as\b')
HOLE_IDS = ('roll_hole', 'inclusion', 'overload', 'matt_valley', 'scratch_print', 'gas_channel')
EDGE_IDS = ('ductility', 'edge_tension', 'trim_knife', 'burr_knife', 'raised_edge',
            'end_face_pattern', 'camber')                                  # issue 101: the last two
NEW_IDS = ('particle_at_hole', 'holes_larger', 'holes_both_sheets', 'edge_fault_type',
           'edge_sides', 'edge_trimmed', 'burr_same_face')
WORDINGS = {
    'fault_kind': 'What kind of fault is it?',
    'particle_at_hole': 'Under a magnifier, is there a particle or a dark rim at the hole?',
    'holes_larger': 'Are the holes larger than 0.2 mm?',
    'holes_both_sheets': 'Are the holes at the same place on both sheets?',
    'edge_fault_type': 'Which edge fault is it?',
    'edge_sides': 'On one edge or both?',
    'edge_trimmed': 'Was the edge trimmed since the last anneal?',
    'burr_same_face': 'Is the burr on the same face along the whole coil?'}
KIND_LABELS = ['Bands, stripes or repeating marks', 'Holes (light shows through)',
               'Edge faults (cracks, burr, raised edge)',
               'A badly wound coil (loose, stepped, towered, collapsed)',
               'Thickness that varies', 'Scratches or rub marks',
               'Spots, dirt or stains', 'Wrinkles or creases', 'Matt side of doubled foil',
               'After annealing (stain, sticking, poor wetting)',
               'Laps that stick before annealing']                         # issue 101


def answers(pid=START, **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = 'causes'
    a['values'].update(copy.deepcopy(values))
    return a


def case_of(pid=START, **values):
    return bpl.case_from_answers(answers(pid, **values), PRESETS[pid])


def ans(**kw):
    """A full answer dict of the rules, every answer unknown but those given."""
    out = {k: None for k in tuple(bf.KIND_QUESTIONS) + bf.REUSED + (bf.DOUBLED,)}
    out.update(kw)
    return out


class Rules(unittest.TestCase):
    def test_kinds_and_rows_are_data(self):
        self.assertEqual([lab for _, lab in bf.KINDS], KIND_LABELS)
        self.assertEqual(bf.KIND_IDS,
                         ('bands', 'holes', 'edge', 'coil', 'thickness', 'scratch', 'spots',
                          'wrinkle', 'matt_side', 'after_anneal', 'stuck_laps'))
        self.assertEqual(tuple(r.id for r in bf.rules_of('holes')), HOLE_IDS)
        self.assertEqual(tuple(r.id for r in bf.rules_of('edge')), EDGE_IDS)
        self.assertEqual(bf.rules_of('bands'), ())
        for r in bf.RULES:
            with self.subTest(rule=r.id):
                for k in ('name', 'check', 'mechanism'):
                    self.assertTrue(getattr(r, k).strip())
                self.assertLessEqual(len(r.mechanism.split()), 45, r.mechanism)
                self.assertFalse(set(r.supports) & set(r.contradicts))
                self.assertIn(r.computed, ('',) + bf.COMPUTED)
        self.assertEqual(bf.RULE_BY_ID['roll_hole'].computed, 'roll_pitch')
        self.assertEqual(bf.RULE_BY_ID['ductility'].computed, 'route_reduction')
        self.assertEqual([r.id for r in bf.HOLES + bf.EDGES if r.computed], ['roll_hole', 'ductility'])

    def test_sources_registered_levels_never_stronger(self):
        known = bprod.sources()
        for r in bf.RULES:
            for sid, lvl in r.sources:
                with self.subTest(rule=r.id, source=sid):
                    self.assertIn(sid, known)
                    reg = bf.READ_OF_STATUS[known[sid].read_status]
                    self.assertGreaterEqual(bf.READ_LEVELS.index(lvl),
                                            bf.READ_LEVELS.index(reg))
        ids = {s for r in bf.HOLES + bf.EDGES for s, _ in r.sources}
        self.assertEqual(ids, {'OD-GB4', 'OD-GB3', 'OD-GAG', 'OD-KD07', 'OD-AA', 'OD-NIE21',
                               'OD-MA06', 'TM-LB15', 'PQF-SHEN18', 'WE-LU07',
                               'DG-CAT92'})                                 # issue 101
        self.assertTrue(all(i.startswith(bprod.SOURCE_PREFIXES) for i in ids))
        doc = (ROOT / 'docs' / 'thin-gauge-products.md').read_text(encoding='utf-8')
        self.assertEqual(doc, bprod.render_reference_markdown())
        for sid in ids:
            self.assertIn(f'| {sid} |', doc)

    def test_notes_where_the_basis_is_narrow(self):
        self.assertIn('one study', bf.RULE_BY_ID['overload'].note.lower())
        self.assertIn('no crack threshold', bf.RULE_BY_ID['ductility'].note.lower())
        self.assertIn('laboratory', bf.RULE_BY_ID['burr_knife'].note.lower())
        for rid in ('trim_knife', 'burr_knife', 'raised_edge', 'inclusion'):
            self.assertRegex(bf.RULE_BY_ID[rid].note, r'our reading|read from|read here')


class Standings(unittest.TestCase):
    def test_nothing_answered_everything_open(self):
        for kind in ('holes', 'edge'):
            for r in bf.rules_of(kind):
                self.assertEqual(bf.standing(r, ans())[0], 'open', r.id)

    def test_unanswered_never_counts_against(self):
        """Over every combination of answers (each unknown or one of its values): forgetting
        one answer never makes a cause stand worse, and "does not fit" always names an
        answer given."""
        values = {k: [None] + [c for c, _ in ch] if typ == 'choice' else [None, True, False]
                  for k, (_, typ, ch) in bf.KIND_QUESTIONS.items()}
        values.update({k: [None, True, False] for k in bf.REUSED if k != 'pitch_observations'})
        values['pitch_observations'] = [None, bf.GIVEN]
        values[bf.DOUBLED] = [None, True, False]
        rank = {'fits': 0, 'open': 1, 'does_not_fit': 2}
        for kind in ('holes', 'edge'):
            rules = bf.rules_of(kind)
            keys = sorted({c[0] for r in rules for c in r.supports + r.contradicts})
            for combo in itertools.product(*(values[k] for k in keys)):
                a = ans(**dict(zip(keys, combo)))
                for r in rules:
                    st, pro, con = bf.standing(r, a)
                    self.assertEqual(st == 'does_not_fit', bool(con))
                    self.assertTrue(all(a[k] is not None for k, _ in pro + con))
                    for k in keys:
                        if a[k] is None or st != 'does_not_fit':
                            continue
                        less = dict(a, **{k: None})
                        self.assertLessEqual(rank[bf.standing(r, less)[0]], rank[st])

    def test_a_particle_points_to_an_inclusion(self):
        case = case_of(fault_kind='holes', particle_at_hole=True)
        v = bf.evaluate(case)
        by = {x['id']: x for x in v['rows']}
        self.assertEqual(by['inclusion']['standing'], 'fits')
        self.assertEqual(by['overload']['standing'], 'does_not_fit')
        self.assertEqual(by['matt_valley']['standing'], 'does_not_fit')
        self.assertEqual(by['roll_hole']['standing'], 'open')
        self.assertEqual(v['best_id'], 'inclusion')
        self.assertEqual(bf.headline(v),
                         'What you entered fits best with: Inclusion from the melt, filter aid '
                         'or dust.')
        self.assertEqual([x['standing'] for x in v['rows']],
                         sorted((x['standing'] for x in v['rows']), key=bf.STANDINGS.index))

    def test_a_tie_singles_out_nothing(self):
        v = bf.evaluate(case_of(fault_kind='edge', edge_fault_type='cracks'))
        fits = [x['id'] for x in v['rows'] if x['standing'] == 'fits']
        self.assertEqual(fits, ['ductility', 'edge_tension', 'trim_knife'])
        self.assertIsNone(v['best_id'])
        self.assertEqual(bf.headline(v), bf.NO_SINGLE)
        # the checks of the causes that fit or are open, never of those that do not fit
        self.assertEqual(bf.checks(v), [bf.RULE_BY_ID[i].check for i in fits])

    def test_burr_on_one_face(self):
        v = bf.evaluate(case_of(fault_kind='edge', edge_fault_type='burr', burr_same_face=True,
                                edge_sides='one'))
        self.assertEqual(v['best_id'], 'burr_knife')
        by = {x['id']: x for x in v['rows']}
        self.assertEqual(by['burr_knife']['speaks_for'],
                         ['burr', 'the burr is on the same face along the coil', 'on one edge'])
        self.assertEqual(by['ductility']['speaks_against'], ['burr'])


class Computed(unittest.TestCase):
    def test_hole_spacing_against_the_rolls(self):
        case = bd.validate_case(case_of(fault_kind='holes'))
        dw = 2 * case['pass']['work_roll_radius_m']
        db = case['kinematics']['backup_roll_diameter_m']
        mill = bd._mill(case, (), with_outside_rolls=True)
        for pitch, want in ((math.pi * dw, 'the work roll'), (math.pi * db, 'the backup roll')):
            c = copy.deepcopy(case)
            c['observation']['pitch_observations'] = [{'exit_speed_m_s': 5.0, 'pitch_m': pitch}]
            out = bf.roll_pitch(c, mill)
            with self.subTest(roll=want):
                self.assertIn(f'fits one turn of {want}', out['lines'][0])
                self.assertEqual(out['note'], bf.SLIP_NOTE)
        c = copy.deepcopy(case)
        c['observation']['pitch_observations'] = [{'exit_speed_m_s': 5.0, 'pitch_m': 0.0123}]
        self.assertIn("fits no roll's circumference", bf.roll_pitch(c, mill)['lines'][0])
        self.assertIsNone(bf.roll_pitch(case, mill))            # no spacing: nothing computed
        self.assertIsNone(bf.roll_pitch(c, None))

    def test_reduction_since_the_first_pass_is_a_fact(self):
        p = PRESETS['example_battery_foil']
        case = bd.validate_case(bpl.case_from_answers(
            dict(answers('example_battery_foil'), way_in='causes'), p))
        out = bf.route_reduction(case)
        h0, h1 = case['schedule'][0]['entry_thickness_m'], case['pass']['exit_thickness_m']
        self.assertAlmostEqual(out['reduction'], 1 - h1 / h0)
        self.assertIn('thinner', out['lines'][0])
        self.assertIn('No crack threshold', out['note'])
        self.assertIsNone(bf.route_reduction(dict(case, schedule=[])))


class BandPathUnchanged(unittest.TestCase):
    def test_absent_and_bands_write_the_case_of_before(self):
        for pid, p in PRESETS.items():
            with self.subTest(start=pid):
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = p.get('way_in') or 'causes'
                self.assertIsNone(a['values']['fault_kind'])
                c0 = bpl.case_from_answers(a, p)
                self.assertEqual([k for k in bf.OBS_KEYS if k in c0['observation']], [])
                if a['way_in'] == 'causes':
                    a2 = copy.deepcopy(a)
                    a2['values']['fault_kind'] = 'bands'
                    self.assertEqual(bpl.case_from_answers(a2, p), c0)

    def test_validation_drops_bands(self):
        base = bd.validate_case(case_of(FAST))
        for kind in (None, 'bands'):
            c = case_of(FAST)
            c['observation']['fault_kind'] = kind
            self.assertEqual(bd.validate_case(c), base)

    def test_committed_results_have_no_kind(self):
        results = causes_artifacts()
        self.assertEqual(len(results), 11)
        for name, r in results.items():
            with self.subTest(example=name):
                self.assertNotIn('fault_kind', r)
                self.assertEqual(bf.kind_of(r['inputs']), 'bands')
                s = bpl.plain_summary(r)
                self.assertNotIn('fault_kind', s)
                self.assertIn('causes', s)

    def test_the_engine_is_the_same_with_bands(self):
        """One worked example through the engine without the kind and with "bands" written
        into the case (about 17 s each)."""
        c0 = case_of(FAST)
        c1 = copy.deepcopy(c0)
        c1['observation']['fault_kind'] = 'bands'
        self.assertEqual(bd.result_json(bd.diagnose(c1)), bd.result_json(bd.diagnose(c0)))


class Case(unittest.TestCase):
    def test_round_trip(self):
        given = dict(fault_kind='edge', edge_fault_type='burr', edge_sides='both',
                     edge_trimmed=False, burr_same_face=True, only_after_release=True)
        case = case_of(**given)
        ob = case['observation']
        self.assertEqual({k: ob.get(k) for k in bf.OBS_KEYS},
                         {'fault_kind': 'edge', 'particle_at_hole': None,
                          'holes_larger_than_0_2_mm': None, 'holes_same_place_both_sheets': None,
                          'edge_fault_type': 'burr', 'edge_fault_sides': 'both',
                          'edge_trimmed_since_anneal': False, 'burr_same_face_whole_coil': True,
                          # the questions of rank 6: not asked for this kind, not written
                          'coil_look': None, 'coil_fault_when': None,
                          'followed_stop_or_break': None, 'damage_near_core': None,
                          'thickness_pattern': None, 'repeat_changes_through_coil': None,
                          'in_entry_gauge_trace': None, 'scratch_look': None,
                          'mirror_image_facing_lap': None, 'ladder_inside_scratch': None,
                          # nor those of rank 8
                          'spot_look': None, 'wipes_off': None, 'under_drip_point': None,
                          'follows_mother_coil': None, 'fold_direction': None,
                          'fold_ironed_bright': None, 'only_after_annealing': None,
                          'matt_look': None, 'matt_same_place_both_sheets': None,
                          'follows_doubling_oil_applicator': None, 'anneal_look': None,
                          'anneal_place': None, 'coil_tightness': None,
                          # nor those of issue 101
                          'line_felt': None, 'line_edge_fixed': None, 'spot_is_dent': None,
                          'worse_with_warm_oil': None, 'stuck_what': None, 'stuck_where': None,
                          'parts_cleanly_when_slow': None})
        for k in ('particle_at_hole', 'holes_larger_than_0_2_mm'):
            self.assertNotIn(k, ob)                      # unanswered: not written
        v = bd.validate_case(case)
        self.assertEqual(v['observation']['fault_kind'], 'edge')
        back = bpl.answers_from_case(case)
        for k, val in given.items():
            self.assertEqual(back['values'][k], val, k)
        self.assertEqual(bpl.case_from_answers(dict(back, way_in='causes'), PRESETS[START]),
                         case)
        built = band_app.RunStore.build_case(answers(**given), PRESETS[START])[0]
        self.assertEqual(built['observation']['edge_fault_type'], 'burr')

    def test_refusals(self):
        base = bd.validate_case(case_of())
        for obs in ({'fault_kind': 'scratches'}, {'fault_kind': 3},
                    {'particle_at_hole': 'yes'}, {'edge_fault_type': 'notch'},
                    {'edge_fault_sides': 'left'}, {'burr_same_face_whole_coil': 1}):
            with self.subTest(obs=obs):
                c = copy.deepcopy(base)
                c['observation'].update(obs)
                with self.assertRaises(ValueError):
                    bd.validate_case(c)
        v1 = json.loads((ROOT / 'scenarios' / 'band_diagnosis_bearing_order.json').read_text())
        if v1['case_schema'] != bd.CASE_SCHEMA_V2:
            v1['observation']['fault_kind'] = 'holes'
            with self.assertRaises(ValueError):
                bd.validate_case(v1)


class Engine(unittest.TestCase):
    def test_no_band_scoring_for_another_kind(self):
        r = bd.diagnose(case_of(fault_kind='holes', particle_at_hole=False, holes_larger=False))
        self.assertEqual(r['fault_kind'], 'holes')
        self.assertEqual(r['hypotheses'], [])
        self.assertEqual(r['leading_hypotheses'], [])
        for k in ('signatures', 'bite', 'chatter', 'family_summary', 'width'):
            self.assertNotIn(k, r)
        self.assertIn(bf.FLAG, r['flags'])
        self.assertEqual(r['status'], bd.STATUS)
        self.assertEqual(r['recommended_next_measurements'], bf.checks(r['fault_view']))
        json.loads(bd.result_json(r))
        # the set-up path never reads the kind
        self.assertEqual(bf.kind_of({'observation': {}}), 'bands')


class Summary(unittest.TestCase):
    def summary(self, **kw):
        return bpl.plain_summary(bd.diagnose(case_of(**kw)))

    def test_holes(self):
        s = self.summary(fault_kind='holes', particle_at_hole=True, holes_larger=False,
                         changed_before=['oil_filter_changed'])
        self.assertEqual(s['schema_revision'], 13)
        self.assertEqual(s['fault_kind'], 'holes')
        self.assertEqual(s['fault_kind_words'], 'Holes (light shows through)')
        self.assertEqual(s['headline']['text'],
                         'What you entered fits best with: Inclusion from the melt, filter aid '
                         'or dust.')
        self.assertEqual(s['trust']['level'], 'LOW')
        self.assertEqual([r['text'] for r in s['trust']['reasons']],
                         ['Published rules, no model; nothing compared with plant data.'])
        self.assertIn('not a model and not a finding', s['fault_view']['statement'])
        rows = s['fault_view']['rows']
        self.assertEqual(rows[0]['id'], 'inclusion')
        self.assertEqual(rows[0]['sources_line'], 'From 2 published sources, named in the report')
        for k in ('causes', 'strip_view', 'along_view', 'addon_cards', 'family'):
            self.assertNotIn(k, s)
        checks = s['next_checks']
        self.assertTrue(checks[0]['from_faults'])
        self.assertEqual(checks[0]['text'], bf.RULE_BY_ID['inclusion'].check)
        self.assertIn(bh.RULE_BY_ID['oil_filter_changed'].check,
                      [c['text'] for c in checks if c.get('from_history')])
        self.assertEqual(s['history_view']['rows'][0]['id'], 'oil_filter_changed')
        # no source ids on the screen (the report names them)
        for t in screen_strings({k: v for k, v in s.items() if k != 'history_view'}):
            self.assertIsNone(SOURCE_KEY.search(t), t)
        json.dumps(s, allow_nan=False)

    def test_edge_and_its_schema(self):
        s = self.summary(fault_kind='edge')
        self.assertEqual(s['headline']['text'], bf.NO_SINGLE)
        self.assertEqual({r['standing'] for r in s['fault_view']['rows']}, {'open'})
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 13)
        self.assertIn('Revision 10 (issue 95, rank 2)', schema['description'])
        for k in ('fault_kind', 'fault_kind_words', 'fault_view'):
            self.assertIn(k, schema['properties'])
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        v = Draft202012Validator(schema)
        self.assertEqual([e.message[:200] for e in v.iter_errors(s)], [])
        band = bpl.plain_summary(causes_artifacts()['battery-foil-demo'])
        self.assertEqual([e.message[:200] for e in v.iter_errors(band)], [])


class Report(unittest.TestCase):
    def test_report_names_sources_and_mechanisms(self):
        r = bd.diagnose(case_of(fault_kind='holes', particle_at_hole=True))
        h = brep.render_band_report(r)
        self.assertIn('<h1>Holes (light shows through): causes from published rules</h1>', h)
        for x in ('OD-KD07 EX', 'TM-LB15 EX', 'OD-GB4 FT', 'PQF-SHEN18 AB',
                  bf.RULE_BY_ID['inclusion'].mechanism, bf.TRUST_REASON,
                  'not run for this kind of fault'):
            self.assertIn(x, h.replace('&quot;', '"'))
        self.assertIn('Keles, Dündar (2007)', h)
        self.assertEqual(h, brep.render_band_report(r))            # deterministic
        e = brep.render_band_report(bd.diagnose(case_of(fault_kind='edge')))
        for x in ('WE-LU07 EX', 'OD-MA06 AB', 'OD-AA FT'):
            self.assertIn(x, e)
        for lim in bf.LIMITATIONS:
            self.assertIn(lim.replace('"', '&quot;'), e)


class Sheet(unittest.TestCase):
    def rows(self, **values):
        return bs.make('causes', PRESETS[START], None, [], answers(**values), tool_version='t',
                       made='2026-12-22')

    def test_band_sheet_lists_the_kinds_last(self):
        sheet = self.rows()
        see = [r for r in sheet['rows'] if r['sheet'] == 'What do you see']
        self.assertEqual(len(see), 73)
        self.assertEqual(see[0]['id'], 'fault_kind')
        self.assertEqual(see[0]['choices'], KIND_LABELS)
        self.assertEqual(see[1]['id'], 'orientation')
        self.assertEqual([r['group'] for r in see[-37:]],
                         ['Holes'] * 3 + ['Edge faults'] * 4 + ['A badly wound coil'] * 4
                         + ['Thickness that varies'] * 3 + ['Scratches or rub marks'] * 5
                         + ['Spots, dirt or stains'] * 6 + ['Wrinkles or creases'] * 3
                         + ['Matt side of doubled foil'] * 3 + ['After annealing'] * 3
                         # issue 101 (with two of the scratches and two of the spots)
                         + ['Laps that stick before annealing'] * 3)
        for r in see[-37:]:
            self.assertIn('only if "What kind of fault is it?" is', r['only_if'])
        pitch = next(r for r in see if r['id'] == 'pitch_observations')
        self.assertEqual(pitch['wording'], bpl.QUESTION_BY_ID['pitch_observations'].wording)

    def test_hole_sheet_and_round_trip(self):
        sheet = self.rows(fault_kind='holes')
        see = [r for r in sheet['rows'] if r['sheet'] == 'What do you see']
        self.assertEqual([r['id'] for r in see],
                         ['fault_kind', 'pitch_observations', 'gone_after_wr_change',
                          'particle_at_hole', 'holes_larger', 'worse_at_thinner_gauge',
                          'holes_both_sheets'] + list(bpl.HISTORY_IDS))
        by = {r['id']: r for r in see}
        self.assertEqual(by['gone_after_wr_change']['wording'],
                         'Did the holes disappear after a work-roll change?')
        self.assertIn('the thinnest pass rolled doubled', by['holes_both_sheets']['only_if'])
        self.assertNotIn('only if "What kind', by['particle_at_hole']['only_if'])
        by['fault_kind']['value'] = 'holes'
        by['particle_at_hole']['value'] = True
        by['holes_larger']['value'] = False
        for data in (bs.to_json(sheet), bs.to_xlsx(sheet)):
            got = bs.judge(bs.read(data), answers(), PRESETS[START], 'causes')
            acc = {x['id']: x for x in got['accepted']}
            self.assertEqual(acc['fault_kind']['value'], 'holes')
            self.assertIs(acc['particle_at_hole']['value'], True)
            self.assertIs(acc['holes_larger']['value'], False)
        self.assertIn('Holes (light shows through)', bs.to_html(sheet).decode('utf-8'))

    def test_edge_sheet_words(self):
        see = [r for r in self.rows(fault_kind='edge')['rows']
               if r['sheet'] == 'What do you see']
        self.assertEqual([r['id'] for r in see],
                         ['fault_kind'] + list(NEW_IDS[3:]) + ['only_after_release']
                         + list(bpl.HISTORY_IDS))
        self.assertEqual(see[5]['wording'], 'Is the edge fault seen only on the coil, at the '
                                            'slitter or on the table, not in the mill?')
        self.assertEqual(bs.parse_value(bpl.QUESTION_BY_ID['edge_fault_type'], 'Burr'), 'burr')


class Questions(unittest.TestCase):
    def test_the_new_questions(self):
        see = [q.id for q in bpl.QUESTIONS if q.step == 'see']
        self.assertEqual(see[0], 'fault_kind')
        self.assertEqual(see[1], 'orientation')
        self.assertEqual(see[-41:-34], list(NEW_IDS))
        self.assertEqual(see[-4:], list(bpl.HISTORY_IDS))
        for qid, w in WORDINGS.items():
            q = bpl.QUESTION_BY_ID[qid]
            with self.subTest(q=qid):
                self.assertEqual(q.wording, w)
                self.assertEqual(q.step, 'see')
                self.assertFalse(q.ask_first)
                self.assertEqual(q.unknown, 'null')
                self.assertIsNone(SOURCE_KEY.search(q.wording + ' ' + q.full_help))
                self.assertLessEqual(len(q.help.split()), 30)
        self.assertEqual(bpl.QUESTION_BY_ID['fault_kind'].choices, bf.KINDS)
        d = bpl.QUESTION_BY_ID['fault_kind'].to_dict()
        self.assertEqual(d['fault_kinds'], list(bf.KIND_IDS))
        self.assertEqual(bpl.QUESTION_BY_ID['holes_both_sheets'].show_if, ('doubled', (True,)))
        self.assertEqual(bpl.QUESTION_BY_ID['burr_same_face'].show_if,
                         ('edge_fault_type', ('burr',)))

    def test_kinds_of_each_question(self):
        kinds = {q.id: bpl.fault_kinds_of(q) for q in bpl.QUESTIONS if q.step == 'see'}
        for qid in bpl.HISTORY_IDS + ('fault_kind',):
            self.assertEqual(kinds[qid], bf.KIND_IDS)
        self.assertEqual({q for q, k in kinds.items() if 'holes' in k} - set(bpl.HISTORY_IDS),
                         {'fault_kind', 'pitch_observations', 'gone_after_wr_change',
                          'worse_at_thinner_gauge', 'particle_at_hole', 'holes_larger',
                          'holes_both_sheets'})
        self.assertEqual({q for q, k in kinds.items() if 'edge' in k} - set(bpl.HISTORY_IDS),
                         {'fault_kind', 'only_after_release', 'edge_fault_type', 'edge_sides',
                          'edge_trimmed', 'burr_same_face'})
        # every question of a kind in the kind's order (the research note's)
        for k, ids in bpl.FAULT_KIND_ORDER.items():
            self.assertEqual(set(ids), {q for q, ks in kinds.items() if k in ks
                                        and ks != bf.KIND_IDS})
        # one stored answer, the kind's words
        q = bpl.QUESTION_BY_ID['pitch_observations']
        self.assertEqual(q.to_dict()['kind_words']['holes']['wording'],
                         'If the holes repeat, at what speed was the strip rolled, and how far '
                         'apart are they along it?')      # issue 100: the columns' order
        self.assertEqual(q.key, 'observation.pitch_observations')

    def test_counts_old_and_new(self):
        """73 / 44 / 232 (66 in step 1 before issue 101, 53 before rank 8, 43 before rank 6, 35 before rank 2), 29 ask-first, 14 groups, 147 group questions,
        two ways in; the eleven worked examples unchanged."""
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, {'see': 73, 'rolling': 44, 'mill': 232})
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)
        self.assertEqual(len(bpl.WAYS_IN), 2)
        self.assertEqual(len(causes_artifacts()), 11)
        for qid in ('fault_kind',) + NEW_IDS:
            self.assertNotIn(qid, bpl.ADDON_BY_QUESTION)
            self.assertNotIn(qid, bpl.ask_first_ids())


class Page(unittest.TestCase):
    def test_page_parts(self):
        js = assets.APP_JS
        self.assertIn("var SUMMARY_READS = {'physicroll.band_plain.v1': 13};", js)
        for x in ('function kindLine()', 'function stepSeeKind(k)', 'function faultKind()',
                  'function renderFaultResult(st)', "if (sum.fault_kind) { renderFaultResult(st)"):
            self.assertIn(x, js)
        self.assertIn('.faultrows', assets.APP_CSS)
        src = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'app-page-sources'
        built = ''.join((src / n).read_text(encoding='utf-8')
                        for n in sorted(x.name for x in src.glob('0*.js')))
        self.assertEqual(built, js)


class AppRun(ServerCase):
    def test_a_run_of_each_kind(self):
        for kind, values, best in (
                ('holes', {'particle_at_hole': True, 'holes_larger': False}, 'inclusion'),
                ('edge', {'edge_fault_type': 'burr', 'burr_same_face': True}, 'burr_knife')):
            with self.subTest(kind=kind):
                a = answers(fault_kind=kind, **values)
                st, out = self.client.json('POST', '/api/runs', {
                    'preset': START, 'profile': 'quick', 'answers': a})
                self.assertEqual(st, 202, out)
                done, _ = self.wait(out['id'])
                self.assertEqual(done['run']['status'], 'done', done['run'].get('error'))
                self.assertEqual(done['run']['fault_kind'], kind)
                self.assertEqual([x['id'] for x in done['run']['leaders']], [best])
                self.assertEqual(done['run']['trust'], 'LOW')
                s = done['summary']
                self.assertEqual(s['fault_kind'], kind)
                self.assertEqual(s['fault_view']['best_id'], best)
                resp, html = self.client.request('GET', f'/api/runs/{out["id"]}/report.html')
                self.assertEqual(resp.status, 200)
                self.assertIn(b'causes from published rules', html)
                # "Change the answers": a run made from it keeps no band comparison
                st, again = self.client.json('POST', f'/api/runs/{out["id"]}/rerun',
                                             {'profile': 'quick'})
                self.assertEqual(st, 202, again)
                done2, _ = self.wait(again['id'])
                self.assertIsNone(done2['summary'].get('compared_with_base'))
        st, listing = self.client.json('GET', '/api/runs')
        self.assertEqual(sorted(r.get('fault_kind') for r in listing['runs']),
                         ['edge', 'edge', 'holes', 'holes'])


if __name__ == '__main__':
    unittest.main()
