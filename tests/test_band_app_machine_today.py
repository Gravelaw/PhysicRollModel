"""SPEC30 package 13: the worked example of the machine as it is (no engine run).

``scenarios/band_diagnosis_machine_today.json`` is the along-coil worked example (the battery-foil
route S1 to F2, F2 followed along its coil) with every input of SPEC30 entered: a wait of 10 h
before every pass after S1, a roll set (work rolls 270.00 / 270.04 mm, backup rolls 750 / 720 mm,
a date ground), a ground work-roll crown of 20 µm on the radius, a start after a stop of 60 min
with the sprays off, a weighed coil (packing about 0.98), one exit deflector roll and a spray
header fed at the near end with a 6.8 % pressure fall. Every added value is synthetic, not a
mill's. Checked here: the app offers it on the set-up path only (one more worked example, no new
front-page link); its name and description are short and say the values are synthetic; it opens
and round-trips through the app's answers (answers -> case -> answers) without a refusal; the
one-source rules of the roll set hold (amendment A1); and the committed artifact
(``artifacts/band_diagnosis/machine-today-demo.result.json``, made by ``band_cli``) is this
scenario's result and carries the blocks the example exists to show.
"""
import copy
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / 'scenarios' / 'band_diagnosis_machine_today.json'
ART = ROOT / 'artifacts' / 'band_diagnosis'
PID = 'example_machine_today'
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
H = 3600.0
SYNTHETIC = 'synthetic demonstration, not a mill'
_R = {}


def raw():
    return json.loads(SCENARIO.read_text(encoding='utf-8'))


def result():
    if 'r' not in _R:
        _R['r'] = json.loads((ART / 'machine-today-demo.result.json').read_text(encoding='utf-8'))
    return copy.deepcopy(_R['r'])


def words(text):
    return len(re.findall(r"[^\s]+", text))


class TheExampleInTheApp(unittest.TestCase):

    def test_offered_on_the_set_up_path_only(self):
        p = PRESETS[PID]
        self.assertEqual((p['kind'], p['way_in'], p['source_file']),
                         ('example', 'setup', 'band_diagnosis_machine_today.json'))
        self.assertTrue(p['generated_by_model'])
        self.assertEqual([e[0] for e in bpl.SETUP_EXAMPLES][-1], PID)
        self.assertEqual(len(bpl.WORKED_EXAMPLES) + len(bpl.SETUP_EXAMPLES), 11)
        # no new way in and no new front-page link
        self.assertEqual(len(bpl.WAYS_IN), 2)
        self.assertNotIn(PID, [x[0] for x in bpl.FRONT_EXAMPLES])
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = dict(PRESETS)
        meta = band_app.page_meta(store)
        info = next(x for x in meta['presets'] if x['id'] == PID)
        self.assertEqual(info['way_in'], 'setup')
        self.assertTrue(info['along_coil_asked'])
        self.assertFalse(info['sensitivity_asked'])
        self.assertNotIn(PID, [x['id'] for x in meta['front_examples']])

    def test_name_and_description_short_and_plain(self):
        p = PRESETS[PID]
        self.assertEqual(p['label'], 'Worked example: the battery-foil mill as it is')
        self.assertLessEqual(words(p['label']), 8)
        self.assertLessEqual(words(p['description']), 25)
        self.assertIn('synthetic, not a mill', p['description'])
        low = (p['label'] + ' ' + p['description']).lower()
        self.assertEqual([w for w in bpl.FORBIDDEN if w in low], [])

    def test_round_trip_through_the_answers(self):
        p = PRESETS[PID]
        ref = bd.validate_case(copy.deepcopy(p['case']))
        for way in ('setup', 'causes'):
            with self.subTest(way=way):
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = way
                band_app.RunStore.check(copy.deepcopy(a), p)          # no refusal
                case, notices, _ = band_app.RunStore.build_case(copy.deepcopy(a), p,
                                                                for_run=True)
                self.assertEqual(notices, [])
                self.assertEqual(bpl.answers_from_case(case)['values'], a['values'])
                got = bd.validate_case(copy.deepcopy(case))
                # the same case apart from the app's own words of where it was built
                same = {k for k in set(got) | set(ref) if k not in ('provenance', 'notes')
                        and got.get(k) != ref.get(k)}
                self.assertEqual(same, set())
                for prof in bpl.PROFILES:
                    c, _ = bpl.apply_profile(case, prof)
                    bd.validate_case(c)

    def test_answers_the_example_gives(self):
        v = bpl.answers_from_case(PRESETS[PID]['case'])['values']
        self.assertEqual([(x['pass'][:2], x['wait_before_s']) for x in v['bp_waits']],
                         [('S2', 10.0), ('S3', 10.0), ('F1', 10.0), ('F2', 10.0)])
        self.assertEqual((v['ac_roll_start'], v['ac_standstill'], v['ac_standstill_coolant'],
                          v['ac_coil_mass']), ('after_standstill', 60.0, 'off', 2270.0))
        self.assertEqual((v['wr_diameter'], v['bur_diameter'], v['bur_diameter_other']),
                         (270.02, 750.0, 720.0))
        self.assertEqual((v['rs_work_camber'], v['rs_work_crown']), ('parabolic', 20.0))
        self.assertEqual((v['spray_feed_end'], v['spray_feed_fall']), ('near', 6.8))
        roll = v['idle_rolls'][0]
        self.assertEqual((roll['side'], roll['diameter_m'], roll['mass_kg'], roll['form'],
                          roll['wall_m'], roll['drag_torque_n_m']),
                         ('exit', 250.0, 88.8, 'tube', 10.0, 1.0))


