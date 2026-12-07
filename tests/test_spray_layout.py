"""Mixed nozzle spacing in the engine (SPEC29 package 9): a header or row entered by nozzle
positions or by blocks of (count, spacing).

The equal header through both paths; the owner's example (40 nozzles, 18 at 26 mm and 22 at
35 mm) in both orders of blocks; a row over part of the width; a block with a wider footprint;
flow factors; the side echoed; the spacing evidence against the real nozzle positions; the
validation messages; every committed scenario's header through the layout path with its equal
positions entered explicitly. No ``diagnose`` run (the committed results are checked by
regeneration, ``verify_additive.py``)."""
import copy
import json
import math
import pathlib
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_signatures as bs
from physicroll import band_width as bw
from physicroll import limitations as lim
from physicroll import roll_thermal as rt
from physicroll import spray_rows as srw

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCENARIOS = ('battery_foil', 'lengthwise_bands', 'mill_data', 'realistic_header', 'setup_check',
             'along_coil', 'recipe', 'setup_check_forces', 'template')
OWNER = [{'count': 18, 'spacing_m': 0.026}, {'count': 22, 'spacing_m': 0.035}]
OWNER_SYMMETRIC = [{'count': 9, 'spacing_m': 0.026}, {'count': 22, 'spacing_m': 0.035},
                   {'count': 9, 'spacing_m': 0.026}]
GEO = {'standoff_m': 0.13, 'offset_angle_rad': math.radians(15)}
DZ = 0.0005


def _layout(blocks=None, positions=None, barrel=1.5, **kw):
    d = dict(kw)
    if blocks is not None:
        d['blocks'] = copy.deepcopy(blocks)
    if positions is not None:
        d['nozzle_positions_m'] = list(positions)
    return srw.validate_layout('h', d, barrel, GEO)[1]


def _header(layout=None, pitch=0.052, width=0.0676, profile='tophat', n=1.0):
    return rt.SprayHeader(nozzle_pitch_m=pitch if layout is None else layout['mean_spacing_m'],
                          standoff_m=0.13, spray_angle_rad=math.radians(30),
                          offset_angle_rad=math.radians(15), spray_mean_htc_w_m2k=3400.0,
                          footprint_width_m=width, footprint_profile=profile,
                          htc_flow_exponent=n, layout=srw.layout_object(layout))


def _cells(barrel=1.5):
    return [(j + 0.5) * DZ for j in range(int(round(barrel / DZ)))]


def _mean(z, w, lo, hi):
    vals = [v for x, v in zip(z, w) if lo <= x <= hi]
    return math.fsum(vals) / len(vals)


def _scenario(name, header_levels=True):
    c = json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json').read_text())
    if not header_levels and c.get('width_model'):     # levels of the equal header's nozzles
        c['width_model'].pop('nozzle_levels', None)
        c['width_model']['blocked_nozzle_indices'] = []
        c['width_model']['events'] = []
        c['width_model'].pop('zone_step_test', None)
        c['width_model'].pop('flatness_control', None)
    return c


class EqualHeaderBothPaths(unittest.TestCase):
    def test_equal_header_as_one_block_and_as_positions(self):
        # cells of 2**-10 m: their outer edge is the barrel exactly, so the equal-spacing code
        # places its nozzles on 1.5 m itself (on cells of 0.5 mm the outer edge carries float
        # noise and both paths differ from the exact profile by about 2e-13 in sliver cells)
        z = [(j + 0.5) * 2 ** -10 for j in range(1536)]
        old = _header()
        base_pos = old.nozzle_positions(1.5)
        for lay in (_layout([{'count': len(base_pos), 'spacing_m': 0.052}]),
                    _layout(positions=base_pos)):
            new = _header(lay)
            self.assertEqual(len(new.nozzle_positions(1.5)), len(base_pos))
            for a, b in zip(new.nozzle_positions(1.5), base_pos):
                self.assertAlmostEqual(a, b, delta=1e-15)
            for prof in ('tophat', 'parabolic'):
                for n in (1.0, 0.7):
                    w0 = _header(profile=prof, n=n).weight_profile(z, None)
                    w1 = _header(lay, profile=prof, n=n).weight_profile(z, None)
                    rel = max(abs(a - b) / max(abs(a), 1e-300) for a, b in zip(w0, w1) if a)
                    self.assertLess(rel, 1e-15, (prof, n))
                    self.assertEqual([a == 0 for a in w0], [b == 0 for b in w1])
            lv = [1.0] * len(base_pos)
            lv[7], lv[12] = 0.0, 0.4
            f0 = old.flow_profile(z, lv)
            f1 = new.flow_profile(z, lv)
            self.assertLess(max(abs(a - b) / a for a, b in zip(f0, f1) if a), 1e-15)

    def test_no_layout_runs_the_equal_code(self):
        h = _header()
        self.assertIsNone(h.layout)
        self.assertEqual(h.nozzle_footprint_widths_m(3), [h.effective_footprint_width_m] * 3)
        self.assertEqual(h.local_spacings_m(3), [0.052] * 3)


