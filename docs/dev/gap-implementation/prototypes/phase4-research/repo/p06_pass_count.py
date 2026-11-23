"""Pass count as a search: stock gauge -> product gauge on the mill of the mill-data scenario.

Smallest calculation: the engine's nominal roll-gap states (sheet model, else experimental
mattress model), the mill-limit rule check of mill_limits, and the two recipe rules.
NOT a prediction: nothing here is compared with a mill; the limits are a synthetic record.

Stated rules
  R1 flow stress   : mean flow stress of a pass from its exit gauge, linear in ln(exit gauge)
                     through the values the scenario supplies (135 um 150 MPa, 85 um 160, 50 um
                     168, 30 um 175, 18 um 180, 12 um 185), held constant outside; times kY.
  R2 friction      : one coefficient for every pass (0.03 in the scenario).
  R3 tensions      : entry 0.20*Y and exit 0.23*Y (the scenario's ratios on the case pass),
                     each lowered to the reel's maximum force of the limit record. The reel
                     MINIMUM is reported, not enforced.
  R4 speed         : exit speed 13 m/s, 10 m/s when the exit gauge is below 20 um (scenario).
  R5 reduction     : greedy from the stock: every pass takes the largest reduction not above
                     r_cap that meets every hard constraint; the last pass takes what is left.
Hard constraints per pass
  C1 a roll-gap model runs (its domain: 2 to 65 % reduction, exit gauge 8 um or more)
  C2 separating force <= max_separating_force_n
  C3 motor power <= main_drive_power_curve (drive efficiency 1: losses not included)
  C4 roll surface speed <= max_roll_surface_speed_m_s
  C5 strip exit temperature <= 363.15 K (recipe rule 1: the battery-foil 90 C statement, with
     the strip exit temperature as the winding temperature, an upper bound) [optional]
  C6 force per width <= 2.3 kN/mm when the exit gauge is below 20 um (the engine's credibility
     range for an extended-domain mattress bite; a model limit, not a mill limit) [optional]
Recipe rule 2 (pinholes) is an acceptance limit at the final gauge; it constrains nothing the
models compute and is printed with the result.
usage: python3 p06_pass_count.py [quick]
"""
import copy, json, math, os, sys, time
from p4common import base_case, load, OUT
from p4bite import Mill
from physicroll import mill_limits as ml, recipe_rules

Y_TABLE = [(135e-6, 150e6), (85e-6, 160e6), (50e-6, 168e6), (30e-6, 175e6), (18e-6, 180e6), (12e-6, 185e6)]
T_COIL_LIMIT_K = 363.15
CRED_MAX_N_M = 2.3e6


def flow_stress(h_exit, k_y=1.0):
    pts = sorted(Y_TABLE)
    if h_exit <= pts[0][0]:
        return pts[0][1] * k_y
    if h_exit >= pts[-1][0]:
        return pts[-1][1] * k_y
    for (ha, ya), (hb, yb) in zip(pts, pts[1:]):
        if ha <= h_exit <= hb:
            t = math.log(h_exit / ha) / math.log(hb / ha)
            return (ya + t * (yb - ya)) * k_y
    raise ValueError


