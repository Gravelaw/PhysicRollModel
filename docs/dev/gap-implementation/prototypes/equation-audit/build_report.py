"""Assemble equations.json, equations.csv and the numbers of report.md from records.json,
exec.json, plan.json, perturb/*.json and the T traces.

    python3.12 build_report.py      # writes equations.json, equations.csv, summary.json
"""
import csv
import glob
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261201
CODED = ('model', 'criterion', 'definition')


def perturb_results():
    out = {}
    for p in glob.glob(HERE + '/perturb/EQ-*.json'):
        d = json.load(open(p))
        out.setdefault(d['record'], []).append(d)
    return out


def main():
    recs = json.load(open(HERE + '/records.json'))
    ex = json.load(open(HERE + '/exec.json'))
    plan = json.load(open(HERE + '/plan.json'))
    pres = perturb_results()
    rep_of = {}
    for rid in sorted(plan):
        rep_of.setdefault(plan[rid]['key'], rid)
    reading = json.load(open(HERE + '/by_reading.json')) if os.path.exists(
        HERE + '/by_reading.json') else {}
    rows = []
    for r in recs:
        e = ex.get(r['id'], {'runs': [], 'entries': []})
        runs = e['runs']
        P = [x for x in runs if x.startswith('P')]
        D = [x for x in runs if x.startswith('D')]
        T = [x for x in runs if x.startswith('T_')]
        rec = dict(r)
        rec['executed_P'] = P
        rec['executed_D'] = D
        rec['executed_T'] = T if not (P or D) else []
        rec['functions'] = sorted({f'{c["file"]}:{fn[0]}' for c in r['code']
                                   for fn in c['functions']})
        rec['lines'] = sorted({f'{c["file"]}:{ln}' for c in r['code'] for ln in c['lines']})
        rec['statements'] = [{'file': en['file'], 'statements': en['statements']}
                             for en in e.get('entries', [])]
        # step 4
        reach, method, detail = None, None, None
        if r['id'] in plan:
            pl = plan[r['id']]
            rep = rep_of[pl['key']]
            got = sorted(pres.get(rep, []), key=lambda d: str(d['factor']))
            if any(str(d['factor']).startswith('t') for d in got):
                # the 't' runs replace the first threshold runs (chained comparisons fixed)
                got = [d for d in got if not str(d['factor']).startswith('c')]
            for d in got:
                d.setdefault('mode', 'values')
            rec['perturbation_run'] = pl['run']
            rec['perturbation_shared_with'] = rep if rep != r['id'] else None
            rec['perturbation'] = [{k: d.get(k) for k in ('factor', 'mode', 'status', 'reaches',
                                                         'changed_leaves', 'top_keys',
                                                         'error', 'patch_log')} for d in got]
            def informative(d):
                log = d.get('patch_log') or []
                return any(l.startswith('instrumented') or l.startswith('constant') for l in log)
            got = [d for d in got if informative(d) or d.get('status') != 'ok']
            oks = [d for d in got if d.get('status') == 'ok']
            errs = [d for d in got if d.get('status') == 'error under perturbation']
            if any(d.get('reaches') == 'shortlist' for d in oks):
                reach = 'shortlist'
            elif any(d.get('reaches') == 'numbers' for d in oks):
                reach = 'numbers'
            elif errs:
                reach = 'error under perturbation'
            elif len([d for d in oks if d.get('reaches') == 'none' and d['mode'] == 'values']) >= 3 \
                    and (r['kind'] != 'criterion' or len([d for d in oks if d['mode'] == 'thresholds']) in (0, 3)):
                reach = 'none'
            elif oks:
                reach = 'none (1.05 only, 2 and 0.5 pending)'
            else:
                reach = 'not measured'
            method = 'measured'
            rd = reading.get(r['id'])
            if rd and rd.get('override') and reach in ('none', 'none (1.05 only, 2 and 0.5 pending)'):
                reach, method = rd['reaches'], 'by reading (measured patch ineffective by construction)'
            if got and any('NOT INSTRUMENTED' in ' '.join(d.get('patch_log') or []) for d in got):
                method = 'measured (part of the statements not instrumented)'
            if r['id'] in reading:
                detail = reading[r['id']]['note']
        elif r['id'] in reading:
            reach, method = reading[r['id']]['reaches'], 'by reading'
            detail = reading[r['id']]['note']
        rec['reaches'] = reach
        rec['method'] = method
        rec['reading_note'] = detail
        # category of summary table 2
        cat = None
        if r['kind'] in CODED:
            if r.get('unconfirmed'):
                cat = 'g'
            elif not r['code']:
                cat = 'f'
            elif P and reach in ('shortlist', 'numbers', 'error under perturbation') and \
                    rec.get('perturbation_run', '').startswith('P'):
                cat = 'a'
            elif (P or D) and reach in ('shortlist', 'numbers', 'error under perturbation'):
                cat = 'b'
            elif (P or D) and reach == 'none':
                cat = 'c'
            elif (P or D):
                cat = 'pending'
            elif T:
                cat = 'd'
            else:
                cat = 'e'
        rec['category'] = cat
        rows.append(rec)
    json.dump(rows, open(HERE + '/equations.json', 'w'), indent=1, ensure_ascii=False)
    with open(HERE + '/equations.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['id', 'doc_line', 'section', 'kind', 'formula', 'module', 'function', 'lines',
                    'executed_P', 'executed_D', 'executed_T', 'reaches', 'method', 'note'])
        for x in rows:
            mods = sorted({c['file'] for c in x['code']})
            w.writerow([x['id'], ';'.join(map(str, x['doc_lines'])), x['section'], x['kind'],
                        x['formula'], ';'.join(mods),
                        ';'.join(fn.split(':', 1)[1] for fn in x['functions']),
                        ';'.join(x['lines']), ';'.join(x['executed_P']),
                        ';'.join(x['executed_D']), ';'.join(x['executed_T']),
                        x['reaches'] or '', x['method'] or '',
                        x['note'] + (f" [unconfirmed: {x['unconfirmed']}]" if x.get('unconfirmed') else '')
                        + (f" [reading: {x['reading_note']}]" if x.get('reading_note') else '')])
    # summary
    kinds = {}
    for x in rows:
        kinds[x['kind']] = kinds.get(x['kind'], 0) + 1
    raw = json.load(open(HERE + '/raw_hits.json'))
    raw_k = {}
    for x in rows:
        raw_k[x['kind']] = raw_k.get(x['kind'], 0) + len(x['hits'])
    cats = {}
    for x in rows:
        if x['category']:
            cats.setdefault(x['category'], []).append(x['id'])
    rng = random.Random(SEED)
    pool = [x['id'] for x in rows if x['kind'] in CODED and x['code']]
    spot = sorted(rng.sample(pool, 15))
    summ = {'raw_hits': len(raw), 'raw_fenced': sum(h['source'] == 'fenced' for h in raw),
            'raw_inline': sum(h['source'] == 'inline' for h in raw),
            'raw_inline_wrapped': sum(h['source'] == 'inline_wrapped' for h in raw),
            'distinct': len(rows), 'kinds_distinct': kinds, 'kinds_raw': raw_k,
            'categories': {k: len(v) for k, v in sorted(cats.items())},
            'category_ids': cats, 'spot_check_seed': SEED, 'spot_check': spot,
            'reaches': {}}
    for x in rows:
        if x['kind'] in CODED:
            summ['reaches'][str(x['reaches'])] = summ['reaches'].get(str(x['reaches']), 0) + 1
    json.dump(summ, open(HERE + '/summary.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != 'category_ids'}, indent=1))


if __name__ == '__main__':
    main()
