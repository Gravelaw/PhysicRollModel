"""SPEC23 pkg 7 checks: the full-length stack against the symmetric half model (lesson 9), then a
tilt (screw position difference), an off-centre strip and an entry wedge on the demo mill
(pointwise feedback, healthy thermal camber, flat ground rolls). Slices 20 mm unless stated."""
import math, time, os
from demo_common import *
from stack_full import FullStack, solve_full
for sw in (0.02,):
    hs = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, sw)
    t = time.time(); rh = solve(hs, **law, k_fb=KP, wr_camber=thermal, mode=('screw_load', 1206.6e3)); th_ = time.time() - t
    fs = FullStack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, sw)
    t = time.time()
    rf = solve_full(fs, **law, k_fb=KP, wr_camber=lambda x: thermal(abs(x)), bearing=(('load', 1206.6e3 / 2), ('load', 1206.6e3 / 2)))
    tf = time.time() - t
    hf = [rf['h'][i] for i in range(fs.n) if fs.x[i] > 0]
    print('slice %.0f mm: half %d slices %.2f s; full %d slices %.2f s %s it %d' % (sw * 1e3, hs.m, th_, fs.n, tf, rf['status'], rf['iterations']))
    print('  max |h_full - h_half| %.3e m (h range %.3e); kiss full %.4f kN vs half %.4f kN; theta_w %.2e' % (
        max(abs(a - b) for a, b in zip(hf, rh['h'])), max(rh['h']) - min(rh['h']), (rf['kiss_left'] + rf['kiss_right']) / 1e3, rh['kiss_force'] / 1e3, rf['theta_w']))
    # tilt: from the symmetric state, screw positions held, one side raised by 10 um
    k_side = 6e9 / 2
    sL, sR = (bp - (rf['R_L'] if i == 0 else rf['R_R']) / k_side for i, bp in enumerate(rf['bearing_pos']))
    for dS in (0.0, 10e-6):
        rt_ = solve_full(fs, **law, k_fb=KP, wr_camber=lambda x: thermal(abs(x)),
                         bearing=(('position', sL - dS / 2), ('position', sR + dS / 2)), k_side=k_side)
        xs = [fs.x[i] for i in range(fs.n) if fs.strip[i]]
        hs_ = [rt_['h'][i] for i in range(fs.n) if fs.strip[i]]
        ws = [fs.dx[i] for i in range(fs.n) if fs.strip[i]]
        hb = wmean(hs_, ws)
        iu = [-1e5 * (v - hb) / hb for v in hs_]
        slope = sum(w * xx * v for xx, v, w in zip(xs, iu, ws)) / sum(w * xx * xx for xx, w in zip(xs, ws))
        print('  tilt dS %4.0f um: %s it %d | R_L %.1f R_R %.1f kN | kiss L %.2f R %.2f kN | I slope %.2f I-units/m | edge I L %.1f R %.1f' % (
            dS * 1e6, rt_['status'], rt_['iterations'], rt_['R_L'] / 1e3, rt_['R_R'] / 1e3, rt_['kiss_left'] / 1e3, rt_['kiss_right'] / 1e3, slope, iu[0], iu[-1]))
    for e in (0.0, 0.02, 0.05):
        fs2 = FullStack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, sw, strip_centre=e)
        ro = solve_full(fs2, **law, k_fb=KP, wr_camber=lambda x: thermal(abs(x)), bearing=(('load', 1206.6e3 / 2), ('load', 1206.6e3 / 2)))
        print('  strip off centre %.0f mm (equal bearing loads): %s | kiss L %.2f R %.2f kN | theta_w %.3e | tilt of the gap: h at the two edges %.4f %.4f um' % (
            e * 1e3, ro['status'], ro['kiss_left'] / 1e3, ro['kiss_right'] / 1e3, ro['theta_w'],
            [ro['h'][i] for i in range(fs2.n) if fs2.strip[i]][0] * 1e6, [ro['h'][i] for i in range(fs2.n) if fs2.strip[i]][-1] * 1e6))
