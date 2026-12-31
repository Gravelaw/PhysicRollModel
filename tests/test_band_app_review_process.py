"""The process review of the app's texts: what a rolling engineer reads is what the tool does.

The band of a frequency check is the band the scoring rule counts; a check that needs the mill
stopped or a roll out says when; the two estimates of the roll model have one name on every page of
a result, read from the result; the pages say gap position and stand load; a move that is no setting
of a running mill, and the friction assumption it rests on, stand on its line. Software
verification of the interface only: nothing here was compared with a mill.
"""
import copy
import json
import re
import types
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from tests_browser import fixtures

SETUPS = [n for n, (_, way) in fixtures.DEMOS.items() if way == 'setup']
# never drawn: ids, and the texts the engine wrote, kept for the log
RAW = re.compile(r'(?:^|_)(?:id|ids|class_id|limit_id|chart_id|col|key)$|engine|observed|expected')


def strings(x, key=''):
    """Every string of a summary a reader can be shown (one with a space: no id)."""
    if isinstance(x, dict):
        for k, v in x.items():
            if not RAW.search(str(k)):
                yield from strings(v, str(k))
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from strings(v, key)
    elif isinstance(x, str) and ' ' in x.strip():
        yield x


class Checks(unittest.TestCase):
    def test_the_fifth_octave_band_is_the_scoring_rules(self):
        ctx = types.SimpleNamespace(obs={'orientation': 'transverse'}, anti_upper_hz=1e6)
        seen = {}
        orig = bd._per_freq
        self.addCleanup(setattr, bd, '_per_freq', orig)

        class Stop(Exception):
            pass

        def catch(ctx_, name, expected, rule):
            seen['rule'], seen['words'] = rule, expected
            raise Stop
        bd._per_freq = catch
        with self.assertRaises(Stop):
            bd._h_fifth(ctx)
        counted = [f for f in range(1, 3000) if seen['rule'](float(f))[0] == 'SUPPORTS']
        band = f'{counted[0]}-{counted[-1]} Hz'
        self.assertEqual(len(counted), counted[-1] - counted[0] + 1)
        self.assertIn(band, seen['words'])
        cause = 'fifth_octave_roll_stack_resonance'
        self.assertIn(band, bpl.SHORT_CHECKS[cause])
        self.assertIn(band, ' '.join(t for t in bpl.CAUSES[cause] if isinstance(t, str)))

    def test_no_check_puts_water_on_an_oil_cooled_mill(self):
        shorts = [*bpl.SHORT_CHECKS.values(), *(t for _, t in bpl.SHORT_LINES)]
        self.assertGreater(len(shorts), 25)
        for t in shorts:
            self.assertNotIn('water', t.lower())
        self.assertIn("the mill's own coolant", bpl.SHORT_CHECKS['nozzle_thermal_stripe'])

    def test_a_check_that_looks_at_a_roll_or_a_nozzle_says_when(self):
        shorts = [*bpl.SHORT_CHECKS.values(), *(t for _, t in bpl.SHORT_LINES)]
        when = re.compile(r'at the next (?:roll change|stop)|at standstill')
        n = 0
        for t in shorts:
            if re.search(r'(?i)\binspect\b.*\broll|\bbarrel\b|\bnozzle\'s spray|\bclean the roll', t):
                n += 1
                self.assertRegex(t, when)
        self.assertGreaterEqual(n, 3)
        for name in fixtures.DEMOS:             # and the long text in the fold
            for t in strings(bpl.plain_summary(fixtures.committed(name))):
                if re.search(r'(?i)\binspect (?:/ profile )?the (?:backup-roll barrel|'
                             r'(?:work-)?roll surface|work roll)\b', t):
                    self.assertIn('at the next roll change', t)

    def test_a_check_that_changes_a_tension_has_a_bound(self):
        for t in (*bpl.SHORT_CHECKS.values(), *(t for _, t in bpl.SHORT_LINES)):
            if re.match(r'(?:Raise|Change) the (?:entry|exit) (?:or exit )?tension', t):
                self.assertIn('small steps', t)
                self.assertRegex(t, r'\blimits\b')


