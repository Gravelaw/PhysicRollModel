"""Acceptance limits of the catalogue (SPEC24 package 1): every matrix line of the two
product-requirements reports as a sourced record per product, the doubled-pass and mill-type
facts, the two new pinhole tables. No engine; reads the two reports from the checkout."""
import collections
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from physicroll import band_products as bp
from physicroll import recipe_rules as rr

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / 'docs' / 'research' / 'band-screening-2026-11'
UM = 1e-6
RANK = {'full_text': 0, 'excerpt': 1, 'abstract_or_snippet': 2, 'vendor_or_trade_page': 3,
        'memory_unverified': 4}
TAG = {'FT': 'full_text', 'EX': 'excerpt', 'AB': 'abstract_or_snippet',
       'VP': 'vendor_or_trade_page', 'CIT': 'abstract_or_snippet'}
GROUPS = {
    '`household_foil`, `household_foil_heavy_duty`': ('household_foil',
                                                       'household_foil_heavy_duty'),
    '`container_foil_wrinkle_wall`, `container_foil_smooth_wall`, `container_foil_retortable`':
        ('container_foil_wrinkle_wall', 'container_foil_smooth_wall',
         'container_foil_retortable'),
}
GROUPS['same three'] = GROUPS['`container_foil_wrinkle_wall`, `container_foil_smooth_wall`, '
                              '`container_foil_retortable`']


# cells said in other words than the reports (owner's decision of 2026-12-24, SPEC29 A8); the reports
# are not rewritten and no number differs: {(line, column of the report): (report, catalogue)}
CORRECTED = {
    ('Thickness and areal weight', 'limit_text'): (
        '±2 % of nominal; ±1.0 g/m² (T/ZZB 1203-2019, 6.3). Catalogue: ±3 to ±5 % (GB/T 33143)',
        '±3 % (ultra-high precision), ±4 % (high) or ±5 % (ordinary), GB/T 33143; for 10 to 16 µm '
        'only: ±2 % of nominal and ±1.0 g/m² (T/ZZB 1203-2019, 6.3)'),
    ('Stickiness', 'limit_text'): (
        'hanging length ≤ 2 m (EN 546-4, 7.3)',
        'hanging length ≤ 2 m (EN 546-4, 7.3; fully annealed foil, 6 to 50 µm)'),
    ('Herringbone', 'tool_today'): (
        'per pass (reduction band; the band is for hard Al-Mg)',
        'per pass (reduction band; the band is for Al-Mg alloys with 2 % Mg or more)')}


def matrix(name, heading):
    """The table after ``heading`` (the rule of the planner's s40/p4a/m01_matrix.py)."""
    lines = (RESEARCH / name).read_text(encoding='utf-8').split('\n')
    i = next(k for k, line in enumerate(lines) if line.startswith(heading))
    rows, started = [], False
    for line in lines[i + 1:]:
        if line.startswith('|'):
            started = True
            rows.append([c.strip() for c in line.strip().strip('|').split('|')])
        elif started:
            break
    return rows[2:]


def report_lines():
    out = []
    for kind, name, heading in (('foil', 'product-requirements-foil.md', '## Part 3. Matrix'),
                                ('strip', 'product-requirements-strip.md', '## The matrix')):
        for r in matrix(name, heading):
            out.append((kind, GROUPS.get(r[0], (r[0].strip('`'),)), r))
    return out


def records(pid):
    return bp.product(pid).reject_limits


def one(pid, cls, name=None):
    hits = [r for r in records(pid) if r.reject_class == cls and (name is None or r.name == name)]
    if len(hits) != 1:
        raise AssertionError(f'{pid} {cls} {name}: {len(hits)} records')
    return hits[0]


def by_note(rec, text):
    hits = [r for r in rec.limits if text in r.note]
    if len(hits) != 1:
        raise AssertionError(f'{rec.name}: {len(hits)} limits with note {text!r}')
    return hits[0]


