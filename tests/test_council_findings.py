"""The twelve findings of the council review of 2026-12-29, each as the case the reviewers ran.

The slip rule itself (finding 3) is tested in ``test_band_app_issue100_pitch``, the bounds of the
older quantities in ``test_band_app_plausible_mill``.
"""
import copy
import json
import math
from pathlib import Path
import re
import types
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_products as bp
from physicroll import band_report as brep
from physicroll import band_survey as bsv
from physicroll import band_width as bw
from physicroll import benchmarks
from physicroll import output_energy
from physicroll import plausible
from physicroll import setup_check as sc
from physicroll.foil_bite import solve_mattress_bite
from tests.test_band_app_plausible_mill import said
from tests.test_engine_text_corrections import ARTIFACTS, DEMOS, demo
from tests import before_a12
from tests.test_verify_additive import at, changed_again, recorded_result, va

ROOT = Path(__file__).resolve().parents[1]
CHATTER, FIFTH = 'third_octave_self_excited_chatter', 'fifth_octave_roll_stack_resonance'
WORK, BACKUP = 'work_roll_borne_marks', 'backup_roll_borne_marks'
TORSION = 'torsional_or_low_frequency_drive_vibration'
SKID = 'skidding_loss_of_forward_slip'
D_W = 0.27


def scenario(name):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json')
                      .read_text(encoding='utf-8'))


def bare(name='battery_foil', **pass_):
    """A demo without the parts the cause rules here do not read, and with nothing observed."""
    c = scenario(name)
    for k in ('width_model', 'tribology', 'hardening', 'gauge_control', 'incoming_variation',
              'measurement', 'schedule', 'drive'):
        c.pop(k, None)
    c['observation'] = {k: [] if isinstance(v, list) else None
                        for k, v in c['observation'].items()}
    c['pass'].update(pass_)
    return c


SHEET = dict(entry_thickness_m=2.6e-4, exit_thickness_m=1.35e-4, mean_flow_stress_pa=150e6,
             entry_tension_pa=30e6, exit_tension_pa=35e6, exit_speed_m_s=10.0)


def hyp(r, hid):
    return next(h for h in r['hypotheses'] if h['id'] == hid)


def ev(r, hid, start):
    return next(e for e in hyp(r, hid)['evidence'] if e['criterion'].startswith(start))


class SkiddingRemedy(unittest.TestCase):
    """Finding 1: at low friction a higher reduction lowers the forward slip."""

    @staticmethod
    def slip(reduction, mu):
        return solve_mattress_bite(50e-6, 50e-6 * (1 - reduction), 1.0, 0.135, 175e6, mu, 35e6,
                                   40e6)['forward_slip_fraction']

    def test_the_model_falls_with_the_reduction_at_low_friction(self):
        a, b, c = (self.slip(x, 0.010) for x in (0.30, 0.40, 0.50))
        self.assertGreater(a, b)
        self.assertGreater(b, c)
        self.assertLess(c, 0.005)               # the threshold of the skidding screen

    def test_the_remedy_does_not_raise_the_reduction(self):
        levers = next(h[4] for h in bd.HYPOTHESES if h[0] == SKID)
        text = ' '.join(levers)
        self.assertNotIn('raise reduction', text)
        self.assertIn('lower the reduction', text)
        self.assertIn('raise the exit tension', text)
        self.assertIn('exit gauge', text)       # what else these move on a foil mill


class MissingRollGap(unittest.TestCase):
    """Finding 2: a pass the roll-gap model cannot solve was headed "within"."""

    @classmethod
    def setUpClass(cls):
        c = scenario('setup_check')
        c['schedule'][4].update(exit_thickness_m=6e-6)          # 30 to 6 µm: no result
        for k in ('entry_reel_tension_range_n', 'exit_reel_tension_range_n'):
            c['mill_limits'][k] = None
        c = bpl.apply_profile(c, 'quick')[0]
        cls.r = bd.diagnose(c, path='setup')
        cls.v = bpl.plain_summary(cls.r, c, bpl.value_origins(c), own_mill=True)['setup_view']

    def test_the_headline_says_it_first(self):
        h = self.v['headline']
        self.assertEqual(h['kind'], 'no_comparison')
        self.assertIn('was not calculated', h['text'])
        self.assertIn('not calculated. The roll-gap model gave no result.', h['short'])
        self.assertLessEqual(bpl.word_count(h['short']), bpl.SCREEN_HEADLINE_WORDS)
        self.assertNotIn('within', h['text'] + h['short'])
        self.assertEqual(bpl.run_result_words(self.v), 'F2 not calculated: no roll-gap result')

    def test_the_pass_is_counted_as_not_calculated(self):
        self.assertTrue(self.v['closest_counts'].endswith(', 1 not calculated.'))
        p = self.v['passes'][-1]
        self.assertTrue(p['not_calculated'])
        self.assertIsNone(p['closest'])
        self.assertEqual(p['not_checked'], sc.NO_ROLL_GAP_RESULT)
        rows = [r for g in p['groups'] for r in g['rows']]
        self.assertTrue(rows)                   # what needs no roll gap stays in the table
        self.assertFalse(any(r['closest'] for r in rows))
        self.assertFalse(any(q['not_calculated'] for q in self.v['passes'][:-1]))

    def test_the_report_says_the_same(self):
        html = brep.render_band_report(self.r)
        self.assertIn('not calculated', html)
        self.assertIn('Its roll force, slip and thickness are not checked.', html)
        self.assertEqual(brep.SC_NO_RESULT, sc.NO_ROLL_GAP_RESULT)


