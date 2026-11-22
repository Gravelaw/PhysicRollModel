"""SPEC23 pkg 3 (graded slices 20/10/10): kiss onset by the Illinois method on a verified bracket, counting full solves.
g(.) = smallest open-gap value outside the strip with the kiss contact switched off (negative =
the rolls would overlap). Onset ground camber (parabolic radius camber over the work barrel, on
top of the healthy thermal camber), onset bending (flat ground rolls; held: centre gauge) and
onset strip width (flat ground rolls), pointwise and kernel levels."""
import time
from demo_common import *
def illinois(f, lo, hi, xtol, ftol, max_it=40):
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return 'NO_SIGN_CHANGE', None, (flo, fhi), 0
    side = 0
    for it in range(1, max_it + 1):
        x = (lo * fhi - hi * flo) / (fhi - flo); fx = f(x)
        if abs(fx) <= ftol or hi - lo <= xtol:
            return 'FOUND', x, fx, it
        if (fx > 0) == (fhi > 0):
            hi, fhi = x, fx
            if side == -1: flo /= 2
            side = -1
        else:
            lo, flo = x, fx
            if side == +1: fhi /= 2
            side = +1
    return 'NOT_CONVERGED', x, fx, it
t0 = time.time()
for name, kfb in (('pointwise', KP), ('kernel', KK)):
    n = [0]
    def g(c=0.0, j=0.0, wd=B):
        n[0] += 1
        s2 = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, wd, 0.02, edge_zone=0.06, edge_slice_width=0.01, overhang_slice_width=0.01)
        r = solve(s2, **law, k_fb=kfb, wr_camber=lambda x: thermal(x) + c * (1 - (x / 0.75) ** 2), bend=j, kiss=False, mode=('centre_gauge', H))
        return min(r['h'][i] for i in range(s2.m) if not s2.strip[i])
    for label, f, lo, hi, xt in (('camber um', lambda c: g(c=c), 0.0, 100e-6, 1e-9),
                                 ('bending kN/chock', lambda j: g(j=j), -250e3, 400e3, 1.0),
                                 ('width m', lambda w: g(wd=w), 1.0, 1.45, 1e-4)):
        n[0] = 0; t = time.time()
        stt, x, fx, it = illinois(f, lo, hi, xt, 1e-10)
        sc = {'camber um': 1e6, 'bending kN/chock': 1e-3, 'width m': 1.0}[label]
        print('%-9s onset %-16s %s %.4f  (g %.2e m, %d solves, %.1f s)' % (name, label, stt, x * sc, fx, n[0], time.time() - t))
print('total %.1f s' % (time.time() - t0))
