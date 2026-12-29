"""SPEC28 package 8: the plain summary's typed values, ids and complete chart descriptions
(summary revision 2), on the ten committed demos (no engine run).

Checks: every typed value agrees with the words beside it within the words' own rounding (L17);
the route matrix cells are the per-pass rows; every ``pass_id`` is one of the result's passes
and names one pass the same way in every view; every chart carries the keys of a complete
description (unique ``chart_id``, series ids unique in their chart, marks with a colour token);
chart points are the result's values in the axes' units; typed numbers carry at most six
significant digits; an absent ``num`` key means the row has no such number; the summaries
validate against revision 2 (with ``jsonschema``); the page's number words (``sig``,
``Math.round``, ``mmInt``) and their Python ports agree (with Node, else on a table taken from
the page code). Software verification of the interface only.
"""
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import unittest

try:
    from jsonschema import Draft202012Validator
except ImportError:  # The app and the standard-library tests do not require jsonschema.
    Draft202012Validator = None

from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_report as breport
from physicroll import recipe_record as rrec
from physicroll import setup_check as scheck
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'physicroll' / '_resources' / 'schemas' / 'band-app-summary-v1.schema.json'
CHART_KEYS = ('chart_id', 'id', 'kind', 'x_kind', 'x_axis', 'y_axis', 'series', 'references',
              'description', 'text_alternative')
AXIS_KEYS = ('title', 'unit', 'unit_label', 'log', 'min', 'max')
MARK_KEYS = ('id', 'shape', 'fill', 'dash', 'colour')
_CACHE = {}


def demos():
    """{demo: (result, summary)} as the run store makes the summary."""
    if not _CACHE:
        # SPEC30 package 11: the engine-made fixture with waits (no committed demo has them)
        # carries the chart kind "between_passes"; SPEC30 package 12: the engine-made fixtures
        # with the header's feed and the strip off centre carry the one-sided part
        for name in tuple(fixtures.DEMOS) + fixtures.BETWEEN_DEMOS + fixtures.HEADER_FEED_DEMOS:
            r = fixtures.committed(name)
            case = r['inputs']
            _CACHE[name] = (r, bpl.plain_summary(r, case, bpl.value_origins(case),
                                                 own_mill=not case['synthetic']))
    return _CACHE


def walk(obj, path=()):
    """(path, dict) for every dict in ``obj``."""
    if isinstance(obj, dict):
        yield path, obj
        for k, v in obj.items():
            yield from walk(v, path + (k,))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, path + (i,))


def charts(summary):
    return [(p, d) for p, d in walk(summary) if 'chart_id' in d and 'kind' in d]


def num_part(text):
    return text.split(' ')[0]


def shown(x, unit, text, q=scheck.q):
    """The typed ``x`` (6 significant digits) is the number ``text`` shows in ``unit``, within
    the text's own rounding: the words of ``x`` nudged by the 6-digit rounding are in ``text``."""
    return any(num_part(q(x * f, unit)) in text for f in (1.0, 1 + 1e-6, 1 - 1e-6))


def renderings(v):
    """The ways a number can be written in a cell's words (3 significant digits, in its unit,
    as a share in %, in mm or µm, in kN, MN, kW, °C). As in ``shown``, the typed number is
    nudged by its own 6-digit rounding (SPEC30 package 13, on the owner's word: the
    machine-today example has a roll force of 3494995.2 N, typed 3495000 and written
    "3.49 MN")."""
    out = set()
    for f in (1.0, 1 + 1e-6, 1 - 1e-6):
        a = abs(v * f)
        out |= {scheck._g(v * f), scheck._g(a)}
        for u in ('N', 'N per chock', 'N m', 'W', 'K', 'm', 'Pa', 'fraction', 'm/s'):
            out.add(num_part(scheck.q(a, u)))
        out.add(scheck._g(a * 60.0))
    return out


def sig6(x):
    return not isinstance(x, float) or not math.isfinite(x) or float(f'{x:.6g}') == x


