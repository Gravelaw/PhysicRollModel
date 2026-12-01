"""Step 4: does a record's relation reach the result? (measured, run-time patches only)

    python3.12 perturb.py one REC_ID FACTOR RUN     # one perturbed run in this process
    python3.12 perturb.py base RUN                  # an unperturbed repeat (determinism check)
    python3.12 perturb.py plan                      # write plan.json (record -> run, patch key)
    python3.12 perturb.py all [--jobs 4]            # run the plan: 1.05, then 2 and 0.5

Method. The statements of a record (exec.json, the ones the tracer saw run) are rewritten at run
time in this process only: the source of the OUTERMOST function holding the statement is parsed,
the statement is instrumented, the function is compiled with the module's globals and its
``__code__`` is replaced (every existing reference sees the new code; nothing on disk changes).
Instrumentation per statement kind:
  * assignment / augmented assignment: ``target = _eqa_scale_(target)`` inserted after it;
  * return: ``return _eqa_scale_(value)``;
  * expression call (``x.append(v)`` and the like): every argument wrapped;
  * if / elif / while / assert (a criterion): every comparator on the right of a comparison
    scaled (the threshold or the compared model value moves by the factor);
  * a module-level constant: the module attribute is replaced.
``_eqa_scale_`` multiplies every number inside the value (floats and complex by the factor, ints
rounded, bools and text untouched, lists/tuples/dicts recursively).
The run is the cheapest traced run that executed the statements; pools are forced serial
(runs_lib.force_serial) so the patch is active wherever the statement runs.
"""
import ast
import copy
import hashlib
import importlib
import json
import os
import subprocess
import sys
import textwrap
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.pycache_prefix = HERE + '/pycache'
os.environ['PYTHONPYCACHEPREFIX'] = sys.pycache_prefix
PKG = '/home/user/PhysicRollModel/physicroll/'
OUT = HERE + '/perturb'

FACTOR = 1.0


def _eqa_scale_(x):
    f = FACTOR
    if x is None or isinstance(x, (bool, str, bytes)):
        return x
    if isinstance(x, int):
        return int(round(x * f))
    if isinstance(x, (float, complex)):
        return x * f
    if isinstance(x, list):
        return [_eqa_scale_(v) for v in x]
    if isinstance(x, tuple) and type(x) is tuple:
        return tuple(_eqa_scale_(v) for v in x)
    if isinstance(x, dict) and type(x) is dict:
        return {k: _eqa_scale_(v) for k, v in x.items()}
    return x


def _call(arg):
    return ast.Call(func=ast.Name('_eqa_scale_', ast.Load()), args=[arg], keywords=[])


def _load(target):
    t = copy.deepcopy(target)
    for n in ast.walk(t):
        if hasattr(n, 'ctx'):
            n.ctx = ast.Load()
    return t


def _store_targets(t):
    if isinstance(t, (ast.Tuple, ast.List)):
        out = []
        for e in t.elts:
            out += _store_targets(e)
        return out
    if isinstance(t, ast.Starred):
        return _store_targets(t.value)
    return [t]


