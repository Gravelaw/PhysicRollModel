"""SPEC19 package 11 in the engine: ironing roll and air in the coil (``width.coil_winding``)
and the coil temperature (``width.coil_temperature``), beside the present checks."""
import copy
import json
from pathlib import Path
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_width as bw
from physicroll.band_report import render_band_report

ROOT = Path(__file__).resolve().parents[1]


def quick_battery():
    c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json').read_text(
        encoding='utf-8'))
    for k in ('flatness_control', 'zone_step_test', 'friction_stripe_screen'):
        c['width_model'][k] = None
    c['model_options']['thermal_sensitivity'] = 'off'
    c['width_model']['numerics'] = {'axial_cell_m': 0.02, 'radial_cells': 6, 'time_step_s': 5.0}
    c['schedule'] = []
    return c


CW = {'radial_law': {'kind': 'ratio_of_hoop_modulus', 'ratio': 100}, 'provenance': 'unit test',
      'layers': 40, 'ironing_roll': {'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1}}
CT = {'surface_htc_w_m2k': 8.0, 'ambient_temperature_k': 298.15,
      'strip_conductivity_w_mk': 200.0, 'gap_medium': 'air', 'provenance': 'unit test'}


def _strip(r):
    r = copy.deepcopy(r)
    w = r['width']
    w.pop('coil_temperature', None)
    w['coil_winding'] = {'not_supplied': True}
    r['thermal_check'].pop('coil_temperature_beside', None)
    r['flags'] = [f for f in r['flags'] if f not in bw.CW_TOP_FLAGS + bw.CT_TOP_FLAGS]
    for k in ('coil_winding', 'coil_thermal', 'deflector_roll_roughness_rq_m'):
        r['inputs']['width_model'].pop(k, None)
    return r


class Sections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = bd.diagnose(quick_battery())
        c = quick_battery()
        c['width_model']['coil_winding'] = copy.deepcopy(CW)
        c['width_model']['deflector_roll_roughness_rq_m'] = 0.2e-6
        c['width_model']['coil_thermal'] = copy.deepcopy(CT)
        cls.on = bd.diagnose(c)
        c2 = copy.deepcopy(c)
        c2['width_model']['local_coupling'] = None
        c2['width_model']['coil_thermal']['interlayer_gap_m'] = 0.5e-6
        c2['width_model']['coil_thermal']['gap_medium'] = 'oil'
        cls.no_local = bd.diagnose(c2)

    def test_nip_bounds_and_air(self):
        cw = self.on['width']['coil_winding']
        self.assertEqual(cw['air_mode'], 'none')
        self.assertIn('removes all the air', cw['air_cases']['none']['words'])
        self.assertIn('removes none of the air', cw['air_cases']['entrained_film']['words'])
        self.assertIn('coil diameter profile', cw['air_cases_note'])
        self.assertIn(bw.CW_FLAG_BRACKET, self.on['flags'])
        lo = max(p['max_pressure_pa'] for p in cw['air_cases']['none']['per_lane'])
        hi = max(p['max_pressure_pa'] for p in cw['air_cases']['entrained_film']['per_lane'])
        self.assertLess(hi, lo)                         # the entrained case is softer
        self.assertAlmostEqual(cw['nip']['wound_in_tension_pa'], 30e6 + 0.1 * 500.0 / 30e-6)
        ae = cw['air_entrainment']
        self.assertLess(abs(ae['film_at_core_m'] / 20.6e-6 - 1), 2e-3)
        self.assertIn('upper bound', ae['note'])
        self.assertEqual(cw['deflector_roll']['traction'], 'LIKELY_LOST')

    def test_coil_temperature_with_package_1(self):
        ct = self.on['width']['coil_temperature']
        self.assertEqual(ct['status'], bw.CT_STATUS)
        self.assertAlmostEqual(ct['winding_temperature_k'],
                               self.on['process']['heating']['operating']['exit_temperature_k'])
        self.assertIn('entrained-film bound', ct['conductivities']['gap_basis'])
        self.assertLess(ct['conductivities']['radial_w_mk'], ct['conductivities']['axial_w_mk'])
        self.assertTrue(ct['per_lane'])
        self.assertTrue(ct['lane_stress_on_cooling_pa'])
        rows = ct['limit_rows']
        self.assertEqual({r['limit'] for r in rows}, {'entering_final_pass', 'leaving_final_pass',
                                                      'elongation_decay_above'})
        for r in rows:
            self.assertTrue(r['source'])
        hot = [r['hottest_k'] for r in ct['cooling']]
        self.assertEqual(hot, sorted(hot, reverse=True))
        self.assertIn(bw.CT_FLAG_UPPER, self.on['flags'])
        beside = self.on['thermal_check']['coil_temperature_beside']
        self.assertIn('unchanged', beside['note'])

    def test_each_hold_time_is_the_solution_at_that_time(self):
        # the default three hold times: the first row equals a run of that hold time alone, the
        # second a run of the first two (no later hold time changes an earlier row)
        from physicroll import wound_roll as wr
        ct = self.on['width']['coil_temperature']
        cond = ct['conductivities']
        coil = self.on['inputs']['width_model']['coil']
        case = self.on['inputs']
        ta, tw = CT['ambient_temperature_k'], ct['winding_temperature_k']
        holds = [r['time_s'] for r in ct['cooling']]
        self.assertEqual(holds, list(bw.CT_DEFAULT_HOLD_TIMES_S))
        for k in (1, 2):
            c = wr.coil_cooling(inner_radius_m=coil['inner_radius_m'],
                                outer_radius_m=coil['outer_radius_m'],
                                width_m=case['pass']['width_m'],
                                surface_htc_w_m2k=CT['surface_htc_w_m2k'],
                                k_radial_w_mk=cond['radial_w_mk'], k_axial_w_mk=cond['axial_w_mk'],
                                rho_c_j_m3k=cond['volumetric_heat_capacity_j_m3k'],
                                hold_times_s=holds[:k])
            row, eng = c['rows'][-1], ct['cooling'][k - 1]
            self.assertAlmostEqual(eng['time_s'], holds[k - 1])
            self.assertAlmostEqual(eng['hottest_k'], ta + row['hottest'] * (tw - ta), places=9)
            self.assertAlmostEqual(eng['mean_k'], ta + row['mean'] * (tw - ta), places=9)
        # the time to fall below a limit is read from the segment-by-segment history
        for r in ct['limit_rows']:
            t = r['time_to_fall_below_s']
            self.assertTrue(t is None or 0.0 <= t <= holds[-1], r)

    def test_event_local_sources_on_the_quick_grid(self):
        # 20 mm cells: a cell centre on the strip edge; band_local used a0 <= z <= a1 while the
        # shape chain used |z - c| <= w/2*(1 + 1e-12): FAILED "the shape grid differs" before
        for r in (self.base, self.on):
            for ev in r['width']['thermal_events']['events']:
                ls = ev['local_sources']
                self.assertNotEqual(ls['status'], 'FAILED', ls.get('error'))
                self.assertIn('at_20_s', ls)
            self.assertEqual(r['width']['failures'], [])

    def test_one_rule_for_inside_the_strip(self):
        from physicroll import band_local as bl
        from physicroll import strip_shape as ss
        import types
        c, w = 0.6, 1.2                          # edges 0.0 and 1.2
        eps = 1e-15
        z = [-1e-9, -eps, 0.0, eps, 0.6, 1.2 - eps, 1.2, 1.2 + eps, 1.2 + 1e-9]
        want = [1, 2, 3, 4, 5, 6, 7]             # on the edge and a rounding error either side
        self.assertEqual(ss.strip_sample_indices(z, c, w), want)
        self.assertEqual(bw._inside(z, c, w), want)
        th = types.SimpleNamespace(centre=c, width=w, positions=[0.6], levels=[1.0],
                                   header=types.SimpleNamespace(
                                       weight_profile=lambda zz, lv: [1.0] * len(zz),
                                       flow_profile=lambda zz, lv: [1.0] * len(zz)))
        idx, zs, _, _ = bl._strip_samples(th, {'z_m': z, 'strip_start_m': 0.0,
                                               'strip_end_m': 1.2})
        self.assertEqual(idx, want)

    def test_three_regimes(self):
        # cooling (the case), warming (ambient above the winding temperature: before, the
        # "hottest" column held the coldest point, 331.12 K under a mean of 333.74 K and an
        # outer surface of 349.45 K) and at ambient (no division by zero)
        case = bd.validate_case(self.on['inputs'])
        ct0 = self.on['width']['coil_temperature']
        self.assertEqual(ct0['regime'], 'cooling')
        for r in ct0['cooling']:
            self.assertGreaterEqual(r['hottest_k'], max(r['mean_k'], r['outer_surface_mid_width_k']))
            self.assertLessEqual(r['coldest_k'], min(r['mean_k'], r['outer_surface_mid_width_k']))

        def run(t_wind, ambient):
            res = copy.deepcopy(self.on)
            res['process']['heating']['operating']['exit_temperature_k'] = t_wind
            c = copy.deepcopy(case)
            c['width_model']['coil_thermal']['ambient_temperature_k'] = ambient
            c['width_model']['coil_thermal']['hold_times_s'] = [3600.0]
            return bw.coil_temperature_section(c, res)
        warm = run(330.0, 400.0)
        self.assertEqual(warm['regime'], 'warming')
        self.assertIn('colder than its surroundings and warms up', warm['regime_words'])
        row = warm['cooling'][0]
        self.assertTrue(330.0 < row['coldest_k'] < row['mean_k'] < row['hottest_k'] < 400.0, row)
        self.assertGreaterEqual(row['hottest_k'], row['outer_surface_mid_width_k'])
        # the warming regime's hottest point is the outer corner AT the boundary
        from physicroll import wound_roll as wr
        cond = warm['conductivities']
        coil = self.on['inputs']['width_model']['coil']
        cc = wr.coil_cooling(inner_radius_m=coil['inner_radius_m'],
                             outer_radius_m=coil['outer_radius_m'],
                             width_m=self.on['inputs']['pass']['width_m'],
                             surface_htc_w_m2k=CT['surface_htc_w_m2k'],
                             k_radial_w_mk=cond['radial_w_mk'], k_axial_w_mk=cond['axial_w_mk'],
                             rho_c_j_m3k=cond['volumetric_heat_capacity_j_m3k'],
                             hold_times_s=[3600.0])['rows'][0]
        corner = cc['theta_r_outer_surface'] * cc['theta_z_end_face']
        self.assertAlmostEqual(row['hottest_k'], 400.0 + corner * (330.0 - 400.0), places=9)
        for lr in warm['limit_rows']:
            self.assertEqual(lr['time_to_fall_below_status'], 'COIL_WARMS_NOT_COOLS')
            self.assertIsNone(lr['time_to_fall_below_s'])
            self.assertIn('does not apply', lr['reason'])
        same = run(330.0, 330.0)
        self.assertEqual(same['regime'], 'at_ambient')
        r0 = same['cooling'][0]
        for k in ('hottest_k', 'coldest_k', 'mean_k', 'outer_surface_mid_width_k'):
            self.assertAlmostEqual(r0[k], 330.0, places=9)
        for lr in same['limit_rows']:
            self.assertEqual(lr['time_to_fall_below_status'], 'AT_AMBIENT_ALREADY')
        # readers
        for sec, words in ((warm, 'warms up'), (same, 'already the surrounding temperature')):
            res = copy.deepcopy(self.on)
            res['width']['coil_temperature'] = sec
            view = bpl._coil_view(res)['temperature']
            self.assertIn(words, view['text'])
            html = render_band_report(res)
            self.assertIn(sec['regime_words'], html)
        # the cooling case's numbers are those of the formula before the regimes
        cool = run(ct0['winding_temperature_k'], CT['ambient_temperature_k'])
        for a, b in zip(cool['cooling'], ct0['cooling']):
            self.assertAlmostEqual(a['hottest_k'], b['hottest_k'], places=9)

    def test_lane_cooling_stress_is_force_free(self):
        E = 70e9
        H = 30e-6
        # reviewer: five 50 mm lanes at 300 K and a last 10 mm lane at 360 K; the unweighted
        # mean (310 K) put a mean stress of -12.7 MPa on the coil
        lanes = [{'width_m': 0.05, 'thickness_m': H}] * 5 + [{'width_m': 0.01, 'thickness_m': H}]
        temps = [300.0] * 5 + [360.0]
        ref, d = bw.lane_cooling_stress(lanes, temps, E)
        self.assertAlmostEqual(ref, 302.3077, places=4)
        force = sum(x['width_m'] * x['thickness_m'] * s for x, s in zip(lanes, d))
        self.assertLess(abs(force), 1e-9 * max(abs(v) for v in d) * 0.26 * H)
        # equal lanes: the plain mean, as before (pinned)
        eq = [{'width_m': 0.05, 'thickness_m': H}] * 3
        ref, d = bw.lane_cooling_stress(eq, [300.0, 310.0, 320.0], E)
        self.assertEqual(ref, 310.0)
        for got, want in zip(d, (-16.52e6, 0.0, 16.52e6)):
            self.assertAlmostEqual(got, want, delta=1e-3)
        # splitting a lane into two half lanes at its temperature changes nothing
        split = lanes[:4] + [{'width_m': 0.025, 'thickness_m': H}] * 2 + lanes[5:]
        ref2, d2 = bw.lane_cooling_stress(split, [300.0] * 6 + [360.0], E)
        self.assertAlmostEqual(ref2, 302.3077, places=4)
        self.assertAlmostEqual(d2[-1], bw.lane_cooling_stress(lanes, temps, E)[1][-1], delta=1e-6)
        # thinner lanes count less
        thin = [{'width_m': 0.05, 'thickness_m': H}, {'width_m': 0.05, 'thickness_m': H / 2}]
        self.assertAlmostEqual(bw.lane_cooling_stress(thin, [300.0, 330.0], E)[0], 310.0)

    def test_coil_temperature_without_package_1(self):
        ct = self.no_local['width']['coil_temperature']
        self.assertEqual(ct['status'], bw.CT_STATUS)
        self.assertIsNone(ct['per_lane'])
        self.assertAlmostEqual(ct['conductivities']['radial_w_mk'], 7.63, delta=0.01)

    def test_absent_keys_change_nothing_and_thermal_check_is_identical(self):
        a, b = _strip(self.on), _strip(self.base)
        self.assertEqual(json.dumps(a['thermal_check'], sort_keys=True),
                         json.dumps(b['thermal_check'], sort_keys=True))
        self.assertEqual([(h['id'], h['score']) for h in self.on['hypotheses']],
                         [(h['id'], h['score']) for h in self.base['hypotheses']])
        self.assertNotIn('coil_temperature', self.base['width'])
        self.assertNotIn('coil_temperature_beside', self.base['thermal_check'])

    def test_report_and_flags(self):
        html = render_band_report(self.on)
        self.assertIn('Coil temperature after winding', html)
        self.assertIn('Two bounds of the nip effect', html)
        for f in bw.CT_TOP_FLAGS + ('WOUND_IN_TENSION_CAPPED_AT_YIELD',
                                    'ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS',
                                    'AIR_CASES_BRACKET_THE_NIP_EFFECT'):
            self.assertIn(f, bpl.FLAGS)

    def test_validation(self):
        c = quick_battery()
        c['width_model']['coil_thermal'] = dict(CT)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('interlayer_gap_m is required', str(cm.exception))
        c['width_model']['coil_thermal']['interlayer_gap_m'] = 1e-6
        c['width_model']['coil_thermal']['gap_medium'] = 'water'
        with self.assertRaises(ValueError):
            bd.validate_case(c)
        c = quick_battery()
        c['width_model']['coil_winding'] = dict(CW, air={'mode': 'entrained_film'},
                                                air_gap_m=1e-6)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('not both', str(cm.exception))


if __name__ == '__main__':
    unittest.main()
