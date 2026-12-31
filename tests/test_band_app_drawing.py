"""What the band app draws is what the engine will simulate (SPEC16 review, findings 6 and 7).

The page draws only from the drawing model that ``/api/case/check`` and ``/api/case/edit``
compute from the BUILT case (``band_plain.drawing_model``). The invariant tested here: for every
answer state the page can reach, the model's per-nozzle levels are the levels the engine uses for
that case (``band_width.spray_layout``, the engine's own resolution of ``nozzle_levels`` and
``blocked_nozzle_indices``), they are what a run of that case reports (``thermal_steady.
nozzle_levels``), and after a nozzle edit they are exactly what the person set. Software
verification only; the screening itself is not validated against plant data.
"""
import copy
import itertools
import json
import random
import re
import shutil
import subprocess
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_sensors as bsensors
from physicroll import band_width as bw
from tests.test_band_app import ServerCase, fake_engine

WEAK = bpl.WEAK_NOZZLE_LEVEL


def engine_levels(case):
    """The nozzle levels the width model simulates for a case, from the engine itself."""
    return [float(x) for x in bw.spray_layout(case)['nozzle_levels']]


def engine_zones(case):
    """(start, end, nozzle numbers) of every shapemeter zone of a case, placed by the engine's
    measurement code, or None without a shapemeter."""
    m = case.get('measurement')
    if not isinstance(m, dict) or not isinstance(m.get('shapemeter'), dict):
        return None
    sec = bsensors.shapemeter_section(dict(case, measurement=bsensors.validate_measurement(m)),
                                      {})
    return [(z['start_m'], z['end_m'], [i + 1 for i in z['nozzle_indices'] or []])
            for z in sec['zones']]


def model_zones(out):
    sm = out['model']['shapemeter']
    return None if sm is None else [(z['start_m'], z['end_m'], z['nozzle_numbers'])
                                    for z in sm['zones']]


def model_levels(out):
    return [n['level'] for n in out['model']['header']['nozzles']]


class Api:
    """The calls the page makes, with the page's own bookkeeping of the answers."""

    def __init__(self, test, preset='foil_mill', case_file=None):
        self.t, self.preset, self.case_file = test, preset, case_file
        st, meta = test.client.json('GET', '/api/meta')
        test.assertEqual(st, 200)
        self.meta = {p['id']: p for p in meta['presets']}
        self.answers = copy.deepcopy(self.meta[preset]['answers']) if preset in self.meta \
            else None

    def body(self, **kw):
        b = {'preset': self.preset, 'answers': self.answers}
        if self.case_file is not None:
            b['case_file'] = self.case_file
        b.update(kw)
        return b

    def take(self, st, out):
        if st == 200 or 'answers_patch' in out:
            self.answers['values'].update(out.get('answers_patch') or {})
        return st, out

    def check(self):
        return self.take(*self.t.client.json('POST', '/api/case/check', self.body()))

    def edit(self, **edit):
        return self.take(*self.t.client.json('POST', '/api/case/edit', self.body(edit=edit)))

    def set(self, qid, value):
        self.answers['values'][qid] = value
        self.answers['origins'][qid] = 'estimated'
        return self.check()


