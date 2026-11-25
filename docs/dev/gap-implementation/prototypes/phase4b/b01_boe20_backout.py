"""Phase 4b planner prototype b01: TR-BOE20 (steel pilot mill) through the repository's sheet
roll gap (slab + Hitchcock fixed point, chatter._converged_bite). Per test and speed:
(1) friction backed out from the measured forward slip, then force and torque at that friction;
(2) friction backed out from the measured force, then slip at that friction.
Assumed inputs (not in the repository's transcription): tensions (three levels), mean flow
stress from the printed hardening law with zero prior strain, roll E 210 GPa nu 0.3, width 0.1 m.
usage: PYTHONPATH=<worktree> python3 b01_boe20_backout.py [tension_mpa ...]
"""
import math, sys, json, time
from physicroll import chatter

T5B = [(22.5, 10713, 8.69), (47.6, 9836, 7.75), (98.0, 8801, 6.69), (197.5, 7655, 5.31),
       (297.8, 7372, 4.56), (398.8, 7172, 3.97), (498.2, 7061, 3.59)]
T10B = [(22.4, 8768, 7.84), (47.5, 7885, 6.59), (97.4, 7034, 4.93), (197.8, 6587, 3.18),
        (297.8, 6555, 2.62), (397.9, 6679, 2.65), (498.7, 6756, 2.69)]
T6 = [(22.7, 6138, 4.29), (47.5, 6361, 4.24), (97.7, 6566, 3.73), (197.8, 6767, 3.59),
      (298.3, 6816, 3.39), (398.6, 6885, 3.39)]
T11 = [(22.2, 5977, 3.52), (47.4, 6170, 3.32), (97.2, 6380, 2.84), (197.7, 6555, 2.46),
       (298.4, 6636, 2.47)]
R = 0.391 / 2
def mean_flow(A, B, n, h0, h1):
    e1 = 2 / math.sqrt(3) * math.log(h0 / h1)
    return (A + B * e1 ** n / (n + 1)) * 1e6
S2 = dict(h0=0.75e-3, h1=0.578e-3, Y=mean_flow(776, 147, 1.52, 0.75e-3, 0.578e-3))
S1 = dict(h0=2.8e-3, h1=2.16e-3, Y=mean_flow(263, 338, 0.356, 2.8e-3, 2.16e-3))
TESTS = {'5B': (S2, T5B), '10B': (S2, T10B), '6': (S1, T6), '11': (S1, T11)}
W = 0.1
COMP = 16 * (1 - 0.3 ** 2) / (math.pi * 210e9)

def state(mat, mu, t_pa, cells=256):
    p = chatter.BitePass(mat['h0'], mat['h1'], W, R, mat['Y'], mu, t_pa, t_pa)
    res, ratio = chatter._converged_bite(p, mat['h1'], mat['h0'], t_pa, t_pa, cells, COMP, 3.0)
    return res, ratio

def solve_mu(f, target, lo=0.005, hi=0.29):
    """bisection on mu for f(mu) = target (f increasing)."""
    flo = fhi = None
    try: flo = f(lo) - target
    except ValueError: pass
    try: fhi = f(hi) - target
    except ValueError: pass
    a, b = lo, hi
    # shrink hi until it solves
    while fhi is None and b > a:
        b *= 0.9
        try: fhi = f(b) - target
        except ValueError: fhi = None
    while flo is None and a < b:
        a *= 1.2
        try: flo = f(a) - target
        except ValueError: flo = None
    if flo is None or fhi is None or flo * fhi > 0:
        return None, (a, b, flo, fhi)
    for _ in range(60):
        m = 0.5 * (a + b)
        try: fm = f(m) - target
        except ValueError: return None, ('fail at', m)
        if fm * flo <= 0: b, fhi = m, fm
        else: a, flo = m, fm
        if b - a < 1e-7: break
    return 0.5 * (a + b), None

def main():
    tens = [float(x) for x in sys.argv[1:]] or [0.0, 50.0, 150.0]
    out = {}
    t0 = time.time()
    for t_mpa in tens:
        t_pa = t_mpa * 1e6
        for name, (mat, tab) in TESTS.items():
            rows = []
            for v, fw, slip in tab:
                r = {'v_m_min': v, 'force_n_mm': fw, 'slip_pct': slip}
                mu_s, err = solve_mu(lambda mu: state(mat, mu, t_pa)[0]['forward_slip_fraction'], slip / 100)
                r['mu_from_slip'] = mu_s
                if mu_s:
                    st, ratio = state(mat, mu_s, t_pa)
                    r['force_at_mu_slip_n_mm'] = st['separating_force_n'] / W / 1e3
                    r['force_ratio'] = r['force_at_mu_slip_n_mm'] / fw
                    r['torque_per_roll_nm_per_mm'] = st['torque_per_work_roll_nm'] / W / 1e3
                    r['radius_ratio'] = ratio
                else:
                    r['mu_from_slip_err'] = str(err)
                mu_f, err = solve_mu(lambda mu: state(mat, mu, t_pa)[0]['separating_force_n'] / W / 1e3, fw)
                r['mu_from_force'] = mu_f
                if mu_f:
                    st, ratio = state(mat, mu_f, t_pa)
                    r['slip_at_mu_force_pct'] = st['forward_slip_fraction'] * 100
                    r['slip_ratio'] = r['slip_at_mu_force_pct'] / slip
                    r['radius_ratio_force'] = ratio
                else:
                    r['mu_from_force_err'] = str(err)
                rows.append(r)
            out[f'T{t_mpa:g}_{name}'] = rows
            print(f'tension {t_mpa:g} MPa test {name} Y {mat["Y"]/1e6:.0f} MPa')
            for r in rows:
                print('  v %6.1f F %6d slip %5.2f | mu_slip %s F_pred %s ratio %s R\'/R %s | mu_force %s slip_pred %s ratio %s' % (
                    r['v_m_min'], r['force_n_mm'], r['slip_pct'],
                    f"{r['mu_from_slip']:.4f}" if r.get('mu_from_slip') else 'none',
                    f"{r.get('force_at_mu_slip_n_mm', 0):.0f}", f"{r.get('force_ratio', 0):.3f}",
                    f"{r.get('radius_ratio', 0):.3f}",
                    f"{r['mu_from_force']:.4f}" if r.get('mu_from_force') else 'none',
                    f"{r.get('slip_at_mu_force_pct', 0):.2f}", f"{r.get('slip_ratio', 0):.3f}"), flush=True)
    print('wall', round(time.time() - t0, 1))
    json.dump(out, open(__file__.replace('.py', '.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