class Search:
    def __init__(self, mu=0.03, k_y=1.0, r_cap=0.60, use_temperature=True, use_credibility=True,
                 radius=None, fe=0.20, fx=0.23):
        case = base_case('F1', ())
        if radius is not None:
            case['pass']['work_roll_radius_m'] = radius
        self.m = Mill(case)
        self.lim = self.m.case['mill_limits']
        self.mu, self.k_y, self.r_cap = mu, k_y, r_cap
        self.use_t, self.use_c, self.fe, self.fx = use_temperature, use_credibility, fe, fx
        self.w = self.m.p['width_m']
        self.memo = {}

    def pass_inputs(self, h0, h1):
        y = flow_stress(h1, self.k_y)
        # (1 - 1e-9): a tension capped at the reel maximum must not read as above it by rounding
        te = min(self.fe * y, (1 - 1e-9) * self.lim['entry_reel_tension_range_n'][1] / (self.w * h0))
        tx = min(self.fx * y, (1 - 1e-9) * self.lim['exit_reel_tension_range_n'][1] / (self.w * h1))
        return {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'mean_flow_stress_pa': y,
                'friction_coefficient': self.mu, 'entry_tension_pa': te, 'exit_tension_pa': tx,
                'exit_speed_m_s': 10.0 if h1 < 20e-6 else 13.0}

    def evaluate(self, h0, h1):
        key = (round(h0, 12), round(h1, 12))
        if key in self.memo:
            return self.memo[key]
        s = self.pass_inputs(h0, h1)
        out = {'inputs': s, 'reduction': 1 - h1 / h0, 'violations': [], 'reported': []}
        try:
            st = self.m.state(s)
        except ValueError as exc:
            out['violations'].append('C1 no roll-gap model runs: ' + str(exc)[:160])
            self.memo[key] = out
            return out
        q, flags = self.m.quantities(s, st)
        checks = ml.pass_checks(self.lim, q, None, (q['torque_per_work_roll_nm'] or 0) < 0)
        heat = self.m.heating(s, st, q)
        out.update(model=st['model'], force_n=st['force_n'], force_per_width_n_m=st['force_n'] / self.w,
                   slip=st['forward_slip_fraction'], motor_power_w=q['motor_power_w'],
                   roll_speed_m_s=q['roll_surface_speed_m_s'],
                   exit_temperature_k=heat['exit_temperature_k'],
                   entry_reel_n=q['entry_reel_tension_n'], exit_reel_n=q['exit_reel_tension_n'],
                   margins={})
        for c in checks:
            name = c['quantity'] + '.' + c['check']
            if c.get('margin_fraction') is not None:
                out['margins'][name] = c['margin_fraction']
            if c['status'] in ml.NOT_MET:
                if c['check'] == 'minimum':
                    out['reported'].append(f'{name} not met (margin {c["margin_fraction"]:+.2f})')
                else:
                    out['violations'].append(f'{"C2" if "force" in name else "C3" if "power" in name else "C4" if "speed" in name else "C-reel"} {name} (margin {c["margin_fraction"]:+.3f})')
        out['margins']['strip_exit_temperature_vs_363K'] = (T_COIL_LIMIT_K - heat['exit_temperature_k']) / (T_COIL_LIMIT_K - self.m.trib['strip_entry_temperature_k'])
        if self.use_t and heat['exit_temperature_k'] > T_COIL_LIMIT_K:
            out['violations'].append(f'C5 strip exit temperature {heat["exit_temperature_k"]:.1f} K above 363.15 K')
        if h1 < 20e-6 and heat['exit_temperature_k'] > 353.15:
            out['reported'].append(f'strip exit temperature {heat["exit_temperature_k"] - 273.15:.1f} C above the published 80 C for a coil leaving the final pass')
        if h1 < 20e-6:
            out['margins']['force_per_width_vs_2.3kN_mm'] = 1 - out['force_per_width_n_m'] / CRED_MAX_N_M
            if out['force_per_width_n_m'] < 0.9e6:
                out['reported'].append('force per width below 0.9 kN/mm (credibility range)')
            if self.use_c and out['force_per_width_n_m'] > CRED_MAX_N_M:
                out['violations'].append(f'C6 force per width {out["force_per_width_n_m"]/1e6:.2f} kN/mm above 2.3 kN/mm (model not credible)')
        self.memo[key] = out
        return out

    def max_reduction(self, h0, h_target):
        """Largest feasible reduction from h0 (not beyond the target): a scan of 30 reductions
        from the cap down to 2 % (feasibility need not be monotone: a roll-gap model can reject
        a pass on either side), then a bisection between the largest feasible scan value and
        the infeasible one above it. Returns (h1, row, what decided)."""
        r_goal = 1 - h_target / h0
        r_hi = min(self.r_cap, r_goal)
        top = self.evaluate(h0, h0 * (1 - r_hi))
        if not top['violations']:
            return h0 * (1 - r_hi), top, ('target reached' if r_hi == r_goal else f'r_cap {self.r_cap:.2f} (reduction rule)')
        n = 30
        grid = [r_hi - (r_hi - 0.02) * i / n for i in range(1, n + 1)] if r_hi > 0.02 else []
        lo, hi = None, r_hi
        for r in grid:
            if not self.evaluate(h0, h0 * (1 - r))['violations']:
                lo = r
                break
            hi = r
        if lo is None:
            reasons = sorted({self.evaluate(h0, h0 * (1 - r))['violations'][0][:70] for r in [r_hi] + grid})
            return None, top, 'no reduction between 2 % and the cap is feasible: ' + ' | '.join(reasons)
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if self.evaluate(h0, h0 * (1 - mid))['violations']:
                hi = mid
            else:
                lo = mid
        below, above = self.evaluate(h0, h0 * (1 - lo)), self.evaluate(h0, h0 * (1 - hi))
        why = above['violations'][0]
        if above.get('model') and above.get('model') != below.get('model'):
            why += (f' [the roll-gap model changes at this reduction: {below.get("model")} below '
                    f'({below["exit_temperature_k"]:.1f} K, {below["force_per_width_n_m"]/1e6:.2f} kN/mm), '
                    f'{above.get("model")} above ({above["exit_temperature_k"]:.1f} K, '
                    f'{above["force_per_width_n_m"]/1e6:.2f} kN/mm)]')
        return h0 * (1 - lo), below, why

    def greedy(self, h_stock, h_target, max_passes=12):
        h, rows = h_stock, []
        while h > h_target * (1 + 1e-9) and len(rows) < max_passes:
            h1, row, binding = self.max_reduction(h, h_target)
            if h1 is None:
                rows.append({'entry_m': h, 'exit_m': None, 'binding': binding, 'status': 'NO_FEASIBLE_REDUCTION'})
                return rows, 'STOPPED_NO_FEASIBLE_REDUCTION'
            rows.append(dict(row, entry_m=h, exit_m=h1, binding=binding))
            h = h1
        return rows, ('REACHED' if h <= h_target * (1 + 1e-9) else 'MAX_PASSES')

    def balanced(self, h_stock, h_target, n):
        ratio = (h_target / h_stock) ** (1.0 / n)
        return [dict(self.evaluate(h_stock * ratio ** i, h_stock * ratio ** (i + 1)),
                     entry_m=h_stock * ratio ** i, exit_m=h_stock * ratio ** (i + 1)) for i in range(n)]


