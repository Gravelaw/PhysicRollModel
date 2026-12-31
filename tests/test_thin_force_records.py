"""SPEC29 package 3: published force records by strip exit gauge class, with a mill-capacity
reference, beside the credibility mark (``physicroll/thin_gauge.py``). No ``diagnose``: the
records, the view, and the committed results for what the engine and the set-up check write."""
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import thin_gauge as tg

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
UM = 1e-6
READ_LEVELS = ('FT', 'EX', 'AB', 'VP', 'REC', 'V')
# the seven results that carry a credibility mark (SPEC29 section 0.3)
MARKED = ('battery-foil-demo', 'mill-data-demo', 'realistic-header-demo', 'setup-check-demo',
          'along-coil-demo', 'setup-check-forces-demo', 'recipe-demo')
SETUP = ('setup-check-demo', 'along-coil-demo', 'setup-check-forces-demo', 'recipe-demo')
SIX = ('battery-foil-demo', 'bearing-order-demo', 'lengthwise-bands-demo',
       'thin-gauge-chatter-demo', 'realistic-header-demo', 'mill-data-demo')


def result(stem):
    return json.loads((ART / f'{stem}.result.json').read_text(encoding='utf-8'))


def marked_entries(r):
    """Every dict of a result that carries a credibility mark, with its path."""
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            if isinstance(o.get('bite_credibility'), str) and not path.endswith('model_range'):
                out.append((path, o))
            for k, v in o.items():
                walk(v, f'{path}.{k}')
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{path}[{i}]')
    walk(r, '')
    return out


