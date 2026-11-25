"""Package 6 worked numbers: gauge-tolerance budget of the final pass F2 (30 -> 18 um) of the
mill-data route, position control, open gap and with the kiss spring (pointwise), from the
re-solved gauge elasticities of the Phase 4 research [p05_F2.json, p05_F1.json] and the only
disturbance sizes the repository's literature gives:
  flow stress (hardness) 2 %, once per decoiler revolution [TM? LC18 EX, gap-thermal C-iv]
  foil stock thickness +-5 % along the length [PK-S1 F, packaging report: Kerth 0.5-0.7 mm]
Friction, tensions and speed: no typical size in the repository -> 'needs your value'."""
import json, math
R = '/home/user/PhysicRollModel/docs/dev/gap-implementation/prototypes/phase4-research/repo/out/'
def el(pas, inp, hold):
    d = json.load(open(R + f'p05_{pas}.json'))
    return [r['elasticity_gauge'] for r in d['rows'] if r['input'] == inp and r['hold'] == hold
            and r['step'] == 0.02][0]
for hold in ('position_open_gap', 'position_kiss_pointwise'):
    fy2, hin2 = el('F2', 'mean_flow_stress_pa', hold), el('F2', 'entry_thickness_m', hold)
    fy1, hin1 = el('F1', 'mean_flow_stress_pa', hold), el('F1', 'entry_thickness_m', hold)
    # flow stress 2 %: on F2 directly; on F1 it leaves an exit variation that F2 passes on
    # (correlated: the same coil revolution; worst case adds)
    own = 2.0 * fy2
    carried = 2.0 * fy1 * hin2
    lin, rss = own + carried, math.hypot(own, carried)
    print(hold, f'F2 own {own:.3f} %, carried from F1 {carried:.3f} %, sum {lin:.3f} %, rss {rss:.3f} %')
    for tol in (2, 3, 4, 5):
        print(f'   against +-{tol} %: used {lin/tol*100:.0f} % (sum) / {rss/tol*100:.0f} % (rss); margin {tol-lin:+.2f} points')
    print(f'   a +-5 % stock variation at F1 entry alone reaches F2 exit as {5*hin1*hin2:.2f} %')
# averaging over a weighed piece: once-per-revolution wavelength at the F2 exit
lam = math.pi * 1.0 * 260 / 18          # entry coil 1.0 m [scenario kinematics], 260 -> 18 um
L = 0.1
print(f'wavelength at F2 exit {lam:.1f} m; mean over a {L} m piece keeps {abs(math.sin(math.pi*L/lam)/(math.pi*L/lam)):.6f}')
