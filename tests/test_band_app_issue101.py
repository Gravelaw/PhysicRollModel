"""Issue 101: the words of a plant and the causes that were missing.

A kind of its own for laps that stick before annealing; bright spots, dark lines and oil residue
among the spots; line marks among the scratches with the way to the band questions; causes of
irregular thickness and further catalogue names; lines beside the causes from numbers the tool has
(the pressure between the laps, the air film, the answer of the exit gauge).

Pinned here: every new cause has registered sources, a long and a short check; which cause leads
for cases built by hand from the research note's descriptions; the kind is offered for hard
single-sheet foil; the plant's words stand in the page's data; each computed line says it is no
limit and where its numbers come from, and changes no standing; a data sheet without the new rows is
still read. Software verification of the interface; nothing here is a claim about the physics.
"""
import json
from pathlib import Path
import re
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import band_width as bw
from physicroll import value_origin as vorigin
from tests.test_band_app_issue95_kinds import PRESETS, START, answers

ROOT = Path(__file__).resolve().parents[1]
NEW = {
    'edge': ('end_face_pattern', 'camber'),
    'thickness': ('gauge_or_control', 'pack_unequal'),
    'scratch': ('roll_scratch', 'backup_roll_line', 'grit_scratches', 'edge_line',
                'transit_fretting', 'crosswise_streak'),
    'spots': ('dirt_line', 'oil_residue', 'bright_roll_print', 'bright_film_break',
              'bright_lap_contact', 'bright_stain', 'bright_dent', 'bright_stock'),
    'wrinkle': ('entry_fold_split',), 'after_anneal': ('oil_blister',),
    'stuck_laps': ('heavy_oil', 'oil_starved', 'lap_slip_damage', 'wound_too_tight',
                   'pack_no_oil', 'edge_lock', 'cooled_on_core')}
NEW_IDS = [i for ids in NEW.values() for i in ids]
NO_LIMIT = re.compile(r'not a limit|no limit')


def case_of(pid=START, gauge=None, **values):
    """A case of a preset; ``gauge``: (entry, exit) in µm, entered by the person."""
    a = answers(pid, **values)
    if gauge:
        for q, v in zip(('entry_gauge', 'exit_gauge'), gauge):
            a['values'][q], a['origins'][q] = v, 'measured'
    return bpl.case_from_answers(a, PRESETS[pid])


def view(**kw):
    return bd.diagnose(case_of(**kw))['fault_view']


def words(t):
    return re.findall(r'\S*[A-Za-z0-9]\S*', t)


class Rows(unittest.TestCase):
    def test_every_new_cause_is_complete(self):
        known = bprod.sources()
        for kind, ids in NEW.items():
            self.assertEqual(tuple(r.id for r in bf.rules_of(kind))[-len(ids):], ids)
        for i in NEW_IDS:
            r = bf.RULE_BY_ID[i]
            with self.subTest(rule=i):
                self.assertTrue(r.sources)
                self.assertLessEqual({s for s, _ in r.sources}, set(known))
                self.assertTrue(r.check)
                short = bf.SHORT_CHECKS[i]
                self.assertLessEqual(len(words(short)), 16)
                self.assertNotEqual(short, r.check)
                # an answer another look or a "no" gives against it is said to be our reading,
                # unless the catalogues themselves tell the two apart
                if r.contradicts and i not in ('pack_no_oil', 'heavy_oil', 'wound_too_tight',
                                               'lap_slip_damage', 'pack_unequal'):
                    self.assertIn('our reading', r.note.lower())

    def test_the_note_cites_every_source(self):
        t = (ROOT / 'docs' / 'research' / 'band-screening-2026-11'
             / 'defect-names-and-gaps.md').read_text(encoding='utf-8')
        for i in NEW_IDS:
            for sid, _ in bf.RULE_BY_ID[i].sources:
                self.assertTrue(sid in t or sid == 'PG-MAK' and 'DG-MAK' in t, sid)

    def test_new_wordings_are_short(self):
        for qid in ('line_felt', 'line_edge_fixed', 'spot_is_dent', 'warm_oil', 'stuck_what',
                    'stuck_where', 'parts_cleanly', 'edge_fault_type'):
            q = bpl.QUESTION_BY_ID[qid]
            self.assertLessEqual(len(words(q.wording)), 12, q.wording)


