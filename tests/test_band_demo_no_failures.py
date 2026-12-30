"""No section of a committed demo result failed (reads the artifacts; cheap).

Optional sections turn a refused input, a numerical failure or a programming error (a None
formatted, a missing key) into their own FAILED status and the diagnosis goes on
(``band_process.SECTION_ERRORS``). So a demo that runs to the end can still hide a failed
section: this test reads every committed result and names any section with a FAILED status,
any non-empty ``failures`` list and any top-level flag that reports a failed section.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
DEMOS = ('battery-foil-demo', 'lengthwise-bands-demo', 'thin-gauge-chatter-demo',
         'bearing-order-demo', 'realistic-header-demo', 'mill-data-demo', 'setup-check-demo',
         'along-coil-demo', 'setup-check-forces-demo', 'recipe-demo',
         'product-survey')
FAILED_FLAG = re.compile(r'(SECTION|PER_PASS)_FAILED$')


def failures(x, path='$', out=None):
    out = [] if out is None else out
    if isinstance(x, dict):
        st = x.get('status')
        if isinstance(st, str) and (st == 'FAILED' or st.endswith('_FAILED')):
            out.append(f'{path}: {st} {x.get("error") or x.get("reason") or ""}'.strip())
        if isinstance(x.get('failures'), list) and x['failures']:
            out.append(f'{path}.failures: {x["failures"]}')
        for k, v in x.items():
            failures(v, f'{path}.{k}', out)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            failures(v, f'{path}[{i}]', out)
    return out


class CommittedDemosHaveNoFailedSection(unittest.TestCase):
    def test_no_failed_section(self):
        for name in DEMOS:
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            self.assertEqual(failures(r), [], name)
            self.assertEqual([f for f in r.get('flags') or [] if FAILED_FLAG.search(f)], [],
                             name)

    def test_no_internal_range_check_text(self):
        # a plant reader must not see an internal array bound such as "elongation[46] must be
        # <= 0.5" (the realistic-header demo's thinnest pass before round three)
        pat = re.compile(r'\w+\[\d+\] must be (<=|>=|<|>)')

        def strings(x):
            if isinstance(x, dict):
                for v in x.values():
                    yield from strings(v)
            elif isinstance(x, list):
                for v in x:
                    yield from strings(v)
            elif isinstance(x, str):
                yield x
        for name in DEMOS:
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            self.assertEqual([t for t in strings(r) if pat.search(t)], [], name)
            html = (ART / f'{name}.report.html').read_text(encoding='utf-8')
            self.assertIsNone(pat.search(html.replace('&lt;', '<').replace('&gt;', '>')), name)

    def test_pass_outside_the_shape_range_is_not_called_a_missing_bite(self):
        from physicroll import band_plain as bpl, band_report
        # the demo's thinnest pass as the mattress model gave it (SPEC29 A12: with the
        # half-space model no pass of the demos lies outside the strip-shape model's range)
        r = json.loads((ART / 'realistic-header-demo.result.json').read_text(encoding='utf-8'))
        last = r['width']['gauge_trend']['rows'][-1]
        self.assertNotIn('rejected', last)
        kept = ('label', 'entry_thickness_m', 'exit_thickness_m', 'exit_tension_pa',
                'friction_coefficient', 'mean_flow_stress_pa')
        r['width']['gauge_trend']['rows'][-1] = {
            **{k: last[k] for k in kept if k in last}, 'rejected_outside_model_range': True,
            'rejected': 'at this gauge the strip would stretch unevenly across its width by '
                        '54.3 %, more than the 50 % the strip-shape model covers: outside the '
                        'model\'s range, so this screen does not cover it'}
        rows = [x for x in r['width']['gauge_trend']['rows'] if 'rejected' in x]
        self.assertTrue(rows and all(x.get('rejected_outside_model_range') for x in rows))
        v = bpl._gauge_view(r)
        bad = [p for p in v['passes'] if p['rejected']]
        self.assertTrue(bad and all(p['outside_model_range'] and not p['no_bite'] for p in bad))
        html = band_report.render_band_report(r)
        self.assertIn('not assessed: at this gauge the strip would stretch unevenly', html)

    def test_realistic_header_event_has_both_oil_supply_bounds(self):
        from physicroll import band_plain as bpl, band_report
        r = json.loads((ART / 'realistic-header-demo.result.json').read_text(encoding='utf-8'))
        for f in ('LOCAL_NET_SIGN_DEPENDS_ON_INLET_WEIGHT',
                  'LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND'):
            self.assertIn(f, r['flags'])
            self.assertIn(f, bpl.FLAGS)
        ls = r['width']['thermal_events']['events'][0]['local_sources']
        nb = ls['net_bounds_i_units']['at_20_s']
        self.assertAlmostEqual(nb['held_i_units'], ls['at_20_s']['mechanical_net_i_units'])
        self.assertGreater(nb['held_i_units'], 0)                 # loose with the oil held
        self.assertLess(nb['following_valves_i_units'], 0)        # tight with it following
        self.assertTrue(ls['sign_depends_on_oil_supply_bound'])
        html = (ART / 'realistic-header-demo.report.html').read_text(encoding='utf-8')
        self.assertIn('with the oil following the valves', html)
        v = bpl._hot_stripe_view(r)
        self.assertLess(v['text'].index('the net lies between'), v['text'].index('largest band'))

    def test_the_check_sees_a_failed_section(self):
        r = {'width': {'zone_step_test': {'status': 'FAILED', 'error': 'zone_step_test: '
                                          'TypeError: x'}, 'failures': ['zone_step_test: x']}}
        self.assertEqual(len(failures(r)), 2)


if __name__ == '__main__':
    unittest.main()
