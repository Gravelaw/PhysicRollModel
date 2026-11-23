"""SPEC23 package 7 prototype: full-length four-high stack (pass-line symmetric: upper and lower
roll pairs mirror each other), for tilt, an entry wedge and an off-centre strip.

Each roll axis (upward positive, the upper pair): y(x) = a + theta*x + sum_j c(|x|, |x_j|) F_j
over the loads F_j on the SAME side of the mill centre as x (c = cantilever-from-centre influence
with shear). This is exact for a free beam whose loads balance (the bending moment at x>0 is
the moment of the loads outboard of x); force and moment balance are two equations per roll.
[derived in SPEC23 package 7]. Upper work roll: +s (gap side), -q (backup), +J_L, +J_R (bending,
at -/+ L_J/2). Upper backup roll: +q, -R_L, -R_R (bearings at -/+ L_s/2). Bearing condition per
side: a given screw load R_side, or a given screw position y_b(+-L_s/2) = S_side + R_side/k_side.
Unknowns: q_i, s_i (n slices over the whole work barrel), a_w, th_w, a_b, th_b, R_L, R_R."""
import math
from stack import (solve_dense, cantilever, patch_kernel, foeppl, hertz_half_width, wmean)


class FullStack:
    def __init__(self, dw, db, lw, lb, ls, lj, width, slice_width, strip_centre=0.0, e=210e9,
                 nu=0.3, shear_factor=4 / 3):
        lo, hi = strip_centre - width / 2, strip_centre + width / 2
        if lo < -min(lw, lb) / 2 - 1e-12 or hi > min(lw, lb) / 2 + 1e-12:
            raise ValueError('strip outside the barrel')
        self.dw, self.db, self.ls, self.lj, self.e, self.nu = dw, db, ls, lj, e, nu
        self.width, self.centre = width, strip_centre
        bounds = sorted({-lw / 2, -min(lw, lb) / 2, lo, 0.0, hi, min(lw, lb) / 2, lw / 2})
        edges = [bounds[0]]
        for a, b in zip(bounds, bounds[1:]):
            k = max(1, math.ceil((b - a) / slice_width - 1e-9))
            edges += [a + (b - a) * (i + 1) / k for i in range(k)]
        self.edges = edges
        self.x = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
        self.dx = [b - a for a, b in zip(edges, edges[1:])]
        self.n = len(self.x)
        self.strip = [a >= lo - 1e-12 and b <= hi + 1e-12 for a, b in zip(edges, edges[1:])]
        self.wb_possible = [abs(a) <= min(lw, lb) / 2 + 1e-12 and abs(b) <= min(lw, lb) / 2 + 1e-12
                            for a, b in zip(edges, edges[1:])]
        g = e / (2 * (1 + nu))
        self.eiw, self.eib = e * math.pi * dw ** 4 / 64, e * math.pi * db ** 4 / 64
        self.shw = shear_factor / (g * math.pi * dw * dw / 4)
        self.shb = shear_factor / (g * math.pi * db * db / 4)
        self.d_ref = dw / math.e

    def c(self, xi, xj, roll):
        if xi * xj < 0 or (xi == 0 and xj == 0):
            return 0.0
        ei, sh = (self.eiw, self.shw) if roll == 'w' else (self.eib, self.shb)
        return cantilever(abs(xi), abs(xj), ei, sh)

    def kernel(self, a_list):
        e, nu, d = self.e, self.nu, self.d_ref
        return [[patch_kernel(a_list[j], d, xi - xj - self.dx[j] / 2, xi - xj + self.dx[j] / 2,
                              e, nu) for j, xj in enumerate(self.x)] for xi in self.x]


