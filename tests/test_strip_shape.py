import json
import math
import unittest

from physicroll import strip_shape as ss
from physicroll.strip_shape import (
    classify_crown_change, coil_ridge_buildup, crown_heredity, differential_elongation,
    flatness_from_elongation, grinding_feed_pitch_m, i_units_from_wave, i_units_to_stress_pa,
    local_bump_transfer, match_positions, match_spacing, narrow_band_buckling_stress_pa,
    roll_line_compliance_m2_n, roller_wrinkle_critical_lateral_stress_pa,
    shohet_townsend_window, spacing_analysis, tension_trough_screen,
    tension_wrinkle_amplitude_m, tension_wrinkle_wavelength_m, thermal_stripe_flatness,
    transfer_radius_profile, trough_critical_lateral_stress_pa, two_tone_positions_m)

E_AL, NU_AL = 70e9, 0.33
DZ = 0.005
Z = [(i + 0.5) * DZ for i in range(300)]          # 1.5 m strip, centre 0.75 m


def stripe(height_m, centre_m=0.75, width_m=0.05):
    return [height_m if abs(z - centre_m) < width_m / 2 else 0.0 for z in Z]


def dumps(value):
    return json.dumps(value, allow_nan=False)


class TestLocalTransfer(unittest.TestCase):
    def test_compliance_check_value(self):
        # 2*(1-0.09)/(pi*210e9) * (ln(0.05/(pi*0.002)) + 0.42278) = 6.889e-12
        expected = 2 * 0.91 / (math.pi * 210e9) * (math.log(0.05 / (math.pi * 0.002))
                                                    + 1 - 0.5772156649)
        c = roll_line_compliance_m2_n(0.05, 0.002, 210e9, 0.3)
        self.assertAlmostEqual(c / expected, 1.0, places=9)
        self.assertLess(abs(c - 6.88e-12) / 6.88e-12, 2e-3)   # spec value, rounding

    def test_transfer_check_values(self):
        r = local_bump_transfer(0.05, 0.002, 5e10, roll_youngs_modulus_pa=210e9,
                                roll_poisson_ratio=0.3, radius_deviation_m=1e-7)
        self.assertAlmostEqual(r['transfer_factor'], 1 / (1 + 2 * 6.889e-12 * 5e10), places=3)
        self.assertAlmostEqual(round(r['transfer_factor'], 2), 0.59)
        self.assertAlmostEqual(r['local_thickness_change_m'], -2 * r['transfer_factor'] * 1e-7)
        r2 = local_bump_transfer(0.05, 0.002, 5e11)
        self.assertAlmostEqual(round(r2['transfer_factor'], 2), 0.13)
        self.assertEqual(r2['status'], 'UNVALIDATED_LOCAL_TRANSFER_ESTIMATE')

    def test_transfer_monotonic(self):
        ts = [local_bump_transfer(0.05, 0.003, q)['transfer_factor']
              for q in (1e9, 1e10, 1e11, 1e12)]
        self.assertTrue(all(a > b for a, b in zip(ts, ts[1:])))
        tl = [local_bump_transfer(lam, 0.003, 1e10)['transfer_factor']
              for lam in (0.02, 0.05, 0.1, 0.2)]
        self.assertTrue(all(a > b for a, b in zip(tl, tl[1:])))

    def test_validity_flags(self):
        with self.assertRaises(ValueError):
            roll_line_compliance_m2_n(0.007, 0.002)
        r = local_bump_transfer(0.5, 0.003, 1e10, roll_radius_m=0.2)
        self.assertIn('LONG_WAVELENGTH_BELONGS_TO_CROWN_MODEL', r['flags'])
        r = local_bump_transfer(0.1, 0.003, 1e10, roll_radius_m=0.2, n_rolls=1)
        self.assertNotIn('LONG_WAVELENGTH_BELONGS_TO_CROWN_MODEL', r['flags'])
        self.assertAlmostEqual(r['thickness_change_per_radius_deviation'],
                               -r['transfer_factor'])

    def test_dft_round_trip(self):
        x = [math.sin(0.3 * i) + 0.1 * i - 0.002 * i * i for i in range(64)]
        back = [v.real / 64 for v in ss._dft(ss._dft(x), sign=+1)]
        for a, b in zip(x, back):
            self.assertAlmostEqual(a, b, places=10)

    def test_sinusoid_is_eigenfunction(self):
        n, dz = 200, 0.005           # period 1.0 m, k = 10 -> lam = 0.1 m
        z = [i * dz for i in range(n)]
        dr = [1e-7 * math.cos(2 * math.pi * 10 * v) for v in z]
        r = transfer_radius_profile(z, dr, bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2)
        t = local_bump_transfer(0.1, 0.003, 1e10)['transfer_factor']
        for a, b in zip(dr, r['local_thickness_change_m']):
            self.assertAlmostEqual(b, -2 * t * a, delta=1e-18)
        self.assertLess(r['short_wavelength_energy_fraction'], 1e-20)
        self.assertLess(r['long_wavelength_energy_fraction'], 1e-20)
        self.assertNotIn('LONG_WAVELENGTH_BELONGS_TO_CROWN_MODEL', r['flags'])

    def test_spectrum_flags(self):
        z = [i * 0.002 for i in range(200)]
        spike = [1e-7 if i == 100 else 0.0 for i in range(200)]
        r = transfer_radius_profile(z, spike, bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2)
        self.assertIn('SHORT_WAVELENGTH_OUTSIDE_COMPLIANCE_VALIDITY', r['flags'])
        longwave = [1e-7 * math.cos(2 * math.pi * v / 0.4) for v in z]   # lam 0.4 > R
        r = transfer_radius_profile(z, longwave, bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2)
        self.assertIn('LONG_WAVELENGTH_BELONGS_TO_CROWN_MODEL', r['flags'])
        t_r = local_bump_transfer(0.2, 0.003, 1e10)['transfer_factor']
        self.assertAlmostEqual(r['local_thickness_change_m'][0], -2 * t_r * 1e-7, delta=1e-18)


class TestCrownAndFlatness(unittest.TestCase):
    def test_heredity_limits(self):
        r0 = crown_heredity(20e-6, 40e-6, 2e-3, 1e-3, 0.0)
        self.assertAlmostEqual(r0['exit_crown_m'], 20e-6)
        r1 = crown_heredity(20e-6, 40e-6, 2e-3, 1e-3, 1.0)
        self.assertAlmostEqual(r1['exit_crown_m'], 20e-6)    # (h/H)*C_H = 0.5*40 um
        r1 = crown_heredity(5e-6, 40e-6, 2e-3, 1e-3, 1.0)
        self.assertAlmostEqual(r1['exit_crown_m'], 20e-6)
        self.assertAlmostEqual(r1['relative_crown_change'], 0.0, places=15)
        rh = crown_heredity(10e-6, 40e-6, 2e-3, 1e-3, 0.5)
        self.assertAlmostEqual(rh['exit_crown_m'], 0.5 * 10e-6 + 0.5 * 20e-6)
        c = classify_crown_change(40e-6, 2e-3, 20e-6, 1e-3, 1.5)
        self.assertEqual(c['status'], 'WITHIN_DEAD_BAND')

    def test_shohet_townsend_check_values(self):
        s = (0.2 / 1500) ** 1.86
        w = shohet_townsend_window(0.2e-3, 1.5)
        self.assertAlmostEqual(w['upper_bound'], 40 * s, delta=1e-15)
        self.assertAlmostEqual(w['lower_bound'], -80 * s, delta=1e-15)
        self.assertLess(abs(w['upper_bound'] - 2.5e-6), 0.02 * 2.5e-6)
        self.assertLess(abs(w['lower_bound'] + 5.0e-6), 0.02 * 5.0e-6)
        self.assertLess(w['upper_bound_i_units'], 1.0)
        w2 = shohet_townsend_window(2e-3, 1.5)
        self.assertAlmostEqual(w2['upper_bound_i_units'], 18.0, delta=0.1)
        self.assertLess(shohet_townsend_window(0.2e-3, 1.5, beta=2.0)['upper_bound'],
                        w['upper_bound'])

    def test_classify_sign(self):
        # entry relative crown 2e-5; exit flat -> delta = +2e-5 > +2.5e-6 -> centre buckle
        self.assertEqual(classify_crown_change(20e-6, 1e-3, 0.0, 0.2e-3, 1.5)['status'],
                         'CENTRE_BUCKLE_RISK')
        self.assertEqual(classify_crown_change(0.0, 1e-3, 4e-9, 0.2e-3, 1.5)['status'],
                         'EDGE_WAVE_RISK')
        self.assertEqual(classify_crown_change(0.0, 1e-3, 0.4e-9, 0.2e-3, 1.5)['status'],
                         'WITHIN_DEAD_BAND')

    def test_proportional_profile_gives_zero_i_units(self):
        z = [i * 0.01 for i in range(151)]
        entry = [2e-3 * (1 + 0.01 * (1 - ((v - 0.75) / 0.75) ** 2)) for v in z]
        exit_ = [0.1 * v for v in entry]
        el = differential_elongation(z, entry, exit_)
        self.assertTrue(all(abs(e) < 1e-14 for e in el['elongation']))
        el = differential_elongation(z, [2e-3] * len(z), [0.2e-3] * len(z))
        fl = flatness_from_elongation(z, el['elongation'], youngs_modulus_pa=E_AL,
                                      poisson_ratio=NU_AL, thickness_m=0.2e-3,
                                      mean_tension_pa=30e6)
        self.assertTrue(all(abs(i) < 1e-9 for i in fl['i_units']))
        self.assertEqual(fl['status'], 'NO_BANDS_ABOVE_THRESHOLD')

    def test_elongation_sign(self):
        z = [0.0, 0.1, 0.2, 0.3]
        el = differential_elongation(z, [1e-3] * 4, [0.5e-3, 0.5e-3, 0.49e-3, 0.5e-3])
        self.assertGreater(el['elongation'][2], 0)      # thinner fibre is longer
        half = differential_elongation(z, [1e-3] * 4, [0.5e-3, 0.5e-3, 0.49e-3, 0.5e-3],
                                       xi=0.5)
        self.assertAlmostEqual(half['elongation'][2], 0.5 * el['elongation'][2])

    def test_buckling_check_values(self):
        s = narrow_band_buckling_stress_pa(0.2e-3, 0.05, E_AL, NU_AL)
        expected = 4 * math.pi ** 2 * 70e9 / (12 * (1 - 0.33 ** 2)) * (0.2 / 50) ** 2
        self.assertAlmostEqual(s, expected, delta=1e-6)
        self.assertAlmostEqual(s / 1e6, 4.14, delta=0.01)
        self.assertAlmostEqual(s / i_units_to_stress_pa(1.0, E_AL), 5.9, delta=0.1)  # ~6 I
        self.assertAlmostEqual(narrow_band_buckling_stress_pa(2e-3, 0.05, E_AL, NU_AL) / s,
                               100.0)

    def test_unit_conversions(self):
        self.assertAlmostEqual(i_units_to_stress_pa(1.0, E_AL), 0.7e6)
        self.assertAlmostEqual(i_units_from_wave(0.01, 1.0), (math.pi * 0.01 / 2) ** 2 * 1e5)
        self.assertAlmostEqual(i_units_from_wave(0.01, 1.0), 24.674, places=3)

    def test_narrow_stripe_latent_vs_manifest(self):
        eps = [1e-4 if abs(z - 0.75) < 0.025 else 0.0 for z in Z]   # 10 I-unit stripe
        kw = dict(youngs_modulus_pa=E_AL, poisson_ratio=NU_AL, thickness_m=0.2e-3)
        hi = flatness_from_elongation(Z, eps, mean_tension_pa=5e6, **kw)
        lo = flatness_from_elongation(Z, eps, mean_tension_pa=1e6, **kw)
        for r in (hi, lo):
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG']
            self.assertEqual(len(loose), 1)
            self.assertAlmostEqual(loose[0]['center_m'], 0.75, delta=1e-9)
            self.assertAlmostEqual(loose[0]['width_m'], 0.05, delta=1e-9)
            # I = 1e5*(1e-4 - 1e-4/30) = 9.667; residual = -0.7 MPa * 9.667
            self.assertAlmostEqual(loose[0]['peak_i_units'], 10 * 29 / 30, places=9)
            self.assertAlmostEqual(loose[0]['residual_stress_at_peak_pa'],
                                   -0.7e6 * 10 * 29 / 30, delta=1e-3)
        self.assertEqual(hi['bands'][0]['state'], 'LATENT_UNDER_TENSION')
        self.assertEqual(hi['status'], 'LATENT_BANDS_UNDER_TENSION')
        self.assertEqual(lo['bands'][0]['state'], 'MANIFEST_BUCKLE')
        self.assertEqual(lo['status'], 'MANIFEST_BUCKLE_BANDS')

    def test_thermal_stripe_chain(self):
        kw = dict(exit_thickness_m=0.2e-3, strip_stiffness_per_width_pa=1e10,
                  bite_half_length_m=0.004, roll_radius_m=0.2, strip_width_m=1.5)
        rig = thermal_stripe_flatness(Z, stripe(0.1e-6), mean_tension_pa=30e6, **kw)
        self.assertAlmostEqual(rig['rigid_transfer_bound_i_units'], 100.0, places=9)
        self.assertLess(rig['compliant_to_rigid_i_unit_ratio'], 1.0)
        small = stripe(0.01e-6)
        hi = thermal_stripe_flatness(Z, small, mean_tension_pa=30e6, **kw)
        lo = thermal_stripe_flatness(Z, small, mean_tension_pa=0.0, **kw)
        for r in (hi, lo):
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG']
            self.assertEqual(len(loose), 1)
            self.assertAlmostEqual(loose[0]['center_m'], 0.75, delta=DZ)
        self.assertEqual(hi['status'], 'LATENT_BANDS_UNDER_TENSION')
        self.assertEqual(lo['status'], 'MANIFEST_BUCKLE_BANDS')
        # thinner gauge: same stripe, larger I-units
        thick = thermal_stripe_flatness(Z, small, mean_tension_pa=30e6,
                                        **{**kw, 'exit_thickness_m': 2e-3})
        self.assertGreater(hi['flatness']['max_i_units'],
                           5 * thick['flatness']['max_i_units'])
        dumps(hi)


