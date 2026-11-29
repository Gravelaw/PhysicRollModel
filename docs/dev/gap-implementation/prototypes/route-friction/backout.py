"""The back-out the brief prescribes (prototype): scan, edge refinement, bracketed Illinois.

friction_from_force(solve, F_meas): solve(mu) -> force [N] or raises ValueError.
1. scan: 13 frictions geometric over [0.003, 0.3] (the identification bracket of
   band_process.IDENT_BRACKET);
2. the admissible run(s): points the model accepts; for a sign change of ln(F/F_meas) between
   adjacent accepted points, Illinois in ln mu to |F/F_meas - 1| <= 1e-6;
3. no sign change: refine the edge(s) of the accepted run on the side the force points to by
   bisection in ln mu (6 halvings), re-test; else report the reach (force at the edge) and why
   the model stops there.
"""
import math

BRACKET = (0.003, 0.3)
N_SCAN = 13
TOL = 1e-6
EDGE_HALVINGS = 6
MAX_ILLINOIS = 30


def _ev(solve, mu, cache):
    if mu not in cache:
        try:
            cache[mu] = ('ok', solve(mu))
        except ValueError as e:
            cache[mu] = ('rejected', str(e))
    return cache[mu]


def _illinois(f, a, fa, b, fb):
    side, n = 0, 0
    for n in range(1, MAX_ILLINOIS + 1):
        c = (a * fb - b * fa) / (fb - fa)
        fc = f(c)
        if fc is None:
            return None, n
        if abs(fc) <= TOL:
            return c, n
        if (fc > 0) == (fb > 0):
            b, fb = c, fc
            if side == 1:
                fa /= 2
            side = 1
        else:
            a, fa = c, fc
            if side == -1:
                fb /= 2
            side = -1
    return None, n


def friction_from_force(solve, F_meas):
    cache = {}
    lo, hi = (math.log(x) for x in BRACKET)
    xs = [lo + (hi - lo) * i / (N_SCAN - 1) for i in range(N_SCAN)]

    def g(x):
        k, v = _ev(solve, math.exp(x), cache)
        return math.log(v / F_meas) if k == 'ok' else None

    pts = [(x, g(x)) for x in xs]
    ok = [(x, v) for x, v in pts if v is not None]
    if not ok:
        return {'status': 'MODEL_REJECTS_THE_PASS', 'solves': len(cache)}

    def bracket_in(points):
        for (a, fa), (b, fb) in zip(points, points[1:]):
            if fa is not None and fb is not None and (fa == 0 or fa * fb < 0):
                return a, fa, b, fb
        return None

    def done(br):
        a, fa, b, fb = br
        if fa == 0:
            return {'status': 'FOUND', 'mu': math.exp(a), 'solves': len(cache)}
        x, _ = _illinois(g, a, fa, b, fb)
        if x is None:
            return {'status': 'NOT_CONVERGED', 'solves': len(cache)}
        return {'status': 'FOUND', 'mu': math.exp(x), 'solves': len(cache)}

    br = bracket_in(pts)
    if br:
        return done(br)
    # no sign change on the scan: the force points up (all below) or down (all above)
    want_up = all(v < 0 for _, v in ok)
    idx = [i for i, (x, v) in enumerate(pts) if v is not None]
    i_edge = max(idx) if want_up else min(idx)
    j = i_edge + (1 if want_up else -1)
    edge_x = pts[i_edge][0]
    if 0 <= j < len(pts):           # refine the edge towards the rejected neighbour
        a, b = pts[i_edge][0], pts[j][0]
        for _ in range(EDGE_HALVINGS):
            m = 0.5 * (a + b)
            gm = g(m)
            if gm is None:
                b = m
            else:
                if (gm > 0) if want_up else (gm < 0):
                    br = (a, g(a), m, gm) if want_up else (m, gm, a, g(a))
                    return done(br)
                a = m
        edge_x = a
    k, v = _ev(solve, math.exp(edge_x), cache)
    rej_reason = None
    if 0 <= j < len(pts):
        rej_reason = _ev(solve, math.exp(b), cache)[1]
    return {'status': 'ABOVE_MODEL_REACH' if want_up else 'BELOW_MODEL_REACH',
            'edge_mu': math.exp(edge_x), 'force_at_edge_n': v,
            'edge_is_bracket_end': not 0 <= j < len(pts), 'beyond_edge': rej_reason,
            'solves': len(cache)}
