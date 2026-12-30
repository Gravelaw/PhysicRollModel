"""SPEC30 package 6: wait times between passes; the next pass reads the tool's own coil cooling.

The chain is pinned from the committed along-coil result's heating rows and coil inputs (no new
solve) against the planner's prototype [RM 1] (``prototypes/real-machine/real_machine.out``,
to 0.01 K). One lean run of the along-coil example cut to F1 and F2 on the quick profile (one
worker, an entered flash point) shows the wiring: the fire row and the speed states of F2 read
the chained value, F1 reads the entered one. One lean run of F2 alone with its entry
temperature entered at the chained value shows that the shift is exact with the heat share
entered. Without waits nothing changes: every committed result regenerates byte for byte (hand
back of package 6); the coil section of the committed results is rebuilt here after the
refactor of its cooling call."""
import copy
import json
from pathlib import Path
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_width as bw
from physicroll import between_passes as bpw
from physicroll import setup_check as sc
from physicroll.band_plain import FORBIDDEN, apply_profile
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
H = 3600.0


def _stored(name):
    if name in ('along-coil-demo', 'battery-foil-demo', 'mill-data-demo'):     # these numbers' own
        return before_a12.result(name)
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def _close(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 1e-13 * max(abs(a), abs(b))
    return a == b


def _raw():
    return json.loads((before_a12.path('along_coil'))
                      .read_text(encoding='utf-8'))


class ChainFromTheStoredResult(unittest.TestCase):
    """[RM 1]: the committed along-coil example (route S1 to F2, full profile)."""

    @classmethod
    def setUpClass(cls):
        cls.r = _stored('along-coil-demo')
        cls.case = cls.r['inputs']
        cls.passes, _, _ = sc.route(cls.case, cls.case['setup_check'])
        cls.labels = [p['label'] for p in cls.passes]

    def chain(self, waits, case=None):
        c = copy.deepcopy(case or self.case)
        c['setup_check']['between_passes'] = bpw.validate(
            {'wait_before_s': waits, 'provenance': 'test'}, self.labels)
        return bpw.chain(c, self.r, self.passes, self.labels[-1])

    def every(self, hours):
        b = self.chain({x: hours * H for x in self.labels[1:]})
        return b, {e['label']: e for e in b['passes']}

    def test_waits_before_every_pass(self):
        b, e = self.every(4)
        for lab, t_in, t_out in ((F1, 330.59, 350.87), (F2, 338.28, 364.34)):
            self.assertAlmostEqual(e[lab]['entry_temperature_k'], t_in, delta=0.01)
            self.assertAlmostEqual(e[lab]['exit_temperature_k'], t_out, delta=0.01)
        self.assertAlmostEqual(e[F2]['entry_temperature_hottest_k'], 341.75, delta=0.01)
        self.assertEqual(e[self.labels[0]]['source'], 'entered')
        self.assertEqual(e[F2]['source'], 'chain')
        _, e = self.every(10)
        self.assertAlmostEqual(e[F2]['entry_temperature_k'], 316.13, delta=0.01)
        self.assertAlmostEqual(e[F2]['exit_temperature_k'], 342.19, delta=0.01)

    def test_single_wait(self):
        b = self.chain({F2: 1 * H})
        e = {x['label']: x for x in b['passes']}
        self.assertEqual(e[F1]['source'], 'entered')
        self.assertEqual(e[F1]['offset_k'], 0.0)
        self.assertAlmostEqual(e[F2]['entry_temperature_k'], 331.06, delta=0.01)
        self.assertAlmostEqual(e[F2]['exit_temperature_k'], 357.12, delta=0.01)
        self.assertAlmostEqual(e[F2]['offset_k'], 17.91, delta=0.01)
        self.assertEqual(bpw.offsets(b), {F2: e[F2]['offset_k']})

    def test_fractions_of_the_f1_coil(self):
        for hours, mean in ((1, 0.933), (4, 0.761), (10, 0.508)):
            f = bpw.cooling_fraction(self.case, 30e-6, hours * H)
            self.assertAlmostEqual(f['mean'], mean, delta=0.0005)

    def test_limits_on_a_battery_product(self):
        b, _ = self.every(4)
        lim = {x['limit']: x for x in b['limits']}
        self.assertEqual(lim['entering_final_pass']['verdict'], 'WITHIN')
        self.assertAlmostEqual(lim['entering_final_pass']['value_k'] - 273.15, 65.13, delta=0.01)
        self.assertEqual(lim['leaving_final_pass']['verdict'], 'ABOVE')
        self.assertEqual(lim['elongation_decay_above']['verdict'], 'ABOVE')
        self.assertEqual(lim['entering_final_pass']['source'], ['PT-T1'])
        self.assertEqual(lim['entering_final_pass']['limit_k'], 348.15)
        self.assertIn(bpw.REFERENCE_10H, b['sentences'])
        b, _ = self.every(10)
        self.assertEqual({x['verdict'] for x in b['limits']}, {'WITHIN'})

    def test_words(self):
        b, _ = self.every(4)
        text = ' '.join(b['sentences'])
        self.assertIn('F2 enters at 65.1 °C after 4 h (hottest point 68.6 °C) and leaves at '
                      '91.2 °C.', text)
        self.assertIn('above; above 90 °C, where elongation decays.', text)
        self.assertIn('not compared with a mill', b['statement'])
        self.assertIn('UNVALIDATED_COIL_COOLING_ESTIMATE', ' '.join(b['basis']))
        self.assertEqual(b['exactness'], bpw.EXACT)
        low = text.lower()
        self.assertEqual([w for w in FORBIDDEN if w in low], [])
        self.assertNotIn('{', text)
        json.dumps(b, allow_nan=False)

    def test_approximate_with_the_computed_share(self):
        c = copy.deepcopy(self.case)
        c['tribology']['use_computed_heat_partition'] = True
        b = self.chain({F2: H}, c)
        self.assertEqual(b['exactness'], bpw.APPROXIMATE)
        self.assertIn(bpw.APPROXIMATE_WORDS, b['sentences'])

    def test_missing_coil_inputs(self):
        c = copy.deepcopy(self.case)
        c['width_model']['coil_thermal'] = None
        b = self.chain({F2: H}, c)
        self.assertEqual(b['status'], 'NOT_COMPUTED_NEEDS_INPUT')
        self.assertEqual(b['missing'][0]['key'], 'width_model.coil_thermal')
        self.assertIn('the surface coefficient, the surroundings, the strip conductivity and '
                      'the gap between the laps', b['sentences'][0])
        self.assertEqual(bpw.offsets(b), {})
        c = copy.deepcopy(self.case)
        c['width_model']['coil'] = None
        b = self.chain({F2: H}, c)
        self.assertEqual([m['name'] for m in b['missing']], ['the coil radii'])

    def test_a_rejected_pass_stops_the_chain(self):
        r = copy.deepcopy(self.r)
        for row in r['process']['heating']['schedule']:
            if row['label'] == self.labels[1]:
                row['rejected'] = 'test'
        c = copy.deepcopy(self.case)
        c['setup_check']['between_passes'] = bpw.validate(
            {'wait_before_s': {x: H for x in self.labels[1:]}, 'provenance': 'test'},
            self.labels)
        b = bpw.chain(c, r, self.passes, self.labels[-1])
        src = [e['source'] for e in b['passes']]
        self.assertEqual(src, ['entered', 'chain', 'entered', 'entered', 'entered'])
        self.assertIn('the chain stopped at S2', b['passes'][2]['reason'])

    def test_coil_section_after_the_refactor(self):
        for name in ('along-coil-demo', 'setup-check-demo', 'recipe-demo',
                     'setup-check-forces-demo'):
            r = _stored(name)
            new = json.loads(json.dumps(bw.coil_temperature_section(r['inputs'], r)))
            old = r['width']['coil_temperature']
            # the stored result's keys are sorted, so its coil_limits_c (read here) gives the
            # limit rows in another order; each row is the same
            for x in (new, old):
                x['limit_rows'].sort(key=lambda row: row['limit'])
            # the committed results are made on Python 3.12; on 3.10 one cooling value differs
            # in the last place, before the refactor as after it: equal to 1e-13 relative here,
            # byte for byte by the regeneration on 3.12 (hand back)
            self.assertTrue(_close(new, old), name)


class Validation(unittest.TestCase):
    def bad(self, bp, text):
        raw = _raw()
        raw['setup_check']['between_passes'] = bp
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        self.bad({'wait_before_s': {'X1 nowhere': H}, 'provenance': 'p'}, 'not in the route')
        first = _raw()['setup_check']['route_labels'][0]
        self.bad({'wait_before_s': {first: H}, 'provenance': 'p'}, 'first pass of the route')
        self.bad({'wait_before_s': {F2: -1.0}, 'provenance': 'p'}, 'seconds from 0 to 1e+07')
        self.bad({'wait_before_s': {F2: 2e7}, 'provenance': 'p'}, 'seconds from 0 to 1e+07')
        self.bad({'wait_before_s': {F2: H}}, 'provenance must be given')
        self.bad({'wait_before_s': {}, 'provenance': 'p'}, 'at least one pass')
        self.bad({'wait_before_s': {F2: H}, 'provenance': 'p', 'x': 1}, 'unknown keys')

    def test_kept_only_when_entered(self):
        self.assertNotIn('between_passes', bd.validate_case(_raw())['setup_check'])
        raw = _raw()
        raw['setup_check']['between_passes'] = {'wait_before_s': {F2: 3600, F1: 0},
                                                'provenance': 'p'}
        out = bd.validate_case(raw)['setup_check']['between_passes']
        self.assertEqual(list(out['wait_before_s'].items()), [(F1, 0.0), (F2, 3600.0)])


def _run_case():
    c = _raw()
    c['setup_check']['route_labels'] = [F1, F2]
    c['setup_check']['per_pass_workers'] = 1
    c['tribology']['oil_flash_point_k'] = 400.0       # entered for the fire row of this test
    c['setup_check']['between_passes'] = {'wait_before_s': {F2: H}, 'provenance': 'test'}
    c, _ = apply_profile(c, 'quick')
    return c


class Wiring(unittest.TestCase):
    """One lean set-up run of F1 and F2 with a wait of 1 h before F2 (quick profile)."""

    @classmethod
    def setUpClass(cls):
        cls.case = _run_case()
        cls.r = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(cls.case), path='setup')))
        cls.sc = cls.r['setup_check']
        cls.block = {e['label']: e for e in cls.sc['between_passes']['passes']}

    def row(self, label, cid):
        p = next(x for x in self.sc['passes'] if x['label'] == label)
        return next(r for r in p['rows'] if r['class_id'] == cid)

    def test_block(self):
        self.assertEqual(self.sc['between_passes']['status'], 'COMPUTED')
        self.assertEqual(self.block[F1]['source'], 'entered')
        self.assertEqual(self.block[F2]['source'], 'chain')
        self.assertAlmostEqual(self.block[F2]['entry_temperature_k'], 331.06, delta=0.01)

    def test_fire_row(self):
        f1, f2 = self.row(F1, 'fire'), self.row(F2, 'fire')
        self.assertNotIn('entry_temperature_offset_k', f1)
        off = self.block[F2]['offset_k']
        self.assertEqual(f2['entry_temperature_offset_k'], off)
        self.assertAlmostEqual(f2['value'], self.block[F2]['exit_temperature_k'], delta=1e-9)
        self.assertAlmostEqual(f2['value'] - f2['value_at_entered_entry_k'], off, delta=1e-9)
        self.assertAlmostEqual(f2['margin'], 400.0 - f2['value'], delta=1e-9)
        self.assertEqual(self.sc['closest_temperature']['margin_k'], f2['margin'])

    def test_speed_states(self):
        ss = self.sc['along_coil']['passes'][F2]['speed_states']
        off = self.block[F2]['offset_k']
        self.assertEqual(ss['entry_temperature_offset_k'], off)
        n = 0
        for rows in ss['states'].values():
            for x in rows:
                if x.get('strip_exit_temperature_k') is not None:
                    self.assertEqual(x['strip_exit_temperature_with_waits_k'],
                                     x['strip_exit_temperature_k'] + off)
                    n += 1
        self.assertGreater(n, 0)

    def test_sub_state_words(self):
        eng = self.sc['per_pass_engine']
        self.assertEqual(eng['from_the_case'][-1], sc.SUB_STATE_ENTRY_WITH_WAITS)
        self.assertTrue(eng['sentence'].endswith(sc.SUB_STATE_WAITS_SENTENCE))

    def test_report_part(self):
        from physicroll import band_report
        html = band_report.render_band_report(self.r)
        self.assertIn('<summary>Between the passes</summary>', html)
        self.assertIn('wait before it', html)

    def test_exact_with_the_heat_share_entered(self):
        v = bd.validate_case(copy.deepcopy(self.case))
        row = next(r for r in v['schedule'] if r['label'] == F2)
        sub = sc.sub_case(v, {'label': F2, 'src': row, 'is_case_pass': True})
        sub['setup_check'] = None
        sub['tribology']['strip_entry_temperature_k'] = self.block[F2]['entry_temperature_k']
        r = bd.diagnose(sub, path='setup', lean=True)
        self.assertAlmostEqual(r['process']['heating']['operating']['exit_temperature_k'],
                               self.block[F2]['exit_temperature_k'], delta=1e-9)


if __name__ == '__main__':
    unittest.main()
