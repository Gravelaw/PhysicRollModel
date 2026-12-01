"""SPEC27 prototype (a): the pass search through nominal roll-gap states, with what binds each
choice and its margin, per tier of limits, and the speed window of every proposed pass per
friction end. NOT a schedule for a mill: every number is a screening value on synthetic data.

What it does (the brief's package 2 and 3 algorithm, measured here):

1. Rules (all stated in the output; the brief's input keys in brackets):
   - flow stress of a pass [recipe.flow_stress]: linear in ln(exit gauge) through the route's
     entered per-pass flow stresses, constant outside (P4R 4.1 rule R1); a hardening law would
     replace it (not in either scenario);
   - friction [the case's]: one coefficient for every pass (P4R R2), the entered 0.03;
   - reference speed of a pass [recipe.speed_by_gauge]: the route pass with the nearest exit
     gauge (log distance) gives its speed;
   - tensions [recipe.tension_share]: entry 0.20 and exit 0.23 of the pass's flow stress (the
     example's case-pass ratios, P4R R3), then moved into the ENTERED reel tension range when a
     range is entered (both ends; what moved it is reported);
   - reduction [recipe.max_reduction]: at most 0.60 per pass (two mill listings, P3 1.6; P4R R5),
     at least 0.02.
2. Tiers of limits (each a constraint only when its tier is respected):
   - E  entered mill limits: mill_limits.pass_checks (force, torque, power curve, roll speed,
        exit speed, reel tension maxima and minima after the tension rule);
   - P  published product limit the engine compares per pass: the strip exit temperature
        against the coil limit of band_products.check_thermal (80 C for collector foil);
   - M  the roll-gap model's reported range (0.9 to 2.3 kN/mm below 20 um, the set-up check's
        model_domain row; owner rule: a model limit marks, it does not block);
   - H  the published herringbone onset band, 0.40 reduction (band_signatures; its source says
        the bands are for hard Al-Mg alloys).
   The roll gap must run in every tier (no state, no value).
3. Search: greedy largest feasible reduction from the stock (30-point scan from the cap down,
   then 12 bisections; feasibility is not monotone in the reduction, P4R 4.1) gives the fewest
   passes; that count is then split into equal reductions when every pass of the equal split
   is feasible, else the greedy route is kept. Mandatory transfer gauges split the search.
4. Per proposed pass: the reduction headroom (largest feasible reduction from its entry gauge
   and the limit that ends it), the tension and what moved it, the tightest margin of each
   tier, and the speed window per friction end (friction held; the tool's placeholder law by
   band_process.offset_friction_law anchored at the pass's reference speed).
5. The count at friction 0.02 and 0.04 beside the entered 0.03 (as P4R 4.4).
6. The scenario's own route through the same evaluation (the plant's recipe, for comparison).

usage: PYTHONPATH=/home/user/PhysicRollModel:. python3.12 -B r01_pass_search.py
"""
import copy
import math
import os
import time

import rc_common as rc
from rc_common import bd, bproc, bpr, ml

from physicroll import band_signatures as bsig
from physicroll import schedule_search as sch
from physicroll import foil_bite

OUT = os.path.join(rc.HERE, 'r01_pass_search')
log = rc.Tee(OUT + '.out')

R_CAP = 0.60          # [D, SPEC27: analyst choice] P4R 4.1 R5, two mill listings (P3 1.6 VP)
R_MIN = 0.02          # [D, SPEC27: analyst choice] P4R 4.1
SCAN_N = 30
BISECT_N = 12
FE, FX = 0.20, 0.23   # [D, SPEC27: analyst choice] the example's case-pass ratios (P4R R3)
TIERS = {'E': 'entered mill limits', 'P': 'published product limit (coil temperature)',
         'M': 'the roll-gap model\'s reported range', 'H': 'the herringbone onset band'}
SPEED_GRID = (0.3, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0,
              35.0, 40.0)


