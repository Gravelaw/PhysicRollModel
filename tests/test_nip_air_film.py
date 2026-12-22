"""Issue 95, the nip package: the air past the nip of the ironing roll from published formulas,
the friction between laps of the wound-in tension rule, and rolls outside the roll gap as
sources of a repeating mark.

Formulas (read from page images, docs/research/band-screening-2026-11/other-defects-and-nip.md
Part B (1)): rigid rolls, OD-LEE01 eq. 9-10; elastic rolls, OD-TG97 eq. 11 and 13 to 17. Both use
the mean surface speed of the two rolls; the functions take the tool's surface_speed_sum_m_s.
"""
import copy
import json
import math
from pathlib import Path
import unittest

from physicroll import band_app as ba
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_signatures as bs
from physicroll import band_width as bw
from physicroll import limitations as lim
from physicroll import wound_roll as wr
from physicroll.band_report import render_band_report
from tests.test_band_coil_temperature import CW, quick_battery

ROOT = Path(__file__).resolve().parents[1]
MU = 1.8e-5
PA = 101325.0


def rigid_by_hand(r1, r2, u, f):
    """OD-LEE01 eq. 10 written out with u the speed of each surface."""
    R = 2 * r1 * r2 / (r1 + r2)
    return R * (2.4 * MU * u / f + 2.408 * (MU * u / (PA * R)) ** (2 / 3) - 1.8e-6)


class RigidFormula(unittest.TestCase):
    def test_check_value(self):
        # coil radius 0.15 m, nip roll radius 0.1 m, 5 m/s, 200 N/m: about 1.01 um
        h = wr.nip_air_film_rigid_m(0.15, 0.1, 2 * 5.0, 200.0)
        self.assertAlmostEqual(h * 1e6, 1.011, places=3)
        self.assertAlmostEqual(h, rigid_by_hand(0.15, 0.1, 5.0, 200.0), delta=1e-15)

    def test_speed_is_half_the_surface_speed_sum(self):
        # the tool passes surface_speed_sum_m_s = 2 x strip speed (as for the foil-bearing film);
        # the formula's u is the speed of each surface
        for u in (5.0, 10.0, 20.0):
            self.assertAlmostEqual(wr.nip_air_film_rigid_m(0.3, 0.1, 2 * u, 500.0),
                                   rigid_by_hand(0.3, 0.1, u, 500.0), delta=1e-15)

    def test_table_of_the_research_note(self):
        # other-defects-and-nip.md, Part B (1): rigid nip at 200, 500 and 2000 N/m [computed there]
        rows = ((0.15, 5, (1.01, 0.93, 0.89)), (0.15, 20, (3.07, 2.76, 2.60)),
                (0.30, 10, (1.93, 1.74, 1.64)), (0.45, 20, (3.48, 3.05, 2.84)))
        for r, u, want in rows:
            got = [wr.nip_air_film_rigid_m(r, 0.1, 2 * u, f) * 1e6 for f in (200, 500, 2000)]
            for g, w in zip(got, want):
                self.assertAlmostEqual(g, w, delta=0.006, msg=(r, u))

    def test_less_air_with_more_load_more_with_speed(self):
        loads = [100.0, 200.0, 400.0, 800.0, 1600.0]
        films = [wr.nip_air_film_rigid_m(0.3, 0.1, 20.0, f) for f in loads]
        self.assertEqual(films, sorted(films, reverse=True))
        speeds = [2.0, 5.0, 10.0, 20.0, 30.0]
        films = [wr.nip_air_film_rigid_m(0.3, 0.1, 2 * u, 300.0) for u in speeds]
        self.assertEqual(films, sorted(films))
        # far below the foil-bearing film of the wrap without a nip (13 to 95 um in the note)
        self.assertLess(wr.nip_air_film_rigid_m(0.3, 0.1, 20.0, 500.0),
                        0.1 * wr.entrained_air_film_m(0.3, 20.0, 720.0))

    def test_never_negative(self):
        self.assertEqual(wr.nip_air_film_rigid_m(0.15, 0.1, 0.02, 1e5), 0.0)

    def test_range_of_the_computed_cases(self):
        self.assertEqual(wr.nip_film_outside('rigid', (0.102, 0.203), 0.102, 2 * 10.2, 300.0), [])
        out = wr.nip_film_outside('rigid', (0.15, 0.6), 0.04, 2 * 15.0, 500.0)
        self.assertEqual(len(out), 4)
        self.assertIn('coil radius 600 mm', out[0])
        self.assertIn('ironing roll radius 40 mm', out[1])
        self.assertIn('speed 15 m/s (the source covers 7.6 to 12.7 m/s)', out[2])
        self.assertIn('nip load 500 N/m (the source covers up to 370 N/m)', out[3])
        self.assertEqual(len(wr.nip_film_outside('rigid', (0.15,), 0.1, 2 * 7.0, 100.0)), 1)