class MarkAtOneRollTurn(unittest.TestCase):
    """Finding 3: 882 mm marks, 280 mm work roll, 30 to 15 µm, model slip 47 %."""

    def run_case(self, exit_m):
        c = bare(work_roll_radius_m=0.14, entry_thickness_m=30e-6, exit_thickness_m=exit_m,
                 exit_speed_m_s=10.0)
        c['observation'].update(orientation='transverse', faces='one', pitch_observations=[
            {'exit_speed_m_s': u, 'pitch_m': 0.882} for u in (10.0, 20 / 3)])
        return bd.diagnose(c)

    def test_the_work_roll_is_listed_before_the_backup_roll(self):
        for um in (15, 17):
            with self.subTest(exit_um=um):
                r = self.run_case(um * 1e-6)
                self.assertGreater(r['bite']['forward_slip_fraction'], 0.3)
                self.assertEqual(r['hypotheses'][0]['id'], WORK)
                self.assertEqual(hyp(r, WORK)['model_prediction']['mark_count_used'], 1)
                self.assertGreaterEqual(hyp(r, WORK)['score'], hyp(r, BACKUP)['score'])
                for h in (WORK, BACKUP):        # an untrusted slip never matches strongly
                    self.assertEqual(ev(r, h, 'pitch = pi*D')['weight'], 'weak')


class TwoBackupRollsWithATrustedSlip(unittest.TestCase):
    """Finding 3, the other side: a slip that is reliable still names the one roll of a pair."""

    def test_the_bottom_roll_is_named(self):
        c = bare(**SHEET)
        c['kinematics']['backup_roll_diameter_m'] = 0.735
        c['roll_set'] = {'backup_roll_diameters_m': [0.75, 0.72], 'work_roll_diameters_m': None,
                         'ground_on': '2026-12-01', 'provenance': 'test: synthetic, not a mill'}
        slip = bd.diagnose(copy.deepcopy(c))['bite']['forward_slip_fraction']
        c['observation'].update(orientation='transverse', pitch_observations=[
            {'exit_speed_m_s': u, 'pitch_m': math.pi * 0.72 * (1 + slip)} for u in (10.0, 7.0)])
        r = bd.diagnose(c)
        e = ev(r, BACKUP, 'pitch = pi*D')
        self.assertEqual((e['verdict'], e['weight']), ('SUPPORTS', 'strong'))
        self.assertIn('the bottom backup roll', e['criterion'])


class TorsionalVibration(unittest.TestCase):
    """Finding 4: a mark once per work-roll turn ranked as a vibration of the drive."""

    @classmethod
    def setUpClass(cls):
        slip = bd.diagnose(bare(**SHEET))['bite']['forward_slip_fraction']
        cls.turn = math.pi * D_W * (1 + slip)

    def run_case(self, *speeds, **obs):
        c, turn = bare(**SHEET), self.turn
        c['observation'].update(orientation='transverse', pitch_observations=[
            {'exit_speed_m_s': u, 'pitch_m': obs.get('pitch_m') or turn} for u in speeds])
        return bd.diagnose(c)

    def test_one_speed(self):
        r = self.run_case(10.0)
        self.assertEqual(r['hypotheses'][0]['id'], WORK)
        self.assertEqual(hyp(r, TORSION)['score'], 0)
        self.assertIn('one turn of the work roll', ev(r, TORSION, 'observed freq')['expected'])

    def test_a_spacing_that_keeps_at_two_speeds_speaks_against(self):
        e = ev(self.run_case(10.0, 7.0), TORSION, 'pitch-speed law')
        self.assertEqual((e['verdict'], e['weight']), ('CONTRADICTS', 'moderate'))

    def test_a_spacing_of_no_roll_counts_as_before(self):
        r = self.run_case(10.0, pitch_m=0.70)
        e = ev(r, TORSION, 'observed freq')
        self.assertEqual((e['verdict'], e['weight']), ('SUPPORTS', 'strong'))
        self.assertEqual(e['expected'], '5-30 Hz; above 60 Hz contradicts')