class MatrixTests(unittest.TestCase):
    """The 152 lines in matrix order, verbatim but for ``CORRECTED``, and the records they give."""

    def test_reconciliation_with_the_reports(self):
        lines = report_lines()
        self.assertEqual(len(lines), 152)
        self.assertEqual(collections.Counter(k for k, _, _ in lines),
                         {'foil': 79, 'strip': 73})
        self.assertEqual(sum(len(p) for _, p, _ in lines), 171)
        self.assertEqual(len({x for _, p, _ in lines for x in p}), 27)
        self.assertEqual(len(bp.REJECT_MATRIX), 152)
        corrected = []
        for (kind, prods, r), m in zip(lines, bp.REJECT_MATRIX):
            self.assertEqual((m['matrix'], m['products']), (kind, prods))
            want = list(r[1:7])
            for at, col in ((1, 'limit_text'), (5, 'tool_today')):
                old, new = CORRECTED.get((want[0], col), (None, None))
                if want[at] == old:
                    want[at] = new
                    corrected.append((want[0], col))
            self.assertEqual([m['name'], m['limit_text'], m['arises_note'], m['drivers'],
                              m['read'], m['tool_today']], want)
        self.assertEqual(sorted(corrected), sorted(CORRECTED))          # each once
        # 171 product rows, minus the two lines with no class ("All classes", "Any"), plus the
        # seven collector-foil classes the thick collector foil takes "as collector foil"
        self.assertEqual([m['name'] for m in bp.REJECT_MATRIX if m['no_class']],
                         ['All classes', 'Any'])
        # plus the seven records of the two SPEC29 vendor-level products (package 8), which are
        # not lines of the two reports
        self.assertEqual(len(bp.SPEC29_REJECT_LINES), 7)
        self.assertEqual(bp.reject_limit_count(), 171 - 2 + 7 + 7)

    def test_count_per_product(self):
        named = collections.Counter()
        for m in bp.REJECT_MATRIX + bp.SPEC29_REJECT_LINES:
            if not m['no_class']:
                named.update(m['products'])
        for p in bp.products():
            self.assertTrue(p.reject_limits, p.id)
            want = (named['battery_collector_foil'] if p.id == 'battery_thick_collector_foil'
                    else named[p.id])
            self.assertEqual(len(p.reject_limits), want, p.id)
        self.assertEqual(named['container_foil_retortable'], 6)
        self.assertEqual(named['container_foil_smooth_wall'], 7)

    def test_records_in_matrix_order_with_verbatim_cells(self):
        for p in bp.products():
            if p.id == 'battery_thick_collector_foil':
                continue
            lines = [m for m in bp.REJECT_MATRIX + bp.SPEC29_REJECT_LINES
                     if p.id in m['products'] and not m['no_class']]
            self.assertEqual([(r.name, r.limit_text, r.arises_note, r.drivers, r.tool_today,
                               r.report_read) for r in p.reject_limits],
                             [(m['name'], m['limit_text'], m['arises_note'], m['drivers'],
                               m['tool_today'], m['read']) for m in lines], p.id)

    def test_thick_collector_foil_as_collector_foil(self):
        thick, coll = records('battery_thick_collector_foil'), records('battery_collector_foil')
        self.assertEqual([r.reject_class for r in thick], [r.reject_class for r in coll])
        for r in thick:
            self.assertEqual(r.note, bp.THICK_COLLECTOR_NOTE)
            if r.reject_class == 'strength_elongation':
                self.assertEqual(r.sources, ('BG-G35',))
                self.assertEqual(r.effective_read_status(), 'vendor_or_trade_page')
                rm = by_note(r, 'Rm, 1235-H18')
                self.assertAlmostEqual(rm.low, 170e6)
                self.assertAlmostEqual(rm.high, 200e6)
            else:   # the collector-foil standards stop at 16 or 20 µm: no number carried over
                self.assertEqual((r.limits, r.limit_kind, r.sources), ((), 'none', ()))
                self.assertEqual(r.limit_text, 'no standard above 20 µm found')


