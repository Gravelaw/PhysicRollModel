"""SPEC23 prototype: symmetric four-high slit-beam roll stack with roll kiss in one solver.

The specification is SPEC23 package 2; this file is the planner's prototype of it (stdlib only).
Differences from docs/dev/gap-implementation/prototypes/phase3-research/stack4h.py, on purpose:
  * slice edges fall on the strip edge, the backup-barrel end and the work-barrel end (the strip
    width does not depend on the slice width: lesson 4);
  * slices of unequal width; every sum over slices is weighted by the slice width (lesson 5);
  * the centre gauge is evaluated at x = 0, not at the first slice centre;
  * no clamp of the solution: the WR-BUR approach is linearised at max(q, q_floor) but the
    residual after convergence uses the exact approach (delta(0) = 0); the kiss patch half-width
    uses max(k, k_floor) and the floor is reported;
  * the held quantity is an input: centre gauge, screw load or screw position (with housing
    stiffness);
  * every row is scaled by its largest coefficient before elimination; the nonlinear residual
    is checked after convergence; active-set cycling is detected.
Sign convention: upper half of the mill, displacements positive AWAY from the pass line,
x >= 0 from the mill centre. q: WR-BUR line load (N/m, >= 0). s: gap-side line load on the
work roll (strip force per width under the strip, WR-WR kiss force per length outside, >= 0).
J: bending force per chock (N), positive opens the gap at the barrel ends.
"""
import math

GAMMA = 0.5772156649015329
DAMPED_RELAXATION = 0.5    # [D, SPEC23: analyst choice] steps after an active-set cycle


