"""SPEC26 a03: force AND forward slip logged -> friction and flow stress together. Per pass of
S1..F2: the Jacobian of (ln F, slip) in (ln mu, ln Y) at the entered point (central steps of
1 %), the movement of the pair for a 1 % force error and a 10 % relative slip error (linear),
the same from the repository's Newton (band_process._friction_and_flow_stress), and the
identity (exact force and slip give back mu and Y)."""
import json, math, sys, time
from p26common import *

case = demo_case()
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    mu0 = sub['pass']['friction_coefficient']
    s = Solver(sub, model, cache)
    st = s(mu0)
    F0, s0 = st['force_n'], st['forward_slip_fraction']
    h = 0.01
    a, b = s(mu0 * (1 - h)), s(mu0 * (1 + h))
    c, d = s(mu0, 1 - h), s(mu0, 1 + h)
    dl = math.log((1 + h) / (1 - h))
    J = [[math.log(b['force_n'] / a['force_n']) / dl, math.log(d['force_n'] / c['force_n']) / dl],
         [(b['forward_slip_fraction'] - a['forward_slip_fraction']) / dl,
          (d['forward_slip_fraction'] - c['forward_slip_fraction']) / dl]]
    det = J[0][0] * J[1][1] - J[0][1] * J[1][0]
    inv = [[J[1][1] / det, -J[0][1] / det], [-J[1][0] / det, J[0][0] / det]]

    def lin(dF, dS):
        return (inv[0][0] * dF + inv[0][1] * dS, inv[1][0] * dF + inv[1][1] * dS)
    # relative-scaled Jacobian (slip in ln) for a condition number
    Jr = [[J[0][0], J[0][1]], [J[1][0] / s0, J[1][1] / s0]]
    # 2x2 condition number (2-norm) via singular values
    import cmath
    aa = Jr[0][0]**2 + Jr[1][0]**2; bb = Jr[0][0]*Jr[0][1] + Jr[1][0]*Jr[1][1]
    cc = Jr[0][1]**2 + Jr[1][1]**2
    tr, dt = aa + cc, aa * cc - bb * bb
    l1 = tr / 2 + math.sqrt(max(tr * tr / 4 - dt, 0)); l2 = tr / 2 - math.sqrt(max(tr*tr/4 - dt, 0))
    cond = math.sqrt(l1 / l2) if l2 > 0 else None
    row = {'pass': name, 'model': model, 'force_kn': F0 / 1e3, 'slip': s0, 'J': J,
           'cond_relative': cond,
           'force_+1%': dict(zip(('dln_mu', 'dln_Y'), lin(0.01, 0.0))),
           'slip_+10%rel': dict(zip(('dln_mu', 'dln_Y'), lin(0.0, 0.1 * s0))),
           'slip_-10%rel': dict(zip(('dln_mu', 'dln_Y'), lin(0.0, -0.1 * s0)))}
    for key, fF, fS in (('newton_identity', 1.0, 1.0), ('newton_force_+1%', 1.01, 1.0),
                        ('newton_slip_+10%', 1.0, 1.1), ('newton_slip_-10%', 1.0, 0.9)):
        c2 = bd._BiteCache(sub); s2 = Solver(sub, model, c2)
        t0 = time.perf_counter()
        r = bproc._friction_and_flow_stress(bproc._Solver(s2), mu0 * 1.2,
                                            {'force': F0 * fF, 'slip': s0 * fS},
                                            {'slip': 0.01}, None)
        r['wall_s'] = round(time.perf_counter() - t0, 3)
        if r.get('friction_coefficient'):
            r['dln_mu'] = math.log(r['friction_coefficient'] / mu0)
            r['dln_Y'] = math.log(r['flow_stress_scale'])
        row[key] = r
    out.append(row)
    print(json.dumps(row, default=str)); sys.stdout.flush()
json.dump(out, open('a03_pair.json', 'w'), indent=1, default=str)