class _Instrument(ast.NodeTransformer):
    def __init__(self, lines, compare_only=False):
        self.lines = set(lines)
        self.done = set()
        self.compare_only = compare_only

    def _post(self, node, targets):
        extra = []
        for t in targets:
            for s in _store_targets(t):
                extra.append(ast.Assign(targets=[copy.deepcopy(s)], value=_call(_load(s)),
                                        lineno=node.lineno))
        return [node] + extra

    def _scale_compares(self, expr):
        class C(ast.NodeTransformer):
            def visit_Compare(self, n):
                self.generic_visit(n)
                if len(n.comparators) > 1 and CHAINED_OUTER:
                    # a <= x <= b: the outer operands are the thresholds
                    n.left = _call(n.left)
                    n.comparators = n.comparators[:-1] + [_call(n.comparators[-1])]
                else:
                    n.comparators = [_call(c) for c in n.comparators]
                return n
        return C().visit(expr)

    def generic_stmt(self, node):
        hit = node.lineno in self.lines
        node = self.generic_visit(node)
        if not hit:
            return node
        self.done.add(node.lineno)
        if self.compare_only:
            # criterion mode: every comparison inside the statement has its right-hand
            # operands scaled (thresholds in if-tests, conditional expressions, returned or
            # assigned booleans)
            for fld in ('test', 'value', 'targets'):
                pass
            n0 = sum(isinstance(n, ast.Compare) for n in ast.walk(node))
            if n0 == 0:
                self.done.discard(node.lineno)
                return node
            for field, val in ast.iter_fields(node):
                if field in ('body', 'orelse', 'handlers', 'finalbody'):
                    continue
                if isinstance(val, ast.AST):
                    setattr(node, field, self._scale_compares(val))
                elif isinstance(val, list):
                    setattr(node, field, [self._scale_compares(v) if isinstance(v, ast.AST)
                                          else v for v in val])
            return node
        if isinstance(node, ast.Assign):
            return self._post(node, node.targets)
        if isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            return self._post(node, [node.target])
        if isinstance(node, ast.Return) and node.value is not None:
            node.value = _call(node.value)
            return node
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            node.value.args = [_call(a) for a in node.value.args]
            for k in node.value.keywords:
                k.value = _call(k.value)
            return node
        if isinstance(node, (ast.If, ast.While)):
            node.test = self._scale_compares(node.test)
            return node
        if isinstance(node, ast.Assert):
            node.test = self._scale_compares(node.test)
            return node
        if isinstance(node, ast.Expr):
            node.value = _call(node.value)
            return node
        self.done.discard(node.lineno)
        return node

    visit_Assign = visit_AugAssign = visit_AnnAssign = visit_Return = generic_stmt
    visit_Expr = visit_If = visit_While = visit_Assert = generic_stmt


def _outermost(tree, line):
    """(class name or None, function node) of the outermost function holding ``line``."""
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= line <= n.end_lineno:
            return None, n
        if isinstance(n, ast.ClassDef) and n.lineno <= line <= n.end_lineno:
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and \
                        m.lineno <= line <= m.end_lineno:
                    return n.name, m
            return n.name, None
    return None, None


COMPARE_ONLY = False
CHAINED_OUTER = False


def apply_patch(statements):
    """``statements``: [(file, lineno)]. Installs the instrumented code; returns a log list."""
    log = []
    groups = {}
    for f, ln in statements:
        tree = ast.parse(open(PKG + f, encoding='utf-8').read())
        cls, fn = _outermost(tree, ln)
        if fn is None:
            # module-level (or class-level) constant assignment
            node = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign) and n.lineno == ln)
            mod = importlib.import_module('physicroll.' + f[:-3])
            owner = getattr(mod, cls) if cls else mod
            for t in node.targets:
                name = t.id
                setattr(owner, name, _eqa_scale_(getattr(owner, name)))
                log.append(f'constant {f}:{ln} {name}')
            continue
        groups.setdefault((f, cls, fn.name, fn.lineno), []).append(ln)
    for (f, cls, name, defline), lines in groups.items():
        mod = importlib.import_module('physicroll.' + f[:-3])
        tree = ast.parse(open(PKG + f, encoding='utf-8').read())
        _, fn = _outermost(tree, defline)
        fn = copy.deepcopy(fn)
        fn.decorator_list = []
        ins = _Instrument(lines, COMPARE_ONLY)
        fn = ins.visit(fn)
        missing = set(lines) - ins.done
        if missing:
            log.append(f'NOT INSTRUMENTED {f}:{sorted(missing)}')
        ast.fix_missing_locations(fn)
        code = compile(ast.Module(body=[fn], type_ignores=[]), PKG + f, 'exec')
        ns = {}
        mod.__dict__['_eqa_scale_'] = _eqa_scale_
        exec(code, mod.__dict__, ns)
        new = ns[name]
        if cls is None:
            orig = mod.__dict__[name]
        else:
            orig = getattr(mod, cls).__dict__[name]
        for attr in ('__func__', 'fget'):
            orig = getattr(orig, attr, orig)
        if hasattr(orig, '__wrapped__'):
            orig = orig.__wrapped__
        if orig.__code__.co_freevars != new.__code__.co_freevars:
            raise RuntimeError(f'free variables differ for {f}:{name}')
        orig.__code__ = new.__code__
        log.append(f'instrumented {f}:{cls + "." if cls else ""}{name} lines {sorted(lines)}')
    return log


