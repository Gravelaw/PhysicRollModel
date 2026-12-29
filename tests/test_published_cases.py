"""The published cases (``published_cases``) and the run through the engine (``published_check``).

Every outcome is pinned as it is today, hits and misses alike. A changed outcome means the engine
changed: look at why, then record the new one here and rewrite the document. Never change the
engine or an assumption to turn a miss into a hit. The seven runs with bands use the app's quick
profile; the whole set is run once per test run (about a minute and a half).
"""
import contextlib
import copy
import io
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis, band_faults, band_plain, wound_roll
from physicroll import published_cases as pc
from physicroll import published_check as chk

ROOT = Path(__file__).resolve().parents[1]
LETTER = {chk.WITHIN: 'W', chk.OUTSIDE: 'O', chk.NOT_DECISIVE: 'N'}

# recorded 2026-12-22 on b1ca049: outcome per row (W within, O outside, N not decisive) and the
# ratio model / published. The same day, after both sources were read again: N-05 withdrawn, force
# and torque of N-02 open because of the source, the width-free comparisons of N-02 added.
NUMBERS = {
    ('N-01', 'film', 'strip of 2.4 mm'): ('WONOOOONN', (
        0.9414, 1.3898, 1.0153, 0.8041, 2.2182, 1.7642, 2.4257, 1.1138, 0.8625)),
    ('N-01', 'theory', 'strip of 2.4 mm'): ('WONWOOONN', (
        1.0823, 1.4249, 1.1867, 1.0157, 1.9120, 1.5383, 2.1442, 1.1786, 1.1790)),
    ('N-01', 'film', 'strip of 0.43 mm'): ('OOOOOWOOOOOOOOOOOOOO', (
        2.5478, 5.4633, 2.4514, 1.9484, 1.9041, 1.0822, 2.2811, 2.6440, 2.3187, 1.8161, 2.0666,
        2.6226, 3.1680, 2.9921, 2.8733, 3.3939, 3.3685, 3.4433, 3.1802, 3.8453)),
    ('N-01', 'theory', 'strip of 0.43 mm'): ('OOOOONNOOWNOOOOOOOOO', (
        1.4348, 2.6368, 1.6678, 1.1990, 1.2613, 0.8657, 1.1596, 1.4839, 1.3442, 1.0969, 1.1373,
        1.2507, 1.7350, 1.7154, 1.8121, 1.9297, 1.8504, 1.7303, 1.8880, 1.9121)),
    ('N-02', 'force', 'lubricated'): ('N', (
        1.9886,)),
    ('N-02', 'torque', 'lubricated'): ('N', (
        2.2645,)),
    ('N-02', 'lever', 'lubricated'): ('O', (
        1.1388,)),
    ('N-02', 'mean_pressure', 'lubricated'): ('N', (
        1.1091,)),
    ('N-02', 'top_pressure', 'lubricated'): ('N', (
        1.1134,)),
    ('N-02', 'entry_pressure', 'lubricated'): ('O', (
        1.4197,)),
    ('N-02', 'mean_pressure_theory', 'lubricated'): ('W', (
        1.0000,)),
    ('N-02', 'top_pressure_theory', 'lubricated'): ('W', (
        0.9706,)),
    ('N-02', 'force', 'dry'): ('N', (
        1.8141,)),
    ('N-02', 'torque', 'dry'): ('N', (
        1.7205,)),
    ('N-02', 'lever', 'dry'): ('W', (
        0.9484,)),
    ('N-02', 'mean_pressure', 'dry'): ('W', (
        1.0367,)),
    ('N-02', 'top_pressure', 'dry'): ('N', (
        1.1125,)),
    ('N-02', 'entry_pressure', 'dry'): ('O', (
        1.1760,)),
    ('N-02', 'mean_pressure_theory', 'dry'): ('W', (
        0.9560,)),
    ('N-02', 'top_pressure_theory', 'dry'): ('W', (
        0.9171,)),
    ('N-04', 'torque', '20 % reduction'): ('NNO', (
        1.0661, 1.0893, 1.1590)),
    ('N-04', 'torque', '40 % reduction'): ('OOO', (
        1.1220, 1.0971, 1.1011)),
    ('N-04', 'torque', '60 % reduction'): ('OON', (
        1.1534, 1.1135, 1.0891)),
    ('N-06', 'modulus', '10 µm foil'): ('OOWNN', (
        0.5464, 0.8196, 0.9248, 0.9720, 0.9956)),
    ('N-06', 'modulus', '35 µm foil'): ('OOOOO', (
        0.4500, 0.6750, 0.4459, 0.3891, 0.3673)),
    ('N-07', 'stretch', 'dry run 4'): ('OOOOOOOOOOOO', (
        0.3197, 0.3739, 0.4148, 0.4229, 0.4418, 0.4675, 0.4935, 0.5215, 0.5440, 0.5627, 0.5933,
        0.6242)),
    ('N-07', 'stretch_offset', 'dry run 4'): ('OOOOONWNNNNN', (
        1.9864, 1.7299, 1.4959, 1.2831, 1.1936, 1.1398, 1.0732, 1.0584, 1.0318, 1.0096, 1.0057,
        1.0070)),
}
# case, run, outcome, [(entry, place, level with places from, to)], what the tool puts first
FAULTS = [
    ('F-01', '', 'no entry in the tool',
     # marks across the strip and nothing else: chatter no longer leads on its computed margin
     [('work_roll_borne_marks', 7, 4, 7), ('backup_roll_borne_marks', 9, 9, 18)],
     'fifth_octave_roll_stack_resonance'),
    ('F-02', '', 'no entry in the tool',
     [('backup_roll_borne_marks', 3, 3, 4)],
     'herringbone_lubricant_film_breakdown'),
    ('F-03', '', 'in the top three',
     [('third_octave_self_excited_chatter', 1, 1, 1)],
     'third_octave_self_excited_chatter'),
    ('F-04', '', 'in the top three',
     [('roll_surface_band', 1, 1, 1)],
     'roll_surface_band'),
    ('F-05', '', 'in the top three',
     [('herringbone_lubricant_film_breakdown', 1, 1, 1)],
     'herringbone_lubricant_film_breakdown'),
    ('F-06', '', 'in the top three',
     [('inclusion', 1, 1, 1)],
     'inclusion'),
    ('F-07', 'holes', 'no answer speaks for it',
     [('inclusion', 2, 1, 6)],
     'roll_hole'),
    ('F-07', 'roll marks', 'in the top three',
     [('work_roll_borne_marks', 1, 1, 1)],     # SPEC29 A10: 1145 foil, herringbone no longer leads
     'work_roll_borne_marks'),
    ('F-08', '', 'listed lower',              # issue 101: its entry was written after the case
     [('oil_residue', 4, 1, 4)],
     'drips'),
    ('F-09', 'read as pressed points', 'no entry in the tool',
     [('machine_debris', 3, 2, 8), ('rolled_in', 1, 1, 1)],
     'rolled_in'),
    ('F-09', 'read as black spots', 'no entry in the tool',
     [('machine_debris', 1, 1, 1), ('rolled_in', 4, 2, 8)],
     'machine_debris'),
    ('F-10', '', 'in the top three',
     [('raised_edge', 1, 1, 1)],
     'raised_edge'),
    ('F-11', 'V-buckle', 'in the top three',
     [('hoop_compression', 1, 1, 1)],
     'hoop_compression'),
    ('F-11', 'sag', 'listed lower',
     [('collapse', 4, 2, 4)],
     'air_wound_in'),
    ('F-12', '', 'in the top three',
     [('fine_wrinkles', 1, 1, 1)],
     'fine_wrinkles'),
    ('F-13', '', 'in the top three',
     [('roll_eccentricity', 1, 1, 1)],
     'roll_eccentricity'),
    ('F-14', '', 'no entry in the tool',
     [('roll_eccentricity', 1, 1, 1)],
     'roll_eccentricity'),
    ('F-15', '', 'in the top three',
     [('heat_streak_or_film_variation', 3, 1, 9)],
     'cooling_zone_switching_transient'),
]


