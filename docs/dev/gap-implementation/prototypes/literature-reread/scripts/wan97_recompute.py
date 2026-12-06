"""L2-WAN97: recompute the three printed passes from the paper's own printed numbers.
No file input; every number below is typed from the text copy of the paper (tables 1 to 3,
eqs. 1 to 6, 18, 23). Run: python3 -I wan97_recompute.py
"""
import math

B = 840.0            # mm, printed
H = 1.5              # mm stock thickness, printed
C0 = 2.11e-5         # mm^2/N, printed (Hitchcock, steel rolls)
S0, A1, A2 = 96.3872, 0.0309, 0.3699   # table 1, column 1100
passes = [  # P_meas kN, T_first N, T_second N, h0 mm, h1 mm, P_calc kN, accuracy %, K MPa, reduction
    (1533, 10412, 6746, 0.40, 0.24, 1463.65, 4.52, 189.33, 0.40),
    (1564, 11726, 4914, 0.24, 0.15, 1529.86, 2.28, 209.61, 0.37),
    (1105, 6081, 2641, 0.16, 0.11, 1151.57, 4.21, 222.55, 0.31),
]

print('--- 1. printed accuracy column against |P_meas - P_calc| / P_meas')
for i, (pm, t1, t2, h0, h1, pc, acc, k, red) in enumerate(passes, 1):
    print(f'pass {i}: {abs(pm - pc) / pm * 100:.2f} % (printed {acc}); reduction {(h0 - h1) / h0:.4f} (printed {red})')

print('--- 2. printed K against the flow law, strain cumulative from H = 1.5 mm, no rate term')
def sig(e):
    return S0 * (e / 0.3) ** A2
ratios = []
for i, (pm, t1, t2, h0, h1, pc, acc, k, red) in enumerate(passes, 1):
    e0, e1 = math.log(H / h0), math.log(H / h1)
    mean_cum = 0.5 * (sig(e0) + sig(e1))
    pass_only = sig(math.log(h0 / h1))
    r = k / mean_cum
    ratios.append(r)
    print(f'pass {i}: e0 {e0:.4f} e1 {e1:.4f}; mean sigma(cum) {mean_cum:.2f} MPa; K_printed/mean {r:.4f};'
          f' sigma(pass strain only) {pass_only:.2f} MPa, K_printed/that {k / pass_only:.3f}')
rbar = sum(ratios) / 3
print(f'mean ratio {rbar:.4f}; spread {max(ratios) - min(ratios):.4f}')
for label, c in (('K = 1.15 sigma', 1.15), ('K = sigma', 1.0)):
    f = rbar / c
    print(f'  if {label}: rate factor {f:.4f} -> U = {10 * f ** (1 / A1):.2f} 1/s (the same for all three passes)')

print('--- 3. force identity P = B l\' K Q N with the printed K: what Q the printed forces need')
def geom(R, P_N, h0, h1):
    dh = h0 - h1
    Rp = R * (1 + C0 * P_N / (B * dh))
    return Rp, math.sqrt(Rp * dh)
for order in ('first column = entry (back) tension', 'first column = exit (front) tension'):
    for lam in (0.5, 0.6, 0.7):
        print(f'{order}; lambda {lam}')
        for R in (100.0, 115.0, 130.0, 140.0):
            row = []
            for (pm, t1, t2, h0, h1, pc, acc, k, red) in passes:
                tb, tf = (t1, t2) if order.startswith('first column = entry') else (t2, t1)
                sb, sf = tb / (B * h0), tf / (B * h1)
                N = 1 - (lam * sb + (1 - lam) * sf) / k
                eps = (h0 - h1) / h0
                Rp, lp = geom(R, pc * 1e3, h0, h1)      # flattening at the computed force
                Qc = pc * 1e3 / (B * lp * k * N)
                a1mu = (Qc - 0.539 + 0.897 * eps) / (eps * math.sqrt(Rp / h0))
                Rpm, lpm = geom(R, pm * 1e3, h0, h1)    # flattening at the measured force
                Qm = pm * 1e3 / (B * lpm * k * N)
                row.append((sb, sf, N, Rp, lp, Qc, Qm, a1mu))
            s = '; '.join(f'Qc {q:.3f} Qm {qm:.3f} a1*mu {am:.4f}' for (_, _, _, _, _, q, qm, am) in row)
            ams = [r[-1] for r in row]
            print(f'  R {R:.0f} mm: {s} | mu(9.603) {[round(a / 9.603, 4) for a in ams]} mu(8.603) {[round(a / 8.603, 4) for a in ams]}')
    # tension stresses once
    for (pm, t1, t2, h0, h1, pc, acc, k, red) in passes:
        tb, tf = (t1, t2) if order.startswith('first column = entry') else (t2, t1)
        print(f'    tension stress back {tb / (B * h0):.1f} MPa ({tb / (B * h0) / k * 100:.0f} % of K), front {tf / (B * h1):.1f} MPa ({tf / (B * h1) / k * 100:.0f} % of K)')

print('--- 4. the regression statistics printed: F = (U/K)/(Q/(N-K-1))')
print(f'F = {(3.8954 / 2) / (0.4651 / 87):.2f} (printed 364.32)')
print(f'Hitchcock: C0 = 16 (1 - nu^2) / (pi E): E for 2.11e-5 with nu 0.3 = {16 * 0.91 / (math.pi * 2.11e-5) / 1e3:.1f} GPa')