# ------------------------------------------------------------------------- comparison
SHORTLIST_ROOTS = ('hypotheses', 'leading_hypotheses', 'family_summary', 'rankings')


def _diff(a, b, path, out, limit=4000):
    if len(out) >= limit:
        return
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        out.append(path)
        return
    if isinstance(a, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b:
                out.append(path + (k,))
            else:
                _diff(a[k], b[k], path + (k,), out, limit)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(path + ('<len>',))
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, path + (i,), out, limit)
    elif a != b:
        out.append(path)


def compare(base_text, new_text):
    if base_text == new_text:
        return {'reaches': 'none'}
    a, b = json.loads(base_text), json.loads(new_text)
    paths = []
    _diff(a, b, (), paths)
    short = [p for p in paths if p and p[0] in SHORTLIST_ROOTS and (
        p[0] != 'hypotheses' or any(k in ('score', 'standing', 'rank') for k in p[2:3]))]
    if any(p and p[0] in ('hypotheses',) and len(p) > 2 and p[2] in ('score', 'standing', 'rank')
           for p in paths) or any(p and p[0] in ('leading_hypotheses', 'rankings') for p in paths):
        reach = 'shortlist'
    else:
        reach = 'numbers'
    top = {}
    for p in paths:
        k = p[0] if p else '<root>'
        top[k] = top.get(k, 0) + 1
    tops = sorted(top.items(), key=lambda kv: -kv[1])
    return {'reaches': reach, 'changed_leaves': len(paths), 'top_keys': tops[:5],
            'shortlist_paths': [list(map(str, p)) for p in short[:5]]}


# ------------------------------------------------------------------------- one run
def one(rec_id, factor, run):
    global FACTOR, COMPARE_ONLY, CHAINED_OUTER
    COMPARE_ONLY = factor[0] in 'ct'
    CHAINED_OUTER = factor[0] == 't'     # 't': chained comparisons scale the outer operands
    FACTOR = float(factor.lstrip('ct'))
    import runs_lib
    runs_lib.force_serial()
    os.makedirs(OUT, exist_ok=True)
    plan = json.load(open(HERE + '/plan.json'))[rec_id]
    stm = [tuple(x) for x in plan['statements']]
    t0 = time.time()
    res = {'record': rec_id, 'factor': factor, 'run': run, 'statements': stm,
           'mode': 'thresholds' if COMPARE_ONLY else 'values'}
    try:
        res['patch_log'] = apply_patch(stm)
    except Exception as exc:                  # noqa: BLE001
        res.update(status='patch_failed', error=repr(exc))
        json.dump(res, open(f'{OUT}/{rec_id}__{factor}__{run}.json', 'w'), indent=1)
        print(json.dumps(res)[:300])
        return
    try:
        text = runs_lib.run(run)
        base = open(f'{HERE}/results/{run}.result.json').read()
        res.update(status='ok', **compare(base, text),
                   sha256=hashlib.sha256(text.encode()).hexdigest())
    except Exception as exc:                  # noqa: BLE001
        res.update(status='error under perturbation', error=repr(exc)[:500])
    res['seconds'] = round(time.time() - t0, 1)
    json.dump(res, open(f'{OUT}/{rec_id}__{factor}__{run}.json', 'w'), indent=1)
    print(json.dumps({k: res[k] for k in res if k not in ('statements',)})[:400], flush=True)


def base(run):
    import runs_lib
    runs_lib.force_serial()
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    text = runs_lib.run(run)
    ref = open(f'{HERE}/results/{run}.result.json').read()
    res = {'run': run, 'identical_to_traced_run': text == ref, 'seconds': round(time.time() - t0, 1)}
    json.dump(res, open(f'{OUT}/BASE__{run}.json', 'w'))
    print(json.dumps(res), flush=True)


# ------------------------------------------------------------------------- plan and driver
def run_seconds():
    out = {}
    for p in os.listdir(HERE + '/traces'):
        if p.endswith('.meta.json'):
            m = json.load(open(HERE + '/traces/' + p))
            if m['status'] == 'ok':
                out[m['run']] = m['seconds']
    return out