# ------------------------------------------------------------------ linear algebra
def solve_dense(a, b):
    """Gaussian elimination with partial pivoting after row scaling (each row and its right-hand
    side divided by the row's largest |coefficient|). Raises ValueError if singular."""
    n = len(b)
    m = []
    for i, row in enumerate(a):
        s = max(abs(v) for v in row)
        if s == 0:
            raise ValueError(f'row {i} is all zero')
        m.append([v / s for v in row] + [b[i] / s])
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-14:
            raise ValueError('singular system')
        m[c], m[piv] = m[piv], m[c]
        pc = m[c]
        inv = 1.0 / pc[c]
        for r in range(c + 1, n):
            row = m[r]
            f = row[c] * inv
            if f:
                for k in range(c, n + 1):
                    row[k] -= f * pc[k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        row = m[r]
        x[r] = (row[n] - math.fsum(row[k] * x[k] for k in range(r + 1, n))) / row[r]
    return x


# ------------------------------------------------------------------ building blocks
def cantilever(xi, xj, ei, shear):
    """Deflection at xi of a beam clamped at x = 0 under a unit force at xj (same side):
    bending x<^2 (3 x> - x<) / (6 E I) plus shear kappa x< / (G A) [P3-JIA11 FT eq. 4, operators
    restored by derivation]."""
    lo, hi = (xj, xi) if xi >= xj else (xi, xj)
    return lo * lo * (3 * hi - lo) / (6 * ei) + shear * lo


def _F(a, s):
    if s == 0:
        return 0.0
    t = abs(s)
    v = 2 * (a * math.asinh(t / a) + t * math.asinh(a / t))
    return v if s > 0 else -v


def patch_kernel(a, d, s1, s2, e, nu):
    """Surface approach (relative to depth d) on the patch centre line per unit LINE load spread
    uniformly over the rolling-direction length 2a and the axial offsets [s1, s2]
    [P3-OGA91 FT eq. 6; closed form derived in the research, checked to 1e-6]."""
    v = _F(a, s2) - _F(a, s1) - 2 * a * (math.asinh(s2 / d) - math.asinh(s1 / d))
    return (1 - nu * nu) / (math.pi * e) * v / (2 * a)


def foeppl(q, dw, db, e, nu):
    """WR-BUR approach of the axes under line load q and its derivative [P3-IHI09 FT eq. 14]."""
    if q <= 0:
        return 0.0, None
    c = 2 * (1 - nu * nu) / (math.pi * e)
    rw, rb = dw / 2, db / 2
    b2 = 8 * (1 - nu * nu) * q * rw * rb / (math.pi * e * (rw + rb))
    lg = math.log(4 * dw * db / b2)
    return c * q * (2 / 3 + lg), c * (2 / 3 + lg - 1.0)


def hertz_half_width(k, dw, e, nu):
    """Half-width of the contact of two equal cylinders under line load k [derived]."""
    return math.sqrt(4 * k * (dw / 2) * (1 - nu * nu) / (math.pi * e))


# ------------------------------------------------------------------ geometry
class Stack:
    def __init__(self, dw, db, lw, lb, ls, lj, width, slice_width, e=210e9, nu=0.3,
                 shear_factor=4 / 3, strip_slice_width=None, overhang_slice_width=None,
                 edge_zone=None, edge_slice_width=None):
        if width > min(lw, lb) + 1e-12:
            raise ValueError('strip wider than the barrel')
        self.dw, self.db, self.lw, self.lb, self.ls, self.lj = dw, db, lw, lb, ls, lj
        self.width, self.e, self.nu = width, e, nu
        bset = {0.0, width / 2, min(lb, lw) / 2, lw / 2}
        if edge_zone:
            bset.add(max(0.0, width / 2 - edge_zone))
        bounds = sorted(bset)
        edges = [0.0]
        for a, b in zip(bounds, bounds[1:]):
            tw = slice_width
            if b <= width / 2 + 1e-12 and strip_slice_width:
                tw = strip_slice_width
            elif a >= width / 2 - 1e-12 and overhang_slice_width:
                tw = overhang_slice_width
            if edge_zone and a >= width / 2 - edge_zone - 1e-12 and edge_slice_width:
                tw = edge_slice_width
            n = max(1, math.ceil((b - a) / tw - 1e-9))
            edges += [a + (b - a) * (k + 1) / n for k in range(n)]
        self.edges = edges
        self.x = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
        self.dx = [b - a for a, b in zip(edges, edges[1:])]
        self.m = len(self.x)
        self.strip = [b <= width / 2 + 1e-12 for b in edges[1:]]
        self.ns = sum(self.strip)
        self.wb_possible = [b <= min(lb, lw) / 2 + 1e-12 for b in edges[1:]]
        g = e / (2 * (1 + nu))
        self.eiw, self.eib = e * math.pi * dw ** 4 / 64, e * math.pi * db ** 4 / 64
        self.shw = shear_factor / (g * math.pi * dw * dw / 4)
        self.shb = shear_factor / (g * math.pi * db * db / 4)
        x = self.x
        self.cw = [[cantilever(xi, xj, self.eiw, self.shw) for xj in x] for xi in x]
        self.cwj = [cantilever(xi, lj / 2, self.eiw, self.shw) for xi in x]
        cbs = [cantilever(xi, ls / 2, self.eib, self.shb) for xi in x]
        self.cb = [[cantilever(xi, xj, self.eib, self.shb) - cbs[i] for xj in x]
                   for i, xi in enumerate(x)]
        # backup axis at the bearing relative to its centre, per unit load at xj
        cbb = cantilever(ls / 2, ls / 2, self.eib, self.shb)
        self.cb_bearing = [cantilever(ls / 2, xj, self.eib, self.shb) - cbb for xj in x]
        self.d_ref = dw / math.e        # reference depth of the kernel, d = D/e [P3-OGA91 FT]

    def kernel_rows(self, a_list, xs):
        """K[i][j]: approach at xs[i] per unit line load on slice j (and its mirror)."""
        out = []
        e, nu, d = self.e, self.nu, self.d_ref
        for xi in xs:
            row = []
            for j, xj in enumerate(self.x):
                h = self.dx[j] / 2
                row.append(patch_kernel(a_list[j], d, xi - xj - h, xi - xj + h, e, nu)
                           + patch_kernel(a_list[j], d, xi + xj - h, xi + xj + h, e, nu))
            out.append(row)
        return out


def even_weights(x1, x2):
    """h(0) of the even quadratic a + b*x^2 through (x1, h1), (x2, h2): w1*h1 + w2*h2."""
    d = x2 * x2 - x1 * x1
    return x2 * x2 / d, -x1 * x1 / d


def wmean(values, w):
    return math.fsum(v * wi for v, wi in zip(values, w)) / math.fsum(w)


def interp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return ys[-1]


# ------------------------------------------------------------------ solver
def solve(st, *, p_ref, q_strip, h_ref, a_bite, k_fb=0.0, bend=0.0, wr_camber=None,
          bur_camber=None, kiss=True, mode=('centre_gauge', None), bending_reaction='housing',
          entry_dev=None, h_over_big_h=1.0, q_entry=0.0, rigid_beams=False, max_iter=80, tol=1e-9,
          res_tol=1e-6, k_floor_fraction=1e-3, q_floor_fraction=1e-6, start=None):
    """Return the converged state. wr_camber, bur_camber: callables x -> radius deviation (m)."""
    m, x, dx = st.m, st.x, st.dx
    wc = wr_camber or (lambda _x: 0.0)
    bc = bur_camber or (lambda _x: 0.0)
    cwr = [wc(v) for v in x]
    cbr = [bc(v) for v in x]
    cw0 = wc(0.0)
    zero = [[0.0] * m for _ in range(m)]
    cw = zero if rigid_beams else st.cw
    cb = zero if rigid_beams else st.cb
    cwj = [0.0] * m if rigid_beams else st.cwj
    cbb = [0.0] * m if rigid_beams else st.cb_bearing
    n = 2 * m + 2
    iy, idd = 2 * m, 2 * m + 1
    j_bur = bend if bending_reaction == 'backup_chock' else 0.0
    strip_w = [dx[i] for i in range(m) if st.strip[i]]
    sidx = [i for i in range(m) if st.strip[i]]
    k_floor = k_floor_fraction * p_ref
    q_floor = q_floor_fraction * p_ref
    if start is None:
        load = p_ref * st.width / 2
        lc = sum(dx[i] for i in range(m) if st.wb_possible[i])
        q = [load / lc if st.wb_possible[i] else 0.0 for i in range(m)]
        s = [p_ref if st.strip[i] else 0.0 for i in range(m)]
        wb = list(st.wb_possible)
        ks = [False] * m
    else:
        q, s, wb, ks = (list(start[k]) for k in ('q', 's', 'wb', 'ks'))
    seen = set()
    status = 'NOT_CONVERGED_ITERATION_LIMIT'
    relax, damped = 1.0, False
    for it in range(1, max_iter + 1):
        a = [a_bite if st.strip[j] else hertz_half_width(max(s[j], k_floor), st.dw, st.e, st.nu)
             for j in range(m)]
        kmat = st.kernel_rows(a, x)
        hrow, hc = [], []            # gap h_i = hrow . u + hc
        for i in range(m):
            row = [0.0] * n
            for j in range(m):
                row[j] = -2 * cw[i][j] * dx[j]
                row[m + j] = 2 * (cw[i][j] * dx[j] + kmat[i][j])
            row[iy] = 2.0
            hrow.append(row)
            hc.append(2 * (cwj[i] * bend - cwr[i]))
        # centre gauge: even quadratic through the first two slice centres (h = a + b x^2);
        # the gauge is known at slice centres only (between them the collocated pinned
        # thickness does not hold: see SPEC23 package 2, 'where the gauge is known')
        w1, w2 = even_weights(x[0], x[1])
        crow = [w1 * u1 + w2 * u2 for u1, u2 in zip(hrow[0], hrow[1])]
        cc = w1 * hc[0] + w2 * hc[1]
        A, b = [], []
        for i in range(m):                                   # (A) WR-BUR
            row = [0.0] * n
            if wb[i]:
                ql = max(q[i], q_floor)
                dl, dd = foeppl(ql, st.dw, st.db, st.e, st.nu)
                for j in range(m):
                    row[j] = (cb[i][j] + cw[i][j]) * dx[j]
                    row[m + j] = -cw[i][j] * dx[j]
                row[i] += dd
                row[idd] = 1.0
                A.append(row)
                b.append(cwj[i] * bend + cbr[i] + cwr[i] - (dl - dd * ql))
            else:
                row[i] = 1.0
                A.append(row)
                b.append(0.0)
        hrow_mean = [math.fsum(hrow[i][k] * dx[i] for i in sidx) / math.fsum(strip_w)
                     for k in range(n)]
        hc_mean = math.fsum(hc[i] * dx[i] for i in sidx) / math.fsum(strip_w)
        for i in range(m):                                   # (B) gap side
            if st.strip[i]:
                row = [(q_strip + k_fb) * v - k_fb * w for v, w in zip(hrow[i], hrow_mean)]
                row[m + i] += 1.0
                rhs = p_ref + q_strip * h_ref - (q_strip + k_fb) * hc[i] + k_fb * hc_mean
                if entry_dev is not None:
                    rhs += (k_fb * h_over_big_h + q_entry) * entry_dev[i]
                A.append(row)
                b.append(rhs)
            elif kiss and ks[i]:
                A.append(list(hrow[i]))
                b.append(-hc[i])
            else:
                row = [0.0] * n
                row[m + i] = 1.0
                A.append(row)
                b.append(0.0)
        row = [0.0] * n                                      # (C) work-roll balance
        for j in range(m):
            row[j], row[m + j] = -dx[j], dx[j]
        A.append(row)
        b.append(-bend)
        kind, val = mode[0], mode[1]                         # (D) held quantity
        if kind == 'centre_gauge':
            A.append(list(crow))
            b.append(val - cc)
        elif kind == 'screw_load':
            row = [0.0] * n
            for j in range(m):
                row[j] = 2 * dx[j]
            A.append(row)
            b.append(val + 2 * j_bur)
        elif kind == 'screw_position':
            s_pos, k_h = val
            row = [0.0] * n
            row[iy], row[idd] = 1.0, 1.0
            for j in range(m):
                row[j] = cbb[j] * dx[j] - 2 * dx[j] / k_h
            A.append(row)
            b.append(s_pos - 2 * j_bur / k_h)
        else:
            raise ValueError(kind)
        u = solve_dense(A, b)
        qn, sn = u[:m], u[m:2 * m]
        hn = [math.fsum(hrow[i][k] * u[k] for k in range(n)) + hc[i] for i in range(m)]
        gap_wb = [u[idd] + math.fsum((cb[i][j] + cw[i][j]) * qn[j] * dx[j]
                                     - cw[i][j] * sn[j] * dx[j] for j in range(m))
                  - cwj[i] * bend - cbr[i] - cwr[i] for i in range(m)]
        changed = False
        for i in range(m):
            if wb[i] and qn[i] < 0:
                wb[i], changed = False, True
            elif not wb[i] and st.wb_possible[i] and gap_wb[i] < 0:
                wb[i], changed = True, True
            if not st.strip[i] and kiss:
                if ks[i] and sn[i] < 0:
                    ks[i], changed = False, True
                elif not ks[i] and hn[i] < 0:
                    ks[i], changed = True, True
        scale = max(abs(v) for v in qn + sn) or 1.0
        err = max(abs(a_ - b_) for a_, b_ in zip(qn + sn, q + s)) / scale
        if relax < 1.0:
            qn = [max(0.0, (1 - relax) * a_ + relax * b_) if wb[i] else 0.0
                  for i, (a_, b_) in enumerate(zip(q, qn))]
            sn = [(1 - relax) * a_ + relax * b_ for a_, b_ in zip(s, sn)]
        q, s, h = qn, sn, hn
        Y, D = u[iy], u[idd]
        key = (tuple(wb), tuple(ks))
        if changed and key in seen:
            if relax == 1.0:
                relax, seen, damped = DAMPED_RELAXATION, set(), True   # one switch to damped steps
                continue
            status = 'ACTIVE_SET_CYCLING'
            break
        seen.add(key)
        if not changed and err < tol:
            if _residual(st, q, s, wb, ks, Y, D, cw, cb, cwj, bend, cbr, cwr, p_ref, q_strip,
                         h_ref, a_bite, k_fb, entry_dev, h_over_big_h, k_floor, q_entry)[0] <= res_tol:
                status = 'CONVERGED_WITH_DAMPED_STEPS' if damped else 'CONVERGED'
                break
    res, h_true = _residual(st, q, s, wb, ks, Y, D, cw, cb, cwj, bend, cbr, cwr, p_ref, q_strip,
                            h_ref, a_bite, k_fb, entry_dev, h_over_big_h, k_floor, q_entry)
    sidx = [i for i in range(m) if st.strip[i]]
    hbar = wmean([h_true[i] for i in sidx], strip_w)
    if status == 'NOT_CONVERGED_ITERATION_LIMIT' and res > res_tol:
        status = 'RESIDUAL_ABOVE_TOLERANCE'
    w1, w2 = even_weights(x[0], x[1])
    h_centre = w1 * h_true[0] + w2 * h_true[1]
    fs = 2 * math.fsum(s[i] * dx[i] for i in sidx)
    fk = 2 * math.fsum(s[i] * dx[i] for i in range(m) if not st.strip[i])
    kl = math.fsum(dx[i] for i in range(m) if not st.strip[i] and ks[i] and s[i] > 0)
    p_screw = 2 * math.fsum(q[i] * dx[i] for i in range(m)) - 2 * j_bur
    return {'status': status, 'iterations': it, 'residual': res, 'x': x, 'dx': dx,
            'q': q, 's': s, 'h': h_true, 'Y': Y, 'D': D, 'h_centre': h_centre,
            'h_mean': hbar, 'strip_force': fs, 'kiss_force': fk, 'kiss_length_each_side': kl,
            'screw_load': p_screw, 'wb': wb, 'ks': ks, 'bearing_axis': Y + D + math.fsum(
                cbb[j] * q[j] * dx[j] for j in range(m)), 'k_floor': k_floor}


def _residual(st, q, s, wb, ks, Y, D, cw, cb, cwj, bend, cbr, cwr, p_ref, q_strip, h_ref, a_bite,
              k_fb, entry_dev, h_over_big_h, k_floor, q_entry=0.0):
    """Nonlinear residual (exact approach, exact kiss patch width), scaled: gap rows by h_ref,
    strip rows by p_ref. Returns (max scaled residual, gap profile)."""
    m, x, dx = st.m, st.x, st.dx
    res = 0.0
    for i in range(m):
        if wb[i]:
            dl = foeppl(q[i], st.dw, st.db, st.e, st.nu)[0] if q[i] > 0 else 0.0
            r = (D + math.fsum((cb[i][j] + cw[i][j]) * q[j] * dx[j] - cw[i][j] * s[j] * dx[j]
                               for j in range(m)) - cwj[i] * bend - cbr[i] - cwr[i] + dl)
            res = max(res, abs(r) / h_ref)
    a_true = [a_bite if st.strip[j] else hertz_half_width(max(s[j], k_floor), st.dw, st.e,
                                                          st.nu) for j in range(m)]
    kmat = st.kernel_rows(a_true, x)
    h_true = [2 * (Y + math.fsum(cw[i][j] * (s[j] - q[j]) * dx[j] + kmat[i][j] * s[j]
                                 for j in range(m)) + cwj[i] * bend - cwr[i]) for i in range(m)]
    for i in range(m):
        if not st.strip[i] and ks[i]:
            res = max(res, abs(h_true[i]) / h_ref)
    sidx = [i for i in range(m) if st.strip[i]]
    w = [dx[i] for i in sidx]
    hbar = wmean([h_true[i] for i in sidx], w)
    for i in sidx:
        p = p_ref - q_strip * (h_true[i] - h_ref) - k_fb * (h_true[i] - hbar)
        if entry_dev is not None:
            p += (k_fb * h_over_big_h + q_entry) * entry_dev[i]
        res = max(res, abs(p - s[i]) / p_ref)
    return res, h_true


def screw_position_of(res, k_h):
    """S such that the screw-position row reproduces this state: bearing axis - P/K_h."""
    return res['bearing_axis'] - res['screw_load'] / k_h


def gauge_at(res, xq):
    return interp(res['x'], res['h'], xq)


def crown(res, width, edge_distance=0.025):
    return res['h_centre'] - gauge_at(res, width / 2 - edge_distance)


def i_units(res, st, xi=1.0):
    sidx = [i for i in range(st.m) if st.strip[i]]
    w = [st.dx[i] for i in sidx]
    h = [res['h'][i] for i in sidx]
    hb = wmean(h, w)
    eps = [-xi * (v - hb) / hb for v in h]
    eb = wmean(eps, w)
    return [st.x[i] for i in sidx], [1e5 * (e_ - eb) for e_ in eps], w


def parabola(amp, half):
    return lambda x: amp * (1 - (x / half) ** 2)