class OwnersExample(unittest.TestCase):
    """40 nozzles, 18 at about 26 mm and 22 at about 35 mm, on a 1.5 m barrel."""

    def test_counts_positions_and_the_join(self):
        lay = _layout(OWNER)
        self.assertEqual(lay['nozzle_count'], 40)
        self.assertAlmostEqual(lay['covered_length_m'], 1.238, delta=1e-12)   # [computed, SH §7]
        self.assertAlmostEqual(lay['mean_spacing_m'], 0.03095, delta=1e-12)
        x = lay['positions_m']
        # centred as an equal header: the first and the last nozzle equally far from the ends
        self.assertAlmostEqual(x[0] + x[-1], 1.5, delta=1e-12)
        self.assertAlmostEqual(x[-1] - x[0], 17 * 0.026 + 0.0305 + 21 * 0.035, delta=1e-12)
        self.assertAlmostEqual(x[17] - x[16], 0.026, delta=1e-12)
        self.assertAlmostEqual(x[18] - x[17], (0.026 + 0.035) / 2, delta=1e-12)  # the join
        self.assertAlmostEqual(x[19] - x[18], 0.035, delta=1e-12)
        self.assertEqual(lay['words'], '18 at 26 mm, 22 at 35 mm')
        self.assertAlmostEqual(lay['smallest_spacing_m'], 0.026, delta=1e-12)
        sym = _layout(OWNER_SYMMETRIC)
        self.assertEqual(sym['nozzle_count'], 40)
        self.assertAlmostEqual(sym['covered_length_m'], 1.238, delta=1e-12)
        self.assertAlmostEqual(sym['positions_m'][0] + sym['positions_m'][-1], 1.5, delta=1e-12)

    def test_weight_ratio_and_mean_weight(self):
        z = _cells()
        for blocks in (OWNER, OWNER_SYMMETRIC):
            lay = _layout(blocks)
            h = _header(lay, width=0.0676)
            w = h.weight_profile(z, None)
            # the integral over the barrel is the covered length (every footprint on the barrel)
            self.assertAlmostEqual(math.fsum(w) * DZ / lay['covered_length_m'], 1.0, delta=1e-9)
            fine = [b for b in lay['blocks'] if b['spacing_m'] == 0.026][0]
            coarse = [b for b in lay['blocks'] if b['spacing_m'] == 0.035][0]
            m26 = _mean(z, w, fine['first_position_m'] + 0.04, fine['last_position_m'] - 0.04)
            m35 = _mean(z, w, coarse['first_position_m'] + 0.05, coarse['last_position_m'] - 0.05)
            self.assertAlmostEqual(m26 / m35, 35 / 26, delta=0.01)          # [SH §7] 1.35
            self.assertAlmostEqual(m26, 1.238 / 40 / 0.026, delta=0.01)

    def test_through_the_width_model(self):
        c = _scenario('battery_foil', header_levels=False)
        h = c['width_model']['spray_header']
        del h['nozzle_pitch_m']
        h['blocks'] = copy.deepcopy(OWNER)
        h['side'] = 'entry'
        v = bw.validate_width_model(c['width_model'], c['pass'])
        vh = v['spray_header']
        self.assertAlmostEqual(vh['nozzle_pitch_m'], 0.03095, delta=1e-12)
        self.assertEqual(vh['side'], 'entry')
        self.assertEqual(vh['layout']['words'], '18 at 26 mm, 22 at 35 mm')
        # a validated header read again validates to itself
        c2 = copy.deepcopy(c)
        c2['width_model']['spray_header'] = copy.deepcopy(vh)
        self.assertEqual(bw.validate_width_model(c2['width_model'], c2['pass'])['spray_header'],
                         vh)
        lay = bw.spray_layout(c)
        self.assertEqual(len(lay['nozzle_positions_m']), 40)
        self.assertEqual(lay['layout_words'], '18 at 26 mm, 22 at 35 mm')
        self.assertEqual(lay['side'], 'entry')
        hdr = bw._header(v)
        desc = bw.header_description(hdr)
        self.assertEqual([b['block'] for b in desc['footprint_width_over_spacing_by_block']],
                         ['18 at 26 mm', '22 at 35 mm'])
        # tolerance: a quarter of the smallest spacing (O11)
        self.assertAlmostEqual(bw.layout_spacing(v)[0], 0.026, delta=1e-12)
        tol, basis = bw.position_tolerance({'band_width_m': None}, vh['nozzle_pitch_m'],
                                           bw.layout_spacing(v)[0])
        self.assertAlmostEqual(tol, 0.0065, delta=1e-15)
        self.assertIn('smallest nozzle spacing', basis)


