"""SPEC23 pkg 3 pins on the default numerics (graded slices: body 0.02 m, last 0.06 m of the strip
and the overhang 0.01 m), battery-foil demo, flat ground rolls + healthy thermal camber, bearing
2.2 m / bender 2.0 m ASSUMED, bender reacted by the housing, base at the case exit gauge, held
quantity for actuator moves: screw load. LAYOUT env: 'default' or 'quick' (0.04/0.02/0.02)."""
import os, time
from demo_common import *
from engine_demo3 import illinois
lay = os.environ.get('LAYOUT', 'default')
body, fine = (0.02, 0.01) if lay == 'default' else (0.04, 0.02)
S = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, body, edge_zone=0.06, edge_slice_width=fine, overhang_slice_width=fine)
print('layout', lay, 'slices', S.m)
T0 = time.time()
for name, kfb in (('pointwise', KP), ('kernel', KK)):
    t = time.time()
    r = solve(S, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
    start = {k: r[k] for k in ('q', 's', 'wb', 'ks')}
    up = solve(S, **law, k_fb=kfb, wr_camber=thermal, mode=('screw_load', 1.01 * r['screw_load']), start=start)
    km = -(up['kiss_force'] - r['kiss_force']) / (up['h_mean'] - r['h_mean'])
    kc = -(up['kiss_force'] - r['kiss_force']) / (up['h_centre'] - r['h_centre'])
    share = (up['strip_force'] - r['strip_force']) / (up['screw_load'] - r['screw_load'])
    rb = solve(S, **law, k_fb=kfb, wr_camber=thermal, bend=10e3, mode=('screw_load', r['screw_load']), start=start)
    zb, zp = zone_means(*i_units(r, S)), zone_means(*i_units(rb, S))
    infl = [(a - b) / 10.0 for a, b in zip(zp, zb)]
    def f(j):
        rr = solve(S, **law, k_fb=kfb, wr_camber=thermal, bend=j, mode=('screw_load', r['screw_load']), start=start)
        return c2(zone_means(*i_units(rr, S)))
    stt, j, fx, it = illinois(f, -250e3, 400e3, 10.0, 0.01)
    print('%-9s %s | P %.1f kN strip %.1f kiss %.2f kN (%.2f %%) len %.0f mm | crown25 %.4f um edge drop %.4f um | zone 23 %.1f I | %.1f s' % (
        name, r['status'], r['screw_load'] / 1e3, r['strip_force'] / 1e3, r['kiss_force'] / 1e3, 100 * r['kiss_force'] / r['screw_load'],
        1e3 * r['kiss_length_each_side'], crown(r, B) * 1e6, (gauge_at(r, B / 2 - .115) - gauge_at(r, B / 2 - .015)) * 1e6, zb[-1], time.time() - t))
    print('          K_kiss %.4e N/m (mean) %.4e (centre); load-step share to strip %.4f; bending infl. zone 12 %.4f zone 23 %.4f I/(kN/chock); bending for c2 = 0: %s %.2f kN/chock (c2 %.3f) | %.1f s' % (
        km, kc, share, infl[12], infl[23], stt, j / 1e3, fx, time.time() - t))
print('total %.1f s' % (time.time() - T0))
