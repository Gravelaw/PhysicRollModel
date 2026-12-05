"""SPEC26 package 1 review: a logged roll force with the friction computed by the tool's law.

Split out of ``tests/test_route_friction.py`` at the end of SPEC27 (section E item 1: a module
above 50 s is split; every test kept unchanged). The helpers it shares stay in that module.
"""
import copy
import re
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain
from physicroll import band_process as bp
from tests.test_route_friction import NOT_SAID, TOKEN, _raw


LOAD_SHARING = {'mu_b': 0.09, 'mu_v': 0.008, 'lambda0': 1.0, 'model': 'load_sharing_curve',
                'contact_friction': 0.04}


def closure_case(friction=0.03, valley=None, force=1.8e6, eyring=True):
    """The set-up demo with a logged roll force on the pass under study and the friction
    computed by the tool's law (the placeholder law, or the load-sharing law with ``valley``)."""
    raw = _raw()
    raw['pass'].update(measured_roll_force_n=force, measured_provenance='test',
                       friction_coefficient=friction)
    raw['tribology']['use_computed_friction'] = True
    if valley is not None:
        if eyring:
            raw['tribology']['lubricant'].update(eyring_stress_pa=1e6,
                                                 eyring_stress_pressure_coefficient=0.007,
                                                 limiting_shear_pressure_coefficient=0.045)
        raw['tribology']['friction_closure'] = dict(LOAD_SHARING, valley_model=valley)
    return bd.validate_case(raw)


def process(case):
    eff = copy.deepcopy(case)
    out = bd._process_inputs(eff, bd._BiteCache(eff), [])
    return eff, out, out['route_friction']['rows'][0]