class Search:
    def __init__(self, scenario, mu=None, respect=('E', 'P'), clip_reels=True):
        self.raw = rc.load(scenario)
        self.eff = rc.effective(self.raw)
        if mu is not None:
            self.eff['pass']['friction_coefficient'] = mu
        self.mu = self.eff['pass']['friction_coefficient']
        self.nom = rc.Nominal(self.eff)
        self.lim = self.eff.get('mill_limits')
        self.w = self.eff['pass']['width_m']
        self.respect = set(respect)
        self.clip = clip_reels
        self.product = self.eff['material'].get('product')
        self.collector = self.product in bpr.THERMAL_COLLECTOR_PRODUCTS
        route = self.eff['schedule']
        self.y_pts = sorted((r['exit_thickness_m'], r['mean_flow_stress_pa']) for r in route)
        self.u_pts = [(r['exit_thickness_m'], r['exit_speed_m_s']) for r in route]
        self.memo = {}

    # ---- rules
    def flow_stress(self, h1):
        pts = self.y_pts
        if h1 <= pts[0][0]:
            return pts[0][1]
        if h1 >= pts[-1][0]:
            return pts[-1][1]
        for (ha, ya), (hb, yb) in zip(pts, pts[1:]):
            if ha <= h1 <= hb:
                t = math.log(h1 / ha) / math.log(hb / ha)
                return ya + t * (yb - ya)
        raise ValueError('flow stress rule')

    def speed(self, h1):
        return min(self.u_pts, key=lambda p: (abs(math.log(h1 / p[0])), -p[1]))[1]

    def tensions(self, h0, h1, y):
        te, tx = FE * y, FX * y
        moved = []
        if self.lim:
            for side, h, key in (('entry', h0, 'entry_reel_tension_range_n'),
                                 ('exit', h1, 'exit_reel_tension_range_n')):
                rng = self.lim.get(key)
                if not rng:
                    continue
                lo, hi = rng[0] / (self.w * h), rng[1] / (self.w * h)
                t = te if side == 'entry' else tx
                # (1 -+ 1e-9): a tension moved onto a reel end must not read outside by rounding
                if t > hi:
                    new, why = hi * (1 - 1e-9), 'maximum'
                elif t < lo and self.clip:
                    new, why = lo * (1 + 1e-9), 'minimum'
                else:
                    continue
                moved.append({'side': side, 'rule_pa': t, 'used_pa': new, 'reel_end': why,
                              'reel_force_n': new * self.w * h,
                              'share_of_flow_stress': new / y})
                if side == 'entry':
                    te = new
                else:
                    tx = new
        return te, tx, moved

    def src(self, h0, h1, u=None, mu=None):
        y = self.flow_stress(h1)
        te, tx, moved = self.tensions(h0, h1, y)
        return {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'mean_flow_stress_pa': y,
                'friction_coefficient': self.mu if mu is None else mu,
                'entry_tension_pa': te, 'exit_tension_pa': tx,
                'exit_speed_m_s': self.speed(h1) if u is None else u}, moved

    # ---- one pass
    def evaluate(self, h0, h1, u=None, mu=None, src=None):
        key = (round(h0, 13), round(h1, 13), u, mu, None if src is None else tuple(sorted(
            (k, v) for k, v in src.items() if isinstance(v, float))))
        if key in self.memo:
            return self.memo[key]
        moved = []
        if src is None:
            src, moved = self.src(h0, h1, u, mu)
        self._moved = moved
        out = {'src': src, 'reduction': 1 - h1 / h0, 'tension_moved': moved, 'checks': [],
               'refused': None}
        try:
            st = self.nom.state(src)
        except ValueError as exc:
            out['refused'] = str(exc)[:240]
            self.memo[key] = out
            return out
        q, _ = ml.pass_quantities(self.eff, src, st, 1.0)
        heat = rc.heating(self.eff, src, st, q)
        fpw = st['force_n'] / self.w
        out.update(model=st['model'], force_n=st['force_n'], force_per_width_n_m=fpw,
                   slip=st['forward_slip_fraction'], motor_power_w=q['motor_power_w'],
                   roll_speed_m_s=q['roll_surface_speed_m_s'],
                   exit_temperature_k=heat['exit_temperature_k'], state=st)
        checks = []
        moved = self._moved
        if self.lim:
            for c in ml.pass_checks(self.lim, q, None,
                                    (q['torque_per_work_roll_nm'] or 0) < 0):
                if c.get('margin') is None and c['status'] not in ml.NOT_MET:
                    continue
                if not self.clip and c['check'] == 'minimum':
                    continue          # the reel minimum reported only (P4R 4.1), not a limit here
                moved_sides = {m['side'] + '_reel_tension_n' for m in moved}
                checks.append({'tier': 'E', 'name': c['quantity'] + '.' + c['check'],
                               'value': c.get('value'), 'limit': c.get('limit'),
                               'margin_fraction': c.get('margin_fraction'),
                               'within': c['status'] not in ml.NOT_MET,
                               # a tension the rule moved onto this reel end: zero margin by
                               # construction, left out of the margin criterion
                               'set_by_rule': c['quantity'] in moved_sides})
        if self.collector:
            t_c = heat['exit_temperature_k'] - 273.15
            f = bpr.check_thermal(self.product, coil_temperature_leaving_final_pass_c=t_c)[0]
            lim = f['published_high']
            # a temperature has a margin in its unit only (SPEC24 A6 (e)); the fraction here is
            # of the rise above the strip entry temperature, used only to rank inside this file
            rise = lim + 273.15 - self.eff['tribology']['strip_entry_temperature_k']
            checks.append({'tier': 'P', 'name': 'strip exit temperature (coil limit)',
                           'value': heat['exit_temperature_k'], 'limit': lim + 273.15,
                           'margin_k': lim - t_c,
                           'margin_fraction': (lim - t_c) / rise, 'within': t_c <= lim})
        if foil_bite.EXTENDED_GAUGE_FLAG in (st.get('flags') or []):
            lo, hi = bd.FOIL_LOAD_RANGE_N_M
            m = min(hi - fpw, fpw - lo)
            checks.append({'tier': 'M', 'name': 'force per width in the reported range',
                           'value': fpw, 'limit': [lo, hi], 'margin_fraction': m / hi,
                           'within': lo <= fpw <= hi})
        r = 1 - h1 / h0
        lim_h = bsig.HERRINGBONE_ELEVATED_REDUCTION
        checks.append({'tier': 'H', 'name': 'reduction against the herringbone band',
                       'value': r, 'limit': lim_h, 'margin_fraction': (lim_h - r) / lim_h,
                       'within': r <= lim_h + 1e-12})
        out['checks'] = checks
        self.memo[key] = out
        return out

    def violations(self, row, respect=None):
        respect = self.respect if respect is None else respect
        if row['refused']:
            return ['the roll gap gives no state: ' + row['refused'][:120]]
        return [f'[{c["tier"]}] {c["name"]}' for c in row['checks']
                if c['tier'] in respect and not c['within']]

    def feasible(self, h0, h1):
        return not self.violations(self.evaluate(h0, h1))

    def max_reduction(self, h0, h_target):
        r_goal = 1 - h_target / h0
        r_hi = min(R_CAP, r_goal)
        top = self.evaluate(h0, h0 * (1 - r_hi))
        if not self.violations(top):
            return r_hi, top, ('the target gauge' if r_hi == r_goal
                               else f'the reduction rule (at most {R_CAP:.2f})')
        grid = [r_hi - (r_hi - R_MIN) * i / SCAN_N for i in range(1, SCAN_N + 1)]
        lo, hi = None, r_hi
        for r in grid:
            if not self.violations(self.evaluate(h0, h0 * (1 - r))):
                lo = r
                break
            hi = r
        if lo is None:
            return None, top, ('no reduction between 0.02 and the rule is within: '
                               + '; '.join(self.violations(top)))
        for _ in range(BISECT_N):
            mid = 0.5 * (lo + hi)
            if self.violations(self.evaluate(h0, h0 * (1 - mid))):
                hi = mid
            else:
                lo = mid
        below, above = self.evaluate(h0, h0 * (1 - lo)), self.evaluate(h0, h0 * (1 - hi))
        why = '; '.join(self.violations(above))
        if above.get('model') and below.get('model') and above['model'] != below['model']:
            why += f' (the roll-gap model changes here: {below["model"]} below, ' \
                   f'{above["model"]} above)'
        return lo, below, why

    def greedy(self, h_stock, h_target, max_passes=10):
        h, rows = h_stock, []
        while h > h_target * (1 + 1e-9) and len(rows) < max_passes:
            r, row, why = self.max_reduction(h, h_target)
            if r is None:
                rows.append({'entry_m': h, 'exit_m': None, 'binds': why})
                return rows, 'STOPPED_NO_REDUCTION_WITHIN'
            h1 = h * (1 - r) if why != 'the target gauge' else h_target
            rows.append({'entry_m': h, 'exit_m': h1, 'binds': why})
            h = h1
        return rows, ('REACHED' if h <= h_target * (1 + 1e-9) else 'MAX_PASSES')

    def route(self, h_stock, h_target, checkpoints=()):
        """Fewest passes per segment (greedy), then the equal split of that count when it is
        within every respected limit, else the greedy split."""
        gauges = [h_stock] + sorted(checkpoints, reverse=True) + [h_target]
        out, status = [], 'REACHED'
        for a, b in zip(gauges, gauges[1:]):
            g, st = self.greedy(a, b)
            if st != 'REACHED':
                return {'status': st, 'segments': out + [{'from': a, 'to': b, 'greedy': g}]}
            n = len(g)
            ratio = (b / a) ** (1.0 / n)
            eq = [a * ratio ** i for i in range(n + 1)]
            eq[-1] = b
            eq_ok = all(self.feasible(x, y) for x, y in zip(eq, eq[1:]))
            chosen = eq if eq_ok else [g[0]['entry_m']] + [x['exit_m'] for x in g]
            out.append({'from': a, 'to': b, 'passes': n, 'greedy': g,
                        'equal_split_within': eq_ok,
                        'equal_split_violations': [] if eq_ok else [
                            (rc.um(x), rc.um(y), self.violations(self.evaluate(x, y)))
                            for x, y in zip(eq, eq[1:]) if not self.feasible(x, y)],
                        'chosen': 'equal reductions' if eq_ok else 'greedy (equal split is '
                                                                   'outside a limit)',
                        'gauges': chosen})
        gauges_all = [out[0]['gauges'][0]]
        for s in out:
            gauges_all += s['gauges'][1:]
        return {'status': status, 'segments': out, 'gauges_m': gauges_all,
                'passes': len(gauges_all) - 1}

    # ---- the grid search (dynamic programming over a log gauge grid): the brief's method
    def edge(self, a, b, block, prefer):
        r = 1 - b / a
        if r < R_MIN - 1e-12 or r > R_CAP + 1e-12:
            return None
        e = self.evaluate(a, b)
        if self.violations(e, block):
            return None
        marks = len(self.violations(e, prefer)) if not e['refused'] else 0
        ms = [c['margin_fraction'] for c in e['checks'] if c['tier'] in block
              and c.get('margin_fraction') is not None and not c.get('set_by_rule')]
        return marks, (min(ms) if ms else math.inf)

    def grid_route(self, h_stock, h_target, checkpoints=(), steps=36, block=('E', 'P'),
                   prefer=('M', 'H'), max_passes=10, retry=True):
        """Fewest passes on a log gauge grid (``schedule_search.log_gauge_grid``, checkpoints
        exact) under the blocking tiers; among them the route with the largest smallest margin
        of the blocking tiers (a max-min path: exact by dynamic programming). Marks outside
        (tiers ``prefer``) are counted on the route found, not optimised. NOT_REACHED on the grid
        is retried once on a grid twice as fine before it is reported."""
        grid = list(sch.log_gauge_grid(h_stock, h_target, steps, tuple(checkpoints)))
        n = len(grid)
        cps = list(checkpoints)

        def skips(i, j):
            return any(grid[i] > c * (1 + 1e-9) and grid[j] < c * (1 - 1e-9) for c in cps)
        best = {0: (-math.inf, [0], 0)}     # node -> (-bottleneck, path, marks) at this count
        edges = 0
        for k in range(1, max_passes + 1):
            nxt = {}
            for i, (nb, path, mk) in best.items():
                for j in range(i + 1, n):
                    if 1 - grid[j] / grid[i] > R_CAP + 1e-12 or skips(i, j):
                        break
                    ev = self.edge(grid[i], grid[j], block, prefer)
                    edges += 1
                    if ev is None:
                        continue
                    lab = (max(nb, -ev[1]), path + [j], mk + ev[0])
                    if j not in nxt or lab[0] < nxt[j][0]:
                        nxt[j] = lab
            if n - 1 in nxt:
                nb, path, mk = nxt[n - 1]
                return {'status': 'REACHED', 'passes': k, 'gauges_m': [grid[x] for x in path],
                        'marks_outside': mk, 'smallest_margin_fraction': -nb,
                        'grid_steps': steps, 'grid_points': n, 'edges_tried': edges}
            if not nxt:
                break
            best = nxt
        if retry:
            r2 = self.grid_route(h_stock, h_target, checkpoints, 2 * steps, block, prefer,
                                 max_passes, retry=False)
            r2['retried_from_steps'] = steps
            r2['edges_tried'] += edges
            return r2
        return {'status': 'NOT_REACHED', 'passes': None, 'grid_steps': steps,
                'grid_points': n, 'edges_tried': edges}

    def equal_split(self, h_stock, h_target, n, checkpoints=()):
        """n passes in equal reductions per segment between transfer gauges (the count split
        over segments as the grid route split it is the caller's), or None."""
        ratio = (h_target / h_stock) ** (1.0 / n)
        g = [h_stock * ratio ** i for i in range(n + 1)]
        g[-1] = h_target
        return g

    def propose(self, h_stock, h_target, checkpoints=(), steps=36, block=('E', 'P'),
                prefer=('M', 'H')):
        """The proposal: the fewest passes (grid route); split into equal reductions (per
        segment between transfer gauges, the segment counts of the grid route) when every pass
        of that split is within the blocking tiers, else the grid route (largest smallest
        margin)."""
        route = self.grid_route(h_stock, h_target, checkpoints, steps, block, prefer)
        if route['status'] != 'REACHED':
            return route, None
        g = route['gauges_m']
        bounds = [h_stock] + sorted(checkpoints, reverse=True) + [h_target]
        eq = [h_stock]
        for a, b in zip(bounds, bounds[1:]):
            n_seg = sum(1 for x, y in zip(g, g[1:]) if x <= a * (1 + 1e-9) and y >= b * (1 - 1e-9))
            eq += self.equal_split(a, b, n_seg)[1:]
        bad = [(rc.um(x), rc.um(y), self.violations(self.evaluate(x, y), block))
               for x, y in zip(eq, eq[1:]) if self.violations(self.evaluate(x, y), block)]
        if not bad and 1 - min(y / x for x, y in zip(eq, eq[1:])) <= R_CAP + 1e-12:
            marks = sum(len(self.violations(self.evaluate(x, y), prefer))
                        for x, y in zip(eq, eq[1:]))
            ms = [c['margin_fraction'] for x, y in zip(eq, eq[1:])
                  for c in self.evaluate(x, y)['checks'] if c['tier'] in block
                  and c.get('margin_fraction') is not None and not c.get('set_by_rule')]
            return route, {'split': 'equal reductions', 'gauges_m': eq, 'marks_outside': marks,
                           'smallest_margin_fraction': min(ms) if ms else None}
        return route, {'split': 'the grid route (equal reductions outside a blocking limit: '
                                + str(bad)[:200] + ')', 'gauges_m': g,
                       'marks_outside': route['marks_outside'],
                       'smallest_margin_fraction': route['smallest_margin_fraction']}

    # ---- speed window of one proposed pass, per friction end
    def speed_window(self, h0, h1):
        base_src, _ = self.src(h0, h1)
        u_ref = base_src['exit_speed_m_s']
        base = self.evaluate(h0, h1)
        out = {'reference_speed_m_s': u_ref, 'ends': {}}
        if base['refused']:
            return out
        law = None
        trib = self.eff.get('tribology')
        if trib is not None:
            case_p = dict(self.eff, **{'pass': dict(self.eff['pass'], **base_src)})
            law, held = bproc.offset_friction_law(trib, case_p, rc.bite_view(self.eff,
                                                                           base['state']))
        for end in ('friction_held', 'placeholder_law'):
            if end == 'placeholder_law' and law is None:
                continue

            def row_at(u, end=end):
                mu = self.mu if end == 'friction_held' else law(u, grouped=True)[0]
                s = dict(base_src, exit_speed_m_s=u, friction_coefficient=mu)
                return self.evaluate(h0, h1, src=s)
            ok = []
            for u in SPEED_GRID + (u_ref,):
                r = row_at(u)
                ok.append((u, not self.violations(r, {'E', 'P'}), r))
            ok.sort(key=lambda x: x[0])
            inside = [u for u, good, _ in ok if good]
            res = {'grid_within_m_s': inside}
            if not inside:
                res.update(status='NONE_WITHIN')
            else:
                top = max(inside)
                above = [x for x in ok if x[0] > top]
                if not above:
                    res.update(status='TOP_OF_GRID', highest_m_s=top,
                               binds='no entered or published limit up to the top of the grid')
                else:
                    lo, hi = top, above[0][0]
                    for _ in range(10):
                        mid = 0.5 * (lo + hi)
                        if self.violations(row_at(mid), {'E', 'P'}):
                            hi = mid
                        else:
                            lo = mid
                    res.update(status='FOUND', highest_m_s=lo,
                               binds='; '.join(self.violations(row_at(hi), {'E', 'P'})))
                low = min(inside)
                below = [x for x in ok if x[0] < low]
                res['lowest_on_grid_m_s'] = low
                res['below_lowest'] = ('; '.join(self.violations(below[-1][2], {'E', 'P'}))
                                       if below else 'the grid starts here')
                ref = row_at(u_ref)
                res['friction_at_reference'] = ref['src']['friction_coefficient']
            out['ends'][end] = res
        return out


