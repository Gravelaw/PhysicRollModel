"""Multi-row spray header (SPEC23 package 9): ``width_model.spray_rows`` and the ``rows``
argument of ``roll_thermal``.

Bit-identical default (one row with the roles a single-row header implies reproduces the old
code path's floats), weighted combination of rows (splitting a row into two identical half-flow
rows changes nothing), a closed selective zone under a basic row, the energy ledger with a
coolant temperature per row, the oil-supply bound chosen by the header type and its precedence
rule, ``(row, index)`` references, and the loop acting only on zone-controlled rows. Fixture:
the short-roll case of ``tests.test_band_flatness_loop`` (0.6 m barrel, 8 nozzles at 75 mm,
coarse numerics)."""
import copy
import json
import re
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_local
from physicroll import band_report as brp
from physicroll import band_width as bw
from physicroll import limitations as lim
from physicroll import roll_thermal as rt
from physicroll import spray_rows as srw
from physicroll.band_plain import FLAGS, FORBIDDEN
from tests.test_band_flatness_loop import WEAK, _section, _short
from tests.test_band_lengthwise import TRIBOLOGY

BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a|\bnan\b')
ROLL = rt.RollThermalProperties(radius_m=0.135, barrel_length_m=0.6)
KW = {'axial_cell_m': 0.01, 'radial_cells': 8}
TWO = [{'role': 'basic', 'flow_share': 0.25}, {'role': 'selective', 'flow_share': 0.75}]


def _hdr(**kw):
    base = dict(nozzle_pitch_m=0.075, standoff_m=0.2, spray_angle_rad=0.8, offset_angle_rad=0.17,
                spray_mean_htc_w_m2k=3400.0)
    base.update(kw)
    return rt.SprayHeader(**base)


def _seg(levels, t=310.0, duration=30.0):
    return rt.ThermalSegment(duration_s=duration, bite_heat_per_width_w_m=4e5,
                             roll_heat_fraction_per_roll=0.1, strip_width_m=0.5,
                             coolant_temperature_k=t, nozzle_levels=list(levels))


def _case(rows=None, mode=None, ev_row=1, ev_nozzles=(3, 4), events=True):
    """Short-roll case with local coupling and an oil flow; one event closing two nozzles."""
    c = _short()
    c['tribology'] = dict(TRIBOLOGY)
    c['width_model']['flatness_control'] = None
    lc = {'provenance': 'unit test', 'inlet_roll_temperature_weight': 0.5,
          'oil_flow_per_nozzle_m3_s': 3e-9, 'oil_capture_fraction': 1.0,
          'strip_roll_temperature_coupling': 0.0}
    if mode is not None:
        lc['event_oil_supply'] = mode
    c['width_model']['local_coupling'] = lc
    if rows is not None:
        c['width_model']['spray_rows'] = {'provenance': 'fixture', 'rows': copy.deepcopy(rows)}
    if events:
        ev = {'start_s': 0.0, 'duration_s': 20.0, 'nozzle_indices': list(ev_nozzles),
              'level': 0.0, 'label': 'zone closed'}
        if rows is not None and ev_row is not None:
            ev['row'] = ev_row
        c['width_model']['events'] = [ev]
    return c


