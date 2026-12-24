"""SPEC28 package 7b: the data sheet for the shopfloor (``physicroll.band_sheet``), without the
app's server and without the engine.

The round trip of 7b.6 (every starting point and worked example of both ways in: make the sheet,
fill "Your value" by script from that example's own answers, write the workbook and the JSON,
read them back, apply: the answers and the built case equal answering in the app, origin marks
included), each tolerance and each refusal of 7b.4, and the fixtures of
``tests/fixtures/sheets/`` (``make_fixtures.py`` says which are synthetic and which LibreOffice
saved). Standard library only. Software verification of the reader and writer; nothing here
says anything about the physics.
"""
import copy
import html
import io
import json
from pathlib import Path
import random
import unittest
from unittest import mock
import zipfile

from physicroll import band_app
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'sheets'
EXAMPLES = band_app.load_worked_examples()
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
PRODUCT = 'battery_collector_foil'


def check_of(preset):
    """The app's check (``RunStore.build_case``): (question, text) of a refusal, or None."""
    def check(answers):
        try:
            band_app.RunStore.build_case(answers, preset)
        except band_app.RequestError as exc:
            return (exc.question or '', exc.text)
        return None
    return check


def build(answers, preset):
    return band_app.RunStore.build_case(copy.deepcopy(answers), preset)[0]


def own_answers(pid, way):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = way
    if way == 'setup' and not a['values'].get('product'):
        a['values']['product'] = PRODUCT
        a['origins']['product'] = 'estimated'
    return a


def fill(sheet, answers):
    """Fill "Your value" from the answers as a person would: every value they gave (an origin
    other than the starting point's), with its origin mark; the rest left empty."""
    vals, ors = answers['values'], answers['origins']
    filled = []
    for r in sheet['rows']:
        q = bs.QALL[r['id']]
        v = vals.get(r['id'])
        if v is None or (q.origin_tracked and ors.get(r['id'], 'preset') == 'preset'):
            continue
        if q.kind == 'list':
            if not v:
                continue
            r['values'] = [dict(it) for it in v] + [{} for _ in range(bs.EXTRA_ITEMS)]
            r['items'] = len(r['values'])
        else:
            r['value'] = v
        if q.origin_tracked:
            r['origin'] = ors.get(r['id'])
        filled.append(r['id'])
    return filled


def ways():
    for pid, p in PRESETS.items():
        for way in ('causes', 'setup'):
            if p.get('way_in') in (None, way):
                yield pid, way


def sheet_of(way, pid='foil_mill', groups=(), answers=None, product=None):
    return bs.make(way, PRESETS[pid], product, list(groups), answers or {'values': {}},
                   tool_version='physicroll test', made='2026-12-06')


def review(data, way='causes', pid='foil_mill', answers=None):
    p = PRESETS[pid]
    a = answers or dict(bpl.answers_from_case(p['case']), way_in=way)
    return bs.judge(bs.read(data), a, p, way, check=check_of(p))


def row(sheet, qid):
    return next(r for r in sheet['rows'] if r['id'] == qid)


def one(rv, qid):
    for key in ('accepted', 'look', 'unused'):
        for x in rv[key]:
            if x['id'] == qid:
                return key, x
    return None, None


def with_values(way='causes', pid='foil_mill', values=None, origins=None, groups=(),
                answers=None):
    sheet = sheet_of(way, pid, groups, answers)
    for qid, v in (values or {}).items():
        row(sheet, qid)['value'] = v
        if origins and qid in origins:
            row(sheet, qid)['origin'] = origins[qid]
    return sheet