CASES = (
    # laps that stick: a drip of machine oil; too little oil from the spray; torn patches mirrored
    # on both faces of a hard coil
    ('stuck_laps', dict(under_drip=True, parts_cleanly=True), 'heavy_oil'),
    ('stuck_laps', dict(coil_tightness='hard_wound', stuck_where='in_lane', near_core=True),
     'wound_too_tight'),
    ('stuck_laps', dict(coil_tightness='hard_wound', stuck_where='patches', mirror_image=True),
     'lap_slip_damage'),
    ('stuck_laps', dict(doubled=True, stuck_what='pack_sheets'), 'pack_no_oil'),
    ('stuck_laps', dict(stuck_where='at_edges'), 'edge_lock'),
    # bright spots
    ('spots', dict(spot_look='bright_spots', gone_after_wr_change=True), 'bright_roll_print'),
    ('spots', dict(spot_look='bright_spots', tracks_speed=True, warm_oil=True),
     'bright_film_break'),
    ('spots', dict(spot_look='bright_spots', mirror_image=True), 'bright_lap_contact'),
    ('spots', dict(spot_look='bright_spots', spot_is_dent=True), 'bright_dent'),
    ('spots', dict(spot_look='bright_spots', wipes_off=True), 'bright_stain'),
    ('spots', dict(spot_look='bright_spots', follows_mother=True), 'bright_stock'),
    ('spots', dict(spot_look='dark_line'), 'dirt_line'),
    # line marks and other names
    ('scratch', dict(line_felt=False, gone_after_wr_change=True), 'roll_scratch'),
    ('scratch', dict(line_felt=False, gone_after_wr_change=False), 'backup_roll_line'),
    ('scratch', dict(line_felt=True, scratch_look='continuous_line'), 'fixed_point'),
    ('scratch', dict(scratch_look='continuous_line', line_edge_fixed=True), 'edge_line'),
    ('scratch', dict(scratch_look='short_dull', gone_after_wr_change=True), 'grit_scratches'),
    ('scratch', dict(scratch_look='dark_patch', mirror_image=True), 'transit_fretting'),
    ('scratch', dict(scratch_look='crosswise'), 'crosswise_streak'),
    ('thickness', dict(thickness_pattern='irregular'), 'gauge_or_control'),
    ('edge', dict(edge_fault_type='end_pattern'), 'end_face_pattern'),
    ('edge', dict(edge_fault_type='camber'), 'camber'),
    ('wrinkle', dict(fold_direction='split_along'), 'entry_fold_split'),
    ('after_anneal', dict(anneal_look='blisters'), 'oil_blister'))


class Leads(unittest.TestCase):
    def test_cases_from_the_notes_descriptions(self):
        for kind, given, best in CASES:
            with self.subTest(kind=kind, given=given):
                self.assertEqual(bf.evaluate(case_of(fault_kind=kind, **given))['best_id'], best)

    def test_a_plain_case_gives_a_shortlist(self):
        for kind, given in (('stuck_laps', {}), ('spots', {'spot_look': 'bright_spots'})):
            v = view(fault_kind=kind, **given)
            self.assertEqual(len(v['rows']), len(bf.rules_of(kind)))
            self.assertTrue(any(x['standing'] != 'does_not_fit' for x in v['rows']))

    def test_another_look_rules_bright_spot_causes_out(self):
        for look, _ in bf.SPOT_LOOKS:
            v = bf.evaluate(case_of(fault_kind='spots', spot_look=look))
            for x in v['rows']:
                if x['id'].startswith('bright_'):
                    self.assertEqual(x['standing'],
                                     'fits' if look == 'bright_spots' else 'does_not_fit')

    def test_a_doubled_pack_alone_speaks_for_nothing(self):
        for kind, rid in (('stuck_laps', 'pack_no_oil'), ('thickness', 'pack_unequal')):
            for doubled, st in ((True, 'open'), (False, 'does_not_fit')):
                v = bf.evaluate(case_of(fault_kind=kind, doubled=doubled))
                self.assertEqual(next(x for x in v['rows'] if x['id'] == rid)['standing'], st)


class Offered(unittest.TestCase):
    def test_for_hard_single_sheet_battery_foil(self):
        a = answers('example_battery_foil', fault_kind='stuck_laps', stuck_where='in_lane')
        a['values']['product'] = 'battery_collector_foil'
        seen = bpl.shown_answers(a, PRESETS['example_battery_foil'])
        self.assertEqual(seen['values'].get('stuck_where'), 'in_lane')
        v = bd.diagnose(bpl.case_from_answers(a, PRESETS['example_battery_foil']))['fault_view']
        self.assertEqual((v['kind'], len(v['rows'])), ('stuck_laps', 7))
        d = bpl.QUESTION_BY_ID['fault_kind'].to_dict()
        self.assertIsNone(d['show_if'])                    # never hidden, whatever the product
        self.assertIn('stuck_laps', [x['value'] for x in d['choices']])

    def test_bright_spots_ask_their_own_questions(self):
        for look, shown in (('bright_spots', True), ('dark_film', False), (None, False)):
            a = answers(fault_kind='spots', spot_look=look, spot_is_dent=True, faces='one')
            v = bpl.shown_answers(a, PRESETS[START])['values']
            self.assertEqual(v.get('spot_is_dent') is True, shown, look)
            self.assertEqual(v.get('faces') == 'one', not shown, look)


