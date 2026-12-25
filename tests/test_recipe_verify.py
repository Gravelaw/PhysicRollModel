"""SPEC27 package 5: the plant's own recipe values beside the tool's (``setup_check.recipe.plant``
and ``recipe.comparison``).

Built from the committed along-coil demo (``artifacts/band_diagnosis/along-coil-demo.result
.json`` and its case) and, for a propose run, from a block put together here; no engine run.
A comparison, never a verdict (L29): a value outside a window reads "outside the window the
tool computes"; a cell with no model shows the plant's value and compares nothing; a value
the tool reads per friction end is set beside each end, never a range; units are checked when
the case is read. No plant value reaches the inputs or the effective case.
"""
import copy
import json
import re
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bp
from physicroll import band_process as bproc
from physicroll import recipe_record as rr
from physicroll import recipe_search as rs
from physicroll import setup_check as sc

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / 'artifacts' / 'band_diagnosis' / 'along-coil-demo.result.json'
SCEN = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
S1 = 'S1 0.260->0.135 mm (assumed stock route)'
S2 = 'S2 0.135->0.085 mm (assumed stock route)'
S3 = 'S3 0.085->0.050 mm (assumed stock route)'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
PROV = 'synthetic test values, not a mill'
# no engine token, no empty word
BAD = re.compile(r'\b(n/a|None|null|nan|inf|NaN)\b|\b[A-Z]{2,}_[A-Z_]+\b|_m_s\b|_n_m\b')
VERDICT = ('wrong', 'should', 'correct', 'use the proposal') + tuple(bp.FORBIDDEN)
D = {}


def cell(state, qid, value, unit, p='last', prov=PROV):
    return {'pass': p, 'state': state, 'quantity_id': qid, 'value': value, 'unit': unit,
            'provenance': prov}


# the eight synthetic cells of SPEC27 section 0 item 8 (plus the run rewind reel force inside
# its entered range, a threading force outside the mill's maximum, a setting in words and a cell
# of a pass with no state table)
ITEM8 = [cell('threading', 'bending_cold', 300e3, 'N per chock'),
         cell('run', 'exit_tension.reel_force_n', 1900.0, 'N'),
         cell('threading', 'thread_speed', 0.25, 'm/s'),
         cell('ramp_up', 'ramp_rate.rate_m_s2', 0.4, 'm/s²'),
         cell('run', 'exit_speed', 10.0, 'm/s'),
         cell('threading', 'screw_move', -0.4e-3, 'm'),
         cell('slow_down', 'trigger_radius', 0.153, 'm'),
         cell('heel', 'heel_wraps', 5.0, 'wraps'),
         cell('tension_on', 'wraps_before_tension', 2.0, 'wraps'),
         cell('threading', 'roll_force', 6.5e6, 'N'),
         cell('threading', 'coolant', 'header 2 on', ''),
         cell('tail', 'tail_force', 2.0e6, 'N', p=S1)]
ITEM8_STATUS = ['INSIDE_WINDOW', 'INSIDE_WINDOW'] + ['NO_WINDOW_COMPARED_WITH_THE_PROPOSAL'] * 6 \
    + ['NOT_COMPARED_NO_MODEL', 'OUTSIDE_WINDOW', 'NOT_COMPARED_NO_MODEL', 'NOT_COMPARED_NO_VALUE']


def setUpModule():
    with open(RESULT, encoding='utf-8') as fh:
        D['result'] = json.load(fh)
    D['case'] = bd.validate_case(bd.load_case(SCEN))
    D['checked'] = sc.route(D['case'], D['case']['setup_check'])[0]


def case_with(plant, mode='check_entered'):
    """The demo case with ``setup_check.recipe`` (and its plant) validated."""
    case = copy.deepcopy(D['case'])
    case['setup_check']['recipe'] = rs.validate({'mode': mode, 'provenance': 't',
                                                 'plant': plant}, case)
    return case