class PartWidthTypesAndFactors(unittest.TestCase):
    def test_row_over_part_of_the_width(self):
        z = _cells()
        lay = _layout(positions=[0.2 + 0.026 * i for i in range(10)])
        w = _header(lay, width=0.0338).weight_profile(z, None)
        self.assertEqual(max(v for x, v in zip(z, w) if x < 0.15 or x > 0.5), 0.0)
        self.assertAlmostEqual(math.fsum(w) * DZ / lay['covered_length_m'], 1.0, delta=1e-9)
        self.assertAlmostEqual(lay['covered_length_m'], 0.26, delta=1e-12)

    def test_block_with_a_wider_footprint_and_by_spray_angle(self):
        lay = _layout([{'count': 18, 'spacing_m': 0.026},
                       {'count': 22, 'spacing_m': 0.035, 'footprint_width_m': 0.0455}])
        h = _header(lay, width=0.0338)
        ws = h.nozzle_footprint_widths_m(40)
        self.assertEqual(ws[:18], [0.0338] * 18)
        self.assertEqual(ws[18:], [0.0455] * 22)
        self.assertEqual(bw.wide_blocks(h), [])
        by_angle = _layout([{'count': 5, 'spacing_m': 0.05, 'spray_angle_rad': math.radians(30)}])
        self.assertAlmostEqual(by_angle['footprint_widths_m'][0],
                               2 * 0.13 * math.tan(math.radians(15)) * math.cos(math.radians(15)),
                               delta=1e-15)
        self.assertEqual(by_angle['blocks'][0]['footprint_width_from'], 'spray_angle_rad')
        wide = _header(_layout([{'count': 10, 'spacing_m': 0.026, 'footprint_width_m': 0.05}]))
        self.assertEqual(bw.wide_blocks(wide), ['10 at 26 mm'])
        self.assertIn(bw.FP_FLAG_WIDE, bw.header_flags(wide))

    def test_flow_factors(self):
        z = _cells()
        lay = _layout([{'count': 10, 'spacing_m': 0.04},
                       {'count': 10, 'spacing_m': 0.04, 'flow_factor': 2.0}])
        w = _header(lay, width=0.04).weight_profile(z, None)
        b0, b1 = lay['blocks']
        m0 = _mean(z, w, b0['first_position_m'] + 0.04, b0['last_position_m'] - 0.04)
        m1 = _mean(z, w, b1['first_position_m'] + 0.04, b1['last_position_m'] - 0.04)
        self.assertAlmostEqual(m1 / m0, 2.0, delta=1e-9)
        self.assertAlmostEqual(math.fsum(w) * DZ / lay['covered_length_m'], 1.0, delta=1e-9)
        # the cooling weight with an exponent: (2**0.6) against 1, normalised the same way
        w6 = _header(lay, width=0.04, n=0.6).weight_profile(z, None)
        m0 = _mean(z, w6, b0['first_position_m'] + 0.04, b0['last_position_m'] - 0.04)
        m1 = _mean(z, w6, b1['first_position_m'] + 0.04, b1['last_position_m'] - 0.04)
        self.assertAlmostEqual(m1 / m0, 2 ** 0.6, delta=1e-9)
        pos = _layout(positions=[0.1, 0.15, 0.2], flow_factors=[1.0, 1.5, 1.0])
        self.assertEqual(pos['flow_factors'], [1.0, 1.5, 1.0])

    def test_side_echoed_on_a_row(self):
        c = _scenario('battery_foil', header_levels=False)
        c['width_model']['spray_rows'] = {'provenance': 'test', 'rows': [
            {'role': 'basic', 'flow_share': 0.25, 'side': 'exit'},
            {'role': 'selective', 'flow_share': 0.75, 'blocks': copy.deepcopy(OWNER),
             'side': 'entry'}]}
        v = bw.validate_width_model(c['width_model'], c['pass'])
        rows = v['spray_rows']['rows']
        self.assertEqual([r.get('side') for r in rows], ['exit', 'entry'])
        self.assertNotIn('layout', rows[0])
        self.assertEqual(rows[1]['layout']['nozzle_count'], 40)
        lay = bw.spray_layout(c)
        self.assertEqual(lay['rows'][1]['layout_words'], '18 at 26 mm, 22 at 35 mm')
        self.assertEqual(lay['rows'][0]['side'], 'exit')