class ChatterFromTheOrientationAlone(unittest.TestCase):
    """Finding 5: marks across the strip and nothing else made chatter lead."""

    def run_case(self, name='battery_foil', **obs):
        c = bare(name, **(SHEET if name == 'battery_foil' else {}))
        c['observation'].update(orientation='transverse', **obs)
        return bd.diagnose(c)

    def test_no_cause_leads(self):
        for name in ('battery_foil', 'thin_gauge_chatter'):
            with self.subTest(case=name):
                r = self.run_case(name)
                self.assertEqual(r['leading_hypotheses'], [])
                e = ev(r, CHATTER, 'speed margin')
                self.assertEqual((e['verdict'], e['weight']), ('NEUTRAL', None))
                self.assertIn('counted only with a supporting observation', e['observed'])

    def test_it_counts_beside_another_sign_of_chatter(self):
        r = self.run_case(gauge_variation_detected=True)
        e = ev(r, CHATTER, 'speed margin')
        self.assertEqual(e['verdict'], 'SUPPORTS')
        self.assertNotIn('counted only', e['observed'])
        self.assertIn(CHATTER, r['leading_hypotheses'])


class StartingStrength(unittest.TestCase):
    """Finding 6: 180 MPa for can stock and for 99.99 % foil."""

    def test_the_published_strengths(self):
        for pid, mpa in (('can_body_stock', 305), ('can_end_stock', 440),
                         ('capacitor_anode_foil_high_voltage', 115),
                         ('capacitor_anode_foil_low_voltage', 132.5)):
            with self.subTest(product=pid):
                e = bp.estimated_flow_stress(pid)
                self.assertAlmostEqual(e['value_pa'], mpa * 1e6)
                self.assertEqual(e['origin'], 'published')
                self.assertTrue(e['sources'] and set(e['sources']) <= set(bp.sources()))
                self.assertIn(e['read_tag'], bp.READ_STATUSES)

    def test_they_are_the_numbers_of_the_limit_rows(self):
        text = (ROOT / 'physicroll' / 'band_products.py').read_text(encoding='utf-8')
        for row in ("_r(280, 330, 'MPa', 'PQS-GB40319', 'Rm, 3104-H19",
                    "_r(400, 480, 'MPa', 'PQS-GB40319', 'Rm, 5182-H19",
                    "_min(150, 'MPa', 'BF-S36', 'Rm, 1A90-H18"):
            self.assertIn(row, text)
        self.assertEqual([v[1] for v in bsv.AS_ROLLED_STRENGTH.values()][:2],
                         [(280e6, 330e6), (400e6, 480e6)])

    def test_the_others_keep_theirs(self):
        self.assertEqual(bp.estimated_flow_stress('household_foil')['origin'], 'assumed')
        self.assertEqual(bp.estimated_flow_stress('battery_collector_foil')['value_pa'], 180e6)


class HandsOnChecks(unittest.TestCase):
    """Finding 7: a check at a roll, a wiper or a turning coil without the mill stopped."""
    STILL = re.compile(r'stopped|stands still|standing coil|Stop the reel')
    HANDS = re.compile(r'\b[Ff]eel (?:the|each)|\b(?<!how )[Cc]lean (?:the|them)|[Ss]trike a')

    def test_every_check_done_by_hand_at_the_mill_says_so(self):
        texts = [r.check for k in bf.KIND_WORDS if k != 'bands' for r in bf.rules_of(k)]
        texts += list(bf.SHORT_CHECKS.values()) + [t for _, t in bw.FOIL_MEASUREMENTS]
        hands = [t for t in texts if self.HANDS.search(t)]
        self.assertGreaterEqual(len(hands), 8)
        for t in hands:
            self.assertRegex(t, self.STILL)

    def test_the_line_beside_every_list(self):
        self.assertIn('locked out', bf.STANDSTILL_LINE)
        self.assertEqual(assets.APP_JS.count(bf.STANDSTILL_LINE), 2)
        r = {'recommended_next_measurements': ['x'], 'inputs': {}}
        self.assertIn(bf.STANDSTILL_LINE, brep._next_blocks(r)[0])