class TheScenario(unittest.TestCase):

    def test_one_source_for_the_roll_diameters(self):
        c = raw()
        rs = c['roll_set']
        self.assertEqual(rs['work_roll_diameters_m'], [0.27, 0.27004])
        self.assertEqual(rs['backup_roll_diameters_m'], [0.75, 0.72])
        self.assertEqual(rs['ground_on'], '2026-11-30')
        self.assertAlmostEqual(c['kinematics']['backup_roll_diameter_m'], 0.735, delta=1e-12)
        self.assertAlmostEqual(c['pass']['work_roll_radius_m'], 0.13501, delta=1e-12)
        self.assertIsNone(c['width_model']['roll_stack']['backup_roll_diameter_m'])
        self.assertEqual(c['width_model']['roll_stack']['work_roll_ground_camber'],
                         {'form': 'parabolic', 'radius_amplitude_m': 2e-05})
        feed = c['width_model']['spray_header']['feed']
        self.assertEqual((feed['end'], feed['pressure_fall_fraction']), ('near', 0.068))
        self.assertNotIn('flow_factors', c['width_model']['spray_header'])
        self.assertEqual(c['setup_check']['between_passes']['wait_before_s'],
                         {lab: 10 * H for lab in c['setup_check']['route_labels'][1:]})

    def test_every_new_value_says_synthetic(self):
        c = raw()
        ac = c['setup_check']['along_coil']
        for where, prov in (('roll_set', c['roll_set']['provenance']),
                            ('feed', c['width_model']['spray_header']['feed']['provenance']),
                            ('roll_stack', c['width_model']['roll_stack']['provenance']),
                            ('between_passes', c['setup_check']['between_passes']['provenance']),
                            ('packing', ac['packing']['provenance']),
                            ('idle_rolls', ac['idle_rolls']['provenance']),
                            ('along_coil', ac['provenance'])):
            with self.subTest(where=where):
                self.assertIn(SYNTHETIC, prov)
        self.assertTrue(c['synthetic'])
        self.assertIn('not plant data', c['provenance'])

    def test_the_along_coil_example_plus_the_new_inputs(self):
        base = json.loads((ROOT / 'scenarios' / 'band_diagnosis_along_coil.json')
                          .read_text(encoding='utf-8'))
        c = raw()
        for k in ('schedule', 'material', 'stand', 'spans', 'lubrication', 'coolant',
                  'model_options', 'observation', 'tribology', 'mill_limits'):
            self.assertEqual(c[k], base[k], k)
        self.assertEqual(c['setup_check']['route_labels'], base['setup_check']['route_labels'])


class TheCommittedResult(unittest.TestCase):

    def test_made_from_this_scenario(self):
        r = result()
        self.assertEqual(r['case_name'], 'machine_today_demo')
        # equal on every Python: the header's derived flow factors are an exactly rounded sum
        # (``spray_rows.feed_flow_factors``)
        self.assertEqual(r['inputs'], bd.validate_case(raw()))

    def test_the_blocks_it_shows(self):
        r = result()
        sc = r['setup_check']
        bp = sc['between_passes']
        # SPEC29 A12: with the computed heat share the chain is no longer exact
        self.assertEqual((bp['status'], bp['exactness']),
                         ('COMPUTED', 'ENTRY_TEMPERATURE_CHAIN_APPROXIMATE'))
        # the coil enters the last pass within its published limit and leaves it above it
        self.assertEqual([(x['limit'], x['verdict']) for x in bp['limits']],
                         [('entering_final_pass', 'WITHIN'),
                          ('entering_final_pass_hottest', 'WITHIN'),
                          ('leaving_final_pass', 'ABOVE'), ('elongation_decay_above', 'ABOVE')])
        self.assertEqual([x['label'][:2] for x in sc['full_length']['passes']],
                         ['S1', 'S2', 'S3', 'F1', 'F2'])
        self.assertEqual([m['mark'] for m in r['roll_set']['marks']],
                         [bd.BACKUP_PAIR_MARK])                       # 40 µm: a matched pair
        self.assertIs(r['width']['roll_stack']['cambers']['ground_camber']['entered'], True)
        ac = sc['along_coil']['passes']['F2 0.030->0.018 mm (plant pass 2, final)']
        self.assertIn('idle_rolls', json.dumps(ac))
        s = bpl.setup_summary(dict(r, path='setup'), r['inputs'])
        self.assertEqual(s['between_passes_view']['sentence'],
                         'F2 enters at 62.8 °C after 10 h and leaves at 91.2 °C: within the '
                         'published 75 °C going in, above the published 80 °C coming out.')
        lines = {x['pass_id']: x['line'] for x in s['setup_view']['one_sided']['passes']}
        self.assertEqual(sorted(lines), ['F1', 'F2', 'S1', 'S2', 'S3'])
        self.assertEqual(lines['F2'], 'One-sided part, not in these rows: tilt for a level '
                                      'strip 0.8 µm; the rolls touch with 159 kN near, 158 kN '
                                      'far')
        self.assertIsNone(s['setup_view'].get('flat_rolls'))
        facts = ' '.join(x.get('fact') or '' for x in s['along_coil_view']['passes'][0]['lines'])
        self.assertIn('coil packed at 98 % of solid (from the weighed coil)', facts)
        self.assertIn('After a stop of 60 min with the sprays off', facts)


if __name__ == '__main__':
    unittest.main()