class PlantWords(unittest.TestCase):
    def test_in_the_page_data_of_the_kinds(self):
        d = bpl.QUESTION_BY_ID['fault_kind'].to_dict()
        for kind, ws in (('bands', ('line mark', 'bright line', 'mill line')),
                         ('thickness', ('off-gauge',)), ('stuck_laps', ('sticky coil', 'blocking')),
                         ('spots', ('bright spots',))):
            for w in ws:
                self.assertIn(w, d['choice_also'][kind])

    def test_on_the_causes_that_carry_them(self):
        def carry(kind, w):
            s = bpl.plain_summary(bd.diagnose(case_of(fault_kind=kind)))
            return [r['id'] for r in s['fault_view']['rows'] if w in r.get('also_called', '')]
        self.assertEqual(carry('scratch', 'traffic marks'), ['transit_fretting'])
        self.assertEqual(carry('stuck_laps', 'sticking trace'), ['lap_slip_damage'])
        self.assertLessEqual(set(bpl.CAUSE_ALSO), set(bd.HYPOTHESIS_IDS))
        for w in ('line mark', 'bright line', 'mill line'):
            self.assertIn(w, bpl.CAUSE_ALSO['roll_surface_band'])

    # what the line above the list says: the word of the kind, or of the look (named while the
    # look is not answered, absent with another look)
    LINES = (
        (dict(fault_kind='stuck_laps'), 'Also called: sticky coil, blocking.'),
        (dict(fault_kind='thickness'), 'Also called: off-gauge.'),
        (dict(fault_kind='spots', spot_look='bright_spots'), 'Also called: bright spots.'),
        (dict(fault_kind='spots'),
         'Bright or shiny spots or patches: also called bright spots.'),
        (dict(fault_kind='spots', spot_look='dark_film'), None),
        (dict(fault_kind='scratch', scratch_look='continuous_line'),
         'Also called: line mark, bright line, mill line.'),
        (dict(fault_kind='scratch'), 'One continuous line along the strip: also called line mark, '
                                     'bright line, mill line.'),
        (dict(fault_kind='scratch', scratch_look='short_dashes'), None),
        (dict(fault_kind='holes'), None))

    def test_the_fault_s_own_words_stand_once_above_the_list(self):
        for given, line in self.LINES:
            with self.subTest(given=given):
                result = bd.diagnose(case_of(**given))
                v = bpl.plain_summary(result)['fault_view']
                self.assertEqual(v.get('also_called_line'), line)
                if line:                                   # and once in the report, no row has it
                    html = brep.render_band_report(result)
                    self.assertEqual(html.count(line), 1)
                    self.assertLess(html.index(line), html.index('<th>Cause</th>'))

    def test_a_word_belongs_to_the_fault_or_to_one_cause(self):
        for kind in bf.KIND_IDS:
            if kind == bf.BANDS:
                continue
            of_rows = [w for r in bf.rules_of(kind) if r.also for w in r.also.split(', ')]
            self.assertEqual(len(of_rows), len(set(of_rows)), kind)       # never under two rows
            of_fault = {w for k, _, ws in bf.FAULT_ALSO if k == kind for w in ws.split(', ')}
            self.assertFalse(of_fault & set(of_rows), kind)

    def test_a_line_that_cannot_be_felt_points_to_the_bands(self):
        r = bpl.QUESTION_BY_ID['fault_kind'].to_dict()['kind_routes']['scratch']
        self.assertEqual((r['to'], r['when']), ('bands', [{'question': 'line_felt',
                                                           'value': False}]))
        self.assertLessEqual(len(words(r['text'])), 20)
        self.assertEqual(view(fault_kind='scratch', line_felt=False)['route']['kind'], 'bands')
        for v in (True, None):
            self.assertNotIn('route', view(fault_kind='scratch', line_felt=v))