class RecordTests(unittest.TestCase):
    def test_classes_ranges_and_kinds(self):
        for p in bp.products():
            for r in p.reject_limits:
                self.assertIs(r.validate(), r)
                self.assertIn(r.reject_class, bp.REJECT_CLASS_IDS)
                self.assertIn(r.judged_by, bp.JUDGED_BY)
                self.assertIn(r.limit_kind, bp.LIMIT_KINDS)
                self.assertTrue(set(r.arises_in) <= set(bp.ARISES))
                for x in r.limits:
                    self.assertIs(x.validate(), x)
                    self.assertTrue(set(x.sources) <= set(r.sources))
                if r.limit_kind != 'none':
                    self.assertTrue(r.limits, (p.id, r.name))
                if r.judged_by == 'by_agreement':
                    self.assertEqual(r.limits, (), (p.id, r.name))
                    self.assertTrue(r.note)
                if not r.sources:
                    self.assertEqual(r.limits, ())
        used = {r.reject_class for p in bp.products() for r in p.reject_limits}
        self.assertEqual(used, set(bp.REJECT_CLASS_IDS))

    def test_tags_never_upgraded(self):
        src = bp.sources()
        for p in bp.products():
            for r in p.reject_limits:
                st = r.effective_read_status()
                printed = [TAG[t] for t in re.findall(r'\b(FT|EX|AB|VP|CIT)\b', r.report_read)]
                if printed:
                    self.assertGreaterEqual(RANK[st], max(RANK[t] for t in printed),
                                            (p.id, r.name))
                if r.sources:
                    weakest = max(RANK[src[s].read_status] for s in r.sources)
                    self.assertGreaterEqual(RANK[st], weakest, (p.id, r.name))
                    if 'vendor_or_trade_page' in {src[s].read_status for s in r.sources}:
                        self.assertEqual(st, 'vendor_or_trade_page')
                for x in r.limits:
                    xs = x.effective_read_status()
                    if xs != 'computed':
                        self.assertGreaterEqual(
                            RANK[xs], max(RANK[src[s].read_status] for s in x.sources))
        # a source printed with two tags is recorded at the weaker one
        for sid in ('PQS-YS951', 'PQS-YS713', 'TM-LC18'):
            self.assertEqual(src[sid].read_status, 'vendor_or_trade_page')
        # an existing source read further here as an excerpt: its values carry excerpt
        self.assertEqual(one('battery_pouch_laminate_foil', 'thickness').limits[0]
                         .effective_read_status(), 'excerpt')

    def test_class_rule(self):
        for name, tool, want in (('Strength after bake', '', 'strength_after_heating'),
                                 ('Strength and bake strength', '', 'strength_elongation'),
                                 ('Heat-seal strength', '', 'coating_seal'),
                                 ('Burst strength', '', 'burst'), ('Roll holes', '', 'roll_holes'),
                                 ('Holes', '', 'pinholes'), ('Surface', '', 'surface_marks'),
                                 ('Surface residues', '', 'surface_oil_wettability'),
                                 ('Surface for coating', '', 'surface_roughness'),
                                 ('Torn, streaky surface', '', 'torn_surface'),
                                 ('Graining streaks', '', 'graining_streaks'),
                                 ('Lustre, broken matt, gloss difference', 'nothing (doubled)',
                                  'bright_spots_doubling'),
                                 ('Bright and dark stripes, bright lines, colour difference',
                                  'nothing', 'stripes_gloss')):
            self.assertEqual(bp.reject_class_of(name, tool), want, name)
        with self.assertRaises(ValueError):
            bp.reject_class_of('Smell of the coil')
        doubled = [(p.id, r.name) for p in bp.products() for r in p.reject_limits
                   if r.reject_class == 'bright_spots_doubling']
        self.assertEqual(len(doubled), 4)       # three lines, one of them for two products

    def test_arises_rule(self):
        for note, want in (('hot rolling (stripes); doubled pass (bright spots)',
                            ('upstream', 'doubled_pass')),
                           ('R (final reduction), interanneal, D (final anneal)',
                            ('rolling', 'downstream')),
                           ('U (purity), D (anneal)', ('upstream', 'downstream')),
                           ('R and U', ('rolling', 'upstream')), ('n/a', ())):
            self.assertEqual(bp.arises_of(note), want, note)
        self.assertEqual(one('battery_pouch_laminate_foil', 'strength_elongation').arises_in,
                         one('battery_pouch_laminate_foil', 'forming').arises_in)  # "as cupping"

    def test_spot_values_against_the_report_text(self):
        # battery: T/ZZB 1203 ±2 % and ±1.0 g/m² [PQF-TZZB1203 FT]
        t = one('battery_collector_foil', 'thickness')
        x = by_note(t, 'thickness, of nominal')
        self.assertEqual((x.low, x.high, x.unit), (-0.02, 0.02, 'fraction'))
        x = by_note(t, 'areal density')
        self.assertAlmostEqual(x.high, 1.0e-3, delta=1e-15)          # kg/m²
        self.assertEqual(x.effective_read_status(), 'full_text')
        # other strip: GB/T 40319 ±0.005 mm local and ±0.003 mm average
        t = one('can_body_stock', 'thickness')
        self.assertEqual(t.judged_by, 'absolute_local')
        self.assertAlmostEqual(by_note(t, 'local, 0.160').high, 5e-6, delta=1e-18)
        self.assertAlmostEqual(by_note(t, 'coil average, 0.160').high, 3e-6, delta=1e-18)
        # litho: GB/T 32183 ≤6 I
        f = one('litho_sheet', 'flatness')
        x = by_note(f, 'CTP strip, recommended')
        self.assertEqual((x.high, x.unit, x.bound, x.sources), (6.0, 'I_units', 'maximum',
                                                               ('PQS-GB32183',)))
        # heat exchanger: JIS Z 3263 clad ratio ±1 point at 5-6 %
        x = by_note(one('brazing_sheet_tube', 'clad_ratio'), '5 to 6 %')
        self.assertAlmostEqual(x.high, 0.01, delta=1e-15)
        self.assertEqual(x.effective_read_status(), 'full_text')
        # packaging: IS 16011 25 per m² at 20 µm; burst 1.4 kg/cm² = 137 kPa [computed]
        x = by_note(one('pharma_blister_lidding', 'pinholes'), 'guideline at 20 µm')
        self.assertEqual((x.high, x.unit), (25.0, '1/m^2'))
        x = by_note(one('pharma_strip_pack_foil', 'burst'), 'bare foil at 20 µm')
        self.assertEqual((x.low, x.read_status), (137e3, 'computed'))
        # transformer: EN 14121 ≥35.4 MS/m
        x = by_note(one('transformer_strip', 'conductivity'), '1350-O and 1350A-O')
        self.assertAlmostEqual(x.low, 35.4e6)
        self.assertEqual(x.unit, 'S/m')
        # a number the report converts from inches carries computed and the printed value
        x = by_note(one('can_body_stock', 'thickness'), 'producer, 0.0100')
        self.assertEqual(x.read_status, 'computed')
        self.assertIn('±0.0002 in', x.note)
        # flatness: wave height in mm with its measurement, beside the I-unit limits
        f = one('can_body_stock', 'flatness')
        self.assertEqual(by_note(f, 'edge-wave height').unit, 'm')
        self.assertIn('on-line under strip tension', f.measured_as)
        # thickness of foil judged by weight; the weighed piece where the standard states it
        t = one('pharma_blister_lidding', 'thickness')
        self.assertEqual((t.judged_by, t.piece_area_m2), ('by_weight', 0.01))

    def test_no_number_where_the_report_has_none(self):
        for pid, cls in (('can_body_stock', 'profile'), ('container_foil_smooth_wall', 'earing'),
                         ('container_foil_retortable', 'flatness')):
            r = one(pid, cls)
            self.assertEqual((r.limits, r.limit_kind), ((), 'none'))
            self.assertIn('no number found', r.limit_text)
        r = one('household_foil', 'surface_oil_wettability')
        self.assertEqual((r.judged_by, r.limits), ('by_agreement', ()))