class ElasticFormula(unittest.TestCase):
    def test_value_of_the_research_note(self):
        # coil 0.30 m, roll 0.1 m, 10 m/s: 4.1, 3.4, 2.9 um at E* = 2 MPa and 2.2, 1.9, 1.6 at
        # 20 MPa for 200, 500, 1000 N/m [computed in the note, one decimal]; here 4.13, 3.41,
        # 2.94 and 2.22, 1.85, 1.61
        for es, want in ((2e6, (4.1, 3.4, 2.9)), (20e6, (2.2, 1.9, 1.6))):
            for f, w in zip((200, 500, 1000), want):
                h = wr.nip_air_film_elastic_m(0.3, 0.1, 20.0, f, es) * 1e6
                self.assertAlmostEqual(h, w, delta=0.06, msg=(es, f))

    def test_formula_written_out(self):
        re_ = 0.3 * 0.1 / 0.4
        u, w, g = MU * 10 / (PA * re_), 200 / (PA * re_), 2e6 / PA
        self.assertAlmostEqual(wr.nip_air_film_elastic_m(0.3, 0.1, 20.0, 200.0, 2e6),
                               re_ * 7.4 * u ** 0.66 * w ** -0.21 * g ** -0.33, delta=1e-15)
        g = 20e6 / PA
        self.assertAlmostEqual(wr.nip_air_film_elastic_m(0.3, 0.1, 20.0, 200.0, 20e6),
                               re_ * 12.5 * u ** 0.71 * w ** -0.2 * g ** -0.23, delta=1e-15)

    def test_fits_by_modulus(self):
        self.assertEqual(wr.nip_elastic_fit(0.69e6)[2], 7.4)
        self.assertEqual(wr.nip_elastic_fit(4.79e6)[2], 7.4)
        self.assertEqual(wr.nip_elastic_fit(4.8e6)[2], 12.5)
        self.assertEqual(wr.nip_elastic_fit(34.47e6)[2], 12.5)
        self.assertIsNone(wr.nip_elastic_fit(0.68e6))
        self.assertIsNone(wr.nip_elastic_fit(35e6))
        with self.assertRaises(ValueError):
            wr.nip_air_film_elastic_m(0.3, 0.1, 20.0, 200.0, 40e6)

    def test_monotonic(self):
        films = [wr.nip_air_film_elastic_m(0.3, 0.1, 20.0, f, 8e6) for f in (100, 300, 900)]
        self.assertEqual(films, sorted(films, reverse=True))
        films = [wr.nip_air_film_elastic_m(0.3, 0.1, 2 * u, 300, 8e6) for u in (3, 10, 30)]
        self.assertEqual(films, sorted(films))

    def test_combined_modulus(self):
        # a 5 MPa rubber cover (Poisson 0.5) on a stack of 38.25 MPa (Poisson 0): about 5.9 MPa
        es = wr.nip_combined_modulus_pa(38.25e6, 0.0, 5e6)
        self.assertAlmostEqual(es, 1 / (1 / 38.25e6 + 0.75 / 5e6))
        self.assertTrue(4.8e6 < es < 34.47e6)

    def test_fit_ranges_of_u_and_w(self):
        # U' 5.9e-9 to 7.36e-8, W' 3.0e-3 to 0.142 (OD-TG97)
        u, w = wr.nip_elastic_parameters(0.3, 0.1, 20.0, 200.0)
        self.assertTrue(5.9e-9 <= u <= 7.36e-8 and 3e-3 <= w <= 0.142)
        self.assertEqual(wr.nip_film_outside('elastic', (0.3,), 0.1, 20.0, 200.0), [])
        out = wr.nip_film_outside('elastic', (0.3,), 0.1, 2 * 40.0, 2000.0)
        self.assertEqual(len(out), 2)
        self.assertIn("the speed parameter U'", out[0])
        self.assertIn("the load parameter W'", out[1])


def _run(**ironing):
    c = quick_battery()
    cw = copy.deepcopy(CW)
    cw['layers'] = 20
    cw['ironing_roll'].update(ironing)
    c['width_model']['coil_winding'] = cw
    return bd.diagnose(c)


