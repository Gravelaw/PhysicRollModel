"""Foil demo geometry: (1) gauge response to the screw load with an active kiss (flat rolls),
(2) effect of bending at constant strip-side load, (3) edge drop: gauge and line load in the last
60 mm of the strip. [computed]; inputs as demo_foil.py."""
from stack4h import Mill, run, linear_law, crown

P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
law = linear_law(P_BAR, H0, Q)
mill = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=75)
flat = [0.0] * mill.m
print('(1) flat rolls, kiss active: screw load steps')
prev = None
for f in (0.9, 1.0, 1.1, 1.2):
    r = run(mill, B, load_total=f * P_BAR * B, law=law, a_bite=A, wr_camber=flat)
    row = (f * P_BAR * B / 1e3, r['strip_force'] / 1e3, r['kiss_force'] / 1e3, r['h'][0] * 1e6)
    msg = ''
    if prev:
        dl, ds, dk, dh = (a - b for a, b in zip(row, prev))
        msg = ' | d strip/d load %.2f, d kiss/d load %.2f, dh_c/dLoad %.4f um/kN, kiss stiffness dFk/d(-h_c) %.2e N/m' % (
            ds / dl, dk / dl, dh / dl, -dk * 1e3 / (dh * 1e-6))
    print('  load %.0f kN strip %.0f kiss %.0f h_c %.2f um%s' % (row + (msg,)))
    prev = row
print('    open-gap reference: dh_c/dLoad = -1/(Q*B) = %.4f um/kN' % (-1e6 * 1e3 / (Q * B)))
print('(2) camber 37.6 um, strip-side load held (screw load = 1150 kN + 2J): J, kiss kN, h_c, crown um, I-units crown')
cam = crown(mill, 37.6e-6)
ns = sum(1 for x in mill.x if x < B / 2)
for kfb in (0.0, 1.5e12, 1.472e13):
    for j in (-100e3, -50e3, 0.0, 50e3, 100e3):
        r = run(mill, B, load_total=P_BAR * B + 2 * j, law=law, a_bite=A, kfb=kfb, wr_camber=cam, bend=j)
        cr = r['h'][0] - r['h'][ns - 3]
        print('  kfb %.2e J %5.0f kN: kiss %6.1f kN, h_c %.2f um, crown %.4f um = %.0f I-units' % (
            kfb, j / 1e3, r['kiss_force'] / 1e3, r['h'][0] * 1e6, cr * 1e6, 1e5 * cr / r['h'][0]))
print('(3) edge drop, camber 37.6 um, J = 0, fine grid (5 mm): distance from edge mm, h - h_c um, p/p_c')
mill2 = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=150)
cam2 = crown(mill2, 37.6e-6)
ns2 = sum(1 for x in mill2.x if x < B / 2)
for kfb in (0.0, 1.5e12, 1.472e13):
    r = run(mill2, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb, wr_camber=cam2, rel=1.0, iters=8)
    out = ['%.1f: %+.3f, %.3f' % ((B / 2 - mill2.x[i]) * 1e3, (r['h'][i] - r['h'][0]) * 1e6, r['s'][i] / r['s'][0])
           for i in range(ns2 - 1, ns2 - 13, -2)]
    print('  kfb %.2e | ' % kfb + ' | '.join(out))
