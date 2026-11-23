"""SPEC23 pkg 2/3: accuracy and cost of slice layouts against a 5 mm reference, demo pass at the
pointwise level (healthy thermal camber, flat ground rolls, centre gauge 30 um)."""
import time
from demo_common import *
lay = {'uniform 5 mm (reference)': dict(sw=0.005),
       'uniform 10 mm': dict(sw=0.01),
       'graded 20/5/10 (body 20, last 60 mm of strip 5, overhang 10)': dict(sw=0.02, edge_zone=0.06, edge_slice_width=0.005, overhang_slice_width=0.01),
       'graded 20/10/10': dict(sw=0.02, edge_zone=0.06, edge_slice_width=0.01, overhang_slice_width=0.01),
       'uniform 20 mm': dict(sw=0.02)}
ref = None
for name, kw in lay.items():
    sw = kw.pop('sw')
    s2 = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, sw, **kw)
    t = time.time()
    r = solve(s2, **law, k_fb=KP, wr_camber=thermal, mode=('centre_gauge', H))
    dt = time.time() - t
    xs, iu, w = i_units(r, s2)
    vals = (r['kiss_force'] / 1e3, crown(r, B) * 1e6, (gauge_at(r, B/2 - .115) - gauge_at(r, B/2 - .015)) * 1e6, r['screw_load'] / 1e3)
    if ref is None: ref = vals
    print('%-62s m %3d %5.2f s %s | kiss %.3f kN crown25 %.5f um edgedrop %.5f um P %.2f kN | rel. to ref %s' % (
        name, s2.m, dt, r['status'][:9], *vals, ' '.join('%+.4f' % (v / rv - 1) for v, rv in zip(vals, ref))))
