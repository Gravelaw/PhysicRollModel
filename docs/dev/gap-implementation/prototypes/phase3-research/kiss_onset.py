"""Kiss onset against exit gauge for the foil demo mill (WR 270, BUR 750, barrel 1.5 m, strip
1.2 m), line load held at 0.9586 kN/mm, no bending. The strip law is the demo's linear law moved
to each gauge (same p and Q): only the geometry of the gap changes. Also: derived small numbers
used in the report. [computed]"""
import math
from stack4h import Mill, run, linear_law, crown

P_BAR, Q, A, B = 958.6e3, 7.389e10, 1.19e-3, 1.2
mill = Mill(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, m=75)
print('exit gauge um | flat rolls: kiss kN, %, length mm | camber 20 um: ... | camber 37.6 um: ...')
for h0 in (15e-6, 30e-6, 50e-6, 70e-6, 90e-6, 110e-6, 150e-6):
    out = []
    for cam in (0.0, 20e-6, 37.6e-6):
        r = run(mill, B, load_total=P_BAR * B, law=linear_law(P_BAR, h0, Q), a_bite=A,
                wr_camber=crown(mill, cam))
        out.append('%6.0f %5.1f %4.0f' % (r['kiss_force'] / 1e3, 100 * r['kiss_force'] / r['screw_load'],
                                         1e3 * r['kiss_length_each_side']))
    print('%6.0f | %s' % (h0 * 1e6, ' | '.join(out)))
for width in (1.0, 1.3, 1.4):
    r = run(mill, width, load_total=P_BAR * width, law=linear_law(P_BAR, 30e-6, Q), a_bite=A)
    print('flat rolls, 30 um, strip width %.1f m: kiss %.1f %% of load, length %.0f mm/side' % (
        width, 100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side']))
# derived numbers
c = 2 * (1 - 0.09) / (math.pi * 210e9)
print('2D flattening per roll c*p*ln(D/a): demo %.1f um; 2.2 kN/mm, a 2 mm: %.1f um' % (
    1e6 * c * P_BAR * math.log(0.27 / A), 1e6 * c * 2.2e6 * math.log(0.27 / 2e-3)))
for h, name in ((3400, 'sprayed, h 3400'), (500, 'h 500'), (50, 'unsprayed, h 50')):
    bi = h * 0.135 / 40
    print('roll end fin length sqrt(kR/2h) %s W/m2K: %.0f mm (Biot %.1f; valid only for Biot << 1)' % (
        name, 1e3 * math.sqrt(40 * 0.135 / (2 * h)), bi))
print('large-Biot axial decay length R/2.405 = %.0f mm' % (135 / 2.405))
for n, w, hh in ((4355, 1.2, 50e-6), (1125, 1.2, 50e-6), (2485, 1.2, 30e-6), (9807, 1.3, 150e-6), (7355, 1.3, 12e-6)):
    print('tension %5.0f N on %.1f m x %.0f um = %.0f MPa' % (n, w, hh * 1e6, n / (w * hh) / 1e6))
print('matsumoto lateral-flow filter 1/(1+beta*E*r*(ld*kappa)^2/kf), beta 0.05, E 70 GPa, kf 175 MPa, r 0.4, ld 2.38 mm:')
for lam in (0.02, 0.05, 0.1, 0.3):
    print('   lam %.2f m: %.3f' % (lam, 1 / (1 + 0.05 * 70e9 * 0.4 / 175e6 * (2.38e-3 * 2 * math.pi / lam) ** 2)))