def _snapshot():
    """The engine tables the harness reads."""
    return copy.deepcopy((wound_roll.PUBLISHED_STACK_LAWS, [p['case'] for p in band_plain.presets()],
                          band_diagnosis.HYPOTHESES)) + (repr(band_faults.RULES),)


class Data(unittest.TestCase):
    def test_every_case_has_source_read_level_and_status_with_reason(self):
        pc.validate()
        self.assertEqual([c.id for c in pc.NUMBER_CASES],
                         [f'N-{i:02d}' for i in range(1, 14)] + ['C-1', 'C-2'])
        self.assertEqual([c.id for c in pc.FAULT_CASES], [f'F-{i:02d}' for i in range(1, 16)])
        self.assertEqual({c.id for c in pc.NUMBER_CASES if c.status == pc.ENTERED},
                         {'N-01', 'N-02', 'N-04', 'N-06', 'N-07'})
        self.assertEqual({c.id for c in pc.NUMBER_CASES if c.carry_over}, {'C-1', 'C-2'})
        self.assertEqual({c.id for c in pc.FAULT_CASES if c.carry_over}, {'F-13', 'F-14'})

    def test_validate_refuses_broken_cases(self):
        n7 = pc.number_case('N-07')
        a = n7.assumptions[0]
        broken = (
            replace(n7, reason=''), replace(n7, read_level='X'), replace(n7, status='done'),
            replace(n7, assumptions=()),
            replace(n7, assumptions=(replace(a, low=a.value, high=a.value),)),
            replace(n7, assumptions=(replace(a, why=''),)),
            # the force column of the pilot-mill thesis is on the warning list
            replace(n7, quantities=(replace(n7.quantities[0], key='force'),)))
        for case in broken:
            with mock.patch.object(pc, 'NUMBER_CASES', (case,)), self.assertRaises(ValueError):
                pc.validate()

    def test_no_entered_case_carries_a_warned_quantity(self):
        warned = {(c, q) for c, q, _ in pc.WARNED}
        self.assertTrue({('N-05', 'force'), ('N-07', 'force'), ('N-07', 'forward_slip')} <= warned)
        for c in pc.NUMBER_CASES:
            self.assertFalse({(c.id, q.key) for q in c.quantities} & warned)

    def test_observations_are_fields_the_tool_asks(self):
        for c in pc.FAULT_CASES:
            for r in c.runs:
                case = chk.fault_run_case(c, r)
                band_diagnosis.validate_case(case)
                known = (band_diagnosis.HYPOTHESIS_IDS if r.kind == band_faults.BANDS
                         else [x.id for x in band_faults.rules_of(r.kind)])
                self.assertTrue(set(r.causes + r.nearest) <= set(known), c.id)
                # nothing is answered that the case does not list
                given = {k for k, v in case['observation'].items() if v not in (None, [])}
                self.assertEqual(given - {band_faults.KIND_KEY}, set(r.observation), c.id)

    def test_printed_regressions_and_table_law(self):
        self.assertAlmostEqual(pc.n04_force_n_per_mm(0, 0), 2355.81)
        self.assertAlmostEqual(pc.n04_torque_nm_per_mm(0, 0), 5.85)
        self.assertAlmostEqual(pc.n06_modulus_mpa(10, 2.0), 68.66 * 3.012)
        self.assertEqual(pc.n06_modulus_mpa(35, 1.0), 170.0)