class RecordsTest(unittest.TestCase):
    def test_every_record_has_source_read_level_width_basis_and_lacks(self):
        for r in tg.FORCE_RECORDS:
            self.assertTrue(r['source'], r['id'])
            self.assertIn(r['read_level'], READ_LEVELS, r['id'])
            self.assertIn(r['width_basis'], tg.WIDTH_BASES, r['id'])
            self.assertTrue(r['width_words'], r['id'])
            self.assertTrue(r['lacks'], r['id'])
            self.assertTrue(r['force_printed'], r['id'])
            self.assertIn(r['kind'], tg.RECORD_KINDS, r['id'])
            # R5: a force per width always says on what basis
            self.assertTrue(r['force_per_width_n_m'] and r['force_per_width_basis'], r['id'])

    def test_printed_numbers(self):
        rec = {r['id']: r for r in tg.FORCE_RECORDS}
        # TF Part 3.1: 3000 to 4500 kN on an assumed 1.2 to 1.6 m: 1.9 to 3.75 kN/mm
        r = rec['TF-CN1207-last']
        self.assertEqual(r['force_n'], [3000e3, 4500e3])
        self.assertAlmostEqual(r['force_per_width_n_m'][0], 1.875e6)
        self.assertAlmostEqual(r['force_per_width_n_m'][1], 3.75e6)
        self.assertEqual(r['roll_diameter_m'], 0.240)
        # LG Part 4.3: the four assumed widths and the two printed ones
        for rid, lo, hi in (('LG-CN45B-single', 1.1e6, 1.9e6), ('LG-CN45B-doubled', 1.1e6, 1.9e6),
                            ('PQF-CN102', 1.6e6, 3.0e6), ('TF-CN1028', 1.5e6, 3.4e6),
                            ('TF-CN1048', 2.0e6, 2.8e6), ('PK-S16', 3.3e6, 5.8e6)):
            f = rec[rid]['force_per_width_n_m']
            self.assertAlmostEqual(f[0], lo, delta=0.05e6, msg=rid)
            self.assertAlmostEqual(f[1], hi, delta=0.05e6, msg=rid)
        self.assertEqual(sum(rec[i]['width_basis'] == 'assumed_in_note' for i in
                             ('TF-CN1207-last', 'LG-CN45B-single', 'LG-CN45B-doubled',
                              'TF-CN1048', 'PK-S16', 'PQF-CN102', 'TF-CN1028')), 5)
        # L2 G-RG-02: per barrel length (a lower bound), 165 mm rolls; YIN03 1.27 to 1.29 kN/mm
        for rid, v in (('L2-EP152-a', 1.0e6), ('L2-EP152-b', 0.55e6)):
            self.assertEqual(rec[rid]['width_basis'], 'per_barrel')
            self.assertEqual(rec[rid]['force_per_width_n_m'], [v, v])
            self.assertIn('lower bound', rec[rid]['force_per_width_basis'])
            self.assertEqual(rec[rid]['roll_diameter_m'], 0.165)
        y = rec['L2-YIN03']['force_per_width_n_m']
        self.assertAlmostEqual(y[0], 1.267e6, delta=1e3)
        self.assertAlmostEqual(y[1], 1.287e6, delta=1e3)
        self.assertIn('MN', rec['L2-YIN03']['force_printed'])
        self.assertEqual([rec[f'L2-WAN97-{i}']['force_n'][0] for i in (1, 2, 3)],
                         [1533e3, 1564e3, 1105e3])
        # the range behind the gate is a record of its own, in no class
        s = rec['S3-S4']
        self.assertEqual(s['force_per_width_n_m'], list(bd.FOIL_LOAD_RANGE_N_M))
        self.assertIsNone(tg.record_class(s))
        self.assertEqual(s['read_level'], 'V')

    def test_classes(self):
        for g, want in ((8, 'below_10_um'), (9.999, 'below_10_um'), (10, '10_to_13_um'),
                        (12, '10_to_13_um'), (13, '13_to_20_um'), (18, '13_to_20_um'),
                        (20, '20_to_50_um'), (45, '20_to_50_um'), (50, None), (240, None)):
            self.assertEqual(tg.gauge_class(g * UM)[0], want, g)

    def test_capacity_reference_and_its_absence_with_an_entered_limit(self):
        v = tg.force_records_view(12 * UM, 'single_sheet', 6.19e6)
        self.assertEqual(v['mill_capacity']['position'], tg.ABOVE_CAPACITY)
        self.assertEqual(v['mill_capacity']['range_n_m'], [3e6, 6e6])
        self.assertIn('LG-HY VP', v['mill_capacity']['source'])
        self.assertEqual(tg.force_records_view(12 * UM, 'single_sheet', 4e6)['mill_capacity'][
            'position'], tg.INSIDE_CAPACITY)
        w = tg.force_records_view(12 * UM, 'single_sheet', 6.19e6, force_limit_entered=True)
        self.assertIsNone(w['mill_capacity'])
        self.assertIn('mill_limits.max_separating_force_n', w['mill_capacity_note'])
        self.assertNotIn('builders', w['sentence'])
        self.assertIn('roll to roll', w['load_cell_note'])
        with self.assertRaises(ValueError):
            tg.force_records_view(12 * UM, 'tripled', 1e6)

    def test_positions(self):
        self.assertEqual(tg.force_records_view(18 * UM, 'single_sheet', 2e6)['position'],
                         tg.INSIDE_RECORDS)
        self.assertEqual(tg.force_records_view(18 * UM, 'single_sheet', 3e6)['position'],
                         tg.ABOVE_RECORDS)
        self.assertEqual(tg.force_records_view(18 * UM, 'single_sheet', 1e6)['position'],
                         tg.BELOW_RECORDS)
        v = tg.force_records_view(12 * UM, 'single_sheet', 2e6)
        self.assertEqual(v['position'], tg.NO_RECORD)
        self.assertEqual(v['other_kinds_in_class'], {'doubled': 4})
        d = tg.force_records_view(12 * UM, 'doubled', 2e6)
        self.assertEqual((d['position'], d['count'], d['with_printed_width']),
                         (tg.INSIDE_RECORDS, 4, 1))


