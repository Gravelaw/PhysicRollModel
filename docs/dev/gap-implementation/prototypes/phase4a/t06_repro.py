"""Package 7: do three cells of the research's house 3 (F1, table A1/A3) reproduce on the current
code? Central differences of re-solved states on the lean path (t01), base case of p4common F1.
Research values [phase4-repo-and-framing.md 3.4, A1/A3, step 0.02 / 0.05]:
  force vs friction coefficient           E +1.61 / +1.61
  kiss force (pointwise) vs exit gauge     E -11.9 / -11.9   (exit gauge moves next entry too)
  strip exit temperature vs entry tension  abs -2.33 / -2.33 K per 100 %"""
import copy, sys, time
sys.argv = [sys.argv[0], 'healthy_F1', 'lean']
import t01_fastpath as T
import p4common as pc
from physicroll import band_diagnosis as bd

base = pc.base_case('F1', ('F2',), quick=True)
g = pc.getp
OUT = {'force': lambda r: g(r, 'bite.separating_force_n'),
       'kiss_pw': lambda r: g(r, 'width.roll_stack.levels.pointwise.base.kiss_force_n'),
       'T_exit': lambda r: g(r, 'process.heating.operating.exit_temperature_k')}
CELLS = [('force', ['pass.friction_coefficient'], 'E', +1.61),
         ('kiss_pw', ['pass.exit_thickness_m', 'schedule.0.entry_thickness_m'], 'E', -11.9),
         ('T_exit', ['pass.entry_tension_pa'], 'abs', -2.33)]
cache = {}
def run(c):
    r = bd.diagnose(copy.deepcopy(c))
    return {k: f(r) for k, f in OUT.items()}
r0 = run(base)
print('base', r0)
t0 = time.time()
for out, paths, mode, ref in CELLS:
    vals = []
    for step in (0.02, 0.05):
        y = []
        for s in (+1, -1):
            c = copy.deepcopy(base)
            for p in paths:
                pc.setp(c, p, pc.getp(c, p) * (1 + s * step))
            y.append(run(c)[out])
        d = (y[0] - y[1]) / (2 * step)
        vals.append(d / r0[out] if mode == 'E' else d)
    print(f'{out} vs {paths[0]}: {mode} {vals[0]:+.4g} / {vals[1]:+.4g}  (research {ref:+.4g})', flush=True)
print('elapsed s', round(time.time() - t0, 1))
