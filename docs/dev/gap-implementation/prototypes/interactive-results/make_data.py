"""Make the prototype's data files from the committed demo results.

Run from anywhere:  PYTHONDONTWRITEBYTECODE=1 python3 make_data.py [--repo <repository root>]

Reads the committed results in artifacts/band_diagnosis/ (never writes there), builds the plain
view-model with physicroll.band_plain exactly as the app does (setup_summary), and writes
data/setup.js, data/along.js, data/recipe.js and data/runs.js next to this file, each assigning
one window.PROTO_* name so index.html opens from a file with no server.

What is added beside the app's view-model is what package 8 of SPEC28 would add: a pass id per
pass, typed SI numbers per set-up row ("num"), the route matrix (checks as rows, passes as
columns, cells pointing at the same rows), per-chart series ids and units, and per recipe cell
the flags the filters need (mine differs, outside the window, no model). Every number is copied
from the result; nothing is computed here but look-ups and unit names.

data/runs.js is the one exception: invented example runs for screen D, marked as examples.
"""
import argparse
import pathlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def js(name, obj):
    return ('// made by make_data.py from the committed demo results; do not edit by hand\n'
            'window.' + name + ' = ' + json.dumps(obj, ensure_ascii=False, separators=(',', ':'),
                                                   allow_nan=False) + ';\n')


def pass_id(label):
    return (label or '').split(' ')[0]


def num_of(raw):
    """Typed SI numbers of one set-up row (package 8, ``num``)."""
    if raw is None:
        return None
    vr = raw.get('value_range')
    v = raw.get('value')
    lo, hi = (vr[0], vr[1]) if isinstance(vr, list) and len(vr) >= 2 else (v, v)
    lim = raw.get('limit')
    llo, lhi = (lim[0], lim[1]) if isinstance(lim, list) else (lim, lim)
    fr = raw.get('margin_fraction_range')
    if isinstance(fr, list) and len(fr) >= 2:
        slo, shi = sorted(fr[:2])
    else:
        slo = shi = raw.get('margin_fraction')
    mr = raw.get('margin_range')
    mlo, mhi = (sorted(mr[:2]) if isinstance(mr, list) and len(mr) >= 2
                else (raw.get('margin'), raw.get('margin')))
    unit = raw.get('value_unit') or ''
    return {'value_lo': lo, 'value_hi': hi, 'unit': unit, 'limit_lo': llo, 'limit_hi': lhi,
            'limit_unit': raw.get('limit_unit') or '', 'limit_kind': raw.get('limit_kind'),
            'margin_lo': mlo, 'margin_hi': mhi, 'margin_unit': unit,
            'share_lo': slo, 'share_hi': shi}