class DrawnIsSimulatedTest(ServerCase):
    """Answer states (levels only, blocked numbers only, both agreeing and disagreeing, an
    opened case, after reconciliation, a variant, a reopened run): drawn levels = engine levels
    = what a run reports."""
    engine = None                                   # the real engine

    def assert_consistent(self, out, expected=None):
        drawn = model_levels(out)
        self.assertEqual(drawn, engine_levels(out['case']))
        if expected is not None:
            self.assertEqual(drawn, expected)
        reduced = [i + 1 for i, lv in enumerate(drawn) if lv < 1]
        cov = out['model']['coverage']
        self.assertTrue(cov['same_header'])
        self.assertEqual(cov['blocked_numbers'], reduced)
        self.assertEqual([i + 1 for i in out['case']['coolant']['blocked_nozzle_indices']],
                         reduced)
        return drawn

    def run_levels(self, rid):
        done, _ = self.wait(rid)
        self.assertEqual(done['run']['status'], 'done', done['run'].get('error'))
        result = json.loads((self.tmp / rid / 'result.json').read_text())
        ts = result['width']['thermal_steady']
        cov = result['screens']['spray_coverage']
        return ts['nozzle_levels'], cov['blocked_nozzle_indices']

    def submit(self, api):
        st, out = self.client.json('POST', '/api/runs', api.body(profile='quick'))
        self.assertEqual(st, 202, out)
        return out['id']

    def levels(self, marks, n=28):
        lv = [1.0] * n
        for i, x in marks.items():
            lv[i] = x
        return lv

    def test_answer_states_without_a_run(self):
        api = Api(self)
        # levels only
        api.answers['values']['nozzle_levels'] = self.levels({3: 0.0, 11: WEAK})
        st, out = api.check()
        self.assertEqual(st, 200, out)
        self.assert_consistent(out, self.levels({3: 0.0, 11: WEAK}))
        # blocked numbers only (an API client or an answers file from before the one-list rule)
        api.answers['values'].update(nozzle_levels=None, blocked_nozzles=[12])
        st, out = api.check()
        self.assert_consistent(out, self.levels({11: 0.0}))
        self.assertTrue(out['model']['header']['levels_known'])
        self.assertEqual(out['answers_patch']['blocked_nozzles'], None)
        self.assertEqual(api.answers['values']['nozzle_levels'], self.levels({11: 0.0}))
        # both, agreeing
        api.answers['values'].update(nozzle_levels=self.levels({11: 0.0}), blocked_nozzles=[12])
        st, out = api.check()
        self.assert_consistent(out, self.levels({11: 0.0}))
        # both, disagreeing: the blocked number wins for its nozzle, the levels for the rest
        api.answers['values'].update(nozzle_levels=self.levels({2: 0.45}), blocked_nozzles=[12])
        st, out = api.check()
        self.assert_consistent(out, self.levels({2: 0.45, 11: 0.0}))
        self.assertEqual([n['kind'] for n in out['reconciled']], ['moved'])
        # after reconciliation from a pitch change: 52 -> 60 mm resets (25 nozzles) ...
        st, out = api.set('nozzle_pitch', 60.0)
        self.assertEqual([n['kind'] for n in out['reconciled']], ['reset'])
        self.assert_consistent(out, [1.0] * 25)
        self.assertFalse(out['model']['header']['levels_known'])
        # ... 52 -> 53 mm keeps 28 nozzles and their marks, and moves them (finding 7)
        api.set('nozzle_pitch', 52.0)
        api.edit(op='set_blocked', numbers=[12])
        st, out = api.set('nozzle_pitch', 53.0)
        self.assertEqual(out['reconciled'], [])
        self.assert_consistent(out, self.levels({11: 0.0}))
        first = out['model']['header']['nozzles'][0]['position_m']
        self.assertAlmostEqual(first, 0.0345, places=9)
        self.assertEqual(first, bpl.nozzle_layout(out['case'])[0])

    def test_opened_case_with_blocked_12_and_all_ones_is_drawn_blocked_and_runs_healthy(self):
        # the reviewer's case: a case file with nozzle 12 blocked and an all-ones level list
        st, meta = self.client.json('GET', '/api/meta')
        foil = {p['id']: p for p in meta['presets']}['foil_mill']
        st, chk = self.client.json('POST', '/api/case/check', {'preset': 'foil_mill',
                                                                'answers': foil['answers']})
        case = copy.deepcopy(chk['case'])
        case['width_model']['nozzle_levels'] = [1.0] * 28
        case['width_model']['blocked_nozzle_indices'] = [11]
        case['coolant']['blocked_nozzle_indices'] = [11]
        st, opened = self.client.json('POST', '/api/case/open', {'case_file': case})
        self.assertEqual(st, 200, opened)
        model = opened['preset']['model']
        self.assertEqual(model['header']['nozzles'][11]['state'], 'blocked')
        api = Api(self, 'case_file', case)
        api.answers = opened['answers']
        self.assertIsNone(api.answers['values']['blocked_nozzles'])
        st, out = api.check()
        self.assertEqual(out['reconciled'], [])
        self.assert_consistent(out, self.levels({11: 0.0}))
        # cycle nozzle 12 back to healthy: blocked -> healthy
        st, out = api.edit(op='cycle', index=11)
        self.assertEqual(st, 200, out)
        self.assert_consistent(out, [1.0] * 28)
        run_levels, run_cov = self.run_levels(self.submit(api))
        self.assertEqual(run_levels[11], 1.0)
        self.assertEqual(run_levels, model_levels(out))
        self.assertEqual(run_cov, [])

    def test_variant_and_reopened_run(self):
        api = Api(self)
        api.answers['values']['nozzle_levels'] = self.levels({5: WEAK, 20: 0.0})
        st, out = api.check()
        drawn = self.assert_consistent(out, self.levels({5: WEAK, 20: 0.0}))
        base = self.submit(api)
        run_levels, run_cov = self.run_levels(base)
        self.assertEqual(run_levels, drawn)
        self.assertEqual(run_cov, [5, 20])
        # a what-if that blocks nozzle 9 (the page sends the result's levels with one changed)
        lv = list(run_levels)
        lv[8] = 0.0
        st, v = self.client.json('POST', f'/api/runs/{base}/variant',
                                 {'changes': {'nozzle_levels': lv}, 'profile': 'quick'})
        self.assertEqual(st, 202, v)
        var_levels, var_cov = self.run_levels(v['id'])
        self.assertEqual(var_levels, lv)
        self.assertEqual(var_cov, [5, 8, 20])
        # reopening either run draws what that run simulated
        for rid, want in ((base, run_levels), (v['id'], var_levels)):
            st, ro = self.client.json('GET', f'/api/runs/{rid}/reopen')
            self.assertEqual(st, 200, ro)
            st, out = self.client.json('POST', '/api/case/check',
                                       {'preset': ro['preset'], 'answers': ro['answers']})
            self.assertEqual(st, 200, out)
            self.assertEqual(self.assert_consistent(out), want)