class RoundTrip(unittest.TestCase):
    """7b.6 round trip: every starting point and worked example of both ways in."""

    def test_round_trip_every_starting_point_both_forms(self):
        n = 0
        for pid, way in ways():
            p = PRESETS[pid]
            a = own_answers(pid, way)
            # one value changed and measured, so origin marks are carried, not only defaults
            if isinstance(a['values'].get('exit_speed'), (int, float)):
                a['values']['exit_speed'] = a['values']['exit_speed'] + 10
                a['origins']['exit_speed'] = 'measured'
            want = build(a, p)
            sheet = bs.make(way, p, a['values'].get('product'),
                            [g for g, _ in bs.group_choices(way)], a)
            filled = fill(sheet, a)
            # the form before the sheet: the starting point's answers without the values the
            # sheet holds (what a person sees on the page)
            base = copy.deepcopy(a)
            for k in filled:
                base['values'][k] = copy.deepcopy(bpl.answers_from_case(p['case'])['values']
                                                  .get(k)) if bs.QALL[k].origin_tracked \
                    else None
                base['origins'].pop(k, None)
            for form, data in (('xlsx', bs.to_xlsx(sheet)), ('json', bs.to_json(sheet))):
                with self.subTest(preset=pid, way=way, form=form):
                    rv = bs.judge(bs.read(data), base, p, way, check=check_of(p))
                    self.assertEqual(rv['look'], [])
                    self.assertEqual(rv['unused'], [])
                    self.assertEqual(sorted(x['id'] for x in rv['accepted']), sorted(filled))
                    got = bs.apply(base, rv, way)
                    for k in filled:
                        self.assertEqual(got['values'][k], a['values'][k], k)
                        if bs.QALL[k].origin_tracked:
                            self.assertEqual(got['origins'][k], a['origins'][k], k)
                    self.assertEqual(build(got, p), want)
                    n += 1
        self.assertGreaterEqual(n, 2 * 14)

    def test_round_trip_other_backup_roll(self):
        """SPEC30 package 10: the other backup roll's diameter (no sheet code; the sheet reads
        ``QUESTIONS``) goes through the sheet and back; the built case carries the roll set."""
        for pid, way in (('example_realistic_header', 'causes'), ('example_setup_check', 'setup'),
                         ('foil_mill', 'causes')):
            p = PRESETS[pid]
            a = own_answers(pid, way)
            a['values']['bur_diameter_other'] = 720
            want = build(a, p)
            self.assertEqual(want['roll_set']['backup_roll_diameters_m'], [0.75, 0.72])
            sheet = bs.make(way, p, a['values'].get('product'),
                            [g for g, _ in bs.group_choices(way)], a)
            self.assertIn('bur_diameter_other', [r['id'] for r in sheet['rows']])
            filled = fill(sheet, a)
            self.assertIn('bur_diameter_other', filled)
            base = copy.deepcopy(a)
            for k in filled:
                base['values'][k] = copy.deepcopy(bpl.answers_from_case(p['case'])['values']
                                                  .get(k)) if bs.QALL[k].origin_tracked \
                    else None
                base['origins'].pop(k, None)
            for form, data in (('xlsx', bs.to_xlsx(sheet)), ('json', bs.to_json(sheet))):
                with self.subTest(preset=pid, way=way, form=form):
                    rv = bs.judge(bs.read(data), base, p, way, check=check_of(p))
                    self.assertEqual(rv['look'], [])
                    self.assertEqual(rv['unused'], [])
                    got = bs.apply(base, rv, way)
                    self.assertEqual(got['values']['bur_diameter_other'], 720)
                    self.assertEqual(build(got, p), want)

    def test_question_counts_follow_the_form(self):
        sheet = sheet_of('causes', groups=[g for g, _ in bs.group_choices('causes')])
        by = {}
        for r in sheet['rows']:
            by[r['sheet']] = by.get(r['sheet'], 0) + 1
        # the pinned counts (31 / 44 / 227) less the one question the form shows as a view;
        # issue 65 added the mill stiffness of the gap-mode choice (222 -> 223); SPEC30
        # package 10 the other backup roll's diameter (223 -> 224); SPEC30 package 12 where the
        # spray header is fed and its pressure drop (224 -> 226); issue 95 the four history
        # questions of step 1 (31 -> 35)
        # and the ironing roll's diameter, surface and cover modulus (226 -> 229); its rank 2
        # the kind of fault and the seven questions of holes and edge faults (35 -> 43); its
        # rank 6 ten of the coil, thickness and scratches (43 -> 53); its rank 8 thirteen of
        # spots, wrinkles, the matt side and after annealing (53 -> 66); its
        # rank 4 the flatness target and how loose its edges are (229 -> 231); the mill modulus of the whole
        # stand beside the housing stiffness (231 -> 232)
        self.assertEqual(by, {'What do you see': 73, 'What are you rolling': 44,
                              'Your mill': 232})
        self.assertNotIn('blocked_nozzles', [r['id'] for r in sheet['rows']])
        self.assertEqual(len(bs.group_choices('causes')), 14)
        # SPEC30 package 11: the set-up fold "Between the passes" (18 -> 19)
        self.assertEqual(len(bs.group_choices('setup')), 19)
        setup = sheet_of('setup')
        self.assertFalse([r for r in setup['rows'] if r['sheet'] == 'What do you see'])
        self.assertIn('recipe_mode', [r['id'] for r in setup['rows']])
        self.assertNotIn('recipe_stock', [r['id'] for r in setup['rows']])     # O31
        prop = sheet_of('setup', answers={'values': {'recipe_mode': 'propose'}})
        self.assertIn('recipe_stock', [r['id'] for r in prop['rows']])
        self.assertIn('recipe_max_reduction', [r['id'] for r in prop['rows']])

    def test_defaults_and_their_sources(self):
        sheet = sheet_of('setup', 'example_setup_check', product=PRODUCT)
        ex = row(sheet, 'exit_speed')
        self.assertTrue(ex['default'].endswith('m/min'))
        self.assertIn('typical value of the starting point: Worked example', ex['default_source'])
        self.assertEqual(row(sheet, 'disturbance_friction')['default'], 'none')
        self.assertIn('treats it as not known', row(sheet, 'disturbance_friction')
                      ['default_source'])
        causes = sheet_of('causes', groups=['grinder_report'])
        self.assertEqual(row(causes, 'band_positions')['default_source'], 'none: an empty list')
        self.assertIn('only if', row(sheet_of('causes'), 'tome_scale')['only_if'])
        self.assertIn('only for stripes along the strip',
                      row(sheet_of('causes'), 'band_positions')['only_if'])
        trans = sheet_of('causes', answers={'values': {'orientation': 'transverse'}})
        self.assertNotIn('band_positions', [r['id'] for r in trans['rows']])
        lit = sheet_of('causes', product=PRODUCT)
        self.assertTrue(any('literature value for' in r['default_source'] and 'to confirm'
                            in r['default_source'] for r in lit['rows']))
        route = row(sheet, 'route')
        start = len(bpl.answers_from_case(PRESETS['example_setup_check']['case'])['values']
                    ['route'])
        self.assertEqual(route['items'], start + bs.EXTRA_ITEMS)

    def test_head_names_no_one(self):
        sheet = sheet_of('setup', 'example_setup_check', product=PRODUCT)
        data = json.loads(bs.to_json(sheet))
        self.assertEqual(set(data) - {'rows'}, {'sheet', 'tool_version', 'made', 'way_in',
                                                 'preset', 'product', 'case_name', 'how_to'})
        self.assertEqual(data['sheet'], bs.FORMAT)
        self.assertEqual(len(data['how_to']), 5)
        self.assertIsNone(data['case_name'])