def _walk(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k in b:
                _walk(a[k], b[k], f'{path}.{k}', out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            _walk(x, y, f'{path}[{i}]', out)
    elif isinstance(a, float) or isinstance(b, float):
        if a != b:
            out.append(path)


class ThermalRows(unittest.TestCase):
    """``roll_thermal`` with ``rows``: the single-row path, the weighted sum, the ledger."""

    def test_one_row_is_the_single_row_header_bit_for_bit(self):
        for h in (_hdr(), _hdr(footprint_profile='parabolic', htc_flow_exponent=0.7),
                  _hdr(footprint_width_m=0.075)):
            lv = [1.0, 1.0, 0.6, 0.0, 1.0, 0.3, 1.0, 1.0]
            z = [(j + 0.5) * 0.01 for j in range(60)]
            self.assertEqual(rt.rows_weight_profile([(h, 1.0, None)], z, lv),
                             h.weight_profile(z, lv))
            self.assertEqual(rt.rows_flow_profile([(h, 1.0, None)], z, lv),
                             h.flow_profile(z, lv))
            a = rt.steady_state(ROLL, h, _seg(lv), **KW)
            b = rt.steady_state(ROLL, h, _seg(lv), rows=[(h, 1.0, None)], **KW)
            for k in ('radius_growth_m', 'surface_temperature_k', 'field', 'htc_w_m2k',
                      'spray_weight', 'heat_in_w', 'heat_out_w', 'thermal_crown_m'):
                self.assertEqual(a[k], b[k], k)
            segs = [_seg(lv, duration=10.0), _seg([1.0] * 8, duration=10.0)]
            ta = rt.simulate(ROLL, h, segs, initial=a, time_step_s=1.0, **KW)
            tb = rt.simulate(ROLL, h, segs, initial=a, time_step_s=1.0, rows=[(h, 1.0, None)],
                             **KW)
            for k in ('radius_growth_m', 'field', 'heat_in_j', 'heat_out_j', 'stored_j'):
                self.assertEqual(ta[k], tb[k], k)
            ra = rt.ControlledRun(ROLL, h, _seg(lv), initial=a, **KW)
            rb = rt.ControlledRun(ROLL, h, _seg(lv), initial=a, rows=[(h, 1.0, None)], **KW)
            for run in (ra, rb):
                run.advance([1.0] * 8, 5.0, 1.0)
                run.advance(lv, 5.0, 1.0)
            self.assertEqual(ra.result()['field'], rb.result()['field'])

    def test_two_identical_half_rows_equal_one_row(self):
        h = _hdr()
        lv = [1.0, 1.0, 1.0, 0.0, 0.5, 1.0, 1.0, 1.0]
        one = rt.steady_state(ROLL, h, _seg(lv), **KW)
        two = rt.steady_state(ROLL, h, _seg(lv + lv), rows=[(h, 0.5, None), (h, 0.5, None)],
                              **KW)
        for x, y in zip(one['radius_growth_m'], two['radius_growth_m']):
            self.assertLessEqual(abs(x - y), 1e-12 * max(abs(v) for v in one['radius_growth_m']))
        # splitting the basic row of a two-row header into two identical halves
        rows3 = [(h, 0.125, None), (h, 0.125, None), (h, 0.75, None)]
        a = rt.steady_state(ROLL, h, _seg([1.0] * 8 + lv),
                            rows=[(h, 0.25, None), (h, 0.75, None)], **KW)
        b = rt.steady_state(ROLL, h, _seg([1.0] * 16 + lv), rows=rows3, **KW)
        scale = max(abs(v) for v in a['radius_growth_m'])
        for x, y in zip(a['radius_growth_m'], b['radius_growth_m']):
            self.assertLessEqual(abs(x - y), 1e-12 * scale)
        z = a['z_m']
        for x, y in zip(rt.rows_flow_profile([(h, 0.25, None), (h, 0.75, None)], z,
                                             [1.0] * 8 + lv),
                        rt.rows_flow_profile(rows3, z, [1.0] * 16 + lv)):
            self.assertAlmostEqual(x, y, places=13)

    def test_closed_selective_zone_under_a_basic_row(self):
        # footprint width = pitch (top-hat): one nozzle's lane is cooled by that nozzle only
        h = _hdr(footprint_width_m=0.075)
        lv = [1.0] * 3 + [0.0] + [1.0] * 4
        z = [(j + 0.5) * 0.005 for j in range(120)]
        lane = [j for j, x in enumerate(z) if abs(x - h.nozzle_positions(0.6)[3]) < 0.03]
        single = h.weight_profile(z, lv)
        for b in (0.2, 0.25, 0.3):
            w = rt.rows_weight_profile([(h, b, None), (h, 1 - b, None)], z, [1.0] * 8 + lv)
            for j in lane:
                self.assertEqual(single[j], 0.0)
                self.assertEqual(w[j], b)                   # exactly the basic share
        self.assertEqual(rt.rows_weight_profile([(h, 0.25, None), (h, 0.75, None)], z,
                                                [1.0] * 8 + lv)[lane[0]], 0.25)

    def test_energy_ledger_with_two_coolant_temperatures(self):
        h = _hdr()
        lv = [1.0] * 8
        rows = [(h, 0.25, 360.0), (h, 0.75, None)]       # a basic row hotter than the roll
        st = rt.steady_state(ROLL, h, _seg([1.0] * 8 + lv), rows=rows, **KW)
        blk = st['rows']
        self.assertIn('ROW_COOLANT_TEMPERATURES_ENTERED', st['flags'])
        total = sum(r['heat_out_w'] for r in blk['rows']) + blk['background_heat_out_w']
        self.assertAlmostEqual(total / st['heat_out_w'], 1.0, places=9)
        self.assertLess(abs(st['relative_energy_residual']), 1e-6)
        self.assertLess(blk['rows'][0]['heat_out_w'], 0.0)   # the hot row heats the roll
        self.assertGreater(blk['rows'][1]['heat_out_w'], 0.0)
        cold = rt.steady_state(ROLL, h, _seg([1.0] * 8 + lv),
                               rows=[(h, 0.25, None), (h, 0.75, None)], **KW)
        self.assertGreater(st['thermal_crown_m'] + max(st['radius_growth_m']),
                           cold['thermal_crown_m'] + max(cold['radius_growth_m']))
        tr = rt.simulate(ROLL, h, [_seg([1.0] * 8 + [1.0, 0.0] * 4)], initial=st,
                         time_step_s=1.0, rows=rows, **KW)
        self.assertLess(abs(tr['relative_energy_residual']), 1e-9)
        self.assertEqual(tr['rows']['rows'][1]['first_flat_index'], 8)
        json.dumps(st, allow_nan=False)

    def test_refusals(self):
        h = _hdr()
        for rows, text in (([(h, 0.5, None)], 'sum to 1'),
                           ([(h, 0.2, None)] * 5, '1 to 4'),
                           ([(h, 0.0, None), (h, 1.0, None)], 'flow_share'),
                           ([(h, 1.0, 100.0)], 'coolant_temperature_k'),
                           ([(h, 1.0)], 'SprayHeader, flow_share')):
            with self.assertRaises(ValueError) as cm:
                rt.steady_state(ROLL, h, _seg([1.0] * 8 * len(rows)), rows=rows, **KW)
            self.assertIn(text, str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            rt.steady_state(ROLL, h, _seg([1.0] * 8), rows=[(h, 0.5, None), (h, 0.5, None)],
                            **KW)
        self.assertIn('one level per nozzle (16)', str(cm.exception))


class Inputs(unittest.TestCase):
    """``width_model.spray_rows`` validation and the (row, index) references."""

    def bad(self, text, rows=TWO, **wm):
        c = _case(rows, events=False)
        c['width_model'].update(wm)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn(text, str(cm.exception))

    def test_row_keys(self):
        w = 'width_model.spray_rows.rows'
        self.bad(f'{w}[0].role must be one of', [{'role': 'lube', 'flow_share': 1.0}])
        self.bad(f'{w}[0].flow_share must be in (0, 1]', [{'role': 'basic', 'flow_share': 0.0}])
        self.bad('flow shares must sum to 1', [{'role': 'basic', 'flow_share': 0.3},
                                               {'role': 'selective', 'flow_share': 0.6}])
        self.bad('cannot also stay on', [{'role': 'selective', 'flow_share': 1.0,
                                          'stays_on_when_zone_closes': True}])
        self.bad(f'{w}[0].coolant_temperature_k must be in [200, 600]',
                 [{'role': 'hot_edge', 'flow_share': 1.0, 'coolant_temperature_k': 700.0}])
        self.bad(f'{w}[1].nozzle_levels needs one level per nozzle of the row (8)',
                 [TWO[0], dict(TWO[1], nozzle_levels=[1.0] * 7)])
        self.bad(f'{w}[1].blocked_nozzle_indices: nozzle index 8 out of range (row 1 has 8',
                 [TWO[0], dict(TWO[1], blocked_nozzle_indices=[8])])
        self.bad('1 to 4 rows', [{'role': 'basic', 'flow_share': 0.2}] * 5)
        # SPEC29 package 9 made `side` a key of a row (recorded, not modelled); the arc a row
        # sprays stays unknown
        self.bad('unknown keys', [dict(TWO[0], arc_rad=0.5), TWO[1]])
        self.bad(f'{w}[0].side must be "entry", "exit" or null', [dict(TWO[0], side='top'),
                                                                   TWO[1]])
        self.bad('refer to the single-row header', blocked_nozzle_indices=[2])
        c = _case(TWO, events=False)
        v = bd.validate_case(c)['width_model']['spray_rows']
        self.assertEqual([(r['zone_controlled'], r['stays_on_when_zone_closes'])
                          for r in v['rows']], [(False, True), (True, False)])
        self.assertIs(v['event_oil_supply_entered'], False)
        self.assertEqual(bw.validate_width_model(bd.validate_case(c)['width_model'],
                                                 bd.validate_case(c)['pass'])['spray_rows'], v)
        self.assertIsNone(bd.validate_case(_case(None, events=False))['width_model']
                          ['spray_rows'])

    def test_row_index_references(self):
        ev = {'start_s': 0.0, 'duration_s': 5.0, 'nozzle_indices': [8], 'level': 0.0, 'row': 1}
        self.bad('width_model.events[0]: nozzle index 8 out of range (row 1 has 8 nozzles)',
                 events=[ev])
        self.bad('width_model.events[0].row is needed: the header has 2 rows',
                 events=[dict(ev, nozzle_indices=[2], row=None)])
        self.bad('width_model.events[0].row must be a row index in [0, 1]',
                 events=[dict(ev, nozzle_indices=[2], row=2)])
        zt = {'nozzle_indices': [3], 'row': 0, 'provenance': 'x'}
        self.bad('row 0 is not zone-controlled', zone_step_test=zt)
        self.bad('width_model.zone_step_test: nozzle index 9 out of range (row 1 has 8',
                 zone_step_test=dict(zt, row=1, nozzle_indices=[9]))
        fc = dict(_short()['width_model']['flatness_control'],
                  control_zone_nozzles=[[[1, 0], [1, 1]], [[0, 2]]])
        self.bad('nozzle 2 of row 0 is on a row the zone valves do not switch',
                 flatness_control=fc)
        # without spray_rows a row key is refused; with one row the plain index keeps working
        c = _case(None, events=False)
        c['width_model']['events'] = [dict(ev, nozzle_indices=[2], row=0)]
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('row needs width_model.spray_rows', str(cm.exception))
        one = _case([{'role': 'selective', 'flow_share': 1.0}], ev_row=None)
        self.assertNotIn('row', bd.validate_case(one)['width_model']['events'][0])


class Engine(unittest.TestCase):
    """The width section with rows (one diagnose per header)."""

    @classmethod
    def setUpClass(cls):
        cls.single = bd.diagnose(_case(None))
        cls.one = bd.diagnose(_case([{'role': 'selective', 'flow_share': 1.0}], ev_row=None))
        cls.two = bd.diagnose(_case(TWO))

    def test_one_row_with_single_row_roles_equals_the_single_row_header(self):
        diffs = []
        for key in ('thermal_steady', 'thermal_events', 'local_state', 'local_sources',
                    'shape', 'roll_surface_cycle', 'gauge_trend'):
            _walk(self.single['width'][key], self.one['width'][key], key, diffs)
        self.assertEqual(diffs, [])
        self.assertTrue(self.single['width']['thermal_steady']['rows']['not_supplied'])
        rows = self.one['width']['thermal_steady']['rows']
        self.assertEqual(rows['oil_supply_bound']['chosen_by'], None)
        ev = self.one['width']['thermal_events']['events'][0]
        self.assertEqual((ev['row'], ev['row_nozzle_indices'], ev['nozzle_indices']),
                         (0, [3, 4], [3, 4]))
        self.assertIn('SPRAY_ROWS_MODELLED', self.one['flags'])
        self.assertNotIn('SPRAY_ROWS_MODELLED', self.single['flags'])

    def test_header_chooses_the_supply_of_its_rows(self):
        # coordinator's decision (overrules the brief's 'held'): the entered rows say which
        # keep supplying; the held supply is reported beside it as the carry-over bound
        ls = self.two['width']['thermal_events']['events'][0]['local_sources']
        ob = ls['oil_supply_bound']
        self.assertEqual((ob['chosen'], ob['chosen_by']), ('follows_valves', 'header'))
        self.assertIn('the entered rows say which keep supplying', ob['basis'])
        self.assertEqual(ls['oil_supply_basis'], srw.CARRY_OVER_BASIS)   # main keys: held
        self.assertIn('with_supply_following_valves', ls)          # the chosen block, same key
        self.assertEqual(ob['bounds'], 'DIFFER')
        self.assertAlmostEqual(ob['supply_to_need_ratio_at_worst_lane'] / 0.029193284832147556,
                               1.0, places=6)
        self.assertIn('OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON', self.two['flags'])
        self.assertNotIn('LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND', self.two['flags'])
        ts = self.two['width']['thermal_steady']['rows']
        self.assertEqual(ts['oil_supply_bound']['rows_that_stay_on'], [0])
        self.assertEqual([r['role'] for r in ts['rows']], ['basic', 'selective'])
        # single-row header: both bounds as before, no choice
        ls1 = self.single['width']['thermal_events']['events'][0]['local_sources']
        self.assertNotIn('oil_supply_bound', ls1)
        self.assertNotIn('OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON', self.single['flags'])

    def test_pinned_event_numbers(self):
        # one event closing the zone of nozzles 3 and 4 (row 1 on the two-row header), 20 s
        nb1 = self.single['width']['thermal_events']['events'][0]['local_sources'][
            'net_bounds_i_units']['at_20_s']
        nb2 = self.two['width']['thermal_events']['events'][0]['local_sources'][
            'net_bounds_i_units']['at_20_s']
        for got, want in ((nb1['held_i_units'], 37.85909074600986),
                          (nb1['following_valves_i_units'], 33.20770085507697),
                          (nb2['held_i_units'], 23.24824707426756),
                          (nb2['following_valves_i_units'], 19.764584985425955)):
            self.assertAlmostEqual(got / want, 1.0, places=6)
        p1 = self.single['width']['thermal_events']['events'][0]['peak_deviation_m']
        p2 = self.two['width']['thermal_events']['events'][0]['peak_deviation_m']
        self.assertAlmostEqual(p1 / 2.7871709188102013e-06, 1.0, places=6)
        self.assertAlmostEqual(p2 / 1.747287676382077e-06, 1.0, places=6)

    def test_entered_value_keeps_precedence(self):
        # the header would take the supply following the valves; the entry says held
        r = bd.diagnose(_case(TWO, mode='held'))
        ob = r['width']['thermal_events']['events'][0]['local_sources']['oil_supply_bound']
        self.assertEqual((ob['chosen'], ob['chosen_by']), ('held', 'entered'))
        self.assertNotIn('OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON', r['flags'])
        self.assertTrue(r['inputs']['width_model']['spray_rows']['event_oil_supply_entered'])

    def test_no_choice_without_a_row_that_stays_on_or_when_it_is_switched(self):
        sel = [{'role': 'selective', 'flow_share': 0.25}, TWO[1]]
        r = bd.diagnose(_case(sel))
        ob = r['width']['thermal_steady']['rows']['oil_supply_bound']
        self.assertIsNone(ob['chosen_by'])
        self.assertIn('no row stays on', ob['basis'])
        # the event closes nozzles of the basic row itself: the choice does not hold for it
        r = bd.diagnose(_case(TWO, ev_row=0))
        ob = r['width']['thermal_events']['events'][0]['local_sources']['oil_supply_bound']
        self.assertIsNone(ob['chosen'])
        self.assertIn('switches a nozzle of a row that stays on', ob['basis'])
        # a basic row that leaves strip lanes dry does not cover the strip width
        gap = [dict(TWO[0], footprint_width_m=0.04, blocked_nozzle_indices=[3]), TWO[1]]
        r = bd.diagnose(_case(gap))
        ob = r['width']['thermal_steady']['rows']['oil_supply_bound']
        self.assertIsNone(ob['chosen_by'])
        self.assertIn('do not cover the strip width', ob['basis'])
        self.assertIn('starves its lane', ob['basis'])

    def test_supply_following_the_valves_keeps_the_rows_that_stay_on(self):
        seen = {}
        real = band_local.local_state_section

        def spy(*a, **k):
            out = real(*a, **k)
            seen.update(k.get('context') or {})
            return out
        with mock.patch.object(band_local, 'local_state_section', spy):
            bd.diagnose(_case(TWO, events=False))
        sup_of, p = seen['supply_of'], seen['params']
        start = [1.0] * 16
        # nothing changed gives exactly the starting supply and exactly zero change
        q0 = sup_of(start)['q_per_length_m2_s']
        self.assertEqual(q0, p['supply']['q_per_length_m2_s'])
        ch = band_local.change_between(seen['z'], seen['d0'], seen['d0'], p,
                                       band_local.supply_params(p, sup_of, start,
                                                                'follows_valves'))
        self.assertEqual({x for x in ch['friction_change']}, {0.0})
        # the selective row closed everywhere: the basic row still supplies its share
        closed = sup_of([1.0] * 8 + [0.0] * 8)['q_per_length_m2_s']
        for a, b in zip(closed, q0):
            self.assertAlmostEqual(a / b, 0.25, places=12)

    def test_results_json_and_render(self):
        for r in (self.one, self.two):
            json.dumps(r, allow_nan=False)
            html = brp.render_band_report(r)
            self.assertIn('Spray rows of the header', html)
        self.assertNotIn('Spray rows of the header', brp.render_band_report(self.single))
        lay = bw.spray_layout(bd.validate_case(_case(TWO)))
        self.assertEqual([r['role'] for r in lay['rows']], ['basic', 'selective'])
        self.assertEqual(len(lay['nozzle_positions_m']), 16)
        self.assertNotIn('rows', bw.spray_layout(bd.validate_case(_case(None))))


class OilSupplyByHeaderType(unittest.TestCase):
    """Two-row headers where the row that stays on suffices (the bounds coincide) and where it
    does not (they differ, here even in sign); the step test and the loop name their bound."""

    @staticmethod
    def _run(oil, rows=TWO, **extra):
        c = _case(rows)
        c['width_model']['local_coupling']['oil_flow_per_nozzle_m3_s'] = oil
        c['width_model'].update(extra)
        return bd.diagnose(c)

    def test_row_that_stays_on_suffices_bounds_coincide(self):
        ls = self._run(2e-7)['width']['thermal_events']['events'][0]['local_sources']
        ob = ls['oil_supply_bound']
        self.assertEqual((ob['chosen'], ob['bounds']), ('follows_valves', 'COINCIDE'))
        self.assertAlmostEqual(ob['supply_to_need_ratio_at_worst_lane'] / 1.946218988809837,
                               1.0, places=6)
        for key in ('at_20_s', 'at_peak'):
            nb = ls['net_bounds_i_units'][key]
            self.assertAlmostEqual(nb['held_i_units'], nb['following_valves_i_units'],
                                   places=9)

    def test_row_that_stays_on_does_not_suffice_bounds_differ(self):
        r = self._run(3e-8)
        ls = r['width']['thermal_events']['events'][0]['local_sources']
        ob = ls['oil_supply_bound']
        self.assertEqual((ob['chosen'], ob['bounds']), ('follows_valves', 'DIFFER'))
        self.assertAlmostEqual(ob['supply_to_need_ratio_at_worst_lane'] / 0.29193284832147554,
                               1.0, places=6)
        nb = ls['net_bounds_i_units']['at_20_s']
        self.assertAlmostEqual(nb['held_i_units'] / 21.404028054255853, 1.0, places=6)
        self.assertAlmostEqual(nb['following_valves_i_units'] / -9.294907211557955, 1.0,
                               places=6)
        self.assertTrue(ls['sign_depends_on_oil_supply_bound'])
        # the header decided it: no open-sign flag, the rows flag instead
        self.assertNotIn('LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND', r['flags'])
        self.assertIn('OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON', r['flags'])
        html = brp.render_band_report(r)
        self.assertIn('the value with the oil following the valves is taken', html)
        self.assertIn('so the two values differ', html)

    def test_step_test_and_loop_name_their_bound(self):
        for rows, mode, by in ((None, 'held', None), (TWO, 'follows_valves', 'header')):
            fc = dict(_short()['width_model']['flatness_control'], include_local_sources=True)
            zt = {'nozzle_indices': [3], 'hold_s': 20.0, 'fit_windows_s': [20],
                  'provenance': 'x', **({'row': 1} if rows else {})}
            c = _case(rows, events=False)
            c['width_model'].update(flatness_control=fc, zone_step_test=zt)
            r = bd.diagnose(c)
            for k in ('flatness_control', 'zone_step_test'):
                os_ = r['width'][k]['oil_supply']
                self.assertEqual(os_['event_oil_supply'], mode, (rows, k))
                self.assertEqual(os_.get('chosen_by'), by, (rows, k))
                if by:
                    self.assertIn('chosen by the header', os_['basis'])


class CoverageCheckWithRows(unittest.TestCase):
    """The single-row coverage check (``screens.spray_coverage``) is not assessed for a header
    of rows: it would count a header the case no longer describes; no evidence reads it."""

    def test_not_assessed_and_no_evidence_moves(self):
        cool = {'barrel_length_m': 0.6, 'nozzle_pitch_m': 0.075, 'standoff_m': 0.2,
                'spray_angle_rad': 0.8, 'offset_angle_rad': 0.17, 'blocked_nozzle_indices': [3],
                'roll_expansion_coefficient_per_k': 1.17e-05,
                'assumed_excess_temperature_k': 10.0}
        runs = {}
        for name, co in (('with', cool), ('without', None)):
            c = _case(TWO)
            c['observation']['band_positions_across_width_m'] = [0.3]
            if co is not None:
                c['coolant'] = dict(co)
            runs[name] = bd.diagnose(c)
        scr = runs['with']['screens']
        self.assertEqual(scr['spray_coverage']['status'], 'NOT_ASSESSED_HEADER_OF_ROWS')
        self.assertIn('header of several rows', scr['spray_coverage']['reason'])
        for k in ('thermal', 'band_position_match', 'coverage_profile', 'band_risk_stripes'):
            self.assertIsNone(scr[k])
        key = [(h['id'], h['score'], h['standing'], h['rank'])
               for h in runs['with']['hypotheses']]
        self.assertEqual(key, [(h['id'], h['score'], h['standing'], h['rank'])
                               for h in runs['without']['hypotheses']])
        html = brp.render_band_report(runs['with'])
        self.assertIn('Not assessed: the coverage check counts the fans of one row', html)
        json.dumps(runs['with'], allow_nan=False)


class LoopAndStepTest(unittest.TestCase):
    """The flatness loop and the zone step test act only on zone-controlled rows."""

    def test_loop_switches_only_zone_controlled_rows(self):
        c = _short()
        c['width_model']['spray_rows'] = {'provenance': 'fixture', 'rows': [
            TWO[0], dict(TWO[1], nozzle_levels=WEAK)]}
        seen = []
        real = rt.ControlledRun.advance

        def spy(self_, levels, *a, **k):
            seen.append(list(levels))
            return real(self_, levels, *a, **k)
        with mock.patch.object(rt.ControlledRun, 'advance', spy):
            out, (case, w, th, *_rest) = _section(c)
        self.assertNotIn(out['status'], ('FAILED', 'NOT_ASSESSABLE'))
        flat = {i for z in out['set_up']['control_zones'] for i in z['nozzle_indices']}
        self.assertEqual(flat, set(range(8, 16)))
        self.assertTrue(seen)
        self.assertTrue(all(lv[:8] == [1.0] * 8 for lv in seen))
        self.assertTrue(any(lv[8:] != WEAK for lv in seen))
        self.assertIn('row_references', out['predicted_events'][0])

    def test_blocked_zone_has_no_authority_although_a_basic_row_sprays(self):
        c = _short()
        c['width_model']['spray_rows'] = {'provenance': 'fixture', 'rows': [
            TWO[0], dict(TWO[1], blocked_nozzle_indices=[2, 3])]}
        out, _ = _section(c)
        na = out['control_zones_without_authority']
        self.assertEqual([(x['control_zone'], x['reason'], x['rows_still_spraying'])
                          for x in na], [(1, 'blocked', [0])])
        self.assertIn('row 1: 3, 4', out['control_zones_without_authority_note'])
        # every zone-controlled nozzle blocked: no authority at all, said in plain words
        c['width_model']['spray_rows']['rows'][1]['blocked_nozzle_indices'] = list(range(8))
        out, _ = _section(c)
        self.assertEqual(out['status'], 'NOT_ASSESSABLE')
        self.assertIn('rows that are not zone-controlled still spray', out['reason'])
        c['width_model']['spray_rows']['rows'] = [dict(TWO[0], flow_share=1.0)]
        self.assertIn('no spray row is zone-controlled', _section(c)[0]['reason'])

    def test_step_test_on_a_row(self):
        c = _short()
        c['width_model']['flatness_control'] = None
        c['width_model']['spray_rows'] = {'provenance': 'fixture', 'rows': copy.deepcopy(TWO)}
        c['width_model']['zone_step_test'] = {'nozzle_indices': [3], 'row': 1, 'hold_s': 20.0,
                                              'fit_windows_s': [20], 'provenance': 'x'}
        zt = bd.diagnose(c)['width']['zone_step_test']
        self.assertEqual((zt['nozzle_indices'], zt['row'], zt['row_nozzle_indices']),
                         ([11], 1, [3]))
        self.assertGreater(zt['series']['roll_growth_only']['fits'][0]['time_constant_s'], 0)


class FlagsAndReport(unittest.TestCase):

    def test_flags_plain_and_registered(self):
        for f in srw.TOP_FLAGS:
            self.assertIn(f, FLAGS)
            self.assertIn(f, lim.FLAG_REGISTER)
            text = ' '.join(FLAGS[f]).lower()
            for word in FORBIDDEN:
                self.assertNotIn(word, text)
        self.assertEqual(lim.FLAG_REGISTER['SPRAY_ROWS_MODELLED'], lim.INFORMATIONAL)

    def test_every_status_renders_plainly(self):
        self.assertEqual(brp._spray_rows_block({'rows': {'status': 'NOT_SUPPLIED',
                                                         'not_supplied': True}}), '')
        self.assertIn('Spray rows failed', brp._spray_rows_block(
            {'rows': {'status': 'FAILED', 'error': 'x', 'not_supplied': False}}))
        row = {'index': 0, 'role': 'hot_edge', 'flow_share': 0.1, 'zone_controlled': True,
               'stays_on_when_zone_closes': False, 'coolant_temperature_k': None,
               'coolant_temperature_entered': True, 'nozzle_count': 4, 'nozzle_pitch_m': 0.026,
               'mean_weight_over_strip': None, 'healthy_mean_weight_over_strip': 1.0,
               'heat_out_w': None}
        for by in ('header', 'entered', None):
            blk = {'status': 'COMPUTED', 'not_supplied': False, 'rows': [row],
                   'header_mean_weight_over_strip': None,
                   'oil_supply_bound': {'chosen_by': by, 'basis': 'why'}}
            html = brp._spray_rows_block({'rows': blk})
            self.assertIsNone(BAD_TOKENS.search(html), by)
            self.assertIn('hot edge', html)
        for ob in (None, {'chosen_by': 'header', 'chosen': 'follows_valves', 'bounds': 'COINCIDE',
                          'supply_to_need_ratio_at_worst_lane': 1.5},
                   {'chosen_by': 'entered', 'chosen': 'follows_valves'},
                   {'chosen_by': None, 'chosen': None}):
            words = brp._oil_bound_words({'oil_supply_bound': ob} if ob else {})
            self.assertIsNone(BAD_TOKENS.search(words))


if __name__ == '__main__':
    unittest.main()