class ClosureTest(unittest.TestCase):
    """Review: a logged roll force with the friction computed by the tool's law
    (``tribology.use_computed_friction``)."""

    def plain(self, text):
        self.assertEqual(TOKEN.findall(text), [], text)
        low = text.lower()
        for w in band_plain.FORBIDDEN + NOT_SAID:
            self.assertNotIn(w, low, text)
        self.assertNotRegex(text, r'\b[a-z]+_[a-z_]+\b')
        for num in re.findall(r'\d+(?:\.\d+)?', text):    # three significant figures
            self.assertLessEqual(len(num.replace('.', '').lstrip('0')), 3, (num, text))

    def test_entered_friction_and_the_law_name_the_law(self):
        """Finding A: the pass is computed at the law's friction (0.062); the row says so, keeps
        the entered 0.03 for comparison and the backed-out 0.0297 beside both."""
        eff, out, row = process(closure_case())
        law = out['friction']['operating']['computed_friction_coefficient']
        self.assertAlmostEqual(law, 0.062, delta=5e-4)
        self.assertEqual(eff['pass']['friction_coefficient'], law)
        self.assertEqual((row['friction_source'], row['friction_used'], row['entered_friction']),
                         ('computed_closure', law, 0.03))
        self.assertNotIn('difference_fraction', row)
        w = row['words']
        for part in ('Friction 0.062 from the tool\'s friction law',
                     'the friction you entered, 0.03, is not used',
                     'your logged roll force of 1.8 MN would give 0.0297',
                     'that value is not used.'):
            self.assertIn(part, w)
        self.assertNotIn('as you entered it', w)
        self.plain(w)
        self.assertEqual(bp.friction_cell_words(row), '0.062, from the tool\'s friction law '
                                                      '(not fitted)')
        fl = band_plain.friction_lines(row, marks=False)
        self.assertEqual(fl['source'], 'computed_closure')
        for part in ('Friction 0.0620 from the tool\'s friction law',    # the page's style
                     'the friction you entered, 0.0300, is not used',
                     'your logged roll force would give 0.0297', '), not used.'):
            self.assertIn(part, fl['line'])
        self.plain(fl['line'])
        view = band_plain._route_friction_view({'process': out, 'inputs': eff})
        self.assertIn('takes its friction from the tool\'s friction law', view['takeaway'])
        self.plain(view['takeaway'])

    def test_law_off_is_unchanged(self):
        raw = closure_case()
        raw['tribology']['use_computed_friction'] = False
        eff, out, row = process(raw)
        self.assertEqual((row['friction_source'], row['friction_used']), ('entered', 0.03))
        self.assertEqual(eff['pass']['friction_coefficient'], 0.03)
        self.assertTrue(row['words'].startswith('Friction 0.03 as you entered it; your logged '
                                                'roll force of 1.8 MN corresponds to 0.0297'))
        self.assertNotIn('friction law', row['words'])

    def test_law_without_a_value_keeps_the_entered_friction(self):
        """The law rejects the pass (an Eyring valley without an Eyring stress): the pass is
        computed at the entered friction and the row says that, and why."""
        eff, out, row = process(closure_case(valley='eyring', eyring=False))
        self.assertIn('rejected', out['friction']['operating'])
        self.assertEqual(eff['pass']['friction_coefficient'], 0.03)
        self.assertEqual((row['friction_source'], row['friction_used']), ('entered', 0.03))
        self.assertTrue(row['friction_law_gave_no_value'])
        self.assertIn('gave no value for this pass, so the friction you entered is used',
                      row['words'])
        self.plain(row['words'])

    def test_null_friction_seeds_a_pressure_dependent_law(self):
        """Finding B: friction null, logged force, load-sharing law with a pressure-dependent
        valley: the law starts from the backed-out friction and gives the friction; a start
        anywhere the model accepts gives the same friction within the law's own tolerance
        (measured: 0.015 against 0.0297, 5.5e-6 for eyring, 2.2e-5 for newtonian_capped)."""
        for valley in ('eyring', 'newtonian_capped'):
            eff, out, row = process(closure_case(None, valley))
            law = out['friction']['operating']['computed_friction_coefficient']
            self.assertAlmostEqual(law, 0.0415, delta=5e-4, msg=valley)
            self.assertEqual(eff['pass']['friction_coefficient'], law)
            self.assertEqual((row['friction_source'], row['friction_used']),
                             ('computed_closure', law))
            self.assertEqual(row['closure_start_friction'], row['back_out']['value'])
            self.assertNotIn('entered_friction', row)
            self.assertIn('that value is not used except as the friction law\'s starting value',
                          row['words'])
            self.plain(row['words'])
            fl = band_plain.friction_lines(row, marks=False)
            self.assertIn('used only as the friction law\'s starting value', fl['line'])
            other, _, _ = process(closure_case(0.015, valley))
            self.assertLessEqual(abs(other['pass']['friction_coefficient'] - law),
                                 bp.FRICTION_FIXED_POINT_TOL, valley)

    def test_null_friction_without_a_back_out_stops_plainly(self):
        with self.assertRaises(ValueError) as cm:
            process(closure_case(None, 'eyring', force=0.2e6))
        msg = str(cm.exception)
        for part in ('Friction for the pass under study', 'needs a friction to start from',
                     'no friction was entered', 'logged roll force of 200 kN',
                     'Enter a friction for this pass, or log a roll force the model can reach'):
            self.assertIn(part, msg)
        self.assertNotIn('finite positive number', msg)
        self.assertEqual(TOKEN.findall(msg), [])
        self.assertNotRegex(msg, r'\b[a-z]+\.[a-z_]+\b')

    def test_placeholder_law_without_an_entered_friction_is_unchanged(self):
        """The placeholder law needs no start: nothing is seeded, the law gives the friction."""
        eff, out, row = process(closure_case(None))
        self.assertEqual(row['friction_source'], 'computed_closure')
        self.assertNotIn('closure_start_friction', row)
        self.assertEqual(row['friction_used'],
                         out['friction']['operating']['computed_friction_coefficient'])


if __name__ == '__main__':
    unittest.main()