class TestTensionFeedback(unittest.TestCase):
    # worked-example geometry: R = 0.2 m, 50 mm stripe on both rolls, 1.5 m strip, 30 MPa
    THIN = dict(exit_thickness_m=0.21e-3, strip_stiffness_per_width_pa=1.1e10,
                bite_half_length_m=4.87e-3, roll_radius_m=0.2, strip_width_m=1.5,
                mean_tension_pa=30e6)

    def test_zero_sensitivity_is_the_compliance_only_limit(self):
        # review finding: N_x' = 0 is a valid input (no exit-tension feedback)
        off = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN)
        zero = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN,
                                       exit_tension_force_sensitivity_per_width_m=0.0)
        self.assertTrue(zero['tension_feedback_applied'])
        self.assertEqual(zero['tension_feedback_stiffness_per_width_pa'], 0.0)
        self.assertEqual(zero['effective_strip_stiffness_per_width_pa'], 1.1e10)
        self.assertEqual(zero['saturated_bands'], [])
        self.assertEqual(zero['status'], off['status'])           # buckled bands, no saturation
        self.assertEqual(zero['local_thickness_change_m'], off['local_thickness_change_m'])
        self.assertEqual(zero['flatness']['i_units'], off['flatness']['i_units'])
        self.assertEqual(zero['feedback_peak_i_units'], zero['compliance_only_peak_i_units'])
        self.assertEqual(zero['linear_feedback_peak_i_units'], off['compliance_only_peak_i_units'])
        self.assertTrue(any('sensitivity is zero' in x for x in zero['reasons']))
        t0 = local_bump_transfer(0.1, 4.87e-3, 1.1e10, exit_tension_force_sensitivity_per_width_m=0.0,
                                 exit_thickness_m=0.21e-3)
        self.assertEqual(t0['transfer_factor'], t0['compliance_only_transfer_factor'])
        # continuity: a tiny positive sensitivity stays next to the zero result
        tiny = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN,
                                       exit_tension_force_sensitivity_per_width_m=1e-12)
        peak = max(abs(v) for v in zero['local_thickness_change_m'])
        for a, b in zip(tiny['local_thickness_change_m'], zero['local_thickness_change_m']):
            self.assertAlmostEqual(a, b, delta=1e-6 * peak)
        self.assertAlmostEqual(tiny['linear_feedback_peak_i_units'],
                               zero['linear_feedback_peak_i_units'], delta=1e-6 * 410)
        with self.assertRaises(ValueError):
            thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN,
                                    exit_tension_force_sensitivity_per_width_m=-1e-3)

    def test_feedback_off_reproduces_previous_numbers(self):
        r = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN)
        same = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN,
                                       exit_tension_force_sensitivity_per_width_m=None)
        self.assertEqual(r, same)
        self.assertFalse(r['tension_feedback_applied'])
        self.assertEqual(r['tension_feedback_stiffness_per_width_pa'], 0.0)
        self.assertEqual(r['effective_strip_stiffness_per_width_pa'], 1.1e10)
        self.assertIsNone(r['feedback_peak_i_units'])
        self.assertEqual(r['compliance_only_peak_i_units'], r['flatness']['max_i_units'])
        # values reported before the feedback was added (pre-change run)
        self.assertAlmostEqual(r['flatness']['max_i_units'], 410.58, delta=0.01)
        self.assertAlmostEqual(r['peak_local_thickness_change_m'], -8.9031e-7, delta=1e-11)
        self.assertEqual(r['status'], 'MANIFEST_BUCKLE_BANDS')
        # composition of the lower-level functions, bit for bit
        tr = transfer_radius_profile(Z, stripe(0.5e-6), bite_half_length_m=4.87e-3,
                                     strip_stiffness_per_width_pa=1.1e10, roll_radius_m=0.2)
        self.assertEqual(tr['local_thickness_change_m'], r['local_thickness_change_m'])
        lb = local_bump_transfer(0.05, 0.002, 5e10)
        self.assertEqual(lb['transfer_factor'], lb['compliance_only_transfer_factor'])

    def test_effective_stiffness_formula(self):
        nx, h, q = 5.9e-3, 0.21e-3, 1.1e10
        r = local_bump_transfer(0.1, 4.87e-3, q, exit_tension_force_sensitivity_per_width_m=nx,
                                exit_thickness_m=h, strip_youngs_modulus_pa=E_AL, xi=0.8)
        q_fb = nx * 70e9 * 0.8 / h
        self.assertAlmostEqual(r['tension_feedback_stiffness_per_width_pa'] / q_fb, 1.0,
                               places=12)
        self.assertAlmostEqual(r['effective_strip_stiffness_per_width_pa'] / (q + q_fb), 1.0,
                               places=12)
        c = roll_line_compliance_m2_n(0.1, 4.87e-3)
        self.assertAlmostEqual(r['transfer_factor'], 1 / (1 + 2 * c * (q + q_fb)), places=14)
        self.assertTrue(r['tension_feedback_applied'])
        self.assertIn('EXIT_TENSION_FEEDBACK_LINEAR', r['flags'])

    def test_gauge_independent_limit(self):
        # tiny Q, large N_x': eps = xi*n*T*dR/h -> n*dR/(2*C*N_x'*E), whatever h and xi
        dr, nx, c = 1e-7, 1.0, roll_line_compliance_m2_n(0.1, 0.003)
        limit = 2 * dr / (2 * c * nx * 70e9)
        for h, xi in ((2e-3, 1.0), (0.2e-3, 1.0), (0.2e-3, 0.5)):
            r = local_bump_transfer(0.1, 0.003, 1.0, exit_tension_force_sensitivity_per_width_m=nx,
                                    exit_thickness_m=h, xi=xi, radius_deviation_m=dr)
            eps = -xi * r['local_thickness_change_m'] / h
            self.assertAlmostEqual(eps / limit, 1.0, delta=2e-3)

    def test_mean_component_keeps_q(self):
        z = [i * 0.005 for i in range(40)]
        r = transfer_radius_profile(z, [1e-7] * 40, bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2,
                                    exit_tension_force_sensitivity_per_width_m=5e-3,
                                    exit_thickness_m=0.2e-3)
        t_r = local_bump_transfer(0.2, 0.003, 1e10)['transfer_factor']
        for v in r['local_thickness_change_m']:
            self.assertAlmostEqual(v, -2 * t_r * 1e-7, delta=1e-18)

    def test_worked_example_latent_with_feedback(self):
        r = thermal_stripe_flatness(Z, stripe(0.5e-6), **self.THIN,
                                    exit_tension_force_sensitivity_per_width_m=5.9e-3)
        self.assertTrue(r['tension_feedback_applied'])
        self.assertEqual(r['status'], 'LATENT_BANDS_UNDER_TENSION')
        self.assertEqual(r['compliance_only_status'], 'MANIFEST_BUCKLE_BANDS')
        self.assertNotIn('TENSION_FEEDBACK_SATURATED_BAND_SLACK', r['flags'])
        self.assertNotIn('LONG_WAVELENGTH_BELONGS_TO_CROWN_MODEL', r['flags'])   # 0.47 < 0.75
        self.assertAlmostEqual(r['transfer']['long_wavelength_energy_fraction'], 0.47,
                               delta=0.01)
        self.assertLess(r['feedback_peak_i_units'], 0.1 * r['compliance_only_peak_i_units'])
        self.assertLess(r['compliance_only_peak_i_units'], r['rigid_transfer_bound_i_units'])
        self.assertEqual(r['feedback_peak_i_units'], r['linear_feedback_peak_i_units'])
        loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG']
        self.assertEqual(len(loose), 1)
        self.assertFalse(loose[0]['saturated'])
        self.assertAlmostEqual(loose[0]['center_m'], 0.75, delta=DZ)
        dumps(r)

    def test_large_stripe_saturates_and_is_manifest(self):
        # 0.6 mm gauge of the worked example, 6 um stripe (3 um: test_three_micron_stripe_states)
        mid = dict(self.THIN, exit_thickness_m=0.6e-3, strip_stiffness_per_width_pa=8e9,
                   bite_half_length_m=4.47e-3)
        r = thermal_stripe_flatness(Z, stripe(6e-6), **mid,
                                    exit_tension_force_sensitivity_per_width_m=3.9e-3)
        self.assertEqual(r['status'], 'MANIFEST_BUCKLE_BANDS')
        self.assertIn('TENSION_FEEDBACK_SATURATED_BAND_SLACK', r['flags'])
        self.assertEqual(len(r['saturated_bands']), 1)
        s = r['saturated_bands'][0]
        # cap uses sigma_cr of the Rayleigh effective width b;
        # |dh| = (n*dR - 2*C*dP_max)/(1 + 2*C*Q) with lam = 2*b
        self.assertAlmostEqual(s['band_buckling_stress_pa'],
                               narrow_band_buckling_stress_pa(0.6e-3,
                                                              s['effective_buckling_width_m']))
        dp = 3.9e-3 * (30e6 + s['band_buckling_stress_pa'])
        self.assertAlmostEqual(s['capped_force_increase_per_width_n_m'], dp, delta=1e-6)
        lam = min(max(2 * s['effective_buckling_width_m'], 4 * 4.47e-3), 0.2)
        self.assertAlmostEqual(s['dominant_wavelength_m'], lam, delta=1e-12)
        c = roll_line_compliance_m2_n(lam, 4.47e-3)
        expected = max((2 * 6e-6 - 2 * c * dp) / (1 + 2 * c * 8e9),
                       -s['linear_feedback_peak_thickness_change_m'])
        self.assertAlmostEqual(-s['saturated_peak_thickness_change_m'], expected, delta=1e-15)
        self.assertGreater(s['scale_factor'], 1.5)
        loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0]
        self.assertTrue(loose['saturated'])
        self.assertEqual(loose['state'], 'MANIFEST_BUCKLE')
        self.assertEqual(loose['state_after_tension_release'], 'MANIFEST_AFTER_TENSION_RELEASE')
        self.assertGreater(loose['peak_i_units'], loose['linear_feedback_peak_i_units'])
        self.assertLess(loose['peak_i_units'], r['compliance_only_peak_i_units'])
        dumps(r)

    def test_three_micron_stripe_states(self):
        # Rayleigh rule: 3 um is MANIFEST in the mill at 0.6 mm (U ~ 38, b ~ 0.32 m after
        # saturation) and 0.21 mm (U ~ 1360, b ~ 0.57 m), LATENT at 2.0 mm (U ~ 0.58,
        # b ~ 0.15 m); saturation applies at both thin gauges. Released: whole-width mode.
        gauges = {2.0e-3: (1e9, 7.07e-3, 2.3e-3), 0.6e-3: (8e9, 4.47e-3, 3.9e-3),
                  0.21e-3: (1.1e10, 4.87e-3, 5.9e-3)}
        out = {}
        for h, (q, a, nx) in gauges.items():
            r = thermal_stripe_flatness(Z, stripe(3e-6), exit_thickness_m=h,
                                        strip_stiffness_per_width_pa=q, bite_half_length_m=a,
                                        roll_radius_m=0.2, strip_width_m=1.5,
                                        mean_tension_pa=30e6,
                                        exit_tension_force_sensitivity_per_width_m=nx)
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0]
            self.assertEqual(loose['band_buckling_width_basis'], 'RAYLEIGH_QUOTIENT_SINE_MODE')
            self.assertGreater(loose['effective_buckling_width_m'], 0.1)
            self.assertLessEqual(loose['effective_buckling_start_m'], loose['end_m'])
            self.assertAlmostEqual(loose['released_global_buckling_width_m'], 1.5, places=6)
            self.assertLessEqual(loose['released_buckling_width_m'],
                                 2 * loose['released_half_peak_width_m'] + 1e-12)
            self.assertAlmostEqual(loose['band_buckling_stress_pa'],
                                   narrow_band_buckling_stress_pa(
                                       h, loose['effective_buckling_width_m']))
            self.assertAlmostEqual(loose['buckling_utilisation'],
                                   loose['effective_buckling_mean_compression_pa']
                                   / loose['band_buckling_stress_pa'])
            self.assertAlmostEqual(loose['buckling_margin_pa'],
                                   loose['band_buckling_stress_pa']
                                   - loose['effective_buckling_mean_compression_pa'])
            out[h] = (r, loose)
        r, loose = out[2.0e-3]
        self.assertEqual(loose['state'], 'LATENT_UNDER_TENSION')
        self.assertGreater(loose['buckling_utilisation'], 0.4)
        self.assertLess(loose['buckling_utilisation'], 0.8)
        self.assertFalse(loose['saturated'])
        # local released U 0.75 at 2.0 mm (FLAT); global 7.0 (whole-sheet)
        self.assertEqual(r['released_status'], 'FLAT_AFTER_RELEASE')
        self.assertEqual(r['released_global_status'], 'GLOBAL_BUCKLE_AFTER_RELEASE')
        for h in (0.6e-3, 0.21e-3):
            r, loose = out[h]
            self.assertEqual(loose['state'], 'MANIFEST_BUCKLE')
            self.assertTrue(loose['saturated'])
            self.assertGreater(loose['buckling_utilisation'], 3.0)
            self.assertIn('TENSION_FEEDBACK_SATURATED_BAND_SLACK', r['flags'])
            self.assertEqual(loose['state_after_tension_release'],
                             'MANIFEST_AFTER_TENSION_RELEASE')

    def test_monotonic_in_sensitivity(self):
        peaks = [thermal_stripe_flatness(Z, stripe(0.2e-6), **self.THIN,
                                         exit_tension_force_sensitivity_per_width_m=nx)
                 ['feedback_peak_i_units'] for nx in (1e-4, 1e-3, 5.9e-3, 2e-2)]
        self.assertTrue(all(a > b for a, b in zip(peaks, peaks[1:])))
        ts = [local_bump_transfer(0.1, 0.003, 1e10, exit_tension_force_sensitivity_per_width_m=nx,
                                  exit_thickness_m=0.6e-3)['transfer_factor']
              for nx in (1e-4, 1e-3, 1e-2)]
        self.assertTrue(all(a > b for a, b in zip(ts, ts[1:])))

    def test_feedback_validation(self):
        with self.assertRaises(ValueError):
            local_bump_transfer(0.1, 0.003, 1e10, exit_tension_force_sensitivity_per_width_m=1e-3)
        with self.assertRaises(ValueError):
            local_bump_transfer(0.1, 0.003, 1e10, exit_tension_force_sensitivity_per_width_m=-1e-3,
                                exit_thickness_m=1e-3)
        with self.assertRaises(ValueError):
            local_bump_transfer(0.1, 0.003, 1e10, exit_tension_force_sensitivity_per_width_m=True,
                                exit_thickness_m=1e-3)
        with self.assertRaises(ValueError):
            transfer_radius_profile(Z[:20], [0.0] * 20, bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2,
                                    exit_tension_force_sensitivity_per_width_m=1e-3,
                                    exit_thickness_m=1e-3, xi=0.0)