class Computed(unittest.TestCase):
    def lines(self, v):
        return {x['id']: x['computed'] for x in v['rows'] if x.get('computed')}

    def test_each_says_it_is_no_limit_and_where_its_numbers_come_from(self):
        for given, ids in (
                (dict(fault_kind='stuck_laps'), {'heavy_oil', 'oil_starved', 'lap_slip_damage',
                                                 'wound_too_tight'}),
                (dict(fault_kind='spots', spot_look='bright_spots'), {'bright_lap_contact'}),
                (dict(fault_kind='thickness'), {'coil_locked', 'speed_effect', 'slow_drift',
                                                'incoming'})):
            got = self.lines(view(gauge=(25.0, 15.0), **given))
            self.assertEqual(set(got), ids)
            for rid, c in got.items():
                with self.subTest(rule=rid):
                    self.assertRegex(c['note'], NO_LIMIT)
                    if rid != 'heavy_oil':                 # the gauge alone, entered here
                        self.assertIn('from the typical mill\'s values, not yours',
                                      ' '.join(c['lines']))

    def test_pressure_between_the_laps(self):
        case = bd.validate_case(case_of(gauge=(25.0, 15.0), fault_kind='stuck_laps'))
        x = bw.laps_beside_fault(case)
        self.assertEqual(x['status'], 'COMPUTED')
        self.assertGreater(x['core_pressure_pa'], x['body_pressure_pa'])
        line = ' '.join(bf.lap_pressure(x, case)['lines'])
        self.assertIn('MPa in the body of the coil', line)
        self.assertIn('of the strip\'s yield stress', line)
        thick = bd.validate_case(case_of(fault_kind='stuck_laps'))          # 30 µm
        self.assertEqual(bf.lap_pressure(bw.laps_beside_fault(thick), thick)['lines'], [
            'The published coil data covers 9 to 20 µm: if the coil with the fault is in that '
            'range, enter its gauge in step 2 to see the pressure between the laps.'])

    def test_the_speed_line_carries_the_warning(self):
        got = self.lines(view(fault_kind='thickness'))
        for rid in ('speed_effect', 'slow_drift'):
            self.assertIn('not fitted to any mill', ' '.join(got[rid]['lines']))
        self.assertIn('thinner', got['speed_effect']['lines'][0])

    def test_no_line_changes_a_standing(self):
        for given in (dict(fault_kind='stuck_laps', stuck_where='in_lane'),
                      dict(fault_kind='spots', spot_look='bright_spots'),
                      dict(fault_kind='thickness', thickness_pattern='drift')):
            case = case_of(gauge=(25.0, 15.0), **given)
            a, b = bd.diagnose(case)['fault_view'], bf.evaluate(bd.validate_case(case))
            self.assertEqual([(x['id'], x['standing']) for x in a['rows']],
                             [(x['id'], x['standing']) for x in b['rows']])

    def test_the_others_never_ask_for_them(self):
        with mock.patch.object(bw, 'laps_beside_fault', side_effect=AssertionError), \
                mock.patch.object(bd, '_gauge_beside_fault', side_effect=AssertionError):
            for kind in ('holes', 'edge', 'coil', 'scratch', 'spots', 'wrinkle', 'matt_side',
                         'after_anneal'):
                bd.diagnose(case_of(fault_kind=kind))


class Sheet(unittest.TestCase):
    def test_new_rows_and_an_older_sheet(self):
        sheet = bs.make('causes', PRESETS[START], None, [], answers(fault_kind='scratch'),
                        tool_version='t', made='2026-12-22')
        rows = {r['id']: r for r in sheet['rows']}
        self.assertIn('line_felt', rows)
        rows['fault_kind']['value'], rows['scratch_look']['value'] = 'scratch', 'short_dashes'
        old = dict(sheet, rows=[r for r in sheet['rows']
                                if r['id'] not in ('line_felt', 'line_edge_fixed')])
        for data in (bs.to_json(old), bs.to_xlsx(old)):
            got = bs.judge(bs.read(data), answers(), PRESETS[START], 'causes')
            acc = {x['id']: x['value'] for x in got['accepted']}
            self.assertEqual((acc['fault_kind'], acc['scratch_look']), ('scratch', 'short_dashes'))
            self.assertNotIn('line_felt', acc)
            self.assertEqual(got['look'], [])

    def test_an_answer_not_asked_for_that_look_is_kept_aside(self):
        sheet = bs.make('causes', PRESETS[START], None, [], answers(fault_kind='spots'),
                        tool_version='t', made='2026-12-22')
        rows = {r['id']: r for r in sheet['rows']}
        self.assertIn('only if', rows['spot_is_dent']['only_if'])
        rows['fault_kind']['value'] = 'spots'
        rows['spot_look']['value'], rows['spot_is_dent']['value'] = 'dark_film', True
        got = bs.judge(bs.read(bs.to_json(sheet)), answers(), PRESETS[START], 'causes')
        self.assertIn('spot_is_dent', [x['id'] for x in got['unused']])
        self.assertNotIn('spot_is_dent', [x['id'] for x in got['accepted']])


class Listed(unittest.TestCase):
    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue101')
        self.assertLess(i, t.index('&\n', i))
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])      # in a run, not behind its end

    def test_schemas_name_the_kind(self):
        for name in ('summary', 'run', 'runs'):
            t = (ROOT / 'physicroll' / '_resources' / 'schemas'
                 / f'band-app-{name}-v1.schema.json').read_text(encoding='utf-8')
            self.assertIn('"stuck_laps"', json.dumps(json.loads(t)))


if __name__ == '__main__':
    unittest.main()
