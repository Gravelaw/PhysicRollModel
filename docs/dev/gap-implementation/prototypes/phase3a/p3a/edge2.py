"""SPEC23 pkg 8: the edge indicator as a MEAN over the last 25 mm of the strip (width-weighted
over slice parts), for I-units, the pointwise tension deviation and the line load over the centre
value, against the edge slice width 10 / 5 / 2.5 mm (body 20, overhang 10). As edge.py."""
from demo_common import *
def band_mean(xs, vals, ws, a, b):
    tot = acc = 0.0
    for x, v, wd in zip(xs, vals, ws):
        ov = max(0.0, min(b, x + wd / 2) - max(a, x - wd / 2))
        tot += ov; acc += ov * v
    return acc / tot
for name, kfb in (('pointwise', KP), ('kernel', KK)):
    for es in (0.01, 0.005, 0.0025):
        S = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, 0.02, edge_zone=0.06, edge_slice_width=es, overhang_slice_width=0.01)
        r = solve(S, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
        xs, iu, w = i_units(r, S)
        sidx = [i for i in range(S.m) if S.strip[i]]
        ie = band_mean(xs, iu, w, B / 2 - 0.025, B / 2)
        le = band_mean(xs, [r['s'][i] for i in sidx], w, B / 2 - 0.025, B / 2) / r['s'][sidx[0]]
        print('%-9s edge slice %.4f m: mean I over the last 25 mm %.1f (= %+.2f MPa); mean line load there / centre %.4f' % (name, es, ie, -0.7 * ie, le))