def block_of(plant, mode='check_entered'):
    """The recipe block of the demo with the record and the comparison (``add_to_block``)."""
    case = case_with(plant, mode)
    res = D['result']
    return rr.add_to_block({'status': rs.STATUS, 'mode': mode}, case, res, D['checked'],
                           res['setup_check']['passes'], res['setup_check']['along_coil'])


def sentences_of(comp):
    out = list(comp['sentences'])
    out += [e['sentence'] for e in comp['cells']]
    for r in comp['run_rows']:
        out.append(r['sentence'])
        out += [e['sentence'] for e in r['entries']]
    return out


def plain(tc, s):
    tc.assertIsNone(BAD.search(s), s)
    low = s.lower()
    for w in VERDICT:
        tc.assertNotIn(w, low, s)


class ValidateTest(unittest.TestCase):
    """``setup_check.recipe.plant``: null or an object with strict keys; the messages read
    "setup_check.recipe.plant.<key> must be ..."."""

    def check(self, plant, words):
        case = bd.load_case(SCEN)
        case['setup_check']['recipe'] = {'provenance': 't', 'plant': plant}
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(case)
        self.assertIn(words, str(cm.exception))
        self.assertTrue(str(cm.exception).startswith('setup_check.recipe.plant'),
                        str(cm.exception))

    def test_messages(self):
        ok = {'route': None, 'provenance': PROV, 'cells': [cell('run', 'exit_speed', 10.0, 'm/s')]}
        self.check('sheet', 'plant must be null or an object')
        self.check(dict(ok, verdict=True), 'unknown keys [\'verdict\']')
        self.check(dict(ok, provenance=' '), 'plant.provenance must be a non-empty text')
        self.check(dict(ok, route='proposed'), 'plant.route must be "entered"')
        self.check(dict(ok, cells=[]), 'must give route "entered" or at least one cell')
        self.check(dict(ok, cells='bending'), 'plant.cells must be a list of 0 to 200')
        self.check(dict(ok, cells=[ok['cells'][0]] * 201), 'plant.cells must be a list of 0 to')
        c = dict(ok['cells'][0])
        del c['unit']
        self.check(dict(ok, cells=[c]), "cells[0] must have exactly the keys")
        self.check(dict(ok, cells=[dict(c, unit='m/s', side=1)]), "(unknown ['side'])")
        self.check(dict(ok, cells=[dict(c, unit='m/s', **{'pass': 'F9'})]),
                   "cells[0].pass must be a pass label of the route or \"last\": 'F9'")
        self.check(dict(ok, cells=[dict(c, unit='m/s', state='coasting')]),
                   'cells[0].state must be one of')

    def test_cells_and_units(self):
        def one(*a, **kw):
            return {'route': None, 'provenance': PROV, 'cells': [cell(*a, **kw)]}
        # an unknown cell id names the state's cells
        self.check(one('threading', 'roll_forse', 6.5e6, 'N'),
                   "quantity_id must name a cell of the recipe table (section T.2): "
                   "'roll_forse' is not one of threading; the cells of threading are")
        # a wrong unit is refused naming both units
        self.check(one('threading', 'roll_force', 6500.0, 'kN'),
                   "cells[0].unit must be the SI unit of threading.roll_force, 'N': 'kN' was "
                   "given")
        self.check(one('threading', 'bending_cold', 300.0, 'kN per chock'),
                   "'N per chock': 'kN per chock' was given")
        self.check(one('run', 'exit_tension.reel_force_n', 1.9, 'kN'), "'N': 'kN' was given")
        # a cell of several parts names its parts; a cell with no single value is refused
        self.check(one('threading', 'thread_time_length', 4.0, 's'),
                   'has several parts: name one of thread_time_length.duration_s (s), '
                   'thread_time_length.exit_length_m (m)')
        self.check(one('ramp_up', 'screw_schedule', 0.0, 'm'), 'has no single value to set '
                   'beside yours (a list of screw moves over the speeds of the ramp)')
        self.check(one('run', 'weakest', 0.0, ''), 'has no single value')
        # a number, finite; a text only for a cell with no unit
        self.check(one('run', 'exit_speed', 'fast', 'm/s'), 'cells[0].value must be a number '
                   'in m/s')
        self.check(one('run', 'exit_speed', float('nan'), 'm/s'), 'value must be a number')
        self.check(one('run', 'exit_speed', True, 'm/s'), 'value must be a number')
        self.check(one('threading', 'coolant', 'header 2', 'l/min'), 'cells[0].unit must be '
                   "the SI unit of threading.coolant, '' (no unit)")
        self.check(one('threading', 'coolant', '', ''), 'value must be a number or a text')
        two = one('run', 'exit_speed', 10.0, 'm/s')
        two['cells'] *= 2
        self.check(two, "cells[1] repeats the value of run.exit_speed for the pass 'last'")
        bad = one('run', 'exit_speed', 10.0, 'm/s')
        bad['cells'][0]['provenance'] = ''
        self.check(bad, 'cells[0].provenance must be a non-empty text')

    def test_accepted(self):
        out = rr.validate_plant({'route': 'entered', 'provenance': PROV, 'cells': ITEM8},
                                D['case'])
        self.assertEqual(set(out), set(rr.PLANT_KEYS))
        self.assertEqual(len(out['cells']), len(ITEM8))
        self.assertEqual(out['cells'][0]['value'], 300e3)
        self.assertEqual(out['cells'][10]['value'], 'header 2 on')
        self.assertIsNone(rr.validate_plant(None))
        # the route alone is enough; a case pass with no schedule is named "case pass"
        self.assertEqual(rr.validate_plant({'route': 'entered', 'provenance': PROV})['cells'],
                         [])
        case = copy.deepcopy(D['case'])
        case['schedule'] = []
        got = rr.validate_plant({'provenance': PROV, 'cells': [
            cell('run', 'exit_speed', 10.0, 'm/s', p=sc.CASE_PASS_LABEL)]}, case)
        self.assertEqual(got['cells'][0]['pass'], sc.CASE_PASS_LABEL)

    def test_the_plant_never_reaches_the_inputs(self):
        plant = {'route': 'entered', 'provenance': PROV, 'cells': ITEM8}
        a = bd.load_case(SCEN)
        a['setup_check']['recipe'] = {'provenance': 't'}
        b = copy.deepcopy(a)
        b['setup_check']['recipe']['plant'] = copy.deepcopy(plant)
        va, vb = bd.validate_case(a), bd.validate_case(b)
        self.assertIsNone(va['setup_check']['recipe']['plant'])
        self.assertIsNotNone(vb['setup_check']['recipe']['plant'])
        vb['setup_check']['recipe']['plant'] = None
        self.assertEqual(va, vb)                    # the plant key is the only difference
        # the comparison changes neither the case nor the inputs it reads
        case = case_with(plant)
        before = copy.deepcopy(case)
        res = copy.deepcopy(D['result'])
        rr.add_to_block({'status': rs.STATUS}, case, res, D['checked'],
                        res['setup_check']['passes'], res['setup_check']['along_coil'])
        self.assertEqual(case, before)
        self.assertEqual(res['setup_check']['passes'], D['result']['setup_check']['passes'])