def capture_engine(case):
    capture_engine.cases.append(case)
    return fake_engine(case)


capture_engine.cases = []


class EditSequenceTest(ServerCase):
    """A deterministic pseudo-random sequence of a few hundred edits through the calls the page
    makes. After every step the drawing model equals both what the person set and the engine's
    effective state of the case that would be submitted."""
    engine = staticmethod(capture_engine)
    STEPS = 300

    def expected_after(self, op, exp, n, arg=None):
        if op == 'clear':
            return None
        if op == 'all_healthy':
            return [1.0] * n
        new = list(exp) if exp is not None else [1.0] * n
        if op == 'cycle':
            new[arg] = WEAK if new[arg] >= 1 else 0.0 if new[arg] > 0 else 1.0
        elif op == 'set_level':
            new[arg[0]] = arg[1]
        elif op == 'set_blocked':
            if not arg and exp is None:
                return None
            for i in range(n):
                if i + 1 in arg:
                    new[i] = 0.0
                elif new[i] <= 0:
                    new[i] = 1.0
        return new

    def assert_state(self, api, out, exp, step):
        msg = f'step {step}'
        self.assertEqual(out['ok'], True, msg)
        n = len(bpl.nozzle_layout(out['case']))
        drawn = model_levels(out)
        self.assertEqual(len(drawn), n, msg)
        self.assertEqual(drawn, exp if exp is not None else [1.0] * n, msg)
        self.assertEqual(out['model']['header']['levels_known'], exp is not None, msg)
        self.assertEqual(api.answers['values'].get('nozzle_levels'), exp, msg)
        self.assertIsNone(api.answers['values'].get('blocked_nozzles'), msg)
        # the case that would be submitted, built by the submit route's own function
        preset = self.server.store.preset(api.body())
        case, notices, patch = self.server.store.build_case(api.answers, preset, for_run=True)
        self.assertEqual(patch, {}, msg)
        self.assertEqual(engine_levels(case), drawn, msg)
        self.assertEqual(engine_levels(out['case']), drawn, msg)
        self.assertEqual(out['model']['coverage']['blocked_numbers'],
                         [i + 1 for i, lv in enumerate(drawn) if lv < 1], msg)
        xs = [nz['position_m'] for nz in out['model']['header']['nozzles']]
        self.assertEqual(xs, bpl.nozzle_layout(case), msg)
        self.assertEqual(model_zones(out), engine_zones(case), msg)      # shapemeter zones
        self.assertIsNotNone(model_zones(out), msg)

    def test_pseudo_random_edit_sequence(self):
        rnd = random.Random(20261119)
        capture_engine.cases.clear()
        api = Api(self)
        api.answers['values'].update(shapemeter_zone_width=52.0, shapemeter_zone_count=24)
        st, out = api.check()
        exp = None
        counts = {}
        submitted = 0
        for step in range(self.STEPS):
            n = len(out['model']['header']['nozzles'])
            op = rnd.choice(['cycle'] * 5 + ['set_level'] * 3 + ['set_blocked'] * 3
                            + ['clear', 'all_healthy', 'pitch1', 'pitch8', 'barrel', 'reopen',
                               'zone_width', 'zone_count'])
            counts[op] = counts.get(op, 0) + 1
            if op == 'cycle':
                i = rnd.randrange(n)
                st, out = api.edit(op='cycle', index=i)
                exp = self.expected_after('cycle', exp, n, i)
            elif op == 'set_level':
                i, x = rnd.randrange(n), rnd.choice([0.0, 0.25, 0.45, 0.5, 0.8, 1.0])
                st, out = api.edit(op='set_level', index=i, level=x)
                exp = self.expected_after('set_level', exp, n, (i, x))
            elif op == 'set_blocked':
                cur = [k + 1 for k, lv in enumerate(exp or []) if lv <= 0]
                j = rnd.randrange(1, n + 1)
                nums = sorted(set(cur) ^ {j}) if rnd.random() < 0.8 else []
                st, out = api.edit(op='set_blocked', numbers=nums)
                exp = self.expected_after('set_blocked', exp, n, nums)
            elif op in ('clear', 'all_healthy'):
                st, out = api.edit(op=op)
                exp = self.expected_after(op, exp, n)
            elif op in ('zone_width', 'zone_count'):        # never touch the nozzle marks
                qid, v = (('shapemeter_zone_width', rnd.choice([26.0, 40.0, 52.0, 60.0]))
                          if op == 'zone_width' else
                          ('shapemeter_zone_count', rnd.randrange(8, 40)))
                st, out = api.set(qid, v)
                self.assertEqual(out['reconciled'], [], f'step {step}')
            elif op in ('pitch1', 'pitch8', 'barrel'):
                if op == 'barrel':
                    qid, v = 'barrel_length', rnd.choice([1450.0, 1500.0, 1520.0, 1560.0])
                else:
                    qid = 'nozzle_pitch'
                    cur = api.answers['values']['nozzle_pitch']
                    d = (1.0 if op == 'pitch1' else 8.0) * rnd.choice([-1, 1])
                    v = cur + d if 40.0 <= cur + d <= 70.0 else cur - d
                st, out = api.set(qid, v)
                n_new = len(out['model']['header']['nozzles'])
                if n_new != n and exp is not None:
                    self.assertEqual([x['kind'] for x in out['reconciled']], ['reset'])
                    exp = None
                else:
                    self.assertEqual(out['reconciled'], [], f'step {step}')
            else:                                   # run, then "Change the answers"
                st, run = self.client.json('POST', '/api/runs', api.body(profile='quick'))
                self.assertEqual(st, 202, run)
                done, _ = self.wait(run['id'])
                self.assertEqual(done['run']['status'], 'done')
                submitted += 1
                self.assertEqual(engine_levels(capture_engine.cases[-1]),
                                 exp if exp is not None else [1.0] * n)
                st, ro = self.client.json('GET', f'/api/runs/{run["id"]}/reopen')
                self.assertEqual(st, 200, ro)
                api.preset = ro['preset']
                api.answers = ro['answers']
                st, out = api.check()
            self.assertEqual(st, 200, (step, op, out))
            self.assert_state(api, out, exp, step)
        self.assertGreaterEqual(min(counts.values()), 3, counts)
        self.assertGreater(submitted, 0)


