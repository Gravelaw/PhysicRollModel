"""SPEC23 pkg 3 prototype: the engine section on the battery-foil demo (committed artifact):
case-pass bite (linear law), healthy thermal camber from width.thermal_steady, flat ground rolls,
bearing centres 2.2 m and bender centres 2.0 m ASSUMED, bender reacted by the housing; base state at
the case exit gauge (centre); three feedback levels; kiss stiffness; bending influence per
shapemeter zone; bending for a flat low-order profile; kiss onset in camber, bending and width."""
import json, math, sys, time
from stack import Stack, solve, crown, gauge_at, i_units, wmean, interp
import os
SW = float(os.environ.get('SW', '0.01'))
art = json.load(open('/home/user/PhysicRollModel/artifacts/band_diagnosis/battery-foil-demo.result.json', encoding='utf-8'))
bite = art['bite']; p = art['inputs']['pass']; B = p['width_m']
F, Kq = bite['separating_force_n'], bite['strip_modulus_n_m']
P_REF, QS, H, A = F / B, Kq / B, p['exit_thickness_m'], bite['contact_length_m'] / 2
NX = -bite['dforce_dexit_tension_m2'] / B
KP = NX * 70e9 * 1.0 / H
kern = art['width']['shape']['width_coupling']
KK = kern['closures'][0]['feedback_stiffness_per_width_pa']
print('p_ref %.4e N/m  Q %.4e Pa  a %.4e m  K_pointwise %.4e  K_kernel %.4e  ratio %.4f' % (P_REF, QS, A, KP, KK, KK / KP))
th = art['width']['thermal_steady']; z = th['z_m']; g = th['healthy_radius_growth_m']; c0 = th['strip_centre_m']
def thermal(x):     # symmetric part of the healthy growth about the strip centre
    return 0.5 * (interp(z, g, c0 + x) + interp(z, g, c0 - x))
st = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, SW)
law = dict(p_ref=P_REF, q_strip=QS, h_ref=H, a_bite=A)
zones = [(-0.624 + 0.052 * k, -0.624 + 0.052 * (k + 1)) for k in range(24)]
def zone_means(xs, iu, w):
    out = []
    for a, b in zones:          # mirror: zone on |x|; overlap-weighted mean
        tot = acc = 0.0
        for xi, v, wi in zip(xs, iu, w):
            for lo, hi in ((xi - wi / 2, xi + wi / 2), (-xi - wi / 2, -xi + wi / 2)):
                ov = max(0.0, min(b, hi, B / 2) - max(a, lo, -B / 2))
                tot += ov; acc += ov * v
        out.append(acc / tot if tot > 0 else None)
    return out
t0 = time.time()
levels = (('none', 0.0), ('kernel', KK), ('pointwise', KP))
res = {}
for name, kfb in levels:
    t = time.time()
    r = solve(st, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
    xs, iu, w = i_units(r, st)
    res[name] = r
    print('%-9s base: %s it %d res %.1e | P %.1f kN strip %.1f kiss %.1f kN (%.2f %%) len %.0f mm | crown25 %.4f um edge drop %.4f um | I edge %.1f | %.2f s' % (
        name, r['status'], r['iterations'], r['residual'], r['screw_load'] / 1e3, r['strip_force'] / 1e3,
        r['kiss_force'] / 1e3, 100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side'],
        crown(r, B) * 1e6, (gauge_at(r, B / 2 - 0.115) - gauge_at(r, B / 2 - 0.015)) * 1e6, iu[-1], time.time() - t))
    # kiss stiffness: screw load +-1 %, warm start from the base state
    start = {k: r[k] for k in ('q', 's', 'wb', 'ks')}
    up = solve(st, **law, k_fb=kfb, wr_camber=thermal, mode=('screw_load', 1.01 * r['screw_load']), start=start)
    dn = solve(st, **law, k_fb=kfb, wr_camber=thermal, mode=('screw_load', 0.99 * r['screw_load']), start=start)
    kc = -(up['kiss_force'] - dn['kiss_force']) / (up['h_centre'] - dn['h_centre'])
    km = -(up['kiss_force'] - dn['kiss_force']) / (up['h_mean'] - dn['h_mean'])
    print('          kiss stiffness %.4e N/m (mean gauge), %.4e (centre); share of a load step to the strip %.4f; it %d/%d' % (
        km, kc, (up['strip_force'] - dn['strip_force']) / (up['screw_load'] - dn['screw_load']), up['iterations'], dn['iterations']))
    # bending influence at held screw load, +-10 kN/chock
    vec = []
    for dj in (10e3, -10e3):
        rb = solve(st, **law, k_fb=kfb, wr_camber=thermal, bend=dj, mode=('screw_load', r['screw_load']), start=start)
        vec.append(zone_means(*i_units(rb, st)))
    base_z = zone_means(xs, iu, w)
    infl = [(a - b) / 20.0 for a, b in zip(vec[0], vec[1])]      # I-units per kN/chock
    print('          bending influence, I-units per kN/chock, zones 12..23 (centre to edge):', ' '.join('%.3f' % v for v in infl[12:]))
    print('          base zone readings 12..23:', ' '.join('%.1f' % v for v in base_z[12:]))
print('total %.1f s' % (time.time() - t0))