def tight(row, tier):
    cs = [c for c in row['checks'] if c['tier'] == tier and c.get('margin_fraction') is not None]
    if not cs:
        return None
    c = min(cs, key=lambda c: c['margin_fraction'])
    return c


def describe_passes(s, gauges, tag):
    """Per proposed pass: values, headroom, tensions and what moved them, the tightest margin of
    each tier, the speed window per friction end."""
    rows = []
    for i, (h0, h1) in enumerate(zip(gauges, gauges[1:]), 1):
        r = s.evaluate(h0, h1)
        # headroom: the largest reduction within the blocking tiers from this entry gauge
        rmax, _, why = s.max_reduction(h0, h0 * (1 - R_CAP) * 0.999)
        src = r['src']
        log(f'    pass {i}: {rc.um(h0):7.2f} -> {rc.um(h1):6.2f} um  r {r["reduction"]*100:5.1f} %'
            f'  {str(r.get("model"))[:12]:12s} F {r.get("force_n", 0)/1e3:6.0f} kN '
            f'({r.get("force_per_width_n_m", 0)/1e6:4.2f} kN/mm)  P '
            f'{(r.get("motor_power_w") or 0)/1e3:5.0f} kW  T_exit '
            f'{r.get("exit_temperature_k", 273.15)-273.15:5.1f} C  u {src["exit_speed_m_s"]:4.1f} m/s'
            f'  te/tx {src["entry_tension_pa"]/1e6:5.1f}/{src["exit_tension_pa"]/1e6:5.1f} MPa'
            f'  Y {src["mean_flow_stress_pa"]/1e6:5.1f} MPa')
        log(f'       reduction headroom from this entry gauge: {rmax*100 if rmax else 0:.1f} % '
            f'({why[:150]})')
        for m in r['tension_moved']:
            log(f'       {m["side"]} tension moved from {m["rule_pa"]/1e6:.1f} to '
                f'{m["used_pa"]/1e6:.1f} MPa by the reel {m["reel_end"]} '
                f'({m["reel_force_n"]:.0f} N; {m["share_of_flow_stress"]:.2f} of the flow stress)')
        for t in 'EPMH':
            cs = [c for c in r['checks'] if c['tier'] == t and c.get('margin_fraction') is not None
                  and not c.get('set_by_rule')]
            if cs:
                c = min(cs, key=lambda c: c['margin_fraction'])
                extra = (f' ({c["margin_k"]:.1f} K)' if 'margin_k' in c else '')
                log(f'       tightest [{t}] {c["name"]}: margin {c["margin_fraction"]*100:+.1f} %'
                    f'{extra} {"within" if c["within"] else "OUTSIDE"}')
        sw = s.speed_window(h0, h1)
        for end, w in sw['ends'].items():
            if w.get('status') in ('FOUND', 'TOP_OF_GRID'):
                log(f'       speed window [{end}]: within entered and published limits from '
                    f'{w["lowest_on_grid_m_s"]} m/s (grid; below: {w["below_lowest"][:90]}) up '
                    f'to {w["highest_m_s"]:.2f} m/s ({w["binds"][:90]})')
            else:
                log(f'       speed window [{end}]: {w.get("status")}')
        rows.append({'pass': i, 'entry_m': h0, 'exit_m': h1, 'reduction': r['reduction'],
                     'model': r.get('model'), 'force_n': r.get('force_n'),
                     'force_per_width_n_m': r.get('force_per_width_n_m'),
                     'motor_power_w': r.get('motor_power_w'),
                     'exit_temperature_k': r.get('exit_temperature_k'),
                     'src': src, 'tension_moved': r['tension_moved'],
                     'reduction_headroom': rmax, 'headroom_ends_with': why,
                     'checks': r['checks'], 'speed_window': sw})
    return rows


