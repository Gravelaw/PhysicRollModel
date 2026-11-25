"""Checks for transitions-models-and-open-data.md. Standard library only.
Run: python3 -I scripts/tr_checks.py

Part A: form of a speed law, tested on the pilot-mill tables of TR-BOE20
        (appendix E, steel, pure oil, constant elongation about 30 %).
Part B: kinematics and simple estimates used in the report (marked [computed]).
"""
import math

# v [m/min], force per width [N/mm], forward slip [%]   (TR-BOE20, Tables E.21, E.39, E.24, E.42)
T5B = [(22.5, 10713, 8.69), (47.6, 9836, 7.75), (98.0, 8801, 6.69), (197.5, 7655, 5.31),
       (297.8, 7372, 4.56), (398.8, 7172, 3.97), (498.2, 7061, 3.59)]
T10B = [(22.4, 8768, 7.84), (47.5, 7885, 6.59), (97.4, 7034, 4.93), (197.8, 6587, 3.18),
        (297.8, 6555, 2.62), (397.9, 6679, 2.65), (498.7, 6756, 2.69)]
T6 = [(22.7, 6138, 4.29), (47.5, 6361, 4.24), (97.7, 6566, 3.73), (197.8, 6767, 3.59),
      (298.3, 6816, 3.39), (398.6, 6885, 3.39)]
T11 = [(22.2, 5977, 3.52), (47.4, 6170, 3.32), (97.2, 6380, 2.84), (197.7, 6555, 2.46),
       (298.4, 6636, 2.47)]


def linfit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def rms_rel(ys, fs):
    return math.sqrt(sum(((f - y) / y) ** 2 for y, f in zip(ys, fs)) / len(ys))


def fit_exp(vs, ys):
    """y = c + a*exp(-v/v0): grid on v0, linear least squares in (c, a)."""
    best = None
    v0 = 5.0
    while v0 < 3000.0:
        xs = [math.exp(-v / v0) for v in vs]
        c, a = linfit(xs, ys)
        e = rms_rel(ys, [c + a * x for x in xs])
        if best is None or e < best[0]:
            best = (e, v0, c, a)
        v0 *= 1.02
    return best


def fit_pow(vs, ys):
    """y = a*v^-n (no offset), straight line in log-log."""
    c, b = linfit([math.log(v) for v in vs], [math.log(y) for y in ys])
    return rms_rel(ys, [math.exp(c + b * math.log(v)) for v in vs]), math.exp(c), -b


def fit_log(vs, ys):
    """y = a - k*ln(v)."""
    a, b = linfit([math.log(v) for v in vs], ys)
    return rms_rel(ys, [a + b * math.log(v) for v in vs]), a, -b


def part_a():
    print("PART A: speed laws on TR-BOE20 tables")
    for name, tab in (("5B S2 0.75mm oil L3", T5B), ("10B S2 0.75mm oil L1", T10B),
                      ("6 S1 2.8mm oil L3", T6), ("11 S1 2.8mm oil L1", T11)):
        vs = [r[0] for r in tab]
        for col, lab in ((1, "force N/mm"), (2, "fwd slip %")):
            ys = [r[col] for r in tab]
            e1, v0, c, a = fit_exp(vs, ys)
            e2, a2, n2 = fit_pow(vs, ys)
            e3, a3, k3 = fit_log(vs, ys)
            ratio = ys[-1] / ys[0]
            elast = math.log(ys[-1] / ys[0]) / math.log(vs[-1] / vs[0])
            print("  Test %-22s %-11s end/start %.3f  mean elasticity dln y/dln v %+.3f"
                  % (name, lab, ratio, elast))
            print("      exp: y=%.4g%+.4g*exp(-v/%.0f m/min) rms %.1f %% | power: %.4g*v^-%.3f rms %.1f %% | log: %.4g-%.4g*ln v rms %.1f %%"
                  % (c, a, v0, 100 * e1, a2, n2, 100 * e2, a3, k3, 100 * e3))
        # local elasticities of force
        loc = [math.log(tab[i + 1][1] / tab[i][1]) / math.log(tab[i + 1][0] / tab[i][0])
               for i in range(len(tab) - 1)]
        print("      local force elasticities:", " ".join("%+.3f" % x for x in loc))
    # the repository's quasi-static sweep, phase4-repo-and-framing.md section 5.2 (force at 30 um)
    rep = [(2.0, 3153), (4.0, 2623), (6.5, 2083), (9.0, 1654), (11.0, 1376), (13.0, 1150)]
    loc = [math.log(rep[i + 1][1] / rep[i][1]) / math.log(rep[i + 1][0] / rep[i][0])
           for i in range(len(rep) - 1)]
    print("  Repository sweep F1 (placeholder slope), local force elasticities:",
          " ".join("%+.3f" % x for x in loc),
          " overall %+.3f" % (math.log(rep[-1][1] / rep[0][1]) / math.log(rep[-1][0] / rep[0][0])))
    # printed laws evaluated
    print("  TR-MIK26 power law mu = 1.9526*(60 v)^-0.653:",
          ", ".join("v=%.1f m/s mu=%.3f" % (v, 1.9526 * (60 * v) ** -0.653) for v in (0.4, 1.0, 2.5)))
    print("  TR-OZA12 speed term AV*exp(BV*V): V=0 %.5f, 5 m/s %.5f, 20 m/s %.5f (mu* units)"
          % tuple(-1.69e-3 * math.exp(-4.637e-5 * v) for v in (0.0, 5000.0, 20000.0)))
    print("  TR-OZA12 rate term of K: a5*V = %.2f MPa at 5 m/s, %.2f MPa at 20 m/s"
          % (9.864e-4 * 5000, 9.864e-4 * 20000))