class EditRuleTest(ServerCase):
    """The edit rule's edges: "Don't know" stays until something is marked; refusals."""
    engine = staticmethod(fake_engine)

    def test_dont_know_stays_until_marked(self):
        api = Api(self)
        st, out = api.edit(op='set_blocked', numbers=[])
        self.assertEqual(st, 200)
        self.assertIsNone(api.answers['values']['nozzle_levels'])
        self.assertFalse(out['model']['header']['levels_known'])
        st, out = api.edit(op='set_blocked', numbers=[3])
        self.assertEqual(model_levels(out)[2], 0.0)
        st, out = api.edit(op='set_blocked', numbers=[])
        self.assertEqual(api.answers['values']['nozzle_levels'], [1.0] * 28)   # marked: known
        self.assertTrue(out['model']['header']['levels_known'])

    def test_refused_edits_change_nothing(self):
        api = Api(self)
        before = copy.deepcopy(api.answers)
        for edit, q in (({'op': 'cycle', 'index': 28}, 'nozzle_levels'),
                        ({'op': 'set_level', 'index': 0, 'level': 1.5}, 'nozzle_levels'),
                        ({'op': 'set_blocked', 'numbers': [0]}, 'blocked_nozzles'),
                        ({'op': 'set_blocked', 'numbers': [2.5]}, 'blocked_nozzles'),
                        ({'op': 'explode'}, 'nozzle_levels')):
            st, out = self.client.json('POST', '/api/case/edit', api.body(edit=edit))
            self.assertEqual(st, 400, edit)
            self.assertEqual(out['error']['question'], q, edit)
        self.assertEqual(api.answers, before)
        st, out = self.client.json('POST', '/api/case/edit', api.body(edit='cycle'))
        self.assertEqual(st, 400)

    def test_no_header_starting_point(self):
        api = Api(self, 'example_bearing_order')
        st, out = api.check()
        self.assertIsNone(out['model']['header'])
        self.assertFalse(out['model']['coverage']['same_header'])
        st, out = api.edit(op='cycle', index=0)
        self.assertEqual(st, 400)
        self.assertIn('no spray header to mark', out['error']['text'])

    def test_coverage_numbers_of_an_opened_case_that_disagree_are_shown_not_dropped(self):
        st, meta = self.client.json('GET', '/api/meta')
        foil = {p['id']: p for p in meta['presets']}['foil_mill']
        st, chk = self.client.json('POST', '/api/case/check', {'preset': 'foil_mill',
                                                                'answers': foil['answers']})
        case = copy.deepcopy(chk['case'])
        case['coolant']['blocked_nozzle_indices'] = [3]       # nozzle 4, only in the coverage
        st, opened = self.client.json('POST', '/api/case/open', {'case_file': case})
        self.assertEqual(opened['answers']['values']['coverage_blocked_nozzles'], [4])
        api = Api(self, 'case_file', case)
        api.answers = opened['answers']
        body = api.body(profile='quick')
        st, out = self.client.json('POST', '/api/runs', body)     # not run unseen
        self.assertEqual(st, 409)
        st, out = api.check()
        self.assertEqual([(n['question'], n['kind']) for n in out['reconciled']],
                         [('nozzle_levels', 'reset')])
        self.assertIn('only for the simple coverage check', out['reconciled'][0]['text'])
        self.assertEqual(model_levels(out)[3], 0.0)
        st, out = self.client.json('POST', '/api/runs', api.body(profile='quick'))
        self.assertEqual(st, 202, out)

    def test_worked_examples_round_trip_to_the_same_simulated_nozzles(self):
        st, meta = self.client.json('GET', '/api/meta')
        for p in meta['presets']:
            preset = self.server.store.presets[p['id']]
            st, out = self.client.json('POST', '/api/case/check', {'preset': p['id'],
                                                                    'answers': p['answers']})
            self.assertEqual(st, 200, p['id'])
            self.assertEqual(out['reconciled'], [], p['id'])
            self.assertEqual(out['case']['coolant'], preset['case']['coolant'], p['id'])
            if preset['case'].get('width_model'):
                self.assertEqual(engine_levels(out['case']), engine_levels(preset['case']))
                # the side panel and the last pass read the way in, which these answers leave out
                self.assertEqual(out['model'], p['model'] | {
                    k: out['model'][k] for k in ('side', 'last_pass')})


