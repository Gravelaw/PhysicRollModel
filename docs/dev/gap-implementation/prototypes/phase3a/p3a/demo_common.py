"""Shared set-up of the SPEC23 engine prototypes (battery-foil demo; SW env = slice width)."""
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

def basis(centres, weights, order):
    lo, hi = min(centres), max(centres)
    t = [2 * (c - lo) / (hi - lo) - 1 for c in centres]
    out = []
    for k in range(order + 1):
        v = [ti ** k for ti in t]
        for b in out:
            c = sum(wi * vi * bi for wi, vi, bi in zip(weights, v, b))
            v = [vi - c * bi for vi, bi in zip(v, b)]
        nrm = math.sqrt(sum(wi * vi * vi for wi, vi in zip(weights, v)))
        out.append([vi / nrm for vi in v])
    return out
cent = [(a + b) / 2 for a, b in zones]
wts = [max(0.0, min(b, B / 2) - max(a, -B / 2)) / 0.052 for a, b in zones]
bas = basis(cent, wts, 2)
def c2(vals):
    return sum(w * v * b for w, v, b in zip(wts, vals, bas[2]))
def gap_min_open(kfb, camber_amp=0.0, bend=0.0, width=B, mode=None):
    s2 = st if width == B else Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, width, SW)
    cam = (lambda x: thermal(x) + camber_amp * (1 - (x / 0.75) ** 2))
    r = solve(s2, **law, k_fb=kfb, wr_camber=cam, bend=bend, kiss=False,
              mode=mode or ('centre_gauge', H))
    return min(r['h'][i] for i in range(s2.m) if not s2.strip[i]), r
def bisect(f, lo, hi, tol):
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return None, flo, fhi
    for _ in range(60):
        mid = 0.5 * (lo + hi); fm = f(mid)
        if (fm > 0) == (fhi > 0):
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi), flo, fhi