def setup_case(bp, result, case_id, title):
    s = bp.setup_summary(result)
    sv = s['setup_view']
    sc = result['setup_check']
    raw_rows = {(p['label'], r.get('class_id')): r for p in sc.get('passes') or []
                for r in p.get('rows') or []}
    passes = []
    order = []                      # the app's own order of the checks (first seen)
    names = {}
    for pi_, (p, rawp) in enumerate(zip(sv['passes'], sc.get('passes') or [])):
        raw_label = rawp['label']
        pid = pass_id(raw_label)
        proposed = '(proposed)' in p['pass_name']
        col_title = ('Pass %d' % (pi_ + 1)) if proposed else p['short']
        col_sub = p['pass_name'].replace(' (proposed)', '').split(', ')[-1]
        groups = []
        for g in p['groups']:
            rows = []
            for r in g['rows']:
                r = dict(r)
                r['num'] = num_of(raw_rows.get((raw_label, r['class_id'])))
                rows.append(r)
                if r['class_id'] not in names:
                    order.append((g['id'], g['title'], r['class_id']))
                    names[r['class_id']] = r['name']
            groups.append({'id': g['id'], 'title': g['title'], 'rows': rows})
        f = p.get('friction') or {}
        passes.append({'id': pid, 'label': p['label'], 'raw_label': raw_label, 'short': p['short'],
                       'col_title': col_title, 'col_sub': col_sub, 'tick': col_title.replace('Pass ', ''),
                       'pass_name': p['pass_name'], 'is_case_pass': p['is_case_pass'],
                       'is_last': p['is_last'], 'closest_of_route': p['closest_of_route'],
                       'counts': p['counts'], 'closest': p['closest'], 'groups': groups,
                       'cannot_say': p['cannot_say'], 'doubtful': p['doubtful'],
                       'friction': {'line': f.get('line', ''), 'details': f.get('details', [])},
                       'rests_tag': p.get('rests_tag', '')})
    # the route matrix: rows by check, columns by pass; a cell points at the row it shows
    mrows = []
    cells = {}
    for gid, gtitle, cid in order:
        mrows.append({'id': cid, 'name': names[cid], 'group': gid, 'group_title': gtitle})
        cells[cid] = {}
        for pi, p in enumerate(passes):
            hit = None
            for gi, g in enumerate(p['groups']):
                for ri, r in enumerate(g['rows']):
                    if r['class_id'] == cid:
                        hit = (gi, ri, r)
            if hit:
                gi, ri, r = hit
                n = r['num'] or {}
                cells[cid][p['id']] = {'kind': r['kind'], 'status_words': r['status_words'],
                                       'share_lo': n.get('share_lo'), 'share_hi': n.get('share_hi'),
                                       'text': r['margin'], 'ref': [gi, ri]}
            else:
                raw = raw_rows.get((p['raw_label'], cid))
                if raw is None:
                    cells[cid][p['id']] = {'kind': 'absent', 'status_words': 'not checked on this pass',
                                           'text': '', 'ref': None}
                else:
                    k, w = bp._sv_kind_words(raw)
                    cells[cid][p['id']] = {'kind': k, 'status_words': w, 'text': '', 'ref': None,
                                           'name': bp.clean(raw.get('plain_name') or raw.get('name') or '')}
    route_rows = []
    for r in sv.get('route_rows') or []:
        r = dict(r)
        raw = next((x for x in sc.get('route_rows') or [] if x.get('class_id') == r['class_id']), None)
        r['num'] = num_of(raw)
        route_rows.append(r)
    # the small step chart: the proposed passes (a recipe run) or the entered route
    rv = s.get('setup_recipe_view') or {}
    chart = None
    if rv.get('available') and rv.get('chart'):
        c = rv['chart']
        prop = []
        for q in c['proposal']:
            q = dict(q)
            if q['pass'] > 0:
                q['pass_id'] = passes[q['pass'] - 1]['id'] if q['pass'] - 1 < len(passes) else None
            prop.append(q)
        chart = {'kind': 'proposed', 'main': prop, 'main_name': c['proposal_name'],
                 'other': c['plant'], 'other_name': c['plant_name'],
                 'x_label': c['x_label'], 'y_label': c['y_label']}
    else:
        sched = {r.get('label'): r for r in result['inputs'].get('schedule') or []}
        pts = []
        for i, p in enumerate(passes, start=1):
            r = sched.get(p['raw_label'])
            if r is None:
                continue
            if not pts:
                pts.append({'pass': 0, 'gauge_m': r['entry_thickness_m'], 'label': 'stock',
                            'tip': 'Stock: ' + p['pass_name'].split(', ')[-1].split(' → ')[0] + ' µm'})
            pts.append({'pass': i, 'gauge_m': r['exit_thickness_m'], 'pass_id': p['id'],
                        'label': '', 'tip': p['pass_name'], 'name': p['pass_name']})
        chart = {'kind': 'entered', 'main': pts, 'main_name': 'Your %d passes' % (len(pts) - 1),
                 'other': [], 'other_name': '', 'x_label': 'Pass', 'y_label': 'Gauge (µm)'}
    return {'id': case_id, 'title': title, 'product': sv['product']['name'],
            'statement': sv['statement'], 'headline': sv['headline'],
            'route_line': sv['route']['line'], 'how_to_read': sv['how_to_read'],
            'legend': sv['legend'], 'default_pass': pass_id(sv['default_pass']),
            'passes': passes, 'route_rows': route_rows,
            'route_matrix': {'rows': mrows, 'columns': [p['id'] for p in passes], 'cells': cells},
            'chart': chart}


