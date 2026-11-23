"""Phase 4 literature report: small arithmetic checks. Standard library only."""
import math

G = 9.80665

def red(h0, h1):
    return 1.0 - h1 / h0

def n_passes(h0, h1, r):
    return math.log(h0 / h1) / -math.log(1.0 - r)

print("== Unit conversions (P4-MAN07 values) ==")
for kg in (3.5, 3.8, 4.0, 4.5, 4.6, 5.0, 5.1, 5.3, 5.5, 6.0):
    print(f"{kg:4.1f} kgf/mm2 = {kg*G:5.1f} MPa")
for t in (300, 360, 400, 460, 470, 500, 505):
    kn = t * G
    print(f"{t:4d} tf = {kn:6.0f} kN ; per mm of 1250 mm strip = {kn/1250:4.2f} kN/mm ; of 1000 mm = {kn/1000:4.2f}")

print("== Tension forces at P4-MAN07 stresses, 1250 mm wide ==")
for name, h_um, s in (("exit 29 um", 29, 4.6), ("exit 14 um", 14, 5.0), ("exit 2x6.5 um", 13, 3.75),
                      ("entry 59 um", 59, 5.0), ("entry 29 um", 29, 6.0), ("entry 2x14 um", 28, 5.0)):
    f = s * G * 1250 * h_um * 1e-3
    print(f"{name:14s}: {s*G:5.1f} MPa x 1250 mm x {h_um} um = {f:6.0f} N")

print("== P4-MAN07 schedule (Table 6.2) ==")
sched = [220, 116, 58, 29, 14, 6.5]
tot = 1.0
for a, b in zip(sched, sched[1:]):
    print(f"{a:6.1f} -> {b:5.1f} um : {100*red(a,b):5.1f} %")
gm = 1 - (sched[-1] / sched[0]) ** (1 / (len(sched) - 1))
print(f"total {100*red(sched[0], sched[-1]):.1f} %, true strain {math.log(sched[0]/sched[-1]):.2f}, geometric-mean reduction {100*gm:.1f} %")

print("== Pass count n = ln(H/h)/-ln(1-r) ==")
for h0, h1 in ((50, 19), (50, 17), (50, 15), (50, 12), (250, 12), (300, 15), (220, 6.5), (600, 12)):
    row = ", ".join(f"r={int(r*100)}%: {n_passes(h0,h1,r):4.2f}" for r in (0.30, 0.40, 0.50, 0.55, 0.60))
    print(f"{h0:4d} -> {h1:4.1f} um : {row}")

print("== Length factor and rolling time, one pass ==")
# coil of mass m [t], width w [m], gauge h [um] -> length; time at speed v
for m, w, h, v in ((5.0, 1.25, 12, 600), (5.0, 1.25, 12, 1000), (8.0, 1.3, 13, 530), (8.0, 1.3, 13, 700)):
    L = m * 1000 / (2700 * w * h * 1e-6)
    print(f"{m} t x {w} m x {h} um: length {L/1000:6.1f} km ; at {v} m/min steady: {L/v:6.0f} min = {L/v/60:4.1f} h")

print("== Off-gauge: length rolled during a linear ramp ==")
for v, a in ((600, 1.0), (1000, 1.0), (600, 0.5), (1000, 2.0)):
    vs = v / 60.0
    t = vs / a
    L = 0.5 * vs * t
    print(f"0 -> {v} m/min at {a} m/s2: {t:5.1f} s, {L:6.1f} m exit strip per ramp")

print("== Speed loss with gauge (P4-MAN07): 6.5 -> 6.0 um ==")
print(f"length ratio 6.5/6.0 = {6.5/6.0:.4f} -> +{100*(6.5/6.0-1):.1f} % rolling time at equal speed (thesis prints 7.5 %)")

print("== Thermal flatness reminder: alpha = 23e-6 /K ==")
print(f"1 K fibre temperature difference = {23e-6*1e5:.1f} I-units")

print("== Pinhole allowance vs gauge (P4-MUR06 Table 1, average column) : log-log slope ==")
pts = [(7, 423), (9, 211), (13, 85), (18, 21)]
xs = [math.log(a) for a, _ in pts]; ys = [math.log(b) for _, b in pts]
n = len(pts); mx = sum(xs)/n; my = sum(ys)/n
slope = sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / sum((x-mx)**2 for x in xs)
print(f"slope d ln(N)/d ln(h) = {slope:.2f} (7-18 um)")
gb = [(6.0, 500), (6.75, 150), (8.0, 100), (10.5, 20)]
xs = [math.log(a) for a, _ in gb]; ys = [math.log(b) for _, b in gb]
n = len(gb); mx = sum(xs)/n; my = sum(ys)/n
slope = sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / sum((x-mx)**2 for x in xs)
print(f"GB/T 3198 ultra-high grade (band mid-points 6, 6.75, 8, 10.5 um): slope = {slope:.2f}")
