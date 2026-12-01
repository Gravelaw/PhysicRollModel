"""Run-time guards that do not depend on how busy the machine is.

A wall-clock limit in seconds fails on a slow or shared runner although nothing in the code
changed (a CI run where the whole suite took 1.5 times its usual time failed the set-up path's
limit at 29.6 s against 28.5 s). The guard these tests keep is "this path has not become
several times slower than designed". Here it is a ratio: the seconds of the guarded path over
the seconds of a small fixed pure-Python workload timed in the same process just before and
just after it (``Reference``). A busy runner slows both about alike, so the ratio stays put;
a change that makes the path itself three times slower moves the ratio three times.

``GUARDS`` holds, per guarded path, the ratio measured on the development machine (4 cores)
three times on Python 3.12 and three times on Python 3.10, the seconds the test recorded before
(as a record), the seconds limit it had before, and whether the path starts a process pool
inside the timed block. The limit is
twice the largest of the six ratios: a slow-down by a factor of 3 of the guarded path is over
it (shown with a deliberate slow-down when the limits were set), the spread of the ratio between
runs and interpreters is not. A run on a loaded machine (another engine run of four
processes beside it) gave ratios inside the same spread: the set-up path 13.2 s against 8.0 s
alone, ratio 46.8 against 39.8 to 43.8.

A guard fails only when BOTH hold: the ratio is over its limit and the seconds are over the
seconds limit the same guard had before (kept in the table). So a guard is never stricter than
it was in seconds, and a slow runner alone no longer fails it. This matters in two places the
ratio alone would be fragile. A path that starts a process pool also pays for starting its
processes, which takes longer on Windows than on the Linux development machine (``pool`` says
which paths): with 3 s more of pool start-up the two sub-states would reach 0.9 to 1.5 times
their ratio limit. And a path of a few hundredths of a second (the controlled roll run, 0.03 s)
has a ratio that one pause of the machine can double. The price: on a machine faster than the
development machine a slow-down by 3 can stay under the seconds limit, as it could before.

A path of a few tenths of a second gives a ratio that moves more between runs; one converged
roll-stack state (0.2 s) spread by a factor 1.9, so its test times its three states together.
"""
import time

# the reference workload: float arithmetic, a dict and a list, as the models' inner loops do
# (pure Python, no I/O, no allocation growth); 0.16 to 0.25 s on the development machine
REF_ROUNDS = 1_500_000

# name: (ratios on Python 3.12, ratios on Python 3.10, recorded seconds before,
#        the seconds limit before, process pool)
GUARDS = {
    # tests/test_band_setup_path.py: one state each, in four spawned processes beside each other
    # (the pool starts outside the timed block)
    'set-up path':
        ((37.8, 43.9, 40.5), (38.9, 40.8, 37.5), '9.5 s, limit 28.5 s', 28.5, False),
    'lean set-up path':
        ((22.5, 20.8, 24.1), (20.9, 21.3, 18.9), '5.5 s, limit 16.5 s', 16.5, False),
    # tests/test_along_coil.py, test_coil_crown.py (its crown runs start a pool),
    # test_coil_states.py, test_coil_tail.py
    'along-coil run':
        ((45.5, 49, 46.7), (50.2, 50.9, 57.2), '7.6 s, limit 25 s', 25, False),
    'along-coil run with the roll crown':
        ((89, 85.4, 83.4), (85.5, 90.5, 88.4), '22 s, limit 70 s', 70, True),
    'speed states run':
        ((103, 99.9, 100), (96.7, 90.9, 84.5), '18 s, limit 60 s', 60, False),
    'tail run':
        ((65.2, 56.2, 66.4), (55.4, 54.1, 61.4), '15.5 s, limit 50 s', 50, False),
    # tests/test_setup_check_passes.py: two sub-states with a pool of two (spawn start included)
    'sub-states with a pool of two':
        ((15.8, 14.8, 15.8), (11.7, 13.9, 14.5), '4.5 s, limit 13.5 s', 13.5, True),
    # tests/test_band_roll_stack.py
    'roll stack section, default numerics':
        ((36.1, 40.5, 38.5), (33.3, 38.5, 37.2), '5.9 s, limit 30 s', 30, False),
    'roll stack section, quick numerics':
        ((5.81, 7.18, 6.77), (7.4, 7.06, 6.62), '0.6 s, limit 6 s', 6, False),
    'diagnose with the roll stack, quick numerics':
        ((49.7, 48.6, 50.3), (50, 52.6, 48.7), '15 s, limit 45 s', 45, False),
    # tests/test_band_roll_stack_full.py
    'full-length roll stack section, tilted':
        ((12.6, 14, 14.2), (12.3, 12.2, 12.7), '2.9 s, limit 9 s', 9, False),
    # tests/test_band_stack_couplings.py
    'flatness loop with the stack bending':
        ((32.2, 34.4, 34), (34.2, 35.4, 31.8), '8 s, limit 24 s', 24, False),
    'foil gauge control with the kiss stiffness':
        ((53.4, 53.6, 48.7), (53.3, 51.3, 51.6), '12 s, limit 36 s', 36, False),
    # tests/test_band_spray_calibration.py
    'spray coefficient fit, thermal_camber':
        ((2.02, 1.97, 1.74), (1.91, 1.91, 2.09), 'limit 60 s', 60, False),
    'spray coefficient fit, roll_surface_temperature_after_stop':
        ((2.07, 2.36, 2.27), (2.25, 2.18, 2.13), 'limit 60 s', 60, False),
    # tests/test_foil_gauge.py
    'diagnose with the gauge at 1 mm':
        ((7.11, 7.53, 7.51), (7.59, 6.48, 7.82), 'limit 10 s', 10, False),
    # tests/test_roll_skin.py
    'nine roll-skin weights':
        ((6.22, 6.09, 6.15), (7.93, 6.64, 7.8), '3 s, limit 6 s', 6, False),
    'diagnose with the circumferential layout':
        ((40, 42.3, 39.9), (33, 39.9, 39.3), 'limit 60 s', 60, False),
    # tests/test_roll_stack.py
    'three converged stack states':
        ((2.86, 3.74, 2.97), (2.93, 3.25, 2.89), '0.2-0.3 s each, limit 1.5 s each', 4.5, False),
    # tests/test_roll_stack_full.py
    'one full stack state, default numerics':
        ((4.66, 6.6, 6.23), (5.62, 5.29, 5.58), '1.2-1.4 s, limit 3 s', 3, False),
    # tests/test_route_friction.py
    'lean set-up path on three logged forces':
        ((59.2, 54.1, 55.9), (55.9, 50.7, 50.3), 'limit 45 s', 45, False),
    # tests/test_halfspace_bite_cases.py
    'the 13 demo passes on the half-space model, cold':
        ((30.2, 32.1, 27.4), (34.2, 32.7, 33.2), 'limit 30 s', 30, False),
    # tests/test_roll_thermal.py
    'roll temperature, steady state, 2 m barrel':
        ((0.75, 0.61, 0.79), (0.8, 0.69, 0.68), 'limit 15 s', 15, False),
    'roll temperature, 300 s transient, 2 m barrel':
        ((2.8, 2.6, 2.69), (3.26, 2.85, 2.97), 'limit 20 s', 20, False),
    'controlled roll temperature run, one minute':
        ((0.16, 0.17, 0.16), (0.19, 0.16, 0.15), '0.5 s, limit 5 s', 5, False),
    # tests/test_band_buckling_fe.py
    'buckling FE, battery-foil-demo':
        ((8.02, 8.01, 8.12), (8.59, 7.89, 9.08), '6 s, limit 18 s', 18, False),
    'buckling FE, lengthwise-bands-demo':
        ((14.9, 16.2, 16.6), (17.3, 16.8, 17.9), '6 s, limit 18 s', 18, False),
}


