"""Two implementations of one model, checked against each other (review round 10).

Each pair must agree; none of these was tested against its partner before:
* ``foil_gauge.Loop.sensitivity`` against the time run ``foil_gauge.simulate`` (with and
  without the Smith predictor and the gauge spot, two gauge time constants);
* ``foil_gauge.analyse_loop`` margins against the time run at the stability limit;
* ``foil_gauge.span_tension_response`` against a time integration of the span equations of
  its module comment;
* the flatness loop's steady influence matrix against a direct perturbation run (the zone step
  test's transient roll thermal run held to steady state).
Each check runs in under 5 s.
"""
import cmath
import math
import unittest

from physicroll import band_diagnosis as bd
from physicroll import foil_gauge as fg


def _phasor(ys, dt, w, periods):
    """Complex amplitude of ``ys`` relative to ``sin(w*t)`` over the last ``periods``."""
    n = int(round(periods * 2 * math.pi / w / dt))
    k0 = len(ys) - n
    s = sum(ys[k] * math.sin(w * k * dt) for k in range(k0, len(ys))) * 2 / n
    c = sum(ys[k] * math.cos(w * k * dt) for k in range(k0, len(ys))) * 2 / n
    return complex(s, c)


def _time_run_sensitivity(lp, f, horizon_s=30.0):
    w = 2 * math.pi * f
    r = fg.simulate(lp, 1.0, lambda t: math.sin(w * t), horizon_s=horizon_s, history=False)
    return _phasor(r['_series'], r['time_step_s'], w, 2)


