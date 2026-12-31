"""The plant-facing side of SPEC23 packages 1 to 10 in the band app (SPEC23 package 11): the two
new input groups ("The mill's data sheet", "Roll drawings and grinding"), the questions added to
existing groups, the three cards (mill limits, the roll model at both feedback levels, the
recipe rules), the oil-supply bound of a header of rows on the hot-stripe card, the drawings of
the spray rows and the roll outline, the quick profile of the roll model, and a run with the mill
limits and the roll model that is stored and reopened. Software verification only.
"""
import copy
import json
import re
import unittest

from physicroll import band_plain as bpl
from physicroll import band_width as bw
from physicroll import spray_rows as srw
from tests import before_a12
from tests.test_band_app import ROOT, ServerCase
from tests.test_band_plain import (artifact, engine_token_problems, glossary_problems,
                                   preset)

FORBIDDEN_EXTRA = ('validated', 'predicts pinholes', 'the mill cannot')

NEW_GROUPS = ('mill_data_sheet', 'roll_drawings')
OLD_GROUPS = ('flatness_roll', 'thickness_gauge', 'temperature_scan', 'grinder_report',
              'pass_records', 'oil_data', 'sprays', 'flatness_control', 'coil', 'alignment',
              'gauge_control', 'model_choices')
IN_EXISTING = {'spray_rows': 'sprays', 'bending_in_loop': 'flatness_control',
               'coil_hold_temperature': 'coil', 'coil_hold_time': 'coil',
               'pinhole_standard': 'coil', 'pinhole_grade': 'coil',
               'lateral_flow_beta': 'oil_data', 'entry_tension_feedback': 'model_choices'}
PHASE3A_IDS = tuple(q.id for q in bpl.PHASE3A_QUESTIONS)


def demo():
    # the page's cards on the demo's result before SPEC29 A12, whose numbers are pinned here
    return before_a12.result('mill-data-demo')


def summary():
    return bpl.plain_summary(demo())


def card(s, cid):
    return next(c for c in s['addon_cards'] if c['id'] == cid)


class QuestionTableTest(unittest.TestCase):
    def test_two_new_groups_and_questions_in_existing_groups(self):
        ids = [g[0] for g in bpl.ADDON_GROUPS]
        self.assertEqual(sorted(set(ids) - set(OLD_GROUPS)), sorted(NEW_GROUPS))
        for qid in PHASE3A_IDS:
            q = bpl.QUESTION_BY_ID[qid]
            g = bpl.ADDON_BY_QUESTION[qid]
            self.assertEqual(g, IN_EXISTING.get(qid, g))
            if qid not in IN_EXISTING:
                self.assertIn(g, NEW_GROUPS, qid)
            # optional, never ask-first, never preset (no default filled in; no trust change)
            self.assertFalse(q.ask_first, qid)
            self.assertEqual(q.unknown, 'null', qid)
            self.assertFalse(q.origin_tracked, qid)
            self.assertTrue(q.wording.strip() and q.help.strip(), qid)
            if q.kind in ('number', 'numbers'):
                self.assertIn(q.unit, bpl.UNITS, qid)
            for w in bpl.FORBIDDEN + FORBIDDEN_EXTRA:
                self.assertNotIn(w, (q.wording + ' ' + q.full_help).lower(), qid)
        n = sum(len(g[3]) for g in bpl.ADDON_GROUPS)
        self.assertEqual(len(set(q for g in bpl.ADDON_GROUPS for q in g[3])), n)

    def test_required_drawing_values_say_where_to_look(self):
        for qid in ('rs_bearing_centres', 'rs_bending_centres'):
            h = bpl.QUESTION_BY_ID[qid].full_help
            self.assertIn('drawing', h)
            self.assertIn('No typical value is filled in', h)
        for qid in bpl.ADDON_QUESTIONS['mill_data_sheet']:
            self.assertIn('data sheet', bpl.QUESTION_BY_ID[qid].help, qid)
        self.assertIn('grinding sheet', bpl.QUESTION_BY_ID['rs_work_crown'].help)
        self.assertIn('spray bar drawing', bpl.QUESTION_BY_ID['spray_rows'].help)
        self.assertIn('kgf', bpl.QUESTION_BY_ID['ml_unwind_range'].full_help)
        self.assertIn('either', bpl.QUESTION_BY_ID['ml_max_roll_speed'].full_help)

    def test_unit_round_trips(self):
        for unit, shown, si in (('kn_per_chock', 250.0, 250e3), ('um_radius', 12.5, 12.5e-6),
                                ('m_min', 1500.0, 25.0), ('n', 1875.0, 1875.0),
                                ('kw', 650.0, 650e3), ('h', 2.0, 7200.0),
                                ('mm_from_centre', 575.0, 0.575)):
            with self.subTest(unit=unit):
                self.assertAlmostEqual(bpl.to_si(shown, unit), si, places=12)
                self.assertEqual(bpl.from_si(bpl.to_si(shown, unit), unit), shown)


