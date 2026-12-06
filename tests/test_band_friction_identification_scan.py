"""SPEC18 package 7 review: the slip and torque roots on the friction scan.

Split out of ``tests/test_band_friction_identification.py`` at the end of SPEC27 (section E
item 1: a module above 50 s is split; every test kept unchanged). The solve helpers stay in that
module.
"""
import math
import unittest

from physicroll import band_process as bp
from tests.test_band_friction_identification import (UNC, _battery, _cache_solve,
                                                      _fleck_solve)


def _scan_root_before(solver, scan, name, meas, unc, center):
    """``band_process._scan_root`` as it was before the review (HEAD c1bfdbc), verbatim: the
    reference that a root found then is found now with the same value."""
    pts = []
    for m, st in scan:
        v = None if st is None else bp._quantity_of(st, name)
        if v is not None and (name == 'slip' or v > 0):
            pts.append((m, bp._match_error(name, v, meas, unc)))
    if not pts:
        return bp._not_found('the model returns no value of this quantity on the scan')
    for m, (g, ok) in pts:
        if ok and m == center:
            return {'status': 'FOUND', 'value': m, 'multiple_roots': False, 'roots_on_scan': 1}
    brackets = [(a, ga, b, gb) for (a, (ga, _)), (b, (gb, _)) in zip(pts, pts[1:])
                if ga == 0 or ga * gb < 0]
    if not brackets:
        vals = [bp._quantity_of(st, name) for _, st in scan if st is not None]
        return bp._not_found(f'no friction between {scan[0][0]:.4g} and {scan[-1][0]:.4g} '
                          'reproduces '
                          f'the measured value {meas:.4g} (model range {min(vals):.4g} to '
                          f'{max(vals):.4g})')
    a, ga, b, gb = min(brackets, key=lambda t: abs(math.log(math.sqrt(t[0] * t[2]) / center)))
    la, lb, side = math.log(a), math.log(b), 0
    value = None
    for _ in range(bp.IDENT_REFINE_SOLVES):
        lc = (la * gb - lb * ga) / (gb - ga) if gb != ga else 0.5 * (la + lb)
        mc = math.exp(lc)
        st = solver(mc)
        v = None if st is None else bp._quantity_of(st, name)
        if v is None or (name != 'slip' and v <= 0):
            return bp._not_found(f'the bite model rejected the pass at friction {mc:.4g}')
        gc, ok = bp._match_error(name, v, meas, unc)
        if ok:
            value = mc
            break
        if (gc > 0) == (gb > 0):
            lb, gb = lc, gc
            if side == 1:
                ga /= 2
            side = 1
        else:
            la, ga = lc, gc
            if side == -1:
                gb /= 2
            side = -1
    if value is None:
        return bp._not_found(f'refinement not converged in {bp.IDENT_REFINE_SOLVES} solves '
                          f'(between {math.exp(la):.5g} and {math.exp(lb):.5g})')
    return {'status': 'FOUND', 'value': value, 'multiple_roots': len(brackets) > 1,
            'roots_on_scan': len(brackets)}


def _stub(window_out=(), center=0.03, root=0.03, slope=0.4):
    """A slip of ``slope``*ln(mu/root), refused (ValueError) strictly inside ``window_out``
    (lo, hi), or for mu above ``window_out[1]`` when its length is 1."""
    def solve(mu, s=1.0):
        if len(window_out) == 2 and window_out[0] * (1 + 1e-12) < mu < window_out[1] * (1 - 1e-12):
            raise ValueError('no unique interior neutral point')
        if len(window_out) == 1 and mu > window_out[0] * (1 + 1e-12):
            raise ValueError('Coulomb shear exceeds material shear yield')
        return {'force_n': 1e6, 'forward_slip_fraction': 0.02 + slope * math.log(mu / root),
                'torque_per_work_roll_nm': None}
    solver = bp._Solver(solve)
    return solver, bp._scan(solver, center)


class ScanRootReviewTest(unittest.TestCase):
    """Review: the slip and torque roots on the scan (the same kind of fault as the route
    friction's search): an accepted scan point that meets the test is a root whatever its
    neighbours are; a sign change across refused points is searched from both edges of the
    refused stretch or reported not found with a plain reason."""

    def test_root_on_the_last_accepted_point(self):
        solver, scan = _stub(center=0.03)
        mus = [m for m, _ in scan]
        top = mus[6]                                   # accepted up to here, refused above
        solver, scan = _stub((top,), center=0.03, root=top)
        args = (solver, scan, 'slip', 0.02, UNC['slip'], 0.03)
        self.assertEqual(_scan_root_before(*args)['status'], 'NOT_FOUND')
        r = bp._scan_root(*args)
        self.assertEqual((r['status'], r['value'], r['roots_on_scan']), ('FOUND', top, 1))
        solver, scan = _stub((mus[2], mus[4]), center=0.03, root=mus[2])   # next to a hole
        r = bp._scan_root(solver, scan, 'slip', 0.02, UNC['slip'], 0.03)
        self.assertEqual(r['status'], 'FOUND')
        self.assertAlmostEqual(r['value'] / mus[2], 1, delta=1e-12)

    def test_sign_change_across_refused_points(self):
        solver, scan = _stub(center=0.03)
        mus = [m for m, _ in scan]
        # refused between scan points 3 and 6, root at 0.036 (accepted again from 0.034)
        solver, scan = _stub((mus[3], 0.034), center=0.03, root=0.036)
        args = (solver, scan, 'slip', 0.02, UNC['slip'], 0.03)
        r = bp._scan_root(*args)
        self.assertEqual(r['status'], 'FOUND')
        self.assertAlmostEqual(r['value'] / 0.036, 1, delta=1e-3)
        # refused all the way between the two scan points around the root: not found, named
        solver, scan = _stub((mus[3], mus[6]), center=0.03, root=0.036)
        r = bp._scan_root(solver, scan, 'slip', 0.02, UNC['slip'], 0.03)
        self.assertEqual(r['status'], 'NOT_FOUND')
        self.assertIn('refuses the pass between friction', r['reason'])
        self.assertIn(f'{mus[3]:.4g} and {mus[6]:.4g}', r['reason'])

    def test_roots_found_before_are_unchanged(self):
        """The cases of this module whose slip and torque roots were found before the review
        (identity on the foil and half-space models, the published case, and the same records
        1 % off) give the same result, value and counts, as the search before the review."""
        found = 0
        for model in ('mattress', 'half_space'):
            _, case = _battery(model)
            _, solve = _cache_solve(case, model)
            ref = solve(0.027)
            for name, key in (('slip', 'forward_slip_fraction'),
                              ('torque', 'torque_per_work_roll_nm')):
                found += self._same(solve, ref, name, key, 0.027)
        solve = _fleck_solve(20e-6, 15e-6, 0.089, 80e9)
        found += self._same(solve, solve(0.03), 'slip', 'forward_slip_fraction', 0.03)
        self.assertGreaterEqual(found, 12)

    def _same(self, solve, ref, name, key, center):
        n = 0
        for f in (1.0, 0.99, 1.01, 0.9):
            solver = bp._Solver(solve)
            scan = bp._scan(solver, center)
            args = (solver, scan, name, ref[key] * f, UNC[name], center)
            before = _scan_root_before(*args)
            if before['status'] == 'FOUND':
                self.assertEqual(bp._scan_root(*args), before, (name, f))
                n += 1
        return n


if __name__ == '__main__':
    unittest.main()
