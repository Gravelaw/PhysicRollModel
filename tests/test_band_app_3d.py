"""Issue 97: the 3D view of the band app.

The places of the schematic mill are data (``band_plain.MILL_PLACES``): every question group of
step 3 "Your mill" (an add-on group, a fold of the set-up path, a recipe fold) and every question
of step 3 outside a group belongs to exactly one place or to "not on the mill"; every cause id of
``band_plain.CAUSES`` points at a place; the tables reach the page in ``/api/meta``. The kinds of
part have a colour each (``band_plain.MILL_PART_KINDS``: a name for the legend and a CSS token
with a light and a dark value), none of them near the orange of the selected part. The 3D
library is three.js, vendored as ECharts is: one file built by ``packaging/three/build.py`` from
the npm package three@0.183.2, its checksum pinned here, its MIT licence beside it, in the wheel
check and the third-party notices, served from ``/vendor/three.min.js``. The page ships the
toggle "3D view" (a switch, not a button: the top bar's buttons are unchanged) and loads the
library only when the toggle is on; with the toggle off it draws nothing of the view.
The drawing itself is checked in tests_browser/test_3d_view.py. Software verification of the
interface only; the model is a schematic, never a computation.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bdiag
from physicroll import band_faults as bfault
from physicroll import band_plain as bpl
from physicroll import band_report as breport
from physicroll import band_signatures as bsig
from physicroll import band_width as bw
from physicroll import reject_register
from physicroll import run_stage
from physicroll.foil_bite import large_slip
from tests.test_band_app import Client, ServerCase, fake_engine
from tests.test_band_app_issue101 import case_of

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'physicroll' / '_resources' / 'vendor'
THREE_VERSION = '0.183.2'
THREE_SHA256 = '3a7ba10cbc3f4eccc4db8004e4bc9ef18b7efdbbb753e4c4db7bf56d04eca107'
THREE_INTEGRITY = ('sha512-di3BsL2FEQ1PA7Hcvn4fyJOlxRRgFYBpMTcyOgkwJIaDOdJMebEFPA+t98EvjuljDx4hN'
                   'ulAGwF6KIjtwI5jgQ==')
SOURCES = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'app-page-sources'


class PlaceMappingTest(unittest.TestCase):
    """Every question group of step 3 maps to exactly one place or to "not on the mill"."""

    def setUp(self):
        self.valid = set(bpl.MILL_PLACE_IDS) | {bpl.MILL_PLACE_OFF}

    def test_places(self):
        ids = [p[0] for p in bpl.MILL_PLACES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn(bpl.MILL_PLACE_OFF, ids)
        for pid, label, help_ in bpl.MILL_PLACES:
            self.assertRegex(pid, r'^[a-z][a-z_]*$')
            self.assertTrue(label.strip() and help_.strip(), pid)
            self.assertLessEqual(len(help_), 120, pid)          # one short plain line
        # the parts drawn, each a place
        for pid in ('unwind', 'entry_rolls', 'work_rolls', 'backup_rolls', 'stand', 'gap',
                    'sprays', 'oil', 'gauge', 'shapemeter', 'exit_rolls', 'ironing', 'rewind',
                    'drive', 'strip'):
            self.assertIn(pid, ids)

    def test_every_group_maps_to_one_place(self):
        groups = bpl.mill_groups_of_step3()
        self.assertEqual(set(bpl.MILL_GROUP_PLACES), set(groups))
        for gid, place in bpl.MILL_GROUP_PLACES.items():
            self.assertIn(place, self.valid, gid)
        # every add-on group of a question of step 3 is one of them
        for q in bpl.QUESTIONS:
            if q.step == 'mill' and q.id in bpl.ADDON_BY_QUESTION:
                self.assertIn(bpl.ADDON_BY_QUESTION[q.id], groups, q.id)
        # and the examples the issue names
        self.assertEqual(bpl.MILL_GROUP_PLACES['oil_data'], 'oil')
        self.assertEqual(bpl.MILL_GROUP_PLACES['flatness_roll'], 'shapemeter')
        self.assertEqual(bpl.MILL_GROUP_PLACES['model_choices'], bpl.MILL_PLACE_OFF)

    def test_every_ungrouped_question_maps_to_one_place(self):
        ungrouped = bpl.mill_ungrouped_questions()
        self.assertTrue(ungrouped)
        self.assertEqual(set(bpl.MILL_QUESTION_PLACES), set(ungrouped))
        for qid, place in bpl.MILL_QUESTION_PLACES.items():
            self.assertIn(place, self.valid, qid)
            self.assertEqual(bpl.QUESTION_BY_ID[qid].step, 'mill', qid)
        # every key ("ask first") question of step 3 is on the mill, not "not on the mill"
        for q in bpl.QUESTIONS:
            if q.step == 'mill' and q.ask_first and q.id in bpl.MILL_QUESTION_PLACES:
                self.assertIn(bpl.MILL_QUESTION_PLACES[q.id], bpl.MILL_PLACE_IDS, q.id)
        self.assertEqual(bpl.MILL_QUESTION_PLACES['wr_diameter'], 'work_rolls')
        self.assertEqual(bpl.MILL_QUESTION_PLACES['nozzle_pitch'], 'sprays')

    def test_every_place_leads_somewhere(self):
        used = set(bpl.MILL_GROUP_PLACES.values()) | set(bpl.MILL_QUESTION_PLACES.values())
        used |= set(bpl.MILL_PLACE_ALSO)
        self.assertEqual(set(bpl.MILL_PLACE_IDS) - used, set())
        for place, gids in bpl.MILL_PLACE_ALSO.items():
            self.assertIn(place, bpl.MILL_PLACE_IDS)
            for gid in gids:
                self.assertIn(gid, bpl.MILL_GROUP_PLACES)
                self.assertNotEqual(bpl.MILL_GROUP_PLACES[gid], place)    # "also", never twice

    def test_cause_mapping_covers_every_cause(self):
        self.assertEqual(set(bpl.MILL_CAUSE_PLACES), set(bpl.CAUSES))
        for cid, place in bpl.MILL_CAUSE_PLACES.items():
            self.assertIn(place, bpl.MILL_PLACE_IDS, cid)
        self.assertLessEqual(set(bpl.MILL_CAUSE_NOZZLES), set(bpl.CAUSES))
        for cid, place in (('nozzle_thermal_stripe', 'sprays'), ('work_roll_borne_marks',
                           'work_rolls'), ('order_locked_drive_or_bearing_excitation', 'drive'),
                           ('coil_or_mandrel_locked_marks', 'rewind'),
                           ('incoming_ridge_coil_buildup', 'unwind'),
                           ('third_octave_self_excited_chatter', 'stand')):
            self.assertEqual(bpl.MILL_CAUSE_PLACES[cid], place)

    def test_every_question_of_steps_1_and_2_has_its_places(self):
        # package 4: a question added to step 1 or 2 must get a place, or "not on the mill"
        asked = {q.id for q in bpl.QUESTIONS if q.step != 'mill'}
        self.assertEqual({q.step for q in bpl.QUESTIONS if q.step != 'mill'}, {'see', 'rolling'})
        self.assertEqual(set(bpl.MILL_STEP_QUESTION_PLACES), asked)
        for qid, places in bpl.MILL_STEP_QUESTION_PLACES.items():
            self.assertIsInstance(places, tuple, qid)
            self.assertTrue(places, qid)
            self.assertEqual(len(set(places)), len(places), qid)
            if places != (bpl.MILL_PLACE_OFF,):
                self.assertLessEqual(set(places), set(bpl.MILL_PLACE_IDS), qid)
        for qid, places in (('after_narrower_coil', {'unwind', 'strip', 'rewind'}),
                            ('gone_after_wr_change', {'work_rolls'}),
                            ('only_after_release', {'rewind'}), ('entry_tension', {'unwind'})):
            self.assertEqual(set(bpl.MILL_STEP_QUESTION_PLACES[qid]), places)

    def test_every_cause_of_every_fault_kind_has_a_place(self):
        # driven by the rules, so that a kind or a cause added later fails here until it is placed
        self.assertEqual(set(bpl.MILL_FAULT_CAUSE_PLACES), {r.id for r in bfault.RULES})
        for cid, place in bpl.MILL_FAULT_CAUSE_PLACES.items():
            self.assertIn(place, self.valid, cid)
        kinds = {k for k, _ in bfault.KINDS if k != 'bands'}
        self.assertEqual(set(bpl.MILL_FAULT_KINDS), kinds)
        for kind, (draw, legend, edges) in bpl.MILL_FAULT_KINDS.items():
            self.assertIn(draw, bpl.MILL_FAULT_DRAWINGS, kind)
            self.assertTrue(legend.strip() or draw == 'none', kind)
            self.assertEqual(draw == 'edges', edges is not None, kind)
            if edges:
                self.assertIn(edges, bpl.QUESTION_BY_ID)
        # the drawing a further answer changes, and the words for it
        self.assertLessEqual(set(bpl.MILL_FAULT_SHAPES), kinds)
        for kind, (qid, shapes) in bpl.MILL_FAULT_SHAPES.items():
            q = bpl.QUESTION_BY_ID[qid]
            self.assertLessEqual(set(shapes), {c[0] for c in q.choices}, kind)
            self.assertLessEqual(set(shapes.values()), set(bpl.MILL_FAULT_SHAPE_IDS), kind)
        self.assertEqual({s for _, x in bpl.MILL_FAULT_SHAPES.values() for s in x.values()},
                         set(bpl.MILL_FAULT_SHAPE_IDS))
        # an answer that is drawn another way altogether: its own words, or the reason for nothing
        self.assertLessEqual(set(bpl.MILL_FAULT_ANSWERS), kinds)
        for kind, (qid, ways) in bpl.MILL_FAULT_ANSWERS.items():
            self.assertLessEqual(set(ways), {c[0] for c in bpl.QUESTION_BY_ID[qid].choices}, kind)
            shaped = bpl.MILL_FAULT_SHAPES.get(kind, ('', {}))
            self.assertFalse(shaped[0] == qid and set(ways) & set(shaped[1]), kind)
            for v, (draw, legend, note) in ways.items():
                self.assertIn(draw, bpl.MILL_FAULT_DRAWINGS, v)
                self.assertNotIn(draw, ('holes', 'edges'), v)          # those have words of their own
                self.assertEqual(bool(legend), draw != 'none', v)
                self.assertEqual(note.startswith('Nothing is drawn'), draw == 'none', v)
                self.assertLessEqual(len(note), 80, v)
                self.assertEqual([w for w in bpl.FORBIDDEN if w in note.lower()], [], v)
            self.assertEqual(bpl.mill_places()['fault_kinds'][kind]['answers'][0], qid)
        self.assertEqual(set(bpl.MILL_FAULT_NOTES), kinds - {'holes', 'edge'})
        for kind, note in bpl.MILL_FAULT_NOTES.items():
            self.assertEqual(note.startswith('Nothing is drawn'),
                             bpl.MILL_FAULT_KINDS[kind][0] == 'none', kind)
            self.assertLessEqual(len(note), 80, kind)
            self.assertEqual([w for w in bpl.FORBIDDEN if w in note.lower()], [], kind)
        # the page is driven by those tables: it names no kind and no cause of its own
        part = (SOURCES / '06n_mill3d_steps.js').read_text(encoding='utf-8')
        for name in kinds - {'holes'} | {r.id for r in bfault.RULES}:
            self.assertNotIn(f"'{name}'", part)

    def test_the_causes_of_issue_101(self):
        # laps that stick: in the coil being wound, at the sprays or in the oil; a pack that stays
        # shut is parted elsewhere. Made at the slitter, on the road or in the furnace: not on the mill
        want = {'heavy_oil': 'oil', 'oil_starved': 'sprays', 'lap_slip_damage': 'rewind',
                'wound_too_tight': 'rewind', 'pack_no_oil': bpl.MILL_PLACE_OFF,
                'edge_lock': 'rewind', 'cooled_on_core': 'rewind'}
        self.assertEqual(set(want), {r.id for r in bfault.rules_of('stuck_laps')})
        want.update({k: bpl.MILL_PLACE_OFF for k in ('end_face_pattern', 'transit_fretting',
                                                     'oil_blister')})
        want.update(roll_scratch='work_rolls', backup_roll_line='backup_rolls',
                    crosswise_streak='gap', bright_film_break='gap', bright_lap_contact='rewind')
        for cid, place in want.items():
            self.assertEqual(bpl.MILL_FAULT_CAUSE_PLACES[cid], place, cid)

    def test_every_target_question_has_a_place_in_step_2(self):
        # "What the product must meet" (with the stock, the coating and the anneal) is asked in step 2
        asked = {q.id for q in bpl.QUESTIONS
                 if bpl.ADDON_BY_QUESTION.get(q.id) == 'product_targets'}
        self.assertEqual(set(bpl.MILL_TARGET_QUESTION_PLACES), asked)
        for qid, place in bpl.MILL_TARGET_QUESTION_PLACES.items():
            self.assertIn(place, self.valid, qid)
        for qid, place in (('stock_flatness', 'unwind'), ('oil_end_point', 'oil'),
                           ('anneal_time', bpl.MILL_PLACE_OFF)):
            self.assertEqual(bpl.MILL_TARGET_QUESTION_PLACES[qid], place)
        self.assertEqual(bpl.mill_places()['target_questions'], bpl.MILL_TARGET_QUESTION_PLACES)

    def test_no_earlier_name_in_the_3d_texts(self):
        texts = [json.dumps(bpl.mill_places())]
        texts += [p.read_text(encoding='utf-8') for p in sorted(SOURCES.glob('06*mill3d*.js'))]
        self.assertEqual(len(texts), 7)
        for t in texts:
            self.assertNotRegex(t, r'(?i)band.screening')

    def test_served_with_the_questions(self):
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {}
        meta = band_app.page_meta(store)
        mp = meta['mill_places']
        self.assertEqual(json.loads(json.dumps(mp)), mp)
        self.assertEqual([p['id'] for p in mp['places']], list(bpl.MILL_PLACE_IDS))
        self.assertEqual(mp['off']['id'], bpl.MILL_PLACE_OFF)
        self.assertEqual(mp['groups'], bpl.MILL_GROUP_PLACES)
        self.assertEqual(mp['questions'], bpl.MILL_QUESTION_PLACES)
        self.assertEqual(mp['causes'], bpl.MILL_CAUSE_PLACES)
        self.assertEqual(mp['step_questions'],
                         {k: list(v) for k, v in bpl.MILL_STEP_QUESTION_PLACES.items()})
        self.assertEqual(mp['fault_causes'], bpl.MILL_FAULT_CAUSE_PLACES)
        self.assertEqual(set(mp['fault_kinds']), set(bpl.MILL_FAULT_KINDS))
        self.assertIn('nothing is computed', mp['words']['entered'])
        for k in ('toggle', 'unavailable', 'honest', 'motion'):
            self.assertTrue(mp['words'][k].strip(), k)
        self.assertEqual(mp['words']['unavailable'], '3D is not available on this computer.')
        self.assertIn('not a simulation of your mill', mp['words']['honest'])
        words = ' '.join([p['label'] + ' ' + p['help'] for p in mp['places']] +
                         list(mp['words'].values())).lower()
        self.assertEqual([w for w in bpl.FORBIDDEN if w in words], [])
        self.assertEqual([(k['id'], k['label'], k['token']) for k in mp['kinds']],
                         list(bpl.MILL_PART_KINDS))
        self.assertEqual(mp['place_kinds'], bpl.MILL_PLACE_KINDS)
        for k in ('legend', 'legend_selected', 'legend_band'):
            self.assertTrue(mp['words'][k].strip(), k)
        labels = ' '.join(k['label'] for k in mp['kinds']).lower()
        self.assertEqual([w for w in bpl.FORBIDDEN if w in labels], [])
        # nothing of it is a question: the questions and their counts are unchanged
        self.assertEqual(len(meta['questions']), len(bpl.QUESTIONS))


class SetupMappingTest(unittest.TestCase):
    """Package 2: a row of the set-up check colours a part; the coil played on the model."""

    js = assets.APP_JS

    def test_every_row_has_a_place(self):
        self.assertEqual(set(bpl.MILL_ROW_PLACES), set(reject_register.CLASS_IDS))
        for rid, places in bpl.MILL_ROW_PLACES.items():
            self.assertIsInstance(places, tuple, rid)
            self.assertTrue(places, rid)
            self.assertEqual(len(places), len(set(places)), rid)
            if places != (bpl.MILL_PLACE_OFF,):            # else explicitly "not on the mill"
                self.assertLessEqual(set(places), set(bpl.MILL_PLACE_IDS), rid)
        for rid, places in (('mill_force', ('stand', 'gap')), ('mill_torque', ('drive',)),
                            ('mill_power', ('drive',)), ('mill_speed', ('work_rolls',)),
                            ('reel_tension_entry', ('unwind',)),
                            ('reel_tension_exit', ('rewind',)), ('edge_tension', ('strip',)),
                            ('flatness', ('strip',)), ('profile', ('strip',)),
                            ('thickness', ('gauge',)), ('chatter_marks', ('stand',)),
                            ('herringbone', ('gap',)), ('skidding', ('gap',)),
                            ('heat_stripes', ('sprays',)), ('coil_ridges', ('rewind',)),
                            ('model_domain', (bpl.MILL_PLACE_OFF,))):
            self.assertEqual(bpl.MILL_ROW_PLACES[rid], places, rid)

    def test_what_is_no_limit_colours_no_part(self):
        # the break indicators, the output and energy, the coating and the anneal stand beside the
        # limits: none of their ids is a row the model reads
        res = json.loads((ROOT / 'artifacts' / 'band_diagnosis' /
                          'along-coil-demo.result.json').read_text(encoding='utf-8'))
        res['path'] = 'setup'
        v = bpl.setup_summary(res)['setup_view']
        ids = {c['id'] for c in v['break_indicators']['checks']}
        self.assertTrue(ids)
        self.assertEqual(ids & set(bpl.MILL_ROW_PLACES), set())
        rows = {r['id'] for p in v['passes'] for g in p['groups'] for r in g['rows']}
        rows |= {r.get('id') or r.get('class_id') for r in v['route_rows']}
        rows |= {r['id'] for r in v['route_matrix']['rows']}
        self.assertEqual(ids & rows, set())
        self.assertLessEqual(rows, set(bpl.MILL_ROW_PLACES))
        for name in ('06k_mill3d.js', '06l_mill3d_setup.js', '06m_mill3d_overlays.js'):
            src = (SOURCES / name).read_text(encoding='utf-8')
            for key in ('break_indicators', 'output_energy', 'surface_for_coating', 'final_anneal'):
                self.assertNotIn(key, src, name)

    def test_the_worst_status_wins(self):
        kinds = [k[0] for k in bpl.MILL_ROW_KINDS]
        self.assertEqual(kinds, ['outside', 'depends', 'close', 'within', 'state'])
        # every other kind of the check says nothing: such a part is neutral
        rest = set(breport.SC_KINDS) - set(kinds)
        self.assertEqual(rest, {'not_assessed', 'no_comparison'})
        self.assertIn(bpl.MILL_NEUTRAL[0], rest)
        # the colours are the table's, red for "outside" alone
        tokens = {k: tok for k, _, tok in bpl.MILL_ROW_KINDS}
        css = assets.APP_CSS
        for k in ('outside', 'close', 'within'):
            self.assertIn('.k-%s{color:var(%s)' % (k, tokens[k]), css)
        self.assertEqual([k for k, tok in tokens.items() if tok == '--out'], ['outside'])
        self.assertEqual(tokens['depends'], tokens['close'])
        self.assertIn(bpl.MILL_NEUTRAL[2] + ':#', css)
        # the page takes the order from the table
        rank = self.js[self.js.index('function m3dsRank('):].split('\n')[0]
        self.assertIn('M.mill_places.row_kinds', rank)

    def test_served(self):
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {}
        mp = band_app.page_meta(store)['mill_places']
        self.assertEqual({k: tuple(v) for k, v in mp['rows'].items()}, bpl.MILL_ROW_PLACES)
        self.assertEqual([(k['id'], k['label'], k['token']) for k in mp['row_kinds']],
                         list(bpl.MILL_ROW_KINDS))
        self.assertEqual((mp['neutral']['id'], mp['neutral']['label'], mp['neutral']['token']),
                         bpl.MILL_NEUTRAL)
        self.assertIn('not a verdict on the product', mp['words']['limits'])
        self.assertIn('not a verdict on the product', bpl.SETUP_STATEMENT)
        self.assertIn('compressed', mp['words']['compressed'])
        words = ' '.join(k['label'] for k in mp['row_kinds']).lower()
        self.assertEqual([w for w in bpl.FORBIDDEN if w in words], [])

    def test_coil_course_is_the_timeline(self):
        res = json.loads((ROOT / 'artifacts' / 'band_diagnosis' /
                          'along-coil-demo.result.json').read_text(encoding='utf-8'))
        res['path'] = 'setup'
        view = bpl.setup_summary(res)['along_coil_view']
        for p in view['passes']:
            tl = res['setup_check']['along_coil']['passes'][p['label']]['timeline']
            rolled = [ph for ph in tl['phases'] if ph['rolled']]
            got = p['coils']['phases']
            self.assertEqual([x['id'] for x in got], [ph['phase'] for ph in rolled])
            for x, ph in zip(got, rolled):
                self.assertEqual((x['t0'], x['t1'], x['v0'], x['v1']),
                                 (ph['start_time_s'], ph['end_time_s'],
                                  ph['start_exit_speed_m_s'], ph['end_exit_speed_m_s']))
                self.assertEqual((x['unwind0'], x['unwind1'], x['rewind0'], x['rewind1']),
                                 (ph['start_entry_coil_radius_m'], ph['end_entry_coil_radius_m'],
                                  ph['start_exit_coil_radius_m'], ph['end_exit_coil_radius_m']))
                self.assertIn(x['id'], bpl.MILL_ALONG_PHASES['timeline'])
            lines = {ln['id'] for ln in p['lines']}
            self.assertLessEqual(lines, set(bpl.MILL_ALONG_PHASES))
        self.assertIsNone(bpl.ac_coil_course({'status': 'NOT_COMPUTED_NEEDS_INPUT'}))

    def test_nothing_with_the_switch_off(self):
        src = (SOURCES / '06l_mill3d_setup.js').read_text(encoding='utf-8')
        self.assertIn(src, self.js)
        card = src[src.index('function m3dsCard(sum)'):].split('\n')
        self.assertTrue(card[1].strip().startswith('if (!V3.on') and "return ''; }" in card[1])
        self.assertIn("return V3.on ? ' data-m3ds-row=", src)         # the table's rows as before
        for fn in ('function m3dsLive()', 'function m3dsChartRun(r)'):
            self.assertIn('V3.on', ''.join(src[src.index(fn):].split('\n')[:2]), fn)
        # it plays only when asked to
        self.assertEqual(src.count('V3.playing = on;'), 1)
        self.assertNotIn('V3.playing = true', src)


DEMOS = ROOT / 'artifacts' / 'band_diagnosis'


def demo_result(name):
    return json.loads((DEMOS / f'{name}-demo.result.json').read_text(encoding='utf-8'))


# what each worked example holds of the pass (a cause result) or of each pass (a set-up result):
# all of MILL_VALUES but these
_GAP_ONLY = {'temperature_roll', 'coil_pressure', 'stand_vibration'}
CAUSE_LACKS = {
    'battery-foil': {'roll_torque', 'drive_power', 'coil_pressure'},
    'realistic-header': {'roll_torque', 'drive_power', 'coil_pressure'},
    'lengthwise-bands': {'roll_torque', 'drive_power', 'coil_pressure'},
    'bearing-order': {'roll_torque', 'drive_power', 'temperature_strip', 'temperature_roll',
                      'coil_pressure'},
    'thin-gauge-chatter': {'roll_torque', 'drive_power', 'temperature_strip', 'temperature_roll',
                           'coil_pressure'},
    'mill-data': {'coil_pressure'},
}
SETUP_EXAMPLES = ('setup-check', 'along-coil', 'setup-check-forces', 'machine-today', 'recipe')


class MillValuesTest(unittest.TestCase):
    """"Computed values": the numbers of the pass drawn where they act."""

    def _ids(self, mv):
        return {v['id'] for v in mv['values']}

    def _value(self, mv, qid):
        return next(v for v in mv['values'] if v['id'] == qid)

    def _whole(self, mv, name):
        have, lack = self._ids(mv), {m['id'] for m in mv['missing']}
        self.assertEqual(have & lack, set(), name)
        self.assertEqual(have | lack, set(bpl.MILL_VALUES), name)
        for m in mv['missing']:
            self.assertIn(m['reason'], bpl.MILL_VALUE_MISSING.values())
        for v in mv['values']:
            self.assertTrue(math.isfinite(v['value']), (name, v))

    def test_the_table_is_complete_and_well_formed(self):
        kinds = {k[0] for k in bpl.MILL_VALUE_KINDS}
        css = assets.APP_CSS
        for _, _, token in bpl.MILL_VALUE_KINDS:
            self.assertEqual(css.count(token + ':'), 2, token)       # light and dark
        for qid, q in bpl.MILL_VALUES.items():
            self.assertIn(q['place'], bpl.MILL_PLACE_IDS, qid)
            self.assertIn(q['glyph'], bpl.MILL_VALUE_GLYPHS, qid)
            self.assertIn(q['kind'], kinds | {''}, qid)
            self.assertIn(q['unit'], ('MN', 'kN', 'kN·m', 'kW', 'm/min', '%', 'mm', '°C', 'MPa',
                                      'Hz'), qid)
            self.assertEqual(q['digits'], 3, qid)
            self.assertTrue(q['name'] and q['short'] and q['direction'].endswith('.'), qid)
            self.assertLessEqual(len(q['look'].split()), 20, qid)
            self.assertTrue(q['look'].endswith('.'), qid)
            self.assertEqual([w for w in bpl.FORBIDDEN if w in json.dumps(q).lower()], [], qid)
        self.assertEqual(set(q['kind'] for q in bpl.MILL_VALUES.values()), kinds | {''})
        # drawn before anything is selected: what shows the direction of the pass, no more
        self.assertEqual([k for k, q in bpl.MILL_VALUES.items() if q['shown']],
                         ['roll_force', 'tension_entry', 'tension_exit', 'speed_entry',
                          'speed_roll', 'speed_exit', 'forward_slip'])
        self.assertEqual(bpl.MILL_VALUES['forward_slip']['look'],
                         'The strip should leave a little faster than the roll surface: a few '
                         'per cent.')
        mp = bpl.mill_places()
        self.assertEqual([v['id'] for v in mp['values']], list(bpl.MILL_VALUES))
        # the page draws every quantity of the table, and names none that is not in it
        part = (SOURCES / '06p_mill3d_values.js').read_text(encoding='utf-8')
        for qid in bpl.MILL_VALUES:
            self.assertIn(f"'{qid}'", part, qid)

    def test_the_hints_are_data_with_reasons(self):
        for hid, h in bpl.MILL_VALUE_HINTS.items():
            self.assertIn(h['quantity'], bpl.MILL_VALUES, hid)
            self.assertIn(h['test'], bpl.MILL_VALUE_TESTS, hid)
            self.assertIsInstance(h['threshold'], float, hid)
            self.assertTrue(h['text'].endswith('.') and h['why'].endswith('.'), hid)
            self.assertRegex(h['text'], r'\b(?:Check|Treat)\b', hid)      # what to do
            self.assertEqual([w for w in bpl.FORBIDDEN if w in json.dumps(h).lower()], [], hid)
        words = bpl.MILL_VIEW_WORDS
        self.assertIn('not a limit', words['values_hint'])
        self.assertIn('checks direction and size, not', words['values_note'])
        # each rule by a value just inside and just outside it
        T = {k: h['threshold'] for k, h in bpl.MILL_VALUE_HINTS.items()}
        self.assertEqual((T['slip_negative'], T['slip_large'], T['exit_tension_much_larger'],
                          T['strip_very_hot']), (0.0, 1.0, 3.0, 473.15))    # slip: share of the planned
        base = {'roll_force': 1e6, 'forward_slip': 0.05, 'forward_slip_planned': 0.25, 'roll_torque': 1e3, 'tension_entry': 1e3,
                'tension_exit': 1e3, 'tension_entry_stress': 30e6, 'tension_exit_stress': 35e6,
                'strength': 150e6, 'contact_length': 0.003, 'work_roll_radius': 0.135,
                'temperature_strip': 330.0, 'temperature_roll': 325.0, 'oil_temperature': 318.0}

        def hints(**kw):
            return [h['id'] for h in bpl.mill_value_hints(dict(base, **kw))]
        self.assertEqual(hints(), [])
        for change, want in (
                ({'roll_force': 0.0}, 'force_not_positive'),
                ({'forward_slip': -0.001}, 'slip_negative'),
                ({'forward_slip': 0.251}, 'slip_large'),
                ({'roll_torque': -1.0}, 'torque_negative'),
                ({'tension_entry': 0.0}, 'entry_tension_not_positive'),
                ({'tension_exit': -5.0}, 'exit_tension_not_positive'),
                ({'tension_exit_stress': 91e6}, 'exit_tension_much_larger'),
                ({'tension_entry_stress': 151e6}, 'entry_tension_above_strength'),
                ({'tension_exit_stress': 151e6, 'tension_entry_stress': 140e6},
                 'exit_tension_above_strength'),
                ({'contact_length': 0.136}, 'contact_longer_than_radius'),
                ({'temperature_strip': 317.0}, 'strip_colder_than_oil'),
                ({'temperature_strip': 474.0}, 'strip_very_hot'),
                ({'temperature_roll': 317.0}, 'roll_colder_than_oil'),
                ({'temperature_roll': 474.0}, 'roll_very_hot')):
            self.assertEqual(hints(**change), [want], change)
        for change in ({'forward_slip': 0.25}, {'forward_slip': 0.0}, {'forward_slip': None},
                       {'tension_exit_stress': 90e6}, {'oil_temperature': None}):
            self.assertEqual(hints(**change), [], change)

    def test_a_cause_result_holds_what_it_holds(self):
        for name, lacks in CAUSE_LACKS.items():
            res = demo_result(name)
            sv = bpl.plain_summary(res)['strip_view']
            mv = sv['mill_values']
            self._whole(mv, name)
            self.assertEqual(self._ids(mv), set(bpl.MILL_VALUES) - lacks, name)
            v = {x['id']: x['value'] for x in mv['values']}
            p, b = res['inputs']['pass'], res['bite']
            self.assertEqual(v['roll_force'], b['separating_force_n'])
            self.assertEqual(v['forward_slip'], b['forward_slip_fraction'])
            self.assertEqual(v['contact_length'], b['contact_length_m'])
            self.assertEqual(v['speed_exit'], p['exit_speed_m_s'])
            for side in ('entry', 'exit'):
                t = self._value(mv, 'tension_' + side)
                self.assertEqual(t['stress_pa'], p[side + '_tension_pa'])
                self.assertAlmostEqual(t['value'] / (p[side + '_tension_pa'] * p['width_m'] *
                                                     p[side + '_thickness_m']), 1, places=5)
            # the same strip goes in as comes out
            self.assertAlmostEqual(v['speed_entry'] * p['entry_thickness_m'] /
                                   (v['speed_exit'] * p['exit_thickness_m']), 1, places=5)
            self.assertAlmostEqual(v['speed_exit'] / v['speed_roll'] - 1, v['forward_slip'],
                                   places=5)
            self.assertEqual(v['stand_vibration'], res['stand_modes']['natural_frequencies'][
                'third_octave_candidate_hz'])

    def test_a_setup_result_holds_what_it_holds_on_each_pass(self):
        for name in SETUP_EXAMPLES:
            res = demo_result(name)
            res['path'] = 'setup'
            passes = bpl.setup_summary(res)['setup_view']['passes']
            sweep = {r['label']: r for r in res['schedule_sweep']['rows']}
            for p, own in zip(passes, res['setup_check']['passes']):
                mv, key = p['mill_values'], (name, p['label'])
                self._whole(mv, key)
                lacks = {'coil_pressure'} if p['is_case_pass'] else _GAP_ONLY
                self.assertEqual(self._ids(mv), set(bpl.MILL_VALUES) - lacks, key)
                v = {x['id']: x['value'] for x in mv['values']}
                rows, sw = {r['class_id']: r for r in own['rows']}, sweep[own['label']]
                # the numbers of the table of the check
                for qid, rid in (('roll_force', 'mill_force'), ('roll_torque', 'mill_torque'),
                                 ('drive_power', 'mill_power'), ('speed_roll', 'mill_speed'),
                                 ('tension_entry', 'reel_tension_entry'),
                                 ('tension_exit', 'reel_tension_exit'),
                                 ('forward_slip', 'skidding'), ('temperature_strip', 'fire')):
                    self.assertAlmostEqual(v[qid] / rows[rid]['value'], 1, places=6, msg=(key, qid))
                self.assertEqual(v['speed_exit'], sw['exit_speed_m_s'])
                self.assertEqual(v['reduction'], sw['reduction_fraction'])
                slip = self._value(mv, 'forward_slip')
                self.assertEqual(slip.get('unreliable', False),
                                 bpl.SLIP_NOT_RELIABLE in sw['bite_flags'], key)
                self.assertEqual([h['id'] for h in mv['hints']],
                                 ['slip_large'] if v['forward_slip'] >
                                 large_slip(sw['exit_thickness_m']) else [], key)
                if p['is_case_pass']:
                    # the contact length formed for the other passes is the one stored for this
                    only = dict(res, bite={})
                    got = bpl._mill_values(only, own)
                    self.assertIn('derived', self._value(got, 'contact_length'))
                    self.assertAlmostEqual(self._value(got, 'contact_length')['value'] /
                                           res['bite']['contact_length_m'], 1, places=4)

    def test_a_roll_gap_that_is_not_used_is_not_drawn(self):
        res = demo_result('setup-check')
        res['foil_regime'] = dict(res.get('foil_regime') or {}, thin_fallback_not_used=[
            {'label': 'case pass', 'reason': 'not credible'}])
        mv = bpl._mill_values(res, res['setup_check']['passes'][-1])
        self._whole(mv, 'not used')
        for qid in ('roll_force', 'speed_roll', 'forward_slip', 'roll_torque', 'contact_length'):
            self.assertIn({'id': qid, 'reason': bpl.MILL_VALUE_MISSING['no_gap']}, mv['missing'])
        self.assertLessEqual({'tension_entry', 'tension_exit', 'speed_exit'}, self._ids(mv))
        # nothing at all: not offered
        none = bpl._mill_values({'inputs': {}})
        self.assertFalse(none['available'])
        self.assertTrue(none['reason'].endswith('.'))

    def test_the_pressure_in_the_coil(self):
        # the shape of width.coil_winding: lanes across the width, radii from the core out
        res = demo_result('battery-foil')
        res['width']['coil_winding'] = {
            'status': bw.CW_STATUS, 'radius_m': [0.1, 0.2, 0.3, 0.4, 0.5],
            'per_lane': [{'centre_m': 0.1}, {'centre_m': 0.74}, {'centre_m': 1.3}],
            'pressure_pa': [[1.0] * 5, [3e6, 2e6, 1.5e6, 1e6, 1e4], [2.0] * 5]}
        v = self._value(bpl._mill_values(res), 'coil_pressure')
        self.assertEqual(v['value'], 3e6)
        self.assertEqual([(p['at'], p['radius_m'], p['pressure_pa']) for p in v['points']],
                         [('core', 0.1, 3e6), ('middle', 0.3, 1.5e6), ('outside', 0.5, 1e4)])

    def _fault(self, gauge=(25.0, 15.0), **given):
        res = bdiag.diagnose(case_of(gauge=gauge, **given))
        return res, bpl.fault_summary(res)['fault_view'].get('mill_values')

    def test_the_values_beside_the_published_causes(self):
        # laps that stick, 15 um: the numbers of the computed line itself, read from its row
        res, mv = self._fault(fault_kind='stuck_laps')
        line = next(r['computed'] for r in res['fault_view']['rows'] if r['id'] == 'wound_too_tight')
        v = self._value(mv, 'coil_pressure')
        self.assertEqual([(p['at'], p['pressure_pa']) for p in v['points']],
                         [('core', line['core_pressure_pa']), ('middle', line['body_pressure_pa'])])
        self.assertEqual(v['value'], max(line['core_pressure_pa'], line['body_pressure_pa']))
        self.assertIn('Not a limit', v['note'])
        # bright spots: the same pressure; without the look none is worked out, and none offered
        self.assertEqual(self._ids(self._fault(fault_kind='spots', spot_look='bright_spots')[1]),
                         {'coil_pressure'})
        self.assertIsNone(self._fault(fault_kind='spots')[1])
        # 30 um: the published coil data does not cover it, which is said
        thick = self._fault(gauge=None, fault_kind='stuck_laps')[1]
        self.assertIn({'id': 'coil_pressure', 'reason': bpl.MILL_VALUE_MISSING['no_stack_law']},
                      thick['missing'])
        # the exit gauge: its answers as they stand, with no arrow; the friction law is said
        res, mv = self._fault(fault_kind='thickness')
        got = next(r['computed']['answers'] for r in res['fault_view']['rows']
                   if (r.get('computed') or {}).get('answers'))
        for qid, key in bpl.MILL_GAUGE_ANSWERS.items():
            if got[key] is not None:
                self.assertEqual(self._value(mv, qid)['value'], got[key])
        self.assertIn('not the size', self._value(mv, 'exit_gauge_speed')['note'])
        for kind in ('holes', 'edge', 'coil', 'scratch', 'wrinkle', 'matt_side', 'after_anneal'):
            self.assertIsNone(self._fault(fault_kind=kind)[1], kind)

    def test_the_air_between_the_laps(self):
        def view(**film):
            row = {'id': 'oil_starved', 'computed': dict({
                'kind': 'lap_film', 'film_at_core_m': 1e-6, 'film_at_outer_radius_m': 2e-6,
                'combined_roughness_m': 5e-7}, **film)}
            return bpl._mill_fault_values({'kind': 'stuck_laps', 'rows': [row]})
        v = self._value(view(air='nip_formula'), 'lap_air')
        self.assertEqual(v['value'], 2e-6)
        self.assertIn('0.5 µm', v['note'])
        self.assertIn('ironing roll', v['derived'])
        self.assertIn('it can be none', self._value(view(air='bounds'), 'lap_air')['derived'])
        none = bpl._mill_fault_values({'kind': 'stuck_laps', 'rows': []})
        self.assertFalse(none['available'])
        self.assertTrue(none['reason'].endswith('.'))

    def test_the_table_of_those_values(self):
        self.assertEqual(set(bpl.MILL_FAULT_VALUES) & set(bpl.MILL_VALUES), set())
        self.assertEqual(set(bpl.MILL_FAULT_VALUES), {'lap_air'} | set(bpl.MILL_GAUGE_ANSWERS))
        for qid, q in bpl.MILL_FAULT_VALUES.items():
            self.assertEqual((q['glyph'], q['kind'], q['shown']), ('label', '', False), qid)
            self.assertIn(q['place'], ('rewind', 'gauge'), qid)
            self.assertTrue(q['direction'].endswith('.') and q['look'].endswith('.'), qid)
            self.assertLessEqual(len(q['look'].split()), 20, qid)
            self.assertEqual([w for w in bpl.FORBIDDEN if w in json.dumps(q).lower()], [], qid)
        self.assertEqual([v['id'] for v in bpl.mill_places()['fault_values']],
                         list(bpl.MILL_FAULT_VALUES))


class OverlayDataTest(unittest.TestCase):
    """Package 3: what the model computed, drawn on the mill: the numbers of the result, or why
    there are none."""

    js = assets.APP_JS

    def _cause(self, res):
        return bpl.plain_summary(res)['strip_view']['mill3d']

    def _setup(self, name):
        res = demo_result(name)
        res['path'] = 'setup'
        return res, bpl.setup_summary(res)['setup_view']['passes']

    def test_offered_when_the_data_exist(self):
        for name, on in (('battery-foil', {'heat', 'flat'}), ('lengthwise-bands', {'heat', 'flat'}),
                         ('bearing-order', {'marks'}), ('thin-gauge-chatter', set())):
            v = self._cause(demo_result(name))
            self.assertEqual(set(v), {'heat', 'flat', 'marks'})
            self.assertEqual({k for k, d in v.items() if d['available']}, on, name)
            for k, d in v.items():
                if k not in on:
                    self.assertEqual(set(d), {'available', 'reason'}, (name, k))
                    self.assertTrue(d['reason'].endswith('.') and len(d['reason']) < 100, d)
                    self.assertEqual([w for w in bpl.FORBIDDEN if w in d['reason'].lower()], [])

    def test_a_spray_cause_draws_the_results_own_rows(self):
        res = demo_result('battery-foil')
        v = self._cause(res)
        ts, sh = res['width']['thermal_steady'], res['width']['shape']['steady']
        for k in ('z_m', 'surface_temperature_k', 'healthy_surface_temperature_k'):
            self.assertEqual(v['heat'][k], ts[k])
        self.assertEqual(v['heat']['against'], 'healthy')
        self.assertEqual(v['heat']['max_rise_k'], ts['max_surface_excess_temperature_k'])
        self.assertEqual((v['flat']['z_m'], v['flat']['i_units']),
                         (sh['z_m'], sh['i_units_with_feedback']))
        # without a stripe: the rise over the coolant; a straight flatness is not drawn
        ts['stripes'] = []
        sh['i_units_with_feedback'] = [0.0] * len(sh['z_m'])
        v = self._cause(res)
        self.assertEqual(v['heat']['against'], 'coolant')
        self.assertEqual(v['heat']['coolant_temperature_k'],
                         res['inputs']['width_model']['coolant_temperature_k'])
        self.assertFalse(v['flat']['available'])

    def test_marks_only_where_the_spacing_fits_a_turning_part(self):
        res = demo_result('bearing-order')
        m = self._cause(res)['marks']
        sm = res['strip_map']
        self.assertEqual((m['cause'], m['pitch_m'], m['observed_pitch_m']),
                         (sm['hypothesis_id'], sm['predicted_pitch_m'], sm['observed_pitch_m']))
        self.assertEqual(m['place'], bpl.MILL_CAUSE_PLACES[m['cause']])
        h = next(x for x in res['hypotheses'] if x['id'] == m['cause'])
        h['model_prediction']['best_match']['worst_relative_mismatch'] = 0.06
        self.assertFalse(self._cause(res)['marks']['available'])
        # a roll: the marks a turn with it; the tolerances are those of the screening
        self.assertLessEqual(set(bpl.MILL_TURNING_CAUSES), set(bpl.CAUSES))
        for cid in ('work_roll_borne_marks', 'backup_roll_borne_marks'):
            self.assertEqual(bpl.MILL_TURNING_CAUSES[cid][1], bdiag.ROLL_MARK_TOLERANCE)
        roll = {'strip_map': {'hypothesis_id': 'work_roll_borne_marks', 'predicted_pitch_m': 0.47,
                              'observed_pitch_m': 0.468},
                'hypotheses': [{'id': 'work_roll_borne_marks', 'model_prediction': {
                    'mark_count_used': 2, 'mark_count_worst_relative_mismatch': 0.004}}]}
        m = bpl._mill3d_marks(roll, {})
        self.assertEqual((m['marks_per_turn'], m['place']), (2, 'work_rolls'))
        roll['hypotheses'][0]['model_prediction']['mark_count_worst_relative_mismatch'] = 0.04
        self.assertFalse(bpl._mill3d_marks(roll, {})['available'])

    def test_a_spacing_on_a_range_is_never_one_predicted_spacing(self):
        # issue 100: where the slip is not reliable the model gives a range; what is drawn is the
        # spacing entered, and the range is said
        cid = 'work_roll_borne_marks'
        roll = {'strip_map': {'hypothesis_id': cid, 'predicted_pitch_m': 1.009,
                              'observed_pitch_m': 0.93, 'strip_length_m': 5.0},
                'hypotheses': [{'id': cid, 'model_prediction': {
                    'mark_count_used': 1, 'mark_count_worst_relative_mismatch': 0.08},
                    'evidence': [{'slip_range': {'fit': bsig.FIT_RANGE, 'pitch_zero_slip_m': 0.848,
                                                 'pitch_model_slip_m': 1.009}}]}]}
        m = bpl._mill3d_marks(roll, {})
        self.assertEqual((m['available'], m['pitch_m'], m['range_m'], m['range_words'], m['place']),
                         (True, 0.93, [0.848, 1.009], '848 mm to 1,009 mm', 'work_rolls'))
        roll['hypotheses'][0]['evidence'][0]['slip_range']['fit'] = bsig.FIT_NONE
        self.assertFalse(bpl._mill3d_marks(roll, {})['available'])

    def test_a_part_that_fails_leaves_the_page(self):
        # issue 100: an error in what the 3D view draws never takes the strip map or the list with it
        from unittest import mock
        from physicroll import view_parts
        with mock.patch.object(bpl, '_mill3d_view', side_effect=KeyError('x')), \
                view_parts.guarded(lambda: None) as failed:
            sv = bpl.plain_summary(demo_result('battery-foil'))['strip_view']
        self.assertEqual((failed, sv['available'], 'mill3d' in sv), ([bpl.MILL3D_PART], True, False))
        with mock.patch.object(bpl, '_mill3d_fault', side_effect=KeyError('x')), \
                view_parts.guarded(lambda: None) as failed:
            fv = bpl.fault_summary(bdiag.diagnose(case_of(fault_kind='holes')))['fault_view']
        self.assertEqual((failed, bool(fv['rows']), 'mill3d' in fv), ([bpl.MILL3D_PART], True, False))

    def test_flatness_of_the_pass_under_study(self):
        for name in ('setup-check', 'along-coil'):
            res, passes = self._setup(name)
            lv = res['width']['roll_stack']['levels']
            self.assertEqual([p['mill3d']['flat']['available'] for p in passes],
                             [p['is_case_pass'] for p in passes])
            f = next(p for p in passes if p['is_case_pass'])['mill3d']['flat']
            self.assertEqual(len(f['estimates']), 2)
            for e, n in zip(f['estimates'], bpl.STACK_LEVELS):
                st = lv[n]['base']['i_units']
                self.assertEqual((e['x_m'], e['i_units'], e['half']),
                                 (st['x_m'], st['i_units'], True))
            row = next(r for p in res['setup_check']['passes'] if p['is_case_pass']
                       for r in p['rows'] if r['class_id'] == 'flatness')
            self.assertEqual(f['row_i_units'], row['value_range'])
            for p in passes:
                if not p['is_case_pass']:
                    self.assertTrue(p['mill3d']['flat']['case_pass_only'])

    def test_chatter_of_the_row(self):
        res, passes = self._setup('along-coil')
        sweep = {r['label']: r for r in res['schedule_sweep']['rows']}
        seen = 0
        for p, src in zip(passes, res['setup_check']['passes']):
            c = p['mill3d']['chatter']
            row = next((r for g in p['groups'] for r in g['rows'] if r['id'] == 'chatter_marks'),
                       None)
            self.assertEqual(c['available'], bool(row) and row['status'] in (
                'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE'))
            if c['available']:
                seen += 1
                self.assertEqual((c['kind'], c['value'], c['limit'], c['margin']),
                                 (row['kind'], row['value'], row['limit'], row['margin']))
                s = sweep[src['label']]
                self.assertEqual(c['frequencies_hz'], [
                    s['onset_frequency_hz'], s['onset_frequency_without_bite_damping_hz']])
        self.assertEqual(seen, 3)

    def test_words_and_page(self):
        w = bpl.MILL_VIEW_WORDS
        for k in ('show', 'show_none', 'show_old', 'show_model', 'heat', 'flat', 'marks', 'waves',
                  'chatter', 'waves_scale', 'chatter_scale'):
            self.assertTrue(w[k].strip(), k)
        self.assertIn('slowed down and much larger', w['chatter_scale'])
        self.assertIn('run it again', w['no_coils'])
        src = (SOURCES / '06m_mill3d_overlays.js').read_text(encoding='utf-8')
        self.assertIn(src, self.js)
        self.assertEqual([x for x in bpl.FORBIDDEN if x in src.lower()], [])
        # the shake is never started under reduced motion, nor is anything drawn unasked
        chatter = src[src.index('chatter: function (ov, sum, d)'):src.index('// called whenever')]
        self.assertIn('still = m3dReduce()', chatter)
        self.assertLess(chatter.index('if (still)'), chatter.index('ov.shake = '))
        self.assertEqual(src.count('ov.shake = '), 1)
        self.assertIn("show: ''", self.js[self.js.index('var V3 = {'):][:1200])
        # "depends on the estimate" is told from "less than 10 % left" by stripes
        self.assertIn('.m3d-striped{background-image:repeating-linear-gradient(', assets.APP_CSS)
        self.assertIn("id === 'depends' ? ' m3d-striped' : ''", self.js)


def _rgb(hexa):
    return [int(hexa[i:i + 2], 16) for i in (1, 3, 5)]


class PartColoursTest(unittest.TestCase):
    """One colour per kind of part, in light and dark; orange only for the selected part."""

    css = assets.APP_CSS

    def _tokens(self, dark):
        i = self.css.index('/* issue 97: the 3D view')
        block = self.css[i:self.css.index('.t3d{', i)]
        light, night = block.split('@media (prefers-color-scheme:dark)')
        return dict(re.findall(r'(--m3-[a-z]+):(#[0-9A-F]{6})', night if dark else light))

    def test_every_place_has_a_kind(self):
        kinds = [k[0] for k in bpl.MILL_PART_KINDS]
        self.assertEqual(len(kinds), len(set(kinds)))
        self.assertEqual(set(bpl.MILL_PLACE_KINDS), set(bpl.MILL_PLACE_IDS))
        self.assertEqual(set(bpl.MILL_PLACE_KINDS.values()), set(kinds))    # none unused
        for place, kind in (('sprays', 'spray'), ('oil', 'spray'), ('gauge', 'measure'),
                            ('shapemeter', 'measure'), ('work_rolls', 'work'),
                            ('backup_rolls', 'backup'), ('unwind', 'strip'), ('stand', 'frame')):
            self.assertEqual(bpl.MILL_PLACE_KINDS[place], kind)

    def test_colours_told_apart(self):
        for dark in (False, True):
            tok = self._tokens(dark)
            orange = _rgb('#E0702A')
            seen = []
            for kid, _, token in bpl.MILL_PART_KINDS:
                self.assertIn(token, tok, (kid, dark))
                c = _rgb(tok[token])
                self.assertGreater(sum(abs(a - b) for a, b in zip(c, orange)), 90, (kid, dark))
                for other, o in seen:
                    self.assertGreater(sum(abs(a - b) for a, b in zip(c, o)), 45,
                                       (kid, other, dark))
                seen.append((kid, c))
            for extra in ('--m3-bg', '--m3-floor', '--m3-edge', '--m3-core', '--m3-band'):
                self.assertIn(extra, tok)
            # a band stands out on the strip in both schemes
            gap = sum(_rgb(tok['--m3-strip'])) - sum(_rgb(tok['--m3-band']))
            self.assertGreater(gap, 450, dark)
        self.assertEqual(self._tokens(False)['--m3-spray'],
                         re.search(r'--blue:(#[0-9A-F]{6})', self.css).group(1))   # the app's blue
        # the "!" marks are not orange: orange is the selected part only
        for cls in ('.m3d-pin{', '.m3d-mark{', '.m3d-warn{'):
            rule = self.css[self.css.index(cls):].split('}')[0]
            self.assertNotIn('--orange', rule, cls)


class VendoredThreeTest(unittest.TestCase):
    """three.js as ECharts is vendored: a committed recipe, one pinned file, its licence."""

    def test_the_file_and_its_checksum(self):
        self.assertIn('three.min.js', band_app.VENDOR_FILES)
        self.assertIn('three.LICENSE', band_app.VENDOR_LICENCES)
        js = (VENDOR / 'three.min.js').read_bytes()
        self.assertEqual(hashlib.sha256(js).hexdigest(), THREE_SHA256)
        self.assertNotIn(b'eval(', js)
        self.assertNotIn(b'new Function', js)
        self.assertIn(b'window.THREE=', js)
        lic = (VENDOR / 'three.LICENSE').read_text(encoding='utf-8')
        self.assertIn('The MIT License', lic)
        self.assertIn('three.js authors', lic)

    def test_the_recipe_is_committed(self):
        here = ROOT / 'packaging' / 'three'
        pkg = json.loads((here / 'package.json').read_text())
        self.assertEqual(pkg['devDependencies'], {'esbuild': '0.25.0', 'three': THREE_VERSION})
        lock = json.loads((here / 'package-lock.json').read_text())
        node = lock['packages']['node_modules/three']
        self.assertEqual(node['version'], THREE_VERSION)
        self.assertEqual(node['resolved'],
                         f'https://registry.npmjs.org/three/-/three-{THREE_VERSION}.tgz')
        self.assertEqual(node['integrity'], THREE_INTEGRITY)
        self.assertEqual(lock['packages']['node_modules/esbuild']['version'], '0.25.0')
        entry = (here / 'entry.js').read_text()
        self.assertIn("from 'three'", entry)
        self.assertIn('window.THREE = {', entry)
        build = (here / 'build.py').read_text()
        for word in ("'--bundle', '--minify', '--format=iife', '--legal-comments=eof'", "'ci'",
                     '--check', 'sha256', "('three.LICENSE', 'three/LICENSE')"):
            self.assertIn(word, build)
        self.assertIn('node_modules/', (here / '.gitignore').read_text())

    def test_wheel_installer_and_notices(self):
        py = (ROOT / 'pyproject.toml').read_text()
        self.assertIn('"_resources/vendor/*"', py)
        check = (ROOT / 'scripts' / 'check_installed_wheel.py').read_text()
        self.assertIn("'three.min.js', 'three.LICENSE'", check)
        self.assertIn("'three.min.js differs'", check)
        # the installer takes the whole resources folder (the vendored files with it)
        spec = (ROOT / 'packaging' / 'windows' / 'band-app.spec').read_text()
        self.assertIn("(str(ROOT / 'physicroll' / '_resources'), 'physicroll/_resources')", spec)
        notices = (ROOT / 'packaging' / 'THIRD-PARTY-NOTICES.md').read_text()
        for word in ('three.js ' + THREE_VERSION, 'three.LICENSE', 'Licence: MIT', THREE_SHA256,
                     THREE_INTEGRITY.replace('\n', '')):
            self.assertIn(word, notices.replace('\n  ', ''))


class ThreeRouteTest(ServerCase):
    engine = staticmethod(fake_engine)

    def test_served_like_the_chart_library(self):
        resp, body = self.client.request('GET', '/vendor/three.min.js', token=False)
        self.assertEqual(resp.status, 200)
        self.assertEqual(hashlib.sha256(body).hexdigest(), THREE_SHA256)
        self.assertEqual(resp.getheader('Content-Type'), 'text/javascript; charset=utf-8')
        ref, _ = self.client.request('GET', '/vendor/echarts.min.js', token=False)
        for h in ('Content-Security-Policy', 'X-Content-Type-Options', 'Cache-Control'):
            self.assertEqual(resp.getheader(h), ref.getheader(h), h)
        for path in ('/vendor/three.LICENSE', '/vendor/three.js', '/vendor/THREE.MIN.JS'):
            resp, _ = self.client.request('GET', path, token=False)
            self.assertEqual(resp.status, 404, path)
        resp, _ = Client(self.server, host='evil.example:80').request(
            'GET', '/vendor/three.min.js', token=False)
        self.assertEqual(resp.status, 403)


class PageTest(unittest.TestCase):
    """The page ships the toggle and loads the library only when it is on."""

    js = assets.APP_JS

    def test_own_source_file(self):
        src = (SOURCES / '06k_mill3d.js').read_text(encoding='utf-8')
        self.assertIn(src, self.js)
        for fn in ('function m3dToggle(bar)', 'function m3dLoad()', 'function m3dMillSlot()',
                   'function m3dCard(sum)', 'function m3dDims(get, sv)', 'function m3dBuild(d)'):
            self.assertEqual(self.js.count(fn), 1, fn)

    def test_the_toggle(self):
        top = self.js[self.js.index('function topbar()'):self.js.index('function watchUpdate(')]
        self.assertIn('m3dToggle(bar);', top)
        tog = self.js[self.js.index('function m3dToggle(bar)'):self.js.index('function m3dNoGl()')]
        self.assertIn('<input type="checkbox" id="t3d" role="switch" data-t3d="1">', tog)
        self.assertNotIn('<button', tog)               # the top bar's buttons stay as they are
        self.assertIn("bar.insertBefore(lab, bar.querySelector('[data-new]'))", tog)
        # off by default; remembered with the unsent answers (the session store, as the set-up
        # view is), never in local storage
        self.assertIn('on: false', self.js[self.js.index('var V3 = {'):][:60])
        self.assertIn("saved && saved.view3d === true", tog)
        self.assertIn('view3d: V3.on ? true : undefined', self.js)
        self.assertNotIn('localStorage', self.js)
        self.assertEqual(self.js.count('sessionStorage'), 3)
        # no WebGL: the toggle says so in one sentence and nothing else changes
        nogl = self.js[self.js.index('function m3dNoGl()'):self.js.index('function m3dRedraw()')]
        self.assertIn("i.disabled = true", nogl)
        self.assertIn("m3dWords().unavailable", nogl)

    def test_lazy_loading(self):
        self.assertNotIn('three', assets.PAGE_TEMPLATE)
        self.assertEqual(self.js.count("'/vendor/three.min.js'"), 1)
        load = self.js[self.js.index('function m3dLoad()'):self.js.index('function m3dToggle(')]
        self.assertIn("document.createElement('script')", load)
        self.assertIn("s.src = '/vendor/three.min.js';", load)
        # the loader is called from the mounting only, which does nothing with the toggle off
        self.assertEqual(len(re.findall(r'm3dLoad\(\)', self.js)), 2)    # its definition, one call
        mount = self.js[self.js.index('function m3dMount()'):self.js.index('function m3dFailed(')]
        self.assertTrue(mount.split('\n')[1].strip().startswith('if (!V3.on) { return; }'))

    def test_nothing_drawn_with_the_toggle_off(self):
        for fn, nxt in (('function m3dqSlot(step)', 'function m3dqGiven(q)'),
                        ('function m3dMillSlot()', 'function m3dPlaceButtons()'),
                        ('function m3dCard(sum)', 'function m3dCause(sum)')):
            body = self.js[self.js.index(fn):self.js.index(nxt)]
            self.assertTrue(body.split('\n')[1].strip().startswith('if (!V3.on'), fn)
            self.assertIn("return ''; }", body.split('\n')[1])
        mill = self.js[self.js.index('function stepMill()'):self.js.index('function presetSelect()')]
        self.assertIn('h += m3dMillSlot();', mill)
        res = self.js[self.js.index('function renderResult('):self.js.index('function shortlistBlock(')]
        self.assertIn("part('On the mill', function () { h += m3dCard(sum); });", res)
        self.assertLess(res.index("part('The headline'"), res.index("part('On the mill'"))
        self.assertLess(res.index("part('On the mill'"), res.index("part('The shortlist'"))

    def test_views_and_what_is_shown(self):
        views = self.js[self.js.index('var M3D_VIEWS = {'):self.js.index('function m3dCamera()')]
        for label in ("'Whole line'", "'The stand'", "'From above'"):
            self.assertIn(label, views)
        # a move of the camera is skipped under reduced motion
        self.assertIn('move && !m3dReduce()', self.js)
        # one function takes what to show as data; a cause result and step 3 both use it
        self.assertEqual(self.js.count('function m3dShow(slot, show)'), 1)
        self.assertIn('m3dShow(slot, m3dShowCause(sum));', self.js)
        self.assertIn('m3dShow(slot, {place: V3.sel});', self.js)
        # the frames round the form and the shortlist are drawn only with the view on
        for fn in ('function m3dMillEnd()', 'function m3dPairOpen(sum)'):
            line = self.js[self.js.index(fn):].split('\n')[0]
            self.assertIn('return V3.on && ', line)
            self.assertIn(": '';", line)

    def test_motion_and_labels(self):
        self.assertIn("prefers-reduced-motion: reduce", self.js[self.js.index('function m3dReduce()'):][:200])
        self.assertIn('V3.playState = !m3dReduce();', self.js)
        self.assertIn('data-m3d-act="play"', self.js)
        self.assertIn('data-m3d-act="reset">Reset view</button>', self.js)
        for attr in ("'data-m3d-place'", "'data-m3d-cause'", "'data-m3d-bands'",
                     "'data-m3d-nozzles'", "'data-m3d-state'", "'data-m3d-playing'"):
            self.assertIn(attr, self.js)
        css = assets.APP_CSS
        self.assertIn('.m3d-honest{', css)
        self.assertIn('@media print{.m3d,.m3dcard{display:none!important}}', css)


def staged_engine(case, path=None):
    """The fake engine, saying where it is as the engine does; it also names a stage that is not
    in the run's list and one that is over."""
    for stage in ('gap', 'coil', 'width', 'gap', 'scores'):
        run_stage.reached(stage)
        staged_engine.seen.append(staged_engine.look())
    return fake_engine(case)