class Judge(unittest.TestCase):
    def test_outcomes(self):
        j = chk.judge
        self.assertEqual(j(100, 105, [104, 107], 0.1), chk.WITHIN)
        self.assertEqual(j(100, 105, [90, 107], 0.1), chk.NOT_DECISIVE)    # moved by 14 %
        self.assertEqual(j(100, 150, [120, 170], 0.1), chk.OUTSIDE)
        self.assertEqual(j(100, 115, [109, 120], 0.1), chk.NOT_DECISIVE)   # inside at one end
        self.assertEqual(j(100, 150, [80, 170], 0.1), chk.NOT_DECISIVE)    # crosses over
        self.assertEqual(j(100, 50, [55], 0.1), chk.OUTSIDE)

    def test_a_refusal_is_its_own_outcome(self):
        def refuse(x, a):
            raise ValueError('no such pass')
        with mock.patch.dict(chk.MODELS, {'N-06': refuse}):
            rows = chk.run_number_case(pc.number_case('N-06'))
        self.assertEqual({r['outcome'] for r in rows}, {'not runnable: no such pass'})

    def test_fault_outcomes(self):
        listed = [('a', 'A', 2, 1), ('b', 'B', 2, 1), ('c', 'C', 1, 1), ('d', 'D', 0, 0),
                  ('e', 'E', 0, 1)]
        out = [chk.fault_outcome([chk.place_of(listed, c)], True) for c in 'acdex']
        self.assertEqual(out, [chk.TOP_THREE, chk.TOP_THREE, chk.NOTHING_SPEAKS, chk.LOWER,
                               chk.NOT_LISTED])
        self.assertEqual(chk.fault_outcome([chk.place_of(listed, 'a')], False), chk.NO_ENTRY)
        b = chk.place_of(listed, 'b')
        self.assertEqual((b['place'], b['level_from'], b['level_to']), (2, 1, 2))

    def test_chain_modes_against_a_known_pair(self):
        # two masses, three springs, all 1: w = 1 and sqrt(3), shapes (1, 1) and (1, -1)
        (f1, s1), (f2, s2) = chk.chain_modes((1.0, 1.0), (1.0, 1.0, 1.0))
        self.assertAlmostEqual(f1 * 2 * math.pi, 1.0, places=9)
        self.assertAlmostEqual(f2 * 2 * math.pi, math.sqrt(3), places=9)
        self.assertAlmostEqual(s1[0] * s1[1], 1.0, places=6)
        self.assertAlmostEqual(s2[0] * s2[1], -1.0, places=6)

    def test_printed_stand_does_not_give_the_printed_frequencies(self):
        def modes(masses, stiffnesses):
            return [round(f, 1) for f, _ in chk.chain_modes(masses, stiffnesses)]
        got = modes(pc.N05_MASSES_KG, pc.N05_STIFFNESSES_N_M)
        self.assertEqual(got, [86.9, 132.8, 182.0, 306.3, 497.1, 706.0])
        for f in got + list(pc.N05_PRINTED_HZ):
            self.assertIn(f'{f:.1f}', pc.N05.reason)
        self.assertGreater(max(abs(f / p - 1) for f, p in zip(got, pc.N05_PRINTED_HZ)), 0.5)
        # the same layout and units in a second paper (J. System Simulation 18(6), 2006, a 2030 mm
        # mill) give its six printed frequencies: the calculation and the units are right
        self.assertEqual(modes([m * 1e3 for m in (119, 75, 9.2, 9.2, 75, 36.5)],
                               [k * 1e10 for k in (6.9, 3, 6.06, 2.8, 6.06, 4.4, 10.1)]),
                         [81.1, 124.6, 163.4, 324.2, 434.9, 576.6])

    def test_a_withdrawn_case_is_not_run_but_named(self):
        self.assertEqual((pc.N05.status, pc.N05.rows, pc.N05.quantities), (pc.NOT_USABLE, (), ()))
        self.assertNotIn('N-05', chk.MODELS)
        f3 = pc.fault_case('F-03')
        self.assertFalse([k for k, _, _ in f3.printed if k.startswith('stand.')])

    def test_open_because_of_the_source_whatever_the_ratio(self):
        rows = {(r['quantity'], r['series']): r for r in chk.run_number_case(pc.N02)}
        for q, s, ratios in (('force', 'lubricated', (1.9886, 0.9943)),
                             ('force', 'dry', (1.8141, 0.9070)),
                             ('torque', 'lubricated', (2.2645, 1.1323)),
                             ('torque', 'dry', (1.7205, 0.8602))):
            r = rows[q, s]
            self.assertEqual(r['outcome'], 'not decisive: the source does not fix the width or '
                                           'which load cell the table reports')
            self.assertEqual([x['words'] for x in r['readings']], ['at 100 mm', 'at 50 mm'])
            for x, want in zip(r['readings'], ratios, strict=True):
                self.assertAlmostEqual(x['ratio'], want, delta=1e-3)
        for (q, _), r in rows.items():          # the others do not feel the width
            if q not in ('force', 'torque'):
                self.assertEqual([x['change'] for x in r['sensitivity']
                                  if x['assumption'] == 'strip_width_m'], [0.0], q)
        self.assertAlmostEqual(rows['lever', 'lubricated']['published'], 0.825, delta=1e-3)
        self.assertAlmostEqual(rows['lever', 'dry']['published'], 0.981, delta=1e-3)
        self.assertAlmostEqual(pc.curve_mean(((0, 1), (1, 3), (3, 3))), 8 / 3)