NODE = shutil.which('node')
STRIP_HARNESS = r"""
var window = {innerWidth: %(width)d}, app = {clientWidth: %(width)d};
function esc(x) { return String(x).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }
function mmInt(m) { return Math.round(m * 1000) + ' mm'; }
function mmSmall(m) { return (m * 1000).toFixed(1) + ' mm'; }
function sig(x) { return String(x); }
function um(m) { return (m * 1e6).toFixed(1) + ' um'; }
%(code)s
var out = [];
JSON.parse(%(cases)s).forEach(function (o) { out.push(drawStrip(o)); });
console.log(JSON.stringify(out));
"""


def drawn_strips(cases, width=1200):
    """The SVG text of the page's own drawStrip (from the built assets) for each option set."""
    js = assets.APP_JS
    code = js[js.index('var W = 1000'):js.index('function legend(')]
    src = STRIP_HARNESS % {'width': width, 'code': code, 'cases': json.dumps(json.dumps(cases))}
    out = subprocess.run([NODE, '-e', src], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def strip_layout(svg):
    """Roll bar bottom, strip top, baseline of the roll-growth line and the candidate letters
    (x, baseline y) of one drawn strip."""
    roll = re.search(r'class="workroll" x="[^"]+" y="([^"]+)" width="[^"]+" height="([^"]+)"', svg)
    strip = re.search(r'class="strip" data-strip="1" x="[^"]+" y="([^"]+)"', svg)
    base = re.search(r'class="tick" stroke-dasharray="2 3"', svg)
    y0 = float(re.search(r'y1="([^"]+)" y2="[^"]+" class="tick" stroke-dasharray', svg).group(1)) \
        if base else None
    letters = [(float(x), float(y)) for x, y in
               re.findall(r'<text x="([^"]+)" y="([^"]+)"[^>]*class="predletter"', svg)]
    return float(roll.group(1)) + float(roll.group(2)), float(strip.group(1)), y0, letters


@unittest.skipUnless(NODE, 'needs node to run the page script')
class StripLettersTest(unittest.TestCase):
    """Candidate letters stacked over close marks keep clear of the work-roll bar, its label
    and the roll-growth line; without letters the strip sits where it always did."""

    def base(self, **kw):
        nozzles = [{'index': i, 'number': i + 1, 'pos': 0.03 + 0.052 * i, 'level': 1.0}
                   for i in range(28)]
        o = {'barrel': 1.5, 'edge': 0.15, 'width': 1.2, 'rows': 1, 'nozzles': nozzles,
             'label': 'strip', 'bands': [{'x': 0.62}, {'x': 0.99}]}
        o.update(kw)
        return o

    def result(self, positions):
        z = [0.015 * i for i in range(101)]
        return {'tolerance_m': 0.013,
                'thermal_profile': {'z_m': z, 'local_deviation_m': [1e-6 * (i == 40) for i in
                                                                    range(101)]},
                'predicted': [{'kind': k, 'label': k, 'positions_m': xs} for k, xs in positions],
                'matches': []}

    def test_letters_clear_the_roll_bar(self):
        kinds = ('steady_stripes', 'blocked_or_low_level_nozzles', 'event_nozzles',
                 'event_stripe_peaks', 'two_tone')
        cases = [
            self.result([('steady_stripes', [0.62]), ('blocked_or_low_level_nozzles', [0.615]),
                         ('event_nozzles', [0.985, 1.03]), ('event_stripe_peaks', [0.99])]),
            # more close marks than rows: the letters stop at the largest stack (the rest are
            # left out, never drawn over another; package 5)
            self.result([(k, [0.62 + 0.001 * i]) for i, k in enumerate(kinds)]),
            self.result([('steady_stripes', [0.9])]),
        ]
        for width in (1200, 390):
            for off_centre in (False, True):
                for rows in (1, 3):
                    opts = [self.base(result=r, rows=rows,
                                      edge=0.05 if off_centre else 0.15) for r in cases]
                    for o, svg in zip(opts, drawn_strips(opts, width)):
                        roll_bottom, top, y0, letters = strip_layout(svg)
                        stacked = len({y for _, y in letters})       # rows of letters
                        with self.subTest(width=width, off_centre=off_centre, rows=rows,
                                          stacked=stacked):
                            self.assertTrue(letters)
                            # package 5 (A9): at most two fixed rows on a phone, four on a
                            # wide screen; letters of one row never touch
                            self.assertLessEqual(stacked, 2 if width < 600 else 4)
                            for (xa, ya), (xb, yb) in itertools.combinations(letters, 2):
                                if ya == yb:
                                    self.assertGreaterEqual(abs(xa - xb), 11)
                            # a 12 px bold capital reaches about 9 px above its baseline
                            self.assertGreater(min(y for _, y in letters) - 10, roll_bottom)
                            self.assertGreater(top, max(y for _, y in letters))
                            self.assertLess(y0, roll_bottom - 14)
                        # rows 15 units apart (package 5: 13 let stacked letters touch)
                        self.assertEqual(top - roll_bottom, 20 + 15 * (max(
                            round((top - 4 - y) / 15) for _, y in letters)))

    def test_no_gap_without_letters(self):
        for width in (1200, 390):
            plain, with_line = drawn_strips([self.base(), self.base(result={
                'thermal_profile': self.result([])['thermal_profile']})], width)
            for svg in (plain, with_line):
                roll_bottom, top, _, letters = strip_layout(svg)
                self.assertEqual(letters, [])
                self.assertEqual(top - roll_bottom, 20)


PICTURE_HARNESS = r"""
function esc(x) { return String(x).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'); }
%(cards)s
%(pictos)s
console.log(JSON.stringify({cards: PICK_ART, pictos: {tension_lines: picto('tension_lines', true),
                                                     herringbone: picto('herringbone', true)}}));
"""


def drawn_pictures():
    """The step-1 direction cards and the top-view cause pictograms, from the built assets."""
    js = assets.APP_JS
    cards = js[js.index('var PICK_DIR'):js.index('function pickCard(')]
    pictos = js[js.index('var STRK'):js.index('function alongSvg(')]
    src = PICTURE_HARNESS % {'cards': cards, 'pictos': pictos}
    out = subprocess.run([NODE, '-e', src], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def subpaths(d):
    """The polylines of an SVG path made of M/m, L/l, H/h and V/v commands (absolute points)."""
    out, x, y = [], 0.0, 0.0
    for cmd, args in re.findall(r'([MmLlHhVv])([^MmLlHhVv]*)', d):
        nums = [float(n) for n in re.findall(r'-?\d*\.?\d+', args)]
        if cmd in 'Hh':
            pairs = [(n, None) for n in nums]
        elif cmd in 'Vv':
            pairs = [(None, n) for n in nums]
        else:
            pairs = list(zip(nums[::2], nums[1::2]))
        for i, (a, b) in enumerate(pairs):
            rel = cmd.islower()
            nx = x if a is None else (x + a if rel else a)
            ny = y if b is None else (y + b if rel else b)
            x, y = nx, ny
            if cmd in 'Mm' and i == 0:
                out.append([(x, y)])
            else:
                out[-1].append((x, y))
    return out


def arrow_of(path):
    """(tail, tip) of an arrow drawn as a shaft and a head (a path's d, or its subpaths): the
    tip is the shaft end that the head's apex sits on."""
    shaft, head = (subpaths(path) if isinstance(path, str) else path)[:2]
    apex = head[len(head) // 2]
    a, b = shaft[0], shaft[-1]
    d = lambda p: (p[0] - apex[0]) ** 2 + (p[1] - apex[1]) ** 2
    return (a, b) if d(b) < d(a) else (b, a)


def unit(v):
    n = (v[0] ** 2 + v[1] ** 2) ** 0.5
    return (v[0] / n, v[1] / n)


def cos_between(u, v):
    u, v = unit(u), unit(v)
    return abs(u[0] * v[0] + u[1] * v[1])


@unittest.skipUnless(NODE, 'needs node to run the page script')
class PictureDirectionTest(unittest.TestCase):
    """Every top view of the strip runs up the page, as in the strip drawing: its arrow points
    up, lengthwise marks lie parallel to the arrow and marks across the strip perpendicular to
    it. Read from the drawn SVG geometry, not from its text."""

    @classmethod
    def setUpClass(cls):
        import xml.etree.ElementTree as ET
        cls.ET = ET
        cls.pics = drawn_pictures()
        main = drawn_strips([StripLettersTest().base()], 1200)[0]
        g = re.search(r'<g class="rolldir"[^>]*><path d="([^"]+)"', main)
        tail, tip = arrow_of(g.group(1))
        cls.main_dir = unit((tip[0] - tail[0], tip[1] - tail[1]))

    def parse(self, svg):
        root = self.ET.fromstring(svg)
        return [e for e in root.iter() if e.tag in ('rect', 'path', 'text', 'g')]

    def card(self, key):
        els = self.parse(self.pics['cards'][key])
        rects = [e for e in els if e.tag == 'rect']
        strip, marks = rects[0], [r for r in rects[1:] if r.get('fill') == 'var(--ink)']
        arrow = [e for e in els if e.tag == 'path'][0]
        sx0, sw = float(strip.get('x')), float(strip.get('width'))
        sy0, sh = float(strip.get('y')), float(strip.get('height'))
        axes = [(float(r.get('width')), 0.0) if float(r.get('width')) > float(r.get('height'))
                else (0.0, float(r.get('height'))) for r in marks]
        centres = [(float(r.get('x')) + float(r.get('width')) / 2,
                    float(r.get('y')) + float(r.get('height')) / 2) for r in marks]
        return {'strip': (sx0, sy0, sx0 + sw, sy0 + sh), 'axes': axes, 'centres': centres,
                'arrow': arrow_of(arrow.get('d')), 'arrow_d': arrow.get('d'),
                'labels': [(t.get('x'), t.get('y'), t.get('font-size'), t.text)
                           for t in els if t.tag == 'text']}

    def test_the_main_drawing_runs_up_the_page(self):
        self.assertAlmostEqual(self.main_dir[0], 0.0)
        self.assertAlmostEqual(self.main_dir[1], -1.0)

    def test_direction_cards_agree_with_their_arrow_and_the_drawing(self):
        along, across = self.card('longitudinal'), self.card('transverse')
        for c in (along, across):
            tail, tip = c['arrow']
            arrow = (tip[0] - tail[0], tip[1] - tail[1])
            self.assertAlmostEqual(cos_between(arrow, self.main_dir), 1.0)   # same way as drawing
            self.assertLess(tip[1], tail[1])                                  # points up the page
            self.assertGreater(min(tail[0], tip[0]), c['strip'][2])           # beside the strip
            self.assertGreaterEqual(len(c['axes']), 3)
        for ax in along['axes']:          # lengthwise bars parallel to the arrow
            self.assertAlmostEqual(cos_between(ax, self.main_dir), 1.0)
        for ax in across['axes']:         # lines across the strip perpendicular to it
            self.assertAlmostEqual(cos_between(ax, self.main_dir), 0.0)
        # across: evenly spaced up the strip, spanning its width
        ys = sorted(y for _, y in across['centres'])
        gaps = {round(b - a, 6) for a, b in zip(ys, ys[1:])}
        self.assertEqual(len(gaps), 1)
        self.assertTrue(all(abs(ax[0] - (across['strip'][2] - across['strip'][0])) < 1e-9
                            for ax in across['axes']))
        # the arrow and its label are the same in both cards
        self.assertEqual(along['arrow_d'], across['arrow_d'])
        self.assertEqual(along['labels'], across['labels'])
        self.assertEqual(' '.join(t for *_, t in along['labels']), 'rolling direction')

    def test_top_view_cause_pictograms_run_up_the_page(self):
        for key in ('tension_lines', 'herringbone'):
            els = self.parse(self.pics['pictos'][key])
            paths = [subpaths(e.get('d')) for e in els if e.tag == 'path']
            arrows = [p for p in paths if len(p) == 2 and len(p[1]) == 3]
            self.assertEqual(len(arrows), 1, key)
            tail, tip = arrow_of(arrows[0])
            arrow = (tip[0] - tail[0], tip[1] - tail[1])
            with self.subTest(key=key):
                self.assertAlmostEqual(cos_between(arrow, self.main_dir), 1.0)
                self.assertLess(tip[1], tail[1])
                marks = [p[0] for p in paths if p is not arrows[0]]
                self.assertTrue(marks)
                for m in marks:
                    if key == 'tension_lines':     # fine lengthwise lines: parallel
                        v = (m[-1][0] - m[0][0], m[-1][1] - m[0][1])
                        self.assertAlmostEqual(cos_between(v, arrow), 1.0)
                    else:                          # V marks: the V spans the width, apex along
                        v = (m[-1][0] - m[0][0], m[-1][1] - m[0][1])
                        self.assertAlmostEqual(cos_between(v, arrow), 0.0)
                        self.assertEqual(len(m), 3)


def js_function(name):
    """The source of one top-level function of the page script (from the built assets)."""
    js = assets.APP_JS
    i = js.index('  function ' + name + '(')
    j = js.index('\n  }\n', i)
    return js[i:j + 4]


def run_js(code):
    out = subprocess.run([NODE, '-e', code], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


@unittest.skipUnless(NODE, 'needs node to run the page script')
class Package5ChartTest(unittest.TestCase):
    """Interface review package 5: the bending chart's crowded start and end are drawn again,
    magnified (C2); the pass buttons carry their counts in words (B1)."""

    def test_crowded_ends_get_magnified_windows(self):
        # the worked example's times (s): four points in the first 100 s, four in the last 70
        times = [0.0, 40.0, 60.0, 79.4, 109.4, 169.4, 259.4, 379.4, 559.4, 919.4, 4025.2,
                 4044.6, 4074.6, 4094.6]
        # SPEC28 package 10: the crowded start and end are found in Python now (the crown chart's
        # zoom presets, the same window at every size), by the same rule
        from physicroll import band_plain as bpl
        wins = [list(w) for w in bpl.crowd_windows(times, 4094.6, 650)]
        none = bpl.crowd_windows([0, 1000, 2000, 3000], 3000, 650)
        self.assertEqual(none, [])
        self.assertEqual([w[2] for w in wins], ['start', 'end'])
        start, end = wins
        scale = 650 / 4094.6
        # every point outside the windows is at least 16 units from its neighbours
        outside = [t for t in times if not (start[0] <= t <= start[1] or end[0] <= t <= end[1])]
        self.assertTrue(outside)
        for a, b in zip(outside, outside[1:]):
            self.assertGreaterEqual((b - a) * scale, 16)
        self.assertEqual(start[0], 0.0)
        self.assertEqual(end[1], 4094.6)
        self.assertTrue(all(start[0] <= t <= start[1] for t in (0.0, 40.0, 60.0, 79.4)))
        self.assertTrue(all(end[0] <= t <= end[1] for t in (4025.2, 4044.6, 4074.6, 4094.6)))

    def test_pass_button_counts_in_words(self):
        counts = [{'count': 7, 'kind': 'within', 'words': 'within'},
                  {'count': 1, 'kind': 'close', 'words': 'close'},
                  {'count': 3, 'kind': 'outside', 'words': 'outside'},
                  {'count': 7, 'kind': 'not_assessed', 'words': 'not assessed'}]
        code = js_function('countsWords') + (
            'console.log(JSON.stringify([countsWords(%s), countsWords([])]));' % json.dumps(counts))
        self.assertEqual(run_js(code), ['7 within, 1 close, 3 outside',
                                        'no row within, close to or outside a limit'])


if __name__ == '__main__':
    unittest.main()