def run_scenario(name, scenario, h_stock, h_target, checkpoints=(), mu_levels=(0.02, 0.04),
                 steps=36, refinement=False):
    log(f'\n=== {name}: {scenario}, stock {rc.um(h_stock)} um -> {rc.um(h_target)} um'
        + (f', transfer gauge {[rc.um(c) for c in checkpoints]} um' if checkpoints else ''))
    res = {'scenario': scenario, 'stock_m': h_stock, 'target_m': h_target,
           'checkpoints_m': list(checkpoints)}
    t_cpu, t_wall = time.process_time(), time.time()
    s = Search(scenario)
    log(f'  product {s.product}; mill limits {"entered" if s.lim else "NOT entered"}; friction '
        f'{s.mu}; bite model option {s.nom.option}; grid {steps} log steps')
    # 1. the greedy count (the research's method), blocking tiers E+P, to show what ends each pass
    s.respect = {'E', 'P'}
    c0, n0 = time.process_time(), s.nom.solves
    g, st = s.greedy(h_stock, h_target)
    log(f'  greedy (largest reduction first, E+P): {st}, {len(g)} passes')
    for x in g:
        log(f'     {rc.um(x["entry_m"])} -> {rc.um(x["exit_m"])} um, ends with: {x["binds"][:150]}')
    res['greedy'] = {'status': st, 'passes': g, 'solves': s.nom.solves - n0,
                     'cpu_s': time.process_time() - c0}
    # 2. the grid search per blocking set (the brief's method)
    res['grid'] = {}
    for tag, block, prefer in (('E+P', ('E', 'P'), ('M', 'H')),
                               ('E+P+M', ('E', 'P', 'M'), ('H',)),
                               ('E+P+M+H', ('E', 'P', 'M', 'H'), ())):
        c0, n0 = time.process_time(), s.nom.solves
        s.respect = set(block)
        route, prop = s.propose(h_stock, h_target, checkpoints, steps, block, prefer)
        route.update(solves_added=s.nom.solves - n0, cpu_s_added=time.process_time() - c0)
        log(f'  grid search, blocking {tag}: {route["status"]}, {route.get("passes")} passes '
            f'{[rc.um(x) for x in route.get("gauges_m", [])]} (grid {route.get("grid_steps")} '
            f'steps{", retried from " + str(route["retried_from_steps"]) if route.get("retried_from_steps") else ""}); '
            f'marks outside {route.get("marks_outside")}; smallest margin '
            f'{route.get("smallest_margin_fraction")}; {route["edges_tried"]} passes tried, '
            f'{route["solves_added"]} new roll-gap solves, CPU {route["cpu_s_added"]:.1f} s')
        if prop:
            log(f'     proposal: {prop["split"][:160]}: {[rc.um(x) for x in prop["gauges_m"]]}; '
                f'marks outside {prop["marks_outside"]}; smallest margin '
                f'{prop["smallest_margin_fraction"]}')
        route['proposal'] = prop
        res['grid'][tag] = route
    # 3. the proposal: blocking E+P (owner rule: a model limit marks; the herringbone band is
    #    for hard Al-Mg alloys), marks M and H reported
    s.respect = {'E', 'P'}
    prop = res['grid']['E+P'].get('proposal')
    if prop:
        log(f'  proposal (blocking E+P, marks reported): {len(prop["gauges_m"]) - 1} passes, '
            f'{prop["split"][:60]}')
        c0, n0 = time.process_time(), s.nom.solves
        res['proposal_rows'] = describe_passes(s, prop['gauges_m'], 'E+P')
        res['describe_solves'] = s.nom.solves - n0
        res['describe_cpu_s'] = time.process_time() - c0
        log(f'  per-pass detail (headroom and speed windows): {s.nom.solves - n0} new solves, '
            f'CPU {time.process_time() - c0:.1f} s')
    # 4. grid refinement (L4)
    if refinement:
        res['refinement'] = {}
        for st_ in (24, 48):
            s4 = Search(scenario)
            r4 = s4.grid_route(h_stock, h_target, checkpoints, st_, ('E', 'P'), ('M', 'H'))
            res['refinement'][st_] = r4
            log(f'  refinement: {st_} log steps: {r4["status"]}, {r4.get("passes")} passes '
                f'{[rc.um(x) for x in r4.get("gauges_m", [])]}, smallest margin '
                f'{r4.get("smallest_margin_fraction")}, marks {r4.get("marks_outside")}, '
                f'{s4.nom.solves} solves')
    # 5. the count against the friction level (P4R 4.4)
    res['friction_levels'] = []
    for mu in mu_levels:
        for tag, block, prefer in (('E+P', ('E', 'P'), ('M', 'H')),
                                   ('E+P+M', ('E', 'P', 'M'), ('H',))):
            s2 = Search(scenario, mu=mu)
            route = s2.grid_route(h_stock, h_target, checkpoints, steps, block, prefer)
            route.pop('proposal', None)
            line = {'friction': mu, 'blocking': tag, 'status': route['status'],
                    'passes': route.get('passes'),
                    'gauges_um': [rc.um(x) for x in route.get('gauges_m', [])],
                    'solves': s2.nom.solves}
            res['friction_levels'].append(line)
            log(f'  friction {mu} [blocking {tag}]: {route["status"]}, {route.get("passes")} '
                f'passes {line["gauges_um"]} ({s2.nom.solves} solves)')
    # 6. the scenario's own route through the same evaluation (the plant's values)
    s3 = Search(scenario)
    own = []
    for r in s3.eff['schedule'][:5]:
        src = {k: r[k] for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
                                 'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa',
                                 'exit_speed_m_s')}
        s3._moved = []
        e = s3.evaluate(src['entry_thickness_m'], src['exit_thickness_m'], src=src)
        outside = s3.violations(e, {'E', 'P', 'M', 'H'})
        own.append({'label': r['label'], 'reduction': e['reduction'], 'model': e.get('model'),
                    'force_n': e.get('force_n'), 'exit_temperature_k': e.get('exit_temperature_k'),
                    'motor_power_w': e.get('motor_power_w'), 'outside': outside})
        log(f'  own route {r["label"][:24]:24s} r {e["reduction"]*100:5.1f} % '
            f'F {e.get("force_n", 0)/1e3:6.0f} kN  T {e.get("exit_temperature_k", 273.15)-273.15:5.1f} C'
            f'  outside: {outside}')
    res['own_route'] = own
    res['cpu_s'] = time.process_time() - t_cpu
    res['wall_s'] = time.time() - t_wall
    res['solves_main_search_object'] = s.nom.solves
    res['solve_cpu_s_main_search_object'] = s.nom.cpu_s
    log(f'  total CPU {res["cpu_s"]:.1f} s, wall {res["wall_s"]:.1f} s (four cores busy with '
        f'another batch); main search object: {s.nom.solves} roll-gap solves, '
        f'{s.nom.cpu_s:.1f} s CPU inside them')
    return res