def solve_full(fs, *, p_ref, q_strip, h_ref, a_bite, k_fb=0.0, bend=(0.0, 0.0), wr_camber=None,
               bearing=(('load', None), ('load', None)), k_side=None, entry_dev=None,
               h_over_big_h=1.0, kiss=True, max_iter=40, tol=1e-9, k_floor_fraction=1e-3,
               q_floor_fraction=1e-6, centre_gauge=None):
    """bearing: per side ('load', R) or ('position', S); with centre_gauge given, the two sides
    carry equal ('load', None) entries and the gauge at the strip centre plus the load
    difference R_R - R_L = 0 are used instead (a symmetric base)."""
    n, x, dx = fs.n, fs.x, fs.dx
    wc = wr_camber or (lambda _x: 0.0)
    cwr = [wc(v) for v in x]
    jl, jr = bend
    xl, xr = -fs.lj / 2, fs.lj / 2
    sl, sr = -fs.ls / 2, fs.ls / 2
    cw = [[fs.c(xi, xj, 'w') for xj in x] for xi in x]
    cb = [[fs.c(xi, xj, 'b') for xj in x] for xi in x]
    cwj = [fs.c(xi, xl, 'w') * jl + fs.c(xi, xr, 'w') * jr for xi in x]
    cbl = [fs.c(xi, sl, 'b') for xi in x]
    cbr_ = [fs.c(xi, sr, 'b') for xi in x]
    N = 2 * n + 6
    iaw, itw, iab, itb, irl, irr = range(2 * n, 2 * n + 6)
    sidx = [i for i in range(n) if fs.strip[i]]
    sw = [dx[i] for i in sidx]
    k_floor, q_floor = k_floor_fraction * p_ref, q_floor_fraction * p_ref
    q = [p_ref * fs.width / sum(dx[i] for i in range(n) if fs.wb_possible[i]) if fs.wb_possible[i]
         else 0.0 for i in range(n)]
    s = [p_ref if fs.strip[i] else 0.0 for i in range(n)]
    wb, ks = list(fs.wb_possible), [False] * n
    seen, status = set(), 'NOT_CONVERGED_ITERATION_LIMIT'
    for it in range(1, max_iter + 1):
        a = [a_bite if fs.strip[j] else hertz_half_width(max(s[j], k_floor), fs.dw, fs.e, fs.nu)
             for j in range(n)]
        K = fs.kernel(a)
        hrow, hc = [], []
        for i in range(n):
            row = [0.0] * N
            for j in range(n):
                row[j] = -2 * cw[i][j] * dx[j]
                row[n + j] = 2 * (cw[i][j] * dx[j] + K[i][j])
            row[iaw], row[itw] = 2.0, 2.0 * x[i]
            hrow.append(row)
            hc.append(2 * (cwj[i] - cwr[i]))
        A, b = [], []
        for i in range(n):                                    # WR-BUR contact
            row = [0.0] * N
            if wb[i]:
                ql = max(q[i], q_floor)
                dl, dd = foeppl(ql, fs.dw, fs.db, fs.e, fs.nu)
                # y_b - y_w - cambers + delta = 0
                for j in range(n):
                    row[j] = (cb[i][j] + cw[i][j]) * dx[j]
                    row[n + j] = -cw[i][j] * dx[j]
                row[i] += dd
                row[iab], row[itb], row[iaw], row[itw] = 1.0, x[i], -1.0, -x[i]
                row[irl], row[irr] = -cbl[i], -cbr_[i]
                A.append(row)
                b.append(cwj[i] + cwr[i] - (dl - dd * ql))
            else:
                row[i] = 1.0
                A.append(row)
                b.append(0.0)
        mrow = [math.fsum(hrow[i][k] * dx[i] for i in sidx) / math.fsum(sw) for k in range(N)]
        mc = math.fsum(hc[i] * dx[i] for i in sidx) / math.fsum(sw)
        for i in range(n):                                    # gap side
            if fs.strip[i]:
                row = [(q_strip + k_fb) * v - k_fb * w for v, w in zip(hrow[i], mrow)]
                row[n + i] += 1.0
                rhs = p_ref + q_strip * h_ref - (q_strip + k_fb) * hc[i] + k_fb * mc
                if entry_dev is not None:
                    rhs += k_fb * h_over_big_h * entry_dev[i]
                A.append(row)
                b.append(rhs)
            elif kiss and ks[i]:
                A.append(list(hrow[i]))
                b.append(-hc[i])
            else:
                row = [0.0] * N
                row[n + i] = 1.0
                A.append(row)
                b.append(0.0)
        r1 = [0.0] * N; r2 = [0.0] * N; r3 = [0.0] * N; r4 = [0.0] * N
        for j in range(n):
            r1[j], r1[n + j] = -dx[j], dx[j]                      # WR force
            r2[j], r2[n + j] = -dx[j] * x[j], dx[j] * x[j]        # WR moment
            r3[j] = dx[j]                                         # BUR force
            r4[j] = dx[j] * x[j]                                  # BUR moment
        r3[irl], r3[irr] = -1.0, -1.0
        r4[irl], r4[irr] = -sl, -sr
        A += [r1, r2, r3, r4]
        b += [-(jl + jr), -(jl * xl + jr * xr), 0.0, 0.0]
        if centre_gauge is not None:
            ic = min(sidx, key=lambda i: abs(x[i] - fs.centre))
            A.append(list(hrow[ic])); b.append(centre_gauge - hc[ic])
            row = [0.0] * N; row[irl], row[irr] = -1.0, 1.0
            A.append(row); b.append(0.0)
        else:
            for side, (kind, val) in zip((irl, irr), bearing):
                row = [0.0] * N
                if kind == 'load':
                    row[side] = 1.0
                    A.append(row); b.append(val)            # val: bearing load of this side (N)
                else:
                    xs = sl if side == irl else sr
                    row[iab], row[itb] = 1.0, xs
                    for j in range(n):
                        row[j] = fs.c(xs, x[j], 'b') * dx[j]
                    row[irl] -= fs.c(xs, sl, 'b')
                    row[irr] -= fs.c(xs, sr, 'b')
                    row[side] -= 1.0 / k_side
                    A.append(row); b.append(val)
        u = solve_dense(A, b)
        qn, sn = u[:n], u[n:2 * n]
        hn = [math.fsum(hrow[i][k] * u[k] for k in range(N)) + hc[i] for i in range(n)]
        gwb = [math.fsum(A[i][k] * u[k] for k in range(N)) - b[i] if wb[i] else
               (u[iab] + u[itb] * x[i] - u[iaw] - u[itw] * x[i]
                + math.fsum((cb[i][j] + cw[i][j]) * qn[j] * dx[j] - cw[i][j] * sn[j] * dx[j]
                            for j in range(n)) - cbl[i] * u[irl] - cbr_[i] * u[irr]
                - cwj[i] - cwr[i]) for i in range(n)]
        changed = False
        for i in range(n):
            if wb[i] and qn[i] < 0:
                wb[i], changed = False, True
            elif not wb[i] and fs.wb_possible[i] and gwb[i] < 0:
                wb[i], changed = True, True
            if not fs.strip[i] and kiss:
                if ks[i] and sn[i] < 0:
                    ks[i], changed = False, True
                elif not ks[i] and hn[i] < 0:
                    ks[i], changed = True, True
        scale = max(abs(v) for v in qn + sn) or 1.0
        err = max(abs(p - r) for p, r in zip(qn + sn, q + s)) / scale
        q, s, h = qn, sn, hn
        key = (tuple(wb), tuple(ks))
        if changed and key in seen:
            status = 'ACTIVE_SET_CYCLING'; break
        seen.add(key)
        if not changed and err < tol:
            status = 'CONVERGED'; break
    return {'status': status, 'iterations': it, 'x': x, 'dx': dx, 'q': q, 's': s, 'h': h,
            'u': u, 'R_L': u[irl], 'R_R': u[irr], 'theta_w': u[itw], 'theta_b': u[itb],
            'kiss_left': math.fsum(s[i] * dx[i] for i in range(n) if not fs.strip[i] and x[i] < fs.centre),
            'kiss_right': math.fsum(s[i] * dx[i] for i in range(n) if not fs.strip[i] and x[i] > fs.centre),
            'strip_force': math.fsum(s[i] * dx[i] for i in sidx),
            'screw_load': u[irl] + u[irr],
            'bearing_pos': [u[iab] + u[itb] * xs + math.fsum(fs.c(xs, x[j], 'b') * q[j] * dx[j] for j in range(n))
                            - fs.c(xs, sl, 'b') * u[irl] - fs.c(xs, sr, 'b') * u[irr] for xs in (sl, sr)]}