class Section(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.today = _run()
        cls.cover_only = _run(cover='steel')
        cls.steel = _run(diameter_m=0.2, cover='steel')
        cls.rubber = _run(diameter_m=0.2, cover='rubber', cover_modulus_pa=5e6)
        cls.rubber_no_modulus = _run(diameter_m=0.2, cover='rubber')

    def test_without_diameter_nothing_changes(self):
        a = copy.deepcopy(self.today['width']['coil_winding'])
        b = copy.deepcopy(self.cover_only['width']['coil_winding'])
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertNotIn('nip_film', a)
        self.assertIn(bw.CW_FLAG_BRACKET, a['flags'])
        self.assertIn('removes none of the air', a['air_cases']['entrained_film']['words'])
        self.assertEqual([f for f in self.today['flags'] if f.startswith('NIP_AIR')], [])

    def test_steel_roll_takes_the_rigid_film_as_the_upper_case(self):
        cw = self.steel['width']['coil_winding']
        nf = cw['nip_film']
        self.assertTrue(nf['used'])
        self.assertEqual(nf['form'], 'rigid')
        coil = self.steel['inputs']['width_model']['coil']
        u = self.steel['inputs']['pass']['exit_speed_m_s']
        self.assertEqual(nf['surface_speed_m_s'], u)
        self.assertAlmostEqual(nf['film_at_core_m'], wr.nip_air_film_rigid_m(
            coil['inner_radius_m'], 0.1, 2 * u, 500.0))
        self.assertAlmostEqual(nf['film_at_core_m'],
                               rigid_by_hand(coil['inner_radius_m'], 0.1, u, 500.0))
        self.assertIn('not verified on aluminium foil', nf['sentence'])
        self.assertIn('no side leakage', nf['sentence'])
        # the lower case stays "no air"; the upper is the nip film, much less than the bound
        self.assertIn('removes all the air', cw['air_cases']['none']['words'])
        self.assertIn('published nip formula', cw['air_cases']['entrained_film']['words'])
        self.assertIn('upper estimate', cw['air_cases_note'])
        gap_nip = cw['air_cases']['entrained_film']['mean_air_gap_under_pressure_m']
        gap_old = self.today['width']['coil_winding']['air_cases']['entrained_film'][
            'mean_air_gap_under_pressure_m']
        self.assertLess(gap_nip, 0.2 * gap_old)
        self.assertGreater(gap_nip, 0.0)
        # flags: the published film in place of the bracket; outside the computed cases here
        # (coil 600 mm, 13 m/s, 500 N/m)
        self.assertNotIn(bw.CW_FLAG_BRACKET, cw['flags'])
        for f in (bw.CW_FLAG_NIP_FILM, bw.CW_FLAG_NIP_OUTSIDE):
            self.assertIn(f, cw['flags'])
            self.assertIn(f, self.steel['flags'])
            self.assertIn(f, bpl.FLAGS)
            self.assertEqual(lim.FLAG_REGISTER[f], ('L-COIL-12',))
        self.assertEqual(len(nf['outside_source_range']), 3)
        # the main result (no air) is the same as today's
        for k in ('per_lane', 'radius_m', 'pressure_pa', 'nip'):
            self.assertEqual(cw[k], self.today['width']['coil_winding'][k])
        json.dumps(self.steel, allow_nan=False)

    def test_rubber_cover_with_modulus_takes_the_elastic_fit(self):
        nf = self.rubber['width']['coil_winding']['nip_film']
        self.assertTrue(nf['used'])
        self.assertEqual(nf['form'], 'elastic')
        er = wr.radial_modulus_pa({'kind': 'ratio_of_hoop_modulus', 'ratio': 100}, 0.0,
                                  hoop_modulus_pa=self.rubber['inputs']['material'][
                                      'youngs_modulus_pa'])
        self.assertAlmostEqual(nf['coil_radial_modulus_pa'], er)
        self.assertAlmostEqual(nf['combined_modulus_pa'], wr.nip_combined_modulus_pa(
            er, bw.wr_poisson(), 5e6))
        self.assertIn(bw.CW_FLAG_NIP_FILM, self.rubber['flags'])

    def test_rubber_cover_without_modulus_keeps_the_bounds(self):
        cw = self.rubber_no_modulus['width']['coil_winding']
        self.assertFalse(cw['nip_film']['used'])
        self.assertIn('modulus of the roll cover is not given', cw['nip_film']['reason'])
        self.assertIn(bw.CW_FLAG_BRACKET, cw['flags'])
        self.assertNotIn(bw.CW_FLAG_NIP_FILM, cw['flags'])
        self.assertIn('the published nip formula is not used here: the modulus of the roll '
                      'cover', cw['air_cases_note'])
        self.assertEqual(cw['air_cases']['entrained_film'],
                         self.today['width']['coil_winding']['air_cases']['entrained_film'])

    def test_cover_outside_the_fits_keeps_the_bounds(self):
        nf = bw._cw_nip_film({'ironing_roll': {'load_per_width_n_m': 500.0, 'diameter_m': 0.2,
                                               'traction_coefficient': 0.1, 'cover': 'rubber',
                                               'cover_modulus_pa': 200e6}},
                             {'inner_radius_m': 0.15, 'outer_radius_m': 0.5},
                             {'kind': 'constant', 'radial_modulus_pa': 100e6}, 70e9, 10.0,
                             wr.AIR_VISCOSITY_PA_S)
        self.assertFalse(nf['used'])
        self.assertIn('outside the published fits', nf['reason'])
        nf = bw._cw_nip_film({'ironing_roll': {'load_per_width_n_m': 500.0, 'diameter_m': 0.2,
                                               'traction_coefficient': 0.1}},
                             {'inner_radius_m': 0.15, 'outer_radius_m': 0.5},
                             {'kind': 'constant', 'radial_modulus_pa': 100e6}, 70e9, 10.0,
                             wr.AIR_VISCOSITY_PA_S)
        self.assertFalse(nf['used'])
        self.assertIn('steel or rubber-covered', nf['reason'])

    def test_report_and_page(self):
        html = render_band_report(self.steel)
        self.assertIn('Air past the ironing roll', html)
        v = bpl._coil_view(self.steel)
        self.assertIn('Air past the ironing roll', v['nip_film_text'])
        self.assertIn('upper estimate', v['nip_film_text'])
        self.assertIn('not checked on aluminium foil', v['nip_film_text'])
        self.assertIsNone(bpl._coil_view(self.today)['nip_film_text'])
        self.assertIn('not estimated', bpl._coil_view(self.rubber_no_modulus)['nip_film_text'])

    def test_validation(self):
        c = quick_battery()
        c['width_model']['coil_winding'] = dict(copy.deepcopy(CW))
        c['width_model']['coil_winding']['ironing_roll'].update(cover='steel',
                                                                cover_modulus_pa=5e6)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('needs cover "rubber"', str(cm.exception))
        c['width_model']['coil_winding']['ironing_roll'].update(cover='glass')
        with self.assertRaises(ValueError):
            bd.validate_case(c)


class FrictionBetweenLaps(unittest.TestCase):
    def test_relabel(self):
        q = bpl.QUESTION_BY_ID['ironing_roll_traction']
        self.assertEqual(q.key, 'width_model.coil_winding.ironing_roll.traction_coefficient')
        self.assertEqual(q.wording,
                         'Friction between one lap of foil and the next, under the ironing roll')
        self.assertEqual(q.help, 'Not published for oily foil; 0.1 is a common first guess.')
        self.assertIn('between one lap and the next', wr.NIP_BASIS)
        self.assertIn('upper limit that holds at low nip load', wr.NIP_BASIS)
        self.assertIn('upper limit', bpl.FLAGS['WOUND_IN_TENSION_CAPPED_AT_YIELD'][0])
        reg = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        row = [x for x in reg.split('\n') if x.startswith('| L-COIL-12 |')][0]
        self.assertIn('friction between one lap and the next', row)
        self.assertIn('upper limit that holds at low nip load', row)


class AppAnswers(unittest.TestCase):
    def test_three_answers_reach_the_case_and_come_back(self):
        p = copy.deepcopy([x for x in bpl.presets(ba.load_worked_examples())
                           if x['id'] == 'example_battery_foil'][0])
        a = bpl.answers_from_case(p['case'])
        a['values'].update(stack_law_kind='ratio_of_hoop_modulus', stack_ratio=100.0,
                           ironing_roll_load=0.5, ironing_roll_traction=0.1,
                           ironing_roll_diameter=200.0, ironing_roll_cover='rubber',
                           ironing_roll_cover_modulus=5.0)
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['width_model']['coil_winding']['ironing_roll'],
                         {'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1,
                          'diameter_m': 0.2, 'cover': 'rubber', 'cover_modulus_pa': 5e6})
        back = bpl.answers_from_case(c)['values']
        self.assertEqual((back['ironing_roll_diameter'], back['ironing_roll_cover'],
                          back['ironing_roll_cover_modulus']), (200.0, 'rubber', 5.0))
        # a steel roll: the cover's modulus (a hidden answer the page still sends) is dropped
        a['values']['ironing_roll_cover'] = 'steel'
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['width_model']['coil_winding']['ironing_roll'],
                         {'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1,
                          'diameter_m': 0.2, 'cover': 'steel'})
        # none of the three: the ironing roll as before
        a['values'].update(ironing_roll_diameter=None, ironing_roll_cover=None,
                           ironing_roll_cover_modulus=None)
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['width_model']['coil_winding']['ironing_roll'],
                         {'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1})

    def test_questions_in_the_coil_group(self):
        coil = dict((g[0], g) for g in bpl.ADDON_GROUPS)['coil'][3]
        i = coil.index('ironing_roll_traction')
        self.assertEqual(coil[i + 1:i + 4], ('ironing_roll_diameter', 'ironing_roll_cover',
                                             'ironing_roll_cover_modulus'))
        for qid in coil[i + 1:i + 4]:
            q = bpl.QUESTION_BY_ID[qid]
            self.assertEqual((q.step, q.unknown, q.ask_first), ('mill', 'null', False))
            self.assertLess(len(q.wording), 50)
        self.assertEqual(bpl.QUESTION_BY_ID['ironing_roll_cover_modulus'].show_if,
                         ('ironing_roll_cover', ('rubber',)))


class MarkSources(unittest.TestCase):
    MILL = dict(work_roll_diameter_m=0.25, backup_roll_diameter_m=0.7,
                deflector_roll_diameters_m=(0.3,))

    def test_ironing_and_entry_rolls_in_the_catalogue(self):
        mill = bs.MillKinematics(**self.MILL, outside_rolls=(
            {'place': 'ironing', 'name': 'ironing roll', 'diameter_m': 0.2},
            {'place': 'entry', 'name': 'entry deflector', 'diameter_m': 0.18}))
        cat = {e['id']: e for e in bs.source_catalogue(mill, 10.0, 0.02,
                                                       entry_exit_thickness_ratio=2.0)}
        ir = cat['ironing_roll']
        self.assertAlmostEqual(ir['strip_pitch_m'], math.pi * 0.2)      # no forward slip
        self.assertAlmostEqual(ir['frequency_hz'], 10.0 / (math.pi * 0.2))
        self.assertEqual(ir['source_group'], 'ironing_roll')
        er = cat['entry_roll:0']
        self.assertAlmostEqual(er['strip_pitch_m'], math.pi * 0.18 * 2.0)  # stretched h0/h1
        self.assertIn('entry deflector', er['description'])
        # the deflector roll as before
        self.assertAlmostEqual(cat['deflector_roll:0']['strip_pitch_m'], math.pi * 0.3)
        hits = bs.match_observed_pitch(list(cat.values()), math.pi * 0.36)
        self.assertEqual(hits[0]['id'], 'entry_roll:0')
        # without the thickness ratio the entry roll has no pitch on the exit strip
        cat2 = {e['id']: e for e in bs.source_catalogue(mill, 10.0, 0.02)}
        self.assertIsNone(cat2['entry_roll:0']['strip_pitch_m'])
        # they mark the strip, they do not drive the stand
        ids = [r['id'] for r in bs.resonance_speeds(mill, 0.02, 150.0)]
        self.assertNotIn('ironing_roll', ids)
        self.assertNotIn('entry_roll:0', ids)
        # without them the catalogue is today's
        plain = bs.source_catalogue(bs.MillKinematics(**self.MILL), 10.0, 0.02,
                                    entry_exit_thickness_ratio=2.0)
        self.assertEqual(plain, [e for e in cat.values()
                                 if e['source_group'] not in bs.OUTSIDE_ROLL_GROUPS])
        self.assertEqual(bpl.words('entry_roll:0'), 'entry-side roll 1')

    def test_rolls_from_the_case(self):
        c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_machine_today.json').read_text(
            encoding='utf-8'))
        rolls = c['setup_check']['along_coil']['idle_rolls']['rolls']
        self.assertEqual([r['side'] for r in rolls], ['exit'])
        self.assertEqual(bd.outside_rolls(c), ())        # exit-side rolls are the deflectors
        extra = copy.deepcopy(rolls[0])
        extra.update(name='entry guide roll', side='entry', diameter_m=0.16)
        rolls.append(extra)
        c['width_model']['coil_winding'] = {'ironing_roll': {'diameter_m': 0.22}}
        self.assertEqual(bd.outside_rolls(c), (
            {'place': 'ironing', 'name': 'ironing roll', 'diameter_m': 0.22},
            {'place': 'entry', 'name': 'entry guide roll', 'diameter_m': 0.16}))


if __name__ == '__main__':
    unittest.main()