class SpacingEvidence(unittest.TestCase):
    def setUp(self):
        self.lay = _layout(OWNER)
        self.x = self.lay['positions_m']
        self.tol = 0.026 / 4

    def test_gaps_against_the_real_nozzles(self):
        x, tol = self.x, self.tol
        for obs, real in (([x[2], x[5]], 3 * 0.026),          # inside the 26 mm block
                          ([x[20], x[22]], 2 * 0.035),        # inside the 35 mm block
                          ([x[16] + 0.001, x[19] - 0.001], x[19] - x[16])):   # across the join
            m = bw.real_spacing_match(obs, x, tol)
            self.assertEqual(m['status'], bw.MIXED_SPACING_MATCH, obs)
            self.assertAlmostEqual(m['gaps'][0]['real_nozzle_distance_m'], real, delta=1e-12)
        self.assertAlmostEqual(x[19] - x[16], 0.026 + 0.0305 + 0.035, delta=1e-12)
        m = bw.real_spacing_match([x[2], x[2] + 0.0455], x, tol)     # a gap between nozzles
        self.assertEqual(m['status'], bw.MIXED_SPACING_NO_MATCH)

    def test_spacing_alone_is_not_comparable(self):
        m = bw.mixed_spacing_match([], self.x, self.tol)
        self.assertEqual(m['status'], bw.MIXED_SPACING_NOT_COMPARABLE)

    def test_evidence_items(self):
        class F:
            pass
        f = F()
        f.layout_positions, f.tol = self.x, self.tol
        f.positions = [self.x[2], self.x[5]]
        f.gaps, f.gap_basis = [self.x[5] - self.x[2]], 'gaps between observed band positions'
        e = bw._spacing_multiple(f, 0.03095, 'spacing vs nozzle pitch', 'moderate', 'nozzle pitch')
        self.assertEqual((e['verdict'], e['weight']), ('SUPPORTS', 'moderate'))
        self.assertIn(bw.MIXED_SPACING_MATCH, e['observed'])
        f.positions, f.gaps, f.gap_basis = [], [0.052], 'observation.band_spacing_m'
        e = bw._spacing_multiple(f, 0.03095, 'spacing vs nozzle pitch', 'moderate', 'nozzle pitch')
        self.assertEqual(e['verdict'], 'NEUTRAL')
        self.assertIn(bw.MIXED_SPACING_NOT_COMPARABLE, e['observed'])
        # the cooling-zone pitch, when entered, is compared as before
        f.layout_positions = self.x
        f.gaps = [0.104]
        e = bw._spacing_multiple(f, 0.052, 'spacing', 'weak', 'cooling-zone pitch')
        self.assertEqual(e['verdict'], 'SUPPORTS')

    def test_coverage_screen_at_the_positions(self):
        cov = bs.spray_coverage(1.5, self.lay['mean_spacing_m'], 0.13, math.radians(30),
                                math.radians(15), (3,), footprint_width_m=0.0338,
                                nozzle_positions_m=self.x,
                                nozzle_widths_m=[None] * 40)
        self.assertEqual(cov['nozzle_count'], 40)
        self.assertEqual(cov['nozzle_positions_m'], self.x)
        self.assertIn('BLOCKED_NOZZLE', [s['cause'] for s in cov['stripes']])
        self.assertAlmostEqual(cov['overlap_fraction'], (0.0338 - 0.035) / 0.0338, delta=1e-12)
        self.assertIn('NO_NOMINAL_OVERLAP_GAPS_BETWEEN_FANS', cov['flags'])


