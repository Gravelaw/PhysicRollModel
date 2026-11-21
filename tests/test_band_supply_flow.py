"""Oil supply profile versus spray cooling profile (review round 10): the oil volume that
lands on the roll is linear in the nozzle flow level, so the local supply reads
``SprayHeader.flow_profile``; the cooling keeps ``weight_profile`` (``level**n``)."""
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_local
from physicroll import roll_thermal as rt
from tests.test_band_flatness_loop import _short
from tests.test_band_lengthwise import TRIBOLOGY


def _case(n, levels=(0.25,) * 8):
    c = _short(levels=list(levels))
    c['tribology'] = dict(TRIBOLOGY)
    c['width_model']['flatness_control'] = None
    c['width_model']['spray_header']['htc_flow_exponent'] = n
    c['width_model']['local_coupling'] = {
        'provenance': 'unit test', 'inlet_roll_temperature_weight': 0.0,
        'oil_flow_per_nozzle_m3_s': 3e-9, 'oil_capture_fraction': 1.0,
        'strip_roll_temperature_coupling': 0.0}
    return c


def _diagnose_with_context(c):
    """The result and the local-state context (``supply_of`` and the steady params)."""
    seen = {}
    real = band_local.local_state_section

    def spy(*a, **k):
        out = real(*a, **k)
        seen.update(k.get('context') or {})
        return out
    with mock.patch.object(band_local, 'local_state_section', spy):
        r = bd.diagnose(c)
    return r, seen


class SupplyIsLinearInFlow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.runs = {n: _diagnose_with_context(_case(n)) for n in (1.0, 0.5)}

    def test_supply_does_not_depend_on_the_heat_transfer_exponent(self):
        # reviewer: exponent 1 -> 0.5 at all levels 0.25 doubled every supplied_film_m
        a = self.runs[1.0][0]['width']['local_state']['supplied_film_m']
        b = self.runs[0.5][0]['width']['local_state']['supplied_film_m']
        self.assertEqual(len(a), len(b))
        for x, y in zip(a, b):
            self.assertAlmostEqual(x / y, 1.0, places=12)
        qa = self.runs[1.0][1]['params']['supply']['q_per_length_m2_s']
        qb = self.runs[0.5][1]['params']['supply']['q_per_length_m2_s']
        for x, y in zip(qa, qb):
            self.assertAlmostEqual(x / y, 1.0, places=12)

    def test_n1_pinned(self):
        # n = 1: nothing changes (value of the commit before the fix)
        a = self.runs[1.0][0]['width']['local_state']['supplied_film_m']
        for x in a[:3]:
            self.assertAlmostEqual(x / 1.092390493116261e-09, 1.0, places=9)

    def test_transient_helper_agrees_with_the_steady_profile(self):
        for n, (r, ctx) in self.runs.items():
            sup = ctx['params']['supply']
            again = ctx['supply_of']([0.25] * 8)
            for x, y in zip(sup['q_per_length_m2_s'], again['q_per_length_m2_s']):
                self.assertAlmostEqual(x / y, 1.0, places=12, msg=n)
            self.assertEqual(sup['nozzle_level'], again['nozzle_level'])
            # and the healthy levels give the healthy supply on every sample
            full = ctx['supply_of']([1.0] * 8)
            for x, y in zip(full['q_per_length_m2_s'], sup['q_per_length_m2_s']):
                self.assertAlmostEqual(x / y, 4.0, places=9, msg=n)


class CoolingKeepsTheExponent(unittest.TestCase):

    def test_profiles(self):
        z = [(i + 0.5) * 0.6 / 60 for i in range(60)]
        lv = [0.25] * 8
        mid = slice(20, 40)
        for n in (1.0, 0.75, 0.5):
            h = rt.SprayHeader(nozzle_pitch_m=0.075, standoff_m=0.2, spray_angle_rad=0.8,
                               spray_mean_htc_w_m2k=3400.0, htc_flow_exponent=n)
            cool, flow = h.weight_profile(z, lv), h.flow_profile(z, lv)
            full = h.weight_profile(z, None)
            for c_, f_, w_ in list(zip(cool, flow, full))[mid]:
                self.assertAlmostEqual(f_ / w_, 0.25, places=9)          # linear in flow
                self.assertAlmostEqual(c_ / w_, 0.25 ** n, places=9)     # cooling: level**n
            if n == 1.0:
                for c_, f_ in zip(cool, flow):
                    self.assertEqual(c_, f_)                             # same code path


if __name__ == '__main__':
    unittest.main()
