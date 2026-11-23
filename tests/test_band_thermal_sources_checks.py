"""Review of Phase 3a, findings A1 and A2 (split from test_band_thermal_independent_sources to
keep each module short): which inputs are sources that do not scale with the bite heat, the
linearity check that refuses a scaled table, the per-pass stripes with such sources, and the
spray calibration with two spray rows (after-stop scan at 10 s and 0 s, thermal camber)."""
import copy
import json
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_report as brp
from physicroll import band_thermal as bt
from physicroll import band_width as bw
from tests.test_band_flatness_loop import WEAK
from tests.test_band_thermal_independent_sources import BAD, END, HEATER, ROWS, TC, _block, _raw


class SourcesFoundTests(unittest.TestCase):

    def test_sources_and_neutral_inputs(self):
        cases = [((None, None), []), ((HEATER, None), ['SURFACE_HEATERS']),
                 ((END, None), ['END_EXCHANGE_AT_ITS_OWN_TEMPERATURE']),
                 ((None, ROWS), ['SPRAY_ROWS_AT_OWN_COOLANT_TEMPERATURE']),
                 # neutral: a zero-power heater, an end at the coolant, rows without own
                 # temperature, a row at exactly the coolant temperature
                 (({'provenance': 't', 'heaters': [{'start_m': 0.1, 'end_m': 0.2,
                                                    'power_w': 0.0}]}, None), []),
                 (({'provenance': 't', 'end_htc_w_m2k': [500.0, 0.0]}, None), []),
                 (({'provenance': 't', 'end_htc_w_m2k': [500.0, 0.0],
                    'end_temperature_k': TC}, None), []),
                 (({'provenance': 't', 'end_htc_w_m2k': [0.0, 0.0],
                    'end_temperature_k': 400.0}, None), []),
                 ((None, {'provenance': 't', 'rows': [
                     {'role': 'basic', 'flow_share': 0.5, 'coolant_temperature_k': TC},
                     {'role': 'selective', 'flow_share': 0.5}]}), [])]
        for (ends, rows), want in cases:
            case = bd.validate_case(_raw(ends, rows))
            w = case['width_model']
            th = bw._Thermal(case, w, w['bite_heat_per_width_w_m'],
                             w['roll_heat_fraction_per_roll'])
            got = [s['source'] for s in bt.independent_sources(th)]
            self.assertEqual(got, want, (ends, rows))
            # the event section's scaled entries only where scaling is exact
            self.assertEqual(bt.event_scales(case, th.fraction, th) is None, bool(want))


class ScalingCheck(unittest.TestCase):

    def test_scaling_alone_is_caught_by_the_check(self):
        # the block without the zero-bite part (as before the fix): the check sees it and the
        # block gives no rows, a status and a plain reason
        with mock.patch.object(bt, 'independent_sources', return_value=[]):
            ts = _block(_raw(HEATER, None))[-1]
        self.assertEqual(ts['status'], 'NOT_EVALUATED_SCALING_CHECK_FAILED')
        self.assertNotIn('rows', ts)
        self.assertGreater(ts['linearity_check_max_relative_difference'],
                           bt.LINEARITY_TOLERANCE)
        self.assertIsNone(BAD.search(ts['reason']))
        # through the whole diagnosis: no per-pass table, the report says why
        with mock.patch.object(bt, 'independent_sources', return_value=[]):
            r = bd.diagnose(_raw(HEATER, None))
        tsd = r['width']['thermal_sensitivity']
        self.assertEqual(tsd['status'], 'NOT_EVALUATED_SCALING_CHECK_FAILED')
        self.assertNotIn('per_pass', tsd)
        html = brp.render_band_report(r)
        self.assertIn('Not shown: the table scales the stripe', html)
        json.dumps(r, allow_nan=False)