def gaussian_stripe(height_m, fwhm_m=0.2):
    return [height_m * math.exp(-4 * math.log(2) * (z - 0.75) ** 2 / fwhm_m ** 2) for z in Z]


# feedback settings: 0.21 mm as in the worked example; 1.4 mm chosen for this test
GAUGES = {1.4e-3: dict(strip_stiffness_per_width_pa=3e9, bite_half_length_m=6.0e-3,
                       exit_tension_force_sensitivity_per_width_m=3.0e-3),
          0.21e-3: dict(strip_stiffness_per_width_pa=1.1e10, bite_half_length_m=4.87e-3,
                        exit_tension_force_sensitivity_per_width_m=5.9e-3)}


def _run(shape, height, gauge):
    return thermal_stripe_flatness(Z, shape(height), exit_thickness_m=gauge, roll_radius_m=0.2,
                                   strip_width_m=1.5, mean_tension_pa=30e6, **GAUGES[gauge])


def _onset(shape, gauge, key, value):
    lo, hi = 1e-8, 3e-5          # geometric bisection on the stripe height [m]
    for _ in range(14):
        mid = math.sqrt(lo * hi)
        if _run(shape, mid, gauge)[key] == value:
            hi = mid
        else:
            lo = mid
    return hi


class TestNetCompressionCriterion(unittest.TestCase):
    def test_onset_gauge_trends(self):
        # Rayleigh rule (feedback on, 30 MPa), local released mode. Top-hat: in-mill onset
        # 2.97 -> 1.55 um, released 2.10 -> 0.90 um (1.4 -> 0.21 mm; at 0.21 mm the local
        # width is limited by the edge-spike half-peak width, 22 mm). Gaussian: in-mill
        # 1.72 -> 1.88 um (about gauge-independent: the residual must first exceed the
        # tension); released 0.204 um at 1.4 mm (7.5 I), 0.082 um at 0.21 mm (2 I-unit
        # reporting threshold).
        top = {g: (_onset(stripe, g, 'status', 'MANIFEST_BUCKLE_BANDS'),
                   _onset(stripe, g, 'released_status', 'MANIFEST_AFTER_RELEASE_BANDS'))
               for g in GAUGES}
        self.assertLess(top[0.21e-3][0], top[1.4e-3][0])
        self.assertLess(top[0.21e-3][1], top[1.4e-3][1])
        fall_mill = top[1.4e-3][0] / top[0.21e-3][0]
        fall_rel = top[1.4e-3][1] / top[0.21e-3][1]
        self.assertGreater(fall_rel, fall_mill)
        for g in GAUGES:
            self.assertLess(top[g][1], top[g][0])
            mill, rel = (_onset(gaussian_stripe, g, key, val) for key, val in
                         (('status', 'MANIFEST_BUCKLE_BANDS'),
                          ('released_status', 'MANIFEST_AFTER_RELEASE_BANDS')))
            self.assertLess(rel, mill)
            r = _run(gaussian_stripe, rel, g)
            if g == 0.21e-3:
                self.assertLess(r['flatness']['max_i_units'], 2.5)    # threshold-limited
            else:
                self.assertGreater(r['flatness']['max_i_units'], 5.0)
            self.assertGreater(mill, 1.5e-6)
            self.assertLess(mill, 2.1e-6)

    def test_rayleigh_analytic_limits(self):
        k = 4 * math.pi ** 2 * E_AL / (12 * (1 - NU_AL ** 2))
        t = 0.21e-3
        # uniform q0 over the whole strip: U = q0/sigma_cr(W) at b = W
        r = ss._SineModeSearch(Z, [2e6] * len(Z), k * t * t).search(0.7, 0.8, {'r': 0.0})['r']
        self.assertAlmostEqual(r[0] / (2e6 * 1.5 ** 2 / (k * t * t)), 1.0, places=9)
        self.assertAlmostEqual(r[2], 1.5, places=9)
        # uniform zone of width w = 0.1 m in tension: optimum a little wider than w, and
        # more tension outside lowers U (0: U 78.7 at b = W; -1 MPa: 12.7 at b 0.42;
        # -5 MPa: 5.55 at b 0.18; -30 MPa: see below)
        last = None
        for tension in (0.0, -1e6, -5e6, -30e6):
            q = [3e6 if abs(z - 0.75) < 0.05 else tension for z in Z]
            u, x1, b, qw, s_cr = ss._SineModeSearch(Z, q, k * t * t).search(
                0.7, 0.8, {'r': 0.0})['r']
            self.assertAlmostEqual(u, qw / s_cr)
            self.assertAlmostEqual(s_cr, narrow_band_buckling_stress_pa(t, b))
            if last is not None:
                self.assertLess(u, last)
            last = u
            if tension <= -5e6:
                self.assertGreater(b, 0.1)
                self.assertLess(b, 0.2)
                self.assertAlmostEqual(x1 + b / 2, 0.75, delta=1e-3)
        # strong tension outside: q_w is bounded by the sin^2-weighted zone content
        self.assertLess(qw, 3e6)

    def test_released_width_dependence(self):
        # same 50 mm, 1e-4 elongation stripe on a 1.0 m and a 2.0 m strip at 0.21 mm.
        # Local released mode: U 4.679 vs 4.848 (+3.6 %); residual peak 6.650 vs 6.825 MPa
        # (+2.6 %, mean shift), so after the mean shift they agree within 1 %. Global mode:
        # b = W, U 30.6 vs 61.4 (ratio 2).
        out = {}
        for width in (1.0, 2.0):
            n = int(round(width / DZ))
            zz = [(i + 0.5) * DZ for i in range(n)]
            eps = [1e-4 if abs(v - width / 2) < 0.025 else 0.0 for v in zz]
            r = flatness_from_elongation(zz, eps, youngs_modulus_pa=E_AL, poisson_ratio=NU_AL,
                                         thickness_m=0.21e-3, mean_tension_pa=30e6)
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0]
            self.assertAlmostEqual(loose['released_global_buckling_width_m'], width, places=6)
            self.assertLessEqual(loose['released_buckling_width_m'],
                                 2 * loose['released_half_peak_width_m'] + 1e-12)
            out[width] = loose
            self.assertEqual(loose['state'], 'LATENT_UNDER_TENSION')
            self.assertEqual(r['released_global_status'], 'GLOBAL_BUCKLE_AFTER_RELEASE')
        u1, u2 = (out[w]['released_buckling_utilisation'] for w in (1.0, 2.0))
        self.assertAlmostEqual(u2 / u1, 1.0, delta=0.05)
        shift = out[2.0]['released_compression_peak_pa'] / out[1.0]['released_compression_peak_pa']
        self.assertAlmostEqual(u2 / u1 / shift, 1.0, delta=0.015)
        g1, g2 = (out[w]['released_global_buckling_utilisation'] for w in (1.0, 2.0))
        self.assertAlmostEqual(g2 / g1, 2.0, delta=0.1)

    def test_released_gaussian_and_top_hat(self):
        # 0.5 um stripe, 0.21 mm, feedback on. Gaussian: local U_rel 72 (b 0.36 m = 2 x the
        # 0.18 m half-peak width), MANIFEST; global 261. Top-hat: the half-peak width is the
        # 11 mm edge spike, local U_rel 0.55 (b 22 mm), FLAT; global 65 at b = 1.5 m.
        expect = {gaussian_stripe: ('MANIFEST_AFTER_TENSION_RELEASE', 50.0, 100.0),
                  stripe: ('FLAT_AFTER_TENSION_RELEASE', 0.4, 0.7)}
        for shape, (state, lo, hi) in expect.items():
            r = _run(shape, 0.5e-6, 0.21e-3)
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0]
            self.assertEqual(loose['state'], 'LATENT_UNDER_TENSION')
            self.assertEqual(loose['state_after_tension_release'], state)
            self.assertGreater(loose['released_buckling_utilisation'], lo)
            self.assertLess(loose['released_buckling_utilisation'], hi)
            self.assertAlmostEqual(loose['released_buckling_width_m'],
                                   2 * loose['released_half_peak_width_m'], delta=1e-3)
            self.assertAlmostEqual(loose['released_global_buckling_width_m'], 1.5, places=6)
            self.assertGreater(loose['released_global_buckling_utilisation'], 10.0)
            self.assertEqual(r['released_global_status'], 'GLOBAL_BUCKLE_AFTER_RELEASE')
            self.assertEqual(r['released_global_max_utilisation'],
                             loose['released_global_buckling_utilisation'])

    def test_residual_below_tension_is_latent_at_any_gauge(self):
        eps = [3e-4 if abs(z - 0.75) < 0.05 else 0.0 for z in Z]   # resid ~ -20 MPa < 30 MPa
        for t in (2e-3, 0.6e-3, 0.21e-3, 0.05e-3):
            r = flatness_from_elongation(Z, eps, youngs_modulus_pa=E_AL, poisson_ratio=NU_AL,
                                         thickness_m=t, mean_tension_pa=30e6)
            loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0]
            self.assertLess(loose['net_compression_peak_pa'], 0)
            self.assertIsNone(loose['effective_buckling_width_m'])
            self.assertEqual(loose['band_buckling_width_basis'],
                             'REPORTING_CONTOUR_WIDTH_NOT_IN_NET_COMPRESSION')
            self.assertEqual(loose['state'], 'LATENT_UNDER_TENSION')
        # released: same profile, same optimum interval, so U_rel scales as 1/t^2
        thick = flatness_from_elongation(Z, eps, youngs_modulus_pa=E_AL, poisson_ratio=NU_AL,
                                         thickness_m=2e-3, mean_tension_pa=30e6)
        u_thin = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG'][0][
            'released_buckling_utilisation']
        u_thick = [b for b in thick['bands'] if b['sense'] == 'LOOSE_LONG'][0][
            'released_buckling_utilisation']
        self.assertAlmostEqual(u_thin / u_thick, (2e-3 / 0.05e-3) ** 2, delta=1.0)
        self.assertEqual(r['released_status'], 'MANIFEST_AFTER_RELEASE_BANDS')

    def test_rayleigh_utilisation_continuous(self):
        prof = [math.exp(-4 * math.log(2) * (z - 0.75) ** 2 / 0.2 ** 2) for z in Z]
        utils, widths, prev = [], [], None
        for k in range(120):
            amp = 7e-4 * (1 + 0.005 * k)   # 0.5 % steps; net compression 12 .. 46 MPa
            r = flatness_from_elongation(Z, [amp * p for p in prof], youngs_modulus_pa=E_AL,
                                         poisson_ratio=NU_AL, thickness_m=1.4e-3,
                                         mean_tension_pa=30e6, reporting_threshold_i_units=0.0)
            b = [x for x in r['bands'] if x['sense'] == 'LOOSE_LONG'][0]
            u = b['buckling_utilisation']
            if prev is not None:
                self.assertLess(abs(u - prev) / prev, 0.04)
            prev = u
            utils.append(u)
            widths.append(b['effective_buckling_width_m'])
            self.assertGreater(b['released_buckling_utilisation'], u)
        self.assertTrue(all(a < b for a, b in zip(utils, utils[1:])))
        steps = [b / a - 1 for a, b in zip(utils, utils[1:])]
        for s1, s2 in zip(steps, steps[1:]):                 # smooth: no kinks or jumps
            self.assertLess(abs(s2 - s1), 0.003)
        self.assertTrue(utils[0] < 1.0 < utils[-1])          # crosses onset continuously
        self.assertGreater(len({round(w / DZ, 3) for w in widths}), 50)   # not grid-quantised
        # a single-sample spike: the narrowest admissible buckle is two spacings
        eps = [0.0] * len(Z)
        eps[150] = 1e-3
        r = flatness_from_elongation(Z, eps, youngs_modulus_pa=E_AL, poisson_ratio=NU_AL,
                                     thickness_m=0.21e-3, mean_tension_pa=30e6)
        loose = [b for b in r['bands'] if b['sense'] == 'LOOSE_LONG']
        w = loose[0]['effective_buckling_width_m']
        self.assertGreaterEqual(w, 2 * DZ * (1 - 1e-9))
        self.assertLess(w, 10 * DZ)

    def test_keys_and_json(self):
        r = _run(gaussian_stripe, 1e-6, 0.21e-3)
        for k in ('released_status', 'manifest_after_release_band_count', 'status',
                  'compliance_only_released_status', 'released_global_status',
                  'released_global_max_utilisation'):
            self.assertIn(k, r)
        self.assertIn('released_global_status', r['flatness'])
        self.assertIn('released_status', r['flatness'])
        for b in r['bands']:
            for k in ('start_m', 'end_m', 'center_m', 'width_m', 'peak_position_m',
                      'peak_i_units', 'sense', 'residual_stress_at_peak_pa',
                      'local_total_stress_pa', 'band_buckling_stress_pa', 'buckling_margin_pa',
                      'state', 'band_buckling_width_basis', 'net_compression_peak_pa',
                      'effective_buckling_width_m', 'released_compression_peak_pa',
                      'released_buckling_width_m', 'released_buckling_stress_pa',
                      'state_after_tension_release', 'saturated',
                      'effective_buckling_mean_compression_pa', 'buckling_utilisation',
                      'effective_buckling_start_m', 'released_buckling_start_m',
                      'released_half_peak_width_m', 'released_global_buckling_utilisation',
                      'released_global_buckling_width_m',
                      'released_buckling_mean_compression_pa',
                      'released_buckling_utilisation',
                      'linear_feedback_peak_i_units'):
                self.assertIn(k, b)
            if b['sense'] == 'TIGHT_SHORT':
                self.assertEqual(b['state'], 'LATENT_UNDER_TENSION')
                self.assertEqual(b['state_after_tension_release'], 'FLAT_AFTER_TENSION_RELEASE')
        off = thermal_stripe_flatness(Z, gaussian_stripe(1e-6), exit_thickness_m=0.21e-3,
                                      roll_radius_m=0.2, strip_width_m=1.5,
                                      mean_tension_pa=30e6, strip_stiffness_per_width_pa=1.1e10,
                                      bite_half_length_m=4.87e-3)
        self.assertFalse(off['tension_feedback_applied'])
        self.assertIn('released_status', off)
        dumps(r)
        dumps(off)


