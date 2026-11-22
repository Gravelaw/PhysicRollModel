"""Checks of the building blocks of stack4h.py (all [computed])."""
import math
from stack4h import kern, foeppl, cant, E_ROLL, NU

# 1) kernel against brute-force integration of the half-space kernel (Ogawa eq. 6 form)
a, d = 1.2e-3, 0.27 / math.e
def brute(s1, s2, n=400):
    tot = 0.0
    for i in range(n):
        xi = -a + (i + 0.5) * 2 * a / n
        for j in range(n):
            z = s1 + (j + 0.5) * (s2 - s1) / n
            tot += (1 / math.hypot(xi, z) - 1 / math.hypot(z, d))
    return (1 - NU**2) / (math.pi * E_ROLL) * tot * (2 * a / n) * ((s2 - s1) / n) / (2 * a)
for s1, s2 in [(0.005, 0.015), (0.045, 0.055), (0.195, 0.205)]:
    print('kernel closed form / brute force', s1, s2, kern(a, d, s1, s2) / brute(s1, s2))
# 2) two-dimensional limit: sum over a long row of patches -> (2(1-nu^2)/(pi E)) (ln(d/a)+1)
dx = 0.005
tot = sum(kern(a, d, k * dx - dx / 2, k * dx + dx / 2) for k in range(-4000, 4001))
print('2D limit ratio', tot / (2 * (1 - NU**2) / (math.pi * E_ROLL) * (math.log(d / a) + 1)))
# 3) magnitudes for the foil demo geometry
c = 2 * (1 - NU**2) / (math.pi * E_ROLL)
print('flattening per roll at 0.96 kN/mm, a=1.19 mm, D=270 mm: %.2f um'
      % (1e6 * 0.9586e6 * c * (math.log(d / 1.19e-3) + 1)))
dl, dd = foeppl(0.9586e6 * 1.2 / 1.45, 0.27, 0.75)
print('WR-BUR approach %.1f um, foundation modulus dq/ddelta %.3e Pa' % (dl * 1e6, 1 / dd))
ei = E_ROLL * math.pi * 0.27**4 / 64
print('EI_w %.3e N m2; beam-on-foundation length (4EI/k)^0.25 = %.3f m' % (ei, (4 * ei * dd) ** 0.25))
for lam in (0.05, 0.1, 0.3, 1.0):
    k = 2 * math.pi / lam
    g = E_ROLL / 2.6 * math.pi * 0.27**2 / 4
    beam = 1 / (1 / (1 / (ei * k**4) + (4 / 3) / (g * k**2)) + 1 / dd)
    half = c * (math.log(lam / (math.pi * 1.19e-3)) + 0.42278)
    print('lam %.2f m: half-space C %.2e, WR beam on BUR foundation %.2e m2/N' % (lam, half, beam))