def along(bp, result):
    s = bp.setup_summary(result)
    v = s['along_coil_view']
    p = v['passes'][0]
    c = p['charts']
    tl = c['timeline']
    crown = []
    for e in c['crown']:
        if not e.get('formed'):
            crown.append({'end': e['end'], 'end_words': e['end_words'], 'formed': False,
                          'reason': e.get('reason', '')})
            continue
        crown.append({'end': e['end'], 'end_words': e['end_words'], 'formed': True,
                      'levels': [{'id': lv['id'], 'name': lv['name'], 'unit': 'N per chock',
                                  'points': lv['points']} for lv in e['levels']],
                      'crown_points': e['crown_points'], 'crown_line': e['crown_line'],
                      'range_drawn': e['range_drawn'], 'range_stated': e['range_stated'],
                      'span_kn': e['span_kn'], 't_end': e['t_end']})
    lines = [{k: l[k] for k in ('id', 'title', 'kind', 'words', 'fact')} for l in p['lines']]
    return {'pass_name': p['pass_name'], 'statement': v['statement'],
            'ramp_sentence': v['ramp_sentence'], 'ends_heading': v['ends_heading'],
            'ends_note': v['ends_note'], 'chart_titles': v['chart_titles'],
            'how_to_read': v['how_to_read'], 'lines': lines,
            'timeline': {'id': 'timeline', 'x_kind': 'time', 'x_unit': 's', 'y_unit': 'm/s',
                         'series': [{'id': 'speed', 'label': 'exit speed', 'unit': 'm/s'}],
                         'points': tl['points'], 'phases': tl['phases'], 'total_s': tl['total_s'],
                         'windows': tl['windows'], 'window_words': tl['window_words'],
                         'total_words': tl['total_words']},
            'crown': {'id': 'crown', 'x_kind': 'time', 'x_unit': 's', 'y_unit': 'N per chock',
                      'phases': tl['phases'], 'ends': crown}}


def recipe(bp, result):
    from physicroll import recipe_record as rrec
    from physicroll import band_report as breport
    s = bp.setup_summary(result)
    v = s['along_coil_view']['recipe_states']
    rc = bp._rc_block(result)
    lab, st = next(iter(rc['states'].items()))
    by = {}
    for c in st.get('cells') or []:
        if c.get('quantity_id') == 'weakest':
            continue
        f = rrec.cell_family(c)
        if f:
            by.setdefault((f, c['state']), []).append(c)

    def flags(cs):
        differs = outside = no_model = False
        for c in cs:
            if c.get('status') == 'NO_MODEL':
                no_model = True
            sts = c.get('comparison_status') or []
            for i, p in enumerate(c.get('plant') or []):
                stt = p.get('status') or (sts[i] if i < len(sts) else None)
                if breport.RC_CMP_KIND.get(stt) == 'outside':
                    outside = differs = True
                for rd in p.get('readings') or []:
                    d = rd.get('difference')
                    if isinstance(d, (int, float)) and abs(d) > 1e-12 * max(1.0, abs(rd.get('tool') or 0)):
                        differs = True
        return {'differs': differs, 'outside': outside, 'no_model': no_model}

    rows = []
    for r in v['rows']:
        r = dict(r)
        if r.get('every_state'):
            cs = [c for (f, s_), lst in by.items() if f == r['id'] for c in lst][:1]
            r['every_state'] = dict(r['every_state'], **flags(cs))
        else:
            r['cells'] = {sid: dict(c, **flags(by.get((r['id'], sid), [])))
                          for sid, c in r['cells'].items()}
        rows.append(r)
    ends = [{'id': e, 'short': breport.RC_END_SHORT.get(e, e), 'words': w}
            for e, w in breport._rc_items(st.get('end_words') or {}, breport.RC_END_SHORT)]
    return {'title': v['title'], 'pass_name': v['pass_name'], 'how_to_read': v['how_to_read'],
            'columns': v['columns'], 'rows': rows, 'counts': v['counts'], 'ends_key': v['ends_key'],
            'ends': ends, 'comparison': v['comparison'], 'statement': v['statement']}