class CompareTest(unittest.TestCase):
    """L8: one helper; equal values give exactly 0."""

    def test_identity(self):
        for x in (0.0, 1e-9, 0.1 + 0.2, 6.5e6, -0.4e-3, 353.15, 1.0 / 3.0):
            self.assertEqual(rr.compare(x, x), 0)
            self.assertEqual(rr._difference_words(rr.compare(x, x), x, x, 'N'), 'difference 0')
        self.assertEqual(rr.compare(6.5e6, 5.97e6), 6.5e6 - 5.97e6)
        # a difference at rounding level is said so, never printed (L17)
        x = 0.4117647058823529
        self.assertEqual(rr._difference_words(x - (x - 1e-16), x, x - 1e-16, 'fraction'),
                         'no difference beyond rounding')

    def test_match_passes(self):
        tool = [('a', 260e-6, 135e-6), ('b', 135e-6, 85e-6), ('c', 85e-6, 50e-6),
                ('d', 50e-6, 30e-6), ('e', 30e-6, 18e-6)]
        same = [(x.upper(), h0, h1) for x, h0, h1 in tool]
        self.assertEqual(rr.match_passes(same, tool),
                         ({'a': 'A', 'b': 'B', 'c': 'C', 'd': 'D', 'e': 'E'}, 'by_order', [], []))
        four = [('P1', 260e-6, 120e-6), ('P2', 120e-6, 60e-6), ('P3', 60e-6, 30e-6),
                ('P4', 30e-6, 18e-6)]
        m, how, up, ut = rr.match_passes(four, tool)
        self.assertEqual(how, 'by_nearest_exit_gauge')
        self.assertEqual(m, {'a': 'P1', 'c': 'P2', 'd': 'P3', 'e': 'P4'})
        self.assertEqual((up, ut), ([], ['b']))
        m, how, up, ut = rr.match_passes(tool, four)
        self.assertEqual((sorted(m.values()), up), (['a', 'c', 'd', 'e'], ['b']))