def show(rows):
    for i, r in enumerate(rows, 1):
        if r.get('exit_m') is None:
            print(f'   pass {i}: from {r["entry_m"]*1e6:7.1f} um: no feasible reduction ({r["binding"]})')
            continue
        mg = r.get('margins', {})
        tight = min(((v, k) for k, v in mg.items() if not k.endswith('.minimum')), default=(None, None))
        print(f'   pass {i}: {r["entry_m"]*1e6:7.1f} -> {r["exit_m"]*1e6:6.1f} um  r {r["reduction"]*100:5.1f} %  {r.get("model","-")[:9]:9s} '
              f'F {r.get("force_n",0)/1e3:7.0f} kN ({r.get("force_per_width_n_m",0)/1e6:4.2f} kN/mm)  P {r.get("motor_power_w",0)/1e3:5.0f} kW  '
              f'T_exit {r.get("exit_temperature_k",0)-273.15:5.1f} C  te/tx {r["inputs"]["entry_tension_pa"]/1e6:4.1f}/{r["inputs"]["exit_tension_pa"]/1e6:4.1f} MPa  '
              f'tightest {tight[1]} {tight[0]:+.2f}' + (f'  | decided by: {r["binding"]}' if 'binding' in r else '')
              + (f'  | violations: {r["violations"]}' if r.get('violations') else '') + (f'  | reported: {r["reported"]}' if r.get('reported') else ''))


