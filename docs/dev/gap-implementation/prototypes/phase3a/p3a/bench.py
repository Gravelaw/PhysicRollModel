"""SPEC23 pkg 5: the two published cases run through the SPEC23 solver (prototype), as the
research ran them through stack4h.py. P3-JIA11 Table 2 [FT]: linear strip law calibrated on the
open-gap rolling force 620.25 kN (secant on p_c), Q = factor*p_c/(H - h), bite half-length from
Hitchcock at p_c, exit gauge 0.12 mm held at the centre. P3-MAS83 Fig. 17 [FT p.852]: assumed
strip stiffness p/(H - h), bite half-length 2 mm, camber for a flat strip at zero bending (found
by a verified bracket), bending -40/-20/0/+20 tf total (half per chock), screw load 300 tf."""
import math, time
from stack import Stack, solve, parabola, crown, gauge_at
t0 = time.time()
E = 22000 * 9.80665e6
S = Stack(0.063, 0.228, 0.249, 0.249, 0.340, 0.340, 0.160, 0.003, e=E)
HIN, HOUT, R = 0.2e-3, 0.12e-3, 0.0315
C0 = 16 * (1 - 0.09) / (math.pi * E)
def case(pc, qf, kiss):
    a = 0.5 * math.sqrt(R * (1 + C0 * pc / (HIN - HOUT)) * (HIN - HOUT))
    r = solve(S, p_ref=pc, q_strip=qf * pc / (HIN - HOUT), h_ref=HOUT, a_bite=a, kiss=kiss,
              mode=('centre_gauge', HOUT), max_iter=80)
    return r, a
print('JIA11: slices', S.m)
for qf in (0.5, 1.0, 2.0):
    x0, x1 = 3.0e6, 3.5e6
    f0 = case(x0, qf, False)[0]['strip_force'] - 620.25e3
    f1 = case(x1, qf, False)[0]['strip_force'] - 620.25e3
    for _ in range(20):
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        x0, f0 = x1, f1
        x1, f1 = x2, case(x2, qf, False)[0]['strip_force'] - 620.25e3
        if abs(f1) < 1e-3: break
    pc = x1
    for kiss in (False, True):
        r, a = case(pc, qf, kiss)
        print('  Q factor %.1f %-4s rolling %.1f kN WR-BUR %.1f kN kiss %.1f kN length %.1f mm crown(10 mm in) %.2f um %s (p_c %.3f kN/mm, a %.3f mm)' % (
            qf, 'kiss' if kiss else 'open', r['strip_force'] / 1e3, r['screw_load'] / 1e3, r['kiss_force'] / 1e3,
            1e3 * r['kiss_length_each_side'], (r['h_centre'] - gauge_at(r, 0.08 - 0.010)) * 1e6, r['status'], pc / 1e6, a * 1e3))
print('  source: open 620.25 / 620.25 / 0 / 0 / 45.56; kiss 595.99 / 661.29 / 65.30 / 36.0 / 36.54   (%.0f s)' % (time.time() - t0))
TF = 9806.65
M = Stack(0.27, 0.635, 1.683, 1.683, 2.184, 2.123, 1.1, 0.01)
P = 300 * TF; pb = P / 1.1
law = dict(p_ref=pb, q_strip=pb / 15e-6, h_ref=15e-6, a_bite=2e-3)
def cr(r):
    return r['h_centre'] - gauge_at(r, 0.55 - 0.025)
lo, hi = 0.0, 400e-6
flo = cr(solve(M, **law, wr_camber=parabola(lo, 1.683 / 2), mode=('screw_load', P)))
fhi = cr(solve(M, **law, wr_camber=parabola(hi, 1.683 / 2), mode=('screw_load', P)))
assert flo > 0 > fhi
for _ in range(30):
    mid = 0.5 * (lo + hi)
    fm = cr(solve(M, **law, wr_camber=parabola(mid, 1.683 / 2), mode=('screw_load', P)))
    lo, hi = (mid, hi) if fm > 0 else (lo, mid)
cam = 0.5 * (lo + hi)
print('MAS83: camber for a flat strip at J = 0 (crown at 25 mm from the edge): %.1f um on radius' % (cam * 1e6))
for jt in (-40, -20, 0, 20):
    r = solve(M, **law, wr_camber=parabola(cam, 1.683 / 2), bend=jt * TF / 2, mode=('screw_load', P))
    print('  J %4d tf: kiss %.0f kN = %.1f %% of the load, length %.0f mm/side, h_c %.2f um, centre minus edge(25 mm) %.3f um %s' % (
        jt, r['kiss_force'] / 1e3, 100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side'], r['h_centre'] * 1e6, cr(r) * 1e6, r['status']))
print('  source: kiss about 22 %% of the whole at -40 tf (%.0f s)' % (time.time() - t0))