class FoilTorque(unittest.TestCase):
    """Finding 8: the foil torque was called an upper estimate; the measured one is higher."""

    def test_the_measured_torque_is_above_the_models(self):
        for cid in ('BT-V2-R89', 'BT-V2-R135'):
            q = next(q for q in benchmarks._CASES[cid]()['quantities'] if q['name'] == 'q_bar')
            self.assertEqual(q['reference_value'], 480.0)
            self.assertLess(q['ratio_project_to_reference'], 0.7)
            self.assertAlmostEqual(q['project_value'] / q['recorded_project_value'], 1, places=6)

    def test_no_text_calls_it_an_upper_estimate(self):
        texts = [' '.join(bpl.FLAGS['POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP'][:2]),
                 next(t for t in output_energy.LIMITATIONS if 'forward slip' in t),
                 next(x for x in (ROOT / 'docs' / 'limitations.md').read_text(
                     encoding='utf-8').splitlines() if x.startswith('| L-LIM-03 |'))]
        for t in texts:
            self.assertNotIn('upper estimate', t)
            self.assertIn('too high or too low', t)


class FireRow(unittest.TestCase):
    """Finding 9: "within" below the flash point read as a clearance."""

    def row(self, flash_k):
        c = scenario('setup_check')
        c['tribology']['oil_flash_point_k'] = flash_k
        r = bd.diagnose(bpl.apply_profile(c, 'quick')[0], path='setup')
        return next(x for p in r['setup_check']['passes'] for x in p['rows']
                    if x['class_id'] == 'fire' and x['status'] in ('WITHIN_LIMIT',
                                                                   'LIMIT_NOT_ENTERED'))

    def test_the_note_and_the_published_range(self):
        self.assertIn(sc.FIRE_NOTE, json.dumps(self.row(273.15 + 200), ensure_ascii=False))
        self.assertIn('no fire clearance', bpl.ROW_TAGS['fire'])
        self.assertLessEqual(len(bpl.ROW_TAGS['fire'].split()), bpl.ROW_TAG_WORDS)
        x = self.row(None)
        self.assertEqual(x['status'], 'LIMIT_NOT_ENTERED')
        self.assertIn('74 to 110 °C', json.dumps(x, ensure_ascii=False))


class SkiddingWithAnUntrustedSlip(unittest.TestCase):
    """Finding 10: a slip that is not reliable cleared the roll of skidding."""

    def test_the_large_slip_counts_neither_way(self):
        r = bd.diagnose(bare(entry_thickness_m=30e-6, exit_thickness_m=15e-6))
        self.assertGreater(r['bite']['forward_slip_fraction'], 0.15)
        e = ev(r, SKID, 'forward slip')
        self.assertEqual((e['verdict'], e['weight']), ('NEUTRAL', None))
        self.assertIn('not counted', e['observed'])

    def test_a_trusted_slip_still_speaks_against(self):
        e = ev(bd.diagnose(bare(**SHEET)), SKID, 'forward slip')
        self.assertEqual((e['verdict'], e['weight']), ('CONTRADICTS', 'moderate'))

    def test_no_neutral_point_can_mean_skidding(self):
        ctx = types.SimpleNamespace(
            screens={'forward_slip': None, 'film_regime': None}, slip=0.0, law=None,
            obs={'orientation': None}, bite_error='no neutral point (outside the model domain)')
        self.assertIn('rolls skid', bd._h_skid(ctx)[0][0]['expected']
                      + bd._h_skid(ctx)[0][0]['observed'])
        ctx.bite_error = 'reduction outside the model domain'
        self.assertNotIn('rolls skid', bd._h_skid(ctx)[0][0]['observed'])


