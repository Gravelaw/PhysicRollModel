"""Stone-type minimum gauge for the conditions of the tool's battery-foil demo and for the PLoS paper's own constants."""
import math
def c_hitch(nu, E): return 16 * (1 - nu ** 2) / (math.pi * E)
# check of the constant: minimise (e^m - 1)/m^2
m = 2.0
for _ in range(60):
    f = m * math.exp(m) - 2 * (math.exp(m) - 1); df = m * math.exp(m) - math.exp(m)
    m -= f / df
print(f'm = {m:.4f}, (e^m - 1)/m^2 = {(math.exp(m) - 1) / m ** 2:.4f}; 1.5441 * 16 * 0.91 / pi / 2 = {1.5441 * 16 * 0.91 / math.pi / 2:.3f} (Stone 3.58 with D, nu 0.3)')
# PLoS own numbers
C0, f, R = 2.3e-11, 0.15, 24.3e-3
for K in (240e6, 1.15 * 230e6):
    print(f'PLoS eq. 1 with printed constants, K = {K / 1e6:.1f} MPa: h_min = {1.5441 * C0 * f * R * K * 1e6:.1f} um (printed theory 47.5, measured 53.8 to 54.0)')
print(f'   friction that would give 47.5 um with K 240 MPa: {47.5e-6 / (1.5441 * C0 * R * 240e6):.3f}')
# battery-foil demo: R 0.135 m, E_roll 210 GPa, nu 0.3, sigma 185 MPa, tensions 38 / 42 MPa
R, E, nu, Y, tm = 0.135, 210e9, 0.3, 185e6, 40e6
c_roll = c_hitch(nu, E)
c_both = 8 * (1 - 0.33 ** 2) / (math.pi * 70e9) + 8 * (1 - nu ** 2) / (math.pi * E)
for mu in (0.05, 0.03, 0.02, 0.015):
    coded = 3.58 * mu * 2 * R * (Y - tm) / E
    printed = 1.5441 * c_roll * mu * R * 1.15 * Y
    printed_t = 1.5441 * c_roll * mu * R * (1.15 * Y - tm)
    both = 1.5441 * c_both * mu * R * 1.15 * Y
    print(f'mu {mu}: coded form {coded * 1e6:.1f} um; printed form, no tension {printed * 1e6:.1f} um; printed form less mean tension {printed_t * 1e6:.1f} um; PLoS C0 with the aluminium strip modulus {both * 1e6:.1f} um')
print(f'friction for h_min = 6 um (coded form): {6e-6 * E / (3.58 * 2 * R * (Y - tm)):.4f}; for 8 um: {8e-6 * E / (3.58 * 2 * R * (Y - tm)):.4f}')
