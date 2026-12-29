"""SPEC30 package 12: the header as fed, and the one-sided facts on the set-up result, in the band
app (no engine run).

The inputs: two questions in the add-on group "The spray nozzles", where the spray header is fed
and how much lower the pressure is at the far end, written as ``width_model.spray_header.feed``
as the engine reads it (``spray_rows.validate_feed``). They are asked on both ways in, so the
cause-finding path's counts move: 31 / 44 / 227, 29 ask-first, 14 groups, 142 group questions.
Answers -> case -> answers; a blank answer leaves every starting point's case as it was; a feed
with entered nozzle flows refused in plain words before the engine refuses it; the data sheet;
the header drawing's label. The result: from the engine-made fixtures of
``tests/fixtures/header_feed`` (the set-up worked example with the header fed at one end, fed in
the middle, or the strip off centre), the one line under the set-up table per pass (its numbers
those of ``setup_check.full_length``), the symmetric header's line (no place named), and the
thickness row's off-centre reason; the summary's revision.
"""
import copy
import gzip
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from physicroll import setup_check as scheck
from physicroll import spray_rows as bsr

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'header_feed'
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
NEW_IDS = ('spray_feed_end', 'spray_feed_fall')
_CACHE = {}


def fixture(name):
    """(result, set-up summary) of an engine-made fixture."""
    if name not in _CACHE:
        with gzip.open(FIXTURES / f'{name}.result.json.gz', 'rt', encoding='utf-8') as f:
            r = json.load(f)
        _CACHE[name] = (r, bpl.setup_summary(copy.deepcopy(r)))
    return copy.deepcopy(_CACHE[name][0]), _CACHE[name][1]


def header(way='causes'):
    p = PRESETS['example_realistic_header']
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = way
    return a, p


def build(a, p):
    return band_app.RunStore.build_case(copy.deepcopy(a), p)[0]


def refusal(a, p):
    try:
        band_app.RunStore.build_case(copy.deepcopy(a), p)
    except band_app.RequestError as exc:
        return exc.question, exc.text
    return None


def flows_preset():
    """A case file whose header gives the flow of each nozzle (positions and flow factors)."""
    c = copy.deepcopy(PRESETS['example_realistic_header']['case'])
    h = c['width_model']['spray_header']
    h['nozzle_positions_m'] = [0.048 + 0.052 * i for i in range(28)]
    h['flow_factors'] = [1.0] * 27 + [0.9]
    return bpl.file_preset(c)


def texts(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('kind', 'pass_id', 'short', 'end'):
                continue
            yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)
    elif isinstance(obj, str):
        yield obj


def plain(test, t):
    low = t.lower()
    test.assertEqual([w for w in bpl.FORBIDDEN if w in low], [], t)
    test.assertNotIn('None', t)
    test.assertNotRegex(t, r'\b[a-z]+_[a-z_]+\b', t)        # no engine token
    test.assertNotRegex(t, r'[=^]', t)                     # no formula


