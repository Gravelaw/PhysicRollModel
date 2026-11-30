"""SPEC26 package 2: the set-up check with logged roll forces in place of friction.

Per checked pass the friction used and where it came from (``setup_check.passes[].
friction_source``); for a friction backed out of the logged force (the screw load, L25) the roll
contact read from the pass's own state, and where the work rolls touch outside the strip the
interval the force allows (stated, not refined); the report lines; the committed forces demo.

Engine fixture: the set-up check demo cut to the two foil passes F1 and F2 (F2 the pass under
study) with the coarse numerics of ``tests/test_band_lengthwise.py``, the quick roll-stack
slices 0.04 / 0.02 / 0.02 m of ``tests/test_band_roll_stack.py``, 64 bite cells, no gauge
control or drive section and no sensitivity run. Runs: the two passes at a known friction (the
sub-state of each, in a pool of two), whose pointwise screw loads become the logged forces of
the second run, the set-up path with every friction left empty. Every other test reads these
two results, the committed demos or stated values.

Tolerances: the interval is checked against the known friction directly (an inequality: the
upper end is backed out of the whole screw load, the lower end of the screw load less the
largest roll contact of the state at the upper end; section 0 item 5 of SPEC26); the forces
demo's frictions on the passes without roll contact against the 0.03 the forces were made with
within the rounding of the force to three figures (0.5 % of force is about 0.8 % of friction on
S1, the steepest pass: 1 %)."""
import copy
import json
import math
import multiprocessing
import pickle
import re
import unittest
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_report as brep
from physicroll import setup_check as sc
from physicroll.band_plain import FORBIDDEN
from tests.test_band_lengthwise import COARSE
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
FORCES_SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check_forces.json'
GUIDE = ROOT / 'docs' / 'band-diagnosis.md'
KEEP = ('F1', 'F2')
MU = 0.0315            # the fixture's friction (not a scan point of the back-out)
TOKEN = re.compile(r'\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b|\b[a-z]+_[a-z_]+\b')
NULLS = re.compile(r'\b(None|n/a|null|nan|inf)\b')
VERDICTS = re.compile(r'\b(OK|safe|will be rejected|calibrated|identified)\b|'
                      r'measured friction')
COND = bp.ROLL_CONTACT_CONDITION
PROV = 'synthetic: logged as the screw load of the fixture at friction 0.0315'


def fixture(mu=None):
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in KEEP]
    if mu is not None:
        for s in c['schedule'] + [c['pass']]:
            s['friction_coefficient'] = mu
    c['setup_check'].update(route_labels=None, per_pass='all', per_pass_workers=1,
                            sensitivity=None)
    return c


def _forward(code):
    """The state of pass ``code`` at the fixture's friction (its own sub-state), reduced."""
    eff = bd.validate_case(fixture(MU))
    passes, _, _ = sc.route(eff, eff['setup_check'])
    p = next(p for p in passes if p['label'].startswith(code))
    st = sc.sub_state(sc.sub_case(eff, p))
    lv = st['state']['width']['roll_stack']['levels']
    return {k: {x: lv[k]['base'][x] for x in ('screw_load_n', 'strip_force_n', 'kiss_force_n')}
            for k in ('pointwise', 'kernel')}


R = {}


def setUpModule():
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as ex:
            states = list(ex.map(_forward, KEEP))
    except (BrokenProcessPool, OSError, pickle.PicklingError):
        states = [_forward(k) for k in KEEP]
    R['forward'] = dict(zip(KEEP, states))
    c = fixture()
    for s in c['schedule'] + [c['pass']]:
        code = 'F2' if s is c['pass'] else s['label'][:2]
        s.update(friction_coefficient=None, measured_provenance=PROV,
                 measured_roll_force_n=R['forward'][code]['pointwise']['screw_load_n'])
    R['case'] = c
    R['result'] = json.loads(bd.result_json(bd.diagnose(c, path='setup')))


def by_code(res):
    return {p['label'][:2]: p for p in res['setup_check']['passes']}