def floats_in(obj):
    if isinstance(obj, float):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from floats_in(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from floats_in(v)


class SetupRowsTest(unittest.TestCase):
    """L17 on the set-up rows: the numbers of ``num`` are the ones their words show."""

    def rows(self):
        for name, (r, s) in demos().items():
            sv = s.get('setup_view') or {}
            if not sv.get('available'):
                continue
            for p in sv['passes']:
                for g in p['groups']:
                    for rv in g['rows']:
                        yield name, p, rv

    def test_numbers_agree_with_the_words(self):
        n = 0
        for name, p, rv in self.rows():
            num = rv['num']
            with self.subTest(demo=name, pass_id=p['pass_id'], row=rv['id']):
                self.assertNotIn(None, num.values())         # an absent key: the row has none
                if 'value' in num:
                    self.assertTrue(shown(num['value'], num['unit'], rv['value']), rv['value'])
                elif 'value_range' in num:
                    for x in num['value_range']:
                        self.assertTrue(shown(x, num['unit'], rv['value']), rv['value'])
                else:
                    self.assertNotRegex(rv['value'], r'\d')
                if 'limit' in num:
                    self.assertTrue(shown(num['limit'], num['limit_unit'], rv['limit']),
                                    rv['limit'])
                elif 'limit_range' in num:
                    for x in num['limit_range']:
                        self.assertTrue(shown(x, num['limit_unit'], rv['limit']), rv['limit'])
                du = breport._sc_diff_unit(num.get('margin_unit'))
                for x in ([num['margin']] if 'margin' in num else
                          num.get('margin_range') or []):
                    if x:
                        self.assertTrue(shown(abs(x), du, rv['margin']), rv['margin'])
                if 'margin' not in num and 'margin_range' not in num:
                    self.assertFalse(re.search(r'\d', rv['margin'] or ''), rv['margin'])
                m = re.search(r'\(([\d.]+) % of the limit\)', rv['margin'] or '')
                if m:
                    # one share is written when both ends round to it (band_report's rule):
                    # each end is the number shown (SPEC30 package 13, on the owner's word:
                    # the machine-today example is the first with two shares that differ
                    # below the digits shown, 0.908181 and 0.908198)
                    for k in ('share_lo', 'share_hi'):
                        self.assertEqual(breport._g3(100 * abs(num[k])), m.group(1))
                self.assertEqual('share_lo' in num, rv['bar'] is not None)
                if rv['bar'] is not None:
                    self.assertAlmostEqual(rv['bar']['lo'], max(-1.0, min(1.0, num['share_lo'])),
                                           places=5)
                    self.assertAlmostEqual(rv['bar']['hi'], max(-1.0, min(1.0, num['share_hi'])),
                                           places=5)
                self.assertTrue(all(sig6(x) for x in floats_in(num)))
                n += 1
        self.assertGreater(n, 100)

    def test_route_matrix_cells_are_the_rows(self):
        n = 0
        for name, (r, s) in demos().items():
            sv = s.get('setup_view') or {}
            if not sv.get('available'):
                continue
            rm = sv['route_matrix']
            self.assertEqual([c['pass_id'] for c in rm['columns']],
                             [p['pass_id'] for p in sv['passes']])
            self.assertEqual(sv['closest_by_pass'],
                             {p['pass_id']: (p['closest'] or {}).get('id') for p in sv['passes']})
            shown = [{rv['id']: rv for g in p['groups'] for rv in g['rows']}
                     for p in sv['passes']]
            ids = [x['id'] for x in rm['rows']]
            self.assertEqual(len(ids), len(set(ids)))
            for j, rows in enumerate(shown):
                self.assertLessEqual(set(rows), set(ids), 'every shown row is in the matrix')
            for i, row in enumerate(rm['rows']):
                for j, cell in enumerate(rm['cells'][i]):
                    if cell is None:
                        self.assertNotIn(row['id'], shown[j])
                        continue
                    with self.subTest(demo=name, row=row['id'], col=j):
                        if 'class_id' in cell:
                            rv = shown[j][cell['class_id']]
                            self.assertEqual((cell['class_id'], cell['pass_id']),
                                             (row['id'], sv['passes'][j]['pass_id']))
                            self.assertEqual(cell['kind'], rv['kind'])
                            for k in ('share_lo', 'share_hi'):
                                self.assertEqual(cell.get(k), rv['num'].get(k))
                            n += 1
                        else:
                            self.assertNotIn(row['id'], shown[j])
                            self.assertTrue(cell['text'])
                            self.assertIn(cell['kind'], [c['kind'] for c in
                                                         sv['passes'][j]['cannot_say']])
        self.assertGreater(n, 100)


class PassIdTest(unittest.TestCase):
    def test_every_pass_id_is_a_pass_of_the_result(self):
        for name, (r, s) in demos().items():
            ids = bpl.result_pass_ids(r)
            seen = [d['pass_id'] for _, d in walk(s) if d.get('pass_id') is not None]
            with self.subTest(demo=name):
                self.assertLessEqual(set(seen), ids)
                self.assertTrue(all(isinstance(x, str) for x in seen))

    def test_one_pass_one_id_in_every_view(self):
        n = 0
        for name, (r, s) in demos().items():
            by_name = {}
            views = [('gauge_view', 'passes', 'label'), ('temperature_view', 'rows', 'label'),
                     ('friction_view', 'rows', 'label'), ('heat_share_view', 'rows', 'label'),
                     ('flow_stress_view', 'rows', 'label'), ('mill_limits_view', 'rows', 'label'),
                     ('route_friction_view', 'rows', 'label'),
                     ('setup_view', 'passes', 'pass_name'),
                     ('along_coil_view', 'passes', 'pass_name')]
            for view, key, lab in views:
                for x in (s.get(view) or {}).get(key) or []:
                    if x.get('pass_id') is None:
                        continue
                    by_name.setdefault(x[lab], set()).add(x['pass_id'])
                    n += 1
            with self.subTest(demo=name):
                self.assertEqual({k: v for k, v in by_name.items() if len(v) > 1}, {})
            sv = s.get('setup_view') or {}
            if sv.get('available') and (s.get('along_coil_view') or {}).get('available'):
                self.assertLessEqual({p['pass_id'] for p in s['along_coil_view']['passes']},
                                     {p['pass_id'] for p in sv['passes']})
        self.assertGreater(n, 50)


class ChartTest(unittest.TestCase):
    def test_every_chart_is_complete(self):
        kinds, n = set(), 0
        for name, (r, s) in demos().items():
            cs = charts(s)
            ids = [c['chart_id'] for _, c in cs]
            self.assertEqual(len(ids), len(set(ids)), name)
            for path, c in cs:
                with self.subTest(demo=name, chart=c['chart_id']):
                    for k in CHART_KEYS:
                        self.assertIn(k, c)
                    self.assertIn(c['kind'], bpl.CHART_KINDS)
                    self.assertIn(c['x_kind'], bpl.X_KINDS)
                    kinds.add(c['kind'])
                    for ax in (c['x_axis'], c['y_axis']):
                        if ax is not None:
                            for k in AXIS_KEYS:
                                self.assertIn(k, ax)
                    sids = [x['id'] for x in c['series']]
                    self.assertEqual(len(sids), len(set(sids)))
                    for ser in c['series']:
                        for k in MARK_KEYS:
                            self.assertIn(k, ser['mark'])
                        self.assertIn(ser['mark']['colour'], bpl.COLOUR_TOKENS)
                        self.assertNotRegex(ser['mark']['colour'], r'#|var\(|rgb')
                        pts = ser.get('points')
                        if pts is None:
                            pts = c
                            for k in ser['points_from']:
                                pts = pts[k]
                        for q in pts:
                            self.assertIn('x', q)
                            self.assertIn('y', q)
                            if 'tip' in q:
                                self.assertIsInstance(q['tip'], str)
                                self.assertTrue(q['tip'])
                        self.assertTrue(all(sig6(x) for x in floats_in(
                            {k: ser[k] for k in ('points', 'line') if k in ser})))
                    for ref in c['references']:
                        self.assertIn('id', ref)
                        if c['kind'] != 'card' or ref.get('kind') != 'range':
                            self.assertTrue('value' in ref or 'from' in ref or 'between' in ref
                                            or c.get('type') == 'limits_grid', ref)
                    ta = c['text_alternative']
                    self.assertEqual(set(ta), {'lead', 'from_points', 'lines', 'from_card'})
                    self.assertEqual(ta['from_card'], c['kind'] == 'card')
                    self.assertIsInstance(c['description'], str)
                    for k in ('id', 'chart_id'):
                        self.assertRegex(c[k], r'^[A-Za-z0-9_.:-]+$')
                    n += 1
        self.assertEqual(kinds, set(bpl.CHART_KINDS))
        self.assertGreater(n, 40)

    def test_every_card_type_is_described(self):
        types = set()
        for name, (r, s) in demos().items():
            for card in s.get('addon_cards') or []:
                if card.get('chart'):
                    types.add(card['chart']['type'])
                    d = card['chart_description']
                    self.assertEqual((d['chart_id'], d['type'], d['data_key']),
                                     ('card-' + card['id'], card['chart']['type'], 'chart'))
                    self.assertNotIn('chart_id', card['chart'])     # the chart as it was
        # the demos carry these card types; the others are covered by the dry-run-like results
        self.assertGreaterEqual(len(types), 7)
        for t in types:
            self.assertIn(t, ('zones', 'width_lines', 'width_band', 'range', 'shares',
                              'pass_levels', 'bars', 'loads', 'records', 'route_friction',
                              'cycle', 'valve_map', 'step_response', 'limits_grid'))

    def test_points_are_the_values(self):
        """L17: a chart point is a value of the view (or of a result row) in the axis unit."""
        checked = set()
        for name, (r, s) in demos().items():
            for card in s.get('addon_cards') or []:
                c = card.get('chart')
                if not c:
                    continue
                d = card['chart_description']
                t, ser = c['type'], {x['id']: x for x in d['series']}
                st = c.get('strip_start_m')
                if t == 'zones':
                    pts = ser['zone_shows']['points'] + ser['zone_not']['points']
                    by = {z['index']: z for z in c['zones']}
                    for q in pts:
                        z = by[q['zone']]
                        self.assertEqual(q['x'], bpl.r6(round((z['start_m'] - st) * 1000, 6)))
                        self.assertEqual(q['y'], bpl.r6(z['reading_i_units']))
                    self.assertEqual(ser['profile']['line'], [
                        [bpl.r6(round((z - st) * 1000, 6)), bpl.r6(y)]
                        for z, y in zip(c['profile']['z_m'], c['profile']['i_units'])])
                elif t in ('width_lines', 'width_band'):
                    for s_ in c['series']:
                        self.assertEqual(ser[s_['id']]['line'], [
                            [bpl.r6(round((z - st) * 1000, 6)), bpl.r6(y)]
                            for z, y in zip(s_['z_m'], s_['values'])])
                elif t == 'shares':
                    self.assertEqual([q['x'] for q in ser['computed']['points']],
                                     [bpl.r6(x['computed'] * 100) for x in c['rows']])
                    self.assertEqual([q['pass_id'] for q in ser['computed']['points']],
                                     [x['pass_id'] for x in c['rows']])
                elif t == 'pass_levels':
                    self.assertEqual([q['x'] for q in ser['with']['points']],
                                     [bpl.r6(x['with_feedback']) for x in c['rows']])
                elif t == 'range':
                    for m in c['marks']:
                        if m['id'] == 'range':
                            continue
                        want = [bpl.r6(p['value']) for row in c['rows']
                                for p in row['points'] if p['id'] == m['id']]
                        self.assertEqual([q['x'] for q in ser[m['id']]['points']], want)
                elif t == 'valve_map':
                    lv = ser['level']['points']
                    self.assertTrue(all(q['tip'].startswith('Valve ') for q in lv))
                    self.assertEqual(sorted({q['y'] for q in lv}),
                                     list(range(1, len(c['levels'][0]) + 1)))
                    self.assertEqual(ser['error']['line_from'],
                                     {'x': ['error', 'time_s'], 'y': ['error', 'i_units']})
                elif t == 'step_response':
                    for k, cv in enumerate(c['curves']):
                        self.assertEqual(ser[f'c{k}']['points'][0]['y'],
                                         bpl.r6(cv['i_units'][-1]))
                checked.add(t)
            gv = s.get('gauge_view') or {}
            pvc = s.get('pass_view_charts') or {}
            for ch in pvc.get('gauge') or []:
                qt = next(x for x in gv['quantities'] if x['key'] == ch['quantity'])
                f = 1e6 if qt['unit'] == 'um' else 1e-6 if qt['unit'] == 'mpa' else 1
                want = [(p['pass_id'], bpl.r6(p['values'][qt['key']] * f)) for p in gv['passes']
                        if bpl._isnum(p['values'].get(qt['key'])) and not p['not_credible']]
                self.assertEqual([(q['pass_id'], q['y']) for q in ch['series'][0]['points']],
                                 want)
                checked.add('gauge')
            tv = s.get('temperature_view') or {}
            if pvc.get('temperature'):
                got = {q['pass_id']: q['y'] for x in pvc['temperature']['series']
                       for q in x['points']}
                self.assertEqual(got, {x['pass_id']: bpl.r6(x['value_c']) for x in tv['rows']})
                checked.add('temperature')
            rv = s.get('setup_recipe_view') or {}
            if rv.get('chart'):
                c = rv['chart']
                for sid, key in (('proposal', 'proposal'), ('plant', 'plant')):
                    sr = next((x for x in c['series'] if x['id'] == sid), None)
                    if sr:
                        self.assertEqual([(q['x'], q['y']) for q in sr['points']],
                                         [(x['pass'], bpl.r6(x['gauge_m'] * 1e6))
                                          for x in c[key]])
                checked.add('recipe')
        self.assertLessEqual({'zones', 'width_lines', 'shares', 'range', 'valve_map', 'gauge',
                              'temperature', 'recipe'}, checked)


class TablesTest(unittest.TestCase):
    def test_along_coil_tables(self):
        n, ids = 0, []
        for name, (r, s) in demos().items():
            av = s.get('along_coil_view') or {}
            for p in av.get('passes') or []:
                for line in p['lines']:
                    for b in line['blocks']:
                        t = b.get('table')
                        if not t:
                            continue
                        with self.subTest(demo=name, table=t.get('id')):
                            self.assertIn('id', t)
                            ids.append((name, t['id']))
                            self.assertEqual(len(t['columns']), len(t['head']))
                            self.assertEqual(len(t['items']), len(t['rows']))
                            item_ids = [it['id'] for it in t['items']]
                            self.assertEqual(len(item_ids), len(set(item_ids)))
                            for it, row in zip(t['items'], t['rows']):
                                self.assertEqual(len(it['cells']), len(row))
                                for cell, text in zip(it['cells'], row):
                                    if cell is None:
                                        continue
                                    self.assertEqual(set(cell), {'value', 'unit'})
                                    self.assertTrue(sig6(cell['value']))
                                    if 'the same as' in text and cell['unit'] == 'fraction':
                                        # SPEC28 package 10: a gauge change below the words'
                                        # resolution ("the same as in the run"): the engine's
                                        # change, never the roll force beside it
                                        self.assertLess(abs(cell['value']), 1e-6, (cell, text))
                                        n += 1
                                        continue
                                    self.assertTrue(renderings(cell['value']) & set(
                                        re.findall(r'[\d.,]+', text.replace(',', ''))) or
                                        any(x in text for x in renderings(cell['value'])),
                                        (cell, text))
                                    n += 1
                            if t.get('chart_points', {}).get('chart_ids'):
                                # SPEC28 package 10: a tail table, row i at x[i] of its end's
                                # chart (the entry tension in % of its run value)
                                cp = t['chart_points']
                                self.assertEqual(len(cp['x']), len(t['rows']))
                                for it, x in zip(t['items'], cp['x']):
                                    ch = next(c for c in p['charts']['tail']
                                              if c['chart_id'] == cp['chart_ids'][it['end']])
                                    if it['cells'][0] is not None:
                                        self.assertAlmostEqual(x, 100 * it['cells'][0]['value'],
                                                               places=4)
                                    if ch.get('drawn'):
                                        xs = {q['x'] for r_ in ch['responses']
                                              for q in r_['points']}
                                        self.assertTrue(x in xs or it['cells'][2] is None
                                                        if len(it['cells']) > 2 else True,
                                                        (x, xs))
                            elif t.get('chart_points'):
                                ch = next(c for c in p['charts']['crown']
                                          if c['chart_id'] == t['chart_points']['chart_id'])
                                lv = next(x for x in ch['levels']
                                          if x['id'] == t['chart_points']['series'])
                                self.assertEqual(len(lv['points']), len(t['rows']))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreater(n, 100)

    def test_recipe_cells(self):
        n = 0
        for name, (r, s) in demos().items():
            rs = (s.get('along_coil_view') or {}).get('recipe_states') or {}
            if not rs.get('available'):
                continue
            for row in rs['rows']:
                cells = [row['every_state']] if 'every_state' in row else row['cells'].values()
                for c in cells:
                    for v in c['values']:
                        x = v.get('value', (v.get('range') or [None])[0])
                        self.assertTrue(sig6(x))
                        text = ' '.join(l_['text'] for l_ in c['lines'] if l_['end'] == v['end'])
                        self.assertTrue(text, (v, c['lines']))
                        reel = ' reel ' in row['name']

                        def q(a, u, reel=reel):            # shown in the units as entered
                            return bpl.entered_units(rrec._q(a, u), reel)
                        self.assertTrue(shown(x, v['unit'], text, q), (v, text))
                        n += 1
                    if 'plant_value' in c:
                        self.assertTrue(c['plant'])
        self.assertGreater(n, 20)

    def test_windows_moves_limits_causes_notes(self):
        seen = set()
        for name, (r, s) in demos().items():
            ss = s.get('setup_sensitivity_view') or {}
            for w in ss.get('windows') or []:
                self.assertIn(w['pass_id'], bpl.result_pass_ids(r))
                for st in w['settings']:
                    for row in st['rows']:
                        for d in row['directions']:
                            self.assertNotIn(None, d['num'].values())
                            seen.add('windows')
            for g in ss.get('moves') or []:
                for it in g['items']:
                    self.assertIn('id', it)
                    for by in it['moved_by']:
                        if 'change' in by['num']:
                            self.assertEqual(by['change'] is not None, True)
                            self.assertTrue(math.isclose(by['num']['change'], by['change'],
                                                         rel_tol=1e-5))
                            seen.add('moves')
            ml = s.get('mill_limits_view') or {}
            for row in ml.get('rows') or []:
                shares = [c['share'] for c in row['cells'] if c['share'] is not None
                          and c['class'] in ('within', 'close', 'outside')]
                self.assertEqual(row['worst_share'], min(shares) if shares else None)
                seen.add('limits')
            for c in s.get('causes') or []:
                self.assertEqual(c['sort']['score'], c['score'])
                self.assertEqual(bpl.STANDING_ORDER[c['sort']['standing']], c['standing'])
                seen.add('causes')
            for note in s['notes_screen']['shown'] + s['notes_screen']['folded']:
                self.assertEqual(note['asks_for_input'], note['action'])
        self.assertEqual(seen, {'windows', 'moves', 'limits', 'causes'})


class RevisionTest(unittest.TestCase):
    def test_revision_and_schema(self):
        self.assertEqual(bpl.SCHEMA_REVISION, 17)   # SPEC30 package 12: 8; issue 95: 9; rank 2: 10
        if Draft202012Validator is None:
            self.skipTest('optional JSON Schema validator unavailable')
        schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
        self.assertEqual(schema['x-schema-revision'], 17)
        v = Draft202012Validator(schema)
        for name, (r, s) in demos().items():
            with self.subTest(demo=name):
                self.assertEqual([e.message[:200] for e in v.iter_errors(s)], [])
        # an absent num key means "none"; a null is not a number of the row
        s = demos()['setup-check-demo'][1]
        rv = s['setup_view']['passes'][0]['groups'][0]['rows'][0]
        bad = json.loads(json.dumps(s))
        bad['setup_view']['passes'][0]['groups'][0]['rows'][0]['num']['value'] = None
        self.assertFalse(v.is_valid(bad))
        self.assertIn('num', rv)


class StoredFormTest(unittest.TestCase):
    def test_summary_json_is_written_compact_and_read_either_way(self):
        """Ruling 5 of package 8: ``summary.json`` without indentation (sorted keys, one trailing
        newline); a summary stored indented before reads the same (``json.loads``)."""
        import inspect
        from physicroll import band_app
        s = demos()['setup-check-demo'][1]
        text = band_app._dump_compact(s)
        self.assertTrue(text.endswith('}\n'))
        self.assertNotIn('\n', text[:-1])
        self.assertNotIn(': ', text[:200])
        self.assertEqual(json.loads(text), s)
        self.assertEqual(json.loads(band_app._dump(s)), json.loads(text))
        src = inspect.getsource(band_app.RunStore)
        self.assertIn("'summary.json', _dump_compact(summary)", src)
        self.assertNotIn("'summary.json', _dump(", src)
        self.assertIn("'meta.json', _dump(meta)", src)              # the others as they were


# the page's own number words (01_core.js), for the Python ports; values chosen to hit thousands
# separators, ten decimals, negative numbers and halves
JS_CASES = [0.0, 1.0, -1.0, 0.5, 2.5, -2.5, 1234.5, 12345.678, 0.000123456, 1e-12, -0.0049,
            999.5, 0.1235, 0.0015, 2.345, 1.005, 123456789.0, -98765.4321, 0.125, 7.5e-7,
            19.26542929031377, 0.33821281790734375, 851149.7983244208, 1e21 / 1e6]
# (value, n) -> sig, from the page code; used where Node is not installed
JS_TABLE = {(0.0, 3): '0', (1234.5, 3): '1,235', (0.000123456, 3): '0.000123',
            (-2.5, 2): '-2.5', (12345.678, 4): '12,346', (1e-12, 3): '0', (0.125, 2): '0.13',
            (2.345, 3): '2.35', (999.5, 3): '1,000'}


class JsNumbersTest(unittest.TestCase):
    def test_ports_equal_the_page_functions(self):
        node = shutil.which('node')
        if node is None:
            for (x, n), want in JS_TABLE.items():
                self.assertEqual(bpl.js_sig(x, n), want)
            return
        js = assets.APP_JS
        code = ''
        for fn in ('function isNum(', 'function sig(', 'function mmInt('):
            i = js.index(fn)
            j = js.index('\n  }\n', i) + 4 if not js[i:js.index('\n', i)].rstrip().endswith('}') \
                else js.index('\n', i) + 1
            code += js[i:j]
        script = code + ('var xs = %s; var out = [];'
                         'xs.forEach(function (x) { [1, 2, 3, 4].forEach(function (n) '
                         '{ out.push(sig(x, n)); }); out.push(Math.round(x)); '
                         'out.push(mmInt(x / 1000)); });'
                         'console.log(JSON.stringify(out));') % json.dumps(JS_CASES)
        res = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        got = json.loads(res.stdout)
        want = []
        for x in JS_CASES:
            want += [bpl.js_sig(x, n) for n in (1, 2, 3, 4)]
            want.append(bpl.js_round(x))
            want.append(bpl.mm_int(x / 1000))
        self.assertEqual(got, want)
        for (x, n), w in JS_TABLE.items():
            self.assertEqual(bpl.js_sig(x, n), w)


if __name__ == '__main__':
    unittest.main()