class StagesOfARun(ServerCase):
    """Package 6: the waiting view with the 3D view on: which stage a run is in, and its places."""

    engine = staticmethod(staged_engine)
    KINDS = ({}, {'way_in': 'setup'}, {'way_in': 'setup', 'recipe': 'propose', 'along_coil': True},
             {'way_in': 'setup', 'kind': 'sensitivity'},
             {'way_in': 'setup', 'kind': 'sensitivity', 'recipe': 'propose', 'along_coil': True})

    def test_every_stage_has_places_and_a_line(self):
        used = {i for m in self.KINDS for i, _ in band_app.run_stages(m)}
        self.assertEqual(set(bpl.MILL_STAGES), used)
        self.assertEqual(len(band_app.STAGE_IDS), len(band_app.STAGES))
        self.assertEqual(len(bpl.SETUP_STAGE_IDS), len(bpl.SETUP_STAGES))
        self.assertEqual(len(bpl.SENSITIVITY_STAGE_IDS), len(bpl.SENSITIVITY_STAGES))
        valid = set(bpl.MILL_PLACE_IDS)
        for sid, (places, line) in bpl.MILL_STAGES.items():
            self.assertTrue(places, sid)
            self.assertEqual(len(set(places)), len(places), sid)
            self.assertTrue(places == (bpl.MILL_PLACE_OFF,) or set(places) <= valid, sid)
            self.assertLessEqual(len(line.split()), 20, sid)
            self.assertTrue(line.endswith('.'), sid)
            self.assertNotRegex(line, r'_|`|SPEC|\bJSON\b|\bengine\b', sid)
            for word in ('the cause', 'diagnosis', 'confirmed', 'accuracy', 'probability', 'confidence'):
                self.assertNotIn(word, line.lower(), sid)
        self.assertEqual(bpl.mill_places()['stages']['gap'],
                         {'places': list(bpl.MILL_STAGES['gap'][0]), 'line': bpl.MILL_STAGES['gap'][1]})

    def test_the_engine_says_every_stage(self):
        """Each stage but the first (before the engine) and the report (after it) is named once or
        more in the engine, and nothing is named that no list has."""
        code = ''.join((ROOT / 'physicroll' / f).read_text(encoding='utf-8')
                       for f in ('band_diagnosis.py', 'setup_check.py', 'setup_sensitivity.py'))
        said = {s for call in re.findall(r'run_stage\.reached\((.*?)\)', code)
                for s in re.findall(r"'(\w+)'", call)}
        self.assertEqual(said, set(bpl.MILL_STAGES) - {'inputs', 'report'})

    def test_a_run_reports_its_stage(self):
        store = self.server.store
        staged_engine.seen = []
        staged_engine.look = lambda: next(store.stage(m) for m in store.list()
                                          if m['status'] == 'running')
        answers = {'values': {}, 'observations': {}, 'measured': []}
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_battery_foil',
                                                         'answers': answers})
        self.assertIn(st, (200, 201, 202), out)
        done, _ = self.wait(out['run']['id'] if 'run' in out else out['id'])
        self.assertEqual(done['run']['status'], 'done')
        self.assertNotIn('stage', done)                 # only while it waits or runs
        # forward only; the stage of another kind of run is passed over
        self.assertEqual([s['index'] for s in staged_engine.seen], [1, 1, 2, 2, 3])
        self.assertEqual([(s['id'], s['name']) for s in staged_engine.seen[0]['list']],
                         list(zip(band_app.STAGE_IDS, band_app.STAGES)))
        self.assertEqual(store.stage_of, {})
        meta = dict(done['run'], status='queued')
        self.assertIsNone(store.stage(meta)['index'])
        self.assertIsNone(store.stage(dict(meta, fault_kind='holes')))

    def test_nothing_listens_outside_a_run(self):
        run_stage.reached('gap')                        # no listener: nothing happens
        got = []
        with run_stage.listening(got.append):
            run_stage.reached('gap')
            with run_stage.listening(lambda s: got.append('inner ' + s)):
                run_stage.reached('width')
            run_stage.reached('scores')
        run_stage.reached('report')
        self.assertEqual(got, ['gap', 'inner width', 'scores'])

    def test_the_page_behind_the_switch(self):
        js = assets.APP_JS
        # the waiting view: nothing added unless the switch is on
        self.assertIn('function m3dwOn(st) { return !!(V3.on && ', js)
        for fn in ('m3dwClass', 'm3dwOpen'):
            self.assertRegex(js, r"function %s\(st\) \{ return m3dwOn\(st\) \? .* : ''; \}" % fn)
        self.assertIn("if (!m3dwOn(st)) { return ''; }", js[js.index('function m3dwClose(st)'):][:120])
        # a short run does not flash: the picture waits, and nothing is said of a pass or a share
        self.assertIn('var M3DW_AFTER_S = 2.5, M3DW_SHORT_S = 4.5;', js)
        wait = js[js.index('function m3dwOn(st)'):js.index('function m3dwRedraw()')]
        self.assertNotRegex(wait, r'(?i)%|pass \' \+')
        # a part chosen brings the form; a question shows its part, without scroll or focus
        self.assertIn('m3dBring(V3.entries[0].first)', js)
        asked = js[js.index('function m3dAsked(e)'):js.index("document.addEventListener('focusin', m3dAsked, true)")]
        self.assertIn('V3.on && V3.slot && m3dInput(V3.mode)', asked)
        for word in ('scroll', 'focus('):
            self.assertNotIn(word, asked)
        self.assertIn("behavior: m3dReduce() ? 'auto' : 'smooth'", js)


