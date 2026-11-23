"""SPEC23 pkg 6: the lateral-flow filter F = 1/(1 + beta*E*r*(l_d*kappa)^2/k_f) [P3-OGA91 FT eq. 18,
attributed to Matsumoto et al., 'ad hoc', steel] acts on the LENGTH strain, so it also scales the
tension feedback: per Fourier component eps = xi*F*eps_h and Q_eff = Q + N_x'*E*xi*F/h [derived].
Band height ratio with / without the filter, battery-foil case pass, cosine of wavelength lam,
for three feedback levels (none, kernel level as a fixed stiffness, pointwise). [computed]"""
import math, json
art = json.load(open('/home/user/PhysicRollModel/artifacts/band_diagnosis/battery-foil-demo.result.json', encoding='utf-8'))
b = art['bite']; B = 1.2; h = 30e-6; H = 50e-6
Q = b['strip_modulus_n_m'] / B; a = b['contact_length_m'] / 2; NX = -b['dforce_dexit_tension_m2'] / B
E, xi = 70e9, 1.0
KK = art['width']['shape']['width_coupling']['closures'][0]['feedback_stiffness_per_width_pa']
c0 = 2 * (1 - 0.09) / (math.pi * 210e9)
beta, r, ld, kf = 0.05, 0.4, 2 * a, 175e6
print('l_d (arc of contact) %.4e m (2a)' % ld)
for lam in (0.02, 0.05, 0.1, 0.3):
    kap = 2 * math.pi / lam
    F = 1 / (1 + beta * E * r * (ld * kap) ** 2 / kf)
    C = c0 * (math.log(lam / (math.pi * a)) + 1 - 0.5772156649015329)
    out = []
    for name, kfb in (('none', 0.0), ('kernel', KK), ('pointwise', NX * E * xi / h)):
        def eps(f):
            t = 1 / (1 + 2 * C * (Q + kfb * f))
            return xi * f * 2 * t / h        # per unit dR on both rolls
        out.append('%s %.3f' % (name, eps(F) / eps(1.0)))
    print('lam %.2f m: F %.3f | band ratio with/without filter: %s' % (lam, F, ', '.join(out)))
print('kernel level treated as a stiffness that scales with F (the kernel takes xi as an input; F enters as xi does)')
