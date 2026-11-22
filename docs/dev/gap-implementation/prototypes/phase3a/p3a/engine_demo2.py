"""SPEC23 pkg 3 prototype, second part: bending for a flat low-order profile (order-2 coefficient
of the zone readings, weighted Gram-Schmidt on the covered zones), verified by a full solve; the
kiss onset as a camber, a bending and a strip width (open-gap model, smallest gap outside the
strip = 0, bisection on a verified bracket, residual of the refined root). Pointwise and kernel."""
import math, sys, time
from demo_common import *
t0 = time.time()
for name, kfb in (('kernel', KK), ('pointwise', KP)):
    r = solve(st, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
    start = {k: r[k] for k in ('q', 's', 'wb', 'ks')}
    zb = zone_means(*i_units(r, st))
    rp = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=10e3, mode=('screw_load', r['screw_load']), start=start)
    zp = zone_means(*i_units(rp, st))
    slope = (c2(zp) - c2(zb)) / 10e3
    j_lin = -c2(zb) / slope
    rv = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=j_lin, mode=('screw_load', r['screw_load']), start=start)
    zv = zone_means(*i_units(rv, st))
    # refine by secant on the full solves
    j2 = j_lin - c2(zv) * (j_lin - 0) / (c2(zv) - c2(zb))
    rv2 = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=j2, mode=('screw_load', r['screw_load']), start=start)
    print('%-9s c2 base %.2f I | linear J %.1f kN/chock -> c2 %.3f | secant J %.1f -> c2 %.4f, kiss %.1f kN, status %s' % (
        name, c2(zb), j_lin / 1e3, c2(zv), j2 / 1e3, c2(zone_means(*i_units(rv2, st))), rv2['kiss_force'] / 1e3, rv2['status']))
    # kiss onset: camber, bending, width
    f = lambda c: gap_min_open(kfb, camber_amp=c)[0]
    c_on, flo, fhi = bisect(f, 0.0, 100e-6, 1e-8)
    print('          onset ground camber (radius, parabolic over the barrel): %s um  [g(0) %.2f um, g(100 um) %.2f um]' % (
        None if c_on is None else round(c_on * 1e6, 3), flo * 1e6, fhi * 1e6))
    fj = lambda j: gap_min_open(kfb, bend=j)[0]
    j_on, flo, fhi = bisect(fj, -250e3, 400e3, 10.0)
    print('          onset bending at flat ground rolls (held: centre gauge): %s kN/chock [g(-250) %.2f, g(+400) %.2f um]' % (
        None if j_on is None else round(j_on / 1e3, 2), flo * 1e6, fhi * 1e6))
    fw = lambda wd: gap_min_open(kfb, width=wd)[0]
    w_on, flo, fhi = bisect(fw, 1.0, 1.45, 1e-3)
    print('          onset strip width at flat ground rolls: %s m [g(1.0) %.2f, g(1.45) %.2f um]' % (
        None if w_on is None else round(w_on, 4), flo * 1e6, fhi * 1e6))
print('%.1f s' % (time.time() - t0))