def part_b():
    print("PART B: kinematics and estimates")
    # ramp lengths
    for v, t in ((13.0, 75.0), (10.0, 75.0), (13.0, 26.0), (10.0, 20.0)):
        print("  linear ramp 0 -> %.0f m/s in %.0f s: %.0f m of exit strip (a = %.3f m/s2)"
              % (v, t, 0.5 * v * t, v / t))
    # slow-down trigger for the entry coil, pass F2 30 -> 18 um, exit 10 m/s
    h_in, h_out, v_out, t_dec, r_core = 30e-6, 18e-6, 10.0, 75.0, 0.15
    l_exit = 0.5 * v_out * t_dec
    l_in = l_exit * h_out / h_in
    r_trig = math.sqrt(r_core ** 2 + h_in * l_in / math.pi)
    print("  F2 slow-down: %.0f m exit = %.0f m entry strip; entry coil radius at trigger %.4f m "
          "(%.1f mm of build, %.0f wraps) plus the heel left on the spool"
          % (l_exit, l_in, r_trig, 1e3 * (r_trig - r_core), (r_trig - r_core) / h_in))
    for n in (3, 10, 50):
        print("  heel of %d wraps on a 0.30 m core at 30 um: %.1f m" % (n, n * math.pi * 0.30))
    # capstan holding ratio of the first wraps
    for mu in (0.05, 0.10, 0.20):
        for wraps in (1.5, 2.5, 3.0):
            print("  capstan exp(mu*theta): mu %.2f, %.1f wraps -> %.1f" %
                  (mu, wraps, math.exp(mu * 2 * math.pi * wraps)))
    # bite (threading) limit on draft
    for mu in (0.03, 0.05, 0.10):
        print("  largest draft that the rolls draw in unaided, mu^2*R, R = 0.13 m: mu %.2f -> %.0f um"
              % (mu, 1e6 * mu * mu * 0.13))
    # tension build-up in a span
    e_al, width, h, span = 70e9, 1.2, 50e-6, 3.0
    k = e_al * width * h / span
    t_set = 35e6 * width * h
    print("  span stiffness EA/L (50 um x 1.2 m, 3 m span assumed): %.2e N/m; stretch for %.0f N: %.2f mm;"
          " time at 1 %% mismatch of 0.3 m/s: %.2f s" % (k, t_set, 1e3 * t_set / k, (t_set / k) / 0.003))
    # loss of entry tension at the tail, linear estimate with the repository's elasticity
    for el in (-0.06, -0.0625):
        print("  gauge change when entry tension falls by 100 %% (elasticity %.4f): %+.1f %%" % (el, -100 * el))
    # reel inertia of the coil
    rho, b = 2700.0, 1.2
    for r_out in (0.5, 0.3, 0.16):
        j = 0.5 * math.pi * rho * b * (r_out ** 4 - 0.15 ** 4)
        print("  coil inertia 0.5*pi*rho*b*(R^4-r^4), R = %.2f m: %.1f kg m2" % (r_out, j))
    # mass-flow gauge error from speed measurement error
    for err in (0.001, 0.004):
        print("  mass-flow gauge estimate: %.1f %% speed-ratio error -> %.1f %% gauge error = %.3f um at 18 um"
              % (100 * err, 100 * err, 18 * err))
    # dead time gauge loop
    for v in (0.3, 2.0, 10.0):
        print("  transport delay for a gauge 2.6 m behind the gap at %.1f m/s: %.2f s" % (v, 2.6 / v))


if __name__ == "__main__":
    part_a()
    part_b()
