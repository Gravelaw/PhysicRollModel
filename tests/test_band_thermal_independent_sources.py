"""Review of Phase 3a, finding A1: the heat-share sensitivity table with sources that do not
scale with the bite heat (surface heaters, end exchange at its own temperature, spray rows at
their own coolant temperature), and finding A2: the spray calibration after a stop with rows.

Every row of the table is compared with a direct solve at that share (steady stripe, crown,
flatness state; one event's peak, states and threshold times). Fixture: the short-roll case of
``tests.test_band_flatness_loop`` (0.6 m barrel, 8 nozzles, a weak nozzle at index 3) with one
event closing nozzle 5 for 20 s; coarse numerics."""
import copy
import json
import re
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_report as brp
from physicroll import band_thermal as bt
from physicroll import band_width as bw
from tests.test_band_flatness_loop import WEAK, _short

TC = 318.15
HEATER = {'provenance': 'test', 'heaters': [{'start_m': 0.2, 'end_m': 0.3, 'power_w': 20000.0}]}
END = {'provenance': 'test', 'end_htc_w_m2k': [3000.0, 3000.0], 'end_temperature_k': 360.0}
ROWS = {'provenance': 'test', 'rows': [
    {'role': 'basic', 'flow_share': 0.25, 'coolant_temperature_k': 300.0},
    {'role': 'selective', 'flow_share': 0.75, 'nozzle_levels': list(WEAK)}]}
BAD = re.compile(r'\bNone\b|\bnull\b|n/a|\bnan\b')


def _raw(roll_ends=None, rows=None, fraction=0.08):
    c = _short(None if rows else WEAK)
    w = c['width_model']
    w['flatness_control'] = None
    w['roll_heat_fraction_per_roll'] = fraction
    if roll_ends is not None:
        w['roll_ends'] = copy.deepcopy(roll_ends)
    ev = {'start_s': 0.0, 'duration_s': 20.0, 'nozzle_indices': [5], 'level': 0.0,
          'label': 'zone closed'}
    if rows is not None:
        w['spray_rows'] = copy.deepcopy(rows)
        ev['row'] = 1
    w['events'] = [ev]
    return c


def _block(raw):
    case = bd.validate_case(raw)
    w = case['width_model']
    sp = bw.shape_params(case, None, w, None, supplied=w['shape_inputs'])
    th = bw._Thermal(case, w, w['bite_heat_per_width_w_m'], w['roll_heat_fraction_per_roll'])
    steady, _, actual, _ = bw._steady_section(th, sp)
    ev = bw._events_section(th, sp, actual, w['events'],
                            scales=bt.event_scales(case, th.fraction, th))
    ts = bt.thermal_sensitivity(case, w, th, sp, steady, actual, ev, bw)
    return case, w, th, sp, steady, ev, ts


def _direct(th, sp, w, fraction):
    """A direct run at another roll heat fraction: steady stripe, crown, state; events."""
    t2 = copy.copy(th)
    t2.fraction = fraction
    t2.__dict__.pop('_zero_bite_cache', None)
    out, _, actual, dev = bw._steady_section(t2, sp)
    z = out['z_m']
    big = max(out['stripes'], key=lambda s: abs(s['peak_deviation_m'])) if out['stripes'] \
        else None
    state = None
    if big is not None:
        lv = bw.shape_levels(z, dev, sp)
        state = bw.stripe_states(lv, big['peak_position_m'])['with_feedback']['state']
    ev = bw._events_section(t2, sp, actual, w['events'])
    return {'peak': None if big is None else abs(big['peak_deviation_m']), 'state': state,
            'crown': out['thermal_crown_m'], 'event': ev['events'][0]}