class ProductFactTests(unittest.TestCase):
    def test_final_pass_doubled(self):
        want = {'pharma_blister_lidding': 'yes', 'household_foil': 'yes',
                'household_foil_heavy_duty': 'yes', 'converter_foil': 'yes',
                'cigarette_liner_foil': 'yes', 'battery_pouch_laminate_foil': 'inferred_yes',
                'pharma_cold_form_foil': 'inferred_yes', 'battery_collector_foil': 'either',
                'pharma_strip_pack_foil': 'either', 'dairy_lidding_foil': 'either',
                'capacitor_anode_foil_high_voltage': 'no',
                'capacitor_anode_foil_low_voltage': 'no', 'battery_tab_foil': 'no',
                'battery_thick_collector_foil': 'not_published',
                'battery_carbon_coated_base_foil': 'not_published',
                'capacitor_cathode_foil': 'not_published',
                # SPEC29 package 8
                'plain_capacitor_foil': 'yes', 'aseptic_carton_foil': 'yes'}
        for p in bp.products():
            got = p.final_pass_doubled
            if p.id in want:
                self.assertEqual(got, want[p.id], p.id)
            else:       # single-rolled foil and every strip product
                self.assertTrue(p.rolled_mode == 'single_sheet' or p.family in (
                    'heat_exchanger', 'litho', 'other_strip'), p.id)
                self.assertEqual(got, 'no', p.id)
            self.assertIsNotNone(p.final_pass_doubled_note, p.id)
            if p.rolled_mode == 'doubled':
                self.assertEqual(got, 'yes')

    def test_single_stand_scope(self):
        scoped = {p.id: p.single_stand_scope for p in bp.products()
                  if p.single_stand_scope is not None}
        self.assertEqual(set(scoped), {'can_body_stock', 'can_end_stock', 'brazing_sheet_tube',
                                       'brazed_fin_stock'})
        self.assertEqual(scoped['can_body_stock'].topic, 'USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE')
        self.assertEqual(scoped['can_body_stock'].sources, ('PQS-WIN99',))
        self.assertIn('tandem', scoped['can_body_stock'].text)
        self.assertEqual(scoped['can_end_stock'].sources, ('PQS-MOR13',))
        self.assertIn('six-high', scoped['can_end_stock'].text)
        self.assertEqual(scoped['brazing_sheet_tube'].topic,
                         'LAYERED_STRIP_OUTSIDE_THE_TOOL_RANGE')


