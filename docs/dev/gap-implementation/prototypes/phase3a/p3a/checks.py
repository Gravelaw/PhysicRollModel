"""SPEC23 pkg 2 self-checks: refinement, invariance, closed-form cosine transfer, held-quantity
cross-checks, identity, kiss-floor sensitivity, timing. Demo mill as check_demo.py."""
import math, time
from stack import Stack, solve, parabola, crown, gauge_at, screw_position_of, i_units
P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
KP, KK = 1.472e13, 1.500e12
law = dict(p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A)
def mk(sw, **kw):
    return Stack(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, B, sw, **kw)
print('--- 1. refinement: flat rolls, screw load p_bar*B, no feedback (kiss active)')
for sw in (0.04, 0.02, 0.01, 0.005):
    st = mk(sw); t = time.time()
    r = solve(st, **law, mode=('screw_load', P_BAR * B))
    print('  slice %4.0f mm (%3d slices): kiss %.3f kN, h_c %.4f um, crown25 %.4f um, edge-drop(115-15) %.4f um, %s it %d, %.2f s' % (
        sw * 1e3, st.m, r['kiss_force'] / 1e3, r['h_centre'] * 1e6, crown(r, B) * 1e6,
        (gauge_at(r, B/2 - 0.115) - gauge_at(r, B/2 - 0.015)) * 1e6, r['status'], r['iterations'], time.time() - t))
print('--- 1b. refinement: camber 37.6 um, J = -100 kN/chock, pointwise feedback (kiss active)')
for sw in (0.04, 0.02, 0.01):
    st = mk(sw); t = time.time()
    r = solve(st, **law, k_fb=KP, bend=-100e3, wr_camber=parabola(37.6e-6, 0.75), mode=('screw_load', P_BAR * B - 200e3))
    print('  slice %4.0f mm: kiss %.3f kN, crown25 %.5f um, h_c %.4f, %s it %d %.2f s' % (sw*1e3, r['kiss_force']/1e3, crown(r,B)*1e6, r['h_centre']*1e6, r['status'], r['iterations'], time.time()-t))
print('--- 2. invariance: the same physics cut differently (strip 10 mm / overhang 5 mm vs 7 mm / 13 mm vs 10/10)')
for kw in (dict(), dict(strip_slice_width=0.007, overhang_slice_width=0.013), dict(strip_slice_width=0.012, overhang_slice_width=0.005)):
    st = mk(0.01, **kw)
    r = solve(st, **law, mode=('screw_load', P_BAR * B))
    print('  %-52s m %d: kiss %.3f kN h_c %.4f h(0.30) %.4f h(0.55) %.4f crown25 %.4f' % (kw, st.m, r['kiss_force']/1e3, r['h_centre']*1e6, gauge_at(r, .3)*1e6, gauge_at(r, .55)*1e6, crown(r, B)*1e6))
print('--- 3. closed form: rigid beams, open gap, cosine camber (both rolls), lam 0.10 m; T = -dh/(2 dR) at x = 0')
c = 2 * (1 - 0.09) / (math.pi * 210e9)
for name, kfb in (('none', 0.0), ('kernel', KK), ('pointwise', KP)):
    for sw in (0.01, 0.005):
        st = mk(sw)
        amp, lam = 0.05e-6, 0.1
        base = solve(st, **law, k_fb=kfb, kiss=False, rigid_beams=True, mode=('screw_load', P_BAR * B))
        bump = solve(st, **law, k_fb=kfb, kiss=False, rigid_beams=True, mode=('screw_load', P_BAR * B),
                     wr_camber=lambda x: amp * math.cos(2 * math.pi * x / lam))
        dh = bump['h_centre'] - base['h_centre']
        cl = c * (math.log(lam / (math.pi * A)) + 1 - 0.5772156649015329)
        print('  %-9s slice %3.0f mm: stack T %.4f, closed form %.4f, ratio %.4f' % (name, sw*1e3, -dh / (2 * amp), 1 / (1 + 2 * cl * (Q + kfb)), (-dh / (2 * amp)) * (1 + 2 * cl * (Q + kfb))))