def plan():
    ex = json.load(open(HERE + '/exec.json'))
    secs = run_seconds()
    out = {}
    for rid, e in ex.items():
        runs = [r for r in e['runs'] if r in secs]
        if not runs:
            continue
        # the cheapest run that executed the record; its executed statements
        # prefer runs on the cause-finding path (their result carries the shortlist), then the
        # cheapest; the set-up path (P3, D_app_*) has no hypotheses
        cheapest = min(secs[r] for r in runs)
        diag = [r for r in runs if not (r.startswith('P3') or r.startswith('D_app'))
                and secs[r] <= max(2 * cheapest, cheapest + 30)]
        run = min(diag or runs, key=lambda r: (secs[r], r))
        stm = []
        for ent in e['entries']:
            if run in ent['runs']:
                tr = json.load(open(f'{HERE}/traces/{run}.lines.json')).get(ent['file'], [])
                trs = set(tr)
                for a, b in ent['statements']:
                    if any(x in trs for x in range(a, b + 1)):
                        stm.append((ent['file'], a))
        key = json.dumps(sorted(stm))
        out[rid] = {'run': run, 'seconds': secs[run], 'statements': sorted(stm), 'key': key}
    json.dump(out, open(HERE + '/plan.json', 'w'), indent=1)
    print('planned', len(out), 'distinct patches', len({v['key'] for v in out.values()}))


def _launch(jobs, timeout_of, njobs=4):
    log = open(HERE + '/perturb.log', 'a')
    procs, queue = [], list(jobs)
    while queue or procs:
        while queue and len(procs) < njobs:
            args = queue.pop(0)
            p = subprocess.Popen([sys.executable, __file__] + list(args), stdout=log, stderr=log)
            procs.append((args, p, time.time()))
        time.sleep(0.5)
        for item in list(procs):
            args, p, t = item
            if p.poll() is not None:
                procs.remove(item)
            elif time.time() - t > timeout_of(args):
                p.kill()
                rec, fac, run = args[1], args[2], args[3]
                json.dump({'record': rec, 'factor': float(fac), 'run': run, 'status': 'timeout'},
                          open(f'{OUT}/{rec}__{fac}__{run}.json', 'w'))
                procs.remove(item)
        log.flush()


def done(rec, fac, run):
    p = f'{OUT}/{rec}__{fac}__{run}.json'
    return json.load(open(p)) if os.path.exists(p) else None


def all_(only=None):
    os.makedirs(OUT, exist_ok=True)
    pl = json.load(open(HERE + '/plan.json'))
    secs = run_seconds()
    # one representative record per distinct patch
    reps = {}
    for rid in sorted(pl):
        reps.setdefault(pl[rid]['key'], rid)
    order = sorted(reps.values(), key=lambda r: (pl[r]['seconds'], r))
    if only:
        order = [r for r in order if r in only]

    def tmo(args):
        return 5 * secs.get(args[3], 300) + 240
    # round 1: factor 1.05
    _launch([('one', r, '1.05', pl[r]['run']) for r in order if not done(r, '1.05', pl[r]['run'])], tmo)
    # round 2: 2 and 0.5 where 1.05 changed nothing
    second = [r for r in order if (done(r, '1.05', pl[r]['run']) or {}).get('reaches') == 'none']
    jobs = []
    for r in second:
        for fac in ('2', '0.5'):
            if not done(r, fac, pl[r]['run']):
                jobs.append(('one', r, fac, pl[r]['run']))
    _launch(jobs, tmo)


def criteria():
    """Criterion records again, scaling the comparisons (thresholds) instead of values."""
    pl = json.load(open(HERE + '/plan.json'))
    recs = {r['id']: r for r in json.load(open(HERE + '/records.json'))}
    secs = run_seconds()
    ids = [r for r in sorted(pl) if recs[r]['kind'] == 'criterion']
    jobs = [('one', r, f, pl[r]['run']) for r in ids for f in ('c1.05', 'c2', 'c0.5')
            if not done(r, f, pl[r]['run'])]
    _launch(jobs, lambda a: 5 * secs.get(a[3], 300) + 240)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'one':
        one(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == 'base':
        base(sys.argv[2])
    elif cmd == 'plan':
        plan()
    elif cmd == 'criteria':
        criteria()
    elif cmd == 'all':
        all_(set(sys.argv[2:]) or None)
