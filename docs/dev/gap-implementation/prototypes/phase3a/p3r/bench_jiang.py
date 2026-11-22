"""Benchmark attempt against P3-JIA11 Table 2 (thin steel strip 0.2 -> 0.12 mm, 160 mm wide,
WR 63 mm, BUR 228 mm, barrels 249 mm, screw and bending centres 340 mm, E 22000 kg/mm2, mu 0.1,
no tension, no bending, flat rolls, exit gauge 0.12 mm held at the centre).
The source does not print its rolling-force formula. A first attempt with Stone's formula and
Hitchcock flattening did not converge (the case lies near Stone's limiting gauge, the force law
is very steep). Used instead: a LINEAR strip law p = p_c - Q (h - 0.12 mm), Q = Q_FACTOR * p_c/(H - h),
with p_c calibrated so that the open-gap rolling force is 620.25 kN; bite half-length from
Hitchcock at p_c. One calibrated number (p_c), one assumed (Q_FACTOR). [computed]"""
import math
from stack4h import Mill, run, linear_law

E = 22000 * 9.80665e6
mill = Mill(0.063, 0.228, 0.249, 0.249, 0.340, 0.340, m=83, e=E)
B, HIN, HOUT, R = 0.160, 0.2e-3, 0.12e-3, 0.0315
C0 = 16 * (1 - 0.09) / (math.pi * E)
ns = sum(1 for x in mill.x if x < B / 2)
i10 = min(range(ns), key=lambda i: abs(mill.x[i] - (B / 2 - 0.010)))

def case(pc, qf, kiss):
    a = 0.5 * math.sqrt(R * (1 + C0 * pc / (HIN - HOUT)) * (HIN - HOUT))
    return run(mill, B, law=linear_law(pc, HOUT, qf * pc / (HIN - HOUT)), a_bite=a,
               gauge_centre=HOUT, kiss=kiss, iters=80), a

print('Q_FACTOR  status  rolling kN  WR-BUR kN  kiss kN  crown um (10 mm in)  kiss length mm  conv')
for qf in (0.5, 1.0, 2.0):
    lo, hi = 1e6, 8e6
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if case(mid, qf, False)[0]['strip_force'] < 620.25e3:
            lo = mid
        else:
            hi = mid
    pc = 0.5 * (lo + hi)
    for kiss in (False, True):
        r, a = case(pc, qf, kiss)
        print('%7.1f   %-6s %9.1f %10.1f %8.1f %12.2f %18.1f     %s' % (
            qf, 'kiss' if kiss else 'open', r['strip_force'] / 1e3, r['screw_load'] / 1e3,
            r['kiss_force'] / 1e3, (r['h'][0] - r['h'][i10]) * 1e6,
            r['kiss_length_each_side'] * 1e3, r['converged']))
    print('          p_c %.2f kN/mm, bite half-length %.2f mm' % (pc / 1e6, a * 1e3))
print('source    open       620.25     620.25     0.00        45.56                0.0')
print('source    kiss       595.99     661.29    65.30        36.54               36.0')