def main():
    quick = 'quick' in sys.argv
    res = {}
    t0 = time.time()
    H_STOCK = 260e-6
    for target in (18e-6, 12e-6):
        print(f'\n=== stock {H_STOCK*1e6:.0f} um -> product {target*1e6:.0f} um; base assumptions (mu 0.03, kY 1, r_cap 0.60, all constraints)')
        s = Search()
        rows, status = s.greedy(H_STOCK, target)
        print('  greedy:', status, len(rows), 'passes; roll-gap solves so far', s.m.solves)
        show(rows)
        res[f'base_{target*1e6:.0f}um'] = {'status': status, 'passes': rows}
        if status == 'REACHED':
            bal = s.balanced(H_STOCK, target, len(rows))
            print(f'  balanced ({len(rows)} equal reductions):')
            show(bal)
            res[f'balanced_{target*1e6:.0f}um'] = bal
            if len(rows) > 1:
                bal2 = s.balanced(H_STOCK, target, len(rows) - 1)
                print(f'  one pass fewer ({len(rows)-1} equal reductions), to show what fails:')
                show(bal2)
                res[f'one_fewer_{target*1e6:.0f}um'] = bal2
    # the scenario's own schedule through the same checks
    print('\n=== the schedule of the mill-data scenario through the same checks (its own tensions, speeds, flow stresses)')
    s = Search()
    sc = load()['schedule']
    rows = []
    for row in sc:
        inp = {k: row[k] for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa', 'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s')}
        s.pass_inputs = lambda h0, h1, inp=inp: inp
        s.memo = {}
        r = dict(s.evaluate(inp['entry_thickness_m'], inp['exit_thickness_m']), entry_m=inp['entry_thickness_m'], exit_m=inp['exit_thickness_m'], label=row['label'])
        rows.append(r)
    show(rows)
    res['scenario_schedule'] = rows
    # sensitivity of the count
    print('\n=== pass count against the assumptions (260 -> 18 um and 260 -> 12 um)')
    grid = []
    mus = (0.02, 0.03, 0.04, 0.05) if not quick else (0.03, 0.04)
    kys = (0.9, 1.0, 1.1, 1.2) if not quick else (1.0, 1.2)
    variants = [dict(mu=mu, k_y=ky) for mu in mus for ky in kys]
    variants += [dict(r_cap=0.5), dict(r_cap=0.65), dict(use_temperature=False), dict(use_credibility=False),
                 dict(use_temperature=False, use_credibility=False), dict(radius=0.115), dict(radius=0.14),
                 dict(fe=0.10, fx=0.115), dict(fe=0.30, fx=0.345)]
    for kw in variants:
        line = {'assumptions': kw}
        for target in (18e-6, 12e-6):
            s = Search(**kw)
            rows, status = s.greedy(H_STOCK, target)
            line[f'{target*1e6:.0f}um'] = {
                'status': status, 'passes': len(rows),
                'gauges_um': [round(H_STOCK * 1e6, 1)] + [round(r['exit_m'] * 1e6, 1) if r.get('exit_m') else None for r in rows],
                'binding': [r.get('binding', '')[:330] for r in rows]}
        grid.append(line)
        print(json.dumps(line), flush=True)
    res['sensitivity'] = grid
    res['seconds'] = time.time() - t0
    res['roll_gap_solves_last_search'] = s.m.solves
    json.dump(res, open(os.path.join(OUT, 'p06_pass_count.json'), 'w'), indent=1, default=str)
    print('seconds', round(time.time() - t0, 1))
    # recipe rule 2: the pinhole acceptance limit at the final gauge (a look-up)
    from physicroll import band_products as bpr
    for g in (18e-6, 12e-6):
        for table in bpr.PINHOLE_LIMITS:
            band, rows = recipe_rules.pinhole_lookup(table, g)
            print('pinhole rule', table['standard'], f'{g*1e6:.0f} um:',
                  [(r['grade'], r['status'], r['limit_per_m2']) for r in rows])


if __name__ == '__main__':
    main()