class TestCoilRidge(unittest.TestCase):
    ARGS = dict(inner_radius_m=0.305, outer_radius_m=0.9, yield_stress_pa=200e6,
                winding_tension_pa=30e6, youngs_modulus_pa=E_AL)

    def test_critical_height_formula(self):
        r = coil_ridge_buildup(1e-6, 0.21e-3, **self.ARGS)
        expected = 0.21e-3 * 0.9 * 170e6 / (70e9 * 0.5 * (0.9 - 0.305))
        self.assertAlmostEqual(r['critical_ridge_height_at_outer_radius_m'], expected,
                               delta=1e-18)
        self.assertAlmostEqual(r['wraps_at_outer_radius'], 0.595 / 0.21e-3)

    def test_critical_height_sits_at_yield(self):
        rc = coil_ridge_buildup(1e-6, 0.21e-3, **self.ARGS)[
            'critical_ridge_height_at_outer_radius_m']
        r = coil_ridge_buildup(rc, 0.21e-3, **self.ARGS)
        self.assertAlmostEqual(r['hoop_strain_at_outer_radius'], r['yield_margin_strain'],
                               delta=1e-15)
        bigger = coil_ridge_buildup(rc * 1.001, 0.21e-3, **self.ARGS)
        self.assertEqual(bigger['status'], 'RIDGE_YIELDS_STRIP')
        self.assertAlmostEqual(bigger['yield_onset_radius_m'], 0.9, delta=2e-3)
        self.assertLess(bigger['affected_length_fraction'], 0.01)
        self.assertEqual(coil_ridge_buildup(rc * 0.999, 0.21e-3, **self.ARGS)['status'],
                         'ELASTIC_BUILD_UP')

    def test_onset_radius_and_fraction(self):
        for ridge in (0.0, 1e-6, 2e-6, 5e-6, 20e-6, 1e-4):
            r = coil_ridge_buildup(ridge, 0.21e-3, **self.ARGS)
            self.assertGreaterEqual(r['affected_length_fraction'], 0.0)
            self.assertLessEqual(r['affected_length_fraction'], 1.0)
            if r['yield_onset_radius_m'] is not None:
                ron = r['yield_onset_radius_m']
                strain = 0.5 * ridge * (ron - 0.305) / 0.21e-3 / ron
                self.assertAlmostEqual(strain, r['yield_margin_strain'], delta=1e-14)
                frac = (0.81 - ron ** 2) / (0.81 - 0.305 ** 2)
                self.assertAlmostEqual(r['affected_length_fraction'], frac)

    def test_thin_gauge_scaling(self):
        a = coil_ridge_buildup(1e-6, 2e-3, **self.ARGS)
        b = coil_ridge_buildup(1e-6, 0.2e-3, **self.ARGS)
        self.assertAlmostEqual(b['critical_ridge_height_at_outer_radius_m']
                               / a['critical_ridge_height_at_outer_radius_m'], 0.1)
        with self.assertRaises(ValueError):
            coil_ridge_buildup(1e-6, 2e-3, **{**self.ARGS, 'winding_tension_pa': 200e6})


