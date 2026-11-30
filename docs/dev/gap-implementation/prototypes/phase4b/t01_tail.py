"""Phase 4b planner prototype t01: the tail estimate. Entry tension of a pass falls to zero
(fractions 1, 0.5, 0.25, 0.1, 0.02, 0): per roll-gap model (sheet = Hitchcock, foil = mattress,
reduced half-space) the force at the product gauge and the exit gauge at the run's screw
position (open gap, mill modulus of the case); the linear estimate from the gauge elasticity
beside it; the entry-span trough threshold (Good 2009, proportional to sqrt(tension)).
usage: P4B_REPO=<worktree> PYTHONPATH=<worktree>:. python3 t01_tail.py S1|F1|F2"""
import sys, math, time
from p4common import base_case
from p4bite import Mill, secant
from physicroll import strip_shape as ss
CP = sys.argv[1] if len(sys.argv) > 1 else 'F2'
case = base_case(CP, ())
m = Mill(case); s0 = m.src(); M = m.mill_modulus
h1 = s0['exit_thickness_m']
print(f'{CP}: {s0["entry_thickness_m"]*1e6:.0f}->{h1*1e6:.0f} um, entry tension {s0["entry_tension_pa"]/1e6:.0f} MPa, mill modulus {M:.3g} N/m')
for model in ('hitchcock', 'mattress', 'half_space'):
    t0 = time.time()
    try:
        F0 = m.state(s0, model)['force_n']
    except ValueError as exc:
        print(f'  {model}: base refused: {str(exc)[:150]}'); continue
    S0 = h1 - F0 / M
    base_line = None
    for frac in (1.0, 0.5, 0.25, 0.1, 0.02, 0.0):
        te = s0['entry_tension_pa'] * frac
        try:
            st = m.state(dict(s0, entry_tension_pa=te), model)
            hg = secant(lambda h: M * (h - S0) - m.state(dict(s0, entry_tension_pa=te, exit_thickness_m=h), model)['force_n'], h1, h1 * 1.002)
            trough = (ss.trough_critical_lateral_stress_pa(s0['entry_thickness_m'], case['spans']['entry_span_length_m'], te) if te > 0 else None)
            print(f'  {model:10s} entry tension {100*frac:5.1f} %: force {st["force_n"]/1e3:8.1f} kN ({100*(st["force_n"]/F0-1):+6.1f} %), gauge at run screw {100*(hg/h1-1):+6.2f} %'
                  + (f', entry-span trough onset {trough/1e6:.4f} MPa' if trough is not None else ', entry span: no trough threshold (no tension)'), flush=True)
        except ValueError as exc:
            print(f'  {model:10s} entry tension {100*frac:5.1f} %: REFUSED {str(exc)[:160]}', flush=True)
    print(f'  {model}: {time.time()-t0:.1f} s')