class AnswersTest(unittest.TestCase):
    def test_new_example_round_trips_and_keeps_the_scenario(self):
        p = preset('example_mill_data')
        scen = json.loads((ROOT / 'scenarios' / 'band_diagnosis_mill_data.json').read_text())
        self.assertEqual(p['case']['mill_limits']['max_separating_force_n'],
                         scen['mill_limits']['max_separating_force_n'])
        a = bpl.answers_from_case(p['case'])
        self.assertEqual(a['values']['ml_unwind_range'], [1125.0, 4355.0])
        self.assertEqual(a['values']['rs_bearing_centres'], 2200.0)
        c = bpl.case_from_answers(a, p)
        for k in ('mill_limits', 'recipe_checks', 'width_model'):
            self.assertEqual(c[k], p['case'][k], k)
        # every other starting point is unchanged: no new section appears
        for pid in ('foil_mill', 'example_battery_foil'):
            q = preset(pid)
            c = bpl.case_from_answers(bpl.answers_from_case(q['case']), q)
            self.assertIsNone(c.get('mill_limits'))
            self.assertIsNone(c['width_model'].get('roll_stack'))

    def test_list_and_choice_questions_round_trip(self):
        p = preset('foil_mill')
        vals = {'ml_drive_power': [{'roll_surface_speed_m_s': 900.0, 'max_motor_power_w': 500.0},
                                   {'roll_surface_speed_m_s': 1500.0,
                                    'max_motor_power_w': 650.0}],
                'ml_rewind_range': [1875.0, 2485.0], 'ml_spools': [300.0, 500.0],
                'rs_bearing_centres': 2200.0, 'rs_bending_centres': 2000.0,
                'rs_work_camber': 'parabolic', 'rs_work_crown': 10.0, 'rs_backup_crown': 5.0,
                'rs_held': 'screw_position', 'rs_entry_profile': 'parabolic',
                'rs_entry_crown': 1.0,
                'rs_entry_flatness': [{'x_m': 0.0, 'i_units': 0.0},
                                      {'x_m': 600.0, 'i_units': 10.0}],
                're_end_loss': 50.0, 're_edge_heaters': [{'start_m': 10.0, 'end_m': 100.0,
                                                          'power_w': 2.0}],
                'spray_rows': [{'role': 'basic', 'flow_share': 30.0,
                                'stays_on_when_zone_closes': 'by_role',
                                'coolant_temperature_k': None},
                               {'role': 'selective', 'flow_share': 70.0,
                                'stays_on_when_zone_closes': 'no',
                                'coolant_temperature_k': 45.0}],
                'coil_hold_temperature': 85.0, 'coil_hold_time': 24.0,
                'pinhole_grade': 'high', 'lateral_flow_beta': 0.05,
                'entry_tension_feedback': True}
        c = bpl.case_from_answers({'values': vals}, p)
        self.assertEqual(c['mill_limits']['main_drive_power_curve'][1],
                         {'roll_surface_speed_m_s': 25.0, 'max_motor_power_w': 650e3})
        rs = c['width_model']['roll_stack']
        self.assertEqual(rs['work_roll_ground_camber'],
                         {'form': 'parabolic', 'radius_amplitude_m': 1e-5})
        self.assertEqual(rs['backup_roll_ground_camber']['form'], 'parabolic')
        self.assertEqual(rs['entry_flatness_i_units'], {'x_m': [0.0, 0.6],
                                                        'i_units': [0.0, 10.0]})
        self.assertEqual(c['width_model']['spray_rows']['rows'][1]['flow_share'], 0.7)
        self.assertAlmostEqual(c['recipe_checks']['hold_time_s'], 86400.0)
        back = bpl.answers_from_case(c)['values']
        for k, v in vals.items():
            self.assertEqual(back[k], v, k)
        # "Don't know" of the whole group: no section is described
        c0 = bpl.case_from_answers({'values': {}}, p)
        self.assertIsNone(c0['width_model'].get('roll_stack'))
        self.assertIsNone(c0['width_model'].get('spray_rows'))
        self.assertIsNone(c0['width_model'].get('roll_ends'))

    def test_required_values_are_asked_not_filled_in(self):
        p = preset('foil_mill')
        for vals, qid in (({'rs_bending_in_use': 50.0}, 'rs_bearing_centres'),
                          ({'rs_bearing_centres': 2200.0, 'rs_bending_centres': 2000.0,
                            'rs_work_camber': 'parabolic'}, 'rs_work_crown'),
                          ({'ml_unwind_range': [1125.0]}, 'ml_unwind_range'),
                          ({'spray_rows': [{'role': 'basic', 'flow_share': 30.0,
                                            'stays_on_when_zone_closes': 'by_role',
                                            'coolant_temperature_k': None}]}, 'spray_rows'),
                          ({'entry_tension_feedback': True}, 'rs_bearing_centres')):
            with self.subTest(vals=vals):
                with self.assertRaises(ValueError) as cm:
                    bpl.case_from_answers({'values': vals}, p)
                err = bpl.plain_error(cm.exception)
                self.assertEqual(err['question'], qid)
                self.assertEqual(engine_token_problems([('error', err['text'])]), [])

    def test_bender_in_the_loop_names_what_it_needs(self):
        p = preset('example_battery_foil')
        a = bpl.answers_from_case(p['case'])
        a['values']['bending_in_loop'] = True
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, p)
        err = bpl.plain_error(cm.exception)
        self.assertEqual(err['question'], 'bending_in_loop')
        self.assertIn('Roll drawings and grinding', err['text'])
        self.assertIn('the bending range', err['text'])

    def test_rows_with_nozzle_marks_are_refused_in_plain_words(self):
        p = preset('example_mill_data')            # nozzle 11 marked weak, a valve event
        a = bpl.answers_from_case(p['case'])
        a['values']['spray_rows'] = [
            {'role': 'basic', 'flow_share': 30.0, 'stays_on_when_zone_closes': 'by_role',
             'coolant_temperature_k': None},
            {'role': 'selective', 'flow_share': 70.0, 'stays_on_when_zone_closes': 'by_role',
             'coolant_temperature_k': None}]
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, p)
        self.assertIn('More than one spray row cannot be used with', str(cm.exception))