class CheckEnteredTest(unittest.TestCase):
    """"Use my passes": the plant's values against the values computed for the route."""

    @classmethod
    def setUpClass(cls):
        cls.block = block_of({'route': 'entered', 'provenance': PROV, 'cells': ITEM8})
        cls.comp = cls.block['comparison']

    def test_item8(self):
        comp = self.comp
        self.assertEqual((comp['status'], comp['against'], comp['route']),
                         ('COMPUTED', 'computed', 'entered'))
        self.assertEqual([e['status'] for e in comp['cells']], ITEM8_STATUS)
        self.assertEqual([e['plant_cell'] for e in comp['cells']], list(range(len(ITEM8))))
        by = {(e['state'], e['cell_id']): e for e in comp['cells']}
        bend = by[('threading', 'threading.bending_cold')]
        self.assertIn('your value 300 kN per chock is inside the window the tool computes from '
                      'the entered bending range of -250 kN per chock to 400 kN per chock',
                      bend['sentence'])
        reel = comp['cells'][1]
        self.assertEqual(reel['part'], 'reel_force_n')
        self.assertIn('inside the window the tool computes from the entered rewind tension range '
                      'of 1.88 kN to 2.48 kN', reel['sentence'])
        # the screw move: per friction end, the refused end named, never a range
        screw = by[('threading', 'threading.screw_move')]
        ends = {}
        for r in screw['readings']:
            ends.setdefault(r['end'], []).append(r['status'])
        self.assertEqual(set(ends), {'friction_held', 'placeholder_law'})
        self.assertTrue(all(s == 'COMPUTED' for s in ends['friction_held']))
        self.assertEqual(ends['placeholder_law'], ['REFUSED'])
        self.assertIn('no value at this end', screw['sentence'])
        self.assertNotIn(' to ', screw['sentence'].split('no window')[1].split(';')[0])
        for r in screw['readings']:
            if r['status'] == 'COMPUTED':
                self.assertEqual(r['difference'], rr.compare(-0.4e-3, r['tool']))
        # the no-model cell shows the value and compares nothing
        wraps = by[('tension_on', 'tension_on.wraps_before_tension')]
        self.assertEqual((wraps['readings'], wraps['window'], wraps['margin']), ([], None, None))
        self.assertIn('your value 2 laps is shown; the tool has no model for this',
                      wraps['sentence'])
        self.assertIn('so nothing is compared', wraps['sentence'])
        force = by[('threading', 'threading.roll_force')]
        self.assertIn('your value 6.5 MN is outside the window the tool computes from the mill\'s '
                      'maximum roll force of 5.97 MN', force['sentence'])
        self.assertLess(force['margin'], 0)
        tail = comp['cells'][-1]
        self.assertIsNone(tail['cell_id'])
        self.assertIn('the tool has no value to compare it with (the state table is formed for '
                      'the passes of the along-coil block only', tail['sentence'])
        # the run speed equals the computed value: difference exactly 0
        speed = by[('run', 'run.exit_speed')]
        self.assertEqual([r['difference'] for r in speed['readings']], [0.0])
        self.assertIn('difference 0', speed['sentence'])

    def test_written_beside_the_tool_value(self):
        st = self.block['states'][F2]['cells']
        got = {c['id']: c for c in st}
        self.assertEqual(got['threading.bending_cold']['comparison_status'], ['INSIDE_WINDOW'])
        self.assertEqual(got['threading.bending_cold']['plant'][0]['value'], 300e3)
        self.assertEqual(got['tension_on.wraps_before_tension']['comparison_status'],
                         ['NOT_COMPARED_NO_MODEL'])
        self.assertIsNone(got['ramp_down.ramp_rate']['plant'])
        self.assertIsNone(got['ramp_down.ramp_rate']['comparison_status'])
        # the run cell of F2: the route's value and the plant's cell, both beside it
        run = got['run.exit_speed']
        self.assertEqual(len(run['plant']), 2)
        p = next(p for p in self.block['passes'] if p['label'] == F2)
        self.assertEqual(p['plant'], {'label': F2, 'matched_by': 'the_same_passes'})
        self.assertEqual(sum(p['comparison_status'].values()), 11)
        json.dumps(self.block, allow_nan=False)
        self.assertTrue(set(rr.KEYS) <= set(self.block))

    def test_run_rows(self):
        rows = {r['label']: r for r in self.comp['run_rows']}
        self.assertEqual(list(rows), [S1, S2, S3, F1, F2])

        def st(label, row, part=None):
            return next(e['status'] for e in rows[label]['entries']
                        if e['row'] == row and e['part'] == part)
        out = 'OUTSIDE_WINDOW'
        self.assertEqual([st(x, 'entry_tension', 'reel_force_n') for x in rows],
                         [out, out, 'INSIDE_WINDOW', 'INSIDE_WINDOW', 'INSIDE_WINDOW'])
        self.assertEqual([st(x, 'exit_tension', 'reel_force_n') for x in rows],
                         [out, out, 'INSIDE_WINDOW', out, out])
        # AA1235: the band is not for this alloy, so it is no window (SPEC29 A9)
        self.assertEqual({st(x, 'herringbone') for x in rows},
                         {'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL'})
        herring = next(e for e in rows[S1]['entries'] if e['row'] == 'herringbone')
        self.assertIn('no window: compared with the computed value only', herring['sentence'])
        self.assertIn('is applied only to Al-Mg alloys with 2 % Mg or more, and AA1235 '
                      'is not one', herring['sentence'])
        # no expected values in a check run: they are computed from your set-points
        for r in rows.values():
            self.assertFalse({e['row'] for e in r['entries']} & set(rr.EXPECTED_ROWS))
            for e in r['entries']:
                for x in e['readings']:
                    self.assertTrue(x['difference'] == 0 or rr._difference_words(
                        x['difference'], e['value'], x['tool'], e['unit'])
                        == 'no difference beyond rounding', e['sentence'])
        self.assertEqual(self.comp['full_check']['status'], 'CHECKED_IN_THIS_RESULT')

    def test_sentences_plain(self):
        ss = sentences_of(self.comp)
        self.assertGreater(len(ss), 60)
        for s in ss:
            plain(self, s)
        for s in rr.COMPARISON_BASIS + tuple(rr.STATUS_PLAIN.values()):
            plain(self, s)
        self.assertIn('(a comparison, not a verdict)', self.comp['sentences'][0])
        # one sentence per status: each status here has its own words
        seen = {e['status']: e['sentence'] for e in self.comp['cells']}
        self.assertEqual(set(seen), set(rr.COMPARISON_STATUSES))
        for status, words in (('INSIDE_WINDOW', 'is inside the window the tool computes'),
                              ('OUTSIDE_WINDOW', 'is outside the window the tool computes'),
                              ('NO_WINDOW_COMPARED_WITH_THE_PROPOSAL',
                               'no window: compared with the computed value only'),
                              ('NOT_COMPARED_NO_MODEL', 'the tool has no model for this'),
                              ('NOT_COMPARED_NO_VALUE', 'the tool has no value to compare it')):
            self.assertIn(words, seen[status])

    def test_cells_alone(self):
        b = block_of({'route': None, 'provenance': PROV,
                      'cells': [cell('run', 'exit_speed', 12.0, 'm/s', p=S3)]})
        comp = b['comparison']
        self.assertEqual(comp['run_rows'], [])
        self.assertEqual(comp['cells'][0]['label'], S3)
        self.assertEqual(comp['cells'][0]['readings'][0]['difference'], rr.compare(12.0, 11.5))
        self.assertIn('your pass S3', comp['cells'][0]['sentence'])


