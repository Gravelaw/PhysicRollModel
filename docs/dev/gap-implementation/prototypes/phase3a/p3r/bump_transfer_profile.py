"""As bump_transfer.py, but separating the uniform gauge shift from the profile part:
T_total = -dh(x0)/(2 dR), T_profile = -(dh(x0) - mean over the strip of dh)/(2 dR).
Only the profile part makes a band. Flat rolls, so that the kiss is active in the kiss runs.
Convergence: 8 Newton steps; the residual settles near 1e-6 of the largest line load
(round-off floor of the dense solve). [computed]"""
import time
from stack4h import Mill, run, linear_law, gauss

P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
FB = (('none', 0.0), ('kernel', 1.500e12), ('pointwise', 1.472e13))
mill = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=150)
law = linear_law(P_BAR, H0, Q)
PEAK = 0.2e-6
flat = [0.0] * mill.m
t0 = time.time()
print('kiss   feedback    x0     T_total   T_profile   kiss kN')
for kiss in (False, True):
    for name, kfb in FB:
        r0 = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb, wr_camber=flat,
                 rel=1.0, iters=8, kiss=kiss)
        for x0 in (0.30, 0.55):
            r1 = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb,
                     wr_camber=gauss(mill, x0, 0.05, PEAK), rel=1.0, iters=8, kiss=kiss)
            ns = r0['ns']
            dh = [a - b for a, b in zip(r1['h'][:ns], r0['h'][:ns])]
            i0 = min(range(ns), key=lambda i: abs(mill.x[i] - x0))
            mean = sum(dh) / ns
            print('%-6s %-10s %.2f  %8.4f  %8.4f  %8.1f' % (kiss, name, x0, -dh[i0] / (2 * PEAK),
                  -(dh[i0] - mean) / (2 * PEAK), r1['kiss_force'] / 1e3))
print('elapsed %.0f s' % (time.time() - t0))
