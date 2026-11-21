"""Prototype: symmetric four-high roll stack by the slit-beam influence-function method,
with work-roll kiss outside the strip. Standard library only. Research scratch, not package code.

Half model, x in [0, Lw/2] from the mill centre, m elements of width dx. Upper half of the mill;
the strip mid-plane is a symmetry plane. Unknowns: q_i (work roll / backup roll line load, N/m),
s_i (gap-side line load: strip force inside the strip, kiss force outside), Yw0 (work-roll axis
position at the centre minus nominal radius), D0 (backup axis minus work axis minus radii, centre).

Equations (report section 1.1):
  beams   : cantilever-from-centre influence c(x_i, x_j) with bending and shear   [P3-JIA11 eq. 4-7]
  WR-BUR  : approach of axes, Foeppl form with diameters                           [P3-IHI09 eq. 14]
  WR-strip: half-space kernel 1/r minus 1/sqrt(r^2+d^2), d = D/e, uniform over
            the contact length (closed form derived here)                          [P3-OGA91 eq. 6]
  kiss    : same kernel over the Hertz width of two equal cylinders, gap = 0
  strip   : s_i = p(h_i) linearised, plus pointwise tension feedback
            K_fb*(h_i - mean h)                                                    [P3-IHI09 eq. 17]
"""
import math

E_ROLL, NU = 210e9, 0.3