class TestTroughs(unittest.TestCase):
    def test_check_values(self):
        lam = tension_wrinkle_wavelength_m(0.2e-3, 2.0, 30e6, E_AL, NU_AL)
        g = 30e6 / 70e9
        self.assertAlmostEqual(lam, math.sqrt(2 * math.pi * 2 * 0.2e-3)
                               / (3 * (1 - 0.33 ** 2) * g) ** 0.25, places=12)
        self.assertAlmostEqual(lam, 0.2725, delta=1e-4)
        tr = trough_critical_lateral_stress_pa(0.2e-3, 2.0, 30e6, E_AL, NU_AL)
        self.assertAlmostEqual(tr / 1e6, -0.278, delta=0.001)
        wr = roller_wrinkle_critical_lateral_stress_pa(0.2e-3, 0.1, E_AL, NU_AL)
        self.assertAlmostEqual(wr / 1e6, -86.0, delta=0.5)
        a = tension_wrinkle_amplitude_m(0.2e-3, 2.0, 30e6, E_AL, NU_AL)
        self.assertAlmostEqual(a, math.sqrt(0.33 * 2 * 0.2e-3)
                               * (16 * g / (3 * math.pi ** 2 * (1 - 0.33 ** 2))) ** 0.25)
        # ratio identity (a/(pi*R))*sqrt(E/sigma_x)
        self.assertAlmostEqual(wr / tr, 2.0 / (math.pi * 0.1) * math.sqrt(70e9 / 30e6))

    def test_short_span_large_roller_wrinkle_first(self):
        # trough: -(pi*1e-4/0.05)*sqrt(70e9*30e6/(3*0.8911)) = -5.57 MPa;
        # roller: -70e9*1e-4/(1.0*sqrt(3*0.8911)) = -4.28 MPa -> wrinkle before troughs
        r = tension_trough_screen(1e-4, 0.05, 30e6, 0.04, roller_radius_m=1.0,
                                  lateral_compressive_stress_pa=4.5e6)
        self.assertAlmostEqual(r['trough_critical_lateral_stress_pa'] / 1e6, -5.57, delta=0.01)
        self.assertAlmostEqual(r['roller_wrinkle_critical_lateral_stress_pa'] / 1e6, -4.28,
                               delta=0.01)
        self.assertEqual(r['status'], 'ROLLER_WRINKLE_EXPECTED')
        self.assertIn('ROLLER_WRINKLE_THRESHOLD_BELOW_TROUGH_THRESHOLD_SHORT_SPAN', r['flags'])
        low = tension_trough_screen(1e-4, 0.05, 30e6, 0.04, roller_radius_m=1.0,
                                    lateral_compressive_stress_pa=1e6)
        self.assertEqual(low['status'], 'BELOW_TROUGH_THRESHOLD')
        self.assertIn('ROLLER_WRINKLE_THRESHOLD_BELOW_TROUGH_THRESHOLD_SHORT_SPAN', low['flags'])
        dumps(r)

    def test_scalings(self):
        args = (2.0, 30e6, E_AL, NU_AL)
        self.assertAlmostEqual(trough_critical_lateral_stress_pa(0.4e-3, *args)
                               / trough_critical_lateral_stress_pa(0.2e-3, *args), 2.0)
        self.assertAlmostEqual(roller_wrinkle_critical_lateral_stress_pa(0.4e-3, 0.1)
                               / roller_wrinkle_critical_lateral_stress_pa(0.2e-3, 0.1), 2.0)
        self.assertAlmostEqual(tension_wrinkle_wavelength_m(0.4e-3, *args)
                               / tension_wrinkle_wavelength_m(0.2e-3, *args), math.sqrt(2))

    def test_screen_statuses(self):
        base = dict(thickness_m=0.2e-3, span_length_m=2.0, tension_stress_pa=30e6,
                    strip_width_m=1.5)
        r = tension_trough_screen(**base)
        self.assertEqual(r['status'], 'LATERAL_STRESS_UNKNOWN_THRESHOLDS_ONLY')
        self.assertAlmostEqual(r['expected_trough_count_across_width'],
                               1.5 / r['wrinkle_wavelength_m'])
        self.assertEqual(tension_trough_screen(**base, lateral_compressive_stress_pa=0.1e6)
                         ['status'], 'BELOW_TROUGH_THRESHOLD')
        self.assertEqual(tension_trough_screen(**base, roller_radius_m=0.1,
                                               lateral_compressive_stress_pa=1e6)['status'],
                         'TROUGHS_EXPECTED')
        self.assertEqual(tension_trough_screen(**base, roller_radius_m=0.1,
                                               lateral_compressive_stress_pa=100e6)['status'],
                         'ROLLER_WRINKLE_EXPECTED')
        long_span = tension_trough_screen(**base, roller_radius_m=0.1,
                                          lateral_compressive_stress_pa=1e6)
        self.assertNotIn('ROLLER_WRINKLE_THRESHOLD_BELOW_TROUGH_THRESHOLD_SHORT_SPAN',
                         long_span['flags'])
        self.assertGreater(long_span['wrinkle_to_trough_threshold_ratio'], 1.0)
        ok = tension_trough_screen(**base, observed_spacing_m=0.3)
        self.assertTrue(ok['observed_spacing_consistent'])
        self.assertFalse(tension_trough_screen(**base, observed_spacing_m=0.05)
                         ['observed_spacing_consistent'])
        dumps(ok)


class TestHelpers(unittest.TestCase):
    def test_two_tone(self):
        r = two_tone_positions_m([1.2, 1.6, 1.0], 0.75, 1.5)
        # previous widths 1.2 and 1.0 (narrower than 1.5) -> edges 0.75 -/+ 0.6 and 0.5
        expected = [0.15, 0.25, 1.25, 1.35]
        self.assertEqual(len(r['band_positions_m']), 4)
        for a, b in zip(r['band_positions_m'], expected):
            self.assertAlmostEqual(a, b)
        self.assertEqual(r['status'], 'TWO_TONE_EDGES_PREDICTED')
        self.assertEqual(two_tone_positions_m([1.6], 0.75, 1.5)['status'],
                         'NO_NARROWER_PREVIOUS_WIDTHS')

    def test_grinding_pitch(self):
        self.assertAlmostEqual(grinding_feed_pitch_m(0.01, 0.5), 0.02)

    def test_spacing_exact_multiples(self):
        sp = spacing_analysis([0.104, 0.0, 0.026, 0.078])
        self.assertEqual(sp['positions_m'], [0.0, 0.026, 0.078, 0.104])
        for a, b in zip(sp['gaps_m'], [0.026, 0.052, 0.026]):
            self.assertAlmostEqual(a, b)
        self.assertAlmostEqual(sp['mean_gap_m'], 0.104 / 3)
        m = match_spacing(sp['gaps_m'], 0.026)
        self.assertEqual(m['status'], 'ALL_GAPS_MATCH')
        self.assertEqual(m['multiples'], [1, 2, 1])
        reg = spacing_analysis([0.1 * i for i in range(6)])
        self.assertTrue(reg['regular'])
        self.assertAlmostEqual(reg['coefficient_of_variation'], 0.0, places=12)

    def test_spacing_irregular(self):
        sp = spacing_analysis([0.0, 0.03, 0.11, 0.13, 0.31])
        self.assertEqual(sp['status'], 'IRREGULAR_SPACING')
        gaps = [0.03, 0.08, 0.02, 0.18]
        mean = sum(gaps) / 4
        cv = math.sqrt(sum((g - mean) ** 2 for g in gaps) / 4) / mean
        self.assertAlmostEqual(sp['coefficient_of_variation'], cv)
        m = match_spacing(sp['gaps_m'], 0.026)
        # gaps/pitch = 1.154, 3.077, 0.769, 6.923 -> deviations 0.154, 0.077, 0.231, 0.077
        self.assertEqual(m['status'], 'SOME_GAPS_MATCH')
        self.assertEqual([g['matched'] for g in m['gaps']], [False, True, False, True])
        self.assertEqual(m['multiples'], [3, 7])
        self.assertEqual(match_spacing([0.5], 0.026)['gaps'][0]['nearest_multiple'], 8)

    def test_match_positions(self):
        r = match_positions([0.2, 0.5, 0.9], [0.21, 0.7], 0.02)
        self.assertEqual(r['status'], 'SOME_OBSERVED_POSITIONS_MATCHED')
        self.assertEqual(r['unmatched_positions_m'], [0.7])
        self.assertEqual(r['unexplained_predicted_indices'], [1, 2])
        self.assertEqual(match_positions([], [0.1], 0.01)['status'],
                         'NO_OBSERVED_POSITIONS_MATCHED')


class TestValidationAndJson(unittest.TestCase):
    def test_validation_errors(self):
        bad = [
            lambda: roll_line_compliance_m2_n(True, 0.002),
            lambda: roll_line_compliance_m2_n(float('nan'), 0.002),
            lambda: local_bump_transfer(0.05, 0.002, -1.0),
            lambda: local_bump_transfer(0.05, 0.002, 1e10, n_rolls=3),
            lambda: local_bump_transfer(0.05, 0.002, 1e10, n_rolls=True),
            lambda: transfer_radius_profile([0, 0.1, 0.25, 0.3], [0.0] * 4,
                                            bite_half_length_m=0.003,
                                            strip_stiffness_per_width_pa=1e10,
                                            roll_radius_m=0.2),
            lambda: transfer_radius_profile([0, 0.1, 0.2, 0.3], [0.0] * 3,
                                            bite_half_length_m=0.003,
                                            strip_stiffness_per_width_pa=1e10,
                                            roll_radius_m=0.2),
            lambda: crown_heredity(0.0, 0.0, 1e-3, 2e-3, 0.5),
            lambda: crown_heredity(0.0, 0.0, 2e-3, 1e-3, 1.5),
            lambda: shohet_townsend_window(0.2e-3, 1.5, beta='2'),
            lambda: differential_elongation([0, 0.1], [1e-3, 1e-3], [0.0, 1e-3]),
            lambda: differential_elongation([0.1, 0.0], [1e-3] * 2, [1e-3] * 2),
            lambda: flatness_from_elongation([0, 0.1], [0, 0], youngs_modulus_pa=E_AL,
                                             poisson_ratio=0.6, thickness_m=1e-3,
                                             mean_tension_pa=1e6),
            lambda: flatness_from_elongation([0, 0.1], [0, 0], youngs_modulus_pa=E_AL,
                                             poisson_ratio=0.3, thickness_m=1e-3,
                                             mean_tension_pa=-1.0),
            lambda: coil_ridge_buildup(1e-6, 1e-3, 0.5, 0.4, 200e6, 30e6),
            lambda: tension_trough_screen(0.2e-3, 2.0, 0.0, 1.5),
            lambda: tension_trough_screen(0.2e-3, 2.0, 30e6, 1.5,
                                          lateral_compressive_stress_pa=-1.0),
            lambda: spacing_analysis([0.1]),
            lambda: spacing_analysis([0.1, 0.1]),
            lambda: match_spacing([0.1], 0.0),
            lambda: grinding_feed_pitch_m(0.01, 0),
            lambda: two_tone_positions_m('1.2', 0.75, 1.5),
            lambda: thermal_stripe_flatness(Z, stripe(1e-7), exit_thickness_m=0.2e-3,
                                            strip_stiffness_per_width_pa=1e10,
                                            bite_half_length_m=0.004, roll_radius_m=0.2,
                                            strip_width_m=0.01, mean_tension_pa=30e6),
        ]
        for i, f in enumerate(bad):
            with self.subTest(i=i):
                with self.assertRaises(ValueError):
                    f()

    def test_json_serialisable(self):
        results = [
            local_bump_transfer(0.05, 0.002, 1e10, roll_radius_m=0.2, radius_deviation_m=1e-7),
            transfer_radius_profile(Z[:100], stripe(1e-7)[:100], bite_half_length_m=0.003,
                                    strip_stiffness_per_width_pa=1e10, roll_radius_m=0.2),
            crown_heredity(1e-5, 2e-5, 1e-3, 0.5e-3, 0.4),
            shohet_townsend_window(1e-3, 1.5), classify_crown_change(1e-5, 1e-3, 0, 0.5e-3, 1.5),
            differential_elongation([0, 0.1], [1e-3] * 2, [0.5e-3, 0.49e-3]),
            flatness_from_elongation(Z, [0.0] * len(Z), youngs_modulus_pa=E_AL,
                                     poisson_ratio=NU_AL, thickness_m=1e-3,
                                     mean_tension_pa=1e7, yield_stress_pa=1e8),
            coil_ridge_buildup(5e-6, 0.21e-3, 0.305, 0.9, 200e6, 30e6),
            coil_ridge_buildup(0.0, 0.21e-3, 0.305, 0.9, 200e6, 30e6),
            tension_trough_screen(0.21e-3, 4.0, 30e6, 1.5, roller_radius_m=0.15,
                                  lateral_compressive_stress_pa=1e6, observed_spacing_m=0.4),
            two_tone_positions_m([1.2], 0.75, 1.5), spacing_analysis([0.0, 0.026]),
            match_spacing([0.026], 0.026), match_positions([0.1], [0.1], 0.0)]
        for r in results:
            dumps(r)
            self.assertIn('status', r)
            self.assertIsInstance(r['flags'], list)
            self.assertIsInstance(r['limitations'], list)
            self.assertIn('threshold_basis', r)
            self.assertIn('sources', r)