class SensitivityAgainstTimeRun(unittest.TestCase):
    """Unlimited sinusoidal disturbance, steady state: the gauge left over, amplitude and
    phase, against ``Loop.sensitivity``. Measured at the 1 ms step: worst 1.15 % (Smith
    predictor, gauge lag 50 ms, 1.5 Hz), first order in the step (next test)."""
    TOL = 0.02

    def test_eight_loops_three_frequencies(self):
        worst = 0.0
        for tau in (0.0, 0.05):
            for smith in (False, True):
                for spot in (0.0, 0.3):
                    lp = fg.Loop(1, 1, tau, 5, smith_predictor=smith, spot_length_m=spot)
                    for f in (0.2, 0.5, 1.5):
                        got = _time_run_sensitivity(lp, f)
                        want = lp.sensitivity(2 * math.pi * f)
                        err = abs(got - want) / abs(want)
                        worst = max(worst, err)
                        self.assertLess(err, self.TOL, msg=(tau, smith, spot, f))
        self.assertGreater(worst, 1e-4)      # a real comparison, not the same numbers

    def test_spot_at_and_just_below_twice_the_gauge_distance(self):
        # round 11: the spot window reaches the roll gap at spot = 2*distance; both domains
        # use the supplied length (measured worst 0.43 %)
        for smith in (False, True):
            for spot in (0.2, 0.19):
                lp = fg.Loop(0.1, 1, 0, 5, integral_crossover_rad_s=None if smith else 1,
                             smith_predictor=smith, spot_length_m=spot)
                for f in (0.5, 1.0, 3.0):
                    got = _time_run_sensitivity(lp, f)
                    want = lp.sensitivity(2 * math.pi * f)
                    self.assertLess(abs(got - want) / abs(want), 0.01, msg=(smith, spot, f))

    def test_reviewer_case(self):
        # reviewer: Loop(1, 1, 0, 5, smith, spot 1 m) at 0.5 Hz: frequency 1.958, time 1.628
        lp = fg.Loop(1, 1, 0, 5, smith_predictor=True, spot_length_m=1)
        want = abs(lp.sensitivity(math.pi))
        self.assertAlmostEqual(want, 1.6286, delta=1e-3)
        self.assertLess(abs(abs(_time_run_sensitivity(lp, 0.5)) / want - 1), 0.005)
        self.assertEqual(fg.analyse_loop(lp)['loop_structure'], fg.SMITH_STRUCTURE)

    def test_difference_is_discretisation(self):
        lp = fg.Loop(1, 1, 0.05, 5, smith_predictor=True, spot_length_m=0.3)
        want = lp.sensitivity(2 * math.pi * 1.5)
        errs = []
        saved = fg.TIME_STEP_MAX_S
        try:
            for dt in (1e-3, 0.5e-3):
                fg.TIME_STEP_MAX_S = dt
                errs.append(abs(_time_run_sensitivity(lp, 1.5, horizon_s=8.0) - want)
                            / abs(want))
        finally:
            fg.TIME_STEP_MAX_S = saved
        self.assertLess(errs[1], 0.6 * errs[0])          # halves with the step

    def test_without_predictor_nothing_changes(self):
        # pinned values of the commit before round 10 (plain loop, with and without spot;
        # Smith predictor without spot)
        pins = (({}, 61.137910518418664, 3.1755953563419492, 1.5888066845545266),
                ({'spot_length_m': 0.3}, 61.137910518418664, 3.2011998337244854,
                 1.5853811032712513),
                ({'smith_predictor': True}, 63.23491473023044, 8.486167429232918,
                 1.9975291697692816))
        for kw, pm, gm, peak in pins:
            a = fg.analyse_loop(fg.Loop(1, 1, 0.05, 5, **kw))
            # round 11: these scan samples moved under "scan"; the top level is refined
            self.assertAlmostEqual(a['scan']['phase_margin_deg'], pm, places=9)
            self.assertAlmostEqual(a['scan']['gain_margin'], gm, places=9)
            self.assertAlmostEqual(a['scan']['peak_sensitivity'], peak, places=9)
            self.assertLess(abs(a['phase_margin_deg'] - pm), 0.5)
            self.assertLess(abs(a['gain_margin'] / gm - 1), 0.01)
            self.assertGreaterEqual(a['peak_sensitivity'], peak)
            self.assertLess(a['peak_sensitivity'] / peak - 1, 1e-4)
            self.assertEqual(a['loop_structure'], fg.SMITH_STRUCTURE if kw.get('smith_predictor')
                             else fg.PLAIN_STRUCTURE)

    def test_smith_margins_ignore_the_spot(self):
        # the error sees L1 only (module docstring): the spot does not change the margins
        a = fg.analyse_loop(fg.Loop(1, 1, 0.05, 5, smith_predictor=True))
        b = fg.analyse_loop(fg.Loop(1, 1, 0.05, 5, smith_predictor=True, spot_length_m=0.3))
        for k in ('phase_margin_deg', 'gain_margin', 'gain_crossover_rad_s'):
            self.assertAlmostEqual(a[k], b[k], places=12)


class StabilityLimitAgainstTimeRun(unittest.TestCase):
    """5 % below the critical gain (``w_c*gain_margin``) the time run decays, 5 % above it
    grows, and it oscillates at the phase crossover frequency (measured within 1.5 %)."""

    def test_limit(self):
        for spot in (0.0, 0.3):
            base = fg.Loop(1, 1, 0.05, 5, spot_length_m=spot)
            a = fg.analyse_loop(base)
            crit = base.w_c * a['refined']['gain_margin']
            wp = a['refined']['phase_crossover_rad_s']
            for fac, grows in ((0.95, False), (1.05, True)):
                lp = fg.Loop(1, 1, 0.05, 5, integral_crossover_rad_s=crit * fac,
                             spot_length_m=spot)
                self.assertEqual(fg.analyse_loop(lp)['stable'], not grows)
                r = fg.simulate(lp, 1.0, lambda t: 1.0, horizon_s=30.0, history=False)
                ys, dt = r['_series'], r['time_step_s']

                def env(t1, t2):
                    return max(abs(v) for v in ys[int(t1 / dt):int(t2 / dt)])
                self.assertEqual(env(25, 30) > env(10, 15), grows, msg=(spot, fac))
                up = [k * dt for k in range(int(15 / dt), len(ys) - 1) if ys[k] <= 0 < ys[k + 1]]
                w_run = 2 * math.pi * (len(up) - 1) / (up[-1] - up[0])
                self.assertLess(abs(w_run / wp - 1), 0.03, msg=(spot, fac))