class Workbook(unittest.TestCase):
    """The workbook's parts and features (O27)."""

    @classmethod
    def setUpClass(cls):
        cls.data = bs.to_xlsx(sheet_of('setup', 'example_setup_check', ['coil_run'],
                                       product=PRODUCT))
        cls.z = zipfile.ZipFile(io.BytesIO(cls.data))

    def test_parts_and_no_formula_macro_or_link(self):
        names = set(self.z.namelist())
        self.assertLessEqual({'[Content_Types].xml', '_rels/.rels', 'xl/workbook.xml',
                              'xl/_rels/workbook.xml.rels', 'xl/styles.xml',
                              'xl/worksheets/sheet1.xml'}, names)
        text = ''.join(self.z.read(n).decode('utf-8') for n in names)
        for bad in ('<f>', 'vbaProject', 'externalLink', 'conditionalFormatting', 'sharedStrings'):
            self.assertNotIn(bad, text)
        self.assertEqual(bs.to_xlsx(sheet_of('setup', 'example_setup_check', ['coil_run'],
                                             product=PRODUCT)), self.data, 'not reproducible')

    def test_sheets_frozen_header_protection_and_drop_downs(self):
        wb = self.z.read('xl/workbook.xml').decode('utf-8')
        for name in ('About', 'What are you rolling', 'Your mill', 'Lists'):
            self.assertIn(f'name="{name}"', wb)
        self.assertNotIn('?', wb.split('<sheets>')[1])
        step = html.unescape(self.z.read('xl/worksheets/sheet2.xml').decode('utf-8'))
        self.assertIn('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" '
                      'state="frozen"/>', step)
        self.assertIn('<cols>', step)
        self.assertIn('<sheetProtection sheet="1"', step)
        self.assertNotIn('password', step.lower())
        self.assertIn('<formula1>"measured,estimated"</formula1>', step)
        self.assertIn('<formula1>"yes,no"</formula1>', html.unescape(self.z.read(
            'xl/worksheets/sheet3.xml').decode('utf-8')))
        # a choice list too long or with commas is written on "About" and referenced
        self.assertIn("<formula1>'About'!$", step)
        styles = self.z.read('xl/styles.xml').decode('utf-8')
        self.assertIn('<protection locked="0"/>', styles)
        self.assertIn('numFmtId="49"', styles)         # value cells formatted as text

    def test_value_columns_unlocked_others_locked(self):
        step = self.z.read('xl/worksheets/sheet2.xml').decode('utf-8')
        self.assertRegex(step, r'<c r="C\d+" s="%d"/>' % bs.S_VALUE)
        self.assertRegex(step, r'<c r="E\d+" s="%d"/>' % bs.S_VALUE)
        self.assertNotRegex(step, r'<c r="[ABDFGHI]\d+" s="%d"' % bs.S_VALUE)