print('--- 4. held quantity: centre gauge base, then screw position (K_h 6e9) and screw load reproduce it')
st = mk(0.02)
base = solve(st, **law, mode=('centre_gauge', H0), wr_camber=parabola(20e-6, 0.75))
S = screw_position_of(base, 6e9)
rp = solve(st, **law, mode=('screw_position', (S, 6e9)), wr_camber=parabola(20e-6, 0.75))
rl = solve(st, **law, mode=('screw_load', base['screw_load']), wr_camber=parabola(20e-6, 0.75))
print('  base: h_c %.6f um P %.4f kN kiss %.4f | pos mode h_c %.6f P %.4f | load mode h_c %.6f' % (base['h_centre']*1e6, base['screw_load']/1e3, base['kiss_force']/1e3, rp['h_centre']*1e6, rp['screw_load']/1e3, rl['h_centre']*1e6))
print('  a bending step of -50 kN/chock under each held quantity (pointwise feedback):')
for k in ('centre_gauge', 'screw_load', 'screw_position'):
    b0 = solve(st, **law, k_fb=KP, mode=('centre_gauge', H0), wr_camber=parabola(20e-6, 0.75))
    S0 = screw_position_of(b0, 6e9)
    md = {'centre_gauge': ('centre_gauge', H0), 'screw_load': ('screw_load', b0['screw_load'] - 100e3 * 0), 'screw_position': ('screw_position', (S0, 6e9))}[k]
    r1 = solve(st, **law, k_fb=KP, bend=-50e3, mode=md, wr_camber=parabola(20e-6, 0.75))
    print('   %-15s dcrown %.5f um, dh_c %.4f um, dP %.2f kN, dkiss %.2f kN' % (k, (crown(r1,B)-crown(b0,B))*1e6, (r1['h_centre']-b0['h_centre'])*1e6, (r1['screw_load']-b0['screw_load'])/1e3, (r1['kiss_force']-b0['kiss_force'])/1e3))
print('--- 5. identity: the same input twice (non-uniform camber, kiss active) gives exactly zero change')
cam = lambda x: 10e-6 * (1 - (x / 0.75) ** 2) + 0.3e-6 * math.exp(-((x - 0.3) / 0.02) ** 2)
r1 = solve(st, **law, k_fb=KP, wr_camber=cam, mode=('screw_load', P_BAR * B))
r2 = solve(st, **law, k_fb=KP, wr_camber=cam, mode=('screw_load', P_BAR * B))
print('  max |dh| %.3e m, max |ds| %.3e N/m' % (max(abs(a - b) for a, b in zip(r1['h'], r2['h'])), max(abs(a - b) for a, b in zip(r1['s'], r2['s']))))
print('--- 6. kiss patch floor: k_floor 1e-3 vs 1e-4 of p_ref (flat rolls, 10 mm)')
st = mk(0.01)
for f in (1e-3, 1e-4):
    r = solve(st, **law, k_floor_fraction=f, mode=('screw_load', P_BAR * B))
    print('  floor %.0e: kiss %.4f kN len %.0f mm h_c %.5f %s' % (f, r['kiss_force']/1e3, r['kiss_length_each_side']*1e3, r['h_centre']*1e6, r['status']))
print('--- 7. bending reaction: housing vs backup chock (camber 37.6, J +100, screw load held 1150.3 kN)')
for br in ('housing', 'backup_chock'):
    r = solve(st, **law, bend=100e3, wr_camber=parabola(37.6e-6, 0.75), mode=('screw_load', P_BAR * B), bending_reaction=br)
    print('  %-12s strip force %.1f kN kiss %.1f crown %.4f um' % (br, r['strip_force']/1e3, r['kiss_force']/1e3, crown(r, B)*1e6))