class StatusAndDrawingTest(unittest.TestCase):
    def test_group_lines(self):
        st = bpl.addon_status(preset('example_mill_data')['case'])
        self.assertEqual(st['mill_data_sheet']['summary'], '8 limits entered')
        self.assertTrue(st['roll_drawings']['summary'].startswith('bearings 2200 mm'))
        self.assertIn('product rules', st['coil']['summary'])
        st0 = bpl.addon_status(preset('foil_mill')['case'])
        for g in NEW_GROUPS:
            self.assertEqual(st0[g], {'filled': False, 'summary': 'not filled in', 'needs': []})

    def test_spray_rows_drawn_as_simulated(self):
        """Every row is drawn at the nozzles the engine lays out for it, also after the pitch
        of the header changes (the edit sequence of the drawing test)."""
        p = preset('foil_mill')
        rows = [{'role': 'basic', 'flow_share': 25.0, 'stays_on_when_zone_closes': 'by_role',
                 'coolant_temperature_k': None},
                {'role': 'selective', 'flow_share': 75.0, 'stays_on_when_zone_closes': 'by_role',
                 'coolant_temperature_k': None}]
        for extra in ({}, {'nozzle_pitch': 60.0}, {'barrel_length': 1700.0}):
            vals = dict({'spray_rows': rows}, **extra)
            c = bpl.case_from_answers({'values': vals}, p)
            d = bpl.drawing_model(c, p)['spray_rows']
            wn = bw.validate_width_model(c['width_model'], c['pass'])
            lay = srw.layout(wn['spray_rows'], wn['spray_header'],
                             wn['roll']['barrel_length_m'])
            flat = [x for r in d['rows'] for x in r['positions_m']]
            self.assertEqual([len(r['positions_m']) for r in d['rows']], lay['counts'])
            self.assertEqual(flat, list(bw.spray_layout(c)['nozzle_positions_m']))
            self.assertEqual([r['flow_share'] for r in d['rows']], [0.25, 0.75])

    def test_roll_outline(self):
        o = bpl.drawing_model(preset('example_mill_data')['case'])['roll_outline']
        self.assertEqual((o['bearing_centres_m'], o['bending_centres_m'], o['work_barrel_m']),
                         (2.2, 2.0, 1.5))
        self.assertIsNone(bpl.drawing_model(preset('foil_mill')['case'])['roll_outline'])

    def test_quick_profile_slices(self):
        case, left = bpl.apply_profile(preset('example_mill_data')['case'], 'quick')
        self.assertEqual(case['width_model']['roll_stack']['numerics'],
                         bpl.QUICK_STACK_NUMERICS)
        self.assertIn(bpl.PROFILES['quick']['left_out'][6], left)
        mine = copy.deepcopy(preset('example_mill_data')['case'])
        mine['width_model']['roll_stack']['numerics'] = dict(bpl.QUICK_STACK_NUMERICS,
                                                             body_slice_m=0.03)
        case, left = bpl.apply_profile(mine, 'quick')
        self.assertEqual(case['width_model']['roll_stack']['numerics']['body_slice_m'], 0.03)
        self.assertNotIn(bpl.PROFILES['quick']['left_out'][6], left)
        case, left = bpl.apply_profile(preset('foil_mill')['case'], 'quick')
        self.assertNotIn(bpl.PROFILES['quick']['left_out'][6], left)


