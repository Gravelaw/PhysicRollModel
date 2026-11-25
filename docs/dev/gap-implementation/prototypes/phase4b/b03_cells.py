"""Phase 4b planner prototype b03: cost of one sheet roll-gap solve on the TR-BOE20 cases and the
effect of the grid (cells 128 / 256 / 512) on the friction backed out from slip.
usage: PYTHONPATH=<worktree> python3 b03_cells.py"""
import time
from b01_boe20_backout import TESTS, state, solve_mu
for name, v_i in (('6', 0), ('5B', 6)):
    mat, tab = TESTS[name]
    v, fw, slip = tab[v_i]
    for cells in (128, 256, 512):
        t0 = time.time(); n = [0]
        def f(mu):
            n[0] += 1
            return state(mat, mu, 100e6, cells)[0]['forward_slip_fraction']
        mu, _ = solve_mu(f, slip / 100)
        st, ratio = state(mat, mu, 100e6, cells)
        dt = time.time() - t0
        print(f'test {name} v {v}: cells {cells}: mu {mu:.6f} force {st["separating_force_n"]/0.1/1e3:.2f} N/mm, {n[0]} solves, {1e3*dt/n[0]:.1f} ms per solve')