class PinholeTableTests(unittest.TestCase):
    def test_new_tables_and_unchanged_mapping(self):
        t = {x['standard']: x for x in bp.PINHOLE_LIMITS}
        for g, v in ((20, 25), (25, 20), (30, 10), (40, 5), (60, 5)):
            band, rows = rr.pinhole_lookup(t['IS 16011:2012'], g * UM)
            self.assertEqual((rows[0]['status'], rows[0]['limit_per_m2']), (rr.LIMIT_FOUND, v))
        self.assertEqual(rr.pinhole_band(t['IS 16011:2012'], 40 * UM)['label'], 'above 40 µm')
        for g in (19, 22, 35, 61):
            self.assertIsNone(rr.pinhole_band(t['IS 16011:2012'], g * UM), g)
        # T/ZZB 1203: at most 5 below 15 µm, none at 15 µm and above (the band below is open)
        for g, v in ((10, 5), (14.9, 5), (15, 0), (16, 0)):
            band, rows = rr.pinhole_lookup(t['T/ZZB 1203-2019'], g * UM)
            self.assertEqual(rows[0]['limit_per_m2'], v, g)
        self.assertEqual(rr.pinhole_band(t['T/ZZB 1203-2019'], 15e-6 - 2e-12)['high_m'], 15e-6)
        self.assertIsNone(rr.pinhole_band(t['T/ZZB 1203-2019'], 17 * UM))
        # the recipe rule's product mapping is unchanged (committed results stay)
        self.assertEqual(rr.BATTERY_STANDARDS, ('GB/T 33143-2022', 'T/ZZB 2638-2022'))
        self.assertEqual(rr.PACKAGING_STANDARDS, ('GB/T 3198-2020',))
        self.assertEqual(rr.validate({'provenance': 'unit test',
                                      'pinhole_standard': 'IS 16011:2012'})['pinhole_standard'],
                         'IS 16011:2012')


class SourceAndOutputTests(unittest.TestCase):
    def test_source_prefixes(self):
        for sid in ('PQF-X1', 'PQS-X1', 'P4-X1', 'TM-LC99'):
            self.assertTrue(bp.Source(sid, 't', ('https://x.example',), 'excerpt',
                                      'EX').validate())
        with self.assertRaises(ValueError):
            bp.Source('PQX-1', 't', ('https://x.example',), 'excerpt', 'EX').validate()

    def test_json_and_check(self):
        d = bp.catalogue_dict()
        json.dumps(d, allow_nan=False)
        self.assertEqual(d['acceptance_limits']['records'], 183)    # 176 + 7 (SPEC29 p8)
        self.assertEqual(d['acceptance_limits']['matrix_lines'], 152)
        self.assertEqual(len(d['corrections']), 15)
        rec = d['products'][0]['reject_limits'][0]
        self.assertEqual(rec['reject_class'], 'thickness')
        self.assertEqual(rec['read_status'], 'excerpt')
        guide = ROOT / 'docs' / 'thin-gauge-products.md'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(bp.main(['--check', str(guide)]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / 'guide.md'
            other.write_text(guide.read_text(encoding='utf-8') + 'x', encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bp.main(['--check', str(other)]), 1)

    def test_guide_rows_are_plain(self):
        text = bp.render_reference_markdown()
        self.assertEqual(text.count('### What the product is rejected on'), 29)  # SPEC29 p8
        self.assertIn('## Corrections from the product-requirements reading', text)
        blocks = re.findall(r'### What the product is rejected on\n(.*?)\n###', text, re.S)
        self.assertEqual(len(blocks), 29)
        body = '\n'.join(blocks)
        self.assertNotRegex(body, r'\b(None|null|nan|inf)\b|n/a')
        self.assertIn('- Final pass doubled: probably (inferred; no source states it).', body)
        self.assertIn('| IS 16011:2012 | above 40 µm | 5 (one limit for every grade)', text)
        self.assertIn('| T/ZZB 1203-2019 | 10 to below 15 µm | 5 (one limit for every grade)',
                      text)


if __name__ == '__main__':
    unittest.main()
