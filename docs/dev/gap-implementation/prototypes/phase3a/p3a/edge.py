"""SPEC23 pkg 8: edge tension indicator from the stack: I-units and the exit tension deviation
(-E*eps, pointwise form) at 5 mm from the strip edge (linear between slice centres), and the line
load at the last strip slice over the centre value; edge slices 10 / 5 / 2.5 mm (body 20 mm,
overhang 10 mm). Battery-foil case pass, healthy thermal camber, flat ground rolls, centre gauge."""
import time
from demo_common import *
for name, kfb in (('pointwise', KP), ('kernel', KK)):
    for es in (0.01, 0.005, 0.0025):
        S = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, 0.02, edge_zone=0.06, edge_slice_width=es, overhang_slice_width=0.01)
        t = time.time()
        r = solve(S, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
        xs, iu, w = i_units(r, S)
        i5 = interp(xs, iu, B / 2 - 0.005)
        sidx = [i for i in range(S.m) if S.strip[i]]
        peak = r['s'][sidx[-1]] / r['s'][sidx[0]]
        print('%-9s edge slice %.4f m (%d slices): I at 5 mm from the edge %.1f I-units = %+.3f MPa; last-slice line load / centre %.3f; %s %.2f s' % (
            name, es, S.m, i5, -70e9 * 1e-5 * i5 / 1e6, peak, r['status'], time.time() - t))