if __name__ == '__main__':
    unittest.main()


class TransferForceProfileTests(unittest.TestCase):
    """SPEC17 package 7: a local force change per width transferred into thickness."""

    KW = dict(bite_half_length_m=0.004, strip_stiffness_per_width_pa=3e11, roll_radius_m=0.135)

    def _wave(self, lam, n=128, amp=1e-7):
        dz = 4 * lam / n                       # four whole waves in the window
        z = [i * dz for i in range(n)]
        return z, [amp * math.cos(2 * math.pi * x / lam) for x in z]

    def test_matches_the_radius_transfer_for_one_sinusoid(self):
        lam = 0.05
        z, dr = self._wave(lam)
        c = ss.roll_line_compliance_m2_n(lam, self.KW['bite_half_length_m'])
        dp = [-2 * v / (2 * c) for v in dr]
        for fb in ({}, {'exit_tension_force_sensitivity_per_width_m': 2e-4,
                        'exit_thickness_m': 30e-6, 'xi': 1.0}):
            a = ss.transfer_force_profile(z, dp, **self.KW, **fb)['local_thickness_change_m']
            b = ss.transfer_radius_profile(z, dr, n_rolls=2, **self.KW,
                                           **fb)['local_thickness_change_m']
            for x, y in zip(a, b):
                self.assertLessEqual(abs(x - y), 1e-9 * max(abs(v) for v in b))

    def test_zero_mean_sign_and_feedback_limit(self):
        z = [i * 0.005 for i in range(64)]
        self.assertTrue(all(v == 0 for v in ss.transfer_force_profile(
            z, [0.0] * 64, **self.KW)['local_thickness_change_m']))
        # the mean component keeps Q: a uniform force change gives a uniform dh with Q
        r = ss.transfer_force_profile(z, [1e3] * 64, **self.KW,
                                      exit_tension_force_sensitivity_per_width_m=1e-3,
                                      exit_thickness_m=30e-6)
        c = ss.roll_line_compliance_m2_n(0.135, 0.004)
        want = 2 * c / (1 + 2 * c * 3e11) * 1e3
        self.assertTrue(all(abs(v - want) < 1e-12 * want for v in r['local_thickness_change_m']))
        # more friction (positive force) -> thicker strip (dh > 0)
        g = [1e3 * math.exp(-((x - 0.16) / 0.03) ** 2) for x in z]
        r = ss.transfer_force_profile(z, g, **self.KW)
        self.assertGreater(r['peak_local_thickness_change_m'], 0)
        # feedback dominant: eps = -xi*dh/h -> -dp0'/(N_x'*E), independent of gauge
        gm = [v - sum(g) / 64 for v in g]          # mean-free (the mean keeps Q)
        k = max(range(64), key=lambda i: abs(gm[i]))
        for h in (30e-6, 3e-6):
            r = ss.transfer_force_profile(z, gm, **dict(self.KW, strip_stiffness_per_width_pa=1.0),
                                          exit_tension_force_sensitivity_per_width_m=1.0,
                                          exit_thickness_m=h)
            eps = -r['local_thickness_change_m'][k] / h
            self.assertAlmostEqual(eps / (-gm[k] / 70e9), 1.0, delta=1e-3)

    def test_validation_and_radius_transfer_unchanged(self):
        z = [i * 0.005 for i in range(16)]
        with self.assertRaises(ValueError):
            ss.transfer_force_profile(z, [2e9] * 16, **self.KW)
        with self.assertRaises(ValueError):
            ss.transfer_force_profile(z, [0.0] * 15, **self.KW)
        with self.assertRaises(ValueError):
            ss.transfer_force_profile(z[:-1] + [1.0], [0.0] * 16, **self.KW)
        dr = [1e-7 * math.sin(i) for i in range(16)]
        a = ss.transfer_radius_profile(z, dr, **self.KW)
        b = ss.transfer_radius_profile(z, dr, **self.KW)
        self.assertEqual(a, b)


class WidthCouplingKernelTests(unittest.TestCase):
    """SPEC19 package 8: the width-coupling kernel (a second estimate of the tension feedback)."""

    # bite sensitivities of the committed demos (artifacts/band_diagnosis/*.result.json, 'bite')
    LENGTHWISE = dict(width=1.5, h=0.21e-3, Q=None, F_h=None)

    @staticmethod
    def _bite(name):
        from pathlib import Path
        from tests import before_a12
        if name in ('battery-foil-demo', 'mill-data-demo'):      # the bites of these numbers
            r = before_a12.result(name)
        else:
            p = (Path(__file__).resolve().parents[1] / 'artifacts' / 'band_diagnosis'
                 / f'{name}.result.json')
            r = json.loads(p.read_text(encoding='utf-8'))
        return r['bite'], r['inputs']['pass']['exit_thickness_m'], r['inputs']['pass']['width_m']

    def _kernel(self, name, closure):
        b, h, w = self._bite(name)
        return ss.width_coupling_kernel(
            strip_stiffness_per_width_pa=b['strip_modulus_n_m'] / w,
            exit_tension_force_sensitivity_per_width_m=-b['dforce_dexit_tension_m2'] / w,
            entry_tension_force_sensitivity_per_width_m=-b['dforce_dentry_tension_m2'] / w,
            dslip_dexit_thickness_per_m=b['dslip_dexit_thickness_per_m'],
            dslip_dexit_tension_per_pa=b['dslip_dexit_tension_per_pa'],
            dslip_dentry_tension_per_pa=b['dslip_dentry_tension_per_pa'], exit_thickness_m=h,
            strip_youngs_modulus_pa=70e9, strip_poisson_ratio=0.33, closure=closure)

    def test_span_strain_ratio_closed_forms_and_conditions(self):
        nu = 0.33
        self.assertAlmostEqual(ss.span_strain_ratio(nu, 'no_lateral_velocity'),
                               (3 - nu) * (1 + nu) / (3 + nu), places=12)
        self.assertAlmostEqual(ss.span_strain_ratio(nu, 'no_lateral_velocity'), 1.066396, 6)
        self.assertEqual(ss.span_strain_ratio(nu, 'uniaxial'), 1.0)
        self.assertAlmostEqual(ss.span_strain_ratio(nu, 'shear_free'), 1 - nu, places=12)
        for closure, key in (('no_lateral_velocity', 'e_duz_dx'), ('uniaxial', 'sigma_zz'),
                             ('shear_free', 'sigma_xz')):
            f = ss.closure_field_at_bite(nu, closure, kappa=30.0)
            self.assertLess(abs(f[key]), 1e-9 * abs(f['sigma_xx']))
            self.assertAlmostEqual(f['chi'], ss.span_strain_ratio(nu, closure), places=12)
        with self.assertRaises(ValueError):
            ss.span_strain_ratio(nu, 'clamped')

    def test_lengthwise_row(self):
        k = self._kernel('lengthwise-bands-demo', 'no_lateral_velocity')
        self.assertLess(abs(k['strip_stiffness_per_width_pa'] / 1.186e10 - 1), 1e-3)
        self.assertLess(abs(k['pointwise_feedback_stiffness_per_width_pa'] / 1.009e12 - 1), 1e-3)
        self.assertLess(abs(k['feedback_stiffness_per_width_pa'] / 6.957e11 - 1), 1e-3)
        self.assertAlmostEqual(k['ratio_to_pointwise'], 0.690, delta=1e-3)
        self.assertAlmostEqual(k['exit_stress_per_thickness_over_e_per_h'], 0.260, delta=1e-3)
        self.assertAlmostEqual(k['entry_stress_per_thickness_over_e_per_h'], 0.198, delta=1e-3)
        u = self._kernel('lengthwise-bands-demo', 'uniaxial')
        self.assertLess(abs(u['feedback_stiffness_per_width_pa'] / 2.432e11 - 1), 1e-3)
        sf = self._kernel('lengthwise-bands-demo', 'shear_free')
        self.assertLess(abs(sf['feedback_stiffness_per_width_pa'] / -3.446e12 - 1), 1e-3)
        self.assertFalse(sf['defined'])

    def test_battery_foil_row(self):
        k = self._kernel('battery-foil-demo', 'no_lateral_velocity')
        self.assertLess(abs(k['strip_stiffness_per_width_pa'] / 7.389e10 - 1), 1e-3)
        self.assertLess(abs(k['pointwise_feedback_stiffness_per_width_pa'] / 1.472e13 - 1), 1e-3)
        self.assertLess(abs(k['feedback_stiffness_per_width_pa'] / 1.500e12 - 1), 1e-3)
        self.assertAlmostEqual(k['ratio_to_pointwise'], 0.102, delta=1e-3)
        self.assertAlmostEqual(k['exit_stress_per_thickness_over_e_per_h'], 0.0864, delta=1e-4)
        self.assertAlmostEqual(k['entry_stress_per_thickness_over_e_per_h'], 0.0241, delta=1e-4)
        u = self._kernel('battery-foil-demo', 'uniaxial')
        self.assertLess(abs(u['feedback_stiffness_per_width_pa'] / 1.280e11 - 1), 1e-3)
        sf = self._kernel('battery-foil-demo', 'shear_free')
        self.assertLess(abs(sf['feedback_stiffness_per_width_pa'] / -1.074e13 - 1), 1e-3)
        self.assertFalse(sf['defined'])

    def _plain(self, **kw):
        base = dict(strip_stiffness_per_width_pa=1e10,
                    exit_tension_force_sensitivity_per_width_m=0.01,
                    entry_tension_force_sensitivity_per_width_m=0.005,
                    dslip_dexit_thickness_per_m=-500.0, dslip_dexit_tension_per_pa=2e-12,
                    dslip_dentry_tension_per_pa=-5e-12, exit_thickness_m=0.2e-3,
                    strip_youngs_modulus_pa=70e9, strip_poisson_ratio=0.33)
        base.update(kw)
        return ss.width_coupling_kernel(**base)

    def test_limits_and_xi_scaling(self):
        h, E = 0.2e-3, 70e9
        k = self._plain(dslip_dentry_tension_per_pa=0.0, closure='uniaxial')
        ax = (-500.0 + 1 / h) / (1 / E - 2e-12)
        self.assertLess(abs(k['exit_stress_per_thickness_pa_m'] / ax - 1), 1e-12)
        self.assertLess(abs(k['entry_stress_per_thickness_pa_m'] / ax - 1), 1e-12)
        far = self._plain(dslip_dexit_tension_per_pa=-1e-3)
        self.assertLess(abs(far['exit_stress_per_thickness_pa_m']), 1e-3 * abs(ax))
        # xi scales every term linearly with f_h = 0
        a = self._plain(dslip_dexit_thickness_per_m=0.0, xi=1.0)
        b = self._plain(dslip_dexit_thickness_per_m=0.0, xi=0.5)
        self.assertAlmostEqual(b['feedback_stiffness_per_width_pa']
                               / a['feedback_stiffness_per_width_pa'], 0.5, places=12)
        self.assertAlmostEqual(b['ratio_to_pointwise'], a['ratio_to_pointwise'], places=12)

    def test_sign_reversal_reported_never_clipped(self):
        k = self._plain(dslip_dexit_tension_per_pa=1e-9)    # denominator negative
        self.assertFalse(k['defined'])
        self.assertIsNone(k['feedback_stiffness_per_width_pa'])
        self.assertIn('denominator', k['reason'])

    def test_stress_development_fraction(self):
        lam, nu = 0.2, 0.33
        self.assertEqual(ss.stress_development_fraction(0.0, lam, nu), 0.0)
        x95 = 3.94 / (2 * math.pi / lam)
        self.assertAlmostEqual(ss.stress_development_fraction(x95, lam, nu), 0.95, delta=1e-3)
        prev = -1.0
        for i in range(50):
            f = ss.stress_development_fraction(i * 0.01, lam, nu)
            self.assertGreater(f, prev)
            prev = f
        d = ss.distance_to_development(0.95, lam, nu)
        self.assertAlmostEqual(ss.stress_development_fraction(d, lam, nu), 0.95, places=9)
        self.assertAlmostEqual(d / lam, 0.627, delta=0.005)        # about 0.63 wavelengths

    def test_supplied_feedback_equals_the_pointwise_call(self):
        z = [0.005 * i for i in range(64)]
        dr = [1e-6 * math.exp(-((x - 0.16) / 0.03) ** 2) for x in z]
        kw = dict(bite_half_length_m=0.003, strip_stiffness_per_width_pa=1.2e10,
                  roll_radius_m=0.2, n_rolls=1)
        nx, h, E, xi = 0.0128, 0.21e-3, 70e9, 1.0
        a = ss.transfer_radius_profile(z, dr, exit_tension_force_sensitivity_per_width_m=nx,
                                       exit_thickness_m=h, strip_youngs_modulus_pa=E, xi=xi,
                                       **kw)
        b = ss.transfer_radius_profile(z, dr, feedback_stiffness_per_width_pa=nx * E * xi / h,
                                       **kw)
        for u, v in zip(a['local_thickness_change_m'], b['local_thickness_change_m']):
            self.assertLessEqual(abs(u - v), 1e-12 * max(abs(u), 1e-30))
        with self.assertRaises(ValueError):
            ss.transfer_radius_profile(z, dr, exit_tension_force_sensitivity_per_width_m=nx,
                                       exit_thickness_m=h, feedback_stiffness_per_width_pa=1e11,
                                       **kw)