class PlainMatch(unittest.TestCase):
    """Package 4: the part a spacing fits, in plain words made from the fields of the match."""

    KIN = {'kinematics': {
        'bearings': [{'name': 'WR: chock', 'shaft': 'work_roll'}, {'name': 'B', 'shaft': 'backup_roll'}],
        'gear_meshes': [{'name': 'pinion'}]}}

    def _drive(self, sid):
        return bpl._mill3d_source_plain({'inputs': self.KIN}, 'order_locked_drive_or_bearing_excitation',
                                        {'best_match': {'id': sid, 'description': 'free text'}})

    def test_words_from_the_fields(self):
        self.assertEqual(self._drive('bearing:WR: chock:2x_bpfi'),
                         'a work-roll bearing, inner ring: two marks for each rolling element that passes')
        self.assertTrue(self._drive('bearing:B:bpfo:top').startswith('a backup-roll bearing, outer ring'))
        self.assertIn('each tooth', self._drive('gear_mesh:pinion'))
        self.assertIn('two marks per turn', self._drive('work_roll_2x'))
        for sid in ('bearing:unknown:bpfi', 'bearing:B:new_defect', 'something', ''):
            self.assertEqual(self._drive(sid), '', sid)              # only the engine's name then
        for hid, pred, words in (
                ('work_roll_borne_marks', {'mark_count_used': 1}, 'a work roll, 1 mark per turn'),
                ('backup_roll_borne_marks', {'mark_count_used': 3}, 'a backup roll, 3 marks per turn'),
                ('coil_or_mandrel_locked_marks', {'matched_coil': 'entry coil'}, 'the unwind coil, one mark per turn'),
                ('coil_or_mandrel_locked_marks', {'matched_coil': 'exit coil'}, 'the rewind coil, one mark per turn'),
                ('coil_or_mandrel_locked_marks', {}, '')):
            self.assertEqual(bpl._mill3d_source_plain({}, hid, pred), words)

    def test_every_drive_source_of_the_catalogue_has_words(self):
        # driven by the pitch matcher's own catalogue, so that a new defect fails here
        kin = {'bearings': [{'name': n, 'shaft': s, 'elements': 20, 'element_diameter_m': 0.02,
                             'pitch_diameter_m': 0.3, 'contact_angle_rad': 0.2}
                            for n, s in (('A', 'work_roll'), ('B', 'backup_roll'))],
               'gear_meshes': [{'name': 'g', 'teeth': 30, 'shaft_speed_ratio_to_work_roll': 1.0}]}
        mill = bsig.MillKinematics(0.3, 0.8, gear_meshes=tuple(kin['gear_meshes']),
                                   bearings=tuple(kin['bearings']))
        seen = [e['id'] for e in bsig.source_catalogue(mill, 5.0, 0.0)
                if e['source_group'] in ('bearing', 'gear_mesh') or e['id'] == 'work_roll_2x']
        self.assertEqual(len(seen), 12)
        for sid in seen:
            self.assertTrue(bpl._mill3d_source_plain(
                {'inputs': {'kinematics': kin}}, 'order_locked_drive_or_bearing_excitation',
                {'best_match': {'id': sid}}), sid)

    def _fault(self, matches, pitch=0.85, kind='holes'):
        rows = [{'id': r.id, 'name': r.name} for r in bfault.rules_of(kind)]
        if pitch:
            rows[[r['id'] for r in rows].index('roll_hole')]['computed'] = {'rows': [
                {'pitch_m': pitch, 'exit_speed_m_s': 10.0, 'matches': matches}]}
        return bpl._mill3d_fault({'kind': kind, 'rows': rows})

    def test_holes_at_a_roll_pitch(self):
        for mid, place in (('work_roll_1x', 'work_rolls'), ('backup_roll_1x:top', 'backup_rolls'),
                           ('deflector_roll:0', 'exit_rolls'), ('ironing_roll', 'ironing'),
                           ('entry_roll:0', 'entry_rolls')):
            m = self._fault([{'id': mid, 'description': 'x', 'circumference_m': 0.848}])['marks']
            self.assertEqual((m['available'], m['cause'], m['place'], m['shape']),
                             (True, 'roll_hole', place, 'holes'))
            self.assertIn('once per turn', m['source_plain'])
        for got in (self._fault([]), self._fault([], pitch=None)):
            self.assertEqual(set(got['marks']), {'available', 'reason'})
            self.assertFalse(got['marks']['available'])
        self.assertEqual(self._fault([], pitch=None, kind='edge'), {})

    def test_the_spacing_of_the_later_kinds(self):
        for kind, cause, shape in (('thickness', 'roll_eccentricity', 'none'),
                                   ('scratch', 'dirty_roll', 'scratches'),
                                   ('spots', 'bright_roll_print', 'dots')):
            rows = [{'id': r.id, 'name': r.name} for r in bfault.rules_of(kind)]
            rows[[r['id'] for r in rows].index(cause)]['computed'] = {'rows': [
                {'pitch_m': 0.85, 'exit_speed_m_s': 10.0, 'matches': [
                    {'id': 'backup_roll_1x:top', 'description': 'x', 'circumference_m': 0.848}]}]}
            m = bpl._mill3d_fault({'kind': kind, 'rows': rows})['marks']
            self.assertEqual((m['cause'], m['place'], m['shape']), (cause, 'backup_rolls', shape))
        # spots: a spacing is asked, and so offered, for bright spots only
        spots = {'kind': 'spots', 'rows': [{'id': r.id, 'name': r.name}
                                           for r in bfault.rules_of('spots')]}
        self.assertIn('marks', bpl._mill3d_fault(spots, {'spot_look': 'bright_spots'}))
        for look in ('dark_film', None):
            self.assertEqual(bpl._mill3d_fault(spots, {'spot_look': look}), {})
        for kind in ('coil', 'wrinkle', 'matt_side', 'after_anneal', 'stuck_laps'):
            rows = [{'id': r.id, 'name': r.name} for r in bfault.rules_of(kind)]
            self.assertEqual(bpl._mill3d_fault({'kind': kind, 'rows': rows}), {}, kind)


if __name__ == '__main__':
    unittest.main()