class UnitSlipsOfTheStand(unittest.TestCase):
    """Finding 11: a span of 4 mm, a roll of 1.1 kg and a Poisson ratio of 300 were taken."""
    SLIPS = (('entry_span', 4, 'Did you mean 4 m (4000 mm)?'),
             ('exit_span', 3, 'Did you mean 3 m (3000 mm)?'),
             ('wr_mass', 1.1, 'Did you mean 1.1 t (1100 kg)?'),
             ('bur_mass', 9, 'Did you mean 9 t (9000 kg)?'),
             ('roll_poisson', 300, 'higher than any solid has'),
             ('stand_damping', 3, 'Did you mean 3 % (0.03)?'),
             ('roll_modulus', 210000, 'Did you mean 210000 MPa (210 GPa)?'),
             ('strip_modulus_spans', 70000, 'Did you mean 70000 MPa (70 GPa)?'),
             ('roll_contact_stiffness', 20, 'Did you mean 20 MN/mm (20000 kN/mm)?'),
             ('deflector_diameters', [0.25], 'Did you mean 0.25 m (250 mm)?'))

    def test_refused_with_the_likely_unit(self):
        for qid, value, words in self.SLIPS:
            with self.subTest(qid=qid):
                self.assertIn(words, said(qid, value))

    def test_real_values_pass(self):
        for qid, value in (('entry_span', 600), ('exit_span', 12000), ('wr_mass', 60),
                           ('bur_mass', 90000), ('roll_poisson', 0.22), ('stand_damping', 0.005),
                           ('roll_modulus', 640), ('strip_modulus_spans', 55),
                           ('roll_contact_stiffness', 5000), ('deflector_diameters', [60, 800])):
            with self.subTest(qid=qid):
                self.assertEqual(said(qid, value), '')

    def test_the_radius_must_be_positive(self):
        c = scenario('mill_data')
        c['width_model']['deflector_roll_radius_m'] = -0.125
        with self.assertRaisesRegex(ValueError, 'deflector_roll_radius_m must be positive'):
            bd.validate_case(c)

    def test_every_bound_has_its_reason(self):
        for b in plausible.BOUNDS:
            self.assertGreater(len(b.reason), 30, b.id)


class VersionsOfTwoRuns(unittest.TestCase):
    """Finding 12: two runs of different versions were compared without a word."""

    def test_the_note(self):
        note, v = band_app.version_note, {'package': '0.4.0', 'code': 'a'}
        self.assertEqual(note(v, dict(v)), '')
        self.assertEqual(note({'package': '0.4.0'}, {'package': '0.4.0', 'code': None}), '')
        self.assertIn('(0.3.0 and 0.4.0)', note({'package': '0.3.0'}, v))
        self.assertEqual(note(dict(v, code='b'), v), band_app.CODE_DIFFERS_TEXT)
        src = {'package': band_app.SOURCE_CHECKOUT}         # recorded before the code state was
        self.assertEqual(note(src, dict(src, code='a')), band_app.VERSION_UNKNOWN_TEXT)
        self.assertEqual(note(None, v), band_app.VERSION_UNKNOWN_TEXT)

    def test_a_run_records_the_state_of_the_code(self):
        self.assertRegex(band_app.engine_version()['code'], r'^[0-9a-f]{12}$')
        self.assertEqual(band_app.code_state(), band_app.engine_version()['code'])

    def test_the_page_shows_it(self):
        self.assertIn('d.version_note', assets.APP_JS)
        self.assertIn('cmp.version_note', assets.APP_JS)


class TheExamples(unittest.TestCase):
    """The ninth recorded exception (SPEC29 amendment A11)."""

    def test_each_recorded_place_holds_the_recorded_value(self):
        ninth, *later_blocks = va.recorded_blocks()[4:]
        self.assertEqual(set(ninth), {f'{n}-demo.result.json' for n in DEMOS}
                         | {'product-survey.result.json'})
        for name, paths in ninth.items():
            committed, later = recorded_result(name, later_blocks)
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                if changed_again(name, path, after, later):
                    continue
                if after is None:
                    self.assertRaises((KeyError, IndexError), at, committed, path)
                else:
                    self.assertEqual(va.digest(at(committed, path.removesuffix(' (list)'))),
                                     after, path)

    def test_no_cause_that_fits_moved(self):
        """Only causes that do not fit changed places: the skidding cause rose by 2, the drive
        vibration of the bearing example fell by 2."""
        ninth, tenth = va.recorded_blocks()[4:6]
        for n in DEMOS:
            name = f'{n}-demo.result.json'
            again = '' in tenth.get(name, {})                # SPEC29 A12: other inputs
            hyps = (before_a12.result(f'{n}-demo') if again else demo(n))['hypotheses']
            for path in ninth[f'{n}-demo.result.json']:
                m = re.match(r'\.hypotheses\[(\d+)\]\.id$', path)
                if m:
                    self.assertEqual(hyps[int(m[1])]['standing'], 'CONTRADICTED', (n, path))


if __name__ == '__main__':
    unittest.main()
