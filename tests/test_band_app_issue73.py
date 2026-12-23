"""Issue 73: engine messages that reached the check step raw, and the data sheet's default text.

1. With the gauge control described, no thickness gauge and the response time of its signal
   left empty, the check names the question in plain words (as the mill stiffness of issue 65).
2. (No change: the off-centre strip's reasons are tested in ``test_setup_check_off_centre``.)
3. On the data sheet a value that a choice makes necessary says so ("none: needed when you
   choose ..."), from the one rule the check uses (``band_plain.needed_with_choice``).
4. Engine checks that reached the page with a case key, a bracket range in SI units or a Python
   word are said in the question's words and its own unit, under that question.

No engine run, no computed number: software verification of the interface only.
"""
import io
import re
import unittest
import zipfile

from physicroll import band_app
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from tests.test_band_app import EXAMPLES

PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
PRODUCT = 'household_foil'
# the gauge-control answers the engine needs besides the response time (typical-looking values)
LOOP = {'gauge_distance': 2.0, 'tension_loop_bandwidth': 5.0, 'tension_trim_limit': 10.0,
        'gap_mode': 'position', 'gauge_response': None}
GAUGE = {'gauge_spot_length': 20.0, 'gauge_time_constant': 40.0}
# the entry coil of the gauge control (typical-looking values)
REEL = dict(LOOP, gauge_response=50.0, reel_coil_radius=1500.0, reel_core_radius=500.0,
            reel_motor_inertia=50.0, reel_runout=0.1)
# what makes a message "raw" (issue 73): a case key, a dotted key, a bracket range, a Python
# word or a comparison sign
RAW = re.compile(r'\b[a-z][a-z0-9]*_[a-z0-9_]+\b|\b[a-z_]+\.[a-z_]+\b|\[[-0-9.eE+, ]+[\])]|'
                 r'\([-0-9.eE+]+, [-0-9.eE+]+\]|\b(?:None|dict|list|True|False|null)\b|'
                 r'>=|<=|\[min, max\]|2\*pi|\bint\b|lambda0')


