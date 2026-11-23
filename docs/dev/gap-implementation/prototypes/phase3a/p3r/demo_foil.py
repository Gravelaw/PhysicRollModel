"""Foil demo geometry (repository battery-foil demo pass 50 -> 30 um, 1.2 m wide, WR 270 mm,
BUR 750 mm, barrel 1.5 m; bearing and bending centres ASSUMED 2.2 m and 2.0 m).
Strip: linear law about the demo bite (p 958.6 kN/m at 30 um, Q 7.389e10 Pa, a 1.19 mm).
All numbers [computed]; inputs partly assumed, see report 1.2."""
import sys, time
from stack4h import Mill, run, linear_law, crown, gauss

P_BAR, H0, Q, A = 958.6e3, 30e-6, 7.389e10, 1.19e-3
KFB_POINT, KFB_KERNEL = 1.472e13, 1.500e12
B = 1.2
mill = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=75)
law = linear_law(P_BAR, H0, Q)
ns = sum(1 for x in mill.x if x < B / 2)

def prof(r):
    h = r['h']
    return h[0] * 1e6, (h[0] - h[ns - 3]) * 1e6      # centre gauge, crown to 25 mm from edge

def find_crown(kfb, kiss):
    """WR radius camber that gives equal gauge at the centre and 25 mm from the edge, J = 0."""
    lo, hi = 0.0, 200e-6
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        r = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb,
                wr_camber=crown(mill, mid), kiss=kiss)
        if prof(r)[1] > 0:      # centre thicker: more camber needed
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

t0 = time.time()
print('--- A. flat rolls, load = strip force of the demo (1150 kN), no feedback')
for kiss in (False, True):
    r = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kiss=kiss)
    print(' kiss model', kiss, 'conv', r['converged'], 'centre h %.2f um, crown %.2f um' % prof(r),
          'kiss %.1f kN (%.1f %% of screw load), length %.0f mm/side'
          % (r['kiss_force'] / 1e3, 100 * r['kiss_force'] / r['screw_load'],
             1e3 * r['kiss_length_each_side']))
    if not kiss:
        gap_out = [r['h'][i] * 1e6 for i in range(ns, mill.m)]
        print('   open-gap model: roll surface gap outside the strip, um:',
              ' '.join('%.1f' % g for g in gap_out[:8]), '(negative = rolls would overlap)')

cam = find_crown(0.0, True)
print('--- B. WR camber for a flat strip at J = 0 (no feedback, kiss on): %.1f um on radius' % (cam * 1e6))
cw = crown(mill, cam)
rows = []
for kfb, name in ((0.0, 'no feedback'), (KFB_KERNEL, 'kernel feedback'), (KFB_POINT, 'pointwise feedback')):
    for kiss in (False, True):
        for j in (-200e3, -100e3, 0.0, 100e3, 200e3):
            r = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb, wr_camber=cw,
                    bend=j, kiss=kiss)
            hc, cr = prof(r)
            tens = kfb * (r['h'][ns - 3] - r['h'][0]) * 6.309e-3 ** -1 if kfb else 0.0
            rows.append((name, kiss, j / 1e3, hc, cr, r['kiss_force'] / 1e3,
                         100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side'],
                         r['strip_force'] / 1e3, r['converged']))
print(' feedback            kiss  J kN/chock  h_c um  crown um  kiss kN  kiss %  len mm  strip kN  conv')
for row in rows:
    print(' %-18s %-5s %8.0f %8.2f %9.3f %8.1f %7.1f %7.0f %9.1f  %s' % row)

print('--- C. gauge response to load (camber of B, J = 0, no feedback): dh_centre per +10 % load')
for kiss in (False, True):
    r0 = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, wr_camber=cw, kiss=kiss)
    r1 = run(mill, B, load_total=1.1 * P_BAR * B, law=law, a_bite=A, wr_camber=cw, kiss=kiss)
    dh = (r1['h'][0] - r0['h'][0]) * 1e6
    dfs = (r1['strip_force'] - r0['strip_force']) / (0.1 * P_BAR * B)
    print(' kiss', kiss, 'dh_c %.3f um; share of the extra load that reaches the strip %.3f' % (dh, dfs))
print('elapsed %.0f s' % (time.time() - t0))