class CardsTest(unittest.TestCase):
    def test_three_cards_on_the_demo(self):
        s = summary()
        ids = [c['id'] for c in s['addon_cards']]
        for cid, group in (('milllimits', 'mill_data_sheet'), ('rollstack', 'roll_drawings'),
                           ('recipe', 'coil')):
            self.assertIn(cid, ids)
            c = card(s, cid)
            self.assertEqual(c['group'], group)
            self.assertTrue(c['takeaway'] and c['how_to_read'] and c['caveat'] and c['chart'])
            self.assertIn(group, [x['group'] for x in s['addon_sections']])
            texts = [(cid, t) for t in [c['takeaway'], c['how_to_read'], c['caveat']]
                     + c['details'] + c['text_alternative']]
            self.assertEqual(engine_token_problems(texts), [], cid)
            self.assertEqual(glossary_problems(texts), [], cid)
            for _, t in texts:
                low = t.lower()
                for w in bpl.FORBIDDEN + FORBIDDEN_EXTRA + ('n/a', 'none', 'null', 'nan',
                                                            'undefined'):
                    self.assertIsNone(re.search(r'\b' + re.escape(w) + r'\b', low), (cid, w))

    def test_mill_limits_numbers_are_the_results(self):
        r = demo()
        v = summary()['mill_limits_view']
        self.assertTrue(v['text'].startswith('9 of the 41 checked values lie outside'))
        self.assertIn('5670 N', v['text'])            # S1 rewind tension of the result
        self.assertIn('2485 N', v['text'])            # the entered maximum
        cols = [c['id'] for c in v['columns']]
        self.assertEqual(cols, ['force', 'motor_power', 'roll_speed', 'unwind', 'rewind', 'screw'])
        # the schedule row F1 is the pass where the bands show: shown once, as "this pass"
        self.assertEqual(len(v['rows']), len(r['mill_limits']['passes']) - 1)
        labels = [x['label'] for x in v['rows']]
        self.assertEqual(labels.count('50 → 30 µm (this pass)'), 1)
        self.assertNotIn('50 → 30 µm', labels)
        alt2 = v['rows'][-1]['cells']
        self.assertEqual(alt2[0]['class'], 'outside')
        self.assertEqual(alt2[0]['fraction'],
                         r['mill_limits']['passes'][-1]['checks'][0]['margin_fraction'])
        screw = v['rows'][0]['cells'][-1]
        self.assertIn('if tension evens out the gauge across the width strongly', screw['tip'])
        self.assertIn('if tension evens out the gauge across the width weakly', screw['tip'])
        self.assertNotIn('pointwise', screw['tip'])
        self.assertIn('not checked, no limit entered', v['unchecked_text'].lower())
        # UX review package 6, item 2: the bending for a flat strip in the details names the
        # two estimates as the rolls card does (the report keeps the engine's level names)
        bend = next(x for x in v['case_lines'] if x.startswith('Bending for a flat strip'))
        self.assertIn('if tension evens out the gauge across the width strongly', bend)
        self.assertIn('if tension evens out the gauge across the width weakly', bend)
        self.assertIn('within for both estimates', bend)
        self.assertNotIn('level', bend)
        # item 8: a pass the roll model does not cover has its screw-load cell, with the reason
        # in its tooltip, and the page draws the dash the note under the chart promises
        other = v['rows'][1]['cells'][-1]
        self.assertEqual((other['col'], other['class']), ('screw', 'none'))
        self.assertIn('not formed for this pass', other['tip'])
        from physicroll import band_app_assets as assets
        # SPEC28 package 10 (10.6): widthBand is gone; the next function after limitsGrid is
        # chartSvg
        grid = assets.APP_JS[assets.APP_JS.index('function limitsGrid('):
                             assets.APP_JS.index('function chartSvg(')]
        self.assertIn("cell['class'] === 'not_checked' || cell['class'] === 'none'", grid)
        self.assertNotIn("if (cell['class'] === 'none') { return; }", grid)
        # package 6 fix: the column's limit line is broken behind such a dash (never "-|-"); a
        # column where every row has a value keeps one continuous line
        self.assertIn("if (yc - 9 > y0) { s += '<line class=\"tick\"", grid)
        self.assertIn("y0 = yc + 9;", grid)
        self.assertIn("if (yb > y0) { s += '<line class=\"tick\"", grid)
        self.assertNotIn("y1=\"' + (top - 4) + '\" y2=\"' + yb + '\"/>'", grid)

    def test_a_pass_is_shown_once(self):
        r = copy.deepcopy(demo())
        f1 = next(x for x in r['inputs']['schedule'] if x['label'].startswith('F1'))
        f1['exit_speed_m_s'] = 12.0                 # not the case pass any more: both kept
        v = bpl._mill_limits_view(r)
        self.assertEqual(len(v['rows']), len(r['mill_limits']['passes']))
        self.assertTrue(v['text'].startswith('10 of the 46 checked values'))
        r = copy.deepcopy(demo())                   # same inputs, a checked value differs
        p = next(x for x in r['mill_limits']['passes'] if x['label'].startswith('F1'))
        p['checks'][0]['value'] *= 1.01
        self.assertEqual(len(bpl._mill_limits_view(r)['rows']),
                         len(r['mill_limits']['passes']))

    def test_what_this_means_for_the_mill(self):
        c = card(summary(), 'rollstack')
        # the touching at the bending it was computed with, then where it stops, then the
        # bending for a flat strip and whether the rolls touch there (UX review package 6,
        # item 1: the three lines read as one consistent statement)
        self.assertEqual(c['meaning'], [
            'At the bending in use on this pass, 0 kN per chock, the work rolls touch outside '
            'the strip with 54.4 to 61.1 kN in total (both sides).',
            'The rolls stop touching above about 27.6 to 29.5 kN of bending per chock. They '
            'also stop with about 12 to 12.6 µm or more added work-roll crown (on the radius), '
            'or with a strip wider than about 1.44 m.',
            'A flat strip needs +111 to +114 kN of bending per chock; your data sheet allows '
            '−250 to +400. At that bending the rolls no longer touch.',
            'The model\'s strip edge comes out slack: outside what this linear model can say, so '
            'no edge tension is given.'])
        # a search that found nothing says so; lines without their input are left out
        r = copy.deepcopy(demo())
        for n in ('pointwise', 'kernel'):
            lv = r['width']['roll_stack']['levels'][n]
            lv['kiss_onset']['bending'].update(status='GAP_OPEN_THROUGHOUT_RANGE', value=None)
            lv['edge_tension'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True}
        m = bpl._roll_stack_view(r)['meaning']
        self.assertEqual(len(m), 3)
        self.assertEqual(m[1], 'The rolls stop touching with about 12 to 12.6 µm or more added '
                               'work-roll crown (on the radius). They also stop with a strip '
                               'wider than about 1.44 m. No bending in the range searched '
                               '(-250 to 400 kN per chock) makes them touch.')
        # no bending where the touching stops: nothing said about the touching at the flat
        # strip's bending
        self.assertTrue(m[2].endswith('your data sheet allows −250 to +400.'), m[2])

    def test_the_kiss_line_names_the_bending_it_holds_at(self):
        """UX review package 6, item 1: the bending of the kiss figure is the result's own (the
        state's ``bending_n_per_chock``, else the section's bending in use), never assumed."""
        r = copy.deepcopy(demo())
        rs_ = r['width']['roll_stack']
        for n in ('pointwise', 'kernel'):
            rs_['levels'][n]['base']['bending_n_per_chock'] = 20e3
        m = bpl._roll_stack_view(r)['meaning']
        self.assertTrue(m[0].startswith('At the bending in use on this pass, +20 kN per chock, '
                                        'the work rolls touch outside the strip with '), m[0])
        # the result does not hold it: the line says nothing about the bending
        for n in ('pointwise', 'kernel'):
            rs_['levels'][n]['base']['bending_n_per_chock'] = None
        rs_.pop('bending_in_use_n_per_chock', None)
        m = bpl._roll_stack_view(r)['meaning']
        self.assertTrue(m[0].startswith('The work rolls touch outside the strip with '), m[0])
        self.assertNotIn('bending in use', ' '.join(m))
        # the section's value stands in for a state that does not carry its own
        rs_['bending_in_use_n_per_chock'] = -15e3
        self.assertTrue(bpl._roll_stack_view(r)['meaning'][0].startswith(
            'At the bending in use on this pass, −15 kN per chock, '))

    def test_the_flat_strip_line_says_whether_the_rolls_touch_there(self):
        r = copy.deepcopy(demo())
        for n in ('pointwise', 'kernel'):           # the touching stops above the flat bending
            on = r['width']['roll_stack']['levels'][n]['kiss_onset']['bending']
            on['value'] = 200e3
        m = bpl._roll_stack_view(r)['meaning']
        self.assertTrue(m[2].endswith(' At that bending the rolls still touch.'), m[2])
        # the two levels disagree: nothing said
        r['width']['roll_stack']['levels']['kernel']['kiss_onset']['bending']['value'] = 50e3
        m = bpl._roll_stack_view(r)['meaning']
        self.assertNotIn('At that bending', ' '.join(m))

    def test_plain_level_names_follow_the_feedback(self):
        s = summary()
        c = card(s, 'rollstack')
        labels = [x['label'] for x in c['chart']['series']]
        self.assertEqual(labels, ['if tension evens out the gauge across the width strongly',
                                  'if only weakly'])
        for t in [c['takeaway']] + c['meaning'] + c['text_alternative'] + labels:
            self.assertNotIn('pointwise', t)
            self.assertNotIn('kernel', t)
        r = copy.deepcopy(demo())
        lv = r['width']['roll_stack']['levels']
        lv['pointwise']['feedback_stiffness_per_width_pa'], \
            lv['kernel']['feedback_stiffness_per_width_pa'] = (
                lv['kernel']['feedback_stiffness_per_width_pa'],
                lv['pointwise']['feedback_stiffness_per_width_pa'])
        names = {x['id']: x['label'] for x in bpl._roll_stack_view(r)['series']}
        self.assertEqual(names['kernel'], 'if strip tension acts strongly on the gauge')

    def test_full_length_case_gives_its_numbers_in_words(self):
        r = copy.deepcopy(demo())
        rs_ = r['width']['roll_stack']
        rs_['full_length_inputs'].update(model_used='full', screw_position_difference_m=10e-6)
        for k, n in enumerate(('pointwise', 'kernel')):
            rs_['levels'][n]['full_length'] = {
                'status': 'COMPUTED', 'not_supplied': False,
                'state': {'status': 'CONVERGED', 'crown_25_mm_near_m': (1 + k) * 1e-7,
                          'crown_25_mm_far_m': (2 + k) * 1e-7, 'kiss_force_n': 50e3 + k * 5e3,
                          'kiss_force_near_side_n': 30e3, 'kiss_force_far_side_n': 20e3 + k * 5e3},
                'tilt_for_level_strip': {'status': 'FOUND',
                                         'screw_position_difference_m': -4e-6 - k * 1e-6}}
        v = bpl._roll_stack_view(r)
        self.assertEqual(v['series'], [])
        self.assertIn('between 0.1 and 0.3 µm thicker than 25 mm from the edge at the two strip '
                      'edges', v['text'])
        self.assertIn('50 to 55 kN', v['text'])
        self.assertIn('A tilt of −5 to −4 µm', ' '.join(v['meaning']))
        c = bpl._phase3a_cards({'roll_stack_view': v}, {})[0]
        self.assertIsNone(c['chart'])
        self.assertIn('words only', ' '.join(c['details']))
        rs_['levels']['pointwise'].update(status='FULL_LENGTH_ONLY')
        rs_['levels']['pointwise'].pop('base')
        self.assertTrue(bpl._roll_stack_view(r)['available'])

    def test_roll_stack_both_levels_always_together(self):
        r = demo()
        s = summary()
        v = s['roll_stack_view']
        lv = r['width']['roll_stack']['levels']
        c = card(s, 'rollstack')
        self.assertTrue(c['takeaway'].startswith('The gauge at the strip centre is '))
        self.assertIn('Depending on how strongly strip tension acts', ' '.join(c['details']))
        self.assertIn(bpl._res(lv['pointwise']['base']['crown_25_mm_m'] * 1e6, bpl.STEP_UM_GAUGE),
                      c['takeaway'])
        self.assertIn(bpl._res(lv['kernel']['base']['crown_25_mm_m'] * 1e6, bpl.STEP_UM_GAUGE),
                      c['takeaway'])
        self.assertIn('roll kiss', ' '.join(c['details']))
        joined = ' '.join(c['details'])
        for n in ('pointwise', 'kernel'):
            self.assertIn(f'{n} level', joined)
        self.assertIn('slack', v['edge_text'])
        self.assertIn('outside what this linear model can say', v['edge_text'])
        self.assertNotIn('MPa', v['edge_text'])
        self.assertIn('heredity', joined)
        ch = c['chart']
        self.assertEqual([x['id'] for x in ch['series']], ['pointwise', 'kernel'])
        prof = lv['pointwise']['base']['profile']
        on = [h * 1e6 for h, o in zip(prof['exit_gauge_m'], prof['on_strip']) if o]
        self.assertEqual(sorted(set(ch['series'][0]['values'])), sorted(set(on)))
        self.assertAlmostEqual(min(ch['series'][0]['z_m']), ch['strip_start_m'], delta=0.03)

    def test_one_level_missing_is_said(self):
        r = copy.deepcopy(demo())
        r['width']['roll_stack']['levels']['kernel'] = {'status': 'NOT_DEFINED',
                                                        'reason': 'the kernel is not defined'}
        v = bpl._roll_stack_view(r)
        self.assertIn('could not be formed', v['text'])
        self.assertIn('The other estimate of the roll model could not be formed', v['text'])

    def test_loop_bending_indicative(self):
        r = copy.deepcopy(demo())
        r['width']['flatness_control'] = {'bending': {
            'status': 'ACTUATOR_ON', 'bending_end_n_per_chock': 120e3,
            'other_level': {'weighted_ratio_to_used': 1.4},
            'tangent_check': {'status': 'ABOVE_THRESHOLD', 'miss_fraction': 0.23}}}
        d = ' '.join(bpl._roll_stack_view(r)['details'])
        self.assertIn('Indicative only', d)
        self.assertIn('pointwise level', d)
        self.assertIn('1.4 times', d)

    def test_recipe_with_a_coil_temperature(self):
        r = copy.deepcopy(demo())
        so = r['recipe_checks']['softening']
        so['coil_temperature']['value_k'] = 368.15
        so['battery_90_c']['status'] = 'ABOVE_90_C_ELONGATION_DECAY_REPORTED'
        so['onset']['status'] = 'BELOW_PUBLISHED_SOFTENING_ONSET'
        v = bpl._recipe_view(r)
        self.assertEqual(v['text'], 'The coil at 95 °C lies above the 90 °C line of battery '
                                    'foil and below the published softening onset.')
        self.assertIn('pinholes', v['other_text'])
        c = bpl._phase3a_cards({'recipe_view': v}, {})[0]
        self.assertEqual(c['chart']['rows'][0]['points'][0]['value'], 95.0)
        self.assertEqual([x['value'] for x in c['chart']['references']], [90.0, 220.0])

    def test_partial_results_keep_the_views_unavailable(self):
        for k in ('mill_limits', 'recipe_checks'):
            r = copy.deepcopy(demo())
            r[k] = {'status': 'NOT_SUPPLIED', 'not_supplied': True, 'reason': 'absent'}
            self.assertFalse(bpl.plain_summary(r)[{'mill_limits': 'mill_limits_view',
                                                   'recipe_checks': 'recipe_view'}[k]][
                'available'])
        r = copy.deepcopy(demo())
        r['width']['roll_stack'] = {'status': 'FAILED', 'not_supplied': False,
                                    'error': 'roll_stack: singular'}
        s = bpl.plain_summary(r)
        self.assertFalse(s['roll_stack_view']['available'])
        self.assertNotIn('rollstack', [c['id'] for c in s['addon_cards']])
        b = bpl.plain_summary(artifact('battery-foil-demo'))
        for k in ('mill_limits_view', 'roll_stack_view', 'recipe_view'):
            self.assertFalse(b[k]['available'], k)

    def test_hot_stripe_oil_supply_of_a_header_of_rows(self):
        r = copy.deepcopy(artifact('battery-foil-demo'))
        ev = next(e for e in r['width']['local_sources']['events']
                  if (e.get('net_bounds_i_units') or {}).get('at_20_s'))
        nb = ev['net_bounds_i_units']['at_20_s']
        nb['held_i_units'], nb['following_valves_i_units'] = 21.4, -9.3
        ev['oil_supply_bound'] = {'chosen': 'follows_valves', 'chosen_by': 'header',
                                  'bounds': 'DIFFER',
                                  'supply_to_need_ratio_at_worst_lane': 0.29}
        v = bpl._hot_stripe_view(r)
        self.assertIn('the header\'s rows that stay on decide the oil supply, so the value with '
                      'the oil following the valves, -9.3, is taken; with the oil held as before '
                      '(the carry-over bound) it is 21.4; the rows still supplying give 0.29 '
                      'times what the film needs at the worst lane, so the two bounds differ',
                      v['text'])
        self.assertTrue(v['text'].startswith(ev['label'][0].upper()))
        self.assertIn('the net lies between', v['text'].split(':')[1])
        c = next(x for x in bpl.plain_summary(r)['addon_cards'] if x['id'] == 'hotstripe')
        row = c['chart']['rows'][0]
        self.assertEqual({p['id']: p['value'] for p in row['points']},
                         {'used': -9.3, 'other': 21.4})
        ev['oil_supply_bound'].update(bounds='COINCIDE', supply_to_need_ratio_at_worst_lane=1.2)
        self.assertIn('so the two bounds coincide', bpl._hot_stripe_view(r)['text'])

    def test_sub_headings(self):
        for gid in NEW_GROUPS:
            qs = [q for _, part in bpl.ADDON_SUBHEADINGS[gid] for q in part]
            self.assertEqual(qs, list(bpl.ADDON_QUESTIONS[gid]), gid)   # each once, in order

    def test_glossary_terms(self):
        for t in ('roll kiss', 'bending', 'tilt', 'crown', 'edge drop', 'stand load',
                  'pinhole grade', 'pointwise level', 'kernel level'):
            self.assertIn(t, bpl.GLOSSARY)