class Tolerances(unittest.TestCase):
    """7b.3: what is read, each a test."""

    def test_numbers_as_text_decimal_comma_and_ambiguous_comma(self):
        rv = review(bs.to_xlsx(with_values(values={'exit_speed': '780', 'friction': '0,03',
                                                   'strip_width': '1,500'})))
        self.assertEqual(one(rv, 'exit_speed')[1]['value'], 780)
        self.assertEqual(one(rv, 'friction')[1]['value'], 0.03)
        key, x = one(rv, 'strip_width')
        self.assertEqual(key, 'look')
        self.assertIn('could be 1.500 or 1500', x['reason'])

    def test_unit_in_the_cell_same_and_other(self):
        rv = review(bs.to_xlsx(with_values(values={'exit_speed': '700 m/min',
                                                   'wr_diameter': '0.27 m'})))
        self.assertEqual(one(rv, 'exit_speed')[1]['value'], 700)
        key, x = one(rv, 'wr_diameter')
        self.assertEqual((key, x['status']), ('look', 'unit'))
        self.assertEqual(x['reason'], 'you wrote m, but this row is in mm. Write the value in mm.')

    def test_out_of_range_and_not_understood(self):
        rv = review(bs.to_xlsx(with_values(values={'exit_speed': '24000',
                                                   'entry_tension': 'about 40'})))
        key, x = one(rv, 'exit_speed')
        self.assertEqual((key, x['status']), ('look', 'out_of_range'))
        self.assertEqual(x['reason'],
                         '24\u00a0000 m/min is too high. Enter up to 12\u00a0000 m/min.')
        key, x = one(rv, 'entry_tension')
        self.assertEqual((key, x['status'], x['reason']),
                         ('look', 'not_understood', bs.WRITE_NUMBER))

    def test_choice_by_label_and_by_value_and_yes_no_forms(self):
        lab = dict(bpl.QUESTION_BY_ID['continuity'].choices)['intermittent']
        for text, want in ((lab, 'intermittent'), ('continuous', 'continuous'),
                           ('  BOTH ', 'both')):
            rv = review(bs.to_json(with_values(values={'continuity': text})))
            self.assertEqual(one(rv, 'continuity')[1]['value'], want, text)
        for text, want in (('yes', True), ('No', False), ('y', True), ('n', False), ('1', True),
                           ('0', False), ('TRUE', True)):
            rv = review(bs.to_xlsx(with_values(values={'positions_repeat': text})))
            self.assertEqual(one(rv, 'positions_repeat')[1]['value'], want, text)
        rv = review(bs.to_xlsx(with_values(values={'positions_repeat': 'perhaps'})))
        self.assertEqual(one(rv, 'positions_repeat')[0], 'look')

    def test_origin_marks(self):
        rv = review(bs.to_xlsx(with_values(values={'exit_speed': '700', 'wr_diameter': '270',
                                                   'friction': '0.03'},
                                           origins={'exit_speed': 'measured',
                                                    'wr_diameter': 'Estimated'})))
        self.assertEqual(one(rv, 'exit_speed')[1]['origin'], 'measured')
        self.assertEqual(one(rv, 'wr_diameter')[1]['origin'], 'estimated')
        self.assertEqual(one(rv, 'friction')[1]['origin'], 'estimated')     # empty: estimated

    def test_list_rows_with_gaps_and_a_missing_needed_field(self):
        sheet = sheet_of('causes', 'example_thin_gauge_chatter')
        r = row(sheet, 'pitch_observations')
        r['values'][0] = {'exit_speed_m_s': '300', 'pitch_m': '12'}
        r['values'][2] = {'exit_speed_m_s': '600', 'pitch_m': '24'}
        r['origin'] = None
        rv = review(bs.to_xlsx(sheet), pid='example_thin_gauge_chatter')
        key, x = one(rv, 'pitch_observations')
        self.assertEqual(key, 'accepted')
        self.assertEqual(x['value'], [{'exit_speed_m_s': 300, 'pitch_m': 12},
                                      {'exit_speed_m_s': 600, 'pitch_m': 24}])
        r['values'][1] = {'exit_speed_m_s': '450'}
        rv = review(bs.to_json(sheet), pid='example_thin_gauge_chatter')
        key, x = one(rv, 'pitch_observations')
        self.assertEqual(key, 'look')
        self.assertIn('entry 2', x['reason'])
        self.assertIn('Fill it in, or leave the whole entry empty', x['reason'])

    def test_reordered_rows_extra_columns_blank_rows_other_sheets(self):
        rv = review((FIXTURES / 'synthetic_excel_like.xlsx').read_bytes())
        acc = {x['id']: x for x in rv['accepted']}
        self.assertEqual(acc['exit_speed']['value'], 780)          # scientific notation
        self.assertEqual(acc['exit_speed']['origin'], 'measured')
        self.assertEqual(acc['mill_modulus']['value'], 4.5)
        self.assertEqual(acc['mill_modulus']['origin'], 'measured')
        self.assertEqual(acc['strip_width']['value'], 1250)        # inline string "1 250"
        self.assertEqual(acc['orientation']['value'], 'longitudinal')   # rich-text runs
        self.assertIs(acc['positions_repeat']['value'], True)       # a boolean cell
        self.assertEqual(acc['continuity']['value'], 'continuous')
        self.assertEqual(acc['wr_diameter']['value'], 270)          # type str
        self.assertEqual(acc['friction']['value'], 0.03)
        self.assertEqual(acc['band_positions']['value'], [400, 900])
        self.assertEqual(rv['case_name'], 'coil 4711')
        look = {x['id']: x['reason'] for x in rv['look']}
        self.assertEqual(look['entry_gauge'], 'a formula: type the value instead')
        self.assertIn('turned this into a date', look['exit_gauge'])
        self.assertEqual(rv['unused'], [])

    def test_unknown_id_and_not_for_this_way_in(self):
        data = json.loads(bs.to_json(sheet_of('causes')))
        data['rows'].append({'id': 'old_question', 'value': '3'})
        data['rows'].append({'id': 'route.2.no_such_field', 'value': '3'})
        data['rows'].append({'id': 'disturbance_friction', 'value': '5'})
        rv = review(json.dumps(data).encode())
        self.assertEqual(one(rv, 'old_question')[1]['status'], 'unknown_id')
        self.assertEqual(one(rv, 'route.2.no_such_field')[1]['status'], 'unknown_id')
        self.assertEqual(one(rv, 'disturbance_friction')[1]['status'], 'not_for_way')
        setup = json.loads(bs.to_json(sheet_of('setup', product=PRODUCT)))
        setup['rows'].append({'id': 'band_width', 'value': '12'})
        a = own_answers('foil_mill', 'setup')
        rv = review(json.dumps(setup).encode(), 'setup', answers=a)
        self.assertEqual(one(rv, 'band_width')[1]['status'], 'not_for_way')

    def test_the_same_id_twice(self):
        data = json.loads(bs.to_json(with_values(values={'exit_speed': '700'})))
        data['rows'].append({'id': 'exit_speed', 'value': '710'})
        rv = review(json.dumps(data).encode())
        twice = [x for x in rv['look'] if x['id'] == 'exit_speed']
        self.assertEqual([x['value_text'] for x in twice], ['700', '710'])
        self.assertIn('appears twice', twice[0]['reason'])
        self.assertEqual(one(rv, 'exit_speed')[0], 'look')

    def test_a_question_the_other_answers_hide(self):
        a = dict(bpl.answers_from_case(PRESETS['foil_mill']['case']), way_in='causes')
        a['values']['hardening_law'] = 'power'
        rv = review(bs.to_xlsx(with_values(values={'tome_scale': '10'})), answers=a)
        key, x = one(rv, 'tome_scale')
        self.assertEqual((key, x['status']), ('unused', 'hidden'))
        self.assertIn('kept aside, not applied', x['reason'])
        rv = review(bs.to_xlsx(with_values(values={'orientation': 'transverse',
                                                   'band_positions': '400'})))
        self.assertEqual(one(rv, 'band_positions')[1]['status'], 'hidden')
        self.assertEqual(one(rv, 'orientation')[0], 'accepted')

    def test_a_sheet_of_another_starting_point(self):
        data = bs.to_xlsx(with_values('causes', 'foil_mill', values={'exit_speed': '700'}))
        rv = review(data, pid='example_battery_foil')
        self.assertEqual(rv['made_for'], 'This sheet was made for Typical foil mill; you are on '
                                         'Worked example: battery foil.')
        self.assertEqual(one(rv, 'exit_speed')[0], 'accepted')
        self.assertIsNone(review(data)['made_for'])
        setup = bs.to_json(sheet_of('setup', product=PRODUCT))
        rv = review(setup)
        self.assertIn('This sheet was made for "Check a set-up"', rv['made_for'])

    def test_a_value_the_check_refuses_needs_a_look(self):
        rv = review(bs.to_xlsx(with_values(values={'entry_gauge': '20', 'exit_gauge': '30'})))
        # 20 -> 30 µm cannot be rolled; the entry gauge alone is also thinner than the form's
        # exit gauge, so both need a look and neither is applied
        bad = {x['id']: x for x in rv['look']}
        self.assertEqual(set(bad), {'entry_gauge', 'exit_gauge'})
        self.assertEqual(bad['exit_gauge']['status'], 'out_of_range')
        self.assertIn('is not below the entry gauge', bad['exit_gauge']['reason'])
        a = bs.apply(dict(bpl.answers_from_case(PRESETS['foil_mill']['case']),
                          way_in='causes'), rv, 'causes')
        self.assertIsNone(check_of(PRESETS['foil_mill'])(a))

    def test_another_format_name_and_not_a_sheet(self):
        data = json.loads(bs.to_json(sheet_of('causes')))
        data['sheet'] = 'physicroll.band_sheet.v2'
        with self.assertRaisesRegex(bs.SheetError, 'another version of the tool; get a new'):
            bs.read_json(json.dumps(data).encode())
        z = zipfile.ZipFile(io.BytesIO(bs.to_xlsx(sheet_of('causes'))))
        parts = {n: z.read(n) for n in z.namelist()}
        parts['xl/worksheets/sheet1.xml'] = parts['xl/worksheets/sheet1.xml'].replace(
            bs.FORMAT.encode(), b'physicroll.band_sheet.v2')
        with self.assertRaisesRegex(bs.SheetError, 'another version'):
            review(zipped(parts))
        for junk in (b'{"rows": 3}', b'not json at all', b'PK\x03\x04 broken zip'):
            with self.assertRaisesRegex(bs.SheetError, 'not a data sheet'):
                review(junk)


