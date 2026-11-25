"""Phase 4b planner prototype b02: law forms fitted to the friction backed out by b01 (from slip,
and from force), and the cross-prediction: friction from one measured signal, the other signal
predicted through the law. Post-processing of b01_T*.json plus forward solves with the fitted
plateau-plus-exponential law. usage: PYTHONPATH=<worktree> python3 b02_law_fits.py"""
import json, math, sys
sys.path.insert(0, '.')
from b01_boe20_backout import TESTS, state, W

def linfit(xs, ys):
    n = len(xs); mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b

def rms_rel(ys, fs):
    return math.sqrt(sum(((f - y) / y) ** 2 for y, f in zip(ys, fs)) / len(ys))

def fit_exp(vs, ys):
    best = None; v0 = 5.0
    while v0 < 3000.0:
        xs = [math.exp(-v / v0) for v in vs]
        c, a = linfit(xs, ys)
        e = rms_rel(ys, [c + a * x for x in xs])
        if best is None or e < best[0]: best = (e, v0, c, a)
        v0 *= 1.02
    return best

def fit_pow(vs, ys):
    c, b = linfit([math.log(v) for v in vs], [math.log(y) for y in ys])
    return rms_rel(ys, [math.exp(c + b * math.log(v)) for v in vs]), math.exp(c), -b

res = {}
for tag in ('T0', 'T100'):
    d = json.load(open(f'b01_{tag}.json'))
    for key, rows in d.items():
        name = key.split('_', 1)[1]
        mat, tab = TESTS[name]
        t_pa = float(tag[1:]) * 1e6
        for src in ('mu_from_slip', 'mu_from_force'):
            pts = [(r['v_m_min'], r[src]) for r in rows if r.get(src)]
            if len(pts) < 4:
                print(f'{tag} {name} {src}: only {len(pts)} points; no fit'); continue
            vs, mus = [p[0] for p in pts], [p[1] for p in pts]
            e1, v0, c, a = fit_exp(vs, mus)
            e2, a2, n2 = fit_pow(vs, mus)
            line = (f'{tag} {name} {src}: n={len(pts)} mu {mus[0]:.4f}->{mus[-1]:.4f} | exp mu={c:.4f}+{a:.4f}exp(-v/{v0:.0f}) '
                    f'rms {100*e1:.1f}% | power {a2:.4f} v^-{n2:.3f} rms {100*e2:.1f}%')
            # cross prediction through the exp law: friction from slip -> force; from force -> slip
            other = 'force' if src == 'mu_from_slip' else 'slip'
            pred, meas = [], []
            for v, fw, slip in tab:
                mu = c + a * math.exp(-v / v0)
                try:
                    st, _ = state(mat, mu, t_pa)
                except ValueError as exc:
                    continue
                if other == 'force':
                    pred.append(st['separating_force_n'] / W / 1e3); meas.append(fw)
                else:
                    pred.append(st['forward_slip_fraction'] * 100); meas.append(slip)
            if pred:
                rat = [p / m for p, m in zip(pred, meas)]
                trend_m = meas[-1] / meas[0]; trend_p = pred[-1] / pred[0]
                line += (f' || {other} via exp law: n={len(pred)} ratio {min(rat):.3f}-{max(rat):.3f}, rms {100*rms_rel(meas, pred):.1f}%;'
                         f' change first->last measured {100*(trend_m-1):+.1f}% model {100*(trend_p-1):+.1f}%')
            print(line, flush=True)
            res[f'{tag}_{name}_{src}'] = dict(v0_m_min=v0, c=c, a=a, rms_exp=e1, rms_pow=e2, n_pow=n2)
json.dump(res, open('b02_law_fits.json', 'w'), indent=1)
