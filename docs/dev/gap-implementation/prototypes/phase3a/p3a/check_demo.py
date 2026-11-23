"""SPEC23 pkg 2 pins: demo mill (battery-foil case pass, bearing 2.2 m and bender 2.0 m ASSUMED),
linear strip law of the committed bite; reproduces the research tables with the new solver."""
import time
from stack import Stack, solve, parabola, crown
P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
KP, KK = 1.472e13, 1.500e12
def mk(sw=0.01, width=B):
    return Stack(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, width, sw)
st = mk()
print('slices', st.m, 'strip slices', st.ns)
t = time.time()
r = solve(st, p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A, mode=('screw_load', P_BAR * B))
print('A flat, screw load 1150.3 kN, no fb: %s it %d res %.1e  h_c %.3f um kiss %.1f kN %.2f %% len %.0f mm  (%.2f s)' % (
    r['status'], r['iterations'], r['residual'], r['h_centre'] * 1e6, r['kiss_force'] / 1e3,
    100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side'], time.time() - t))
r0 = solve(st, p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A, mode=('screw_load', P_BAR * B), kiss=False)
print('  same, no kiss model: h_c %.3f, crown(25 mm) %.3f um, status %s' % (r0['h_centre']*1e6, crown(r0, B)*1e6, r0['status']))
print('kiss onset table (line load held at p_bar: screw load = p_bar*B, no bending):')
for h in (15e-6, 30e-6, 50e-6, 70e-6, 90e-6, 110e-6):
    out = []
    for cam in (0.0, 20e-6, 37.6e-6):
        rr = solve(st, p_ref=P_BAR, q_strip=Q, h_ref=h, a_bite=A, wr_camber=parabola(cam, 0.75),
                   mode=('screw_load', P_BAR * B))
        out.append('%6.1f kN %5.2f %% %4.0f mm %s' % (rr['kiss_force'] / 1e3, 100 * rr['kiss_force'] / rr['screw_load'],
                                              1e3 * rr['kiss_length_each_side'], rr['status'][:4]))
    print('  %3.0f um | %s' % (h * 1e6, ' | '.join(out)))
for w in (1.0, 1.3, 1.4):
    s2 = mk(width=w)
    rr = solve(s2, p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A, mode=('screw_load', P_BAR * w))
    print('  width %.1f: kiss %.2f %% len %.0f mm %s' % (w, 100 * rr['kiss_force'] / rr['screw_load'], 1e3 * rr['kiss_length_each_side'], rr['status']))
print('load steps, flat rolls, no feedback, no bending (screw load mode):')
prev = None
for f in (0.9, 1.0, 1.1, 1.2):
    rr = solve(st, p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A, mode=('screw_load', f * P_BAR * B))
    row = (rr['screw_load'], rr['strip_force'], rr['kiss_force'], rr['h_centre'], rr['h_mean'])
    if prev:
        d = [a - b for a, b in zip(row, prev)]
        print('  P %.0f kN: dstrip/dP %.3f dkiss/dP %.3f  K_kiss(centre) %.3e  K_kiss(mean) %.3e N/m' % (
            row[0] / 1e3, d[1] / d[0], d[2] / d[0], -d[2] / d[3], -d[2] / d[4]))
    prev = row
print('bending, camber 37.6 um, screw load = 1150.3 kN + 2J (bender reacted by the housing):')
for kfb, nm in ((0.0, 'none'), (KK, 'kernel'), (KP, 'pointwise')):
    for j in (-100e3, 0.0, 100e3):
        rr = solve(st, p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A, k_fb=kfb, bend=j,
                   wr_camber=parabola(37.6e-6, 0.75), mode=('screw_load', P_BAR * B + 2 * j))
        cr = crown(rr, B)
        print('  %-9s J %5.0f kN: crown(25 mm) %+.4f um = %+.0f I-units  kiss %.1f kN  h_c %.2f  %s it %d res %.1e' % (
            nm, j / 1e3, cr * 1e6, 1e5 * cr / rr['h_centre'], rr['kiss_force'] / 1e3, rr['h_centre'] * 1e6,
            rr['status'], rr['iterations'], rr['residual']))
