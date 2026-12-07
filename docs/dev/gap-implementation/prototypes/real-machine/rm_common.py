"""Shared helpers of the SPEC30 planner's prototypes ("the machine as it is"). Read-only.

Every script here imports ``physicroll`` from the working tree and never writes into the
repository: engine runs go to a work directory outside it (``--work``; default
``$TMPDIR/spec30-real-machine``). Engine runs use the app's quick profile
(``band_plain.apply_profile(case, 'quick')``) and at most three run at once, each in its own
spawned process (a set-up run then computes its route passes inside that process, no pool in a
pool).

Run from the repository root, for example:
    PYTHONDONTWRITEBYTECODE=1 python3 docs/dev/gap-implementation/prototypes/real-machine/rm1_entry_chain.py
"""
import copy
import json
import math
import multiprocessing
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

ART = ROOT / 'artifacts' / 'band_diagnosis'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
F1_PREFIX = 'F1 '


def work_dir(arg=None):
    w = Path(arg or Path(os.environ.get('TMPDIR') or tempfile.gettempdir()) / 'spec30-real-machine')
    w.mkdir(parents=True, exist_ok=True)
    return w


def scenario(name):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json').read_text())


def stored(name):
    """A committed result (read only)."""
    return json.loads((ART / f'{name}.result.json').read_text())


def ac_cut():
    """The along-coil worked example with its route cut to F1 and F2 (as the idealisations
    audit's runs, ``ia_runs._ac``), one worker for the route passes."""
    c = scenario('along_coil')
    labels = c['setup_check']['route_labels']
    c['setup_check']['route_labels'] = [x for x in labels if x.startswith(F1_PREFIX) or x == F2]
    c['setup_check']['per_pass_workers'] = 1
    return c


def get(d, *keys):
    for k in keys:
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int) and -len(d) <= k < len(d):
            d = d[k]
        else:
            return None
    return d


def _run_one(args):
    """One engine run in a spawned process: ``(name, case, path, patch)`` where ``patch`` is the
    name of a function in module ``patch_module`` applied in that process before the run (a
    prototype of an engine change, kept in the prototype)."""
    name, case, path, work, patch_module, patch = args
    if patch:
        mod = __import__(patch_module)
        getattr(mod, patch)()
    from physicroll import band_diagnosis as bd, band_plain as bpl
    case, _ = bpl.apply_profile(case, 'quick')
    t = time.time()
    r = bd.diagnose(copy.deepcopy(case), path=path)
    dt = time.time() - t
    Path(work, f'{name}.result.json').write_text(bd.result_json(r))
    return name, dt


def run_cases(jobs, work, max_parallel=3, patch_module=None):
    """``jobs``: list of ``(name, case, path, patch_function_name_or_None)``. Returns
    ``{name: seconds}``; results are written to ``work``."""
    if max_parallel > 3:
        raise SystemExit('at most three runs at once')
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    ctx = multiprocessing.get_context('spawn')
    out = {}
    args = [(n, c, p, str(work), patch_module, f) for n, c, p, f in jobs]
    with ctx.Pool(min(max_parallel, len(args)), initializer=_init_path, initargs=(here,)) as pool:
        for name, dt in pool.imap_unordered(_run_one, args):
            out[name] = dt
            print(f'  ran {name}: {dt:.1f} s', flush=True)
    return out


def _init_path(here):
    for p in (str(ROOT), here):
        if p not in sys.path:
            sys.path.insert(0, p)


def load(work, name):
    return json.loads(Path(work, f'{name}.result.json').read_text())


def fmt(v, scale=1.0, digits=4):
    if v is None:
        return 'none'
    if isinstance(v, str):
        return v
    return f'{v * scale:.{digits}g}'


def pct(a, b):
    if a in (None, 0) or b is None:
        return ''
    return f' ({(b / a - 1) * 100:+.1f} %)'