class Outcomes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = _snapshot()
        cls.result = chk.run_all()

    def test_numbers_as_today(self):
        got = {}
        for r in self.result['numbers']:
            got.setdefault((r['case'], r['quantity'], r['series']), []).append(r)
        self.assertEqual(list(got), list(NUMBERS))
        for key, rows in got.items():
            letters, ratios = NUMBERS[key]
            self.assertEqual(''.join(LETTER[r['outcome'].split(':')[0]] for r in rows), letters, key)
            for r, want in zip(rows, ratios, strict=True):
                self.assertAlmostEqual(r['ratio'], want, delta=1e-3, msg=(key, r['row']))

    def test_every_row_has_its_sensitivities(self):
        for r in self.result['numbers']:
            c = pc.number_case(r['case'])
            want = {(a.key, v) for a in c.assumptions for v in (a.low, a.high) if v != a.value}
            self.assertEqual({(s['assumption'], s['at']) for s in r['sensitivity']}, want)
            self.assertTrue(all(s['refused'] is None for s in r['sensitivity']), r['row'])

    def test_faults_as_today(self):
        got = [(r['case'], r['run'], r['outcome'],
                [(p['id'], p['place'], p['level_from'], p['level_to']) for p in r['places']],
                r['first']['id']) for r in self.result['faults']]
        self.assertEqual(got, FAULTS)

    def test_register_row_has_todays_counts(self):
        s = chk.summary(self.result)
        self.assertEqual(s['measured'], {chk.WITHIN: 6, chk.OUTSIDE: 57, chk.NOT_DECISIVE: 21})
        self.assertEqual((s['faults'][chk.TOP_THREE], s['top_three_by_list_order_only']), (10, 1))
        t = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('Of 84 comparisons with a measurement 6 are within, 57 outside and 21 not '
                      'decisive', t)
        self.assertIn('in the top three in 10 of 18 fault runs, once by list order only', t)

    def test_every_miss_has_a_reading(self):
        for r in self.result['numbers']:
            if r['outcome'] != chk.WITHIN:
                self.assertTrue(chk.reading(r), (r['case'], r['quantity']))
        for r in self.result['faults']:
            if r['outcome'] != chk.TOP_THREE or r['places'][0]['place'] > 1:
                self.assertIn((r['case'], r['run']), chk.FAULT_READINGS)

    def test_the_engine_is_only_read(self):
        self.assertEqual(_snapshot(), self.before)

    def test_document_up_to_date(self):
        def run(path):
            with mock.patch.object(chk, 'run_all', lambda: self.result), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                code = chk.main(['--check', str(path)])
            return code, out.getvalue()
        self.assertEqual(run(ROOT / chk.DOC_PATH), (0, 'up to date\n'))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.md'
            p.write_text('old\n', encoding='utf-8')
            self.assertEqual(run(p)[0], 1)

    def test_document_says_what_it_is(self):
        t = (ROOT / chk.DOC_PATH).read_text(encoding='utf-8')
        self.assertIn('What it is not: agreement with your mill.', t)
        for h in ('## Numbers', '## Faults with a confirmed cause', '## Cases to obtain',
                  '## Not usable', '## What the set cannot test yet',
                  '## Confirmed causes with no entry in the tool',
                  '## Marks per backup-roll turn in published cases'):
            self.assertIn(h, t)
        self.assertEqual(len(pc.NO_ENTRY_CAUSES), 6)
        for c in pc.NUMBER_CASES + pc.FAULT_CASES:
            self.assertIn(c.id, t)


class Listed(unittest.TestCase):
    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_published_cases')
        self.assertLess(i, t.index('&\n', i))
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])      # in a run, not behind its end


if __name__ == '__main__':
    unittest.main()