class Names(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sums = {n: bpl.plain_summary(fixtures.committed(n)) for n in fixtures.DEMOS}

    def test_no_visible_text_speaks_of_a_screw(self):
        n = 0
        for name, s in self.sums.items():
            for t in strings(s):
                n += 1
                self.assertNotRegex(t, r'(?i)\bscrew', name)
                self.assertNotRegex(t, r'(?i)tension acts (?:strongly|weakly) on the gauge|'
                                       r'\bblocking limit|\bdecoiler\b|\bentry reel\b|\bexit reel\b')
        self.assertGreater(n, 5000)
        for q in bpl.QUESTIONS + bpl.RECIPE_QUESTIONS:
            self.assertNotRegex(f'{q.wording} {q.help} {q.help_more}', r'(?i)\bscrew')

    def test_the_names_are_put_once(self):
        for name, s in self.sums.items():
            for t in strings(s):
                self.assertEqual(bpl.mill_words(t), t, name)

    def test_an_id_is_no_text(self):
        for t in ('screw_move', 'along-0-tail-held-screw', '', None, 3):
            self.assertEqual(bpl.mill_words(t), t)

    def test_one_mapping_for_the_two_estimates(self):
        """The names of the proposed passes are the names of the set-up rows, also in a result
        where the second estimate evens the gauge out more."""
        r = fixtures.committed('recipe-demo')
        real = {(p.get('estimate_names') or {}).get('pointwise')
                for p in r['setup_check']['passes'] if p.get('estimate_names')}
        self.assertEqual(len(real), 1)
        turned = copy.deepcopy(r)
        swaps = 0
        for p in turned['setup_check']['passes']:
            if p.get('estimate_names'):
                p['estimate_names'] = dict(zip(('pointwise', 'kernel'), (
                    p['estimate_names']['kernel'], p['estimate_names']['pointwise'])))
                swaps += 1
        self.assertGreater(swaps, 0)
        a, b = bpl._rc_levels(r), bpl._rc_levels(turned)
        self.assertEqual(a['pointwise level'], b['kernel level'])
        self.assertEqual(a['kernel level'], b['pointwise level'])
        texts = [list(strings([bpl.recipe_view(x), bpl.recipe_states_view(x)]))
                 for x in (r, turned)]
        pairs = [(x, y) for x, y in zip(*texts) if x != y]
        self.assertGreater(len(pairs), 0)
        s, w = a['pointwise level'], a['kernel level']
        for x, y in pairs:
            self.assertEqual(x.replace(s, '#').replace(w, s).replace('#', w), y)
        for x in texts[0] + texts[1]:
            self.assertNotRegex(x, r'\b(?:pointwise|kernel) level\b')

    def test_passes_that_disagree_get_neutral_names(self):
        r = {'setup_check': {'passes': [
            {'label': 'a', 'estimate_names': {'pointwise': 'x', 'kernel': 'y'}},
            {'label': 'b', 'estimate_names': {'pointwise': 'y', 'kernel': 'x'}}]}}
        self.assertEqual(set(bpl._rc_levels(r).values()),
                         {'estimate 1 of the roll model', 'estimate 2 of the roll model'})
        self.assertEqual(bpl._rc_levels(r, ('b',)), {'pointwise level': 'y', 'kernel level': 'x'})
        self.assertEqual(len(set(bpl._rc_levels({}).values())), 2)


class Rows(unittest.TestCase):
    def rows(self):
        for name in (*SETUPS, *fixtures.THIN_DEMOS):
            for p in bpl.setup_summary(fixtures.committed(name))['setup_view']['passes']:
                for g in p['groups']:
                    for r in g['rows']:
                        yield name, r

    def test_the_first_lines_say_what_the_number_is(self):
        seen = set()
        for name, r in self.rows():
            s = r['short']
            with self.subTest(result=name, row=r['id'], line=s['line']):
                self.assertNotIn('outside against', s['line'])
                self.assertNotRegex(s['line'], r'inside its range|outside its range')
                if r['id'] == 'thickness' and s['value'] and s['limit']:
                    seen.add('thickness')
                    self.assertRegex(s['value'], r'^±')
                    self.assertRegex(s['limit'], r'^±')
                    self.assertIn('no gauge control', s['tag'])
                if r['id'] == 'chatter_marks' and r['kind'] in (
                        'within', 'close', 'outside', bpl.SETUP_STATE_KIND):
                    seen.add('chatter')
                    self.assertIn('damping not measured', s['tag'])
                if r['id'] == 'model_domain' and s['limit']:
                    seen.add('force')
                    lo, hi = (x / 1e6 for x in bd.FOIL_LOAD_RANGE_N_M)
                    f = float(s['value'].split()[0])
                    self.assertEqual(s['status'].startswith('within'), lo <= f <= hi)
        self.assertEqual(seen, {'thickness', 'chatter', 'force'})

    def test_the_previous_runs_line_says_no_gauge_control(self):
        view = bpl.setup_summary(fixtures.committed('recipe-demo'))['setup_view']
        self.assertEqual(bpl.run_result_words(view),
                         'Closest limit, 28.1 to 18 µm (proposed): thickness, depends on the '
                         'estimate, no gauge control')


class Moves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fixtures.committed('setup-check-demo')
        cls.view = bpl.setup_sensitivity_view(cls.result)

    def test_a_move_that_is_no_setting_is_tagged(self):
        tagged = set()
        for g in self.view['moves']:
            for m in g['items']:
                for x in m['moved_by']:
                    want = bpl.SETTING_TAGS.get(x['id'])
                    if want:
                        tagged.add(x['id'])
                        self.assertIn(want, x['short']['tags'])
        self.assertIn('work_roll_radius', tagged)
        self.assertIn('oil_inlet_temperature', tagged)
        windows = {s['id']: s.get('tag') for p in self.view['windows'] for s in p['settings']}
        for k, t in bpl.SETTING_TAGS.items():
            self.assertLessEqual(len(t.split()), 8)
            self.assertEqual(windows.get(k, t), t)

    def test_the_work_roll_is_moved_by_its_diameter(self):
        ent = next(s for p in self.result['setup_check']['sensitivity']['passes']
                   for s in p['settings'] if s['name'] == 'work_roll_radius')
        step = 2 * ent['steps_si'][0] * 1e3
        lines = [x['short'] for g in self.view['moves'] for m in g['items']
                 for x in m['moved_by'] if x['id'] == 'work_roll_radius']
        self.assertTrue(lines)
        for s in lines:
            self.assertIn(f'the work-roll diameter by {step:g} mm', s['line'])

    def test_a_friction_end_is_named(self):
        self.assertEqual(set(bpl.END_TAGS), set(bpl.breport.SC_END_WORDS))
        for t in strings(self.view):
            self.assertNotEqual(t, 'at one friction end')

    def test_the_speed_terms_are_per_m_min(self):
        terms = ' '.join(self.view['speed_terms'])
        self.assertIn('per m/min', terms)
        self.assertNotRegex(terms, r'per m/s\b')
        self.assertEqual(bpl.entered_units('falls by 300 kN per m/s of'),
                         'falls by 5 kN per m/min of')
        self.assertEqual(bpl.entered_units('(-0.0024 per m/s at'), '(-0.00004 per m/min at')


class Helps(unittest.TestCase):
    def test_a_help_agrees_with_its_field(self):
        q = {x.id: x for x in bpl.QUESTIONS}
        self.assertIn('not the roll speed', q['exit_speed'].help)
        self.assertIn('positive number', q['lateral_stress'].help)
        self.assertIn('25,000 to 40,000 W/(m²·K)', q['interface_conductance'].help_more)
        for k in ('coil_inner', 'coil_outer'):
            self.assertIn('not the diameter', q[k].help)
        for k in ('coolant_temperature', 'oil_inlet_temperature'):
            self.assertIn('oil-cooled mill', q[k].help)

    def test_a_position_off_the_barrel_is_answered_with_both_ends(self):
        m = 'width_model.friction_stripe_screen.stripes[0].position_m must be >= 0 and on the barrel'
        row = [{'position_m': 5000.0, 'half_peak_width_m': 20.0, 'friction_change_fraction': 10.0}]
        t = bpl.plain_error(m, values={'strip_width': 1200, 'friction_stripes': row})['text']
        self.assertTrue(t.endswith('Enter 0 to 1200 mm from the strip edge.'), t)


class Kept(unittest.TestCase):
    def test_no_name_is_put_into_a_stored_result(self):
        r = fixtures.committed('setup-check-demo')
        before = json.dumps(r, sort_keys=True)
        bpl.plain_summary(r)
        self.assertEqual(json.dumps(r, sort_keys=True), before)
        self.assertTrue(bf.RULES)


if __name__ == '__main__':
    unittest.main()