def main():
    log('SPEC27 prototype (a): pass search. Private engine names used: '
        + ', '.join(rc.PRIVATE_NAMES))
    out = {}
    out['battery_foil'] = run_scenario('battery-foil worked example (no mill data sheet)',
                                       'band_diagnosis_battery_foil.json', 260e-6, 18e-6,
                                       mu_levels=())
    out['mill_data'] = run_scenario('mill-data scenario (mill data sheet entered)',
                                    'band_diagnosis_mill_data.json', 260e-6, 18e-6,
                                    refinement=True)
    out['mill_data_transfer_50um'] = run_scenario(
        'mill-data scenario with a mandatory transfer gauge of 50 um',
        'band_diagnosis_mill_data.json', 260e-6, 18e-6, checkpoints=(50e-6,), mu_levels=())
    out['mill_data_12um'] = run_scenario('mill-data scenario to 12 um (ALT2 product gauge)',
                                         'band_diagnosis_mill_data.json', 260e-6, 12e-6,
                                         mu_levels=())
    # the reel minimum reported only (the tension rule moved onto the reel maximum only)
    s = Search('band_diagnosis_mill_data.json', clip_reels=False)
    route = s.grid_route(260e-6, 18e-6, (), 36, ('E', 'P'), ('M', 'H'))
    out['mill_data_reel_minimum_reported_only'] = {
        'status': route['status'], 'passes': route.get('passes'),
        'gauges_um': [rc.um(g) for g in route.get('gauges_m', [])],
        'smallest_margin_fraction': route.get('smallest_margin_fraction')}
    log(f'\n=== mill-data, the reel minimum reported only (tension rule moved onto the reel '
        f'maximum only): {route["status"]}, {route.get("passes")} passes '
        f'{out["mill_data_reel_minimum_reported_only"]["gauges_um"]}')
    rc.dump(OUT + '.json', out)


if __name__ == '__main__':
    main()