class CommittedResultsTest(unittest.TestCase):
    def test_every_mark_has_its_records_and_the_mark_is_unchanged(self):
        for stem in MARKED:
            r = result(stem)
            entries = marked_entries(r)
            self.assertTrue(entries, stem)
            for path, e in entries:
                fr = e.get('force_records')
                self.assertIsInstance(fr, dict, (stem, path))
                f = e.get('separating_force_per_width_n_m', e.get('force_per_width_n_m'))
                self.assertEqual(fr['force_per_width_n_m'], f, (stem, path))
                self.assertEqual(fr['kind'], 'single_sheet')
                self.assertIn(fr['position'], tg.POSITION_WORDS)
                # the mark is still the gate's (0.9 to 2.3 kN/mm), not the records'
                inside = bd.FOIL_LOAD_RANGE_N_M[0] <= f <= bd.FOIL_LOAD_RANGE_N_M[1]
                self.assertEqual(e['bite_credibility'] == bd.CREDIBILITY_INSIDE, inside)
            cb = r.get('case_bite_credibility')
            if cb is not None:
                self.assertEqual(cb['force_records']['force_per_width_n_m'],
                                 cb['force_per_width_n_m'], stem)

    def test_alt2_and_f2_as_committed(self):
        seen = set()
        for stem in MARKED:
            r = result(stem)
            for x in r['foil_regime']['extended_bite_domain']['passes']:
                fr = x['force_records']
                cls = tg.gauge_class(x['exit_thickness_m'])[0]
                self.assertEqual(fr['gauge_class'], cls)
                if x['label'].startswith('ALT2'):
                    seen.add('ALT2')
                    # 12 um single sheet: no single-sheet record in 10 to 13 um
                    self.assertEqual((cls, fr['position']), ('10_to_13_um', tg.NO_RECORD))
                    if fr['mill_capacity'] is not None:
                        # 3.8 kN/mm by the half-space model (6.2 by the mattress model before)
                        self.assertEqual(fr['mill_capacity']['position'], tg.INSIDE_CAPACITY)
                elif x['label'].startswith(('F2', 'P4')):
                    seen.add('F2')
                    self.assertEqual(cls, '13_to_20_um')
                    want = (tg.BELOW_RECORDS if x['separating_force_per_width_n_m'] < 1.4375e6
                            else tg.INSIDE_RECORDS)
                    self.assertEqual(fr['position'], want, stem)
        self.assertEqual(seen, {'ALT2', 'F2'})

    def test_capacity_reference_follows_the_entered_force_limit(self):
        for stem in MARKED:
            r = result(stem)
            case = json.loads((ROOT / 'scenarios' / ('band_diagnosis_' + stem.replace(
                '-demo', '').replace('-', '_') + '.json')).read_text(encoding='utf-8'))
            entered = (case.get('mill_limits') or {}).get('max_separating_force_n') is not None
            for _, e in marked_entries(r):
                self.assertEqual(e['force_records']['mill_capacity'] is None, entered, stem)

    def test_setup_model_rows(self):
        for stem in SETUP:
            r = result(stem)
            n = 0
            for p in r['setup_check']['passes']:
                row = next(x for x in p['rows'] if x['class_id'] == 'model_domain')
                if p['model_range']['bite_credibility']:
                    n += 1
                    self.assertEqual(row['force_records']['position'],
                                     tg.force_records_view(
                                         row['force_records']['strip_exit_gauge_m'],
                                         'single_sheet',
                                         row['force_records']['force_per_width_n_m'],
                                         force_limit_entered=True)['position'])
                else:
                    self.assertNotIn('force_records', row)
            self.assertGreater(n, 0, stem)

    def test_report_sentence_after_each_not_credible_mark(self):
        for stem in MARKED:
            html = (ART / f'{stem}.report.html').read_text(encoding='utf-8')
            r = result(stem)
            for x in r['foil_regime']['extended_bite_domain']['passes']:
                tail = 'Against the published force records'
                if x['bite_credibility'] == bd.CREDIBILITY_OUTSIDE:
                    i = html.index('Extended roll-bite domain.')
                    self.assertGreater(html.index(tail), i, stem)
            if not any(x['bite_credibility'] == bd.CREDIBILITY_OUTSIDE
                       for x in r['foil_regime']['extended_bite_domain']['passes']):
                self.assertNotIn('Against the published force records', html, stem)

    def test_hypotheses_of_the_six_worked_examples_have_no_force_records(self):
        # H6: the records feed nothing; no evidence item names them
        for stem in SIX:
            for h in result(stem).get('hypotheses') or []:
                self.assertNotIn('force_records', json.dumps(h), stem)


if __name__ == '__main__':
    unittest.main()