RUNS = [
    # invented for screen D only: names, dates and states are examples, not runs of the app
    {'id': 'ex01', 'name': 'Battery foil 18 µm, route as entered', 'way': 'setup', 'product': 'Li-ion cathode current-collector foil', 'gauge': '18 µm', 'when': '2026-12-04 09:12', 'status': 'done', 'summary': {'outside': 3, 'close': 1, 'within': 7, 'headline': 'F2: thickness against the tolerance, outside'}},
    {'id': 'ex02', 'name': 'Battery foil 18 µm, forces logged', 'way': 'setup', 'product': 'Li-ion cathode current-collector foil', 'gauge': '18 µm', 'when': '2026-12-04 10:40', 'status': 'done', 'summary': {'outside': 3, 'close': 1, 'within': 6, 'depends': 1, 'headline': 'F2: thickness against the tolerance, outside'}},
    {'id': 'ex03', 'name': 'Battery foil, propose passes', 'way': 'setup', 'product': 'Li-ion cathode current-collector foil', 'gauge': '18 µm', 'when': '2026-12-05 08:05', 'status': 'done', 'summary': {'outside': 2, 'close': 2, 'within': 7, 'headline': 'Pass 4: thickness against the tolerance, outside'}},
    {'id': 'ex04', 'name': 'Household foil 9 µm, pinholes', 'way': 'causes', 'product': 'Household foil', 'gauge': '9 µm', 'when': '2026-12-05 11:30', 'status': 'done', 'summary': {'headline': 'Top cause: inclusions in the stock'}},
    {'id': 'ex05', 'name': 'Household foil 9 µm, pinholes, slower', 'way': 'causes', 'product': 'Household foil', 'gauge': '9 µm', 'when': '2026-12-05 11:52', 'status': 'done', 'summary': {'headline': 'Top cause: inclusions in the stock'}},
    {'id': 'ex06', 'name': 'Fin stock 100 µm, edge waves', 'way': 'causes', 'product': 'Fin stock', 'gauge': '100 µm', 'when': '2026-12-05 14:03', 'status': 'stopped', 'summary': {'headline': 'Stopped before it finished'}},
    {'id': 'ex07', 'name': 'Container foil 38 µm, set-up', 'way': 'setup', 'product': 'Container foil', 'gauge': '38 µm', 'when': '2026-12-06 07:48', 'status': 'running', 'summary': {'headline': 'Running'}},
]
COMPARE = {
    # two example runs side by side (screen D): rows of the first screen, differences marked
    'ex04': {'Way in': 'Find the cause', 'Product': 'Household foil', 'Gauge': '9 µm', 'Exit speed': '600 m/min', 'Top cause': 'Inclusions in the stock', 'Second cause': 'Roll surface marks', 'Questions answered': '31 of 44', 'Notes asking for input': '3'},
    'ex05': {'Way in': 'Find the cause', 'Product': 'Household foil', 'Gauge': '9 µm', 'Exit speed': '450 m/min', 'Top cause': 'Inclusions in the stock', 'Second cause': 'Oil film too thick', 'Questions answered': '31 of 44', 'Notes asking for input': '2'},
    'ex01': {'Way in': 'Check a set-up', 'Product': 'Li-ion cathode current-collector foil', 'Gauge': '18 µm', 'Exit speed': '600 m/min', 'Passes checked': '5', 'Outside': '3', 'Close': '1', 'Closest': 'F2: thickness against the tolerance'},
    'ex02': {'Way in': 'Check a set-up', 'Product': 'Li-ion cathode current-collector foil', 'Gauge': '18 µm', 'Exit speed': '600 m/min', 'Passes checked': '5', 'Outside': '3', 'Close': '1', 'Closest': 'F2: thickness against the tolerance', 'Depends on the friction': '1'},
    'ex03': {'Way in': 'Check a set-up', 'Product': 'Li-ion cathode current-collector foil', 'Gauge': '18 µm', 'Exit speed': '600 m/min', 'Passes checked': '4 (proposed)', 'Outside': '2', 'Close': '2', 'Closest': 'Pass 4: thickness against the tolerance'},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=str(pathlib.Path(__file__).resolve().parents[5]))
    a = ap.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, a.repo)
    from physicroll import band_plain as bp

    def load(n):
        with open(os.path.join(a.repo, 'artifacts', 'band_diagnosis', n + '.result.json')) as f:
            return json.load(f)
    out = os.path.join(HERE, 'data')
    os.makedirs(out, exist_ok=True)
    setup = {'source': 'artifacts/band_diagnosis: recipe-demo, setup-check-forces-demo',
             'cases': [setup_case(bp, load('recipe-demo'), 'proposed', 'The proposed passes (recipe example)'),
                       setup_case(bp, load('setup-check-forces-demo'), 'forces', 'Your route, with logged forces')]}
    files = {'setup.js': js('PROTO_SETUP', setup),
             'along.js': js('PROTO_ALONG', dict(along(bp, load('along-coil-demo')),
                                                source='artifacts/band_diagnosis: along-coil-demo')),
             'recipe.js': js('PROTO_RECIPE', dict(recipe(bp, load('recipe-demo')),
                                                  source='artifacts/band_diagnosis: recipe-demo')),
             'runs.js': js('PROTO_RUNS', {'examples': True, 'runs': RUNS, 'compare': COMPARE})}
    for n, t in files.items():
        with open(os.path.join(out, n), 'w', encoding='utf-8') as f:
            f.write(t)
        print(n, len(t.encode('utf-8')), 'bytes')


if __name__ == '__main__':
    main()
