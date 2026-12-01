"""Follow-up: shortlist effect on the six cause-path worked examples that carry observations.

    python3.12 perturb2.py plan                 # plan2.json: (record, example) -> statements, rep
    python3.12 perturb2.py one REP FACTOR RUN   # one perturbed run (FACTOR e.g. 2, 0.5, t2)
    python3.12 perturb2.py all                  # factors 2 and 0.5, then 1.05 where those moved
                                                # the hypotheses

Same patching as perturb.py (run-time, harness process only). The statements patched are the
record's statements that the example's own traced run executed. Criteria whose statements hold
a comparison are scaled in threshold mode (prefix 't': comparisons' right operands, outer bounds
of a chained comparison); everything else in value mode. Records with identical statement sets
on one example share one run. Output: perturb2/<rep>__<factor>__<run>.json with the hypothesis
changes (scores, standings, order, leader, before/after of the hypotheses that moved).
"""
import ast
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.pycache_prefix = HERE + '/pycache'
os.environ['PYTHONPYCACHEPREFIX'] = sys.pycache_prefix
OUT = HERE + '/perturb2'
EXAMPLES = ['bearing_order', 'thin_gauge_chatter', 'realistic_header', 'mill_data',
            'lengthwise_bands', 'battery_foil']
RUNS = ['D_cli_' + k for k in EXAMPLES]


def plan():
    import codemap
    ex = json.load(open(HERE + '/exec.json'))
    eq = {x['id']: x for x in json.load(open(HERE + '/equations.json'))}
    out, reps = {}, {}
    for rid, x in sorted(eq.items()):
        if x.get('category') not in ('a', 'b', 'c'):
            continue
        for run in RUNS:
            if run not in ex[rid]['runs']:
                continue
            tr = {f: set(v) for f, v in json.load(open(f'{HERE}/traces/{run}.lines.json')).items()}
            stm = []
            for en in ex[rid]['entries']:
                for a, b in en['statements']:
                    if any(i in tr.get(en['file'], ()) for i in range(a, b + 1)):
                        stm.append((en['file'], a))
            if not stm:
                continue
            mode = 'values'
            if x['kind'] == 'criterion':
                has = False
                for f, ln in stm:
                    n = codemap.statement(f, ln)
                    if n is not None and any(isinstance(c, ast.Compare) for c in ast.walk(n)):
                        has = True
                mode = 'thresholds' if has else 'values'
            key = json.dumps([run, mode, sorted(stm)])
            rep = reps.setdefault(key, rid)
            out[f'{rid}|{run}'] = {'record': rid, 'run': run, 'statements': sorted(stm),
                                  'mode': mode, 'rep': rep}
    json.dump(out, open(HERE + '/plan2.json', 'w'), indent=1)
    print('record-example pairs', len(out), 'distinct runs per factor', len(set(reps.values()) and reps))


def hyp_view(res):
    hs = res.get('hypotheses') or []
    by = {h['id']: (h['score'], h['standing'], h['rank']) for h in hs}
    order = [h['id'] for h in sorted(hs, key=lambda h: (h['rank'], h['id']))]
    return by, order, list(res.get('leading_hypotheses') or [])


def compare_hyp(base, new):
    b, ob, lb = hyp_view(base)
    n, on, ln = hyp_view(new)
    sc = [(k, b[k][0], n[k][0]) for k in b if k in n and b[k][0] != n[k][0]]
    st = [(k, b[k][1], n[k][1]) for k in b if k in n and b[k][1] != n[k][1]]
    return {'score_changed': sc, 'standing_changed': st, 'order_changed': ob != on,
            'order_before': ob[:5], 'order_after': on[:5],
            'leader_changed': lb != ln, 'leader_before': lb, 'leader_after': ln,
            'hypotheses_moved': [{'id': k, 'before': list(b[k]), 'after': list(n[k])}
                                 for k in b if k in n and b[k] != n[k]]}


def one(rep, factor, run):
    import perturb
    import runs_lib
    runs_lib.force_serial()
    p = json.load(open(HERE + '/plan2.json'))[f'{rep}|{run}']
    thr = p['mode'] == 'thresholds'
    perturb.COMPARE_ONLY = thr
    perturb.CHAINED_OUTER = thr
    perturb.FACTOR = float(factor)
    tag = ('t' if thr else '') + factor
    os.makedirs(OUT, exist_ok=True)
    res = {'record': rep, 'factor': tag, 'run': run, 'mode': p['mode'],
           'statements': p['statements']}
    t0 = time.time()
    try:
        res['patch_log'] = perturb.apply_patch([tuple(s) for s in p['statements']])
        text = runs_lib.run(run)
        base = open(f'{HERE}/results/{run}.result.json').read()
        cmp_ = perturb.compare(base, text)
        res.update(status='ok', changed_any=cmp_['reaches'] != 'none',
                   top_keys=cmp_.get('top_keys'),
                   **compare_hyp(json.loads(base), json.loads(text)))
    except Exception as exc:                 # noqa: BLE001
        res.update(status='error under perturbation', error=repr(exc)[:400])
    res['seconds'] = round(time.time() - t0, 1)
    json.dump(res, open(f'{OUT}/{rep}__{factor}__{run}.json', 'w'), indent=1)
    print(json.dumps({k: res[k] for k in ('record', 'factor', 'run', 'status')}), flush=True)


def done(rep, factor, run):
    p = f'{OUT}/{rep}__{factor}__{run}.json'
    return json.load(open(p)) if os.path.exists(p) else None


def launch(jobs, njobs=4):
    import perturb
    secs = perturb.run_seconds()
    log = open(HERE + '/perturb2.log', 'a')
    procs, queue = [], list(jobs)
    while queue or procs:
        while queue and len(procs) < njobs:
            a = queue.pop(0)
            procs.append((a, subprocess.Popen([sys.executable, __file__, 'one'] + list(a),
                                              stdout=log, stderr=log), time.time()))
        time.sleep(0.5)
        for it in list(procs):
            a, pr, t = it
            if pr.poll() is not None:
                procs.remove(it)
            elif time.time() - t > 4 * secs.get(a[2], 300) + 300:
                pr.kill()
                json.dump({'record': a[0], 'factor': a[1], 'run': a[2], 'status': 'timeout'},
                          open(f'{OUT}/{a[0]}__{a[1]}__{a[2]}.json', 'w'))
                procs.remove(it)
        log.flush()


def moved(d):
    return d and d.get('status') == 'ok' and (d['score_changed'] or d['standing_changed']
                                              or d['order_changed'] or d['leader_changed'])


def all_():
    os.makedirs(OUT, exist_ok=True)
    p = json.load(open(HERE + '/plan2.json'))
    reps = sorted({(v['rep'], v['run']) for v in p.values()},
                  key=lambda t: (RUNS.index(t[1]), t[0]))
    for fac in ('2', '0.5'):
        launch([(r, fac, run) for r, run in reps if not done(r, fac, run)])
    launch([(r, '1.05', run) for r, run in reps if not done(r, '1.05', run)
            and (moved(done(r, '2', run)) or moved(done(r, '0.5', run)))])


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'plan':
        plan()
    elif c == 'one':
        one(*sys.argv[2:5])
    elif c == 'all':
        all_()