class Questions(unittest.TestCase):
    def test_counts_move_by_the_two_questions(self):
        """31 / 44 / 227 (35 in step 1 since issue 95), 29 ask-first, 14 groups, 142 group
        questions (225 and 140 before);
        the two questions are asked on both ways in, in "The spray nozzles"."""
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        # issue 95 then added the four history questions to step 1: 31 -> 35
        # and three ironing-roll questions to "The coil": 227 -> 230 mill questions, 142 -> 145;
        # its rank 2 the kind of fault and seven questions of holes and edge faults: 35 -> 43;
        # its rank 6 ten questions of the coil, thickness and scratches: 43 -> 53;
        # its rank 8 thirteen of spots, wrinkles, the matt side and after annealing: 53 -> 66
        # issue 101 seven of line marks, bright spots and laps that stick: 66 -> 73
        # issue 95 rank 4 the flatness target and its edge value: 230 -> 232, 145 -> 147
        # the mill modulus of the whole stand beside the housing stiffness: 232 -> 233
        self.assertEqual(counts, {'see': 73, 'rolling': 44, 'mill': 233})
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)
        self.assertEqual(len(bpl.WAYS_IN), 2)
        group = dict((g[0], g) for g in bpl.ADDON_GROUPS)['sprays']
        self.assertEqual(group[3][3:5], NEW_IDS)
        for qid in NEW_IDS:
            q = bpl.QUESTION_BY_ID[qid]
            self.assertNotIn(qid, setup_only)
            self.assertFalse(q.ask_first)
            self.assertEqual(q.unknown, 'null')
            self.assertEqual(q.step, 'mill')

    def test_the_questions(self):
        end, fall = (bpl.QUESTION_BY_ID[q] for q in NEW_IDS)
        self.assertEqual(end.key, 'width_model.spray_header.feed.end')
        self.assertEqual(fall.key, 'width_model.spray_header.feed.pressure_fall_fraction')
        self.assertEqual(end.wording, 'Where is the spray header fed?')
        self.assertEqual(fall.wording, 'How much lower is the pressure at the far end?')
        self.assertEqual([v for v, _ in end.choices], list(bsr.FEED_ENDS))
        self.assertEqual([lab for _, lab in end.choices],
                         ['At the end of nozzle 1', 'At the other end', 'In the middle',
                          'At both ends'])
        for _, lab in end.choices:                     # fits a select at 390 px
            self.assertLessEqual(len(lab), 24, lab)
        self.assertEqual(fall.unit, 'percent')
        self.assertEqual(fall.show_if, ('spray_feed_end', bsr.FEED_ENDS))
        for q in (end, fall):
            self.assertLessEqual(len(q.help.split()), 25, q.id)
            plain(self, q.full_help)
            self.assertNotIn('6.8', q.full_help)            # the reference is in the docs only


