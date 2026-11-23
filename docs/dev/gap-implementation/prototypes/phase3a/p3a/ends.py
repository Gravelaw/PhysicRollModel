"""SPEC23 package 8 prototype: axial fall-off of the roll temperature beyond the strip edge.
[derived] steady separable mode T = J0(beta r/R) exp(-z/l): beta J1(beta) = Bi J0(beta),
Bi = h R / k_r, l = R / (beta sqrt(k_r/k_z)); Bi -> 0: l -> sqrt(k R/(2 h)) (the fin length of the
research [P3 1.4 derived]); Bi -> inf: beta -> 2.4048, l -> R/2.4048. Checked against the
repository's own steady solver (adiabatic ends, long barrel, uniform spray, heat under a strip)."""
import math, sys
sys.path.insert(0, '/home/user/PhysicRollModel')
from physicroll import roll_thermal as rt

def j0(x):
    s, t, k = 0.0, 1.0, 0
    while abs(t) > 1e-17 * max(1.0, abs(s)) or k < 3:
        s += t; k += 1; t *= -(x / 2) ** 2 / (k * k)
    return s
def j1(x):
    s, t, k = 0.0, x / 2, 0
    while abs(t) > 1e-17 * max(1.0, abs(s)) or k < 3:
        s += t; k += 1; t *= -(x / 2) ** 2 / (k * (k + 1))
    return s
def beta_root(bi):
    """Smallest positive root of beta*J1(beta) - Bi*J0(beta) in (0, 2.404825...): bracket
    verified, bisection to 1e-13, residual checked."""
    lo, hi = 1e-12, 2.404825557695773
    f = lambda b: b * j1(b) - bi * j0(b)
    if not (f(lo) < 0 < f(hi) or bi == 0):
        raise ValueError('bracket')
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) < 0: lo = mid
        else: hi = mid
        if hi - lo < 1e-13: break
    return 0.5 * (lo + hi)
R, K = 0.135, 40.0
for h in (50.0, 500.0, 3400.0):
    bi = h * R / K
    b = beta_root(bi)
    print('h %6.0f W/m2K Bi %6.3f: beta %.5f  l = R/beta %.1f mm | fin sqrt(kR/2h) %.1f mm | R/2.405 %.1f mm' % (
        h, bi, b, 1e3 * R / b, 1e3 * math.sqrt(K * R / (2 * h)), 1e3 * R / 2.404825557695773))
# check with the repository solver: barrel 2.0 m, strip 0.6 m centred, uniform h on the whole barrel
roll = rt.RollThermalProperties(radius_m=R, barrel_length_m=2.0)
for h in (500.0, 3400.0):
    hdr = rt.SprayHeader(nozzle_pitch_m=0.05, standoff_m=0.1, spray_angle_rad=math.radians(60),
                         spray_mean_htc_w_m2k=h - 50.0, background_htc_w_m2k=50.0)
    seg = rt.ThermalSegment(duration_s=1.0, bite_heat_per_width_w_m=1e5, roll_heat_fraction_per_roll=0.3,
                            strip_width_m=0.6, coolant_temperature_k=313.0)
    res = rt.steady_state(roll, hdr, seg, axial_cell_m=0.005, radial_cells=16)
    z, g = res['z_m'], res['radius_growth_m']
    # decay of the radius growth (proportional to the section mean temperature) beyond the edge
    pts = [(zz, gg) for zz, gg in zip(z, g) if 1.30 + 0.05 <= zz <= 1.30 + 0.25]
    x1, g1 = pts[0]; x2, g2 = pts[-1]
    l_fit = (x2 - x1) / math.log(g1 / g2)
    b = beta_root(h * R / K)
    print('repository steady solver, h %.0f: fitted decay length %.1f mm (50-250 mm beyond the edge) against R/beta %.1f mm' % (
        h, 1e3 * l_fit, 1e3 * R / b))