class StoredRunTest(ServerCase):
    """A run with the mill limits and the roll model is stored and reopens on its own case."""
    @staticmethod
    def engine(case):
        r = json.loads((ROOT / 'artifacts' / 'band_diagnosis'
                        / 'mill-data-demo.result.json').read_text())
        r['inputs'] = bpl.bd.validate_case(case)
        r['case_name'] = case['name']
        return r

    def test_store_and_reopen(self):
        p = preset('example_mill_data')
        a = bpl.answers_from_case(p['case'])
        a['values']['ml_max_torque'] = 2.0
        a['values']['rs_held'] = 'screw_load'
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_mill_data',
                                                         'profile': 'quick', 'answers': a})
        self.assertEqual(st, 202, out)
        done, _ = self.wait(out['id'])
        self.assertEqual(done['run']['status'], 'done', done['run'].get('error'))
        rid = out['id']
        stored = json.loads((self.tmp / rid / 'summary.json').read_text())
        self.assertTrue({'milllimits', 'rollstack', 'recipe'} <= {
            c['id'] for c in stored['addon_cards']})
        case = json.loads((self.tmp / rid / 'case.json').read_text())
        self.assertEqual(case['mill_limits']['max_torque_per_work_roll_nm'], 2000.0)
        self.assertIsNone(case['width_model']['roll_stack']['numerics'])   # quick: engine only
        st, ro = self.client.json('GET', f'/api/runs/{rid}/reopen')
        self.assertEqual(st, 200, ro)
        self.assertEqual(ro['answers']['values']['ml_max_torque'], 2.0)
        st, chk = self.client.json('POST', '/api/case/check',
                                   {'preset': ro['preset'], 'answers': ro['answers']})
        self.assertEqual(st, 200, chk)
        for k in ('mill_limits', 'width_model', 'recipe_checks'):
            self.assertEqual(chk['case'][k], case[k], k)


if __name__ == '__main__':
    unittest.main()