def limit(name):
    """Twice the largest ratio measured for ``name`` on either interpreter."""
    a, b = GUARDS[name][:2]
    return 2 * max(a + b)


def seconds_limit(name):
    """The seconds limit the guard had before it became a ratio."""
    return GUARDS[name][3]


def reference_workload(rounds=REF_ROUNDS):
    """Seconds of the fixed workload, one run."""
    t = time.perf_counter()
    acc, d, xs = 0.0, {}, []
    for i in range(rounds):
        x = (i % 97) * 0.013 + 1.0
        acc += x * x / (x + 0.5) - acc * 1e-9
        d[i % 211] = acc
        xs.append(x)
        if len(xs) > 64:
            xs.clear()
    if acc != acc or len(d) != min(rounds, 211):      # keeps the work from being dropped
        raise AssertionError('reference workload')
    return time.perf_counter() - t


# the last record of each named guard in this process (read by the measuring script)
RECORDS = {}


class Reference:
    """Times a guarded block and the reference workload around it, in this process::

        with Reference('name') as ref:
            run_the_path()
        ref.seconds, ref.reference_s, ref.ratio

    ``reference_s`` is the mean of one run just before and one just after the block (the load
    the block met, on both sides of it)."""

    def __init__(self, name=None):
        self.name = name

    def __enter__(self):
        self.before_s = reference_workload()
        self._t = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.seconds = time.perf_counter() - self._t
        self.after_s = reference_workload()
        self.reference_s = 0.5 * (self.before_s + self.after_s)
        self.ratio = self.seconds / self.reference_s
        if self.name:
            RECORDS[self.name] = self.record()
        return False

    def record(self):
        return {'seconds': self.seconds, 'reference_s': self.reference_s, 'ratio': self.ratio}


def ratio_message(name, rec, lim):
    """The failure message: the run's seconds, the reference and the ratio against its limit."""
    return (f'{name}: {rec["seconds"]:.2f} s (over the {seconds_limit(name):g} s it was held to '
            f'before) against a reference workload of {rec["reference_s"]:.3f} s, '
            f'ratio {rec["ratio"]:.1f}, limit {lim:.1f} '
            '(the guarded path became several times slower than designed)')


def check(test, name, rec):
    """Assert the guard ``name`` of ``GUARDS`` on a record: it fails when the ratio is over its
    limit AND the seconds are over the limit the guard had before."""
    lim = limit(name)
    if rec['seconds'] <= seconds_limit(name):
        return
    test.assertLess(rec['ratio'], lim, ratio_message(name, rec, lim))