def solve(a, b):
    n = len(b)
    a = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[piv][c]) < 1e-300:
            raise ValueError('singular')
        a[c], a[piv] = a[piv], a[c]
        pc = a[c]
        inv = 1.0 / pc[c]
        for r in range(c + 1, n):
            row = a[r]
            f = row[c] * inv
            if f:
                for k in range(c, n + 1):
                    row[k] -= f * pc[k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        row = a[r]
        x[r] = (row[n] - sum(row[k] * x[k] for k in range(r + 1, n))) / row[r]
    return x


def cant(xi, xj, ei, shear):
    """Deflection at xi of a cantilever clamped at 0, unit force at xj; shear = kappa/(G*A)."""
    lo, hi = (xj, xi) if xi >= xj else (xi, xj)
    return lo * lo * (3 * hi - lo) / (6 * ei) + shear * lo


def _f(a, s):
    if s == 0:
        return 0.0
    t = abs(s)
    v = 2 * (a * math.asinh(t / a) + t * math.asinh(a / t))
    return v if s > 0 else -v


def kern(a, d, s1, s2, e=E_ROLL, nu=NU):
    """Surface displacement on the contact centre line, relative to depth d, per unit LINE load
    spread uniformly over the rolling-direction length 2a, patch s in [s1, s2] (axial offsets)."""
    v = _f(a, s2) - _f(a, s1) - 2 * a * (math.asinh(s2 / d) - math.asinh(s1 / d))
    return (1 - nu * nu) / (math.pi * e) * v / (2 * a)


def foeppl(q, d1, d2, e=E_ROLL, nu=NU):
    """Approach of two parallel cylinders (diameters d1, d2) under line load q, and derivative."""
    q = max(q, 1.0)
    r1, r2 = d1 / 2, d2 / 2
    c = 2 * (1 - nu * nu) / (math.pi * e)
    b2 = 8 * (1 - nu * nu) * q * r1 * r2 / (math.pi * e * (r1 + r2))
    lg = math.log(4 * d1 * d2 / b2)
    return c * q * (2 / 3 + lg), c * (2 / 3 + lg - 1.0)


class Mill:
    def __init__(self, dw, db, lw, lb, ls, lj, m=75, e=E_ROLL, nu=NU, shear_factor=4 / 3):
        self.dw, self.db, self.lw, self.lb, self.ls, self.lj = dw, db, lw, lb, ls, lj
        self.m, self.dx = m, lw / 2 / m
        self.x = [(i + 0.5) * self.dx for i in range(m)]
        self.e, self.nu = e, nu
        g = e / (2 * (1 + nu))
        self.eiw, self.eib = e * math.pi * dw ** 4 / 64, e * math.pi * db ** 4 / 64
        self.shw = shear_factor / (g * math.pi * dw * dw / 4)
        self.shb = shear_factor / (g * math.pi * db * db / 4)
        x = self.x
        self.cw = [[cant(xi, xj, self.eiw, self.shw) for xj in x] for xi in x]
        self.cwj = [cant(xi, lj / 2, self.eiw, self.shw) for xi in x]
        self.cb = [[cant(xi, xj, self.eib, self.shb) - cant(xi, ls / 2, self.eib, self.shb)
                    for xj in x] for xi in x]
        self.nb = sum(1 for xi in x if xi < lb / 2)      # elements under the backup barrel


def run(mill, width, load_total=None, law=None, bend=0.0, a_bite=1.2e-3, kfb=0.0,
        wr_camber=None, bur_camber=None, kiss=True, gauge_centre=None, rigid_beams=False,
        entry_dev=None, h_over_big_h=1.0, iters=60, verbose=False, rel=0.6):
    """law(h) -> (p, -dp/dh) per unit width. wr_camber[i]: radius deviation of the work roll.
    load_total: total force on the screws (N); or gauge_centre: exit gauge at the centre (m).
    bend: bending force per chock (N), positive opens the gap at the edges.
    entry_dev[i]: entry thickness deviation from its mean (m), for the tension feedback."""
    m, dx, x = mill.m, mill.dx, mill.x
    ns = sum(1 for xi in x if xi < width / 2)
    cwr = wr_camber or [0.0] * m
    cbr = bur_camber or [0.0] * m
    d = mill.dw / math.e
    n = 2 * m + 2
    iy, idd = 2 * m, 2 * m + 1
    q = [(load_total or 1e6) / mill.lb] * m
    s = [0.0] * m
    h = [gauge_centre or 30e-6] * m
    wb = [i < mill.nb for i in range(m)]
    ks = [False] * m
    cw = [[0.0] * m for _ in range(m)] if rigid_beams else mill.cw
    cwj = [0.0] * m if rigid_beams else mill.cwj
    cb = [[0.0] * m for _ in range(m)] if rigid_beams else mill.cb
    for it in range(iters):
        # half-width of each gap-side patch: bite half-length in the strip, Hertz outside
        ah = []
        for i in range(m):
            if i < ns:
                ah.append(a_bite(s[i], h[i]) if callable(a_bite) else a_bite)
            else:
                kk = max(s[i], 1e3)
                ah.append(math.sqrt(4 * kk * (mill.dw / 2) * (1 - NU * NU) / (math.pi * mill.e)))
        kmat = [[kern(ah[j], d, x[i] - x[j] - dx / 2, x[i] - x[j] + dx / 2, mill.e)
                 + kern(ah[j], d, x[i] + x[j] - dx / 2, x[i] + x[j] + dx / 2, mill.e)
                 for j in range(m)] for i in range(m)]
        # h_i = 2*(Yw0 + sum_j cw_ij (s_j - q_j) dx + cwj_i*J - camber_i + sum_j K_ij s_j)
        ah_rows, ah_const = [], []
        for i in range(m):
            row = [0.0] * n
            for j in range(m):
                row[j] = -2 * cw[i][j] * dx
                row[m + j] = 2 * (cw[i][j] * dx + kmat[i][j])
            row[iy] = 2.0
            ah_rows.append(row)
            ah_const.append(2 * (cwj[i] * bend - cwr[i]))
        a_, b_ = [], []
        for i in range(m):                      # A) work roll / backup roll
            row = [0.0] * n
            if wb[i]:
                dl, dd = foeppl(q[i], mill.dw, mill.db, mill.e)
                for j in range(m):
                    row[j] = (cb[i][j] + cw[i][j]) * dx
                    row[m + j] = -cw[i][j] * dx
                row[i] += dd
                row[idd] = 1.0
                a_.append(row)
                b_.append(cwj[i] * bend + cbr[i] + cwr[i] - (dl - dd * q[i]))
            else:
                row[i] = 1.0
                a_.append(row)
                b_.append(0.0)
        strip_rows = []
        for i in range(m):                      # B) gap side
            if i < ns:
                p0, qs = law(h[i])
                row = [(qs + kfb) * v for v in ah_rows[i]]
                row[m + i] += 1.0
                rhs = p0 + qs * h[i] - (qs + kfb) * ah_const[i]
                if entry_dev:
                    rhs += kfb * entry_dev[i] * h_over_big_h
                strip_rows.append(len(a_))
                a_.append(row)
                b_.append(rhs)
            elif kiss and ks[i]:
                a_.append(ah_rows[i][:])
                b_.append(-ah_const[i])
            else:
                row = [0.0] * n
                row[m + i] = 1.0
                a_.append(row)
                b_.append(0.0)
        if kfb:                                 # feedback acts on h - mean(h) over the strip
            mean_row = [sum(ah_rows[i][k] for i in range(ns)) / ns for k in range(n)]
            mean_c = sum(ah_const[i] for i in range(ns)) / ns
            for r in strip_rows:
                a_[r] = [v - kfb * w for v, w in zip(a_[r], mean_row)]
                b_[r] += kfb * mean_c
        row = [0.0] * n                         # C) work-roll equilibrium
        for j in range(m):
            row[j], row[m + j] = -dx, dx
        a_.append(row)
        b_.append(-bend)
        row = [0.0] * n                         # D) load or gauge
        if gauge_centre is None:
            for j in range(m):
                row[j] = dx
            a_.append(row)
            b_.append(load_total / 2)
        else:
            a_.append(ah_rows[0][:])
            b_.append(gauge_centre - ah_const[0])
        u = solve(a_, b_)
        qn, sn = u[:m], u[m:2 * m]
        hn = [sum(ah_rows[i][k] * u[k] for k in range(n)) + ah_const[i] for i in range(m)]
        gap_wb = [u[idd] + sum((cb[i][j] + cw[i][j]) * qn[j] * dx - cw[i][j] * sn[j] * dx
                               for j in range(m)) - cwj[i] * bend - cbr[i] - cwr[i]
                  for i in range(m)]
        changed = False
        for i in range(m):
            if wb[i] and qn[i] < 0:
                wb[i], changed = False, True
            elif not wb[i] and i < mill.nb and gap_wb[i] < -1e-12:
                wb[i], changed = True, True
            if i >= ns and kiss:
                if ks[i] and sn[i] < 0:
                    ks[i], changed = False, True
                elif not ks[i] and hn[i] < -1e-12:
                    ks[i], changed = True, True
        err = max(abs(a - b) for a, b in zip(qn + sn, q + s)) / max(1.0, max(qn))
        q = [max(0.0, (1 - rel) * a + rel * b) for a, b in zip(q, qn)]
        s = [(1 - rel) * a + rel * b for a, b in zip(s, sn)]
        h = [(1 - rel) * a + rel * b for a, b in zip(h, hn)]
        if verbose:
            print(it, f'{err:.2e}', changed)
        if err < 1e-7 and not changed:
            break
    fs = 2 * sum(s[:ns]) * dx
    fk = 2 * sum(v for v in s[ns:] if v > 0) * dx
    nk = sum(1 for i in range(ns, m) if ks[i] and s[i] > 0)
    return {'x': x, 'q': q, 's': s, 'h': h, 'ns': ns, 'strip_force': fs, 'kiss_force': fk,
            'kiss_length_each_side': nk * dx, 'screw_load': 2 * sum(q) * dx, 'iters': it + 1,
            'converged': err < 1e-7 and not changed}


def linear_law(p_bar, h0, q_strip):
    return lambda h: (p_bar - q_strip * (h - h0), q_strip)


def crown(mill, amp):
    """Parabolic radius camber: +amp at the centre, 0 at the barrel end."""
    half = mill.lw / 2
    return [amp * (1 - (xi / half) ** 2) for xi in mill.x]


def gauss(mill, x0, fwhm, peak):
    sg = fwhm / 2.3548
    return [peak * math.exp(-0.5 * ((xi - x0) / sg) ** 2) for xi in mill.x]
