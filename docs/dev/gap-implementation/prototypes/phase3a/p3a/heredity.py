"""SPEC23 pkg 6: crown heredity out of the stack. A parabolic entry crown C_H (centre minus edge,
on the 50 um entry of the demo pass) enters the strip rows through the feedback term
K_fb*(h/H)*(H_i - mean H) [P3-IHI09 FT eq. 17]; the exit crown change against the proportional
crown (h/H)*C_H gives the effective heredity coefficient eta = dC_h/((h/H)*C_H) [derived].
Pointwise and kernel levels; also without feedback (no heredity mechanism: eta = 0)."""
from demo_common import *
HIN = 50e-6
QIN = art['bite']['dforce_dentry_thickness_n_m'] / B   # F_hin per width [Pa], from the bite
print('Q_in %.4e Pa' % QIN)
st2 = Stack(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, B, SW)
sidx = [i for i in range(st2.m) if st2.strip[i]]
for C_H in (1e-6,):
    prof = [C_H * (1 - (st2.x[i] / (B / 2)) ** 2) if st2.strip[i] else 0.0 for i in range(st2.m)]
    w = [st2.dx[i] for i in sidx]
    mH = wmean([prof[i] for i in sidx], w)
    dev = [(v - mH) if st2.strip[i] else 0.0 for i, v in enumerate(prof)]
    for name, kfb in (('none', 0.0), ('kernel', KK), ('pointwise', KP)):
        r0 = solve(st2, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H))
        r1 = solve(st2, **law, k_fb=kfb, wr_camber=thermal, mode=('centre_gauge', H), entry_dev=dev, h_over_big_h=H / HIN, q_entry=QIN)
        d = crown(r1, B, 0.0 + 1e-9) - crown(r0, B, 1e-9)
        # crown at the very edge slice: centre minus last strip slice centre
        dch = (r1['h_centre'] - r1['h'][sidx[-1]]) - (r0['h_centre'] - r0['h'][sidx[-1]])
        prop = (H / HIN) * (C_H * (1 - 0.0) - C_H * (1 - (st2.x[sidx[-1]] / (B / 2)) ** 2))
        print('%-9s exit crown change (centre - last strip slice) %.4f um, proportional %.4f um, eta %.4f' % (name, dch * 1e6, prop * 1e6, dch / prop))
