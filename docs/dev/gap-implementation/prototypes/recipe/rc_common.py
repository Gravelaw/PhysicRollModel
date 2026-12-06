"""Shared helpers of the SPEC27 planner's prototypes (standard library only; nothing here edits
the repository).

Every private engine name these prototypes touch is reached through THIS file and listed in
``PRIVATE_NAMES``, so that the brief can say exactly which public helpers the build adds:

- ``band_diagnosis._BiteCache``     -> the brief's ``band_diagnosis.nominal_pass_state`` /
                                      ``NominalStates`` (one nominal roll-gap solve, cached; the
                                      engine's own model rule, no sensitivities)
- ``band_diagnosis._stand``         -> the stand's mill modulus (``coil_states`` already reaches
                                      it the same way; the brief adds ``stand_mill_modulus_n_m``)

Run from this folder with
``PYTHONPATH=/home/user/PhysicRollModel:. PYTHONDONTWRITEBYTECODE=1 python3.12 -B <script>``.
"""
import copy
import json
import math
import os
import sys
import time
from types import SimpleNamespace

REPO = os.environ.get('RC_REPO', '/home/user/PhysicRollModel')
if REPO not in sys.path:
    sys.path.insert(0, REPO)
HERE = os.path.dirname(os.path.abspath(__file__))

from physicroll import band_diagnosis as bd          # noqa: E402
from physicroll import band_process as bproc          # noqa: E402
from physicroll import band_products as bpr           # noqa: E402
from physicroll import bite_tribology as bt           # noqa: E402
from physicroll import mill_limits as ml              # noqa: E402

PRIVATE_NAMES = ('band_diagnosis._BiteCache', 'band_diagnosis._stand')


def load(name):
    with open(os.path.join(REPO, 'scenarios', name), encoding='utf-8') as f:
        return json.load(f)


def effective(case):
    return bd.validate_case(copy.deepcopy(case))


class Nominal:
    """One nominal roll-gap solve per pass, cached (the prototype of the brief's public
    ``nominal_pass_state``). Model rule = the engine's ``model_options.bite_model``: 'auto' is the
    sheet model where it accepts the pass, else the experimental foil (mattress) model;
    'auto_half_space' the same with the half-space model; a named model is used alone. A state
    the models refuse raises ValueError with every reason."""

    def __init__(self, eff):
        self.case = eff
        self.cache = bd._BiteCache(eff)                       # PRIVATE (see PRIVATE_NAMES)
        self.option = eff['model_options']['bite_model']
        self.solves = 0
        self.cpu_s = 0.0

    def models(self):
        if self.option == 'auto':
            return ('hitchcock', 'mattress')
        if self.option == 'auto_half_space':
            return ('hitchcock', 'half_space')
        return (self.option,)

    def state(self, src):
        q = bproc.bite_pass(self.case, src)                   # public
        reasons = []
        for m in self.models():
            t = time.process_time()
            key_known = len(self.cache.store)
            try:
                st = self.cache.state(q, m)
                return st
            except ValueError as exc:
                reasons.append(f'{m}: {exc}')
            finally:
                if len(self.cache.store) > key_known:
                    self.solves += 1
                self.cpu_s += time.process_time() - t
        raise ValueError('; '.join(reasons))


def mill_modulus(eff):
    return bd._stand(eff).mill_modulus_n_m                   # PRIVATE (see PRIVATE_NAMES)


def bite_view(eff, st):
    """A bite-like view of a nominal state for the helpers that read only flags, slip, radius
    ratio, force and contact length (``band_process.offset_friction_law``)."""
    flags = list(st.get('flags') or [])
    if st.get('model') == 'experimental_mattress' and bproc.MATTRESS_FLAG not in flags:
        flags.append(bproc.MATTRESS_FLAG)
    if st.get('model') == 'reduced_half_space' and bproc.HALF_SPACE_FLAG not in flags:
        flags.append(bproc.HALF_SPACE_FLAG)
    return SimpleNamespace(flags=flags, forward_slip_fraction=st['forward_slip_fraction'],
                           contact_radius_ratio=st['contact_radius_ratio'],
                           separating_force_n=st['force_n'],
                           contact_length_m=st['contact_length_m'], source='derived')


def heating(eff, src, st, q):
    """Strip exit temperature of a nominal state by the power balance the mill-limit self-check
    uses (``mill_limits.power_balance``): bite dissipation = roll power + net tension power;
    friction power = dissipation - plastic power; then ``bite_tribology.pass_heating`` with the
    entered strip heat share. The engine's own row (``band_process.heating_row``) needs a bite
    response; ``r02_verify_route.py`` compares the two on the proposed route."""
    trib = eff['tribology']
    w = eff['pass']['width_m']
    tension_power = (src['exit_tension_pa'] - src['entry_tension_pa']) \
        * src['exit_thickness_m'] * src['exit_speed_m_s'] * w
    total = (q['roll_mechanical_power_w'] + tension_power) / w
    p_pl = 2 / math.sqrt(3) * src['mean_flow_stress_pa'] \
        * math.log(src['entry_thickness_m'] / src['exit_thickness_m']) \
        * src['exit_thickness_m'] * src['exit_speed_m_s']
    return bt.pass_heating(entry_thickness_m=src['entry_thickness_m'],
                           exit_thickness_m=src['exit_thickness_m'],
                           exit_speed_m_s=src['exit_speed_m_s'],
                           mean_flow_stress_pa=src['mean_flow_stress_pa'],
                           strip_heat_fraction=trib['strip_heat_fraction'],
                           entry_temperature_k=trib['strip_entry_temperature_k'],
                           friction_power_per_width_w_m=max(0.0, total - p_pl))


def um(x):
    return None if x is None else round(x * 1e6, 2)


def dump(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, default=str, allow_nan=False)


class Tee:
    """print to stdout and to a log file beside the script."""

    def __init__(self, path):
        self.f = open(path, 'w', encoding='utf-8')

    def __call__(self, *a):
        s = ' '.join(str(x) for x in a)
        print(s, flush=True)
        self.f.write(s + '\n')
        self.f.flush()