class TableAgainstDirectSolves(unittest.TestCase):
    """Each row equals a direct solve at its share: stripe, crown, state, one event."""

    def check(self, ends, rows, steady_rel=1e-9):
        case, w, th, sp, steady, ev, ts = _block(_raw(ends, rows))
        self.assertEqual(ts['status'], 'EVALUATED')
        self.assertTrue(ts['independent_sources'])
        self.assertLess(ts['linearity_check_max_relative_difference'], bt.LINEARITY_TOLERANCE)
        json.dumps(ts, allow_nan=False)
        case_htc = ts['rows'][0]['spray_htc_w_m2k']      # the rows with less cooling (SPEC29 A12
        for row in [x for x in ts['rows'] if x['spray_htc_w_m2k'] == case_htc]:   # fix 5) differ
            d = _direct(th, sp, w, row['roll_heat_fraction_per_roll'])
            if d['peak'] is None:
                self.assertEqual(row['status'], 'NO_STEADY_STRIPE_ABOVE_THRESHOLD')
            else:
                self.assertLess(abs(row['stripe_peak_m'] - d['peak']), steady_rel * d['peak'])
                self.assertEqual(row['state_in_mill'], d['state'])
            self.assertLess(abs(row['thermal_crown_m'] - d['crown']),
                            steady_rel * abs(d['crown']) + 1e-15)
            e, de = row['events'][0], d['event']
            self.assertLess(abs(e['peak_deviation_m'] - de['peak_deviation_m']),
                            1e-9 * abs(de['peak_deviation_m']))
            self.assertEqual((e['in_mill'], e['after_release']),
                             (de['peak_state_with_feedback'],
                              de['peak_state_after_tension_release']))
            for k in ('time_above_manifest_threshold_s', 'time_above_released_threshold_s',
                      'visible_time_s', 'band_life_s'):
                if de[k] is None:
                    self.assertIsNone(e[k], k)
                else:
                    self.assertAlmostEqual(e[k], de[k], delta=1e-6 * max(1.0, abs(de[k])),
                                           msg=k)
        return ts

    def test_reviewer_fixture_heater(self):
        ts = self.check(HEATER, None)
        low = next(r for r in ts['rows'] if r['strip_heat_share'] == 0.11)
        # the reviewer: the scaled table gave 58.17 um, the direct solve 19.44 um
        self.assertAlmostEqual(low['stripe_peak_m'] * 1e6, 19.44, places=2)
        self.assertAlmostEqual(ts['rows'][0]['stripe_peak_m'] * 1e6, 10.46, places=2)
        self.assertGreater(58.17e-6, 2.5 * low['stripe_peak_m'])
        # the surface heater refuses the per-revolution surface cycle by name (its layer
        # would put the heater's flux into the roll gap arc)
        case = bd.validate_case(_raw(HEATER, None))
        w = dict(case['width_model'], circumferential_layout={})
        th = bw._Thermal(case, w, 4e5, 0.08)
        out = bw.roll_surface_cycle_section(case, w, th, {}, object(), None)
        self.assertEqual(out['status'], 'NOT_ASSESSABLE')
        self.assertIn('heaters entered', out['reason'])

    def test_end_exchange_at_its_own_temperature(self):
        self.check(END, None)

    def test_rows_at_their_own_coolant_temperature(self):
        self.check(None, ROWS)

    def test_all_three_and_a_full_diagnose(self):
        ts = self.check(dict(HEATER, **{k: END[k] for k in ('end_htc_w_m2k',
                                                              'end_temperature_k')}), ROWS)
        self.assertEqual(len(ts['independent_sources']), 3)
        # one share through the whole diagnosis (the case file a user would run)
        raw = _raw(dict(HEATER, end_htc_w_m2k=END['end_htc_w_m2k'],
                        end_temperature_k=END['end_temperature_k']), ROWS)
        r = bd.diagnose(raw)
        tsd = r['width']['thermal_sensitivity']
        low = next(x for x in tsd['rows'] if x['strip_heat_share'] == 0.11)
        raw2 = copy.deepcopy(raw)
        raw2['width_model']['roll_heat_fraction_per_roll'] = low['roll_heat_fraction_per_roll']
        r2 = bd.diagnose(raw2)
        st2 = r2['width']['thermal_steady']
        peak2 = max(abs(s['peak_deviation_m']) for s in st2['stripes'])
        self.assertLess(abs(low['stripe_peak_m'] - peak2), 1e-9 * peak2)
        e2 = r2['width']['thermal_events']['events'][0]
        self.assertLess(abs(low['events'][0]['peak_deviation_m'] - e2['peak_deviation_m']),
                        1e-9 * abs(e2['peak_deviation_m']))
        self.assertNotIn('scaled', r['width']['thermal_events']['events'][0])
        html = brp.render_band_report(r)
        self.assertIn('sources that do not scale with the bite heat', html)