class AnswersAndCase(unittest.TestCase):
    def test_blank_is_the_case_of_before(self):
        """A blank answer of both questions gives exactly the case the answers gave without
        them (every starting point, both ways in; checked against a copy of the code before the
        package as well, see the hand back); a drop left from before is not used without an
        end."""
        for pid, p in PRESETS.items():
            for way in ('causes', 'setup'):
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = way
                if pid == 'example_machine_today':
                    # SPEC30 package 13: the one starting point fed from one end (its round
                    # trip is tests/test_band_app_machine_today.py)
                    self.assertEqual([a['values'][q] for q in NEW_IDS], ['near', 6.8])
                    continue
                for q in NEW_IDS:
                    self.assertIsNone(a['values'][q], (pid, q))
                b = copy.deepcopy(a)
                for q in NEW_IDS:
                    del b['values'][q]
                hidden = copy.deepcopy(a)
                hidden['values']['spray_feed_fall'] = 7.5
                try:
                    c1 = bpl.case_from_answers(a, p)
                except ValueError as exc:
                    for other in (b, hidden):
                        with self.assertRaises(ValueError) as cm:
                            bpl.case_from_answers(other, p)
                        self.assertEqual(str(cm.exception), str(exc))
                    continue
                for other in (b, hidden):
                    self.assertEqual(json.dumps(c1), json.dumps(bpl.case_from_answers(other, p)),
                                     (pid, way))
                sh = (c1.get('width_model') or {}).get('spray_header') or {}
                self.assertNotIn('feed', sh, (pid, way))

    def test_round_trip_every_end(self):
        for way in ('causes', 'setup'):
            for end in bsr.FEED_ENDS:
                with self.subTest(way=way, end=end):
                    a, p = header(way)
                    a['values'].update(spray_feed_end=end, spray_feed_fall=6.8)
                    c = build(a, p)
                    self.assertEqual(c['width_model']['spray_header']['feed'],
                                     {'end': end, 'pressure_fall_fraction': 0.068,
                                      'provenance': 'entered in the band app'})
                    back = bpl.answers_from_case(c)['values']
                    self.assertEqual((back['spray_feed_end'], back['spray_feed_fall']),
                                     (end, 6.8))
                    self.assertEqual(bpl.case_from_answers(bpl.answers_from_case(c) | {
                        'way_in': way}, bpl.file_preset(c))['width_model']['spray_header']['feed'],
                        c['width_model']['spray_header']['feed'])

    def test_an_opened_record_keeps_its_provenance(self):
        c = copy.deepcopy(PRESETS['example_realistic_header']['case'])
        c['width_model']['spray_header']['feed'] = {'end': 'far', 'pressure_fall_fraction': 0.05,
                                                    'provenance': 'two gauges, 4.9 and 4.6 bar'}
        fp = bpl.file_preset(c)
        a = bpl.answers_from_case(fp['case'])
        self.assertEqual((a['values']['spray_feed_end'], a['values']['spray_feed_fall']),
                         ('far', 5))
        self.assertEqual(bpl.case_from_answers(a, fp)['width_model']['spray_header']['feed'],
                         c['width_model']['spray_header']['feed'])
        a['values']['spray_feed_fall'] = 6
        self.assertEqual(bpl.case_from_answers(a, fp)['width_model']['spray_header']['feed'],
                         {'end': 'far', 'pressure_fall_fraction': 0.06,
                          'provenance': 'entered in the band app'})
        a['values'].update(spray_feed_end=None, spray_feed_fall=None)     # set back: dropped
        self.assertNotIn('feed', bpl.case_from_answers(a, fp)['width_model']['spray_header'])

    def test_refusals_in_plain_words(self):
        a, p = header()
        a['values']['spray_feed_end'] = 'near'
        self.assertEqual(refusal(a, p), (
            'spray_feed_fall', 'To use the header feed, also answer: How much lower is the '
            'pressure at the far end.'))
        for v, wrong in ((0, 'low'), (-1, 'low'), (61, 'high'), (70, 'high')):
            a['values']['spray_feed_fall'] = v
            self.assertEqual(refusal(a, p), (
                'spray_feed_fall', f'The pressure drop: {v} % is too {wrong}. Enter more than 0 and '
                'at most 60 %.'))
        a['values']['spray_feed_fall'] = 60
        self.assertIsNone(refusal(a, p))

    def test_a_feed_with_entered_flows_is_refused_first(self):
        """The engine refuses a feed with entered flow factors; the app refuses it first, on
        the question, in plain words (a header of positions with flow factors, and a header of
        blocks with a flow factor)."""
        fp = flows_preset()
        a = bpl.answers_from_case(fp['case'])
        self.assertIsNone(refusal(a, fp))              # the flows alone: as before
        a['values'].update(spray_feed_end='near', spray_feed_fall=6.8)
        self.assertEqual(refusal(a, fp), ('spray_feed_end', bpl.FEED_FLOWS_GIVEN))
        plain(self, bpl.FEED_FLOWS_GIVEN)
        c = bpl.case_from_answers(bpl.answers_from_case(fp['case']), fp)
        c['width_model']['spray_header']['feed'] = {'end': 'near', 'pressure_fall_fraction': 0.068,
                                                    'provenance': 'test'}
        with self.assertRaisesRegex(ValueError, 'not allowed together'):
            bd.validate_case(c)
        cb = copy.deepcopy(PRESETS['example_realistic_header']['case'])
        cb['width_model']['spray_header']['blocks'] = [
            {'count': 14, 'spacing_m': 0.052, 'flow_factor': 0.95},
            {'count': 14, 'spacing_m': 0.052}]
        cb['width_model']['spray_header']['first_nozzle_position_m'] = 0.048
        fb = bpl.file_preset(cb)
        a = bpl.answers_from_case(fb['case'])
        a['values'].update(spray_feed_end='far', spray_feed_fall=5)
        self.assertEqual(refusal(a, fb), ('spray_feed_end', bpl.FEED_FLOWS_GIVEN))

    def test_the_group_line_names_the_feed(self):
        a, p = header()
        a['values'].update(spray_feed_end='near', spray_feed_fall=6.8)
        st = bpl.addon_status(build(a, p))['sprays']
        self.assertIn('header fed at the end of nozzle 1', st['summary'])

    def test_data_sheet_round_trip(self):
        """The two questions are in the sheet with no code of their own and come back."""
        for way in ('causes', 'setup'):
            a, p = header(way)
            if way == 'setup':
                a['values']['product'] = 'battery_collector_foil'
                a['origins']['product'] = 'estimated'
            want = copy.deepcopy(a)
            want['values'].update(spray_feed_end='centre', spray_feed_fall=4.5)
            sheet = bs.make(way, p, a['values'].get('product'),
                            [g for g, _ in bs.group_choices(way)], want)
            rows = {r['id']: r for r in sheet['rows']}
            for q in NEW_IDS:
                self.assertIn(q, rows)
                rows[q]['value'] = want['values'][q]
            for form, data in (('xlsx', bs.to_xlsx(sheet)), ('json', bs.to_json(sheet))):
                with self.subTest(way=way, form=form):
                    rv = bs.judge(bs.read(data), a, p, way)
                    self.assertEqual(rv['look'], [])
                    got = bs.apply(a, rv, way)
                    for q in NEW_IDS:
                        self.assertEqual(got['values'][q], want['values'][q], q)
                    self.assertEqual(build(got, p)['width_model']['spray_header'],
                                     build(want, p)['width_model']['spray_header'])


