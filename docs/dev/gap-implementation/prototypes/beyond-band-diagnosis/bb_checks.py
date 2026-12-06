"""Check calculations for the note beyond-band-diagnosis.md (2026-12-06). Read-only.

Run from the repository root:
    PYTHONDONTWRITEBYTECODE=1 python3 <this file>
Only section 4 imports the tool (physicroll.wound_roll, a 0.02 s call); the rest is arithmetic.
Every number tagged [computed] in the note is printed here.
"""
import math

E = 70e9          # Pa, aluminium
RHO = 2700.0      # kg/m3

print('=== 1. Foil fracture: toughness scale and the strip-yield (Dugdale) correction')
# WE-KAO: annealed AA1200, t = 6.42 um, sigma_b = 60 MPa, Kc = 6.1 MPa m^0.5 (long cracks),
# centre-cracked panel 2W = 95 mm; critical stress 46.5 MPa at 2a = 5 mm ... 17.0 at 2a = 50 mm
t, sb = 6.42e-6, 60e6
kc_scale = math.sqrt(E * sb * t)
print(f'sqrt(E*sigma_b*t) annealed 6.42 um: {kc_scale/1e6:.2f} MPa m^0.5 (measured 6.1)')
kc_ctod = math.sqrt(E * sb * 7e-6)
print(f'sqrt(E*sigma_b*CTOD 7 um): {kc_ctod/1e6:.2f}')


def lefm(kc, a, w):
    return kc / math.sqrt(math.pi * a / math.cos(math.pi * a / (2 * w)))


def strip_yield(kc, a, w, sy):
    """Dugdale: sigma_c = (2 sy/pi) acos(exp(-pi Kc^2/(8 sy^2 a_eff))), a_eff with the secant
    width correction."""
    ae = a / math.cos(math.pi * a / (2 * w))
    return 2 * sy / math.pi * math.acos(math.exp(-math.pi * kc ** 2 / (8 * sy ** 2 * ae)))


W = 0.0475
meas = {2.5e-3: 46.5, 5e-3: 39.4, 7.5e-3: 34.0, 10e-3: 33.7, 12.5e-3: 30.6, 15e-3: 29.0,
        17.5e-3: 24.8, 20e-3: 20.2, 22.5e-3: 19.3, 25e-3: 17.0}
print(' half crack a [mm] | measured | LEFM | strip yield   (MPa; Kc 6.1, sigma_Y = sigma_b = 60)')
for a, m in meas.items():
    print(f'   {a*1e3:5.1f}          | {m:5.1f}    | {lefm(6.1e6, a, W)/1e6:5.1f} |'
          f' {strip_yield(6.1e6, a, W, 60e6)/1e6:5.1f}')

print('\n--- critical edge-crack length against tension, hard foil (assumed toughness scale)')
print('Kc = k*sqrt(E*sigma_f*t), k = 0.5 and 1.0; edge crack K = 1.12 sigma sqrt(pi a);')
print('strip-yield form with sigma_f; a_c in mm')
for t_um, sf in ((6.5, 170e6), (12, 190e6), (30, 190e6)):
    for k in (0.5, 1.0):
        kc = k * math.sqrt(E * sf * t_um * 1e-6)
        row = []
        for sig in (30e6, 40e6, 60e6, 80e6, 100e6):
            # invert Dugdale for a: exp(-pi Kc^2/(8 sf^2 a Y^2)) = cos(pi sig/(2 sf))
            c = math.cos(math.pi * sig / (2 * sf))
            a = -math.pi * kc ** 2 / (8 * sf ** 2 * math.log(c)) / 1.12 ** 2
            row.append(f'{sig/1e6:.0f} MPa: {a*1e3:5.2f}')
        print(f' t {t_um:4.1f} um, sigma_f {sf/1e6:.0f} MPa, k {k}: Kc {kc/1e6:4.1f} | ' + '; '.join(row))

print('\n=== 2. Weakest link along a coil (form of the web-break model, BB-UES01)')
# breaks per coil = sum over flaws of P(size > a_c(local tension)); exponential size tail with
# mean a0 above a detection floor; a_c ~ sigma^-2 in the LEFM range
for a0 in (0.2e-3, 0.5e-3, 1.0e-3):
    for ac in (1e-3, 2e-3, 4e-3):
        base = math.exp(-ac / a0)
        up10 = math.exp(-ac / 1.1 ** 2 / a0)
        up50 = math.exp(-ac / 1.5 ** 2 / a0)
        print(f' mean flaw {a0*1e3:.1f} mm, a_c {ac*1e3:.0f} mm: P {base:.2e}; '
              f'tension +10 %: x{up10/base:6.1f}; +50 %: x{up50/base:9.1f}')

