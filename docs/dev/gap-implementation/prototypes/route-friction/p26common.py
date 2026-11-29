"""Shared helpers of the SPEC26 prototypes (planner's scratch; copy, do not import).

Run from s42/p26/ with PYTHONPATH=<snapshot of HEAD 9d1f7e4>:. ; the snapshot is
`git archive HEAD physicroll scenarios` extracted to s42/head (the repository's working tree
is not read: a coder is editing band_plain.py there)."""
import json
import math
import os
import time
from dataclasses import replace

from physicroll import band_diagnosis as bd
from physicroll import band_process as bproc
from physicroll import setup_check as sc

HEAD = os.environ.get('P26_HEAD', os.path.join(os.path.dirname(__file__), '..', 'head'))
SCEN = os.path.join(HEAD, 'scenarios', 'band_diagnosis_setup_check.json')


def demo_case():
    with open(SCEN, encoding='utf-8') as f:
        raw = json.load(f)
    return bd.validate_case(raw)


def route_passes(case):
    """(label, sub-case) for S1..F2 as the set-up check forms them."""
    out = []
    labels = case['setup_check']['route_labels']
    rows = {r['label']: r for r in case['schedule']}
    for lab in labels:
        src = rows[lab]
        p = {'label': lab, 'src': src, 'is_case_pass': lab.startswith('F2')}
        out.append((lab, sc.sub_case(case, p)))
    return out


def model_of(sub, cache):
    """The bite model the engine uses for the sub-case's pass ('auto': Hitchcock, else
    mattress) and the perturbed-bite model (band_diagnosis.perturbed_bite_model)."""
    bpass = bd._bite_pass(sub)
    bite = cache.get(bpass)
    return bite, bd.perturbed_bite_model(sub, bite)


class Solver:
    """solve(mu, y_scale) -> state or None, counting solves and wall time."""

    def __init__(self, sub, model, cache=None, force_scale=1.0):
        self.sub, self.model = sub, model
        self.cache = cache or bd._BiteCache(sub)
        self.base = bd._bite_pass(sub)
        self.n, self.t = 0, 0.0

    def __call__(self, mu, y_scale=1.0):
        t0 = time.perf_counter()
        self.n += 1
        try:
            return self.cache.state(replace(self.base, friction_coefficient=mu,
                                            mean_flow_stress_pa=self.base.mean_flow_stress_pa
                                            * y_scale), model=self.model)
        finally:
            self.t += time.perf_counter() - t0


def g3(x):
    return 'None' if x is None else f'{x:.6g}'