class Drawing(unittest.TestCase):
    def test_the_label_of_each_end(self):
        want = {'near': ('fed here; far end −6.8 %', 1),
                'far': ('fed here; nozzle 1 end −6.8 %', 1),
                'centre': ('fed here; ends −6.8 %', 1),
                'both': ('fed here; middle −6.8 %', 2)}
        for end, (words, arrows) in want.items():
            with self.subTest(end=end):
                a, p = header()
                a['values'].update(spray_feed_end=end, spray_feed_fall=6.8)
                h = bpl.drawing_model(build(a, p))['header']
                self.assertEqual(h['feed']['words'], words)
                self.assertEqual(len(h['feed']['at_m']), arrows)
                xs = [bpl.r6(n['position_m']) for n in h['nozzles']]
                self.assertEqual(h['feed']['at_m'][0], {'near': xs[0], 'far': xs[-1],
                                                        'centre': bpl.r6((xs[0] + xs[-1]) / 2),
                                                        'both': xs[0]}[end])
                self.assertTrue(h['feed']['tip'].startswith('Fed '), h['feed']['tip'])
                plain(self, h['feed']['tip'])
                # the feed's own words do not enter the spacing label; a header the feed laid
                # out keeps its one spacing
                self.assertEqual(h['spacing_words'], 'spacing 52 mm')

    def test_no_feed_no_label(self):
        a, p = header()
        self.assertIsNone(bpl.drawing_model(build(a, p))['header']['feed'])

    def test_the_page_draws_it(self):
        self.assertIn("feed: h.feed || null", assets.APP_JS)
        self.assertIn('class="feedarrow"', assets.APP_JS)


