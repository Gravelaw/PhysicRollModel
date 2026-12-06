"""Line execution of physicroll/ per run (sys.monitoring, Python 3.12).

    python3.12 trace_runs.py one RUN_NAME          # one run in this process
    python3.12 trace_runs.py all [--jobs 4]        # every run of runs_lib.RUNS, 4 processes
    python3.12 trace_runs.py tests MODULE [...]    # unittest modules under the tracer (T set)

Pools: runs_lib.force_serial() makes the engine's spawn pools fall back to running their jobs in
this process (the engine's own documented fallback), so the tracer sees every line.
Output: traces/<name>.lines.json ({file: [lines]}), results/<name>.result.json (canonical text),
traces/<name>.meta.json (seconds, sha256, status).
"""
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.pycache_prefix = HERE + '/pycache'
os.environ['PYTHONPYCACHEPREFIX'] = sys.pycache_prefix
PKG = '/home/user/PhysicRollModel/physicroll/'


def start_tracer():
    mon = sys.monitoring
    tool = mon.PROFILER_ID if mon.get_tool(mon.PROFILER_ID) is None else 4
    mon.use_tool_id(tool, 'eq-audit')
    hits = {}

    def on_line(code, line):
        f = code.co_filename
        if f.startswith(PKG):
            hits.setdefault(f[len(PKG):], set()).add(line)
        return mon.DISABLE

    mon.register_callback(tool, mon.events.LINE, on_line)
    mon.set_events(tool, mon.events.LINE)
    return hits


def dump_hits(hits, path):
    json.dump({f: sorted(v) for f, v in sorted(hits.items())}, open(path, 'w'))


def one(name):
    import runs_lib
    runs_lib.force_serial()
    os.makedirs(HERE + '/traces', exist_ok=True)
    os.makedirs(HERE + '/results', exist_ok=True)
    hits = start_tracer()
    t0 = time.time()
    status = 'ok'
    try:
        text = runs_lib.run(name)
    except Exception as exc:                     # noqa: BLE001
        text, status = None, f'error: {exc!r}'
    dt = time.time() - t0
    dump_hits(hits, f'{HERE}/traces/{name}.lines.json')
    meta = {'run': name, 'seconds': round(dt, 1), 'status': status,
            'lines': sum(len(v) for v in hits.values())}
    if text is not None:
        open(f'{HERE}/results/{name}.result.json', 'w').write(text)
        meta['sha256'] = hashlib.sha256(text.encode()).hexdigest()
    json.dump(meta, open(f'{HERE}/traces/{name}.meta.json', 'w'), indent=1)
    print(json.dumps(meta), flush=True)


def tests(mods):
    import unittest
    os.chdir('/home/user/PhysicRollModel')
    sys.path.insert(0, '/home/user/PhysicRollModel')
    import runs_lib
    runs_lib.force_serial()
    os.makedirs(HERE + '/traces', exist_ok=True)
    hits = start_tracer()
    suite = unittest.defaultTestLoader.loadTestsFromNames(mods)
    res = unittest.TextTestRunner(verbosity=0).run(suite)
    tag = 'T_' + '_'.join(m.split('.')[-1] for m in mods)[:150]
    dump_hits(hits, f'{HERE}/traces/{tag}.lines.json')
    print(json.dumps({'tests': mods, 'ran': res.testsRun, 'failures': len(res.failures),
                      'errors': len(res.errors), 'trace': tag}), flush=True)


def all_runs(jobs, names=None, timeout=7200):
    import runs_lib
    names = names or list(runs_lib.RUNS)
    procs, queue = [], list(names)
    log = open(HERE + '/trace_runs.log', 'a')
    while queue or procs:
        while queue and len(procs) < jobs:
            n = queue.pop(0)
            p = subprocess.Popen([sys.executable, __file__, 'one', n], stdout=log, stderr=log)
            procs.append((n, p, time.time()))
        time.sleep(1)
        for item in list(procs):
            n, p, t = item
            if p.poll() is not None:
                procs.remove(item)
            elif time.time() - t > timeout:
                p.kill()
                log.write(json.dumps({'run': n, 'status': 'timeout'}) + '\n')
                procs.remove(item)
        log.flush()


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(sys.argv[2])
    elif sys.argv[1] == 'tests':
        tests(sys.argv[2:])
    else:
        names = [a for a in sys.argv[2:] if not a.startswith('--')]
        all_runs(4, names or None)
