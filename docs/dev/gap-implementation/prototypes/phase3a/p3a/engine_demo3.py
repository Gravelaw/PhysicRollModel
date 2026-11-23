"""SPEC23 pkg 3 prototype, third part: bending for a zero order-2 coefficient of the zone readings
by a verified bracket and the Illinois method on full solves (held: screw load of the base state),
inside the entered bending range -250 / +400 kN per chock [P3-M1 VP, used as demo limits]."""
import math, sys, time
from demo_common import *
def illinois(f, lo, hi, xtol, ftol, max_it=40):
    flo, fhi = f(lo), f(hi)
    if flo == 0: return 'FOUND', lo, 0.0, 0
    if fhi == 0: return 'FOUND', hi, 0.0, 0
    if flo * fhi > 0:
        return ('NOT_IN_RANGE_BELOW' if flo > 0 and fhi > 0 else 'NOT_IN_RANGE_ABOVE'), None, (flo, fhi), 0
    side = 0
    for it in range(1, max_it + 1):
        x = (lo * fhi - hi * flo) / (fhi - flo)
        fx = f(x)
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
for name, kfb in (('kernel', KK), ('pointwise', KP)):
    r = solve(st, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
    start = {k: r[k] for k in ('q', 's', 'wb', 'ks')}
    calls = []
    def f(j):
        rr = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=j, mode=('screw_load', r['screw_load']), start=start)
        calls.append(rr['status'])
        return c2(zone_means(*i_units(rr, st)))
    stt, j, fx, it = illinois(f, -250e3, 400e3, 10.0, 0.01)
    rr = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=j, mode=('screw_load', r['screw_load']), start=start)
    zz = zone_means(*i_units(rr, st))
    print('%-9s %s J %.2f kN/chock (c2 %.4f I-units, %d iterations, %d solves); kiss %.2f kN; h_c %.3f um; zone edge %.1f I; solves %s' % (
        name, stt, j / 1e3, fx, it, len(calls), rr['kiss_force'] / 1e3, rr['h_centre'] * 1e6, zz[-1], set(calls)))
    # same with the bending range -100 / +100: outside
    print('          with a range of -50 / +50 kN/chock:', illinois(f, -50e3, 50e3, 10.0, 0.01)[:3:2])
print('%.1f s' % (time.time() - t0))