print('\n=== 3. Pinholes from an inclusion size distribution (BB-WU24 Table 2, post-filter)')
n_gt = {20: 4.9, 30: 4.15, 40: 3.14, 50: 1.93, 60: 0.91, 70: 0.30, 80: 0.07}   # k/kg, post-MCF
n_gt_cff = {20: 6.75, 30: 6.03, 40: 4.89, 50: 3.2, 60: 1.42, 70: 0.38, 80: 0.09}
n_gt_raw = {20: 23.22, 30: 20.97, 40: 17.87, 50: 13.68, 60: 9.06, 70: 5.11, 80: 2.52}


def n_above(tab, d_um):
    ks = sorted(tab)
    if d_um <= ks[0]:
        return tab[ks[0]]
    if d_um >= ks[-1]:
        # exponential tail from the last two points
        s = math.log(tab[ks[-2]] / tab[ks[-1]]) / (ks[-1] - ks[-2])
        return tab[ks[-1]] * math.exp(-s * (d_um - ks[-1]))
    for lo, hi in zip(ks, ks[1:]):
        if lo <= d_um <= hi:
            f = (d_um - lo) / (hi - lo)
            return math.exp(math.log(tab[lo]) * (1 - f) + math.log(tab[hi]) * f)


print(' gauge um | kg/m2  | count/m2 with hole when particle > k*gauge (k = 3, 4, 5, 6), '
      'two-stage filtered | k=5 one-stage | k=5 unfiltered')
for h in (6, 6.5, 7, 8, 9, 10, 12, 13, 15, 18, 20):
    m = RHO * h * 1e-6
    cells = [1e3 * n_above(n_gt, k * h) * m for k in (3, 4, 5, 6)]
    c1 = 1e3 * n_above(n_gt_cff, 5 * h) * m
    c0 = 1e3 * n_above(n_gt_raw, 5 * h) * m
    print(f'  {h:5.1f}   | {m:.4f} | ' + ' '.join(f'{c:7.1f}' for c in cells)
          + f' | {c1:7.1f} | {c0:7.1f}')
print(' allowances per m2 (in the tool, band_products.PINHOLE_LIMITS): GB/T 3198 ordinary 6 um'
      ' 1500, 6-6.5 1000, 6.5-7 500, 7-9 200, 9-12 100, 12-18 50, 18-20 30;')
print(' GB/T 33143 battery ordinary 8-10 um 30, 10-13 15, 13-15 10; ultra-high 15, 6, 3')
print(' log-log slope of GB/T 3198 ordinary: 6->8 um',
      round(math.log(1500 / 200) / math.log(8 / 6), 1), '; 8->15 um',
      round(math.log(200 / 50) / math.log(15 / 8), 1))