class NotSuppliedAndFailedTest(unittest.TestCase):

    def test_not_supplied(self):
        b = block_of(None)
        self.assertEqual(b['comparison']['status'], 'NOT_SUPPLIED')
        for c in b['states'][F2]['cells']:
            self.assertIsNone(c['plant'])
            self.assertIsNone(c['comparison_status'])

    def test_failed_alone(self):
        with mock.patch.object(rr, 'comparison', side_effect=ValueError('boom')):
            b = block_of({'route': 'entered', 'provenance': PROV, 'cells': ITEM8})
        self.assertEqual(b['comparison']['status'], 'FAILED')
        self.assertIsInstance(b['passes'], list)          # the record stands (L6)
        self.assertIsNone(b['states'][F2]['cells'][0]['plant'])

    def test_the_no_model_reason_is_true(self):
        why = rr.NO_MODEL_CELLS['tension_on.wraps_before_tension']['reason']
        self.assertIn('setup_check.recipe.plant', why)
        self.assertIn('shown and not compared', why)


class ProposeTest(unittest.TestCase):
    """A checked propose run (a block put together here): your route against the proposal,
    the passes matched by exit gauge, the expected values from the search's evaluation of your
    route with its tiers as the window."""

    @classmethod
    def setUpClass(cls):
        rec = block_of(None)
        mill = 'entered_mill_limits'

        def chk(name, value, limit, kind, origin='entered', unit='N', tier=mill, words=''):
            return {'tier': tier, 'check': name, 'value': value, 'unit': unit, 'limit': limit,
                    'limit_kind': kind, 'evaluated': True, 'within': None, 'origin': origin,
                    'limit_words': words or f'{name} {limit}', 'words': words}
        rows, ers = [], []
        for lab, h0, h1, force, temp, reel in (('P1', 260e-6, 120e-6, 0.9e6, 340.0, 2000.0),
                                               ('P2', 120e-6, 60e-6, 0.8e6, 330.0, 2100.0),
                                               ('P3', 60e-6, 30e-6, 1.2e6, 335.0, 1900.0),
                                               ('P4', 30e-6, 18e-6, 6.2e6, 339.0, 900.0)):
            rows.append({'label': lab, 'entry_thickness_m': h0, 'exit_thickness_m': h1,
                         'exit_speed_m_s': 10.0, 'entry_tension_pa': 30e6,
                         'exit_tension_pa': 40e6, 'mean_flow_stress_pa': 160e6,
                         'friction_coefficient': 0.03})
            ers.append({'label': lab, 'force_n': force, 'motor_power_w': 1e5,
                        'strip_exit_temperature_k': temp, 'checks': [
                            chk('separating_force_n.maximum', force, 5.97e6, 'maximum',
                                words='the mill\'s maximum roll force of 5.97 MN'),
                            chk('exit_reel_tension_n.minimum', reel, 1875.0, 'minimum',
                                words='the rewind minimum of 1.88 kN'),
                            chk('exit_reel_tension_n.maximum', reel, 2485.0, 'maximum',
                                words='the rewind maximum of 2.48 kN'),
                            chk('strip_exit_temperature', temp, 353.15, 'maximum', 'published',
                                'K', 'published_product_limit', 'the product\'s 80 °C'),
                            chk('reduction', 1 - h1 / h0, 0.4, 'maximum', 'published',
                                'fraction', 'herringbone_band', 'the herringbone band of 40 %')]})
        block = {'status': rs.STATUS, 'mode': 'propose', 'proposal_checked': True,
                 'passes': rec['passes'], 'states': rec['states'],
                 'entered_route': {'labels': [r['label'] for r in rows], 'rows': rows},
                 'search': {'entered_route': ers, 'marking': ['herringbone_band']}}
        plant = rr.validate_plant({'route': 'entered', 'provenance': PROV, 'cells': [
            cell('threading', 'bending_cold', 300e3, 'N per chock', p='P4'),
            cell('run', 'exit_speed', 10.0, 'm/s', p='P1')]})
        cls.block, cls.plant = block, plant
        cls.case = copy.deepcopy(D['case'])
        before = copy.deepcopy(cls.case)
        cls.comp, cls.writes = rr.comparison(
            block, cls.case, D['result'], D['checked'],
            {'mode': 'propose', 'plant': plant})
        cls.unchanged = cls.case == before

    def test_matching(self):
        ps = self.comp['passes']
        self.assertTrue(self.unchanged)
        self.assertEqual((self.comp['against'], ps['matched_by']),
                         ('proposal', 'by_nearest_exit_gauge'))
        self.assertEqual(ps['plant'], ['P1', 'P2', 'P3', 'P4'])
        self.assertEqual(ps['unmatched_tool'], [S2])
        self.assertEqual([(m['tool'], m['plant']) for m in ps['matched']],
                         [(S1, 'P1'), (S3, 'P2'), (F1, 'P3'), (F2, 'P4')])
        self.assertIn('Your route has 4 passes and the proposal 5: the passes are matched by the '
                      'nearest exit gauge, one to one', self.comp['sentences'][0])
        row = next(r for r in self.comp['run_rows'] if r['label'] == S2)
        self.assertEqual((row['plant_pass'], row['entries']), (None, []))

    def test_expected_rows_against_the_tiers(self):
        rows = {r['plant_pass']: r for r in self.comp['run_rows'] if r['plant_pass']}

        def e(pl, row, part=None):
            return next(x for x in rows[pl]['entries'] if x['row'] == row and x['part'] == part)
        force = e('P4', 'roll_force')
        self.assertEqual(force['value'], 6.2e6)
        self.assertIn('search.entered_route', force['source'])
        self.assertEqual(force['status'], 'OUTSIDE_WINDOW')
        self.assertIn('is outside the window the tool computes from the mill\'s maximum roll '
                      'force of 5.97 MN', force['sentence'])
        self.assertIn(f'your pass P4 beside {F2}', force['sentence'])
        self.assertEqual(e('P1', 'roll_force')['status'], 'INSIDE_WINDOW')
        # a published temperature maximum by the catalogue's one rule (°C)
        self.assertEqual(e('P1', 'strip_exit_temperature')['status'], 'INSIDE_WINDOW')
        reel = e('P4', 'exit_tension', 'reel_force_n')
        self.assertEqual((reel['value'], reel['status']), (900.0, 'OUTSIDE_WINDOW'))
        self.assertIn('the rewind minimum of 1.88 kN', reel['sentence'])
        self.assertNotIn('the rewind maximum', reel['sentence'])
        both = e('P1', 'exit_tension', 'reel_force_n')
        self.assertEqual(both['status'], 'INSIDE_WINDOW')
        self.assertIn('inside the window the tool computes from the rewind minimum of 1.88 kN and '
                      'the rewind maximum of 2.48 kN', both['sentence'])
        # the herringbone band marks, it does not stop a pass (here of an alloy it is for)
        h = e('P1', 'herringbone')
        self.assertEqual(h['status'], 'OUTSIDE_WINDOW')
        self.assertIn('(a limit that only marks: it does not stop a pass)', h['sentence'])
        # a value with no tier: no window, compared with the proposed value only
        fs = e('P1', 'flow_stress')
        self.assertEqual(fs['status'], 'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL')
        self.assertIn('no window: compared with the proposed value only', fs['sentence'])
        self.assertEqual(self.comp['full_check']['status'], 'AT_THE_SEARCH_LEVEL')
        self.assertIn('"Use my passes"', self.comp['full_check']['sentence'])

    def test_cells_by_the_matched_pass(self):
        bend, speed = self.comp['cells']
        self.assertEqual((bend['label'], bend['status']), (F2, 'INSIDE_WINDOW'))
        self.assertEqual(speed['label'], S1)
        self.assertEqual(speed['readings'][0]['difference'], rr.compare(10.0, 9.5))
        self.assertIn('compared with the proposed value only', speed['sentence'])
        for s in sentences_of(self.comp):
            plain(self, s)
        json.dumps(self.comp, allow_nan=False)

    def test_a_pass_of_yours_left_over(self):
        block = dict(self.block, passes=self.block['passes'][:3])
        comp, _ = rr.comparison(block, D['case'], D['result'], D['checked'],
                                {'mode': 'propose', 'plant': self.plant})
        self.assertEqual(comp['passes']['unmatched_plant'], ['P4'])
        row = comp['run_rows'][-1]
        self.assertEqual((row['label'], row['plant_pass']), (None, 'P4'))
        self.assertTrue(row['sentence'].startswith(
            'Your pass P4, with no proposed pass matched to it, against the search\'s tiers '
            'alone: '))
        got = {(x['row'], x['part']): x for x in row['entries']}
        self.assertEqual(got[('roll_force', None)]['status'], 'OUTSIDE_WINDOW')
        self.assertEqual(got[('exit_tension', 'reel_force_n')]['status'], 'OUTSIDE_WINDOW')
        self.assertNotIn(('flow_stress', None), got)       # no tier: nothing to set it beside
        for x in row['entries']:
            self.assertEqual(x['readings'], [])
            self.assertIn('no proposed pass is matched to this pass of yours', x['sentence'])
            plain(self, x['sentence'])
        self.assertIn('not matched: your P4', comp['sentences'][0])

    def test_a_pass_of_yours_not_matched(self):
        rec = block_of(None)
        rows = [{'label': 'P1', 'entry_thickness_m': 260e-6, 'exit_thickness_m': 18e-6,
                 'exit_speed_m_s': 10.0, 'entry_tension_pa': 30e6, 'exit_tension_pa': 40e6,
                 'mean_flow_stress_pa': 160e6, 'friction_coefficient': 0.03}]
        block = {'mode': 'propose', 'proposal_checked': True, 'passes': rec['passes'][:1],
                 'states': {}, 'entered_route': {'rows': rows + [dict(rows[0], label='P2')]},
                 'search': {'entered_route': []}}
        plant = rr.validate_plant({'route': None, 'provenance': PROV, 'cells': [
            cell('run', 'exit_speed', 10.0, 'm/s', p='P2'),
            cell('run', 'exit_speed', 10.0, 'm/s', p='P9')]})
        comp, _ = rr.comparison(block, D['case'], {}, D['checked'],
                                {'mode': 'propose', 'plant': plant})
        a, b = comp['cells']
        self.assertEqual(a['status'], 'NOT_COMPARED_NO_VALUE')
        self.assertIn('no proposed pass is matched to your pass P2', a['sentence'])
        self.assertIn('your pass P9 is not a checked pass of the route', b['sentence'])
        # not checked: compared with the computed values of the route
        comp, _ = rr.comparison(dict(block, proposal_checked=False), D['case'], {}, D['checked'],
                                {'mode': 'propose', 'plant': plant})
        self.assertEqual(comp['against'], 'computed')
        self.assertIn('No proposal was checked in this result', comp['full_check']['sentence'])


if __name__ == '__main__':
    unittest.main()