def answers(pid='foil_mill', way='causes', **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = way
    if way == 'setup' and a['values'].get('product') is None:
        a['values']['product'] = PRODUCT
    a['values'].update(values)
    return a


def check(pid='foil_mill', way='causes', **values):
    """(question, step, text) of the check's refusal, or None when the answers are accepted."""
    try:
        band_app.RunStore.check(answers(pid, way, **values), PRESETS[pid])
    except band_app.RequestError as exc:
        return exc.question, exc.step, exc.text
    return None


class GaugeResponseTest(unittest.TestCase):
    """Item 1."""
    TEXT = ('To use the gauge control, also answer: Response time of the gauge signal used by '
            'the control. Or describe the thickness gauge under "A thickness gauge": the control '
            'then uses its response time.')

    def test_empty_without_a_thickness_gauge_names_the_question(self):
        for pid, way in (('foil_mill', 'causes'), ('foil_mill', 'setup'),
                         ('example_setup_check', 'causes'), ('example_setup_check', 'setup')):
            with self.subTest(pid=pid, way=way):
                got = check(pid, way, **LOOP)
                self.assertEqual(got, ('gauge_response', 'mill', self.TEXT))
                self.assertIsNone(RAW.search(got[2]), got[2])
                for word in bpl.FORBIDDEN:
                    self.assertNotIn(word.lower(), got[2].lower())

    def test_the_plain_layer_says_it_before_the_engine(self):
        p = PRESETS['foil_mill']
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(answers(**LOOP), p)
        self.assertEqual((cm.exception.question, str(cm.exception)), ('gauge_response', self.TEXT))

    def test_given_or_with_the_thickness_gauge_it_is_accepted(self):
        self.assertIsNone(check(**dict(LOOP, gauge_response=50.0)))
        self.assertIsNone(check(**LOOP, **GAUGE))
        c = bpl.case_from_answers(answers(**LOOP, **GAUGE), PRESETS['foil_mill'])
        self.assertIsNone(c['foil_gauge_control']['gauge_time_constant_s'])
        self.assertEqual(c['measurement']['thickness_gauge']['time_constant_s'], 0.04)
        # the same value twice is accepted too
        self.assertIsNone(check(**dict(LOOP, **GAUGE, gauge_response=40.0)))

    def test_two_different_response_times_are_named(self):
        self.assertEqual(check(**dict(LOOP, **GAUGE, gauge_response=50.0)), (
            'gauge_response', 'mill',
            '"Response time of the gauge signal used by the control" (50 ms) differs from "The '
            'thickness gauge: response time" (40 ms). Give one of them: with the thickness gauge '
            'described, leave the first empty.'))

    def test_the_engine_message_itself_is_translated_too(self):
        out = bpl.plain_error(ValueError(
            'foil_gauge_control.gauge_time_constant_s is needed (in [0, 1] s) unless '
            'measurement.thickness_gauge describes the gauge'))
        self.assertEqual((out['question'], out['step']), ('gauge_response', 'mill'))
        self.assertEqual(out['text'], 'To use the gauge control, also answer: Response time of '
                                      'the gauge signal used by the control.')


# the scenario of each answer a choice makes necessary: (start, way in, other answers, a value)
NEEDED = {
    'gap_mill_stiffness': ('foil_mill', 'causes', dict(LOOP, gauge_response=50.0,
                                                       gap_mode='supplied_modulus'), 4500.0),
    'flatness_target_edge': ('example_battery_foil', 'causes',
                             {'flatness_target': 'loose_edges'}, 30.0),      # issue 95
    'reel_regulator_bandwidth': ('foil_mill', 'causes', dict(REEL, reel_regulator='direct'), 5.0),
    'stack_modulus': ('foil_mill', 'causes', {'stack_law_kind': 'constant'}, 50.0),
    'stack_ratio': ('foil_mill', 'causes', {'stack_law_kind': 'ratio_of_hoop_modulus'}, 100.0),
    'stack_k1': ('foil_mill', 'causes', {'stack_law_kind': 'pfeiffer', 'stack_k2': 10.0}, 50.0),
    'stack_k2': ('foil_mill', 'causes', {'stack_law_kind': 'pfeiffer', 'stack_k1': 50.0}, 10.0),
    'spray_feed_fall': ('foil_mill', 'causes', {'spray_feed_end': 'near'}, 6.8),
    'rs_work_crown': ('example_mill_data', 'causes', {'rs_work_camber': 'parabolic'}, 20.0),
    'rs_entry_crown': ('example_mill_data', 'causes', {'rs_entry_profile': 'parabolic'}, 5.0),
    'sl_exponent': ('foil_mill', 'causes', {'sl_form': 'power', 'sl_provenance': 'my fit'}, 0.1),
    'sl_e_folding': ('foil_mill', 'causes', {'sl_form': 'plateau_exponential',
                                             'sl_provenance': 'my fit',
                                             'sl_standstill_excess': 0.05}, 60.0),
    'sl_standstill_excess': ('foil_mill', 'causes', {'sl_form': 'plateau_exponential',
                                                     'sl_provenance': 'my fit',
                                                     'sl_e_folding': 60.0}, 0.05),
    'ac_standstill': ('example_along_coil', 'setup', {'ac_roll_start': 'after_standstill',
                                                      'ac_standstill_coolant': 'on'}, 30.0),
    'ac_standstill_coolant': ('example_along_coil', 'setup',
                              {'ac_roll_start': 'after_standstill', 'ac_standstill': 30.0}, 'on'),
}


class NeededWithChoiceTest(unittest.TestCase):
    """Item 3, the rule: which answers a choice makes necessary."""

    def test_the_rule_lists_every_such_question(self):
        need = bpl.needed_with_choice()
        self.assertEqual(set(need), set(NEEDED))
        for qid, (dep, vals) in need.items():
            q = bpl.QUESTION_BY_ID[qid]
            self.assertEqual(q.show_if[0], dep)
            self.assertTrue(set(vals) <= set(q.show_if[1]), qid)
        self.assertEqual(need['stack_k1'], ('stack_law_kind', ('pfeiffer',)))
        self.assertEqual(need['sl_exponent'], ('sl_form', ('power',)))

    def test_with_the_choice_the_check_refuses_it_empty(self):
        for qid, (pid, way, other, value) in NEEDED.items():
            with self.subTest(qid=qid):
                got = check(pid, way, **other, **{qid: None})
                self.assertIsNotNone(got)
                self.assertEqual(got[0], qid)
                self.assertIn('also answer: ' + bpl.QUESTION_BY_ID[qid].wording.rstrip('?'),
                              got[2])
                self.assertIsNone(RAW.search(got[2]), got[2])
                self.assertIsNone(check(pid, way, **other, **{qid: value}))

    def test_a_question_shown_with_a_choice_but_not_needed_is_not_listed(self):
        need = bpl.needed_with_choice()
        for qid in ('sl_valid_from', 'tome_scale', 'tome_rate'):
            self.assertNotIn(qid, need)
        self.assertIsNone(check(sl_form='power', sl_provenance='my fit', sl_exponent=0.1,
                                sl_valid_from=None))

    def test_the_regulator_speed_is_dropped_without_a_regulator(self):
        # hidden with "No", a value left in it is not used (the engine refuses it otherwise)
        self.assertIsNone(check(**REEL, reel_regulator='none', reel_regulator_bandwidth=5.0))
        c = bpl.case_from_answers(answers(**REEL, reel_regulator='none',
                                          reel_regulator_bandwidth=5.0), PRESETS['foil_mill'])
        self.assertNotIn('regulator_bandwidth_hz', c['foil_gauge_control']['reels']['entry'])
        c = bpl.case_from_answers(answers(**REEL, reel_regulator='direct',
                                          reel_regulator_bandwidth=5.0), PRESETS['foil_mill'])
        self.assertEqual(c['foil_gauge_control']['reels']['entry']['regulator_bandwidth_hz'],
                         5.0)

    def test_speed_law_coefficients_are_asked_in_plain_words(self):
        self.assertEqual(check(sl_form='power', sl_provenance='my fit'), (
            'sl_exponent', 'mill',
            'To use the law of friction against speed, also answer: Exponent of the speed.'))


class SheetTest(unittest.TestCase):
    """Item 3, the data sheet."""

    @staticmethod
    def sheet(way='causes', pid='foil_mill'):
        groups = [g for g, _ in bs.group_choices(way)]
        return bs.make(way, PRESETS[pid], PRODUCT if way == 'setup' else None, groups,
                       {'values': {}}, tool_version='physicroll test', made='2026-12-08')

    @staticmethod
    def row(sheet, qid):
        return next(r for r in sheet['rows'] if r['id'] == qid)

    def test_needed_values_say_so(self):
        s = self.sheet()
        self.assertEqual(self.row(s, 'gap_mill_stiffness')['default_source'],
                         'none: needed when you choose "With a mill stiffness I enter"')
        self.assertEqual(self.row(s, 'stack_modulus')['default_source'],
                         'none: needed when you choose "One stiffness at every pressure (from a '
                         'press test)"')
        self.assertEqual(self.row(s, 'stack_k2')['default_source'],
                         'none: needed when you choose "Stiffening with pressure (two numbers '
                         'from a press test)"')
        # every answer of the choice makes it necessary: the choice question is named
        self.assertEqual(self.row(s, 'spray_feed_fall')['default_source'],
                         'none: needed when you answer "Where is the spray header fed?"')
        # a yes or no choice is said with its question
        self.assertEqual(self.row(s, 'reel_regulator_bandwidth')['default_source'],
                         'none: needed when you answer "Yes" to "Entry reel: does a tension '
                         'regulator act on the reel?"')
        setup = self.sheet('setup')
        self.assertEqual(self.row(setup, 'sl_exponent')['default_source'],
                         'none: needed when you choose "'
                         + dict(bpl.QUESTION_BY_ID['sl_form'].choices)['power'] + '"')
        self.assertEqual(self.row(setup, 'ac_standstill')['default_source'],
                         'none: needed when you choose "After a stop (the rolls stood for a '
                         'while)"')
        for sheet in (s, setup):
            for r in sheet['rows']:
                if r['id'] in bpl.needed_with_choice():
                    self.assertEqual(r['default'], 'none')
                    self.assertTrue(r['default_source'].startswith('none: needed when you '),
                                    r['id'])
                    self.assertIsNone(RAW.search(r['default_source']), r['default_source'])

    def test_other_values_keep_their_text(self):
        s = self.sheet('setup')
        for qid in ('sl_valid_from', 'core_stiffness', 'gauge_response'):
            self.assertEqual(self.row(s, qid)['default_source'],
                             'none: if left empty, the tool treats it as not known')
        # a value of the starting point is its default, whatever the rule
        md = self.sheet(pid='example_mill_data')
        for r in md['rows']:
            if r['id'] in bpl.needed_with_choice() and \
                    bpl.answers_from_case(PRESETS['example_mill_data']['case'])['values'].get(
                        r['id']) not in (None, []):
                self.assertIn('value of the starting point', r['default_source'])

    def test_three_forms_carry_it_and_the_reader_is_unaffected(self):
        s = self.sheet()
        words = 'none: needed when you choose "With a mill stiffness I enter"'
        html = bs.to_html(s).decode('utf-8')
        self.assertIn(words.replace('"', '&quot;'), html)
        self.assertIn(words.replace('"', '\\"'), bs.to_json(s).decode('utf-8'))
        z = zipfile.ZipFile(io.BytesIO(bs.to_xlsx(s)))
        xml = ''.join(z.read(n).decode('utf-8') for n in z.namelist() if n.endswith('.xml'))
        self.assertIn(words.replace('"', '&quot;'), xml.replace('"', '&quot;'))
        # read back: a filled sheet is reviewed as before, from the workbook and the JSON
        self.row(s, 'gap_mode')['value'] = 'With a mill stiffness I enter'
        self.row(s, 'gap_mill_stiffness')['value'] = '4500'
        a = answers(**dict(LOOP, gauge_response=50.0))
        for data in (bs.to_xlsx(s), bs.to_json(s)):
            rv = bs.judge(bs.read(data), a, PRESETS['foil_mill'], 'causes')
            got = {x['id']: x for x in rv['accepted']}
            self.assertEqual(got['gap_mill_stiffness']['value'], 4500.0)
            self.assertEqual(got['gap_mode']['value'], 'supplied_modulus')


# item 4: answers that reached an engine check, the question and the sentence the page shows
SWEEP = [
    ('foil_mill', 'causes', {'oil_flow_per_nozzle': -1.0}, 'oil_flow_per_nozzle',
     'Oil flow of one spray nozzle must be more than 0 and at most 6000 l/min.'),
    ('foil_mill', 'causes', {'oil_eyring_stress': -1.0}, 'oil_eyring_stress',
     'Oil shear stress where it stops behaving like a simple liquid must be from 0.01 to 1000 '
     'MPa.'),
    ('foil_mill', 'causes', {'oil_flash_point': 1e6}, 'oil_flash_point',
     'Flash point of the rolling oil must be from -23.15 to 426.85 °C.'),
    ('foil_mill', 'causes', {'agc_filter': -1.0}, 'agc_filter',
     'Force filter must be more than 0 and at most 10000 Hz.'),
    ('foil_mill', 'causes', {'numerics_radial': -1.0}, 'numerics_radial',
     'Roll temperature grid: radial cells must be a whole number from 3 to 200.'),
    ('foil_mill', 'causes', {'spray_wetted_arc': -1.0}, 'spray_wetted_arc',
     'The answer to "How much of the roll circumference do the sprays wet?" must be more than 0 '
     'and at most 360 °.'),
    ('foil_mill', 'causes', {'closure_mu_b': -1.0}, 'closure_mu_b',
     'Placeholder friction law: boundary friction must be more than 0.'),
    ('foil_mill', 'causes', {'closure_mu_b': 1e-6}, 'closure_mu_v',
     'Placeholder friction law: film friction must not be more than "Placeholder friction law: '
     'boundary friction".'),
    ('foil_mill', 'causes', {'closure_lambda0': 1e6}, 'closure_lambda0',
     'Placeholder friction law: transition film ratio must be at most 100.'),
    ('foil_mill', 'causes', {'oil_conductivity': 1e6}, 'oil_conductivity',
     'Oil thermal conductivity must be at most 10 W/(m·K).'),
    ('foil_mill', 'causes', {'entry_misalignment': -1.0}, 'entry_misalignment',
     'Entry side: misalignment of the roller before the mill must be from 0 to 100 mm/m.'),
    ('foil_mill', 'causes', {'coil_hold_temperature': 1e6}, 'coil_hold_temperature',
     'Temperature of the coil after rolling must be from -23.15 to 326.85 °C.'),
    ('foil_mill', 'causes', {'ml_width_range': [3.0, 1.0]}, 'ml_width_range',
     '"Strip width: narrowest and widest the mill rolls": enter two different numbers, the '
     'lowest first, both more than 0.'),
    ('foil_mill', 'causes', {'ml_unwind_range': [3.0, 1.0]}, 'ml_unwind_range',
     '"Unwind reel: lowest and highest steady tension": enter two different numbers, the lowest '
     'first, neither negative.'),
    ('foil_mill', 'causes', {'ml_tilt_range': [3.0, 1.0]}, 'ml_tilt_range',
     '"Tilt: smallest and largest screw position difference": enter two different numbers, the '
     'lowest first.'),
    ('foil_mill', 'causes', {'core_stiffness': 1.0}, 'stack_law_kind',
     'To use the coil build-up, also answer: How stiff a stack of your foil is (from a press '
     'test).'),
    ('foil_mill', 'causes', {'thickness_class': 'x'}, 'product',
     'Choose the product: the limits come from it.'),
    ('example_battery_foil', 'causes', {'step_test_nozzles': [0.0]}, 'step_test_nozzles',
     '"A test you ran: the nozzles of the spray zone you closed": nozzle numbers are whole '
     'numbers from 1.'),
    ('example_battery_foil', 'causes', {'shapemeter_zone_count': -1.0}, 'shapemeter_zone_count',
     'The answer to "How many zones does it have?" must be a whole number from 1 to 400.'),
    ('example_battery_foil', 'causes', {'shapemeter_edge_zone_width': -1.0},
     'shapemeter_edge_zone_width',
     'Narrower zones at the strip edges: their width must be more than 0 and at most "How wide '
     'is one measuring zone of your flatness roll".'),
    ('example_battery_foil', 'causes', {'shapemeter_edge_zone_width': 1e-6},
     'shapemeter_edge_zone_count',
     'Narrower zones at the strip edges: how many at each side must be a whole number, at most '
     'half of "How many zones does it have"; 0 without "Narrower zones at the strip edges: '
     'their width", at least 1 with it.'),
    ('example_battery_foil', 'causes', {'shapemeter_spreading': -1.0}, 'shapemeter_spreading',
     'Share of a zone\'s signal that spreads to each neighbour must be from 0 to 25 %.'),
    ('example_battery_foil', 'causes', {'step_test_nozzles': [1e9]}, 'step_test_nozzles',
     '"A test you ran: the nozzles of the spray zone you closed": the nozzles are numbered from '
     '1 to 28.'),
    ('example_setup_check', 'causes', {'rd_entry_motor_inertia': 5.0}, 'rd_entry_motor_inertia',
     '"Unwind reel: motor inertia" and "Entry reel: motor and mandrel inertia" differ. Give the '
     'same value in both, or leave one empty.'),
    ('example_setup_check', 'causes', {'rd_exit_motor_inertia': 5.0}, 'rd_exit_motor_inertia',
     '"Rewind reel: motor inertia" differs from the value your starting point gives for it '
     'elsewhere. Give that value, or leave it empty.'),
    ('example_setup_check', 'causes', {'ripple_pitches': [-1.0]}, 'ripple_pitches',
     'Gauge ripple pitches you measured must be more than 0 and at most 20000 mm.'),
    ('example_setup_check', 'causes', {'reel_motor_inertia': -1.0}, 'reel_motor_inertia',
     'Entry reel: motor and mandrel inertia must be more than 0 and at most 100000 kg·m².'),
    ('example_setup_check', 'causes', {'strip_centre': -1.0}, 'strip_centre',
     '"Strip centre on the barrel": both strip edges must stay on the shorter roll barrel '
     '(1500 mm long).'),
    ('foil_mill', 'causes', {'coil_hold_time': 0.0}, 'coil_hold_temperature',
     'To use "How long the coil stays at that temperature", also answer: Temperature of the coil '
     'after rolling.'),
    ('example_mill_data', 'causes', {'rs_work_camber': 'roll_ground_profile'}, 'roll_profile_scan',
     'To use the measured roll profile of the grinder report (under "A roll grinder report"), '
     'also answer: Measured roll profile from the grinder.'),
    ('example_mill_data', 'causes', {'rs_entry_profile': 'from_entry_crown'}, 'entry_crown',
     'To use the entry strip crown I gave under "What are you rolling?", also answer: Entry '
     'strip crown.'),
    # a limit is shown rounded into its range (1e8 s is 27777.78 h)
    ('foil_mill', 'causes', {'coil_hold_time': -1.0}, 'coil_hold_time',
     'How long the coil stays at that temperature must be from 0 to 27777.7 h.'),
    ('example_mill_data', 'causes', {'rs_backup_barrel': 1e-6}, 'rs_backup_barrel',
     'The strip (1200 mm) is wider than a roll barrel. "Work-roll barrel length" and "Backup '
     'roll barrel length" must be at least the strip width.'),
    # second audit: the field named once, no lead-in; the engine's own "what to do" is the tail
    ('foil_mill', 'causes', {'ml_max_force': -1.0}, 'ml_max_force',
     'Largest rolling force of the mill must be more than 0: a limit of zero would make every '
     'pass fail; leave it empty if it is not known.'),
    # a field of a list by its own name
    ('foil_mill', 'causes', {'ml_drive_power': [{'roll_surface_speed_m_s': -1501.0,
                                                 'max_motor_power_w': 650.0}]}, 'ml_drive_power',
     '"Main drive power against roll speed: Up to roll speed" must not be negative.'),
    ('example_mill_data', 'causes', {'rs_entry_wedge': 1e6}, 'rs_entry_wedge',
     'Wedge of the incoming strip must be within ±0.2 times the entry gauge (±0.01 mm; entry '
     'thickness at the far strip edge minus the near edge).'),
    ('foil_mill', 'causes', {'nozzle_pattern_width': -1.0}, 'nozzle_pattern_width',
     'Pattern width along the roll at the nozzle\'s distance must be more than 0 and at most '
     '5000 mm.'),
    ('foil_mill', 'causes', dict(REEL, reel_regulator='none', reel_coil_radius=1e-6),
     'reel_coil_radius',
     'Entry coil: diameter at the start must be at least "Entry coil: core diameter".'),
    # the question's own range, in its unit (a guard against 0 said as "more than 0")
    ('foil_mill', 'causes', {'band_width': 1e6}, 'band_width',
     'The answer to "How wide is one band across the strip?" must be at most 10000 mm.'),
    ('foil_mill', 'causes', {'ac_compensation_error': -1.0}, 'ac_compensation_error',
     'Both reels: tension error left by the inertia compensation while the speed changes must be '
     'from 0 to 100 %.'),
]


class SweepTest(unittest.TestCase):
    """Item 4: each message is said under its question, in its words and unit."""

    def test_each_reaches_the_page_in_plain_words(self):
        for pid, way, values, qid, text in SWEEP:
            with self.subTest(values=values):
                got = check(pid, way, **values)
                self.assertEqual(got, (qid, bpl.QUESTION_BY_ID[qid].step, text))
                self.assertIsNone(RAW.search(text), text)
                for word in bpl.FORBIDDEN:
                    self.assertNotIn(word.lower(), text.lower())

    def test_a_name_with_a_comma_is_quoted_and_a_large_limit_is_in_digits(self):
        # the sentence would run on after the comma; 1e9 is written out
        self.assertEqual(check('example_along_coil', 'setup', ac_coil_mass=-1.0), (
            'ac_coil_mass', 'mill',
            '"Weight of a full entry coil, from the scale" must be more than 0.'))
        self.assertEqual(
            check(strip_temperature_scan=[{'position': -1.0, 'temperature': 80.0}]), (
                'strip_temperature_scan', 'mill',
                '"Strip temperature across the width, measured after the roll gap" must be at '
                'least 3 strictly increasing positions on the barrel.'))
        self.assertEqual(check(interface_conductance=-1.0), (
            'interface_conductance', 'mill',
            'Heat-transfer coefficient between strip and work roll in the roll gap must be from '
            '1000 to 1000000000 W/(m²·K).'))

    def test_the_thickness_class_names_the_classes_in_words(self):
        q, step, text = check('foil_mill', 'setup', thickness_class='x')
        self.assertEqual((q, step), ('thickness_class', bpl.QUESTION_BY_ID[q].step))
        self.assertTrue(text.startswith('"Thickness tolerance class on the order": write the '
                                        'words of one class of the product: "'), text)
        self.assertNotIn("['", text)
        self.assertNotIn('setup_check', text)

    def test_the_coil_gap_is_asked_with_the_coil_cooling(self):
        got = check(stack_law_kind='constant', stack_modulus=50.0, coil_surface_htc=10.0,
                    coil_ambient=25.0, strip_conductivity=220.0, coil_gap_medium='oil')
        self.assertEqual(got, ('coil_gap', 'mill',
                               'To use the coil cooling, also answer: Gap between the laps.'))

    def test_the_generic_fallback_stays(self):
        # second audit: a message that starts with the field names it once, with no lead-in
        out = bpl.plain_error(ValueError('pass.width_m must be a finite number'))
        self.assertEqual((out['question'], out['text']), ('strip_width',
                                                         'Strip width must be a number.'))
        # one that does not keeps the longer form, naming the question first
        out = bpl.plain_error(ValueError('the strip of pass.width_m is not rolled'))
        self.assertEqual((out['question'], out['text']), (
            'strip_width', 'The answer to "Strip width" is not accepted: the strip of "Strip '
            'width" is not rolled. Check the value and its unit, or set it back to "Don\'t '
            'know".'))
        out = bpl.plain_error(ValueError('something the tool cannot place'))
        self.assertEqual((out['question'], out['step']), (None, None))
        self.assertTrue(out['text'].startswith('The inputs are not accepted: '))
        # the fallback leaves no code words
        out = bpl.plain_error(ValueError(
            'mill_limits.spool_diameters_m must be a list of 1 to 6 positive diameters or null'))
        self.assertNotIn('null', out['text'])
        self.assertNotIn('list', out['text'])

    def test_counts_are_unchanged(self):
        # issue 95 added the four history questions to step 1 (31 -> 35), its rank 2 the kind of
        # fault and the seven questions of holes and edge faults (35 -> 43),
        # its rank 6 ten of the coil, thickness and scratches (43 -> 53),
        # its rank 8 thirteen of spots, wrinkles, the matt side and after annealing (53 -> 66)
        # issue 101 seven of line marks, bright spots and laps that stick (66 -> 73)
        self.assertEqual(len([q for q in bpl.QUESTIONS if q.step == 'see']), 73)
        self.assertEqual(len([q for q in bpl.QUESTIONS if q.step == 'rolling']), 44)
        self.assertEqual(len([q for q in bpl.QUESTIONS if q.step == 'mill'
                              and q.id not in bpl.SETUP_ONLY_IDS]), 232)    # issue 95: +3, +2
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)


if __name__ == '__main__':
    unittest.main()