def strings(x, path=''):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from strings(v, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from strings(v, f'{path}[{i}]')
    elif isinstance(x, str):
        yield path, x


def clean(test, text):
    test.assertEqual(TOKEN.findall(text), [], text)
    test.assertIsNone(NULLS.search(text), text)
    test.assertIsNone(VERDICTS.search(text), text)
    for w in FORBIDDEN:
        test.assertNotIn(w, text.lower())


class IntervalTest(unittest.TestCase):
    """2.2 on the fixture: forces from a forward run at a known friction (screw load from its
    stack); the interval brackets that friction."""

    def test_the_interval_brackets_the_friction_the_forces_were_made_with(self):
        for code, p in by_code(R['result']).items():
            fs = p['friction_source']
            self.assertEqual(fs['source'], 'backed_out_of_logged_force', code)
            rc = fs['roll_contact']
            self.assertEqual(rc['status'], 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', code)
            self.assertEqual(rc['cause'], 'roll_contact')
            self.assertEqual(rc['upper_friction'], fs['friction_used'])
            self.assertLess(rc['lower_friction'], MU, code)
            self.assertGreater(rc['upper_friction'], MU, code)
            self.assertEqual(rc['lower_back_out']['status'], 'FOUND')
            self.assertEqual(rc['lower_back_out']['model'], fs['model'])
            self.assertFalse(rc['refined'])
            # the lower end is backed out of the force less the largest other force
            other = max(v['other_force_n'] for v in rc['levels'].values())
            self.assertEqual(rc['other_force_n'], other)
            self.assertAlmostEqual(rc['lower_force_n'], fs['logged_roll_force_n'] - other,
                                   delta=1e-9 * fs['logged_roll_force_n'])
            self.assertIn('other force grows with friction', rc['basis'])

    def test_the_state_is_computed_at_the_upper_end(self):
        res = R['result']
        eff = res['effective_inputs']
        rows = {r['label'][:2]: r for r in eff['schedule']}
        for code, p in by_code(res).items():
            self.assertEqual(rows[code]['friction_coefficient'],
                             p['friction_source']['friction_used'])
        self.assertEqual(eff['pass']['friction_coefficient'],
                         by_code(res)['F2']['friction_source']['friction_used'])
        # a sub-state carries the friction used and no logged force (not backed out again)
        case = bd.validate_case(copy.deepcopy(R['case']))
        for row, used in zip(case['schedule'], eff['schedule']):
            row['friction_coefficient'] = used['friction_coefficient']
        case['pass']['friction_coefficient'] = eff['pass']['friction_coefficient']
        for p in sc.route(case, case['setup_check'])[0]:
            sub = sc.sub_case(case, p)
            self.assertNotIn('measured_roll_force_n', sub['pass'])
            self.assertEqual(sub['pass']['friction_coefficient'],
                             p['src']['friction_coefficient'])

def kind(status):
    return sc._SIDE.get(status, status)


class FrictionRangeRowsTest(unittest.TestCase):
    """The review's rule: a row's status is stated only where it holds over the friction range
    the logged force allows; each touching pass is computed once more at the lower end."""

    def test_f1_no_row_changes_status(self):
        p = by_code(R['result'])['F1']
        rc = p['friction_source']['roll_contact']
        self.assertTrue(rc['rows_at_both_ends'])
        self.assertEqual(rc['lower_state']['status'], 'COMPUTED')
        self.assertEqual(rc['lower_state']['friction'], rc['lower_friction'])
        self.assertNotIn('STATUS_DIFFERS_BETWEEN_THE_ENDS', rc['row_counts'])
        for r in p['rows']:
            low, up = (e['row'] for e in r['friction_range']['ends'])
            self.assertEqual(r['status'], up['status'], r['class_id'])
            self.assertEqual(kind(low['status']), kind(up['status']), r['class_id'])

    def test_f2_rows_that_change_status_say_so(self):
        p = by_code(R['result'])['F2']
        changed = [r for r in p['rows']
                   if r['friction_range']['status'] == 'STATUS_DIFFERS_BETWEEN_THE_ENDS']
        self.assertTrue(changed)
        lo, hi = (p['friction_source']['roll_contact'][k]
                  for k in ('lower_friction', 'upper_friction'))
        for r in p['rows']:
            low, up = (e['row'] for e in r['friction_range']['ends'])
            differ = (low['status'] in sc._SIDE and up['status'] in sc._SIDE
                      and kind(low['status']) != kind(up['status']))
            self.assertEqual(r['status'] == sc.RANGE_STATUS, differ, r['class_id'])
        for r in changed:
            self.assertNotIn(r['status'], sc.OUTSIDE_STATUSES)
            self.assertIn('depends on the friction within the range your logged force allows',
                          r['sentence'])
            self.assertIn(f'at {sc._g(lo)}, ', r['sentence'])
            self.assertIn(f'at {sc._g(hi)}, ', r['sentence'])
            clean(self, r['sentence'])
        html = brep.render_band_report(R['result'])
        self.assertIn(brep.SETUP_STATUS_WORDS[sc.RANGE_STATUS], html)
        self.assertIn('or on the friction within the range your logged roll force allows', html)
        words = p['friction_source']['words']
        self.assertIn(f'computed at both ends of the range, at {sc._g(lo)} and at {sc._g(hi)}',
                      words)
        self.assertIn('Computed at', words.split('both ends of the range')[1])
        self.assertIn('the route rows', words)
        self.assertNotIn(f'The rows of this pass were computed at {sc._g(hi)}.', words)

    def test_the_lower_end_fails_or_does_not_converge(self):
        """A failed lower-end state (F1) and one whose kernel level did not converge (F2):
        the rows that come from the state read not established over the friction range with
        that end's reason, never the upper end's status alone."""
        orig = sc.lower_end_states

        def broken(subs, workers):
            out = orig(subs, workers)
            out[0] = {'status': 'FAILED', 'reason': 'per-pass state: stated failure'}
            out[1] = copy.deepcopy(out[1])
            out[1]['state']['width']['roll_stack']['levels']['kernel']['status'] = \
                'BASE_NOT_CONVERGED'
            return out
        with mock.patch.object(sc, 'lower_end_states', broken):
            res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(R['case']),
                                                        path='setup')))
        for code, why in (('F1', 'stated failure'), ('F2', 'did not converge')):
            p = by_code(res)[code]
            rc = p['friction_source']['roll_contact']
            self.assertFalse(rc['rows_at_both_ends'])
            self.assertIn(why, rc['lower_state']['reason'])
            self.assertIn('not established over the friction range', p['friction_source']['words'])
            base = {r['class_id']: r for r in by_code(R['result'])[code]['rows']}
            for r in p['rows']:
                fr = r['friction_range']
                up = fr['ends'][1]['row']['status']
                if fr['status'] == 'DOES_NOT_DEPEND_ON_FRICTION' or fr.get('kept'):
                    self.assertEqual(r['status'], up)
                    continue
                self.assertEqual(r['status'], 'NOT_ASSESSABLE', r['class_id'])
                self.assertIn(why, r['reason'])
                self.assertIn('not established over the friction range', r['sentence'])
                self.assertEqual(up, base[r['class_id']]['friction_range']['ends'][1]['row']
                                 ['status'])
        self.assertNotIn(sc.RANGE_STATUS, json.dumps(res['setup_check']['passes']))

    def test_merge_on_stated_rows(self):
        up = {'class_id': 'mill_force', 'plain_name': 'Roll force', 'pass_name': 'F2',
              'status': 'WITHIN_LIMIT', 'value': 2.0e6, 'value_unit': 'N', 'limit': 5.0e6,
              'limit_unit': 'N', 'limit_kind': 'maximum', 'margin': 3.0e6,
              'margin_fraction': 0.6, 'margin_range': None, 'margin_fraction_range': None,
              'sentence': 'Roll force on F2: 2 MN.'}
        same = sc.merge_friction_ends(up, dict(up), 0.028, 0.033)
        self.assertEqual(same['friction_range']['status'], 'SAME_STATUS_AT_BOTH_ENDS')
        self.assertEqual(same['status'], 'WITHIN_LIMIT')
        low = dict(up, value=1.6e6, margin=3.4e6, margin_fraction=0.68)
        m = sc.merge_friction_ends(up, low, 0.028, 0.033)
        self.assertEqual(m['friction_range']['value_words'], '1.6 to 2 MN over the friction range')
        self.assertEqual((m['margin'], m['margin_range']), (3.0e6, [3.0e6, 3.4e6]))
        out = dict(up, status='OUTSIDE_LIMIT', value=6e6, margin=-1e6, margin_fraction=-0.2)
        d = sc.merge_friction_ends(out, low, 0.028, 0.033)
        self.assertEqual(d['status'], sc.RANGE_STATUS)
        self.assertEqual(d['margin_fraction'], -0.2)
        self.assertIn('at 0.028, within the limit, 3.4 MN of room (68 % of the limit); at '
                      '0.033, outside the limit, by 1 MN', d['sentence'])
        na = sc.merge_friction_ends(up, None, 0.028, 0.033, 'the pass could not be computed')
        self.assertEqual((na['status'], na['friction_range']['status']),
                         ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
        kept = sc.merge_friction_ends(dict(up, class_id='flatness', status='NO_MODEL'), None,
                                      0.028, 0.033, 'x')
        self.assertEqual(kept['status'], 'NO_MODEL')
        held = sc.merge_friction_ends(dict(up, class_id='herringbone'), None, 0.028, 0.033, 'x')
        self.assertEqual(held['friction_range']['status'], 'DOES_NOT_DEPEND_ON_FRICTION')

    def test_merge_without_a_lower_end(self):
        """``roll_contact`` found no lower friction (``lo`` None, as ``friction_range_rows``
        passes it): a row that rests on the friction reads not established over the friction
        range with the reason, no range is formed from the missing number (it raised a
        TypeError before, and the whole set-up check read FAILED); the others keep theirs."""
        up = {'class_id': 'mill_force', 'plain_name': 'Roll force', 'pass_name': 'F2',
              'status': 'WITHIN_LIMIT', 'value': 2.0e6, 'value_unit': 'N', 'limit': 5.0e6,
              'limit_unit': 'N', 'limit_kind': 'maximum', 'margin': 3.0e6,
              'margin_fraction': 0.6, 'sentence': 'Roll force on F2: 2 MN.'}
        why = 'no lower end of the friction range was found'
        for reason in (why, None):
            na = sc.merge_friction_ends(up, None, None, 0.033, reason)
            fr = na['friction_range']
            self.assertEqual((na['status'], fr['status']),
                             ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
            self.assertEqual(na['sentence'], 'Roll force on F2: not established over the '
                             f'friction range your force allows: {why}.')
            self.assertIsNone(fr['lower_friction'])
            self.assertIsNone(fr['ends'][0]['row'])
            clean(self, na['sentence'])
        kept = sc.merge_friction_ends(dict(up, class_id='flatness', status='NO_MODEL'), None,
                                      None, 0.033, why)
        self.assertEqual((kept['status'], kept['friction_range']['reason']), ('NO_MODEL', why))
        held = sc.merge_friction_ends(dict(up, class_id='herringbone'), None, None, 0.033, why)
        self.assertEqual((held['status'], held['friction_range']['status']),
                         ('WITHIN_LIMIT', 'DOES_NOT_DEPEND_ON_FRICTION'))

    def test_no_lower_end_in_reach(self):
        """End to end: the fixture with the friction the model accepts starting at the friction
        the forces were made with, so the upper end (above it) is found and the lower end
        (below it) is out of the model's reach. The set-up check is computed; each touching
        pass's rows that rest on the friction read not established over the friction range,
        the others keep their status; the report and the app's view are built."""
        from physicroll import band_plain as bpl
        with mock.patch.object(bp, 'IDENT_BRACKET', (MU, bp.IDENT_BRACKET[1])):
            res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(R['case']),
                                                        path='setup')))
        self.assertEqual(res['setup_check']['status'], R['result']['setup_check']['status'])
        why = 'no lower end of the friction range was found'
        for code, p in by_code(res).items():
            rc = p['friction_source']['roll_contact']
            self.assertEqual(rc['status'], 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', code)
            self.assertIsNone(rc['lower_friction'], code)
            self.assertEqual(rc['lower_back_out']['status'], 'BELOW_MODEL_REACH', code)
            self.assertEqual(rc['lower_state'], {'status': 'NOT_ESTABLISHED', 'reason': why,
                                                 'friction': None,
                                                 'force_n': rc['lower_force_n']})
            words = p['friction_source']['words']
            self.assertIn('no lower end was found', words)
            self.assertIn('read not established over the friction range', words)
            clean(self, words)
            n = 0
            for r in p['rows']:
                fr = r['friction_range']
                up = fr['ends'][1]['row']['status']
                if fr['status'] == 'DOES_NOT_DEPEND_ON_FRICTION' or fr.get('kept'):
                    self.assertEqual(r['status'], up, r['class_id'])
                    continue
                n += 1
                self.assertEqual((r['status'], fr['status']),
                                 ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
                self.assertIn(why, r['sentence'])
                clean(self, r['sentence'])
            self.assertGreater(n, 0, code)
        html = brep.render_band_report(res)
        self.assertIn('not established over the friction range', html)
        part = html[html.index('<section class="sc">'):]
        self.assertNotIn('None', part[:part.index('</section>')])
        self.assertNotIn('None', json.dumps(bpl.setup_view(res)))

    def test_the_headline_orders_a_range_row_by_its_smaller_room(self):
        """Ordered as a row that depends on an estimate: by its smaller room (the end outside
        first), and named in its own words, never as "outside"."""
        base = {'limit_origin': 'entered', 'label': 'F2', 'class_id': 'mill_force',
                'margin_fraction_status': 'COMPUTED'}
        rows = [dict(base, status='WITHIN_LIMIT', margin_fraction=0.05, sentence='within.'),
                dict(base, status=sc.RANGE_STATUS, class_id='mill_power',
                     margin_fraction=-0.2, sentence='Drive power on F2: depends on the '
                     'friction within the range your logged force allows.')]
        w = sc._weakest(rows)
        self.assertEqual(w['class_id'], 'mill_power')
        self.assertIn('depends on the friction', w['sentence'])
        self.assertNotIn('Outside', w['sentence'])



class RouteRowLabelledCasePassTest(unittest.TestCase):
    """A route row a user labels exactly 'case pass' (the label of the engine's record of the
    pass under study) keeps its own friction, force, flow stress and model: the records are
    told apart by pass identity, not by label (reported on the forces demo with S1 renamed:
    S1's set-up entry showed F2's 2.35 MN and friction 0.0334 instead of its own 852 kN and
    0.03004). Here F1 of the fixture is renamed; F2 stays the pass under study."""

    @classmethod
    def setUpClass(cls):
        c = copy.deepcopy(R['case'])
        row = next(s for s in c['schedule'] if s['label'].startswith('F1'))
        cls.old = row['label']
        row['label'] = sc.CASE_PASS_LABEL
        cls.res = json.loads(bd.result_json(bd.diagnose(c, path='setup')))

    def test_each_pass_keeps_its_own_friction(self):
        base = by_code(R['result'])
        passes = {p['row_index']: p for p in self.res['setup_check']['passes']}
        f1 = next(p for p in passes.values() if p['label'] == sc.CASE_PASS_LABEL)
        f2 = next(p for p in passes.values() if p['label'].startswith('F2'))
        self.assertFalse(f1['is_case_pass'])
        self.assertTrue(f2['is_case_pass'])
        for got, want in ((f1, base['F1']), (f2, base['F2'])):
            fs, ws = got['friction_source'], want['friction_source']
            for k in ('friction_used', 'source', 'logged_roll_force_n', 'model',
                      'flow_stress_used_pa', 'flow_stress_source'):
                self.assertEqual(fs[k], ws[k], (got['label'], k))
            self.assertEqual(fs['roll_contact']['lower_friction'],
                             ws['roll_contact']['lower_friction'])
            self.assertEqual([r['status'] for r in got['rows']],
                             [r['status'] for r in want['rows']])
        self.assertNotEqual(f1['friction_source']['logged_roll_force_n'],
                            f2['friction_source']['logged_roll_force_n'])
        self.assertNotIn('pass under study', f1['pass_name'])

    def test_the_route_friction_records(self):
        rows = self.res['process']['route_friction']['rows']
        self.assertEqual([r['label'] for r in rows][:2], [sc.CASE_PASS_LABEL] * 2)
        by = sc.route_friction_rows(self.res)
        self.assertIs(by[0], rows[0])
        f1_index = next(p['row_index'] for p in self.res['setup_check']['passes']
                        if p['label'] == sc.CASE_PASS_LABEL)
        self.assertIs(by[f1_index], rows[1])
        passes = {p['row_index']: p for p in self.res['setup_check']['passes']}
        f2_index = next(i for i, p in passes.items() if p['is_case_pass'])
        # each record carries the roll contact of its own pass
        self.assertEqual(rows[0]['roll_contact'],
                         passes[f2_index]['friction_source']['roll_contact'])
        self.assertEqual(rows[1]['roll_contact'],
                         passes[f1_index]['friction_source']['roll_contact'])
        self.assertNotEqual(rows[0]['friction_used'], rows[1]['friction_used'])

    def test_the_views_name_each_pass_by_its_own_values(self):
        from physicroll import band_plain as bpl
        view = bpl.setup_view(self.res)
        f1 = next(p for p in view['passes'] if not p.get('is_case_pass')
                  and p['label'] == sc.CASE_PASS_LABEL)
        used = next(p for p in self.res['setup_check']['passes']
                    if p['label'] == sc.CASE_PASS_LABEL)['friction_source']['friction_used']
        self.assertIn(bpl._fric(used), f1['friction']['line'])
        html = brep.render_band_report(self.res)
        table = html[html.index('<h3>Friction of the route passes</h3>'):]
        table = table[:table.index('</table>')]
        self.assertEqual(table.count('the pass under study'), 1)


class ConditionLineTest(unittest.TestCase):
    """The condition line appears in every text of the pass that names its friction and
    nowhere else."""

    def test_every_text_that_names_the_friction(self):
        res = R['result']
        hits = sorted(p for p, t in strings(res) if COND in t)
        passes = res['setup_check']['passes']
        rf = res['process']['route_friction']['rows']
        want = sorted([f'.setup_check.passes[{i}].friction_source.words'
                       for i in range(len(passes))]
                      + [f'.process.route_friction.rows[{i}].words' for i in range(len(rf))])
        self.assertEqual(hits, want)
        for r in rf:
            self.assertEqual(r['roll_contact']['status'],
                             'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT')
        f2 = by_code(res)['F2']['friction_source']
        for r in rf:
            if r['is_case_pass']:
                self.assertEqual(r['roll_contact'], f2['roll_contact'])
                self.assertEqual(r['words'], f2['words'])

    def test_the_report_carries_it_under_each_pass_and_in_the_tables(self):
        html = brep.render_band_report(R['result'])
        part = html[html.index('<section class="sc">'):]
        part = part[:part.index('</section>')]
        for code in KEEP:
            p = by_code(R['result'])[code]
            head = part.index(f'<span class="pn">{brep._e(p["pass_name"])}</span>')
            table = part.index('<table', head)
            self.assertIn(brep._e(p['friction_source']['words']), part[head:table])
        # the per-pass lines (2) and the process table's sentences (3)
        self.assertEqual(html.count(brep._e(COND)), 5)
        keys = html[html.index('Key model numbers'):]
        keys = keys[:keys.index('</table>')]
        self.assertIn('computed at the upper end', keys)
        self.assertNotIn('None', keys)

    def test_two_uncertainties_are_worded_apart(self):
        w = by_code(R['result'])['F2']['friction_source']['words']
        ends, cond = w.split(COND)
        self.assertIn('flow stress gives', ends)
        self.assertNotIn('roll contact', ends)
        self.assertIn('from the roll contact alone', cond)
        self.assertIn('separate uncertainty and is not added to it', cond)
        self.assertNotIn('5 %', cond)


class StatusTest(unittest.TestCase):
    """The other statuses of 2.2 on stated values; L15."""

    @staticmethod
    def state(levels):
        return {'width': {'roll_stack': {'status': 'UNVALIDATED_ROLL_STACK_SCREENING',
                                         'levels': levels}}}

    @staticmethod
    def level(screw, strip, kiss=0.0, status='COMPUTED'):
        return {'status': status, 'base': {'screw_load_n': screw, 'strip_force_n': strip,
                                           'kiss_force_n': kiss}}

    def never(self, force):
        raise AssertionError('no lower end is backed out here')

    def test_no_state_and_no_roll_stack(self):
        rc = sc.roll_contact(None, 'NOT_SELECTED', 0.03, 1e6, self.never)
        self.assertEqual(rc['status'], 'NOT_COMPUTED_FOR_THIS_PASS')
        self.assertEqual(rc['reason'], 'this pass was not computed on its own')
        rc = sc.roll_contact({'width': {'roll_stack': {'status': 'NOT_SUPPLIED',
                                                       'not_supplied': True}}},
                             '', 0.03, 1e6, self.never)
        self.assertEqual(rc['status'], 'NOT_COMPUTED_FOR_THIS_PASS')
        self.assertEqual(bp.roll_contact_words(rc), bp.ROLL_CONTACT_SENTENCE)

    def test_not_in_force_and_rounding(self):
        p = 851621.422299666
        lv = {'pointwise': self.level(p, p - math.ulp(p)),
              'kernel': self.level(8.5e5, 8.5e5)}
        rc = sc.roll_contact(self.state(lv), '', 0.03, 8.52e5, self.never)
        self.assertEqual(rc['status'], 'ROLL_CONTACT_NOT_IN_FORCE')
        self.assertTrue(rc['levels']['pointwise']['other_force_is_rounding'])
        self.assertGreater(rc['levels']['pointwise']['other_force_n'], 0)
        self.assertNotIn(COND, bp.roll_contact_words(rc))

    def test_a_level_that_did_not_converge_is_not_read(self):
        """L15: the kernel level did not converge and its large contact is not read."""
        lv = {'pointwise': self.level(1e6, 1e6),
              'kernel': self.level(1.5e6, 1e6, 5e5, status='BASE_NOT_CONVERGED')}
        rc = sc.roll_contact(self.state(lv), '', 0.03, 1e6, self.never)
        self.assertEqual(rc['status'], 'ROLL_CONTACT_NOT_IN_FORCE')
        self.assertEqual(sorted(rc['levels']), ['pointwise'])
        self.assertIn('kernel', rc['levels_not_read'])
        lv['pointwise']['status'] = 'BASE_NOT_CONVERGED'
        rc = sc.roll_contact(self.state(lv), '', 0.03, 1e6, self.never)
        self.assertEqual(rc['status'], 'ROLL_CONTACT_NOT_ESTABLISHED')
        self.assertIn('did not converge', rc['reason'])
        text = bp.roll_contact_words(rc)
        self.assertIn('not established', text)
        self.assertIn(bp.ROLL_CONTACT_SENTENCE, text)

    def test_touching_with_and_without_a_lower_end(self):
        lv = {'pointwise': self.level(1.2e6, 1.0e6, 2.0e5), 'kernel': self.level(1.2e6, 0.95e6,
                                                                                  2.5e5)}
        seen = []

        def lower(force):
            seen.append(force)
            return {'status': 'FOUND', 'value': 0.028, 'model': 'experimental_mattress'}
        rc = sc.roll_contact(self.state(lv), '', 0.031, 1.2e6, lower)
        self.assertEqual(seen, [1.2e6 - 2.5e5])
        self.assertEqual((rc['lower_friction'], rc['upper_friction']), (0.028, 0.031))
        self.assertEqual(rc['other_force_level'], 'kernel')
        text = bp.roll_contact_words(rc)
        self.assertTrue(text.startswith(COND))
        self.assertIn('between 0.028 and 0.031', text)
        self.assertIn('computed at 0.031', text)

        def refused(force):
            return {'status': 'BELOW_MODEL_REACH', 'value': None, 'model': 'hitchcock',
                    'reach': {'force_at_edge_n': 9e5, 'edge_friction': 0.02,
                              'edge_reason': 'the model finds no neutral point'}}
        rc = sc.roll_contact(self.state(lv), '', 0.031, 1.2e6, refused)
        self.assertIsNone(rc['lower_friction'])
        text = bp.roll_contact_words(rc)
        self.assertIn('at or below 0.031', text)
        self.assertIn('no lower end was found', text)
        bend = {'pointwise': self.level(1.1e6, 1.0e6, 0.0)}
        rc = sc.roll_contact(self.state(bend), '', 0.031, 1.1e6, lower)
        self.assertEqual(rc['cause'], 'bending_on_the_screws')
        self.assertIn('bending force is carried on the screws', bp.roll_contact_words(rc))

    def test_every_status_is_worded_plainly(self):
        cases = [{'status': 'NOT_COMPUTED_FOR_THIS_PASS'},
                 {'status': 'ROLL_CONTACT_NOT_IN_FORCE'},
                 {'status': 'ROLL_CONTACT_NOT_ESTABLISHED', 'reason': 'no level converged'},
                 {'status': 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', 'cause': 'roll_contact',
                  'upper_friction': 0.0334, 'lower_friction': 0.0283},
                 {'status': 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', 'cause': 'roll_contact',
                  'upper_friction': 0.0334, 'lower_friction': 0.0283, 'rows_at_both_ends': True,
                  'one_end_parts': ['the route rows', 'the sections of the result outside the '
                                    'set-up check']},
                 {'status': 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', 'cause': 'roll_contact',
                  'upper_friction': 0.0334, 'lower_friction': 0.0283, 'rows_at_both_ends': False,
                  'lower_state': {'status': 'NOT_ESTABLISHED',
                                  'reason': 'the pass could not be computed at friction 0.0283'}},
                 {'status': 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', 'cause': 'roll_contact',
                  'upper_friction': 0.0334, 'lower_friction': None,
                  'lower_back_out': {'status': 'MODEL_REJECTS_THE_PASS', 'model': 'hitchcock',
                                     'reach': {'edge_reason': 'the model refuses the pass'}}}]
        self.assertEqual(sorted({c['status'] for c in cases}), sorted(bp.ROLL_CONTACT_STATUSES))
        for c in cases:
            clean(self, bp.roll_contact_words(c))
            row = estimated_row(c)
            clean(self, bp.route_friction_words(row))
            clean(self, bp.friction_cell_words(row))


def estimated_row(rc, fs_source='estimated'):
    return {'label': 'S1', 'is_case_pass': False,
            'measured': {'measured_roll_force_n': 8.52e5, 'measured_provenance': 'log'},
            'flow_stress_used_pa': 1.8e8, 'flow_stress_source': fs_source,
            'model': 'hitchcock', 'friction_source': 'backed_out_of_logged_force',
            'friction_used': 0.0193,
            'back_out': {'status': 'FOUND', 'value': 0.0193, 'model': 'hitchcock'},
            'flow_stress_ends': {'step_fraction': 0.05,
                                 'lower': {'status': 'FOUND', 'value': 0.0216},
                                 'higher': {'status': 'FOUND', 'value': 0.0174}},
            'roll_contact': rc}


class EstimatedFlowStressTest(unittest.TestCase):
    """A pass whose flow stress came from the estimate action (A3 (b)): the words say so and
    carry the estimate's weakness; the once-per-pass line names the estimate."""

    def test_the_words_and_the_line(self):
        row = estimated_row({'status': 'ROLL_CONTACT_NOT_IN_FORCE'})
        text = bp.route_friction_words(row)
        self.assertIn(f'{bp.ESTIMATE_WORDS} of 180 MPa', text)
        self.assertIn(bp.ESTIMATE_SENTENCE, text)
        self.assertIn('too high and the friction worked out of the force too low', text)
        line = sc._held_words(row, ['thickness', 'flatness'])
        self.assertIn(f'{bp.ESTIMATE_WORDS} of 180 MPa', line)
        self.assertIn('holds only the roll force against the mill\'s maximum', line)
        clean(self, text)
        clean(self, line)
        line = sc._held_words(estimated_row({}, 'entered'), ['thickness'])
        self.assertIn('your flow stress of 180 MPa', line)
        self.assertNotIn('estimated', line)


R2 = {}


class ClosureFrictionSourceTest(unittest.TestCase):
    """Review: with the friction computed by the tool's law (``use_computed_friction``) the
    per-pass record of the set-up check names the law's friction, with and without a logged
    force; the law off keeps "as you entered it". Function level on the effective case of
    ``band_diagnosis._process_inputs`` (no set-up run)."""

    def record(self, case):
        from tests.test_route_friction import process
        eff, out, _ = process(case) if case['pass'].get('measured_roll_force_n') else (
            None, None, None)
        if eff is None:
            eff = copy.deepcopy(case)
            out = bd._process_inputs(eff, bd._BiteCache(eff), [])
        ctx = type('Ctx', (), {})()
        ctx.case = eff
        ctx.route_friction = sc.route_friction_rows({'process': out})
        p = {'label': 'F2', 'is_case_pass': True, 'src': eff['pass']}
        return eff, sc.friction_source(ctx, p, [])

    def test_logged_force_and_the_law(self):
        from tests.test_route_friction import closure_case
        eff, fs = self.record(closure_case())
        self.assertEqual((fs['source'], fs['friction_used']),
                         ('computed_closure', eff['pass']['friction_coefficient']))
        self.assertAlmostEqual(fs['friction_used'], 0.062, delta=5e-4)
        self.assertIn('from the tool\'s friction law', fs['words'])
        self.assertIn('the friction you entered, 0.03, is not used', fs['words'])
        self.assertNotIn('as you entered it', fs['words'])
        self.assertEqual(TOKEN.findall(fs['words']), [])
        for w in FORBIDDEN:
            self.assertNotIn(w, fs['words'].lower())

    def test_no_logged_force(self):
        from tests.test_route_friction import closure_case
        case = closure_case()
        for k in bp.LOGGED_FORCE_KEYS:
            case['pass'].pop(k, None)
        eff, fs = self.record(case)
        self.assertEqual((fs['source'], fs['friction_used']),
                         ('computed_closure', eff['pass']['friction_coefficient']))
        self.assertNotEqual(fs['friction_used'], 0.03)
        self.assertTrue(fs['words'].startswith('Friction 0.062 from the tool\'s friction law'))
        case['tribology']['use_computed_friction'] = False
        eff, fs = self.record(case)
        self.assertEqual((fs['source'], fs['friction_used'], fs['words']),
                         ('entered', 0.03, 'Friction 0.03 as you entered it.'))


def committed(name):
    if name not in R2:
        R2[name] = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
    return R2[name]


class ForcesDemoTest(unittest.TestCase):
    """The committed forces demo (2.3) and its report (2.4)."""

    def test_the_demo_case(self):
        base = json.loads(SCEN.read_text(encoding='utf-8'))
        case = json.loads(FORCES_SCEN.read_text(encoding='utf-8'))
        self.assertIsNone(case['setup_check']['sensitivity'])
        self.assertTrue(case['synthetic'])
        route = case['setup_check']['route_labels']
        for row in [case['pass']] + [r for r in case['schedule'] if r['label'] in route]:
            self.assertIsNone(row['friction_coefficient'])
            self.assertTrue(row['measured_provenance'].startswith('synthetic'))
            self.assertIn('not a mill', row['measured_provenance'])
            self.assertNotIn(bp.ESTIMATE_MARKER, row)
        old = {r['label']: r for r in base['schedule']}
        for row in case['schedule']:
            keep = {k: v for k, v in row.items() if k not in bp.LOGGED_FORCE_KEYS
                    and k != 'friction_coefficient'}
            self.assertEqual(keep, {k: v for k, v in old[row['label']].items()
                                    if k != 'friction_coefficient'})
        # the forces are the committed set-up demo's screw loads rounded to three figures
        # (the pass under study's from its main result; the strip force where nothing else
        # is on the screws)
        demo = committed('setup-check-demo')
        p = demo['width']['roll_stack']['levels']['pointwise']['base']['screw_load_n']
        self.assertEqual(case['pass']['measured_roll_force_n'], float(f'{p:.3g}'))
        f1 = next(e for e in demo['setup_check']['per_pass_engine']['passes']
                  if e['label'].startswith('F1'))['values']
        f1_load = (f1['separating_force_n'] + f1['roll_stack_levels']['pointwise']['kiss_force_n'])
        row = {r['label'][:2]: r for r in case['schedule']}
        self.assertAlmostEqual(row['F1']['measured_roll_force_n'] / f1_load, 1, delta=0.005)

    def test_frictions_against_the_0_03_the_forces_were_made_with(self):
        r = committed('setup-check-forces-demo')
        p = by_code(r)
        for code in ('S1', 'S2', 'S3'):
            fs = p[code]['friction_source']
            self.assertEqual(fs['roll_contact']['status'], 'ROLL_CONTACT_NOT_IN_FORCE', code)
            self.assertAlmostEqual(fs['friction_used'], 0.03, delta=0.01 * 0.03)
            self.assertEqual(fs['model'], 'hitchcock')
        for code in ('F1', 'F2'):
            fs = p[code]['friction_source']
            rc = fs['roll_contact']
            self.assertEqual(rc['status'], 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', code)
            self.assertLess(rc['lower_friction'], 0.03, code)
            self.assertGreater(rc['upper_friction'], 0.03, code)
            self.assertEqual(fs['model'], 'experimental_mattress')
        self.assertAlmostEqual(p['F2']['friction_source']['friction_used'], 0.0334, delta=5e-5)
        self.assertAlmostEqual(p['F1']['friction_source']['friction_used'], 0.031, delta=1e-4)
        self.assertEqual(r['process']['route_friction']['rows'][0]['label'], 'case pass')
        self.assertIn(bp.ROUTE_FRICTION_FLAG, r['flags'])

    def test_rows_resting_on_the_flow_stress(self):
        r = committed('setup-check-forces-demo')
        html = (ART / 'setup-check-forces-demo.report.html').read_text(encoding='utf-8')
        marks = 0
        for p in r['setup_check']['passes']:
            fs = p['friction_source']
            ids = [x['class_id'] for x in p['rows']]
            self.assertEqual(fs['rests_on_flow_stress'],
                             [c for c in ids if bp.FORCE_HELD_RESULTS.get(c, {}).get('held')
                              is False])
            self.assertIn('mill_force', fs['held_by_logged_force'])
            self.assertIn(f'the {len(fs["rests_on_flow_stress"])} rows marked', fs['held_words'])
            marks += len(fs['rests_on_flow_stress'])
            clean(self, fs['held_words'])
        self.assertEqual(html.count(f'<span class="tag">{brep.SC_RESTS_TAG}</span>'), marks)

    def test_the_report_lines(self):
        r = committed('setup-check-forces-demo')
        html = (ART / 'setup-check-forces-demo.report.html').read_text(encoding='utf-8')
        # (the committed page and a page rendered from the committed result differ in the
        # order of the material lists, SPEC24 A11 (f); the lines below are read from both)
        again = brep.render_band_report(r)
        self.assertIn('<h3>Friction of the route passes</h3>', html)
        for p in r['setup_check']['passes']:
            fs = p['friction_source']
            for page in (html, again):
                self.assertIn(f'<p class="note">{brep._e(fs["words"])}</p>', page)
            clean(self, fs['words'])
            self.assertEqual(COND in fs['words'], p['label'][:2] in ('F1', 'F2'))
        text = re.sub(r'<[^>]+>', ' ', html)
        for m in re.finditer(r'[Ff]riction[^.]{0,80}', text):
            self.assertNotIn('None', m.group(0))
        self.assertEqual(html.count(brep._e(COND)), 2 + 3)    # per pass, process sentences

    def test_f2_bending_no_longer_reads_outside(self):
        """The review's case: computed at the upper end alone, F2's bending for a flat strip
        read outside the bending range; at 0.03 it is within. Over the range it depends on
        the friction, with both ends shown."""
        p = by_code(committed('setup-check-forces-demo'))['F2']
        row = next(r for r in p['rows'] if r['class_id'] == 'bending_range')
        self.assertNotIn(row['status'], sc.OUTSIDE_STATUSES)
        self.assertEqual(row['status'], sc.RANGE_STATUS)
        low, up = (e['row'] for e in row['friction_range']['ends'])
        self.assertEqual(kind(low['status']), 'within')
        self.assertEqual(kind(up['status']), 'outside')
        self.assertIn('depends on the friction', row['sentence'])
        rc = p['friction_source']['roll_contact']
        self.assertTrue(rc['rows_at_both_ends'])
        self.assertEqual(rc['lower_state']['force_n'], rc['lower_force_n'])
        html = (ART / 'setup-check-forces-demo.report.html').read_text(encoding='utf-8')
        self.assertIn(brep._e(row['friction_range']['margin_words']), html)

    def test_the_set_up_demo_reads_entered(self):
        for name in ('setup-check-demo', 'along-coil-demo'):
            r = committed(name)
            html = (ART / f'{name}.report.html').read_text(encoding='utf-8')
            for p in r['setup_check']['passes']:
                fs = p['friction_source']
                self.assertEqual(sorted(fs), sorted(sc.FRICTION_SOURCE_KEYS))
                self.assertEqual((fs['source'], fs['friction_used']), ('entered', 0.03))
                self.assertEqual(fs['words'], 'Friction 0.03 as you entered it.')
            self.assertEqual(html.count('<p class="note">Friction 0.03 as you entered it.</p>'),
                             len(r['setup_check']['passes']))
            self.assertNotIn('Friction of the route passes', html)
            self.assertNotIn(brep.SC_RESTS_TAG, html)

    def test_the_guide_reads_the_artifact(self):
        r = committed('setup-check-forces-demo')
        p = by_code(r)
        guide = GUIDE.read_text(encoding='utf-8')
        start = guide.index('**Roll force in place of friction.**')
        para = ' '.join(guide[start:guide.index('### 3.14.1', start)].split())
        g = sc._g
        for code in ('F1', 'F2'):
            rc = p[code]['friction_source']['roll_contact']
            self.assertIn(f'{g(rc["lower_friction"])} to {g(rc["upper_friction"])}', para)
        for code in ('S1', 'S2', 'S3'):
            self.assertIn(g(p[code]['friction_source']['friction_used']), para)
        f2 = p['F2']['friction_source']['friction_used']
        self.assertIn(f'{g(100 * (f2 / 0.03 - 1))} %', para)
        self.assertIn(sc.q(p['F2']['friction_source']['roll_contact']['other_force_n'], 'N'),
                      para)
        bend = next(r for r in p['F2']['rows'] if r['class_id'] == 'bending_range')
        low = bend['friction_range']['ends'][0]['row']
        a, b = (sc._g(x / 1e3) for x in low['margin_range'])
        self.assertIn(f'{a} to {b} kN per chock of room', para)
        force = next(r for r in p['F2']['rows'] if r['class_id'] == 'mill_force')
        self.assertIn(force['friction_range']['value_words'], para)
        for code, force in zip(('S1', 'S2', 'S3', 'F1', 'F2'),
                               ('852 kN', '736 kN', '885 kN', '1.21 MN', '2.35 MN')):
            self.assertEqual(sc.q(p[code]['friction_source']['logged_roll_force_n'], 'N'), force)
            self.assertIn(f'{code} {force}', para)


if __name__ == '__main__':
    unittest.main()
