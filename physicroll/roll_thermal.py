"""Transient, width-resolved work-roll temperature and thermal radius model (phase 2, W1).

Opt-in, standard-library-only. Every quantity is SI; every result is a plain
JSON-serialisable dict. Nothing here is plant-validated: the model turns a supplied spray
set-up, bite heat and switching history into a circumferentially averaged roll temperature
field and a thermal radius profile. All heat-transfer inputs are supplied by the caller.

Equations (tags: [V] read in a cited source, [D] derived, [M] from memory/unverified)
------------------------------------------------------------------------------------
Circumferentially averaged axisymmetric conduction in a solid cylinder, radius ``R``, barrel
length ``B``; ``z`` in [0, B] along the barrel, ``r`` in [0, R] [V: Yamaguchi et al. 2016;
Li et al. 2024]::

    rho*c*dT/dt = k_r*(1/r)*d/dr(r*dT/dr) + k_z*d2T/dz2       (k_r = k*scale, k_z = k)
    r = R:   -k_r*dT/dr = h(z,t)*(T - T_coolant) - q(z,t)
    r = 0:   symmetry;     z = 0, B:   adiabatic (neck/chock losses ignored, flagged)

- Bite heat flux (circumferential mean, only under the strip, cell-averaged at the strip
  edges) [D]: ``q = roll_heat_fraction_per_roll*bite_heat_per_width_w_m/(2*pi*R)``.
- Heat-transfer coefficient (circumferential mean) [D]:
  ``h = background_htc + spray_mean_htc*weight(z,t)``. Nozzle ``i`` at ``z_i`` with
  along-barrel footprint ``W_eff = 2*standoff*tan(angle/2)*cos(offset)`` [D] geometric;
  neither paper prints it [SN1 FT; SN3 FT]; catalogue widths are 6-14 % larger [SN5 VP;
  computed] (``footprint_width_m`` supplies the pattern width as built instead) and level
  ``s_i`` in [0, 1] adds ``s_i**n*pitch/W_eff`` inside ``[z_i - W_eff/2, z_i + W_eff/2]``
  (top-hat footprint by default; ``footprint_profile='parabolic'`` uses the density
  ``1.5*(1 - (2x/W)**2)``, a stand-in: parabolic is the makers' word [SN2 FT; SN5 VP], no
  measured profile is published; ``n = htc_flow_exponent``, 1 by default; a healthy header
  averages to 1).
  Default layout as ``band_signatures.spray_coverage``: ``n = floor(B/pitch)`` nozzles
  centred on the barrel.
- Thermal radius growth per axial station [V factor 1: Yamaguchi 2016; V factor 2(1+nu):
  Li 2024 -- the sources disagree; (1+nu) is the plane-strain (eps_z = 0) result and 1 the
  axially free result [D]]::

      dR(z,t) = factor*(2*alpha/R)*integral_0^R (T - T_ref) r dr
      factor = 1 ('axially_free', default) or (1 + nu) ('plane_strain')

  Each station uses its own radial integral (axial mechanical coupling ignored, flagged).
- Thermal crown = growth at strip centre minus the mean growth at the two strip edges.

Reference limits reproduced by the tests [D]: radially lumped limit (``scale`` large)
``dT/dt = a_z*T'' + 2q/(rho*c*R) - 2h(T-Tc)/(rho*c*R)`` with ``tau = rho*c*R/(2h)`` and axial
decay length ``l = sqrt(k_z*R/(2h))``; pure radial transient (Bessel series,
``zeta*J1(zeta) = Bi*J0(zeta)``); steady uniform ``T = Tc + q/h``; energy conservation.

Numerics
--------
Conservative finite volumes on a tensor grid: uniform cells in ``z``; ``radial_cells``
geometric cells in ``r`` refined toward the surface (surface cell ``0.08*R/radial_cells``,
i.e. 1 mm for R = 0.2 m and 16 cells; growth ratio solved so the cells fill R). The surface
node temperature follows from the flux balance ``q + h*(Tc - T_s) = k_r*(T_s - T_cell)/d``
(series conductance), so ``h -> 0`` and ``h -> inf`` are both exact limits.
Time stepping: Peaceman-Rachford ADI (second order, unconditionally stable because both split
operators are self-adjoint and non-positive in the capacity-weighted inner product), with the
surface source in the radial operator and Thomas solves along ``r`` and ``z``. After every
discontinuity (start of each segment) the first step is replaced by two backward-Euler
Lie-split half steps (Rannacher start-up, L-stable) to damp the stiff skin modes that a
Crank-Nicolson-type step would leave oscillating, including modes stiff in both r and z,
which Peaceman-Rachford does not damp at all for ``dt >> dz^2/a``; for the same reason the
internal step is capped at ``dz^2/a_z`` (2.3 s at 5 mm cells; ``time_step_s`` is the largest
step, flagged when subdivided). Both schemes conserve
energy exactly: the stored energy change of a step equals ``dt * (surface heat in - out)``
with the surface temperature of the intermediate state, which the ledger sums. The ADI
fixed point is the exact steady state; the start-up step adds an O(dt) splitting error.
Steady state: the same ADI operator used as an iterative solver (its fixed point is the exact
discrete steady state for any step) with a cyclic geometric sequence of pseudo-time steps
spanning the operator spectrum (Wachspress-type), in correction form with the radial solve
last. Convergence: capacity-weighted RMS residual / slowest-rate estimate <= 1e-6 K (an
error-bound estimate); if the residual stops falling (round-off floor, e.g. the very stiff
lumped-limit hook) a bound <= 1e-4 K is accepted and flagged. Reports residual and
iterations and flags non-convergence.

NOT modelled: the per-revolution surface temperature cycle (circumferential averaging), the
bite contact conductance and roll-strip temperature coupling (``q`` is supplied), spray flow
distribution inside a fan (top-hat footprint), spray drift, temperature-dependent
properties, neck/chock heat losses, axial mechanical coupling of the thermal expansion
(plane sections, each station free or plane strain), roll wear, roll bending and flattening.
"""
from dataclasses import dataclass
import json
import math
import time

SOURCES = {
    'yamaguchi_2016': 'Yamaguchi et al. (2016) ISIJ Int., '
                      'doi:10.2355/isijinternational.isijint-2016-173 (axisymmetric work-roll '
                      'temperature model; thermal expansion factor 1)',
    'li_2024': 'Li et al. (2024) Metals 14(2):166 (work-roll thermal model; expansion factor '
               '2(1+nu) for an infinitely long cylinder)',
    'dohmae_2012': 'Dohmae & Okamura (2012) Trans. SICE 48(4), doi:10.9746/sicetr.48.193 '
                   '(flatness response to one cooling zone: first order, tau ~ 20 s)',
    'yin_2003': 'Yin et al. (2003) foil-mill heat partition, abstract only (rolls+coolant '
                '0.67-0.89 of the heat)',
    'lloyd_2010': 'Lloyd (Lechler, 2010) "Fundamentals of roll cooling and control of flatness '
                  'at primary cold reduction"',
    'tucker_2006': 'Tucker (Lechler, 2006) "Flatness and profile ... spray actuators"',
    'innoval_cooling': 'Innoval Technology roll-cooling blogs (overall spray HTC 4.65-5.5 '
                       'kW/m2K, cold-mill example, coolant unspecified)',
}

STATUS_STEADY = 'UNVALIDATED_ROLL_THERMAL_STEADY_STATE'
STATUS_STEADY_FAILED = 'UNVALIDATED_ROLL_THERMAL_STEADY_STATE_NOT_CONVERGED'
STATUS_TRANSIENT = 'UNVALIDATED_ROLL_THERMAL_TRANSIENT'
EXPANSION_CONSTRAINTS = ('axially_free', 'plane_strain')
SURFACE_CELL_FRACTION = 0.08    # surface cell = 0.08*R/radial_cells (1 mm at R=0.2 m, n=16)
STEADY_TOLERANCE_K = 1e-6       # steady residual expressed as a temperature error bound
STEADY_MAX_ITERATIONS = 3000
STAGNATION_CYCLES = 4           # cycles without a 2x residual drop -> stop
STAGNATION_ACCEPT_K = 1e-4      # accept a stagnated residual below this error bound
ADI_AXIAL_STEP_FACTOR = 1.0     # internal step cap = factor * dz^2 / a_z (2.3 s at 5 mm)
STARTUP_SUBSTEPS = 2            # backward-Euler half steps replacing the first ADI step

_LIMITATIONS = [
    'Circumferentially averaged field: the per-revolution skin temperature cycle under the '
    'sprays and in the bite is not resolved.',
    'Bite heat flux, roll heat fraction and spray heat-transfer coefficients are caller '
    'inputs; no measured value for kerosene-based coolant sprays was found (planner estimate '
    '0.5-2 kW/m2K [D]).',
    'Top-hat nozzle footprints by default: the nozzle-pattern ripple is of unknown size: with '
    'a parabolic profile a healthy header still ripples by about -12 % / +7 % at 1.43 pitches '
    'and about +/-5 % at 3.2 [computed]; the top-hat value is not representative.',
    'Barrel ends adiabatic (neck and chock losses ignored); constant properties.',
    'Thermal expansion per axial station (no axial mechanical coupling); the expansion factor '
    'differs between sources (1 axially free vs 1+nu plane strain).',
    'Software verification against analytic limits only; no plant validation.',
]


# --------------------------------------------------------------------------- helpers
def _num(name, value, *, positive=False, nonnegative=False, lo=None, hi=None,
         lo_open=False, hi_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite SI number (not bool)')
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f'{name} must be > 0')
    if nonnegative and value < 0:
        raise ValueError(f'{name} must be >= 0')
    if lo is not None and (value <= lo if lo_open else value < lo):
        raise ValueError(f'{name} must be {">" if lo_open else ">="} {lo}')
    if hi is not None and (value >= hi if hi_open else value > hi):
        raise ValueError(f'{name} must be {"<" if hi_open else "<="} {hi}')
    return value


def _int(name, value, *, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'{name} must be an int (not bool)')
    if lo is not None and value < lo or hi is not None and value > hi:
        raise ValueError(f'{name} must be an int in [{lo}, {hi}]')
    return value


def _seq(name, value):
    if not isinstance(value, (list, tuple)):
        raise ValueError(f'{name} must be a list or tuple')
    return list(value)


def _checked(result):
    json.dumps(result, allow_nan=False)
    return result