class SpanTensionAgainstIntegration(unittest.TestCase):
    """``span_tension_response`` is the steady response of
    ``ds/dt = -(E/L)*(v_d + v_r) - lam*s``, ``dv_r/dt = (A*r^2/J)*s`` (a free reel; the
    regulator a high-pass ``s*jw/(jw + w_b)``); RK4 to steady state, amplitude and phase."""

    def _integrate(self, w, j, lam, wb=None, horizon=1.0, dt=2e-5):
        e, span, area, r = 70e9, 3.0, 1.2 * 50e-6, 0.5
        c, k_r = e / span, area * r * r / j

        def f(t, x):
            s, vr, z = x
            ds = -c * (math.sin(w * t) + vr) - lam * s
            return (ds, k_r * s, 0.0 if wb is None else wb * (s - z))
        x, t, out = (0.0, 0.0, 0.0), 0.0, []
        for _ in range(int(round(horizon / dt))):
            k1 = f(t, x)
            k2 = f(t + dt / 2, [a + dt / 2 * b for a, b in zip(x, k1)])
            k3 = f(t + dt / 2, [a + dt / 2 * b for a, b in zip(x, k2)])
            k4 = f(t + dt, [a + dt * b for a, b in zip(x, k3)])
            x = tuple(a + dt / 6 * (p + 2 * q + 2 * rr + s)
                      for a, p, q, rr, s in zip(x, k1, k2, k3, k4))
            t += dt
            out.append(x[0] - (x[2] if wb is not None else 0.0))
        # sample k is at t = (k + 1)*dt
        out = [0.0] + out[:-1]
        got = _phasor(out, dt, w, max(1, int(w * 0.2 / (2 * math.pi))))
        want = fg.span_tension_response(w, modulus_pa=e, span_length_m=span, area_m2=area,
                                        radius_m=r, inertia_kg_m2=j, leak_rate_per_s=lam,
                                        regulator='none' if wb is None else 'direct',
                                        regulator_bandwidth_hz=None if wb is None
                                        else wb / (2 * math.pi))
        return got, want

    def test_free_reel_and_regulator(self):
        j = fg.reel_inertia_kg_m2(50.0, 2700.0, 1.2, 0.5, 0.15)
        for w, lam, wb in ((60.0, 384.7, None), (150.0, 384.7, None),
                           (60.0, 384.7, 2 * math.pi * 2.0)):
            got, want = self._integrate(w, j, lam, wb)
            self.assertLess(abs(got - want) / abs(want), 2e-3, msg=(w, wb))
            self.assertLess(abs(cmath.phase(got / want)), 2e-3)


class InfluenceAgainstPerturbationRun(unittest.TestCase):
    """The flatness loop's influence column (steady readings, one-sided step 0.2 down) against
    the zone step test of the same group to the same level, held 3600 s (transient roll
    thermal run): measured 0.17 % short at 3000 s, still converging."""

    def test_column(self):
        from tests.test_band_flatness_loop import _short
        c = _short()
        c['width_model']['zone_step_test'] = {'nozzle_indices': [2, 3], 'level': 0.8,
                                              'hold_s': 3600.0, 'fit_windows_s': [3600.0],
                                              'provenance': 'unit test'}
        r = bd.diagnose(c)['width']
        zt = r['zone_step_test']
        diag = r['flatness_control']['set_up']['influence_diagonal'][1]
        self.assertEqual(diag['shapemeter_zone'], zt['shapemeter_zone_index'])
        steady = diag['i_units_per_unit_level'] * (0.8 - 1.0)
        end = zt['series']['roll_growth_only']['reading_i_units'][-1]
        self.assertLess(abs(end / steady - 1), 0.005)
        self.assertLess(end, steady)                    # approached from below


if __name__ == '__main__':
    unittest.main()