class SpanLateralStressTests(unittest.TestCase):
    """SPEC19 package 12 (G11): misalignment and taper of the span rollers; the worked numbers
    of the brief (E 70 GPa, nu 0.33)."""

    def _rel(self, got, want, tol=1e-4):
        self.assertLess(abs(got / want - 1), tol, (got, want))

    def test_beam_solution_conditions_and_shear_force(self):
        a, w, t, e, th = 3.0, 1.2, 30e-6, 70e9, 1e-3
        i = t * w ** 3 / 12

        # v = c2*x^2 + c3*x^3 (the brief's solution); derivatives of the polynomial
        c2, c3 = th / a, -th / (3 * a * a)
        v = lambda x: c2 * x * x + c3 * x ** 3          # noqa: E731
        dv = lambda x: 2 * c2 * x + 3 * c3 * x * x      # noqa: E731
        d2v = lambda x: 2 * c2 + 6 * c3 * x             # noqa: E731
        d3v = 6 * c3
        self.assertEqual((v(0.0), dv(0.0)), (0.0, 0.0))
        self.assertLess(abs(dv(a) - th), 1e-15)
        self.assertLess(abs(d2v(a)), 1e-15)
        # the derivative formulas agree with the polynomial itself (central differences)
        hx = 1e-4
        self.assertLess(abs((v(1.0 + hx) - v(1.0 - hx)) / (2 * hx) - dv(1.0)), 1e-9)
        self.assertLess(abs((dv(1.0 + hx) - dv(1.0 - hx)) / (2 * hx) - d2v(1.0)), 1e-9)
        # V = E*I*|v'''| = 2*E*I*theta/a^2 (constant along the span)
        self._rel(e * i * abs(d3v), 2 * e * i * th / a ** 2, 1e-12)
        tau = ss.misalignment_shear_stress_pa(th, a, w, e)
        self._rel(tau, 2 * e * i * th / a ** 2 / (w * t), 1e-12)
        self._rel(tau, e * w * w * th / (6 * a * a), 1e-12)

    def _quoted(self, got, text, scale):
        """``got`` equals the brief's number ``text`` (times ``scale``) to its last quoted
        digit (half a unit of that digit)."""
        mant = text.replace('.', '').lstrip('0')
        sig = len(mant)
        want = float(text) * scale
        unit = 10 ** (math.floor(math.log10(abs(want))) - sig + 1)
        self.assertLessEqual(abs(got - want), 0.5 * unit * (1 + 1e-9), (got, text))

    def test_worked_table(self):
        # trough threshold [Pa], critical shear [MPa], critical misalignment troughs [mm/m],
        # wrinkle threshold [MPa], critical misalignment wrinkles [mm/m], x 15 [mm/m]
        for h, a, w, sx, r, want in (
                (30e-6, 3.0, 1.2, 40e6, 0.125, ('32152', '1.1345', '0.6078', '10.275', '12.18',
                                                '183')),
                (50e-6, 3.0, 1.2, 35e6, 0.125, ('50125', '1.3255', '0.7101', '17.125', '16.01',
                                                '240')),
                (210e-6, 4.0, 1.5, 30e6, 0.15, ('146182', '2.0992', '1.2795', '59.94', '44.75',
                                                '671'))):
            g = ss.span_lateral_stress(h, a, sx, w, roller_radius_m=r, youngs_modulus_pa=E_AL,
                                       poisson_ratio=NU_AL)
            got = (-g['trough_critical_lateral_stress_pa'],
                   g['critical_shear_stress_troughs_pa'], g['critical_misalignment_troughs_rad'],
                   -g['roller_wrinkle_critical_lateral_stress_pa'],
                   g['critical_misalignment_wrinkles_rad'],
                   g['foil_factor_context'][
                       'critical_misalignment_wrinkles_times_aluminium_factor_rad'])
            for x, y, sc in zip(got, want, (1, 1e6, 1e-3, 1e6, 1e-3, 1e-3)):
                self._quoted(x, y, sc)
            # and 1e-4 relative against the full-precision closed forms of the prototype
            s_tr = (math.pi * h / a) * math.sqrt(E_AL * sx / (3 * (1 - NU_AL ** 2)))
            s_w = E_AL * h / (r * math.sqrt(3 * (1 - NU_AL ** 2)))
            for x, y in ((got[0], s_tr), (got[3], s_w),
                         (got[2], 6 * a * a * math.sqrt(s_tr * (sx + s_tr)) / (E_AL * w * w)),
                         (got[4], 6 * a * a * math.sqrt(s_w * (sx + s_w)) / (E_AL * w * w))):
                self._rel(x, y, 1e-4)
            self.assertIsNone(g['shear_stress_pa'])
            self.assertIsNone(g['computed_lateral_compressive_stress_pa'])
            self.assertTrue(0.19 <= g['tension_stiffening_parameter'] <= 0.21 or h > 100e-6)
            self.assertEqual(g['flags'], [])

    def test_forward_and_critical_inverse(self):
        g = ss.span_lateral_stress(30e-6, 3.0, 40e6, 1.2, misalignment_rad=1e-4,
                                   roller_radius_m=0.125, youngs_modulus_pa=E_AL,
                                   poisson_ratio=NU_AL)
        self._rel(g['shear_stress_pa'], 186667)
        self._rel(g['second_principal_stress_pa'], -871.1)
        self.assertLess(g['computed_lateral_compressive_stress_pa'],
                        -g['trough_critical_lateral_stress_pa'])
        for s in (g['trough_critical_lateral_stress_pa'],
                  g['roller_wrinkle_critical_lateral_stress_pa']):
            th = ss.critical_misalignment_rad(s, 40e6, 3.0, 1.2, E_AL)
            tau = ss.misalignment_shear_stress_pa(th, 3.0, 1.2, E_AL)
            self.assertLess(abs(-ss.second_principal_stress_pa(40e6, tau) / abs(s) - 1), 1e-9)

    def test_taper_equals_misalignment_m_times_a(self):
        th = ss.taper_equivalent_misalignment_rad(10e-6, 0.125, 1.2, 3.0)
        self._rel(th, 0.2e-3, 1e-12)
        self._rel(th, 10e-6 / (0.125 * 1.2) * 3.0, 1e-12)
        a = ss.span_lateral_stress(30e-6, 3.0, 40e6, 1.2, taper_radius_difference_m=10e-6,
                                   roller_radius_m=0.125)
        b = ss.span_lateral_stress(30e-6, 3.0, 40e6, 1.2, misalignment_rad=0.2e-3,
                                   roller_radius_m=0.125)
        self._rel(a['shear_stress_pa'], b['shear_stress_pa'], 1e-12)
        both = ss.span_lateral_stress(30e-6, 3.0, 40e6, 1.2, misalignment_rad=1e-3,
                                      taper_radius_difference_m=10e-6, roller_radius_m=0.125)
        self._rel(both['combined_misalignment_rad'], 1.2e-3, 1e-12)   # added in magnitude

    def test_small_shear_limit(self):
        for tau in (1e3, 1e5):
            s2 = ss.second_principal_stress_pa(40e6, tau)
            self._rel(s2, -tau * tau / 40e6, 1e-4 if tau > 1e4 else 1e-8)
        self.assertEqual(ss.second_principal_stress_pa(40e6, 0.0), 0.0)
        self._rel(ss.second_principal_stress_pa(40e6, 30e6),
                  20e6 - math.sqrt(400e12 + 900e12), 1e-12)

    def test_roller_deflection_beam_quantities(self):
        g = ss.span_lateral_stress(
            30e-6, 3.0, 40e6, 1.2, misalignment_rad=0.0, roller_radius_m=0.125,
            roller={'outer_diameter_m': 0.25, 'wall_thickness_m': 0.010, 'face_length_m': 1.5,
                    'youngs_modulus_pa': 210e9, 'wrap_angle_rad': math.pi / 2})
        rd = g['roller_deflection']
        self._rel(rd['load_per_length_n_m'], 1697.06)
        self._rel(rd['second_moment_m4'], 5.4381e-5)
        self._rel(rd['mid_length_curvature_per_m'], 4.179e-5, 2e-4)
        self._rel(rd['end_slope_rad'], 2.090e-5, 2e-4)
        self.assertIn('no lateral stress', rd['note'])
        self.assertEqual(g['shear_stress_pa'], 0.0)      # the deflection adds no stress

    def test_flags_foil_factor_and_limitations(self):
        g = ss.span_lateral_stress(30e-6, 1.0, 40e6, 1.2, misalignment_rad=1e-4)
        self.assertIn(ss.SPAN_FLAG_SHORT, g['flags'])
        self.assertIsNone(g['critical_misalignment_wrinkles_rad'])
        self.assertIsNone(g['foil_factor_context'][
            'critical_misalignment_wrinkles_times_aluminium_factor_rad'])
        g = ss.span_lateral_stress(30e-6, 9.0, 200e6, 1.2)
        self.assertGreater(g['tension_stiffening_parameter'], 0.5)
        self.assertIn(ss.SPAN_FLAG_STIFFENING, g['flags'])
        ff = ss.span_lateral_stress(20e-6, 3.0, 40e6, 1.2)['foil_factor_context']
        self.assertEqual((ff['aluminium_factor'], ff['copper_factor_range']), (15.0, [7.0, 10.0]))
        self.assertTrue(ff['gauge_within_trials'])
        self.assertIn('not applied', ff['note'])
        lim = ' '.join(g['limitations'])
        for words in ('isolated span', 'Misalignment and taper only', 'roller deflection',
                      'baggy lane', 'moment transfer', 'slack edge', 'traction', '15 times'):
            self.assertIn(words, lim)
        dumps(g)

    def test_rejections(self):
        base = dict(thickness_m=30e-6, span_length_m=3.0, tension_stress_pa=40e6,
                    strip_width_m=1.2)
        for kw in ({'misalignment_rad': -1e-4}, {'misalignment_rad': 0.2},
                   {'taper_radius_difference_m': 2e-3, 'roller_radius_m': 0.1},
                   {'taper_radius_difference_m': 1e-5},          # no roller radius
                   {'roller_radius_m': 0.0}, {'misalignment_rad': True},
                   {'roller': {'outer_diameter_m': 0.25}},
                   {'roller': {'outer_diameter_m': 0.25, 'wall_thickness_m': 0.2,
                               'face_length_m': 1.5, 'youngs_modulus_pa': 210e9,
                               'wrap_angle_rad': 1.0}}):
            with self.assertRaises(ValueError, msg=kw):
                ss.span_lateral_stress(**base, **kw)
        with self.assertRaises(ValueError):
            ss.critical_misalignment_rad(1e4, 0.0, 3.0, 1.2)
        with self.assertRaises(ValueError):
            ss.roller_deflection(0.25, 0.01, 1.5, 210e9, 4.0, 1200.0)