def _interp(xs, ys, x):
    """Linear interpolation on increasing ``xs``; clamped outside."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    t = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + t * (ys[hi] - ys[lo])


def _overlap(a, b, c, d):
    return max(0.0, min(b, d) - max(a, c))


def _parabola_integral(a, b, x, w):
    """Exact integral of ``1.5*(1 - (2u/w)**2)`` over ``[a, b]`` intersected with the footprint
    ``[x - w/2, x + w/2]`` (u = z - x); the integral over the whole footprint is ``w``."""
    lo, hi = max(a, x - w / 2) - x, min(b, x + w / 2) - x
    if hi <= lo:
        return 0.0
    f = lambda u: 1.5 * (u - 4 * u ** 3 / (3 * w * w))  # noqa: E731
    return f(hi) - f(lo)


FOOTPRINT_PROFILES = ('tophat', 'parabolic')
FOOTPRINT_STAND_IN_BASIS = ('parabolic is the makers\' word [SN2 FT; SN5 VP]; the function '
                            '1.5*(1 - (2x/W)**2) is a stand-in, no measured profile is published')


# --------------------------------------------------------------------------- inputs
@dataclass(frozen=True)
class RollThermalProperties:
    """Work-roll steel properties (SI). ``radial_conductivity_scale`` multiplies ``k`` in r only
    (a test hook for the radially lumped limit; physically 1)."""
    radius_m: float
    barrel_length_m: float
    density_kg_m3: float = 7850.0
    specific_heat_j_kgk: float = 470.0
    conductivity_w_mk: float = 40.0
    expansion_coefficient_per_k: float = 11.7e-6
    poisson_ratio: float = 0.3
    radial_conductivity_scale: float = 1.0

    def validate(self):
        _num('radius_m', self.radius_m, positive=True, hi=2.0)
        _num('barrel_length_m', self.barrel_length_m, positive=True, hi=10.0)
        _num('density_kg_m3', self.density_kg_m3, lo=1000.0, hi=30000.0)
        _num('specific_heat_j_kgk', self.specific_heat_j_kgk, lo=100.0, hi=5000.0)
        _num('conductivity_w_mk', self.conductivity_w_mk, lo=1.0, hi=500.0)
        _num('expansion_coefficient_per_k', self.expansion_coefficient_per_k, positive=True,
             hi=1e-4)
        _num('poisson_ratio', self.poisson_ratio, lo=0.0, hi=0.5, hi_open=True)
        _num('radial_conductivity_scale', self.radial_conductivity_scale, lo=1e-3, hi=1e8)
        return self


@dataclass(frozen=True)
class SprayLayout:
    """SPEC29 package 9: the nozzles of a header whose spacing is not one number. Positions
    [m] from the barrel end of nozzle 1, strictly increasing; per nozzle its footprint width
    (None: the header's effective width) and its flow factor (the nozzle's flow against the
    header's reference nozzle). ``covered_length_m`` is the barrel length the nozzles own:
    each nozzle owns half the distance to each neighbour, the end nozzles mirror their one
    neighbour (for blocks of equal spacing, the sum of count times spacing) [derived in
    SPEC29]. Built by ``spray_rows`` from the validated ``layout`` of a header or row."""
    positions_m: tuple
    footprint_widths_m: tuple
    flow_factors: tuple
    covered_length_m: float
    # (first index, last index, spacing [m], words) per block, or per run of equal gaps of
    # entered positions: what the descriptions and flags name; not read by the model
    groups: tuple = ()

    def validate(self):
        n = len(self.positions_m)
        if n < 1 or len(self.footprint_widths_m) != n or len(self.flow_factors) != n:
            raise ValueError('layout: positions, footprint widths and flow factors need one '
                             'entry per nozzle')
        for i, x in enumerate(self.positions_m):
            _num(f'layout.positions_m[{i}]', x, nonnegative=True, hi=10.0)
        if any(b <= a for a, b in zip(self.positions_m, self.positions_m[1:])):
            raise ValueError('layout.positions_m must be strictly increasing')
        for i, w in enumerate(self.footprint_widths_m):
            if w is not None:
                _num(f'layout.footprint_widths_m[{i}]', w, positive=True, hi=5.0)
        for i, q in enumerate(self.flow_factors):
            _num(f'layout.flow_factors[{i}]', q, positive=True, hi=100.0)
        _num('layout.covered_length_m', self.covered_length_m, positive=True, hi=10.0)
        return self

    def local_spacings_m(self):
        """Per nozzle the length it owns (half the distance to each neighbour; an end nozzle
        mirrors its one neighbour; a single nozzle owns the covered length)."""
        x = self.positions_m
        if len(x) == 1:
            return [self.covered_length_m]
        gaps = [b - a for a, b in zip(x, x[1:])]
        return [gaps[0]] + [(a + b) / 2 for a, b in zip(gaps, gaps[1:])] + [gaps[-1]]


@dataclass(frozen=True, kw_only=True)
class SprayHeader:
    """Coolant spray header along the barrel (one header per work roll). Keyword-only (the
    spec's field order puts a required field after defaulted ones). SPEC29 package 9:
    ``layout`` (a ``SprayLayout``) gives the nozzles of a header of mixed spacing; without it
    every method runs the equal-spacing code unchanged."""
    nozzle_pitch_m: float
    standoff_m: float
    spray_angle_rad: float
    spray_mean_htc_w_m2k: float
    offset_angle_rad: float = 0.0
    first_nozzle_position_m: float | None = None
    background_htc_w_m2k: float = 50.0
    # SPEC22: opt-in header options; the defaults reproduce the earlier numbers bit for bit
    footprint_profile: str = 'tophat'
    footprint_width_m: float | None = None
    htc_flow_exponent: float = 1.0
    layout: SprayLayout | None = None

    def validate(self):
        _num('nozzle_pitch_m', self.nozzle_pitch_m, positive=True, hi=10.0)
        if self.layout is not None:
            if not isinstance(self.layout, SprayLayout):
                raise ValueError('layout must be a SprayLayout or None')
            self.layout.validate()
        _num('standoff_m', self.standoff_m, positive=True, hi=5.0)
        _num('spray_angle_rad', self.spray_angle_rad, positive=True, hi=math.radians(170))
        # 70 degrees: catalogue nozzles are sold with a 70 degree offset [SN5 VP]
        _num('offset_angle_rad', self.offset_angle_rad, nonnegative=True, hi=math.radians(70))
        if self.footprint_profile not in FOOTPRINT_PROFILES:
            raise ValueError('footprint_profile must be "tophat" or "parabolic"')
        if self.footprint_width_m is not None:
            if isinstance(self.footprint_width_m, bool) or not isinstance(
                    self.footprint_width_m, (int, float)) or not math.isfinite(
                    self.footprint_width_m) or not 0 < self.footprint_width_m <= 5.0:
                raise ValueError('footprint_width_m (the pattern width along the barrel) must '
                                 'be > 0 and <= 5 m')
        _num('htc_flow_exponent', self.htc_flow_exponent, lo=0.5, hi=1.0)
        if self.first_nozzle_position_m is not None:
            _num('first_nozzle_position_m', self.first_nozzle_position_m, nonnegative=True,
                 hi=10.0)
        _num('spray_mean_htc_w_m2k', self.spray_mean_htc_w_m2k, nonnegative=True, hi=1e5)
        _num('background_htc_w_m2k', self.background_htc_w_m2k, nonnegative=True, hi=1e5)
        return self

    @property
    def geometric_footprint_width_m(self):
        """Geometric along-barrel footprint ``2*standoff*tan(angle/2)*cos(offset)`` [D]."""
        self.validate()
        return (2 * self.standoff_m * math.tan(self.spray_angle_rad / 2)
                * math.cos(self.offset_angle_rad))

    @property
    def effective_footprint_width_m(self):
        """Along-barrel footprint: ``footprint_width_m`` when supplied (the pattern width as
        built), else the geometric value. Every reader of the header takes the width here."""
        if self.footprint_width_m is not None:
            self.validate()
            return float(self.footprint_width_m)
        return self.geometric_footprint_width_m

    @property
    def footprint_width_source(self):
        return 'geometric' if self.footprint_width_m is None else 'supplied'

    def nozzle_weight(self, level):
        """A nozzle's cooling weight at flow level ``level``: ``level**n`` (``level`` itself
        for the default n = 1, so that code path and numbers are unchanged)."""
        n = self.htc_flow_exponent
        return level if n == 1.0 else level ** n

    def nozzle_positions(self, barrel_length_m):
        """Nozzle positions [m] along the barrel (same default layout as spray_coverage); with
        a ``layout`` its positions, each on the barrel."""
        self.validate()
        length = _num('barrel_length_m', barrel_length_m, positive=True, hi=10.0)
        if self.layout is not None:
            if self.layout.positions_m[-1] > length * (1 + 1e-12):
                raise ValueError('the nozzles of the layout must lie on the barrel (last '
                                 f'nozzle at {self.layout.positions_m[-1]:.6g} m, barrel '
                                 f'{length:.6g} m)')
            return list(self.layout.positions_m)
        pitch = self.nozzle_pitch_m
        if pitch > length:
            raise ValueError('nozzle_pitch_m must not exceed barrel_length_m')
        if self.first_nozzle_position_m is None:
            count = max(1, int(math.floor(length / pitch + 1e-9)))
            first = (length - (count - 1) * pitch) / 2
        else:
            first = float(self.first_nozzle_position_m)
            if first > length:
                raise ValueError('first_nozzle_position_m must lie on the barrel')
            count = int(math.floor((length - first) / pitch + 1e-9)) + 1
        return [first + i * pitch for i in range(count)]

    def nozzle_footprint_widths_m(self, count):
        """Per nozzle its along-barrel footprint width [m]: the header's effective width, or
        with a ``layout`` each nozzle's own where entered."""
        w_eff = self.effective_footprint_width_m
        if self.layout is None:
            return [w_eff] * count
        return [w_eff if w is None else float(w) for w in self.layout.footprint_widths_m]

    def local_spacings_m(self, count):
        """Per nozzle the spacing it sits at: the pitch, or with a ``layout`` the length the
        nozzle owns (``SprayLayout.local_spacings_m``)."""
        if self.layout is None:
            return [self.nozzle_pitch_m] * count
        return self.layout.local_spacings_m()

    def weight_profile(self, z_cells, levels):
        """Cell-averaged spray COOLING weight at cell centres ``z_cells`` [m]: "how strongly
        the spray cools". Each nozzle enters with ``nozzle_weight(level)`` (``level**n``).

        The cells are contiguous and cover the barrel ``[0, B]``: their edges are the midpoints
        between centres, the outer edges mirror the neighbouring half-width, and ``B`` is the
        outer edge of the last cell. ``levels``: None (all 1.0) or one level in [0, 1] per
        nozzle. A healthy header averages to 1 away from the barrel ends.
        """
        return self._profile(z_cells, levels, self.nozzle_weight)

    def flow_profile(self, z_cells, levels):
        """Cell-averaged spray FLOW (liquid volume) profile at cell centres ``z_cells`` [m]:
        "how much liquid lands". Same cells and footprint geometry as ``weight_profile``, but
        each nozzle enters with its flow level itself (volume is linear in the flow level; the
        heat-transfer exponent ``htc_flow_exponent`` does not apply). Equals ``weight_profile``
        for n = 1."""
        return self._profile(z_cells, levels, float)

    def _profile(self, z_cells, levels, per_nozzle):
        """The one footprint-geometry profile builder; ``per_nozzle(level)`` -> nozzle weight."""
        self.validate()
        z = [_num(f'z_cells[{i}]', v) for i, v in enumerate(_seq('z_cells', z_cells))]
        if len(z) < 2 or any(b <= a for a, b in zip(z, z[1:])):
            raise ValueError('z_cells needs >= 2 strictly increasing cell centres')
        edges = [z[0] - (z[1] - z[0]) / 2]
        edges += [(a + b) / 2 for a, b in zip(z, z[1:])]
        edges.append(z[-1] + (z[-1] - z[-2]) / 2)
        if abs(edges[0]) > 1e-9 * max(1.0, edges[-1]):
            raise ValueError('z_cells must be cell centres of cells starting at z = 0')
        positions = self.nozzle_positions(edges[-1])
        lv = _levels(levels, len(positions))
        if self.layout is not None:
            return self._layout_profile(edges, positions, lv, per_nozzle)
        w_eff = self.effective_footprint_width_m
        height = self.nozzle_pitch_m / w_eff
        wts = [per_nozzle(s) for s in lv]
        parabolic = self.footprint_profile == 'parabolic'
        out = []
        for a, b in zip(edges, edges[1:]):
            acc = 0.0
            for x, s in zip(positions, wts):
                if s > 0:
                    if parabolic:
                        acc += s * _parabola_integral(a, b, x, w_eff)
                    else:
                        acc += s * _overlap(a, b, x - w_eff / 2, x + w_eff / 2)
            out.append(height * acc / (b - a))
        return out

    def _layout_profile(self, edges, positions, lv, per_nozzle):
        """SPEC29 package 9, the normalisation of a header of mixed spacing [derived in SPEC29]:
        ``L / sum(phi(q_i)) * sum(phi(s_i*q_i) * f_i(z) / w_i)`` with ``L`` the covered length,
        ``q_i`` the flow factor, ``s_i`` the level, ``f_i`` the footprint shape of nozzle ``i``
        (integral ``w_i``) and ``phi`` the per-nozzle weight (``level**n`` for the cooling
        weight, linear for the liquid). A healthy header averages 1 over its covered length;
        for an equal header this is ``pitch / w_eff * sum(f_i)``, the equal-spacing profile;
        a block at 26 mm gets 35/26 times the weight of a block of equal nozzles at 35 mm."""
        lay = self.layout
        widths = self.nozzle_footprint_widths_m(len(positions))
        q = lay.flow_factors
        scale = lay.covered_length_m / math.fsum(per_nozzle(qi) for qi in q)
        wts = [per_nozzle(s * qi) for s, qi in zip(lv, q)]
        parabolic = self.footprint_profile == 'parabolic'
        out = []
        for a, b in zip(edges, edges[1:]):
            acc = 0.0
            for x, s, w in zip(positions, wts, widths):
                if s > 0:
                    if parabolic:
                        acc += s * _parabola_integral(a, b, x, w) / w
                    else:
                        acc += s * _overlap(a, b, x - w / 2, x + w / 2) / w
            out.append(scale * acc / (b - a))
        return out


def _levels(levels, count):
    if levels is None:
        return [1.0] * count
    lv = _seq('nozzle_levels', levels)
    if len(lv) != count:
        raise ValueError(f'nozzle_levels needs one level per nozzle ({count}), got {len(lv)}')
    return [_num(f'nozzle_levels[{i}]', v, lo=0.0, hi=1.0) for i, v in enumerate(lv)]


@dataclass(frozen=True, kw_only=True)
class ThermalSegment:
    """Piecewise-constant operating interval (bite heat, strip position, coolant, valves).
    Keyword-only. ``strip_centre_m=None`` = barrel centre; ``nozzle_levels=None`` = all 1.0."""
    duration_s: float
    bite_heat_per_width_w_m: float
    roll_heat_fraction_per_roll: float
    strip_width_m: float
    coolant_temperature_k: float
    strip_centre_m: float | None = None
    nozzle_levels: tuple | list | None = None

    def validate(self):
        _num('duration_s', self.duration_s, positive=True, hi=1e7)
        _num('bite_heat_per_width_w_m', self.bite_heat_per_width_w_m, nonnegative=True,
             hi=1e8)
        _num('roll_heat_fraction_per_roll', self.roll_heat_fraction_per_roll, lo=0.0, hi=1.0)
        _num('strip_width_m', self.strip_width_m, positive=True, hi=10.0)
        _num('coolant_temperature_k', self.coolant_temperature_k, lo=200.0, hi=600.0)
        if self.strip_centre_m is not None:
            _num('strip_centre_m', self.strip_centre_m, nonnegative=True, hi=10.0)
        if self.nozzle_levels is not None:
            lv = _seq('nozzle_levels', self.nozzle_levels)
            for i, v in enumerate(lv):
                _num(f'nozzle_levels[{i}]', v, lo=0.0, hi=1.0)
        return self


# --------------------------------------------------------------------------- SPEC23 package 8
# Barrel ends and surface heat inputs (opt-in). Frames: ``z`` is the barrel coordinate of this
# module (0 at the NEAR barrel end, the end the width model's ``x = z - L/2 < 0`` side ends at;
# ``L`` the far end). Heat INTO the roll is positive. Everything is per work roll (one roll of
# the pair). A heater's ``power_w`` is the total power entering this roll's surface over its zone
# ``[start_m, end_m]`` (circumferential mean, uniform over the zone), in W; the flux it adds is
# ``power_w/(2*pi*R*(end_m - start_m))`` W/m2, cell-averaged at the zone ends (the bite-heat
# rule) [D]. The end face of the first and last axial cell column exchanges
# ``h_end*(T_s - T_end)`` per unit area with the series conductance of the half cell,
# ``1/(1/h_end + dz/(2*k_z))`` (the surface-node rule of the mantle) [D]; ``T_end`` is
# ``end_temperature_k`` or, when null, the segment's coolant temperature.
END_HEATERS_MAX = 4                     # SPEC23 package 8: at most 4 heaters
END_HTC_MAX_W_M2K = 1e9                 # input range (1e9 is a held end temperature in effect)
HEATER_POWER_MAX_W = 1e7                # input range of one heater's power
HEATER_KEYS = ('start_m', 'end_m', 'power_w')


def _end_pair(value):
    if isinstance(value, (list, tuple)):
        if len(value) != 2:
            raise ValueError('ends.end_htc_w_m2k must be one number or two numbers [z = 0, z = L]')
        pair = list(value)
    else:
        pair = [value, value]
    return tuple(_num(f'ends.end_htc_w_m2k[{i}]', v, nonnegative=True, hi=END_HTC_MAX_W_M2K)
                 for i, v in enumerate(pair))


@dataclass(frozen=True)
class RollEnds:
    """End loss at the two barrel ends and surface heaters (SPEC23 package 8; frames above).

    ``end_htc_w_m2k``: one number (both ends) or ``(h0, h1)`` at ``z = 0`` and ``z = L``, >= 0
    (0 = adiabatic, the default condition). ``end_temperature_k``: None = the coolant
    temperature. ``heaters``: up to 4 ``{'start_m', 'end_m', 'power_w'}`` zones inside the
    barrel, not overlapping, power >= 0. With both end coefficients zero and no heater the
    model's code path is the adiabatic one, bit for bit."""
    end_htc_w_m2k: tuple | list | float = (0.0, 0.0)
    end_temperature_k: float | None = None
    heaters: tuple | list = ()

    def validate(self, barrel_length_m=None):
        _end_pair(self.end_htc_w_m2k)
        if self.end_temperature_k is not None:
            _num('ends.end_temperature_k', self.end_temperature_k, lo=200.0, hi=600.0)
        hs = _seq('ends.heaters', self.heaters)
        if len(hs) > END_HEATERS_MAX:
            raise ValueError(f'ends.heaters takes at most {END_HEATERS_MAX} heaters')
        zones = []
        for i, h in enumerate(hs):
            where = f'ends.heaters[{i}]'
            if not isinstance(h, dict) or set(h) != set(HEATER_KEYS):
                raise ValueError(f'{where} must be an object with exactly the keys '
                                 f'{list(HEATER_KEYS)}')
            a = _num(f'{where}.start_m', h['start_m'], nonnegative=True, hi=10.0)
            b = _num(f'{where}.end_m', h['end_m'], positive=True, hi=10.0)
            _num(f'{where}.power_w', h['power_w'], nonnegative=True, hi=HEATER_POWER_MAX_W)
            if b <= a:
                raise ValueError(f'{where}.end_m must exceed start_m (a heater zone has a length)')
            if barrel_length_m is not None and b > barrel_length_m * (1 + 1e-12):
                raise ValueError(f'{where} must lie on the barrel: end_m {b:.6g} m is beyond the '
                                 f'barrel end at {barrel_length_m:.6g} m')
            zones.append((a, b, i))
        zones.sort()
        for (a0, b0, i0), (a1, b1, i1) in zip(zones, zones[1:]):
            if a1 < b0:
                raise ValueError(f'ends.heaters[{i0}] and ends.heaters[{i1}] overlap '
                                 f'({a0:.6g} to {b0:.6g} m and {a1:.6g} to {b1:.6g} m)')
        return self

    @property
    def end_htc_pair(self):
        return _end_pair(self.end_htc_w_m2k)

    @property
    def heater_list(self):
        return [dict(h) for h in _seq('ends.heaters', self.heaters)]

    @property
    def active(self):
        """False when the model's code path is the adiabatic one (both ends 0, no heater)."""
        return any(h > 0.0 for h in self.end_htc_pair) or bool(self.heater_list)

    def describe(self):
        return {'end_htc_w_m2k': list(self.end_htc_pair),
                'end_temperature_k': self.end_temperature_k, 'heaters': self.heater_list,
                'frame': ENDS_FRAME}


ENDS_FRAME = ('barrel coordinate z from the near barrel end (z = 0; the side x < 0 of the mill '
              'coordinate) to the far end (z = L); heat into the roll positive; per work roll; '
              'heater power in W into this roll\'s surface over its zone (circumferential mean, '
              'uniform over the zone); end coefficients in W/m2K over the end face of the barrel')
ENDS_LIMITATION = ('Barrel ends: the end loss as entered (the end face exchanges heat through the '
                   'half-cell conductance); neck and chock conduction paths are not modelled; '
                   'constant properties.')
HEATER_LIMITATION = ('Surface heaters: the power entered at the roll surface, circumferential '
                     'mean, uniform over the zone; no inductor efficiency or field model.')


def _check_ends(ends, roll):
    if ends is None:
        return None
    if not isinstance(ends, RollEnds):
        raise ValueError('ends must be RollEnds or None')
    return ends.validate(roll.barrel_length_m)


# --------------------------------------------------------------------------- SPEC23 package 9
# A header of several rows per work roll (opt-in). ``rows`` is a list of
# ``(SprayHeader, flow_share, coolant_temperature_k or None)``: each row's SprayHeader gives its
# geometry, footprint and flow exponent (its two coefficient fields are not read); the spray
# coefficient and the background coefficient are those of the header passed beside it (the
# header total). The mantle coefficient is the sum over rows [derived in SPEC23]
#     h(z) = h_bg + h_spray*sum_r share_r*weight_r(z)
# with each row's weight its own ``weight_profile`` (a healthy row averages to 1, so a healthy
# header averages to 1); with a coolant temperature per row the coolant term is the heat flux
#     h_bg*(T - T_c) + sum_r h_spray*share_r*weight_r(z)*(T - T_r)
# (a row hotter than the roll heats it). Nozzle levels and flat nozzle indices run over the rows
# in order: row 0's nozzles first. ``rows=None`` is the single-row code path, bit for bit; one
# row of share 1 with the header's own geometry and no own coolant temperature reproduces it
# float for float.
SPRAY_ROWS_MAX = 4                  # SPEC23 package 9: 1 to 4 rows per work roll
SPRAY_ROWS_SHARE_TOL = 1e-9         # SPEC23 package 9: the shares sum to 1 within this
ROWS_FRAME = ('per work roll (one header of rows on each work roll, the same on both); flow '
              'share = the row\'s fraction of the header\'s total flow (the spray coefficient of '
              'the header is the header total); flat nozzle index over the rows in order, row 0 '
              'first; coolant temperature per row in K; circumferential mean (which side of the '
              'roll a row sprays from is not resolved)')
ROWS_LIMITATION = ('Spray rows as entered: each row adds its own cooling weight with its flow '
                   'share (no interaction between rows or banks, no valve dynamics, pulse timing '
                   'or minimum on and off time); circumferential mean, so the side and arc of a '
                   'row are not resolved.')


def _check_rows(rows, roll):
    """Validated ``rows`` (a list of ``(SprayHeader, share, coolant_k or None)``) or None."""
    if rows is None:
        return None
    rs = _seq('rows', rows)
    if not 1 <= len(rs) <= SPRAY_ROWS_MAX:
        raise ValueError(f'rows takes 1 to {SPRAY_ROWS_MAX} spray rows, got {len(rs)}')
    out = []
    for i, r in enumerate(rs):
        if not isinstance(r, (list, tuple)) or len(r) != 3:
            raise ValueError(f'rows[{i}] must be (SprayHeader, flow_share, coolant_temperature_k '
                             'or None)')
        hdr, share, temp = r
        if not isinstance(hdr, SprayHeader):
            raise ValueError(f'rows[{i}] must start with a SprayHeader')
        try:
            hdr.nozzle_positions(roll.barrel_length_m)
        except ValueError as exc:
            raise ValueError(f'rows[{i}]: {exc}') from None
        share = _num(f'rows[{i}].flow_share', share, lo=0.0, lo_open=True, hi=1.0)
        if temp is not None:
            temp = _num(f'rows[{i}].coolant_temperature_k', temp, lo=200.0, hi=600.0)
        out.append((hdr, share, temp))
    total = math.fsum(s for _, s, _ in out)
    if abs(total - 1.0) > SPRAY_ROWS_SHARE_TOL:
        raise ValueError(f'the flow shares of the rows must sum to 1 within '
                         f'{SPRAY_ROWS_SHARE_TOL:g} (they sum to {total:.12g})')
    return out


def row_nozzle_counts(rows, barrel_length_m):
    """Nozzles per row (the flat index of row ``r``'s first nozzle is the sum of the counts
    before it)."""
    return [len(h.nozzle_positions(barrel_length_m)) for h, _, _ in rows]


def _split_levels(rows, levels, barrel_length_m):
    counts = row_nozzle_counts(rows, barrel_length_m)
    lv = _levels(levels, sum(counts))
    out, k = [], 0
    for c in counts:
        out.append(lv[k:k + c])
        k += c
    return out, lv


def _rows_profile(rows, z_cells, levels, kind):
    z = _seq('z_cells', z_cells)
    if len(z) < 2:
        raise ValueError('z_cells needs >= 2 strictly increasing cell centres')
    length = z[-1] + (z[-1] - z[-2]) / 2
    per_lv, _ = _split_levels(rows, levels, length)
    prof = [getattr(h, kind)(z, lv) for (h, _, _), lv in zip(rows, per_lv)]
    return [math.fsum(s * p[j] for (_, s, _), p in zip(rows, prof)) for j in range(len(z))]


def rows_weight_profile(rows, z_cells, levels):
    """Cooling weight of a header of rows: ``sum_r share_r*weight_r(z)``, each row's
    ``weight_profile`` at its own levels (``level**n`` per row) [derived in SPEC23]. ``levels``:
    None (all 1.0) or one level per nozzle over the rows in order."""
    return _rows_profile(rows, z_cells, levels, 'weight_profile')


def rows_flow_profile(rows, z_cells, levels):
    """Liquid that lands, for a header of rows: ``sum_r share_r*flow_r(z)``, each row's
    ``flow_profile`` (linear in its level; the heat-transfer exponent does not apply). A healthy
    header averages to 1 of the header's total flow per barrel length."""
    return _rows_profile(rows, z_cells, levels, 'flow_profile')


# --------------------------------------------------------------------------- grid / problem
class _Grid:
    def __init__(self, roll, axial_cell_m, radial_cells):
        length, radius = roll.barrel_length_m, roll.radius_m
        cell = _num('axial_cell_m', axial_cell_m, positive=True, hi=length / 2)
        self.nz = max(2, int(round(length / cell)))
        if self.nz > 20000:
            raise ValueError('axial_cell_m gives more than 20000 axial cells')
        self.nr = _int('radial_cells', radial_cells, lo=3, hi=200)
        self.dz = length / self.nz
        self.z = [(j + 0.5) * self.dz for j in range(self.nz)]
        w0 = SURFACE_CELL_FRACTION * radius / self.nr
        target = radius / w0          # sum_{k<n} g^k = target
        lo, hi = 1.0 + 1e-12, 2.0
        while sum(hi ** k for k in range(self.nr)) < target:
            hi *= 2
        for _ in range(200):
            mid = (lo + hi) / 2
            if sum(mid ** k for k in range(self.nr)) < target:
                lo = mid
            else:
                hi = mid
        g = (lo + hi) / 2
        widths = [w0 * g ** k for k in range(self.nr)]       # from the surface inward
        widths.reverse()
        scale = radius / sum(widths)
        faces = [0.0]
        for w in widths:
            faces.append(faces[-1] + w * scale)
        faces[-1] = radius
        self.ratio, self.surface_cell = g, faces[-1] - faces[-2]
        self.rf = faces
        self.rc = [(a + b) / 2 for a, b in zip(faces, faces[1:])]
        self.vol = [(b * b - a * a) / 2 for a, b in zip(faces, faces[1:])]   # per rad, per m

    def describe(self):
        return {'axial_cells': self.nz, 'axial_cell_m': self.dz, 'radial_cells': self.nr,
                'surface_cell_m': self.surface_cell, 'radial_growth_ratio': self.ratio,
                'r_m': list(self.rc), 'r_faces_m': list(self.rf)}


class _Problem:
    """Discrete operators for one piecewise-constant segment."""

    def __init__(self, roll, header, segment, grid, ends=None, rows=None):
        self.g = grid
        radius, length = roll.radius_m, roll.barrel_length_m
        rho_c = roll.density_kg_m3 * roll.specific_heat_j_kgk
        k_r = roll.conductivity_w_mk * roll.radial_conductivity_scale
        self.cap = [rho_c * v for v in grid.vol]
        self.cond = [k_r * grid.rf[k + 1] / (grid.rc[k + 1] - grid.rc[k])
                     for k in range(grid.nr - 1)]
        self.cz = roll.conductivity_w_mk / (rho_c * grid.dz ** 2)
        width = segment.strip_width_m
        centre = length / 2 if segment.strip_centre_m is None else segment.strip_centre_m
        tol = 1e-9 * length
        if centre - width / 2 < -tol or centre + width / 2 > length + tol:
            raise ValueError('strip must lie on the barrel: centre +- width/2 within [0, B]')
        self.strip_centre, self.strip_width = centre, width
        q0 = (segment.roll_heat_fraction_per_roll * segment.bite_heat_per_width_w_m
              / (2 * math.pi * radius))
        a, b = centre - width / 2, centre + width / 2
        dz = grid.dz
        self.q = [q0 * _overlap(j * dz, (j + 1) * dz, a, b) / dz for j in range(grid.nz)]
        # SPEC23 package 8: end exchange and heaters only when entered (else the code path and
        # every float are the adiabatic ones)
        self.end, self.heaters, self.ends = None, [], None
        if ends is not None and ends.active:
            ends.validate(length)
            self.ends = ends
            self.heaters = ends.heater_list
            if self.heaters:
                qh = [0.0] * grid.nz
                for h in self.heaters:
                    flux = h['power_w'] / (2 * math.pi * radius * (h['end_m'] - h['start_m']))
                    for j in range(grid.nz):
                        ov = _overlap(j * dz, (j + 1) * dz, h['start_m'], h['end_m'])
                        if ov > 0.0:
                            qh[j] += flux * ov / dz
                self.q = [q + v for q, v in zip(self.q, qh)]
            pair = ends.end_htc_pair
            if any(h > 0.0 for h in pair):
                k_z = roll.conductivity_w_mk
                ge = [0.0 if h == 0.0 else 1.0 / (1.0 / h + dz / (2.0 * k_z)) for h in pair]
                t_end = (segment.coolant_temperature_k if ends.end_temperature_k is None
                         else float(ends.end_temperature_k))
                self.end = {'ge': ge, 'ce': [g / (rho_c * dz) for g in ge], 't_end': t_end}
        self.rows, self.row_weights, self.row_temps, self.ht = rows, None, None, None
        self.tc = segment.coolant_temperature_k
        levels = segment.nozzle_levels
        if rows is None:
            positions = header.nozzle_positions(length)
            self.levels = _levels(levels, len(positions))
            self.positions = positions
            weight = header.weight_profile(grid.z, self.levels)
        else:                               # SPEC23 package 9: the rows' weights add
            per_lv, self.levels = _split_levels(rows, levels, length)
            self.positions = [x for h, _, _ in rows for x in h.nozzle_positions(length)]
            ws = [h.weight_profile(grid.z, lv) for (h, _, _), lv in zip(rows, per_lv)]
            self.row_weights = ws
            weight = [math.fsum(s * w[j] for (_, s, _), w in zip(rows, ws))
                      for j in range(grid.nz)]
            self.row_temps = [self.tc if t is None else t for _, _, t in rows]
            if any(t != self.tc for t in self.row_temps):
                bg, hs = header.background_htc_w_m2k, header.spray_mean_htc_w_m2k
                # h*T_coolant as a heat-flux coefficient sum: one coolant temperature per row
                self.ht = [bg * self.tc + hs * math.fsum(
                    s * w[j] * t for (_, s, _), w, t in zip(rows, ws, self.row_temps))
                    for j in range(grid.nz)]
        self.weight = weight
        self.h = [header.background_htc_w_m2k + header.spray_mean_htc_w_m2k * w for w in weight]
        kk = k_r / (radius - grid.rc[-1])
        self.kk = kk
        # surface: flux into last cell per rad per m = S_j - Gs_j * T_last
        self.gs = [radius * kk * h / (kk + h) for h in self.h]
        if self.ht is None:
            self.src = [radius * kk * (q + h * self.tc) / (kk + h)
                        for q, h in zip(self.q, self.h)]
        else:
            self.src = [radius * kk * (q + ht) / (kk + h)
                        for q, h, ht in zip(self.q, self.h, self.ht)]
        self.radius = radius

    def surface_temperature(self, t_last):
        kk, tc = self.kk, self.tc
        if self.ht is not None:
            return [(q + ht + kk * t) / (kk + h)
                    for q, h, ht, t in zip(self.q, self.h, self.ht, t_last)]
        return [(q + h * tc + kk * t) / (kk + h) for q, h, t in zip(self.q, self.h, t_last)]

    def heat_rates(self, t_last):
        """(in, out) surface heat rates [W] for the whole roll at the given last-row state."""
        ts = self.surface_temperature(t_last)
        area = 2 * math.pi * self.radius * self.g.dz
        hin = area * sum(self.q)
        if self.ht is not None:
            hout = area * sum(h * t - ht for h, ht, t in zip(self.h, self.ht, ts))
        else:
            hout = area * sum(h * (t - self.tc) for h, t in zip(self.h, ts))
        return hin, hout

    def row_heat_out(self, t_last, header):
        """SPEC23 package 9: (heat removed by each row, by the background) [W] at the state
        (rows only); they add up to the mantle loss of ``heat_rates``."""
        ts = self.surface_temperature(t_last)
        area = 2 * math.pi * self.radius * self.g.dz
        hs, bg = header.spray_mean_htc_w_m2k, header.background_htc_w_m2k
        per = [area * hs * s * math.fsum(wj * (t - tr) for wj, t in zip(w, ts))
               for (_, s, _), w, tr in zip(self.rows, self.row_weights, self.row_temps)]
        return per, area * bg * math.fsum(t - self.tc for t in ts)

    def end_heat_in(self, rows):
        """(near, far) heat rates INTO the roll through the two barrel end faces [W] at the
        state ``rows`` (zero without an entered end loss)."""
        if self.end is None:
            return 0.0, 0.0
        ge, te, vol = self.end['ge'], self.end['t_end'], self.g.vol
        near = 2 * math.pi * ge[0] * math.fsum(v * (te - r[0]) for v, r in zip(vol, rows))
        far = 2 * math.pi * ge[1] * math.fsum(v * (te - r[-1]) for v, r in zip(vol, rows))
        return near, far

    def end_total(self, rows):
        near, far = self.end_heat_in(rows)
        return near + far

    # ---- factorisations (cached per implicit coefficient omega)
    def rsolver(self, omega):
        nr, cap, cond = self.g.nr, self.cap, self.cond
        lower = [0.0] + [-omega * cond[k - 1] / cap[k] for k in range(1, nr)]
        upper = [-omega * cond[k] / cap[k] for k in range(nr - 1)] + [0.0]
        diag = [1 + omega * ((cond[k - 1] if k > 0 else 0.0) + cond[k]) / cap[k]
                for k in range(nr - 1)]
        m = [0.0] * nr
        inv = [0.0] * (nr - 1)
        piv = diag[0]
        inv[0] = 1 / piv
        for k in range(1, nr - 1):
            m[k] = lower[k] / piv
            piv = diag[k] - m[k] * upper[k - 1]
            inv[k] = 1 / piv
        m[nr - 1] = lower[nr - 1] / piv
        clast = cap[-1]
        base = 1 + omega * cond[-1] / clast
        inv_last = [1 / (base + omega * gs / clast - m[nr - 1] * upper[nr - 2])
                    for gs in self.gs]
        src = [omega * s / clast for s in self.src]
        # explicit (I + omega*Lr) coefficients
        e_self = [1 - omega * ((cond[k - 1] if k > 0 else 0.0) + cond[k]) / cap[k]
                  for k in range(nr - 1)]
        e_last = [1 - omega * (cond[-1] + gs) / clast for gs in self.gs]
        return {'m': m, 'inv': inv, 'upper': upper, 'inv_last': inv_last, 'src': src,
                'lo': [-x for x in lower], 'up': [-x for x in upper], 'e_self': e_self,
                'e_last': e_last}

    def zsolver(self, omega):
        nz, c = self.g.nz, omega * self.cz
        diag = [1 + 2 * c] * nz
        diag[0] = diag[-1] = 1 + c
        end = None
        if self.end is not None:            # SPEC23 package 8: end exchange in the z operator
            a0, a1 = omega * self.end['ce'][0], omega * self.end['ce'][1]
            diag[0] += a0
            diag[-1] += a1
            te = self.end['t_end']
            end = (a0, a1, a0 * te, a1 * te)
        m = [0.0] * nz
        inv = [0.0] * nz
        piv = diag[0]
        inv[0] = 1 / piv
        for j in range(1, nz):
            m[j] = -c / piv
            piv = diag[j] - m[j] * (-c)
            inv[j] = 1 / piv
        out = {'m': m, 'inv': inv, 'off': -c, 'c': c}
        if end is not None:
            out['end'] = end
        return out


def _r_implicit(rs, rows, source=True):
    """Solve (I - omega*Lr) X = rows [+ omega*S/C surface source] column-wise."""
    m, inv, upper = rs['m'], rs['inv'], rs['upper']
    nr = len(rows)
    y = [None] * nr
    y[0] = rows[0]
    for k in range(1, nr - 1):
        mk, prev = m[k], y[k - 1]
        y[k] = [d - mk * p for d, p in zip(rows[k], prev)]
    ml, prev = m[nr - 1], y[nr - 2]
    if source:
        last = [(d + s - ml * p) * iv for d, s, p, iv in
                zip(rows[nr - 1], rs['src'], prev, rs['inv_last'])]
    else:
        last = [(d - ml * p) * iv for d, p, iv in zip(rows[nr - 1], prev, rs['inv_last'])]
    x = [None] * nr
    x[nr - 1] = last
    for k in range(nr - 2, -1, -1):
        uk, ik, nxt = upper[k], inv[k], x[k + 1]
        x[k] = [(d - uk * n) * ik for d, n in zip(y[k], nxt)]
    return x


def _r_explicit(rs, rows):
    """(I + omega*Lr) rows + omega*S/C."""
    lo, up, es = rs['lo'], rs['up'], rs['e_self']
    nr = len(rows)
    out = [None] * nr
    out[0] = [es[0] * t + up[0] * n for t, n in zip(rows[0], rows[1])]
    for k in range(1, nr - 1):
        a, b, e = lo[k], up[k], es[k]
        out[k] = [e * t + a * p + b * n for t, p, n in zip(rows[k], rows[k - 1], rows[k + 1])]
    a = lo[nr - 1]
    out[nr - 1] = [e * t + a * p + s for e, t, p, s in
                   zip(rs['e_last'], rows[nr - 1], rows[nr - 2], rs['src'])]
    return out


def _z_implicit(zs, rows, source=True):
    m, inv, off = zs['m'], zs['inv'], zs['off']
    nz = len(m)
    end = zs.get('end')
    if end is not None and source:      # SPEC23 package 8: omega*ce*T_end at the end cells
        rows = [[r[0] + end[2]] + r[1:-1] + [r[-1] + end[3]] for r in rows]
    out = []
    rng = range(nz - 2, -1, -1)
    for row in rows:
        y = [0.0] * nz
        prev = 0.0
        for j in range(nz):
            prev = row[j] - m[j] * prev
            y[j] = prev
        xn = y[-1] * inv[-1]
        y[-1] = xn
        for j in rng:
            xn = (y[j] - off * xn) * inv[j]
            y[j] = xn
        out.append(y)
    return out


def _z_explicit(zs, rows):
    c = zs['c']
    e = 1 - 2 * c
    out = []
    for row in rows:
        left = [row[0]] + row[:-1]
        right = row[1:] + [row[-1]]
        out.append([e * t + c * (a + b) for t, a, b in zip(row, left, right)])
    end = zs.get('end')
    if end is not None:                 # SPEC23 package 8: omega*ce*(T_end - T) at the ends
        for o, row in zip(out, rows):
            o[0] += end[2] - end[0] * row[0]
            o[-1] += end[3] - end[1] * row[-1]
    return out


class _Stepper:
    def __init__(self, prob):
        self.p = prob
        self.cache = {}

    def _get(self, kind, omega):
        key = (kind, omega)
        if key not in self.cache:
            self.cache[key] = (self.p.rsolver(omega) if kind == 'r' else self.p.zsolver(omega))
        return self.cache[key]

    def pr_step(self, rows, dt):
        """Peaceman-Rachford step; returns (new rows, intermediate last row)."""
        w = dt / 2
        rs, zs = self._get('r', w), self._get('z', w)
        star = _r_implicit(rs, _z_explicit(zs, rows))
        new = _z_implicit(zs, _r_explicit(rs, star))
        return new, star[-1]

    def delta_step(self, rows, dt):
        """Peaceman-Rachford step in correction form for the steady iteration (round-off
        scales with the residual): (I - w Lz) d1 = w F(T); (I - w Lr) d2 = w F(T + d1).
        The radial solve comes last so that round-off injected into the stiff radial modes
        (very stiff in the lumped-limit test hook) is removed within the same step."""
        w = dt / 2
        rs, zs = self._get('r', w), self._get('z', w)
        d1 = _z_implicit(zs, [[w * x for x in row] for row in _rate(self.p, rows)], False)
        star = [[a + b for a, b in zip(r, d)] for r, d in zip(rows, d1)]
        d2 = _r_implicit(rs, [[w * x for x in row] for row in _rate(self.p, star)], False)
        return [[a + b for a, b in zip(r, d)] for r, d in zip(star, d2)]

    def be_step(self, rows, dt):
        """Backward-Euler Lie-split step (r then z): L-stable in each direction, so it also
        removes modes that are stiff in BOTH directions, which Peaceman-Rachford (and the
        Douglas factorisation) leave undamped at large steps. Its fixed point differs from
        the exact steady state by an O(dt) splitting error (tiny; start-up use only).
        Returns (new rows, intermediate last row at which the surface flux applies)."""
        rs, zs = self._get('r', dt), self._get('z', dt)
        star = _r_implicit(rs, rows)
        return _z_implicit(zs, star), star[-1]


def _rate(prob, rows):
    """Rows of dT/dt [K/s] implied by the discrete operator (with sources) at ``rows``."""
    nr, cap, cond, cz = prob.g.nr, prob.cap, prob.cond, prob.cz
    out = []
    for k in range(nr):
        row = rows[k]
        left = [row[0]] + row[:-1]
        right = row[1:] + [row[-1]]
        ck = cap[k]
        if k == nr - 1:
            g = cond[k - 1] / ck
            out.append([cz * (a + b - 2 * t) + g * (p - t) + (s - gs * t) / ck
                        for t, a, b, p, s, gs in
                        zip(row, left, right, rows[k - 1], prob.src, prob.gs)])
        elif k == 0:
            g = cond[0] / ck
            out.append([cz * (a + b - 2 * t) + g * (n - t)
                        for t, a, b, n in zip(row, left, right, rows[1])])
        else:
            g0, g1 = cond[k - 1] / ck, cond[k] / ck
            out.append([cz * (a + b - 2 * t) + g0 * (p - t) + g1 * (n - t)
                        for t, a, b, p, n in zip(row, left, right, rows[k - 1], rows[k + 1])])
    if prob.end is not None:            # SPEC23 package 8: end exchange of the end columns
        c0, c1 = prob.end['ce']
        te = prob.end['t_end']
        for o, row in zip(out, rows):
            o[0] += c0 * (te - row[0])
            o[-1] += c1 * (te - row[-1])
    return out


def _residual(prob, rows):
    """(max |dT/dt|, capacity-weighted RMS dT/dt) [K/s] implied at state ``rows``.

    The weighted RMS divided by the slowest decay rate bounds the capacity-weighted RMS
    temperature error (the operator is self-adjoint in that inner product)."""
    rate = _rate(prob, rows)
    worst = max(max(abs(x) for x in row) for row in rate)
    acc = sum(c * sum(x * x for x in row) for c, row in zip(prob.cap, rate))
    return worst, math.sqrt(acc / (sum(prob.cap) * prob.g.nz))


# --------------------------------------------------------------------------- post-processing
def _expansion_factor(roll, constraint):
    if constraint not in EXPANSION_CONSTRAINTS:
        raise ValueError(f'expansion_constraint must be one of {EXPANSION_CONSTRAINTS}')
    return 1.0 if constraint == 'axially_free' else 1.0 + roll.poisson_ratio


def _profiles(prob, rows, t_ref, factor, roll):
    g = prob.g
    area = roll.radius_m ** 2 / 2
    mean = [sum(v * rows[k][j] for k, v in enumerate(g.vol)) / area for j in range(g.nz)]
    coef = factor * roll.expansion_coefficient_per_k * roll.radius_m
    growth = [coef * (t - t_ref) for t in mean]
    surface = prob.surface_temperature(rows[-1])
    return mean, growth, surface


def _crown(z, growth, centre, width):
    c = _interp(z, growth, centre)
    e = (_interp(z, growth, centre - width / 2) + _interp(z, growth, centre + width / 2)) / 2
    return c - e


def _stored_energy_j(prob, rows):
    g = prob.g
    return 2 * math.pi * g.dz * sum(c * sum(row) for c, row in zip(prob.cap, rows))


def _field(grid, rows):
    return {'r_m': list(grid.rc), 'z_m': list(grid.z),
            'temperature_k': [list(r) for r in rows]}


def _initial_rows(initial, grid, tc):
    if isinstance(initial, str):
        if initial != 'uniform_coolant':
            raise ValueError("initial must be 'uniform_coolant' or a previous result's field")
        return [[tc] * grid.nz for _ in range(grid.nr)]
    if not isinstance(initial, dict):
        raise ValueError("initial must be 'uniform_coolant' or a previous result's field")
    field = initial.get('field', initial)
    if not isinstance(field, dict) or not {'r_m', 'z_m', 'temperature_k'} <= set(field):
        raise ValueError('initial field needs r_m, z_m and temperature_k')
    r, z, temp = field['r_m'], field['z_m'], field['temperature_k']
    if (not isinstance(r, list) or not isinstance(z, list) or len(r) != grid.nr
            or len(z) != grid.nz
            or any(abs(a - b) > 1e-9 for a, b in zip(r, grid.rc))
            or any(abs(a - b) > 1e-9 for a, b in zip(z, grid.z))):
        raise ValueError('initial field grid does not match this run (same roll, '
                         'axial_cell_m and radial_cells required)')
    if not isinstance(temp, list) or len(temp) != grid.nr:
        raise ValueError('initial temperature_k must have one row per radial cell')
    rows = []
    for k, row in enumerate(temp):
        if not isinstance(row, list) or len(row) != grid.nz:
            raise ValueError('initial temperature_k rows must have one value per axial cell')
        rows.append([_num(f'initial temperature [{k}]', v, lo=150.0, hi=1500.0) for v in row])
    return rows


def _common(roll, header, axial_cell_m, radial_cells, expansion_constraint):
    if not isinstance(roll, RollThermalProperties):
        raise ValueError('roll must be RollThermalProperties')
    if not isinstance(header, SprayHeader):
        raise ValueError('header must be SprayHeader')
    roll.validate()
    header.validate()
    factor = _expansion_factor(roll, expansion_constraint)
    return _Grid(roll, axial_cell_m, radial_cells), factor


def _threshold_basis():
    return ('Conduction equation and boundary conditions [V: Yamaguchi 2016, Li 2024]; bite '
            'heat flux and spray weight construction [D]; spray HTC values supplied by the '
            'caller (no source value for kerosene sprays; planner estimate [D]); expansion '
            'factor 1 or 1+nu [D] (sources disagree); numerical tolerances analyst choice.')


def _base_flags(prob, header):
    flags = ['BARREL_ENDS_ADIABATIC', 'AXIAL_MECHANICAL_COUPLING_IGNORED',
             'CIRCUMFERENTIALLY_AVERAGED']
    if any(lv < 1.0 for lv in prob.levels):
        flags.append('NOZZLES_REDUCED_OR_OFF')
    hdrs = [header] if prob.rows is None else [h for h, _, _ in prob.rows]
    if all(h.layout is None for h in hdrs):
        ratios = [(h.effective_footprint_width_m, h) for h in hdrs]
        if any(h.footprint_profile == 'tophat'
               and abs(w / h.nozzle_pitch_m - round(w / h.nozzle_pitch_m)) > 1e-6
               for w, h in ratios):
            flags.append('TOP_HAT_FOOTPRINTS_GIVE_PITCH_PERIODIC_HTC')
        if any(w < h.nozzle_pitch_m for w, h in ratios):
            flags.append('NO_NOMINAL_OVERLAP_GAPS_BETWEEN_FANS')
    else:       # SPEC29 package 9: each nozzle's width against the spacing it sits at
        pairs = []
        for h in hdrs:
            n = 1 if h.layout is None else len(h.layout.positions_m)   # one pair per pitch
            pairs += [(w, sp, h.footprint_profile) for w, sp in
                      zip(h.nozzle_footprint_widths_m(n), h.local_spacings_m(n))]
        if any(fp == 'tophat' and abs(w / sp - round(w / sp)) > 1e-6 for w, sp, fp in pairs):
            flags.append('TOP_HAT_FOOTPRINTS_GIVE_PITCH_PERIODIC_HTC')
        if any(w < sp for w, sp, _ in pairs):
            flags.append('NO_NOMINAL_OVERLAP_GAPS_BETWEEN_FANS')
    if prob.rows is not None:           # SPEC23 package 9 (only with entered rows)
        flags.append('SPRAY_ROWS_ENTERED')
        if prob.ht is not None:
            flags.append('ROW_COOLANT_TEMPERATURES_ENTERED')
    if prob.end is not None:            # SPEC23 package 8 (only with entered ends)
        flags[0] = 'BARREL_END_LOSS_ENTERED'
    if prob.heaters:
        flags.append('ROLL_SURFACE_HEATERS_ENTERED')
    return flags


def _limitations(probs):
    """The module limitations; with entered ends the adiabatic-end sentence is replaced and the
    heater sentence added (SPEC23 package 8)."""
    out = list(_LIMITATIONS)
    if any(p.end is not None for p in probs):
        out[3] = ENDS_LIMITATION
    if any(p.heaters for p in probs):
        out.append(HEATER_LIMITATION)
    if any(p.rows is not None for p in probs):
        out.append(ROWS_LIMITATION)
    return out


def _rows_block(prob, header, t_last=None):
    """The ``rows`` block of a result (only when ``rows`` was given): per row its share,
    coolant temperature used, nozzles (flat index of the first), levels and mean cooling weight
    over the barrel; at a steady state also the heat each row removes (W)."""
    out, k = [], 0
    length = prob.g.dz * prob.g.nz
    heat = bg = None
    if t_last is not None:
        heat, bg = prob.row_heat_out(t_last, header)
    for r, ((h, s, t), w, tr) in enumerate(zip(prob.rows, prob.row_weights, prob.row_temps)):
        n = len(h.nozzle_positions(length))
        row = {'index': r, 'flow_share': s, 'coolant_temperature_entered_k': t,
               'coolant_temperature_used_k': tr, 'nozzle_count': n, 'first_flat_index': k,
               'nozzle_positions_m': list(prob.positions[k:k + n]),
               'nozzle_levels': list(prob.levels[k:k + n]),
               'mean_weight': math.fsum(w) / len(w), 'weight_profile': list(w)}
        if heat is not None:
            row['heat_out_w'] = heat[r]
        out.append(row)
        k += n
    blk = {'rows': out, 'frame': ROWS_FRAME,
           'basis': 'h = h_bg + h_spray*sum_r share_r*weight_r(z); coolant term '
                    'h_bg*(T - T_c) + sum_r h_spray*share_r*weight_r*(T - T_r) [derived in '
                    'SPEC23]'}
    if bg is not None:
        blk['background_heat_out_w'] = bg
    return blk


def _ends_block(ends, probs, end_in, unit):
    """The ``ends`` block of a result (only when ``ends`` was given): inputs, frame and the heat
    through the end faces (``end_in`` = (near, far), into the roll positive, in ``unit``).
    ``end_temperature_used_k`` is null exactly when no end coefficient is above zero."""
    p = probs[-1]
    out = ends.describe()
    out['active'] = ends.active
    out['heater_power_w'] = math.fsum(h['power_w'] for h in ends.heater_list)
    out['end_temperature_used_k'] = p.end['t_end'] if p.end is not None else None
    out[f'end_heat_into_roll_near_{unit}'] = end_in[0]
    out[f'end_heat_into_roll_far_{unit}'] = end_in[1]
    return out


# --------------------------------------------------------------------------- public API
def steady_state(roll, header, segment, *, axial_cell_m=0.005, radial_cells=16,
                 expansion_constraint='axially_free', reference_temperature_k=None, ends=None,
                 rows=None):
    """Steady roll temperature and thermal radius profile for one operating segment.

    ``segment.duration_s`` is ignored. ``reference_temperature_k`` (default: the coolant
    temperature) is the zero of the radius growth. Rates are reported as ``heat_in_w``,
    ``heat_out_w``, ``residual_w`` (the steady energy ledger). ``ends`` (SPEC23 package 8,
    ``RollEnds`` or None): end loss and surface heaters; with ends, ``heat_in_w`` is the surface
    heat (bite and heaters), ``heat_out_w`` the mantle loss minus the heat into the roll through
    the end faces, and the result gains an ``ends`` block. ``rows`` (SPEC23 package 9, a list
    of ``(SprayHeader, flow_share, coolant_temperature_k or None)`` or None): a header of
    several rows (section above); levels run over the rows in order, and the result gains a
    ``rows`` block with the heat each row removes.
    """
    grid, factor = _common(roll, header, axial_cell_m, radial_cells, expansion_constraint)
    if not isinstance(segment, ThermalSegment):
        raise ValueError('segment must be ThermalSegment')
    segment.validate()
    ends = _check_ends(ends, roll)
    srows = _check_rows(rows, roll)
    t_ref = (segment.coolant_temperature_k if reference_temperature_k is None else
             _num('reference_temperature_k', reference_temperature_k, lo=200.0, hi=600.0))
    t0 = time.perf_counter()
    prob = _Problem(roll, header, segment, grid, ends, srows)
    if max(prob.h) <= 0:
        raise ValueError('steady state needs a positive heat-transfer coefficient somewhere')
    # spectrum bounds for the pseudo-time sequence
    rho_c = roll.density_kg_m3 * roll.specific_heat_j_kgk
    k_r = roll.conductivity_w_mk * roll.radial_conductivity_scale
    lam_r_max = max(max(((prob.cond[k - 1] if k > 0 else 0) + prob.cond[k]) / prob.cap[k]
                        for k in range(grid.nr - 1)) * 2,
                    max((prob.cond[-1] + gs) / prob.cap[-1] for gs in prob.gs) * 2)
    lam_max = lam_r_max + 4 * prob.cz
    if prob.end is not None:            # SPEC23 package 8: the end exchange widens the spectrum
        lam_max += max(prob.end['ce'])
    cooling = sum(prob.gs) / (grid.nz * sum(prob.cap))
    lam_min = 0.5 * min(cooling, k_r / rho_c * 5.78 / roll.radius_m ** 2)
    ratio = 4.0
    count = max(2, int(math.ceil(math.log(lam_max / lam_min) / math.log(ratio))) + 1)
    omegas = [(1 / lam_max) * (lam_min / lam_max) ** (-i / (count - 1)) for i in range(count)]
    omegas.reverse()   # large steps first: the smooth error dominates the initial guess
    rows = [[prob.tc + (q / h if h > 0 else 0.0) for q, h in zip(prob.q, prob.h)]
            for _ in range(grid.nr)]
    step = _Stepper(prob)
    iterations = 0
    residual, rms = _residual(prob, rows)
    history = [rms]
    converged = rms / lam_min <= STEADY_TOLERANCE_K
    stagnated = False
    while not converged and iterations < STEADY_MAX_ITERATIONS:
        for w in omegas:
            rows = step.delta_step(rows, 2 * w)
            iterations += 1
        residual, rms = _residual(prob, rows)
        history.append(rms)
        converged = rms / lam_min <= STEADY_TOLERANCE_K
        if (not converged and len(history) > STAGNATION_CYCLES
                and min(history[-STAGNATION_CYCLES:]) >= 0.5 * history[-STAGNATION_CYCLES - 1]):
            # no progress for several cycles: round-off floor (or a true failure)
            stagnated = True
            converged = rms / lam_min <= STAGNATION_ACCEPT_K
            break
    wall = time.perf_counter() - t0
    mean, growth, surface = _profiles(prob, rows, t_ref, factor, roll)
    hin, hout = prob.heat_rates(rows[-1])
    end_in = prob.end_heat_in(rows)
    if prob.end is not None:
        hout -= end_in[0] + end_in[1]
    flags = _base_flags(prob, header)
    if not converged:
        flags.append('STEADY_STATE_NOT_CONVERGED')
    elif stagnated:
        flags.append('STEADY_RESIDUAL_AT_ROUND_OFF_FLOOR')
    crown = _crown(grid.z, growth, prob.strip_centre, prob.strip_width)
    out = _steady_dict(prob, grid, rows, surface, mean, growth, crown, t_ref,
                       expansion_constraint, factor, hin, hout, iterations, count, omegas,
                       residual, rms, stagnated, lam_min, converged, wall, flags)
    if ends is not None:
        out['ends'] = _ends_block(ends, [prob], end_in, 'w')
    if srows is not None:
        out['rows'] = _rows_block(prob, header, rows[-1])
    if ends is not None or srows is not None:
        out['limitations'] = _limitations([prob])
    return _checked(out)


def _steady_dict(prob, grid, rows, surface, mean, growth, crown, t_ref, expansion_constraint,
                 factor, hin, hout, iterations, count, omegas, residual, rms, stagnated, lam_min,
                 converged, wall, flags):
    return ({
        'status': STATUS_STEADY if converged else STATUS_STEADY_FAILED,
        'z_m': list(grid.z), 'surface_temperature_k': surface, 'mean_temperature_k': mean,
        'radius_growth_m': growth, 'htc_w_m2k': list(prob.h), 'heat_flux_w_m2': list(prob.q),
        'spray_weight': list(prob.weight), 'nozzle_positions_m': list(prob.positions),
        'nozzle_levels': list(prob.levels), 'thermal_crown_m': crown,
        'strip_centre_m': prob.strip_centre, 'strip_width_m': prob.strip_width,
        'reference_temperature_k': t_ref, 'expansion_constraint': expansion_constraint,
        'expansion_factor': factor,
        'heat_in_w': hin, 'heat_out_w': hout, 'residual_w': hin - hout,
        'relative_energy_residual': (hin - hout) / max(abs(hin), abs(hout), 1e-300),
        'field': _field(grid, rows), 'grid': grid.describe(),
        'solver': {'method': 'PEACEMAN_RACHFORD_ADI_ITERATION_CYCLIC_PSEUDO_TIME',
                   'iterations': iterations, 'parameters_per_cycle': count,
                   'pseudo_time_steps_s': [2 * w for w in omegas],
                   'residual_max_k_per_s': residual, 'residual_rms_k_per_s': rms,
                   'residual_temperature_equivalent_k': rms / lam_min,
                   'tolerance_k': STEADY_TOLERANCE_K,
                   'round_off_floor_accept_k': STAGNATION_ACCEPT_K, 'stagnated': stagnated,
                   'slowest_rate_estimate_per_s': lam_min,
                   'converged': converged, 'wall_time_s': wall},
        'reasons': [f'Steady thermal crown {crown:.3e} m (centre minus strip-edge mean '
                    f'radius growth).'],
        'flags': flags, 'limitations': list(_LIMITATIONS),
        'threshold_basis': _threshold_basis(),
        'sources': [SOURCES['yamaguchi_2016'], SOURCES['li_2024'], SOURCES['lloyd_2010'],
                    SOURCES['tucker_2006']]})


def history_metrics(time_s, values):
    """Peak, time of peak and time to half peak of a history's change from its first value.

    ``time_to_half_peak_s`` is the first time ``|v - v0|`` reaches half the peak ``|v - v0|``
    (linear interpolation between samples), measured from the first sample.
    """
    t = [_num(f'time_s[{i}]', v) for i, v in enumerate(_seq('time_s', time_s))]
    v = [_num(f'values[{i}]', x) for i, x in enumerate(_seq('values', values))]
    if len(t) != len(v) or len(t) < 2:
        raise ValueError('time_s and values need the same length >= 2')
    if any(b < a for a, b in zip(t, t[1:])):
        raise ValueError('time_s must be non-decreasing')
    d = [x - v[0] for x in v]
    i_pk = max(range(len(d)), key=lambda i: abs(d[i]))
    peak = d[i_pk]
    half_t = None
    if peak != 0:
        for i in range(1, len(d)):
            if abs(d[i]) >= abs(peak) / 2:
                a, b = abs(d[i - 1]), abs(d[i])
                frac = 0.0 if b == a else (abs(peak) / 2 - a) / (b - a)
                half_t = t[i - 1] + frac * (t[i] - t[i - 1]) - t[0]
                break
    return {'initial_value': v[0], 'final_value': v[-1], 'peak_change': peak,
            'time_of_peak_s': t[i_pk] - t[0],
            'time_to_half_peak_s': 0.0 if half_t is None else half_t,
            'final_change': d[-1]}


def simulate(roll, header, segments, *, initial='uniform_coolant', time_step_s=1.0,
             axial_cell_m=0.005, radial_cells=16, record_times_s=(), monitor_positions_m=(),
             expansion_constraint='axially_free', reference_temperature_k=None, ends=None,
             rows=None):
    """Transient roll temperature / thermal radius for a sequence of operating segments.

    ``initial``: 'uniform_coolant' (first segment's coolant temperature) or a previous
    ``steady_state``/``simulate`` result (or its ``field``) on the same grid.
    ``time_step_s`` is the largest step (internally capped at ``dz^2/a``; steps also land
    exactly on segment boundaries and ``record_times_s``). Snapshots are taken at
    ``record_times_s``; monitor histories (every step, linear interpolation between cell
    centres) at ``monitor_positions_m``. ``reference_temperature_k`` (default: first
    segment's coolant temperature) is the zero of the radius growth. ``ends`` (SPEC23 package
    8): as ``steady_state``; ``heat_out_j`` is then the mantle loss minus the heat into the roll
    through the end faces, and the result gains an ``ends`` block. ``rows`` (SPEC23 package 9):
    as ``steady_state``; the result gains a ``rows`` block (without the per-row heat).
    """
    grid, factor = _common(roll, header, axial_cell_m, radial_cells, expansion_constraint)
    ends = _check_ends(ends, roll)
    srows = _check_rows(rows, roll)
    segs = _seq('segments', segments)
    if not segs:
        raise ValueError('segments must be a nonempty list of ThermalSegment')
    for s in segs:
        if not isinstance(s, ThermalSegment):
            raise ValueError('segments must contain ThermalSegment items')
        s.validate()
    dt_max = _num('time_step_s', time_step_s, positive=True, hi=1e5)
    total = sum(s.duration_s for s in segs)
    records = sorted({_num('record_times_s', x, nonnegative=True, hi=total)
                      for x in _seq('record_times_s', record_times_s)})
    monitors = [_num('monitor_positions_m', x, nonnegative=True, hi=roll.barrel_length_m)
                for x in _seq('monitor_positions_m', monitor_positions_m)]
    tc0 = segs[0].coolant_temperature_k
    t_ref = (tc0 if reference_temperature_k is None else
             _num('reference_temperature_k', reference_temperature_k, lo=200.0, hi=600.0))
    rows = _initial_rows(initial, grid, tc0)
    probs = [_Problem(roll, header, s, grid, ends, srows) for s in segs]
    # PR leaves modes stiff in r AND z undamped when (dt/2)*4*a_z/dz^2 >> 1; cap the step
    # at (dt/2)*4*a_z/dz^2 <= 2 (amplification of such modes <= 1/3)
    a_z = roll.conductivity_w_mk / (roll.density_kg_m3 * roll.specific_heat_j_kgk)
    step_cap = ADI_AXIAL_STEP_FACTOR * grid.dz ** 2 / a_z
    dt_step = min(dt_max, step_cap)
    t_wall = time.perf_counter()
    snapshots, mon_t = [], []
    mon_g = [[] for _ in monitors]
    mon_s = [[] for _ in monitors]
    stored0 = _stored_energy_j(probs[0], rows)
    heat_in = heat_out = 0.0
    end_near = end_far = 0.0           # SPEC23 package 8: heat into the roll through the ends
    steps = startup = 0
    seg_info = []

    def record_monitors(prob, now, rows):
        mon_t.append(now)
        if not monitors:
            return
        _, growth, surface = _profiles(prob, rows, t_ref, factor, roll)
        for i, x in enumerate(monitors):
            mon_g[i].append(_interp(grid.z, growth, x))
            mon_s[i].append(_interp(grid.z, surface, x))

    def snapshot(prob, now, idx, rows):
        mean, growth, surface = _profiles(prob, rows, t_ref, factor, roll)
        snapshots.append({'time_s': now, 'segment_index': idx, 'radius_growth_m': growth,
                          'surface_temperature_k': surface, 'mean_temperature_k': mean,
                          'thermal_crown_m': _crown(grid.z, growth, prob.strip_centre,
                                                    prob.strip_width)})

    now, rec_i = 0.0, 0
    record_monitors(probs[0], now, rows)
    while rec_i < len(records) and records[rec_i] <= 1e-12:
        snapshot(probs[0], now, 0, rows)
        rec_i += 1
    for idx, (seg, prob) in enumerate(zip(segs, probs)):
        stepper = _Stepper(prob)
        start, end = now, now + seg.duration_s
        marks = [x for x in records if start + 1e-9 < x < end - 1e-9] + [end]
        first = True
        seg_steps = 0
        area = 2 * math.pi * roll.radius_m * grid.dz
        q_rate = area * sum(prob.q)
        for mark in marks:
            span = mark - now
            n = max(1, int(math.ceil(span / dt_step - 1e-9)))
            dt = span / n
            for _ in range(n):
                if first:
                    sub = dt / STARTUP_SUBSTEPS
                    for _ in range(STARTUP_SUBSTEPS):
                        rows, star = stepper.be_step(rows, sub)
                        _, hout = prob.heat_rates(star)
                        heat_in += sub * q_rate
                        heat_out += sub * hout
                        if prob.end is not None:      # z part implicit: the new state
                            e_n, e_f = prob.end_heat_in(rows)
                            end_near += sub * e_n
                            end_far += sub * e_f
                    startup += 1
                    first = False
                else:
                    old_rows = rows
                    rows, star = stepper.pr_step(rows, dt)
                    _, hout = prob.heat_rates(star)
                    heat_in += dt * q_rate
                    heat_out += dt * hout
                    if prob.end is not None:          # z halves: old and new state
                        a_n, a_f = prob.end_heat_in(old_rows)
                        b_n, b_f = prob.end_heat_in(rows)
                        end_near += dt / 2 * (a_n + b_n)
                        end_far += dt / 2 * (a_f + b_f)
                now += dt
                steps += 1
                seg_steps += 1
                record_monitors(prob, now, rows)
            now = mark
            while rec_i < len(records) and records[rec_i] <= now + 1e-9:
                snapshot(prob, records[rec_i], idx, rows)
                rec_i += 1
        seg_info.append({'index': idx, 'start_s': start, 'end_s': end, 'steps': seg_steps,
                         'nozzle_levels': list(prob.levels)})
    wall = time.perf_counter() - t_wall
    last = probs[-1]
    mean, growth, surface = _profiles(last, rows, t_ref, factor, roll)
    stored = _stored_energy_j(last, rows) - stored0
    if any(p.end is not None for p in probs):
        heat_out -= end_near + end_far
    residual = stored - (heat_in - heat_out)
    scale = max(abs(stored), abs(heat_in), abs(heat_out), 1e-300)
    mon_out = []
    for i, x in enumerate(monitors):
        entry = {'position_m': x, 'time_s': list(mon_t), 'radius_growth_m': mon_g[i],
                 'surface_temperature_k': mon_s[i]}
        if len(mon_t) >= 2:
            met = history_metrics(mon_t, mon_g[i])
            entry.update({'radius_growth_peak_change_m': met['peak_change'],
                          'time_of_peak_s': met['time_of_peak_s'],
                          'time_to_half_peak_s': met['time_to_half_peak_s']})
        mon_out.append(entry)
    flags = sorted({f for p in probs for f in _base_flags(p, header)})
    if dt_max > step_cap:
        flags.append('TIME_STEP_SUBDIVIDED_FOR_ADI_DAMPING')
    crown = _crown(grid.z, growth, last.strip_centre, last.strip_width)
    out = {
        'status': STATUS_TRANSIENT, 'end_time_s': now,
        'z_m': list(grid.z), 'surface_temperature_k': surface, 'mean_temperature_k': mean,
        'radius_growth_m': growth, 'htc_w_m2k': list(last.h),
        'heat_flux_w_m2': list(last.q), 'thermal_crown_m': crown,
        'reference_temperature_k': t_ref, 'expansion_constraint': expansion_constraint,
        'expansion_factor': factor,
        'stored_j': stored, 'heat_in_j': heat_in, 'heat_out_j': heat_out,
        'residual_j': residual, 'relative_energy_residual': residual / scale,
        'snapshots': snapshots, 'monitors': mon_out, 'segments': seg_info,
        'field': _field(grid, rows), 'grid': grid.describe(),
        'solver': {'method': 'PEACEMAN_RACHFORD_ADI_WITH_BACKWARD_EULER_STARTUP',
                   'time_step_s': dt_max, 'internal_time_step_cap_s': step_cap,
                   'time_step_subdivided': dt_max > step_cap, 'steps': steps,
                   'startup_steps': startup, 'startup_substeps': STARTUP_SUBSTEPS,
                   'wall_time_s': wall},
        'reasons': [f'{len(segs)} segment(s), {now:g} s simulated in {steps} steps; final '
                    f'thermal crown {crown:.3e} m.'],
        'flags': flags, 'limitations': list(_LIMITATIONS),
        'threshold_basis': _threshold_basis(),
        'sources': [SOURCES['yamaguchi_2016'], SOURCES['li_2024'], SOURCES['dohmae_2012'],
                    SOURCES['lloyd_2010'], SOURCES['tucker_2006']]}
    if ends is not None:
        out['ends'] = _ends_block(ends, probs, (end_near, end_far), 'j')
    if srows is not None:
        out['rows'] = _rows_block(last, header)
    if ends is not None or srows is not None:
        out['limitations'] = _limitations(probs)
    return _checked(out)



class ControlledRun:
    """A transient roll-temperature run whose nozzle levels may change at every call
    (SPEC19 package 3; the stepping of ``simulate``, not a new scheme).

    ``base_segment`` gives bite heat, heat fraction, strip and coolant (its levels and duration
    are ignored). ``advance(levels, duration_s, time_step_s)`` steps the field for
    ``duration_s`` in ``n = max(1, ceil(duration_s/min(time_step_s, cap)))`` equal steps (``cap``
    the internal step cap of ``simulate``); the first step after the levels CHANGED (and the
    very first step) is the start-up of ``simulate`` (two backward-Euler half steps), every
    other step a Peaceman-Rachford step, exactly as ``simulate`` steps a segment. Driven with
    the levels and durations of a list of segments (different levels in consecutive segments,
    no record times) it reproduces ``simulate`` to float rounding. The energy ledger is the
    one of ``simulate``. Operators are cached per level set (rounded to 6 decimals), the
    oldest dropped beyond ``max_cached_level_sets``. ``result()`` returns what ``simulate``
    returns at its end, without snapshots, monitors and wall time. ``ends`` (SPEC23 package 8)
    and ``rows`` (package 9): as ``simulate``.
    """

    def __init__(self, roll, header, base_segment, *, initial, axial_cell_m=0.005,
                 radial_cells=16, expansion_constraint='axially_free',
                 reference_temperature_k=None, max_cached_level_sets=512, ends=None,
                 rows=None):
        grid, factor = _common(roll, header, axial_cell_m, radial_cells, expansion_constraint)
        self._ends = _check_ends(ends, roll)
        self._srows = _check_rows(rows, roll)
        self._end_in = [0.0, 0.0]
        if not isinstance(base_segment, ThermalSegment):
            raise ValueError('base_segment must be ThermalSegment')
        base_segment.validate()
        cap = _int('max_cached_level_sets', max_cached_level_sets, lo=1, hi=100000)
        self._roll, self._header, self._base = roll, header, base_segment
        self._grid, self._factor, self._cap = grid, factor, cap
        self._constraint = expansion_constraint
        tc0 = base_segment.coolant_temperature_k
        self._t_ref = (tc0 if reference_temperature_k is None else
                       _num('reference_temperature_k', reference_temperature_k, lo=200.0,
                            hi=600.0))
        self._rows = _initial_rows(initial, grid, tc0)
        a_z = roll.conductivity_w_mk / (roll.density_kg_m3 * roll.specific_heat_j_kgk)
        self._step_cap = ADI_AXIAL_STEP_FACTOR * grid.dz ** 2 / a_z
        self._cache = {}             # key -> (problem, stepper), insertion order = age
        self._key = None             # level set of the last step
        self._prob = self._entry(base_segment.nozzle_levels)[0]
        self._stored0 = _stored_energy_j(self._prob, self._rows)
        self._heat_in = self._heat_out = 0.0
        self._steps = self._startup = 0
        self._flags = set(_base_flags(self._prob, header))
        self._last_dt_max = None
        self._subdivided = False
        self.z_m = list(grid.z)
        self.time_s = 0.0

    def _entry(self, levels):
        if self._srows is None:
            n = len(self._header.nozzle_positions(self._roll.barrel_length_m))
        else:
            n = sum(row_nozzle_counts(self._srows, self._roll.barrel_length_m))
        lv = _levels(levels, n)
        key = tuple(round(v, 6) for v in lv)
        if key in self._cache:
            ent = self._cache.pop(key)          # re-insert: most recently used last
        else:
            seg = ThermalSegment(
                duration_s=1.0, bite_heat_per_width_w_m=self._base.bite_heat_per_width_w_m,
                roll_heat_fraction_per_roll=self._base.roll_heat_fraction_per_roll,
                strip_width_m=self._base.strip_width_m,
                coolant_temperature_k=self._base.coolant_temperature_k,
                strip_centre_m=self._base.strip_centre_m, nozzle_levels=list(lv))
            prob = _Problem(self._roll, self._header, seg, self._grid, self._ends, self._srows)
            ent = (prob, _Stepper(prob))
            while len(self._cache) >= self._cap:
                self._cache.pop(next(iter(self._cache)))
        self._cache[key] = ent
        return ent[0], ent[1], key

    @property
    def cached_level_sets(self):
        return len(self._cache)

    def advance(self, nozzle_levels, duration_s, time_step_s):
        """Step ``duration_s`` with ``nozzle_levels``; returns ``time_s``, ``radius_growth_m``
        and ``surface_temperature_k`` at the end of the interval."""
        span = _num('duration_s', duration_s, positive=True, hi=1e7)
        dt_max = _num('time_step_s', time_step_s, positive=True, hi=1e5)
        prob, stepper, key = self._entry(nozzle_levels)
        self._flags.update(_base_flags(prob, self._header))
        dt_step = min(dt_max, self._step_cap)
        self._last_dt_max = dt_max
        self._subdivided = self._subdivided or dt_max > self._step_cap
        n = max(1, int(math.ceil(span / dt_step - 1e-9)))
        dt = span / n
        area = 2 * math.pi * self._roll.radius_m * self._grid.dz
        q_rate = area * sum(prob.q)
        rows = self._rows
        for _ in range(n):
            if key != self._key:
                sub = dt / STARTUP_SUBSTEPS
                for _ in range(STARTUP_SUBSTEPS):
                    rows, star = stepper.be_step(rows, sub)
                    _, hout = prob.heat_rates(star)
                    self._heat_in += sub * q_rate
                    self._heat_out += sub * hout
                    if prob.end is not None:          # SPEC23 package 8 (as simulate)
                        e_n, e_f = prob.end_heat_in(rows)
                        self._end_in[0] += sub * e_n
                        self._end_in[1] += sub * e_f
                self._startup += 1
                self._key = key
            else:
                old_rows = rows
                rows, star = stepper.pr_step(rows, dt)
                _, hout = prob.heat_rates(star)
                self._heat_in += dt * q_rate
                self._heat_out += dt * hout
                if prob.end is not None:
                    a_n, a_f = prob.end_heat_in(old_rows)
                    b_n, b_f = prob.end_heat_in(rows)
                    self._end_in[0] += dt / 2 * (a_n + b_n)
                    self._end_in[1] += dt / 2 * (a_f + b_f)
            self._steps += 1
        self._rows, self._prob = rows, prob
        self.time_s += span
        _, growth, surface = _profiles(prob, rows, self._t_ref, self._factor, self._roll)
        return {'time_s': self.time_s, 'radius_growth_m': growth,
                'surface_temperature_k': surface}

    def result(self):
        """What ``simulate`` returns at its end (no snapshots, monitors or wall time)."""
        prob, rows, grid = self._prob, self._rows, self._grid
        mean, growth, surface = _profiles(prob, rows, self._t_ref, self._factor, self._roll)
        stored = _stored_energy_j(prob, rows) - self._stored0
        heat_out = self._heat_out
        if prob.end is not None:
            heat_out = heat_out - (self._end_in[0] + self._end_in[1])
        residual = stored - (self._heat_in - heat_out)
        scale = max(abs(stored), abs(self._heat_in), abs(heat_out), 1e-300)
        flags = sorted(self._flags)
        if self._subdivided:
            flags.append('TIME_STEP_SUBDIVIDED_FOR_ADI_DAMPING')
        crown = _crown(grid.z, growth, prob.strip_centre, prob.strip_width)
        out = {
            'status': STATUS_TRANSIENT, 'end_time_s': self.time_s,
            'z_m': list(grid.z), 'surface_temperature_k': surface, 'mean_temperature_k': mean,
            'radius_growth_m': growth, 'htc_w_m2k': list(prob.h),
            'heat_flux_w_m2': list(prob.q), 'nozzle_levels': list(prob.levels),
            'thermal_crown_m': crown, 'reference_temperature_k': self._t_ref,
            'expansion_constraint': self._constraint, 'expansion_factor': self._factor,
            'stored_j': stored, 'heat_in_j': self._heat_in, 'heat_out_j': heat_out,
            'residual_j': residual, 'relative_energy_residual': residual / scale,
            'field': _field(grid, rows), 'grid': grid.describe(),
            'solver': {'method': 'PEACEMAN_RACHFORD_ADI_WITH_BACKWARD_EULER_STARTUP',
                       'time_step_s': self._last_dt_max,
                       'internal_time_step_cap_s': self._step_cap,
                       'time_step_subdivided': self._subdivided, 'steps': self._steps,
                       'startup_steps': self._startup, 'startup_substeps': STARTUP_SUBSTEPS,
                       'cached_level_sets': len(self._cache)},
            'reasons': [f'{self.time_s:g} s simulated in {self._steps} steps with changing '
                        f'nozzle levels; final thermal crown {crown:.3e} m.'],
            'flags': flags, 'limitations': list(_LIMITATIONS),
            'threshold_basis': _threshold_basis(),
            'sources': [SOURCES['yamaguchi_2016'], SOURCES['li_2024'], SOURCES['dohmae_2012'],
                        SOURCES['lloyd_2010'], SOURCES['tucker_2006']]}
        if self._ends is not None:
            out['ends'] = _ends_block(self._ends, [prob], tuple(self._end_in), 'j')
        if self._srows is not None:
            out['rows'] = _rows_block(prob, self._header)
        if self._ends is not None or self._srows is not None:
            out['limitations'] = _limitations([prob])
        return _checked(out)

def _legendre(x, order):
    out = [1.0, x]
    for n in range(1, order):
        out.append(((2 * n + 1) * x * out[n] - n * out[n - 1]) / (n + 1))
    return out[:order + 1]


def _project_out(y, basis):
    """Residual of least squares of y on the column basis (modified Gram-Schmidt, twice)."""
    q = []
    for col in basis:
        v = list(col)
        for _ in range(2):
            for u in q:
                d = sum(a * b for a, b in zip(u, v))
                v = [a - d * b for a, b in zip(v, u)]
        norm = math.sqrt(sum(a * a for a in v))
        if norm <= 1e-12 * math.sqrt(len(v)):
            continue
        q.append([a / norm for a in v])
    res = list(y)
    for _ in range(2):
        for u in q:
            d = sum(a * b for a, b in zip(u, res))
            res = [a - d * b for a, b in zip(res, u)]
    return res


def _crossing(z, res, i, j, level):
    """Position between samples i and j where the SIGNED residual crosses the signed
    ``level`` (linear interpolation; clamped to the interval)."""
    a, b = res[i], res[j]
    if a == b:
        return (z[i] + z[j]) / 2
    t = (level - a) / (b - a)
    return z[i] + min(1.0, max(0.0, t)) * (z[j] - z[i])


def local_stripes(z_m, radius_growth_m, strip_centre_m, strip_width_m, *, threshold_m=5e-8,
                  smooth_order=4):
    """Local stripes = radius growth minus a least-squares polynomial fitted over the strip.

    The polynomial of degree ``smooth_order`` (Legendre basis on the strip half-width) stands
    for the smooth thermal crown handled elsewhere. Stripes are contiguous runs of same-sign
    residual with ``|residual| > threshold_m``; ``HOT_HIGH`` = roll locally larger (strip
    locally over-rolled), ``COLD_LOW`` = locally smaller. Start/end are interpolated threshold
    crossings; ``width_at_half_peak_m`` is the full width where |residual| >= peak/2 around the
    peak. Crossings are interpolated on the signed residual against the signed threshold
    (signed half-peak level), so adjacent opposite-sign stripes are separated between samples
    and never overlap. Runs touching the strip edge are marked: there the polynomial cannot
    follow the crown roll-off, so they are likely fit artefacts.

    ``smooth_order=None``: no de-trending (residual = the input within the strip). This is the
    recommended setting for a difference profile (actual header minus healthy header), whose
    zero background ``smooth_order=0`` (strip mean removed) would turn into a spurious
    ``COLD_LOW`` stripe.
    """
    z = [_num(f'z_m[{i}]', v) for i, v in enumerate(_seq('z_m', z_m))]
    y = [_num(f'radius_growth_m[{i}]', v, lo=-1e-2, hi=1e-2)
         for i, v in enumerate(_seq('radius_growth_m', radius_growth_m))]
    if len(z) != len(y):
        raise ValueError('z_m and radius_growth_m must have the same length')
    if any(b <= a for a, b in zip(z, z[1:])):
        raise ValueError('z_m must be strictly increasing')
    centre = _num('strip_centre_m', strip_centre_m)
    width = _num('strip_width_m', strip_width_m, positive=True, hi=20.0)
    thr = _num('threshold_m', threshold_m, positive=True, hi=1e-3)
    order = None if smooth_order is None else _int('smooth_order', smooth_order, lo=0, hi=12)
    tol = 1e-9 * max(1.0, width)
    idx = [i for i, x in enumerate(z) if abs(x - centre) <= width / 2 + tol]
    if len(idx) < (2 if order is None else order + 3):
        raise ValueError('too few samples inside the strip for the requested smooth_order')
    zs = [z[i] for i in idx]
    ys = [y[i] for i in idx]
    if order is None:
        res = list(ys)
    else:
        xs = [(x - centre) / (width / 2) for x in zs]
        leg = [_legendre(x, order) for x in xs]
        basis = [[row[n] for row in leg] for n in range(order + 1)]
        res = _project_out(ys, basis)
    smooth = [a - b for a, b in zip(ys, res)]
    n = len(res)
    stripes = []
    i = 0
    while i < n:
        if abs(res[i]) <= thr:
            i += 1
            continue
        sgn = 1 if res[i] > 0 else -1
        j = i
        while j + 1 < n and abs(res[j + 1]) > thr and (res[j + 1] > 0) == (sgn > 0):
            j += 1
        start = _crossing(zs, res, i - 1, i, sgn * thr) if i > 0 else zs[i]
        end = _crossing(zs, res, j, j + 1, sgn * thr) if j + 1 < n else zs[j]
        k_pk = max(range(i, j + 1), key=lambda k: abs(res[k]))
        peak = res[k_pk]
        half = abs(peak) / 2
        a = k_pk
        while a > 0 and abs(res[a - 1]) >= half and (res[a - 1] > 0) == (sgn > 0):
            a -= 1
        b = k_pk
        while b + 1 < n and abs(res[b + 1]) >= half and (res[b + 1] > 0) == (sgn > 0):
            b += 1
        left = _crossing(zs, res, a - 1, a, sgn * half) if a > 0 else zs[a]
        right = _crossing(zs, res, b, b + 1, sgn * half) if b + 1 < n else zs[b]
        stripes.append({'start_m': start, 'end_m': end, 'center_m': (start + end) / 2,
                        'width_m': end - start, 'peak_deviation_m': peak,
                        'peak_position_m': zs[k_pk], 'width_at_half_peak_m': right - left,
                        'sign': 'HOT_HIGH' if sgn > 0 else 'COLD_LOW',
                        'touches_strip_edge': i == 0 or j == n - 1})
        i = j + 1
    flags = []
    if any(s['touches_strip_edge'] for s in stripes):
        flags.append('STRIPES_AT_STRIP_EDGE_MAY_BE_CROWN_FIT_ARTEFACTS')
    interior = [s for s in stripes if not s['touches_strip_edge']]
    status = 'LOCAL_STRIPES_PRESENT' if interior else (
        'ONLY_STRIP_EDGE_DEVIATIONS' if stripes else 'NO_LOCAL_STRIPES_ABOVE_THRESHOLD')
    return _checked({
        'status': status, 'z_m': zs, 'local_radius_deviation_m': res,
        'smooth_profile_m': smooth, 'stripes': stripes,
        'max_abs_deviation_m': max(abs(r) for r in res),
        'rms_deviation_m': math.sqrt(sum(r * r for r in res) / n),
        'threshold_m': thr, 'smooth_order': order,
        'reasons': [f'{len(interior)} interior and {len(stripes) - len(interior)} strip-edge '
                    f'zone(s) exceed {thr:.1e} m '
                    + ('without de-trending.' if order is None else
                       f'after removing a degree-{order} polynomial.')],
        'flags': flags,
        'limitations': ['The polynomial also absorbs part of a broad stripe and creates side '
                        'lobes of opposite sign; compare against a healthy-header run when '
                        'the stripe amplitude matters.',
                        'A smooth crown with a sharp roll-off at the strip edges (bite heat '
                        'stops there) leaves residual waves of a few micrometres under a '
                        'degree-4 fit even for a healthy header; the default 5e-8 m threshold '
                        'is far below that, so apply this to the difference from a '
                        'healthy-header run before reading interior stripes as nozzle '
                        'effects; for such a difference profile use smooth_order=None (no '
                        'de-trending), since smooth_order=0 subtracts the strip mean and turns '
                        'the zero background into a spurious COLD_LOW stripe.',
                        'Radius deviation of one roll; strip thickness/flatness effects need '
                        'both work rolls and the strip model.'],
        'threshold_basis': 'Threshold and polynomial degree are analyst choices '
                           '(default 5e-8 m, degree 4; None = no de-trending) [D].',
        'sources': [SOURCES['lloyd_2010'], SOURCES['tucker_2006']]})


# --------------------------------------------------------------------------- SPEC23 package 8
# Fall-off of the roll temperature beyond the strip edge [derived in SPEC23 package 8;
# p3a/ends.py]. In a steady field away from heat input the separable mode
# ``T ~ J0(beta*r/R)*exp(-x/l)`` satisfies the conduction equation with the mantle condition
# ``-k_r*dT/dr = h*T`` when ``beta*J1(beta) = Bi*J0(beta)``, ``Bi = h*R/k_r``, and
# ``l = (R/beta)*sqrt(k_z/k_r)``. Limits: ``Bi -> 0``: ``beta**2 -> 2*Bi``,
# ``l -> sqrt(k*R/(2*h))`` (the research's fin length, the module's lumped limit);
# ``Bi -> inf``: ``beta -> 2.404826`` (the first zero of J0).
BESSEL_J0_FIRST_ZERO = 2.404825557695773
BESSEL_SERIES_MAX_ARGUMENT = 3.0        # the power series is used below this argument only
FALLOFF_BETA_TOLERANCE = 1e-12          # SPEC23 package 8: bisection to 1e-12 in beta
FALLOFF_FIT_WINDOW = (0.5, 2.5)         # SPEC23 package 8: fit between 0.5*l and 2.5*l
FALLOFF_STATUSES = ('COMPUTED', 'NO_OVERHANG', 'NO_MANTLE_COOLING_ON_OVERHANG')
FALLOFF_FIT_STATUSES = ('FITTED', 'FITTED_HEAT_INPUT_IN_WINDOW',
                        'OVERHANG_SHORTER_THAN_FIT_WINDOW', 'TOO_FEW_CELLS_IN_FIT_WINDOW',
                        'GROWTH_CHANGES_SIGN_IN_FIT_WINDOW', 'GROWTH_DOES_NOT_DECAY_IN_FIT_WINDOW',
                        'NOT_FORMED_NO_DECAY_LENGTH')
FALLOFF_BASIS = (
    'Closed form [derived in SPEC23 package 8]: the slowest steady axial mode beyond the strip '
    'edge, T ~ J0(beta r/R) exp(-x/l), beta J1(beta) = Bi J0(beta), Bi = h R/k_r, '
    'l = (R/beta) sqrt(k_z/k_r); h = the mean mantle coefficient over the overhang, weighted by '
    'cell width; Bi -> 0 gives the fin length sqrt(k R/(2h)), Bi -> infinity gives R/2.4048.',
    'Fitted length: weighted least squares of ln(radius growth) against the distance beyond the '
    'strip edge between 0.5 l and 2.5 l, weighted by the cell length inside that window; it '
    'reads the solver\'s own field (end loss, a non-uniform coefficient and heaters included).')
FALLOFF_FRAME = ('near edge: the strip edge toward the barrel end z = 0 (mill coordinate x < 0); '
                 'far edge: toward z = L; distances counted from the strip edge outward')


def _bessel_series(order, x):
    """J0 or J1 by the power series (exact to about 1e-15 for |x| < 3)."""
    xx = _num('x', x)
    if abs(xx) >= BESSEL_SERIES_MAX_ARGUMENT:
        raise ValueError(f'the Bessel series is used for |x| < {BESSEL_SERIES_MAX_ARGUMENT:g} '
                         'only')
    term = 1.0 if order == 0 else xx / 2
    parts, k = [], 0
    while True:
        parts.append(term)
        k += 1
        term *= -(xx / 2) ** 2 / (k * (k + order))
        if abs(term) < 1e-18 and k > 2:
            break
    return math.fsum(parts)


def bessel_j0(x):
    """Bessel J0 by its power series (|x| < 3)."""
    return _bessel_series(0, x)


def bessel_j1(x):
    """Bessel J1 by its power series (|x| < 3)."""
    return _bessel_series(1, x)


def falloff_beta(biot):
    """Smallest positive root of ``beta*J1(beta) = Bi*J0(beta)`` in ``(0, 2.404826)``: the
    bracket is verified (a sign change at both ends), bisection to 1e-12, the residual checked
    (L3). ``Bi`` must be > 0 (zero mantle cooling has no decay length)."""
    bi = _num('biot', biot, positive=True, hi=1e9)

    def f(b):
        return b * bessel_j1(b) - bi * bessel_j0(b)
    lo, hi = 0.0, BESSEL_J0_FIRST_ZERO
    f_lo, f_hi = f(lo), f(hi)
    if not (f_lo < 0.0 < f_hi):
        raise ArithmeticError(f'fall-off root: no sign change on (0, {hi:.7g}) for Biot {bi:.4g} '
                              f'(f = {f_lo:.3g} and {f_hi:.3g})')
    while hi - lo > FALLOFF_BETA_TOLERANCE:
        mid = 0.5 * (lo + hi)
        if f(mid) < 0.0:
            lo = mid
        else:
            hi = mid
    beta = 0.5 * (lo + hi)
    slope = abs(beta * bessel_j0(beta)) + bi * abs(bessel_j1(beta))
    if abs(f(beta)) > 4.0 * FALLOFF_BETA_TOLERANCE * max(1.0, slope):
        raise ArithmeticError(f'fall-off root: residual {f(beta):.3g} above the tolerance')
    return beta


def falloff_length(radius_m, htc_w_m2k, conductivity_w_mk, radial_conductivity_scale=1.0):
    """Closed-form decay length beyond the strip edge: ``{'biot', 'beta', 'decay_length_m',
    'fin_length_small_biot_m', 'large_biot_limit_m'}`` (``Bi`` with the radial conductivity
    ``k_r = k*scale``, ``l = (R/beta)*sqrt(k_z/k_r)``, ``k_z = k``)."""
    r = _num('radius_m', radius_m, positive=True, hi=2.0)
    h = _num('htc_w_m2k', htc_w_m2k, positive=True, hi=1e9)
    k = _num('conductivity_w_mk', conductivity_w_mk, positive=True, hi=500.0)
    k_r = k * _num('radial_conductivity_scale', radial_conductivity_scale, positive=True)
    bi = h * r / k_r
    beta = falloff_beta(bi)
    return {'biot': bi, 'beta': beta, 'decay_length_m': (r / beta) * math.sqrt(k / k_r),
            'fin_length_small_biot_m': math.sqrt(k_r * r / (2 * h)) * math.sqrt(k / k_r),
            'large_biot_limit_m': (r / BESSEL_J0_FIRST_ZERO) * math.sqrt(k / k_r)}


def _fit_decay(dist, cell, growth, lo, hi):
    """(status, fitted length or None, cells used): weighted LSQ of ln|growth| on distance."""
    pts = []
    for d, g in zip(dist, growth):
        w = _overlap(d - cell / 2, d + cell / 2, lo, hi)
        if w > 0.0:
            pts.append((w, d, g))
    if len(pts) < 3:
        return 'TOO_FEW_CELLS_IN_FIT_WINDOW', None, len(pts)
    if not (all(g > 0.0 for _, _, g in pts) or all(g < 0.0 for _, _, g in pts)):
        return 'GROWTH_CHANGES_SIGN_IN_FIT_WINDOW', None, len(pts)
    sw = math.fsum(w for w, _, _ in pts)
    md = math.fsum(w * d for w, d, _ in pts) / sw
    my = math.fsum(w * math.log(abs(g)) for w, _, g in pts) / sw
    sxx = math.fsum(w * (d - md) ** 2 for w, d, _ in pts)
    sxy = math.fsum(w * (d - md) * (math.log(abs(g)) - my) for w, d, g in pts)
    slope = sxy / sxx
    if not slope < 0.0:
        return 'GROWTH_DOES_NOT_DECAY_IN_FIT_WINDOW', None, len(pts)
    return 'FITTED', -1.0 / slope, len(pts)


def edge_falloff(result, roll, strip_centre_m, strip_width_m, heaters=()):
    """``edge_falloff`` of a steady result (SPEC23 package 8): per strip edge (``near``: toward
    ``z = 0``; ``far``: toward ``z = L``) the mean mantle coefficient over the overhang
    (width-weighted), Biot number, ``beta``, the closed-form decay length and the length fitted
    to the solver's radius growth between ``0.5*l`` and ``2.5*l`` beyond the edge (cell-width
    weighted). Uniform axial cells of ``result['grid']['axial_cell_m']``."""
    z, h, g = result['z_m'], result['htc_w_m2k'], result['radius_growth_m']
    cell = result['grid']['axial_cell_m']
    length = roll.barrel_length_m
    a0 = strip_centre_m - strip_width_m / 2
    a1 = strip_centre_m + strip_width_m / 2
    edges = {}
    for side, edge, end in (('near', a0, 0.0), ('far', a1, length)):
        over = abs(edge - end)
        sign = -1.0 if side == 'near' else 1.0
        e = {'side': side, 'strip_edge_z_m': edge, 'overhang_m': over}
        if over <= 1e-9 * length:
            e.update(status='NO_OVERHANG', mantle_htc_w_m2k=None, biot=None, beta=None,
                     decay_length_m=None, fitted_decay_length_m=None,
                     fit_status='NOT_FORMED_NO_DECAY_LENGTH', fit_window_beyond_edge_m=None)
            edges[side] = e
            continue
        lo_z, hi_z = min(edge, end), max(edge, end)
        parts = [(_overlap(zz - cell / 2, zz + cell / 2, lo_z, hi_z), hh) for zz, hh in zip(z, h)]
        cover = math.fsum(p for p, _ in parts)
        hm = math.fsum(p * v for p, v in parts) / cover
        e['mantle_htc_w_m2k'] = hm
        if not hm > 0.0:
            e.update(status='NO_MANTLE_COOLING_ON_OVERHANG', biot=0.0, beta=None,
                     decay_length_m=None, fitted_decay_length_m=None,
                     fit_status='NOT_FORMED_NO_DECAY_LENGTH', fit_window_beyond_edge_m=None)
            edges[side] = e
            continue
        cf = falloff_length(roll.radius_m, hm, roll.conductivity_w_mk,
                            roll.radial_conductivity_scale)
        ell = cf['decay_length_m']
        e.update(status='COMPUTED', biot=cf['biot'], beta=cf['beta'], decay_length_m=ell,
                 fin_length_small_biot_m=cf['fin_length_small_biot_m'],
                 large_biot_limit_m=cf['large_biot_limit_m'])
        lo, hi = FALLOFF_FIT_WINDOW[0] * ell, FALLOFF_FIT_WINDOW[1] * ell
        e['fit_window_beyond_edge_m'] = [lo, hi]
        if hi > over:
            e.update(fitted_decay_length_m=None, fit_status='OVERHANG_SHORTER_THAN_FIT_WINDOW',
                     fit_cells=0)
            edges[side] = e
            continue
        dist = [sign * (zz - edge) for zz in z]
        status, fitted, n = _fit_decay(dist, cell, g, lo, hi)
        heated = any(_overlap(edge + sign * lo, edge + sign * hi, x['start_m'], x['end_m']) > 0
                     if sign > 0 else
                     _overlap(edge - hi, edge - lo, x['start_m'], x['end_m']) > 0
                     for x in heaters)
        if status == 'FITTED' and heated:
            status = 'FITTED_HEAT_INPUT_IN_WINDOW'
        e.update(fitted_decay_length_m=fitted, fit_status=status, fit_cells=n)
        edges[side] = e
    return {'status': 'COMPUTED', 'edges': edges, 'frame': FALLOFF_FRAME,
            'basis': list(FALLOFF_BASIS)}