class PerPassWithSources(unittest.TestCase):

    def test_pass_stripe_is_a_direct_solve_at_that_bite_heat(self):
        case, w, th, sp, steady, ev, ts = _block(_raw(HEATER, None))
        heat = th.bite_heat
        gt = {'rows': [{'label': 'P1 case', 'manifest_onset_stripe_height_m': 5e-6,
                        'released_onset_stripe_height_m': 2e-6},
                       {'label': 'P2 half', 'manifest_onset_stripe_height_m': 5e-6,
                        'released_onset_stripe_height_m': 2e-6}]}
        rows = [{'bite_heat_per_width_w_m': heat, 'entry_temperature_k': 300.0,
                 'strip_temperature_rise_k': 10.0, 'strip_heat_fraction': 0.84},
                {'bite_heat_per_width_w_m': heat / 2, 'entry_temperature_k': 300.0,
                 'strip_temperature_rise_k': 5.0, 'strip_heat_fraction': 0.84}]
        result = {'width': {'thermal_sensitivity': ts, 'gauge_trend': gt},
                  'process': {'heating': {'operating': dict(rows[0]), 'schedule': rows}}}
        bt.attach_per_pass(result)
        pp = result['width']['thermal_sensitivity']['per_pass']
        for row in pp:
            t2 = copy.copy(th)
            t2.__dict__.pop('_zero_bite_cache', None)
            t2.bite_heat = row['bite_heat_per_width_w_m']
            t2.fraction = bt.share_to_fraction(row['strip_heat_share'])
            out = bw._steady_section(t2, sp)[0]
            idx = bw._inside(out['z_m'], th.centre, th.width)
            want = max(abs(out['local_deviation_m'][i]) for i in idx)
            self.assertLess(abs(row['scaled_largest_deviation_m'] - want), 1e-9 * want)
            # the gauge-trend onsets belong to the case stripe's shape: no ratio
            self.assertIsNone(row['ratio_stripe_to_in_mill_onset'])
        self.assertIn('another shape', result['width']['thermal_sensitivity'][
            'per_pass_onsets_not_given_reason'])
        self.assertIsNone(BAD.search(result['width']['thermal_sensitivity']['per_pass_text']))


class CalibrationWithRows(unittest.TestCase):
    """Finding A2: the after-stop scan, the zero-second scan and the camber with two rows."""

    def test_two_rows_all_three_branches(self):
        raw = _raw(None, {'provenance': 'test', 'rows': [
            {'role': 'basic', 'flow_share': 0.25},
            {'role': 'selective', 'flow_share': 0.75, 'nozzle_levels': list(WEAK)}]})
        raw['width_model']['events'] = []
        raw['tribology'] = None
        case = bd.validate_case(raw)
        w = case['width_model']
        num = dict(bt.CALIBRATION_QUICK)
        model = bt._calibration_model(case, w, 4e5, 0.08, num)
        pos = [0.06 + 0.04 * i for i in range(12)]
        for kind, extra in (('roll_surface_temperature_after_stop', {'seconds_after_stop': 10.0}),
                            ('roll_surface_temperature_after_stop', {'seconds_after_stop': 0.0}),
                            ('thermal_camber', {})):
            probe = bt.validate_calibration(dict(
                kind=kind, positions_m=pos, provenance='twin',
                values=[0.0] * 12 if kind == 'thermal_camber' else [300.0] * 12, **extra), 0.6)
            vals = model(3000.0, probe)
            heat_row = {'bite_heat_per_width_w_m': 4e5}
            with mock.patch.object(bw, 'thermal_heat_inputs',
                                   return_value=(0.08, 'test', 4e5, 'test', None)):
                r = bt.calibrate_spray_coefficient(
                    raw, dict(kind=kind, positions_m=pos, values=vals, provenance='twin',
                              **extra), heat_row=heat_row)
            self.assertEqual(r['outcome'], 'FITTED', (kind, extra, r.get('reason')))
            self.assertLess(abs(r['fitted_spray_mean_htc_w_m2k'] / 3000.0 - 1), 0.03,
                            (kind, extra))
