"""Transfer of a local roll radius bump (Gaussian, FWHM 50 mm, on both rolls) to the strip gauge,
foil demo geometry: half-space flattening only (straight roll axes) against the full stack,
open gap against kiss, three levels of the tension feedback. T = -dh(x0) / (2 dR). [computed]"""
import math, time
from stack4h import Mill, run, linear_law, crown, gauss

P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
FB = (('none', 0.0), ('kernel', 1.500e12), ('pointwise', 1.472e13))
mill = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=150)
law = linear_law(P_BAR, H0, Q)
PEAK = 0.2e-6
t0 = time.time()

def transfer(x0, kfb, base_camber, **kw):
    r0 = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb, wr_camber=base_camber,
             rel=1.0, iters=25, **kw)
    bump = gauss(mill, x0, 0.05, PEAK)
    cam = [a + b for a, b in zip(base_camber, bump)]
    r1 = run(mill, B, load_total=P_BAR * B, law=law, a_bite=A, kfb=kfb, wr_camber=cam,
             rel=1.0, iters=25, **kw)
    i0 = min(range(mill.m), key=lambda i: abs(mill.x[i] - x0))
    return -(r1['h'][i0] - r0['h'][i0]) / (2 * PEAK), r0, r1

c = 2 * (1 - 0.09) / (math.pi * 210e9)
print('repository closed form at lam = 0.10 m (cosine, not Gaussian):')
for name, kfb in FB:
    cl = c * (math.log(0.1 / (math.pi * A)) + 0.42278)
    print('  %-10s T = %.4f' % (name, 1 / (1 + 2 * cl * (Q + kfb))))
flat = [0.0] * mill.m
cam = crown(mill, 37.6e-6)
print('case                                   feedback    x0=0.30 m   x0=0.55 m (strip edge 0.60)')
for label, base, kw in (
        ('half-space only, straight axes, open', cam, dict(rigid_beams=True, kiss=False)),
        ('full stack, open gap (camber 37.6 um)', cam, dict(kiss=False)),
        ('full stack, kiss model on, same camber', cam, dict(kiss=True)),
        ('full stack, flat rolls, kiss active   ', flat, dict(kiss=True))):
    for name, kfb in FB:
        out = []
        for x0 in (0.30, 0.55):
            t, r0, r1 = transfer(x0, kfb, base, **kw)
            out.append('%.4f%s' % (t, '' if (r0['converged'] and r1['converged']) else '*'))
        print('%-38s %-10s  %-10s  %-10s kiss %.0f kN' % (label, name, out[0], out[1], r0['kiss_force'] / 1e3))
print('elapsed %.0f s' % (time.time() - t0))
