"""SPEC23: research finding 1 re-checked with the SPEC23 solver: profile part of the transfer of a
50 mm Gaussian roll bump (both rolls, peak 0.2 um) on the demo mill, flat rolls (kiss active),
T_profile = -(dh(x0) - strip mean of dh)/(2 dR), slices 5 mm in the strip (research: 150 slices),
against the half-space-only model (rigid beams, kiss off). Pointwise and kernel levels."""
import math
from stack import Stack, solve, wmean
P_BAR, H0, Q, A, B = 958.6e3, 30e-6, 7.389e10, 1.19e-3, 1.2
st = Stack(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, B, 0.005, overhang_slice_width=0.01)
law = dict(p_ref=P_BAR, q_strip=Q, h_ref=H0, a_bite=A)
sidx = [i for i in range(st.m) if st.strip[i]]; w = [st.dx[i] for i in sidx]
for name, kfb in (('none', 0.0), ('kernel', 1.5e12), ('pointwise', 1.472e13)):
    for label, kw in (('full stack, kiss', {}), ('half-space only', dict(rigid_beams=True, kiss=False))):
        r0 = solve(st, **law, k_fb=kfb, mode=('screw_load', P_BAR * B), **kw)
        for x0 in (0.30, 0.55):
            g = lambda x: 0.2e-6 * math.exp(-0.5 * ((x - x0) / (0.05 / 2.3548)) ** 2)
            r1 = solve(st, **law, k_fb=kfb, mode=('screw_load', P_BAR * B), wr_camber=g, start={k: r0[k] for k in ('q', 's', 'wb', 'ks')}, **kw)
            dh = [r1['h'][i] - r0['h'][i] for i in sidx]
            i0 = min(range(len(sidx)), key=lambda k: abs(st.x[sidx[k]] - x0))
            print('%-9s %-16s x0 %.2f: T_profile %.5f (kiss %.1f kN, %s/%s)' % (name, label, x0, -(dh[i0] - wmean(dh, w)) / (2 * g(st.x[sidx[i0]])), r1['kiss_force'] / 1e3, r0['status'], r1['status']))
