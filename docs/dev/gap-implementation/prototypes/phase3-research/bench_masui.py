"""Indicative run of the aluminium foil kiss-rolling case of P3-MAS83 (Fig. 17): WR 270 mm,
BUR 635 mm, barrel 1683 mm, screw centres 2184 mm, bending centres 2123 mm, foil 30 -> 15 um,
1100 mm wide, 300 tf, bending -40 / 0 / +20 tf (taken as the total, half per chock).
NOT GIVEN in the source and ASSUMED here: strip stiffness Q = p/(H - h), bite half-length 2 mm,
tension feedback, and the roll cambers (chosen to give a flat strip at zero bending). [computed]"""
from stack4h import Mill, run, linear_law, crown

TF = 9806.65
mill = Mill(0.27, 0.635, 1.683, 1.683, 2.184, 2.123, m=84)
B, H0, P = 1.1, 15e-6, 300 * TF
p_bar = P / B
law = linear_law(p_bar, H0, p_bar / 15e-6)
ns = sum(1 for x in mill.x if x < B / 2)
def crown_um(r):
    return (r['h'][0] - r['h'][ns - 3]) * 1e6
for kfb in (0.0, 3.7e13):
    lo, hi = 0.0, 400e-6
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        r = run(mill, B, load_total=P, law=law, a_bite=2e-3, kfb=kfb, wr_camber=crown(mill, mid))
        lo, hi = (mid, hi) if crown_um(r) > 0 else (lo, mid)
    cam = crown(mill, 0.5 * (lo + hi))
    print('feedback %.1e Pa: camber for a flat strip %.0f um on radius' % (kfb, 0.5e6 * (lo + hi)))
    for jt in (-40, -20, 0, 20):
        r = run(mill, B, load_total=P, law=law, a_bite=2e-3, kfb=kfb, wr_camber=cam, bend=jt * TF / 2)
        print('  J %4d tf: kiss %.0f kN = %.1f %% of the load, length %.0f mm/side, h_c %.2f um, '
              'centre minus edge %.3f um, conv %s' % (jt, r['kiss_force'] / 1e3,
              100 * r['kiss_force'] / r['screw_load'], 1e3 * r['kiss_length_each_side'],
              r['h'][0] * 1e6, crown_um(r), r['converged']))
    r = run(mill, B, load_total=P, law=law, a_bite=2e-3, kfb=kfb)
    print('  flat rolls, J 0: kiss %.1f %% of the load, centre minus edge %.3f um' % (
        100 * r['kiss_force'] / r['screw_load'], crown_um(r)))