class LateralFlowFilterTests(unittest.TestCase):
    """SPEC23 package 6: the lateral-flow filter of P3-OGA91 eq. 18 (an option) in the transfer
    and the flatness chain, and the pointwise feedback with the entry-tension term."""
    A = 1.1921e-3                          # the battery-foil demo pass (bite half-length)
    Q, H, NX, E = 7.3888e10, 30e-6, 6.3088e-3, 70e9
    LF = {'beta': 0.05, 'reduction': 0.4, 'arc_m': 2 * 1.1921e-3, 'flow_stress_pa': 175e6,
          'strip_modulus_pa': 70e9}
    ROLL = {'roll_youngs_modulus_pa': 210e9, 'roll_poisson_ratio': 0.3}

    def common(self):
        return dict(bite_half_length_m=self.A, strip_stiffness_per_width_pa=self.Q,
                    roll_radius_m=0.135, **self.ROLL)

    def feedback(self, xi=1.0):
        return dict(exit_tension_force_sensitivity_per_width_m=self.NX, exit_thickness_m=self.H,
                    strip_youngs_modulus_pa=self.E, xi=xi)

    @staticmethod
    def cosine(lam, n=80, period=0.4, amp=1e-6):
        z = [i * period / n for i in range(n)]
        return z, [amp * math.cos(2 * math.pi * x / lam) for x in z]

    def test_filter_against_the_research_values(self):
        # 0.98 / 0.85 / 0.58 / 0.18 at 0.3 / 0.1 / 0.05 / 0.02 m [P3 1.3; p3r/kiss_onset.out]
        for lam, f in ((0.30, 0.980), (0.10, 0.848), (0.05, 0.582), (0.02, 0.182)):
            self.assertAlmostEqual(ss.lateral_flow_filter(lam, self.LF), f, delta=1e-3)
        self.assertEqual(ss.lateral_flow_filter(math.inf, self.LF), 1.0)

    def test_without_the_option_bit_identical(self):
        z, dr = self.cosine(0.05)
        a = transfer_radius_profile(z, dr, **self.common(), **self.feedback())
        b = transfer_radius_profile(z, dr, **self.common(), **self.feedback(), lateral_flow=None)
        self.assertEqual(dumps(a), dumps(b))
        self.assertNotIn('length_strain_thickness_change_m', a)
        # zero strength: the same numbers, and the length strain sees the thickness change
        c = transfer_radius_profile(z, dr, **self.common(), **self.feedback(),
                                    lateral_flow=dict(self.LF, beta=0.0))
        self.assertEqual(c['local_thickness_change_m'], a['local_thickness_change_m'])
        self.assertEqual(c['length_strain_thickness_change_m'], a['local_thickness_change_m'])
        zs = [0.75 + (i - 120) * DZ for i in range(240)]
        prof = [2e-6 * math.exp(-((x - 0.8) / 0.02) ** 2) for x in zs]
        kw = dict(exit_thickness_m=self.H, strip_stiffness_per_width_pa=self.Q,
                  bite_half_length_m=self.A, roll_radius_m=0.135, strip_width_m=1.2,
                  mean_tension_pa=40e6, **self.ROLL,
                  exit_tension_force_sensitivity_per_width_m=self.NX)
        t1 = thermal_stripe_flatness(zs, prof, **kw)
        t2 = thermal_stripe_flatness(zs, prof, **kw, lateral_flow=None)
        self.assertEqual(dumps(t1), dumps(t2))
        t3 = thermal_stripe_flatness(zs, prof, **kw, lateral_flow=self.LF)
        self.assertIn('lateral_flow', t3)
        self.assertEqual(t3['saturated_bands'], [])
        self.assertLess(t3['linear_feedback_peak_i_units'], t1['linear_feedback_peak_i_units'])

    def test_single_cosine_closed_form(self):
        # eps = xi*F*2*T_F/h per unit radius deviation, T_F = 1/(1 + 2*C*(Q + K*F)) [derived]
        for lam, xi in ((0.05, 1.0), (0.10, 0.8), (0.02, 1.0)):
            z, dr = self.cosine(lam)
            tr = transfer_radius_profile(z, dr, **self.common(), **self.feedback(xi),
                                         lateral_flow=self.LF)
            el = differential_elongation(z, [self.H] * len(z),
                                         [self.H + v for v in
                                          tr['length_strain_thickness_change_m']], xi=xi)
            f = ss.lateral_flow_filter(lam, self.LF)
            c = roll_line_compliance_m2_n(lam, self.A, 210e9, 0.3)
            k = self.NX * self.E * xi / self.H
            t_f = 1 / (1 + 2 * c * (self.Q + k * f))
            got = max(el['elongation']) / 1e-6
            self.assertAlmostEqual(got / (xi * f * 2 * t_f / self.H), 1.0, delta=1e-9)
            r = ss.lateral_flow_cosine_ratio(lam, bite_half_length_m=self.A,
                                             strip_stiffness_per_width_pa=self.Q,
                                             lateral_flow=self.LF,
                                             feedback_stiffness_per_width_pa=k, **self.ROLL)
            self.assertAlmostEqual(r['band_ratio'], f * (1 + 2 * c * (self.Q + k)) * t_f,
                                   delta=1e-12)

    def test_no_feedback_limit_is_the_filter(self):
        z, dr = self.cosine(0.05)
        e = []
        for lf in (None, self.LF):
            kw = {} if lf is None else {'lateral_flow': lf}
            tr = transfer_radius_profile(z, dr, **self.common(), **kw)
            dl = tr.get('length_strain_thickness_change_m', tr['local_thickness_change_m'])
            e.append(max(differential_elongation(z, [self.H] * len(z),
                                                 [self.H + v for v in dl])['elongation']))
        self.assertAlmostEqual(e[1] / e[0], ss.lateral_flow_filter(0.05, self.LF), delta=1e-12)

    def test_planner_values_and_the_pointwise_ratio(self):
        # SPEC23 section 0 point 7 / p3a/lateral.py: 0.582 without feedback, 0.994 pointwise at
        # 50 mm; the planner's kernel estimate scales the kernel stiffness with F (0.944)
        k_p, k_k = self.NX * self.E / self.H, 1.4999e12
        for lam, none, kern, pw in ((0.02, 0.182, 0.698, 0.954), (0.05, 0.582, 0.944, 0.994),
                                    (0.10, 0.848, 0.987, 0.999), (0.30, 0.980, 0.999, 1.000)):
            got = [ss.lateral_flow_cosine_ratio(
                lam, bite_half_length_m=self.A, strip_stiffness_per_width_pa=self.Q,
                lateral_flow=self.LF, feedback_stiffness_per_width_pa=k, **self.ROLL)[
                    'band_ratio'] for k in (0.0, k_k, k_p)]
            for g, ref in zip(got, (none, kern, pw)):
                self.assertAlmostEqual(g, ref, delta=1e-3)
        r = ss.lateral_flow_cosine_ratio(0.05, bite_half_length_m=self.A,
                                         strip_stiffness_per_width_pa=self.Q,
                                         lateral_flow=self.LF,
                                         feedback_stiffness_per_width_pa=k_p, **self.ROLL)
        self.assertLess(abs(r['band_ratio'] - 0.994), 0.005)

    def test_refusals(self):
        z, dr = self.cosine(0.05)
        for bad in (dict(self.LF, beta=1.5), dict(self.LF, beta=-0.1), {'beta': 0.05},
                    dict(self.LF, reduction=1.0), dict(self.LF, extra=1)):
            with self.assertRaises(ValueError):
                ss.lateral_flow_params(bad)
        with self.assertRaises(ValueError):            # a callable needs the filter
            transfer_radius_profile(z, dr, **self.common(),
                                    feedback_stiffness_per_width_pa=lambda f: 1e12)

    def test_entry_tension_feedback(self):
        # SPEC23 package 6 B: N_x' 6.3088e-3 m, N_e' 4.0600e-3 m, K 2.4194e13 Pa = 1.644 x
        r = ss.pointwise_feedback_with_entry_tension(6.3088e-3, 4.0600e-3, 30e-6, 70e9, 1.0)
        self.assertAlmostEqual(r['feedback_stiffness_per_width_pa'] / 2.4194e13, 1.0, delta=1e-4)
        self.assertAlmostEqual(r['ratio_to_pointwise'], 1.644, delta=1e-3)
        self.assertAlmostEqual(r['entry_flatness_stiffness_per_width_pa'],
                               (6.3088e-3 + 4.0600e-3) * 70e9, delta=1e-3)
        with self.assertRaises(ValueError):
            ss.pointwise_feedback_with_entry_tension(6.3e-3, -1e-3, 30e-6, 70e9, 1.0)



if __name__ == '__main__':
    unittest.main()