class ResultLine(unittest.TestCase):
    def test_one_line_per_pass_from_the_full_length_block(self):
        r, s = fixture('one-sided-header')
        o = s['setup_view']['one_sided']
        self.assertEqual(o['kind'], 'one_sided')
        fl = r['setup_check']['full_length']['passes']
        self.assertEqual([x['pass_id'] for x in o['passes']],
                         [bpl.pass_id(p['label']) for p in fl])
        for x, p in zip(o['passes'], fl):
            f = p['levels']['pointwise']
            self.assertTrue(x['line'].startswith('One-sided part, not in these rows: '), x)
            self.assertIn(f'tilt for a level strip '
                          f'{bpl.js_sig(abs(f["tilt_for_level_strip_m"]) * 1e6, 2)} µm', x['line'])
            self.assertIn(scheck.q(abs(f['tilt_for_level_strip_m']), 'm'), x['tip'])
            self.assertIn('Reason: the spray header cools one side more.', x['tip'])
            self.assertTrue(x['tip'].endswith('A screening estimate, not compared with a mill.'))
        last = o['passes'][-1]
        self.assertEqual(last['line'], 'One-sided part, not in these rows: tilt for a level strip '
                                       '0.93 µm; the rolls touch with 270 kN near, 269 kN far')
        self.assertEqual(last['tip'], (
            'The full-length roll model needs 0.927 µm tilt for a level strip, and the rolls '
            'touch outside it with 270 kN near (nozzle 1 end) and 269 kN far. Reason: the spray '
            'header cools one side more. A screening estimate, not compared with a mill.'))
        self.assertEqual(o['passes'][0]['line'], 'One-sided part, not in these rows: tilt for a '
                         'level strip 0.0037 µm; the rolls do not touch outside the strip')

    def test_the_rows_keep_their_values(self):
        """Presentation only: the rows of the table are the result's own (the one-sided facts
        are not added into a row's value, status or margin)."""
        r, s = fixture('one-sided-header')
        for p, pv in zip(r['setup_check']['passes'], s['setup_view']['passes']):
            st = {x['class_id']: x['status'] for x in p['rows']}
            for g in pv['groups']:
                for row in g['rows']:
                    self.assertEqual(row['status'], st[row['class_id']])
                    self.assertNotIn('One-sided', row['tip'])

    def test_a_symmetric_header_has_none(self):
        """A header fed in the middle: the engine stores a largest mirror difference of 0.0 and
        no place; the line says there is no one-sided part and names no place."""
        r, s = fixture('centre-fed-header')
        os_ = r['width']['thermal_steady']['one_sided']
        self.assertEqual((os_['largest_mirror_difference_m'], os_['at_m']), (0.0, None))
        self.assertIsNone(r['setup_check'].get('full_length'))
        o = s['setup_view']['one_sided']
        self.assertEqual(o, {'kind': 'symmetric', 'line': bpl.NO_ONE_SIDED_LINE,
                             'tip': bpl.NO_ONE_SIDED_TIP})
        for t in texts(o):
            self.assertNotRegex(t, r'\d+(\.\d+)? ?mm\b', t)

    def test_no_line_without_a_header_entered(self):
        """A result made before this package (the committed set-up demo: no layout, no feed)
        shows nothing."""
        r = json.loads((ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json')
                       .read_text(encoding='utf-8'))
        self.assertNotIn('one_sided', (r.get('width') or {}).get('thermal_steady') or {})
        self.assertIsNone(bpl.setup_summary(r)['setup_view']['one_sided'])

    def test_off_centre(self):
        """The strip off the barrel centre: the line names that reason, and the thickness row
        says why its estimate with the rolls touching is missing (where the table shows it)."""
        r, s = fixture('off-centre')
        o = s['setup_view']['one_sided']
        self.assertEqual(o['kind'], 'one_sided')
        for x in o['passes']:
            self.assertIn('Reason: the strip runs off the barrel centre.', x['tip'])
        tags = [row['off_centre'] for p in s['setup_view']['passes'] for g in p['groups']
                for row in g['rows'] if row.get('off_centre')]
        self.assertTrue(tags)
        for t in tags:
            self.assertEqual(t['words'], 'strip off centre')
            self.assertEqual(t['tip'], scheck.OFF_CENTRE_THICKNESS_REASON[:1].upper()
                             + scheck.OFF_CENTRE_THICKNESS_REASON[1:] + '.')
        # only a thickness row of a strip off centre has the tag
        _, s1 = fixture('one-sided-header')
        self.assertFalse([row for p in s1['setup_view']['passes'] for g in p['groups']
                          for row in g['rows'] if row.get('off_centre')])

    def test_short_plain_words(self):
        for name in ('one-sided-header', 'centre-fed-header', 'off-centre'):
            _, s = fixture(name)
            v = s['setup_view']
            parts = [v['one_sided'], [row.get('off_centre') for p in v['passes']
                                      for g in p['groups'] for row in g['rows']]]
            for t in texts(parts):
                plain(self, t)
            o = v['one_sided']
            for x in o.get('passes') or [o]:
                self.assertLessEqual(len(x['line'].split()), 25, x['line'])
                self.assertLessEqual(len(x['tip'].split()), 45, x['tip'])

    def test_summary_revision_and_page(self):
        _, s = fixture('one-sided-header')
        # revision 8 here; issue 95 raised it to 9 (what changed before it started), its rank 2
        # to 10 (holes and edge faults)
        self.assertEqual(bpl.SCHEMA_REVISION, 17)
        self.assertEqual(s['schema_revision'], 17)
        self.assertIn("'physicroll.band_plain.v1': 17", assets.APP_JS)
        self.assertIn('function oneSidedHtml(v, p)', assets.APP_JS)
        self.assertIn('function offCentreTag(r)', assets.APP_JS)
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 17)                # issue 95: 9; rank 2: 10
        self.assertIn('Revision 8 (SPEC30 package 12)', schema['description'])
        check = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                            / 'band-app-check-v1.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(check['x-schema-revision'], 5)

    def test_no_new_control_or_card(self):
        """The app stays streamlined: no new result control, no new front-page card."""
        self.assertEqual(len(bpl.WAYS_IN), 2)
        self.assertFalse(re.search(r'one_sided', json.dumps(bpl.RESULT_CONTROLS)))


if __name__ == '__main__':
    unittest.main()