print('\n=== 4. Layer slip on the wound coil: torque capacity (BB-GOO95) [by run + computed]')
try:
    from physicroll import wound_roll as wr
    rc, ro, h, tw, wid = 0.15, 0.45, 13e-6, 30e6, 1.2
    r = wr.wind_uniform(core_radius_m=rc, outer_radius_m=ro, thickness_m=h,
                        winding_tension_pa=tw, hoop_modulus_pa=E, poisson_ratio=0.33,
                        radial_law={'kind': 'published', 'name': wr.OND20_LAW}, layers=150)
    rad, p = r['node_radius_m'], [-s for s in r['radial_stress_pa']]
    print(f' coil {rc}-{ro} m, 13 um, {tw/1e6:.0f} MPa winding stress, width {wid} m; '
          f'max pressure {max(p)/1e6:.2f} MPa; flags {r["flags"]}')
    t_tension = tw * h * wid * ro                      # torque that makes the winding tension
    # emergency stop: whole coil decelerated through the core, strip 10 m/s to rest in 5 s
    dec = 10.0 / 5.0 / ro                              # rad/s2 at the outer radius
    for mu in (0.05, 0.1, 0.2):
        worst = None
        for ri, pi in zip(rad, p):
            if ri <= rc or ri >= ro - 1e-9:
                continue
            cap = 2 * math.pi * mu * pi * ri ** 2 * wid
            j_out = 0.5 * math.pi * RHO * wid * (ro ** 4 - ri ** 4)   # outside this lap
            app = t_tension + j_out * dec
            sf = app / cap if cap > 0 else float('inf')
            if worst is None or sf > worst[0]:
                worst = (sf, ri, pi, cap, app)
        sf, ri, pi, cap, app = worst
        print(f' mu {mu}: largest slip factor {sf:.3f} at r = {ri:.3f} m (pressure '
              f'{pi/1e6:.2f} MPa, capacity {cap/1e3:.1f} kN m, applied {app/1e3:.2f} kN m)')
    # axial: force to push the part of the coil outside radius r sideways over one lap interface
    for mu in (0.05, 0.1, 0.2):
        ri, pi = min(((a, b) for a, b in zip(rad, p) if rc < a < ro - 0.02), key=lambda x: x[1] * x[0])
        f_ax = 2 * math.pi * ri * wid * mu * pi
        wgt = RHO * math.pi * (ro ** 2 - ri ** 2) * wid * 9.81
        print(f' mu {mu}: weakest lap for axial slip r = {ri:.3f} m: holds {f_ax/1e3:.0f} kN; '
              f'weight of the coil outside it {wgt/1e3:.1f} kN (eye-to-sky handling)')
    # pressure near the outside: laps within 5 mm of the outer radius
    for ri, pi in zip(rad, p):
        if ro - 0.006 < ri < ro:
            print(f'   outer laps: r = {ri:.4f} m, pressure {pi/1e3:.0f} kPa')
except Exception as exc:                                                  # noqa: BLE001
    print(' tool not importable here:', exc)

print('\n=== 5. Oil leaving a coil in the anneal: scaling only [derived]')
# evaporation front moving in from the edge; vapour leaves by Knudsen flow in the gap
R_GAS, M = 8.314, 0.184        # kg/mol, tridecane-like cut (assumed)
TB = 508.0                     # K, normal boiling point (assumed mid cut)
DH = 88.0 * TB                 # J/mol, Trouton's rule (textbook)
for gap in (0.3e-6, 1.0e-6):
    for load in (5e-6, 20e-6):             # kg/m2 of strip surface pair = per gap
        for tc in (150.0, 200.0, 250.0):
            T = tc + 273.15
            psat = 101325.0 * math.exp(DH / R_GAS * (1 / TB - 1 / T))
            psat = min(psat, 101325.0)
            csat = psat * M / (R_GAS * T)                         # kg/m3
            vbar = math.sqrt(8 * R_GAS * T / (math.pi * M))
            dk = 2.0 / 3.0 * gap * vbar                           # slit Knudsen scale
            for half in (0.3, 0.6, 0.8):
                tt = half ** 2 * (load / gap) / (2 * dk * csat)
                if half == 0.6:
                    print(f' gap {gap*1e6:.1f} um, oil {load*1e6:.0f} mg/m2, {tc:.0f} C, '
                          f'half width 0.6 m: p_sat {psat/1e3:5.1f} kPa, time {tt/3600:7.1f} h')

print('\n=== 6. Size and run time of a synthetic set')
for n, s in ((500, 97), (500, 20), (5000, 20), (5000, 0.5), (50000, 0.5)):
    print(f' {n} records x {s} s = {n*s/3600:.1f} core-hours; on 4 cores {n*s/3600/4:.1f} h')

print('\n=== 7. Detecting a periodic gauge ripple in gauge noise')
sig1 = 0.05e-6     # 1 sigma at 10 ms from "+-0.10 um at 2 sigma" [TF-IMS VP]
for secs in (1, 10, 60):
    n = secs * 100
    amp_sd = sig1 * math.sqrt(2.0 / n)
    print(f' {secs:3d} s of 10 ms samples: amplitude s.d. {amp_sd*1e9:.2f} nm; '
          f'3 s.d. = {3*amp_sd*1e9:.1f} nm')
print(' a step in the mean: 3 sigma/sqrt(n) for n = 100 samples (1 s):',
      round(3 * sig1 / math.sqrt(100) * 1e9, 1), 'nm')