class ValidationMessages(unittest.TestCase):
    def check(self, d, text, barrel=1.5):
        with self.assertRaises(ValueError) as cm:
            srw.validate_layout('h', d, barrel, GEO)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        self.check({'blocks': OWNER, 'nozzle_positions_m': [0.1, 0.2]}, 'not both')
        self.check({'nozzle_positions_m': [0.1, 0.3, 0.2]}, 'strictly increasing')
        self.check({'nozzle_positions_m': [0.1, 1.6]}, 'must lie on the barrel')
        self.check({'blocks': [{'count': 0, 'spacing_m': 0.026}]}, 'whole number')
        self.check({'blocks': [{'count': 2.5, 'spacing_m': 0.026}]}, 'whole number')
        self.check({'blocks': [{'count': 70, 'spacing_m': 0.026}]}, 'must lie on the barrel')
        self.check({'nozzle_positions_m': [0.1, 0.2, 0.3], 'flow_factors': [1.0, 1.0]},
                   'one entry per nozzle (3)')
        self.check({'nozzle_positions_m': [0.1, 0.2], 'footprint_widths_m': [0.03]},
                   'one entry per nozzle (2)')
        self.check({'blocks': OWNER, 'flow_factors': [1.0]}, 'goes with nozzle_positions_m')
        self.check({'flow_factors': [1.0]}, 'needs h.nozzle_positions_m')
        self.check({'blocks': [{'count': 2, 'spacing_m': 0.05, 'footprint_width_m': 0.05,
                                'spray_angle_rad': 0.5}]}, 'not both')
        c = _scenario('battery_foil')
        c['width_model']['spray_header']['blocks'] = copy.deepcopy(OWNER)
        with self.assertRaises(ValueError) as cm:      # an entered pitch must be the mean
            bw.validate_width_model(c['width_model'], c['pass'])
        self.assertIn('nozzle_pitch_m is derived', str(cm.exception))
        c['width_model']['spray_header']['side'] = 'top'
        del c['width_model']['spray_header']['nozzle_pitch_m']
        with self.assertRaises(ValueError) as cm:
            bw.validate_width_model(c['width_model'], c['pass'])
        self.assertIn('side must be', str(cm.exception))


class CommittedHeadersThroughTheLayoutPath(unittest.TestCase):
    """Each committed scenario's header with its equal positions entered explicitly gives the
    same steady solution to 1e-12 relative; the validated case without a layout gains no key."""

    def test_every_committed_header(self):
        for name in SCENARIOS:
            c = _scenario(name)
            w = c.get('width_model')
            if w is None:
                continue
            v = bw.validate_width_model(w, c['pass'])
            self.assertFalse(set(v['spray_header']) & {'layout', 'side', 'blocks',
                                                        'nozzle_positions_m'}, name)
            th0 = bw._Thermal({'pass': c['pass']}, v, 4e5, 0.1)
            c2 = copy.deepcopy(c)
            h2 = c2['width_model']['spray_header']
            del h2['nozzle_pitch_m']
            h2['nozzle_positions_m'] = list(th0.positions)
            v2 = bw.validate_width_model(c2['width_model'], c2['pass'])
            th1 = bw._Thermal({'pass': c2['pass']}, v2, 4e5, 0.1)
            self.assertTrue(th1.layout_entered and not th0.layout_entered)
            self.assertEqual(len(th1.positions), len(th0.positions))
            lv = list(th0.levels)
            s0, s1 = th0.steady(lv), th1.steady(lv)
            for key in ('radius_growth_m', 'surface_temperature_k', 'htc_w_m2k'):
                a, b = s0[key], s1[key]
                scale = max(abs(x) for x in a)
                self.assertLess(max(abs(x - y) for x, y in zip(a, b)) / scale, 1e-12,
                                (name, key))


class Register(unittest.TestCase):
    def test_flags_registered(self):
        # SPEC29 package 19: the app translates both flags now (band_plain.FLAGS), so they
        # moved from limitations.BLOCK_FLAG_REGISTER into FLAG_REGISTER with the same rows
        for flag in (srw.LAYOUT_FLAG, srw.LAYOUT_SPACING_FLAG):
            self.assertIn(flag, lim.FLAG_REGISTER)
            self.assertNotIn(flag, lim.BLOCK_FLAG_REGISTER)
        self.assertEqual(lim.FLAG_REGISTER[srw.LAYOUT_FLAG], lim.INFORMATIONAL)
        self.assertEqual(lim.FLAG_REGISTER[srw.LAYOUT_SPACING_FLAG], ('L-HEAT-19',))
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| L-HEAT-19 |', text)
        self.assertIn(f'| `{srw.LAYOUT_SPACING_FLAG}` |', lim.block_text(text, 'flag-index'))

    def test_coverage_status_word(self):
        self.assertEqual(bd.COVERAGE_FROM_LAYOUT, 'FROM_THE_WIDTH_MODEL_LAYOUT')


if __name__ == '__main__':
    unittest.main()