def zipped(parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in parts.items():
            z.writestr(n, d)
    return buf.getvalue()


def good_parts():
    z = zipfile.ZipFile(io.BytesIO(bs.to_xlsx(sheet_of('causes'))))
    return {n: z.read(n) for n in z.namelist()}


class Refusals(unittest.TestCase):
    """7b.4: a file is data. Each rule refuses, with its words."""

    def test_macro_workbooks_are_read_for_their_values_only(self):
        """Owner's word of 2026-12-22: a filled sheet saved macro-enabled (.xlsm) must upload.
        The reader takes the cell values as from a plain workbook, never opens the macro part,
        and says so in a note; a plain workbook carries no note."""
        plain = bs.read(zipped(good_parts()))
        self.assertNotIn('note', plain)
        parts = good_parts()
        parts['[Content_Types].xml'] = parts['[Content_Types].xml'].replace(
            b'sheet.main+xml', b'sheet.macroEnabled.main+xml')
        parts['xl/vbaProject.bin'] = b'\xd0\xcf\x11\xe0 not read by the app'
        out = bs.read(zipped(parts))
        self.assertEqual(out['note'], bs.MACRO_NOTE)
        self.assertIn('ran nothing', bs.MACRO_NOTE)
        self.assertEqual(out['rows'], plain['rows'])
        # the committed fixture, a data sheet saved macro-enabled, is read the same way
        other = bs.read((FIXTURES / 'synthetic_macro.xlsm').read_bytes())
        self.assertEqual(other['note'], bs.MACRO_NOTE)

    def test_doctype_refused_before_parsing(self):
        with self.assertRaisesRegex(bs.SheetError, 'document type declaration'):
            bs.read((FIXTURES / 'synthetic_doctype.xlsx').read_bytes())
        parts = good_parts()
        parts['xl/worksheets/sheet2.xml'] = parts['xl/worksheets/sheet2.xml'].replace(
            b'<worksheet ', b'<!doctype x SYSTEM "file:///etc/passwd">\n<worksheet ', 1)
        with self.assertRaisesRegex(bs.SheetError, 'document type declaration'):
            bs.read(zipped(parts))

    def test_external_and_unlisted_parts_never_opened(self):
        parts = good_parts()
        parts['xl/externalLinks/externalLink1.xml'] = b'<!DOCTYPE x [<!ENTITY a "b">]><x/>'
        parts['xl/externalLinks/_rels/externalLink1.xml.rels'] = b'<!DOCTYPE y><y/>'
        self.assertEqual(bs.read(zipped(parts))['rows'], bs.read(zipped(good_parts()))['rows'])

    def test_zip_bomb_and_part_limits(self):
        with self.assertRaisesRegex(bs.SheetError, 'expands more than a hundredfold'):
            bs.read((FIXTURES / 'synthetic_zip_bomb.xlsx').read_bytes())
        parts = good_parts()
        parts['xl/media/big.bin.xml'] = b'0' * (6 * 1024 * 1024)
        with self.assertRaisesRegex(bs.SheetError, 'larger than 5 MB'):
            bs.read(zipped(parts))
        parts = good_parts()
        for i in range(bs.ZIP_MAX_PARTS):
            parts[f'xl/extra/part{i}.xml'] = b'<a/>'
        with self.assertRaisesRegex(bs.SheetError, 'more than 50 parts'):
            bs.read(zipped(parts))
        parts = good_parts()
        rnd = random.Random(7)
        block = bytes(rnd.getrandbits(8) for _ in range(20000))
        for i in range(3):
            parts[f'xl/extra/p{i}.xml'] = block * 20            # 400 000 bytes, ratio ~20
        with mock.patch.object(bs, 'ZIP_MAX_TOTAL', 1_000_000):
            with self.assertRaisesRegex(bs.SheetError, 'unpacks to more than 20 MB'):
                bs.read(zipped(parts))
        self.assertTrue(bs.read(zipped(parts))['rows'])         # within the real limit

    def test_row_and_cell_limits(self):
        sheet = sheet_of('causes')
        rows = ''.join(f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>x</t></is></c></row>'
                       for i in range(1, bs.MAX_ROWS + 2))
        parts = good_parts()
        parts['xl/worksheets/sheet3.xml'] = (
            f'<worksheet xmlns="{bs.NS}"><sheetData>{rows}</sheetData></worksheet>').encode()
        with self.assertRaisesRegex(bs.SheetError, 'more than 3 000 rows'):
            bs.read(zipped(parts))
        row(sheet, 'alloy')['value'] = 'x' * (bs.MAX_CELL + 1)
        rv = review(bs.to_xlsx(sheet))
        self.assertEqual(one(rv, 'alloy')[1]['reason'], 'longer than 500 characters. Write a shorter answer.')
        rv = review(bs.to_json(sheet))
        self.assertEqual(one(rv, 'alloy')[1]['reason'], 'longer than 500 characters. Write a shorter answer.')

    def test_json_size_and_depth(self):
        data = json.loads(bs.to_json(sheet_of('causes')))
        data['padding'] = 'x' * bs.MAX_FILE_BYTES
        with self.assertRaisesRegex(bs.SheetError, 'normally far smaller'):
            bs.read_json(json.dumps(data).encode())
        deep = json.loads(bs.to_json(sheet_of('causes')))
        deep['rows'][0]['value'] = [[[[[1]]]]]
        with self.assertRaisesRegex(bs.SheetError, 'deeper than 6 levels'):
            bs.read_json(json.dumps(deep).encode())
        with self.assertRaisesRegex(bs.SheetError, 'deeper than 6 levels'):
            bs.read_json(b'[' * 100000 + b']' * 100000)
        self.assertEqual(bs._depth('{"a": "[[[[[[[[[["}'), 1)     # brackets in text ignored

    def test_workbook_size(self):
        with self.assertRaisesRegex(bs.SheetError, 'normally far smaller'):
            bs.read_xlsx(b'PK' + b'0' * bs.MAX_FILE_BYTES)


class SpreadsheetPrograms(unittest.TestCase):
    """Workbooks saved by spreadsheet programs (``tests/fixtures/sheets``)."""

    def test_libreoffice_saved_workbook(self):
        data = (FIXTURES / 'libreoffice_saved_setup.xlsx').read_bytes()
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertIn('xl/sharedStrings.xml', names)       # LibreOffice moved the strings
        a = own_answers('example_setup_check', 'setup')
        rv = review(data, 'setup', 'example_setup_check', a)
        acc = {x['id']: x for x in rv['accepted']}
        self.assertEqual(acc['exit_speed']['value'], 700)
        self.assertEqual(acc['exit_speed']['origin'], 'measured')
        self.assertEqual(acc['entry_tension']['value'], 35)
        self.assertEqual(acc['friction']['value'], 0.03)
        self.assertEqual(acc['alloy']['value'], '1070')
        self.assertEqual(acc['recipe_mode']['value'], 'mine')
        self.assertEqual(acc['ac_thread_speed']['value'], 60)
        route = acc['route']['value']
        self.assertEqual([r['label'] for r in route], ['S1', 'F2'])
        self.assertEqual(route[1]['exit_thickness_m'], 60)
        self.assertEqual(rv['case_name'], 'coil 4711')
        self.assertEqual((rv['look'], rv['unused']), ([], []))
        self.assertIsNone(rv['made_for'])


class PrintablePage(unittest.TestCase):
    def test_standalone_no_script(self):
        page = bs.to_html(sheet_of('setup', 'example_setup_check', ['coil_run'],
                                   product=PRODUCT)).decode('utf-8')
        self.assertTrue(page.startswith('<!DOCTYPE html>'))
        for bad in ('<script', 'src=', 'href=', 'http://', 'https://', 'onload', 'onclick'):
            self.assertNotIn(bad, page.lower())
        self.assertIn('@page{size:A4', page)
        self.assertIn('name="viewport"', page)
        self.assertIn('Name of this case', page)


if __name__ == '__main__':
    unittest.main()
