"""Roll stack of a four-high mill with the roll kiss in one solver (SPEC23 package 2).

Status ``UNVALIDATED_ROLL_STACK_SCREENING``. A pure solver: nothing in the engine calls it yet
(SPEC23 package 3 wires it); standard library only; no import of any ``band_*`` module. Source of
every fact: the Phase 3 research report
``docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md`` sections 1.1 and 1.2
(source ids ``P3-...``, tags as printed there; a tag is never upgraded) and SPEC23 package 2.

Model (half model, upper roll pair; ``x`` along the barrel from the MILL centre, ``x`` in
``[0, L_w/2]``; the strip is centred; top and bottom halves alike).

Signs and frames (L7). Displacements positive AWAY from the pass line. ``q`` WR-BUR line load
(N/m, per unit length of one roll); ``s`` gap-side line load on the work roll: strip force per
width under the strip, WR-WR kiss force per length outside it. ``J`` bending force PER CHOCK (N),
positive opens the gap at the barrel ends. Cambers are radius deviations of ONE roll (ground plus
thermal), positive = larger roll. ``h`` is the gauge (both rolls). Whole-mill forces: screw load
``P``, strip force ``F_s = 2*sum_strip s_j*dx_j``, kiss force ``F_k = 2*sum_kiss s_j*dx_j``;
``P = F_s + F_k + 2*J`` for a housing reaction of the bender, ``F_s + F_k`` for a backup-chock
reaction.

1. Slices. Breakpoints ``0``, ``B/2``, ``min(L_b, L_w)/2``, ``L_w/2`` (and ``B/2 - edge_zone_m``
   with an edge zone); breakpoints closer than ``BREAKPOINT_MERGE_M`` are one. Each interval is
   cut into ``ceil(length/target - 1e-9)`` equal slices (``body_slice_m`` inside
   ``[0, B/2 - edge_zone_m]``, ``edge_slice_m`` inside the edge zone, ``overhang_slice_m``
   outside the strip). A physical edge (strip edge, barrel ends) never falls inside a slice (L4).
   A slice's load acts as a point force ``q_j*dx_j`` at its centre (error O(dx^2), measured by the
   refinement test).
2. Beam influence [P3-JIA11 FT eq. 4, operators restored by derivation in the research]:
   cantilever clamped at ``x = 0``, unit force at ``x_j``:
   ``c(x_i, x_j) = x<^2*(3*x> - x<)/(6*E*I) + kappa*x</(G*A)``, ``I = pi*D^4/64``,
   ``A = pi*D^2/4``, ``G = E/(2*(1 + nu))``, ``kappa = 4/3`` (the research's shear factor:
   ``(1 + nu)*D^2*x</(6*E*I) = (4/3)*x</(G*A)`` [derived]). Backup roll with the bearing reaction
   at ``L_s/2``: ``c_b'(x_i, x_j) = c_b(x_i, x_j) - c_b(x_i, L_s/2)`` [derived; P3-JIA11 eq. 7
   gives a closed form whose signs were lost]. Bending: ``c_w(x_i, L_J/2)`` per unit ``J``.
3. Strip-side and kiss indentation [P3-OGA91 FT eq. 6; closed form derived in the research,
   checked to 1e-6 against brute-force integration]: approach on the patch centre line, relative
   to the depth ``d = D_w/e``, per unit LINE load spread uniformly over the rolling-direction
   length ``2a`` and the axial offsets ``[s1, s2]``:
   ``K(s1, s2) = ((1 - nu^2)/(pi*E))*(F(s2) - F(s1) - 2a*(asinh(s2/d) - asinh(s1/d)))/(2a)``,
   ``F(s) = sign(s)*2*(a*asinh(|s|/a) + |s|*asinh(a/|s|))``, ``F(0) = 0``; ``K_ij`` adds the
   mirror slice. Patch half-length: the bite half-length on a strip slice; on a kiss slice the
   Hertz half-width of two equal cylinders ``b_k = sqrt(4*k*R_w*(1 - nu^2)/(pi*E))`` [derived] at
   ``k = max(s_j, k_floor)``, ``k_floor = KISS_FLOOR_FRACTION*p_ref`` (a linearisation floor
   only; the result does not depend on it: test). This is the research prototype's kiss law (the
   strip and kiss indentations interact through one kernel); P3-JIA11 [FT] argues the half-space
   kernel does not suit the short kiss length and uses a pointwise cylinder approach, P3-OGA91
   [FT] a second kernel matrix (its eq. 8). The benchmarks do not decide between them. The kernel
   has no barrel-end correction ``2.4*(1 - r_neck/R_barrel)`` (SS-S8, not re-read): near the
   barrel end the half-space is too stiff.
4. WR-BUR approach [P3-IHI09 FT eq. 14; P3-JIA11 FT eq. 16-17]:
   ``delta(q) = (2*q*(1 - nu^2)/(pi*E))*(2/3 + ln(4*D_w*D_b/b^2))``,
   ``b^2 = 8*(1 - nu^2)*q*R_w*R_b/(pi*E*(R_w + R_b))``, ``delta(0) = 0``. The sources disagree on
   the constant (P3-JIA11 as extracted is smaller by ``ln 4`` in the bracket; Johnson's form
   [from memory] has -1 for +2/3); this module uses the P3-IHI09 form (open point O9). Newton
   linearisation at ``max(q_i, q_floor)``, ``q_floor = APPROACH_FLOOR_FRACTION*p_ref`` (floor of
   the linearisation point only; the residual uses the exact ``delta``).
5. Strip law, linear about the case bite (the research prototype's law; its open decision 5):
   ``p(h_i, H_i) = p_ref - Q*(h_i - h_ref) + Q_in*(H_i - H_bar)``, ``p_ref = F/B``,
   ``Q = -dF/dh/B``, ``Q_in = dF/dH/B``. Feedback: ``s_i = p(h_i, H_i) - K*[(h_i - h_bar) -
   (h_bar/H_bar)*(H_i - H_bar)]``, ``h_bar`` the width-weighted mean gauge over the strip slices
   (L5) [P3-IHI09 FT eq. 17 in the repository's form]. ``H_i - H_bar`` is the entry deviation
   with its width-weighted mean removed (zero without one); ``H_bar`` is the entry thickness.
   Entry flatness (SPEC23 package 6) [derived in SPEC23]: the incoming fibre's length strain
   ``e_in,i`` (its width-weighted mean removed) adds ``+ K_e*e_in,i`` to the strip row,
   ``K_e = N_x'*E_strip`` (``(N_x' + N_e')*E_strip`` with the entry-tension term): lengths
   multiply, small strains add, so the exit elongation is ``eps_i = e_in,i + xi*((H_i -
   H_bar)/H_bar - (h_i - h_bar)/h_bar)``, the pointwise exit tension falls by ``E*eps_i`` and the
   force rises by ``N_x'*E*eps_i``. Zero without it.
6. Unknowns ``q_i``, ``s_i``, ``Y`` (work-roll axis at the centre minus its nominal height),
   ``D`` (backup axis minus work axis minus both radii at the centre). Gap
   ``h_i = 2*(Y + sum_j c_w(i,j)*(s_j - q_j)*dx_j + c_w(i, L_J/2)*J - c_w,i + sum_j K_ij*s_j)``.
   (A) WR-BUR in contact: ``D + sum_j [c_b'(i,j) + c_w(i,j)]*q_j*dx_j - sum_j c_w(i,j)*s_j*dx_j
   - c_w(i, L_J/2)*J - c_b,i - c_w,i + delta(q_i) = 0``; otherwise ``q_i = 0``. (B) strip slice:
   the strip law; kiss slice in contact: ``h_i = 0``; open: ``s_i = 0``. (C) work-roll balance
   ``sum_j (s_j - q_j)*dx_j + J = 0`` [P3-JIA11 FT eq. 21]. (D) the held quantity:
   ``centre_gauge`` (the even quadratic through the first two slice centres equals ``h_c``),
   ``screw_load`` (``2*sum_j q_j*dx_j - 2*J_bur = P``, ``J_bur = J`` for a backup-chock
   reaction, else 0; P3-JIA11 FT eq. 21 reacts the bender through the roll contact, "the usual
   design reacts it in the backup chock" [from memory] in the research, open point O2) or
   ``screw_position`` (backup bearing axis ``Y + D + sum_j c_b'(L_s/2, j)*q_j*dx_j - P/K_h = S``,
   ``K_h`` the housing stiffness of the half stack: force on the upper pair per unit bearing
   displacement).
7. Contact iteration. Each step: patch widths from the current ``s``, kernel, linearised
   ``delta``, assemble the rows of the active unknowns, scale every row by its largest
   coefficient, Gaussian elimination with partial pivoting (a pivot below ``PIVOT_TOLERANCE``
   after scaling: ``SINGULAR_SYSTEM``; no exception leaves the solver). Then the sets: release a
   WR-BUR slice with ``q < 0`` and a kiss slice with ``s < 0`` [P3-OGA91 FT p.600]; close a
   possible WR-BUR slice whose geometric gap (row (A) without ``delta``) is negative and an open
   kiss slice with ``h < 0``; "negative" means below minus ``ACTIVE_SET_TIE_FRACTION`` of the
   largest line load (forces) or of ``h_ref`` (gaps), slices in index order, so a round-off tie
   never flips a set (L11). ``CONVERGED`` when the sets did not change, the largest change of
   ``q, s`` is below ``load_tolerance`` of the largest line load AND the nonlinear residual
   (exact ``delta``, exact Hertz widths from the final ``s``; WR-BUR, kiss and held-gauge rows
   scaled by ``h_ref``, strip rows by ``p_ref``, the balance and the screw load by the strip
   load) is at most ``residual_tolerance``. When a set pair repeats, switch ONCE to damped steps
   (``q <- (1 - r)*q_old + r*q_new``, same for ``s``, ``r = DAMPED_RELAXATION``) and clear the
   memory of sets: a later convergence is ``CONVERGED_WITH_DAMPED_STEPS``, a second repetition
   ``ACTIVE_SET_CYCLING``; at ``max_iterations`` ``NOT_CONVERGED_ITERATION_LIMIT``. Every
   non-converged status returns the last state with its residual (L3, L12). No clamp of ``q``
   or ``s`` (L10). The step is Newton's in ``delta`` and the strip law but lags the kiss patch
   widths (a fixed point in them): with the kiss active one step is not a tangent, so a
   sensitivity is formed from re-solved states.
8. Model range: ``INSIDE``; ``OUTSIDE_LINEAR_STRIP_LAW_RANGE`` when ``max |h_i - h_ref| >
   LINEAR_LAW_RANGE_FRACTION*h_ref`` on the strip (the strip law is the bite's tangent);
   ``NEGATIVE_GAUGE`` when a strip slice has ``h_i <= 0``.
9. Where the gauge is known: at slice centres only (between them the collocated force does not
   pin it; evaluating the kernel between centres is wrong). A gauge elsewhere is the linear
   interpolation between slice centres (mirror-symmetric about ``x = 0``, so it is the first
   centre's gauge for ``0 <= x <= x_1``, and the last centre's beyond the last centre); the
   centre gauge is the even quadratic ``h(0) = (x2^2*h1 - x1^2*h2)/(x2^2 - x1^2)`` [derived in
   SPEC23]. A profile feature shorter than about 10 slice widths is not resolved.

10. Full-length model (SPEC23 package 7, ``solve_full_stack``): tilt, entry wedge and an
   off-centre strip, with a translation and a rotation per roll and force and moment balance per
   roll; with symmetric inputs it reproduces this half model (tests). Its frames and equations
   are at the section "full-length model" below.

Camber inputs are callables ``x -> radius deviation (m)`` or ``{'x_m': [...],
'radius_deviation_m': [...]}`` interpolated linearly and held constant beyond the first and last
point. The entry deviation takes the same forms (``{'x_m', 'entry_deviation_m'}``).
"""
from dataclasses import asdict, dataclass
import math

STATUS = 'UNVALIDATED_ROLL_STACK_SCREENING'
HELD = ('centre_gauge', 'screw_load', 'screw_position')
BENDING_REACTIONS = ('housing', 'backup_chock')
SOLVER_STATUSES = ('CONVERGED', 'CONVERGED_WITH_DAMPED_STEPS', 'ACTIVE_SET_CYCLING',
                   'NOT_CONVERGED_ITERATION_LIMIT', 'SINGULAR_SYSTEM')
CONVERGED_STATUSES = ('CONVERGED', 'CONVERGED_WITH_DAMPED_STEPS')
RANGE_STATUSES = ('INSIDE', 'OUTSIDE_LINEAR_STRIP_LAW_RANGE', 'NEGATIVE_GAUGE')

SHEAR_FACTOR = 4.0 / 3.0                 # [derived] (1 + nu)*D^2/(6*E*I) = (4/3)/(G*A)
LINEAR_LAW_RANGE_FRACTION = 0.10         # [D, SPEC23: analyst choice] range of the strip law
KISS_FLOOR_FRACTION = 1e-3               # [D, SPEC23: analyst choice] of p_ref, Hertz width only
APPROACH_FLOOR_FRACTION = 1e-6           # [D, SPEC23: analyst choice] of p_ref, linearisation
DAMPED_RELAXATION = 0.5                  # [D, SPEC23: analyst choice] steps after a cycle
LOAD_TOLERANCE = 1e-9                    # [D, SPEC23: analyst choice] of the largest line load
RESIDUAL_TOLERANCE = 1e-7                # [D, SPEC23: analyst choice] scaled nonlinear residual
MAX_ITERATIONS = 80                      # [D, SPEC23: analyst choice] contact iterations
PIVOT_TOLERANCE = 1e-14                  # [D, SPEC23: analyst choice] after row scaling
ACTIVE_SET_TIE_FRACTION = 1e-12          # [D, SPEC23 L11: analyst choice] set-update tie band
BREAKPOINT_MERGE_M = 1e-9                # [D, SPEC23: analyst choice] one physical edge
CROWN_EDGE_DISTANCE_M = 0.025            # [D, SPEC23: analyst choice; C25-type, from memory]
EDGE_DROP_NEAR_M = 0.015                 # [P3-WEI23 EX] edge drop: gauge at 115 mm minus 15 mm
EDGE_DROP_FAR_M = 0.115                  # [P3-WEI23 EX]
MIN_STRIP_SLICES = 4
MIN_OVERHANG_SLICES = 2

FLAGS = ('STACK_NOT_CONVERGED', 'STACK_CONVERGED_WITH_DAMPED_STEPS',
         'STACK_OUTSIDE_LINEAR_STRIP_LAW', 'ROLL_KISS_ACTIVE')

BASIS = (
    'Symmetric four-high slit-beam stack (half model, upper roll pair) with influence functions '
    '[P3 1.1; P3-JIA11 FT, P3-OGA91 FT].',
    'Beams with shear: cantilever influence [P3-JIA11 FT eq. 4, operators restored by '
    'derivation in the research], shear factor 4/3 [derived]; backup roll reacted at the '
    'bearing centre [derived].',
    'Strip-side and kiss indentation: half-space patch kernel [P3-OGA91 FT eq. 6; closed form '
    'derived in the research, checked to 1e-6]; kiss patch = Hertz half-width of two equal '
    'cylinders [derived], the research prototype\'s kiss law.',
    'WR-BUR approach [P3-IHI09 FT eq. 14; P3-JIA11 FT eq. 16-17], the P3-IHI09 constant (open '
    'point O9).',
    'Strip law linear about the case bite with tension feedback [P3-IHI09 FT eq. 17 in the '
    'repository\'s form]; work-roll balance [P3-JIA11 FT eq. 21].',
    'Contact sets by release and closure [P3-OGA91 FT p.600]; damped steps after a repeated set '
    'pair, relaxation 0.5 [D, SPEC23: analyst choice].',
    'Linearisation floors 1e-3 (kiss width) and 1e-6 (WR-BUR approach) of the strip line load '
    '[D, SPEC23: analyst choice]; the residual uses the exact laws.',
    'Gauge known at slice centres only; centre gauge = even quadratic through the first two '
    'slice centres [derived in SPEC23].',
)
LIMITATIONS = (
    'Symmetric mill and loads, strip centred; top and bottom halves alike.',
    'Linear strip law about the case bite; no lateral metal flow.',
    'Half-space kernel without the barrel-end correction (near the barrel end the roll surface '
    'is too stiff).',
    'The WR-BUR approach uses the P3-IHI09 constant; the sources disagree on it.',
    'The bender reaction is as entered (housing or backup chock); how a plant reacts it is not '
    'known.',
    'Not compared with a mill.',
)


# ------------------------------------------------------------------ validation helpers
def _num(name, value, lo=None, hi=None, lo_open=False, hi_open=False, words=''):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name} must be a number')
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f'{name} must be finite')
    bad = ((lo is not None and (v < lo or (lo_open and v == lo)))
           or (hi is not None and (v > hi or (hi_open and v == hi))))
    if bad:
        left = '(' if lo_open else '['
        right = ')' if hi_open else ']'
        rng = f'{left}{"-inf" if lo is None else lo}, {"inf" if hi is None else hi}{right}'
        raise ValueError(f'{name} must be in {rng}{words}')
    return v


@dataclass(frozen=True)
class StackGeometry:
    """Roll sizes and positions of a symmetric four-high mill (diameters, barrel lengths and
    centre distances in m, all whole lengths, not halves)."""
    work_roll_diameter_m: float
    backup_roll_diameter_m: float
    work_barrel_length_m: float
    backup_barrel_length_m: float
    bearing_centre_distance_m: float
    bending_centre_distance_m: float
    youngs_modulus_pa: float
    poisson_ratio: float
    bending_reaction: str = 'housing'
    shear_factor: float = SHEAR_FACTOR

    def validate(self):
        p = 'geometry.'
        for k in ('work_roll_diameter_m', 'backup_roll_diameter_m'):
            _num(p + k, getattr(self, k), 0.0, 2.0, lo_open=True)
        for k in ('work_barrel_length_m', 'backup_barrel_length_m'):
            _num(p + k, getattr(self, k), 0.0, 10.0, lo_open=True)
        ls = _num(p + 'bearing_centre_distance_m', self.bearing_centre_distance_m, 0.0, 20.0,
                  lo_open=True)
        lj = _num(p + 'bending_centre_distance_m', self.bending_centre_distance_m, 0.0, 20.0,
                  lo_open=True)
        if ls < self.backup_barrel_length_m:
            raise ValueError('geometry.bearing_centre_distance_m must be >= the backup barrel '
                             'length: bearing centres must lie outside the barrel')
        if lj < self.work_barrel_length_m:
            raise ValueError('geometry.bending_centre_distance_m must be >= the work barrel '
                             'length: bending centres must lie outside the barrel')
        _num(p + 'youngs_modulus_pa', self.youngs_modulus_pa, 1e10, 1e12)
        _num(p + 'poisson_ratio', self.poisson_ratio, 0.0, 0.5, hi_open=True)
        if self.bending_reaction not in BENDING_REACTIONS:
            raise ValueError('geometry.bending_reaction must be one of '
                             + ', '.join(BENDING_REACTIONS))
        _num(p + 'shear_factor', self.shear_factor, 0.0, 10.0)
        return self


@dataclass(frozen=True)
class StripLaw:
    """The linear strip law about the case bite: width and gauges (m), force per width
    ``F/B`` (N/m), stiffness per width ``-dF/dh/B`` and entry stiffness per width ``dF/dH/B``
    (Pa, whole strip force over width), half the bite length (m)."""
    width_m: float
    exit_thickness_m: float
    entry_thickness_m: float
    force_per_width_n_m: float
    stiffness_per_width_pa: float
    entry_stiffness_per_width_pa: float = 0.0
    bite_half_length_m: float = 1e-3

    def validate(self):
        p = 'strip.'
        _num(p + 'width_m', self.width_m, 0.0, 10.0, lo_open=True)
        h = _num(p + 'exit_thickness_m', self.exit_thickness_m, 0.0, 0.1, lo_open=True)
        big = _num(p + 'entry_thickness_m', self.entry_thickness_m, 0.0, 0.1, lo_open=True)
        if not h < big:
            raise ValueError('strip.exit_thickness_m must be below strip.entry_thickness_m')
        _num(p + 'force_per_width_n_m', self.force_per_width_n_m, 0.0, None, lo_open=True)
        _num(p + 'stiffness_per_width_pa', self.stiffness_per_width_pa, 0.0, None,
             lo_open=True, words=' (a zero stiffness is not a bite)')
        _num(p + 'entry_stiffness_per_width_pa', self.entry_stiffness_per_width_pa)
        _num(p + 'bite_half_length_m', self.bite_half_length_m, 0.0, 0.05, lo_open=True)
        return self


@dataclass(frozen=True)
class StackNumerics:
    """Slice layout (m) and solver controls. The default layout is SPEC23's (strip body 20 mm,
    last 60 mm of the strip and the overhang 10 mm), within 2 % of a 5 mm layout for the kiss
    force, crown and edge drop on the demo pass."""
    body_slice_m: float = 0.02
    edge_zone_m: float = 0.06
    edge_slice_m: float = 0.01
    overhang_slice_m: float = 0.01
    max_iterations: int = MAX_ITERATIONS
    load_tolerance: float = LOAD_TOLERANCE
    residual_tolerance: float = RESIDUAL_TOLERANCE
    damped_relaxation: float = DAMPED_RELAXATION
    kiss_floor_fraction: float = KISS_FLOOR_FRACTION
    approach_floor_fraction: float = APPROACH_FLOOR_FRACTION

    def validate(self):
        p = 'numerics.'
        for k in ('body_slice_m', 'edge_slice_m', 'overhang_slice_m'):
            _num(p + k, getattr(self, k), 1e-3, 0.1)
        _num(p + 'edge_zone_m', self.edge_zone_m, 0.0, 10.0)
        if (isinstance(self.max_iterations, bool) or not isinstance(self.max_iterations, int)
                or not 1 <= self.max_iterations <= 1000):
            raise ValueError('numerics.max_iterations must be an integer in [1, 1000]')
        _num(p + 'load_tolerance', self.load_tolerance, 0.0, 1e-3, lo_open=True)
        _num(p + 'residual_tolerance', self.residual_tolerance, 0.0, 1e-2, lo_open=True)
        _num(p + 'damped_relaxation', self.damped_relaxation, 0.0, 1.0, lo_open=True,
             hi_open=True)
        for k in ('kiss_floor_fraction', 'approach_floor_fraction'):
            _num(p + k, getattr(self, k), 0.0, 0.1, lo_open=True)
        return self


# ------------------------------------------------------------------ building blocks
def cantilever_influence(xi, xj, flexural_rigidity_n_m2, shear_compliance_per_n):
    """Deflection (m) at ``xi`` of a beam clamped at ``x = 0`` per unit force (N) at ``xj``
    (same side): ``x<^2*(3*x> - x<)/(6*E*I) + kappa*x</(G*A)`` [P3-JIA11 FT eq. 4, operators
    restored by derivation]; ``shear_compliance_per_n = kappa/(G*A)``."""
    lo, hi = (xj, xi) if xi >= xj else (xi, xj)
    return lo * lo * (3.0 * hi - lo) / (6.0 * flexural_rigidity_n_m2) + shear_compliance_per_n * lo


def _f_patch(a, s):
    if s == 0.0:
        return 0.0
    t = abs(s)
    v = 2.0 * (a * math.asinh(t / a) + t * math.asinh(a / t))
    return v if s > 0 else -v


def patch_kernel(half_length_m, depth_m, s1_m, s2_m, youngs_modulus_pa, poisson_ratio):
    """Surface approach (m) on the patch centre line, relative to the depth ``d``, per unit
    LINE load (N/m) spread uniformly over the rolling-direction length ``2a`` and the axial
    offsets ``[s1, s2]`` [P3-OGA91 FT eq. 6; closed form derived in the research]."""
    a, d = half_length_m, depth_m
    v = (_f_patch(a, s2_m) - _f_patch(a, s1_m)
         - 2.0 * a * (math.asinh(s2_m / d) - math.asinh(s1_m / d)))
    return (1.0 - poisson_ratio ** 2) / (math.pi * youngs_modulus_pa) * v / (2.0 * a)


def wr_bur_approach(q_n_m, work_roll_diameter_m, backup_roll_diameter_m, youngs_modulus_pa,
                    poisson_ratio):
    """Approach of the WR and BUR axes (m) under the line load ``q`` (N/m, per unit length)
    and ``d delta/dq`` (m2/N) [P3-IHI09 FT eq. 14; P3-JIA11 FT eq. 16-17]. ``delta(0) = 0``; for
    ``q <= 0`` the approach is zero and the derivative is not defined (``None``)."""
    if q_n_m <= 0.0:
        return 0.0, None
    nu2 = 1.0 - poisson_ratio ** 2
    c = 2.0 * nu2 / (math.pi * youngs_modulus_pa)
    rw, rb = work_roll_diameter_m / 2.0, backup_roll_diameter_m / 2.0
    b2 = 8.0 * nu2 * q_n_m * rw * rb / (math.pi * youngs_modulus_pa * (rw + rb))
    lg = math.log(4.0 * work_roll_diameter_m * backup_roll_diameter_m / b2)
    return c * q_n_m * (2.0 / 3.0 + lg), c * (2.0 / 3.0 + lg - 1.0)


def hertz_half_width_m(k_n_m, work_roll_diameter_m, youngs_modulus_pa, poisson_ratio):
    """Half-width (m) of the contact of two equal cylinders under the line load ``k`` (N/m)
    [derived]: ``sqrt(4*k*R_w*(1 - nu^2)/(pi*E))``."""
    return math.sqrt(4.0 * k_n_m * (work_roll_diameter_m / 2.0) * (1.0 - poisson_ratio ** 2)
                     / (math.pi * youngs_modulus_pa))


def even_quadratic_weights(x1, x2):
    """``(w1, w2)`` with ``h(0) = w1*h1 + w2*h2`` for the even quadratic ``a + b*x^2`` through
    ``(x1, h1)`` and ``(x2, h2)`` [derived in SPEC23]."""
    d = x2 * x2 - x1 * x1
    return x2 * x2 / d, -x1 * x1 / d


def _wmean(values, weights):
    return math.fsum(v * w for v, w in zip(values, weights)) / math.fsum(weights)


def _interp(xs, ys, x):
    """Linear interpolation, constant beyond the first and the last point."""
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
    x0, x1 = xs[lo], xs[hi]
    return ys[lo] + (ys[hi] - ys[lo]) * (x - x0) / (x1 - x0)


def _profile(name, spec, value_key):
    """A callable ``x -> value`` from a callable or ``{'x_m': [...], value_key: [...]}``."""
    if spec is None:
        return None
    if callable(spec):
        return spec
    if not isinstance(spec, dict) or set(spec) != {'x_m', value_key}:
        raise ValueError(f"{name} must be a callable or {{'x_m': [...], '{value_key}': [...]}}")
    xs, ys = list(spec['x_m']), list(spec[value_key])
    if len(xs) < 1 or len(xs) != len(ys):
        raise ValueError(f'{name}.x_m and {name}.{value_key} must be non-empty lists of '
                         'equal length')
    xs = [_num(f'{name}.x_m', v) for v in xs]
    ys = [_num(f'{name}.{value_key}', v) for v in ys]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f'{name}.x_m must be strictly increasing')
    return lambda x: _interp(xs, ys, x)


def _sample(name, fn, xs):
    out = []
    for x in xs:
        v = fn(x)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f'{name} must give a finite number at every slice centre')
        out.append(float(v))
    return out


# ------------------------------------------------------------------ slices
def slices(geometry, strip, numerics=None):
    """Slice layout of the half barrel: ``x_m`` (centres), ``dx_m`` (widths), ``edges_m``,
    ``strip`` (slice inside ``[0, B/2]``) and ``contact_possible`` (slice inside
    ``[0, min(L_b, L_w)/2]``), all per slice."""
    g, st = geometry.validate(), strip.validate()
    nm = (numerics or StackNumerics()).validate()
    lw, lb, b = g.work_barrel_length_m, g.backup_barrel_length_m, st.width_m
    if b > min(lw, lb):
        raise ValueError('strip.width_m: the strip is wider than a roll barrel')
    half_b, half_c, half_w = b / 2.0, min(lb, lw) / 2.0, lw / 2.0
    if nm.edge_zone_m >= half_b:
        raise ValueError('numerics.edge_zone_m must be below half the strip width')
    edge_start = half_b - nm.edge_zone_m
    points = {0.0, half_b, half_c, half_w}
    if nm.edge_zone_m > 0:
        points.add(edge_start)
    points = sorted(points)
    merged = [points[0]]
    for v in points[1:]:
        if v - merged[-1] > BREAKPOINT_MERGE_M:
            merged.append(v)
    edges, strip_flag, possible = [0.0], [], []
    for a, c in zip(merged, merged[1:]):
        if c <= half_b + BREAKPOINT_MERGE_M:
            in_edge = nm.edge_zone_m > 0 and a >= edge_start - BREAKPOINT_MERGE_M
            target, in_strip = (nm.edge_slice_m if in_edge else nm.body_slice_m), True
        else:
            target, in_strip = nm.overhang_slice_m, False
        n = max(1, math.ceil((c - a) / target - 1e-9))
        for k in range(n):
            edges.append(c if k == n - 1 else a + (c - a) * (k + 1) / n)
            strip_flag.append(in_strip)
            possible.append(c <= half_c + BREAKPOINT_MERGE_M)
    x = [(e0 + e1) / 2.0 for e0, e1 in zip(edges, edges[1:])]
    dx = [e1 - e0 for e0, e1 in zip(edges, edges[1:])]
    ns = sum(strip_flag)
    if ns < MIN_STRIP_SLICES:
        raise ValueError(f'numerics: the layout gives {ns} strip slices; at least '
                         f'{MIN_STRIP_SLICES} are needed (use thinner slices)')
    if lw > b and len(x) - ns < MIN_OVERHANG_SLICES:
        raise ValueError(f'numerics: the layout gives {len(x) - ns} slices outside the strip; '
                         f'at least {MIN_OVERHANG_SLICES} are needed (use thinner slices)')
    return {'x_m': x, 'dx_m': dx, 'edges_m': edges, 'strip': strip_flag,
            'contact_possible': possible}


# ------------------------------------------------------------------ linear algebra
def _solve_dense(rows, rhs):
    """Row-scaled Gaussian elimination with partial pivoting. Returns the solution or ``None``
    when a pivot after scaling is below ``PIVOT_TOLERANCE`` (singular)."""
    n = len(rhs)
    m = []
    for row, b in zip(rows, rhs):
        s = max(abs(v) for v in row)
        if s == 0.0:
            return None
        inv = 1.0 / s
        m.append([v * inv for v in row] + [b * inv])
    for c in range(n):
        piv, best = c, abs(m[c][c])
        for r in range(c + 1, n):
            v = abs(m[r][c])
            if v > best:
                piv, best = r, v
        if best < PIVOT_TOLERANCE:
            return None
        if piv != c:
            m[c], m[piv] = m[piv], m[c]
        pc = m[c]
        inv = 1.0 / pc[c]
        tail = pc[c + 1:]
        for r in range(c + 1, n):
            row = m[r]
            f = row[c] * inv
            if f != 0.0:
                row[c + 1:] = [u - f * w for u, w in zip(row[c + 1:], tail)]
    out = [0.0] * n
    for r in range(n - 1, -1, -1):
        row = m[r]
        out[r] = (row[n] - math.fsum(row[k] * out[k] for k in range(r + 1, n))) / row[r]
    return out


# ------------------------------------------------------------------ solver
class _Model:
    """Precomputed influence matrices of one geometry, strip and layout."""

    def __init__(self, g, st, nm, rigid_beams):
        lay = slices(g, st, nm)
        self.lay = lay
        self.x, self.dx = lay['x_m'], lay['dx_m']
        self.strip, self.possible = lay['strip'], lay['contact_possible']
        self.m = m = len(self.x)
        e, nu = g.youngs_modulus_pa, g.poisson_ratio
        self.e, self.nu, self.dw = e, nu, g.work_roll_diameter_m
        self.d_ref = g.work_roll_diameter_m / math.e
        shear_mod = e / (2.0 * (1.0 + nu))
        eiw = e * math.pi * g.work_roll_diameter_m ** 4 / 64.0
        eib = e * math.pi * g.backup_roll_diameter_m ** 4 / 64.0
        shw = g.shear_factor / (shear_mod * math.pi * g.work_roll_diameter_m ** 2 / 4.0)
        shb = g.shear_factor / (shear_mod * math.pi * g.backup_roll_diameter_m ** 2 / 4.0)
        x, dx = self.x, self.dx
        ls2, lj2 = g.bearing_centre_distance_m / 2.0, g.bending_centre_distance_m / 2.0
        if rigid_beams:
            zero = [0.0] * m
            self.gw = [list(zero) for _ in range(m)]       # c_w(i,j)*dx_j
            self.aq = [list(zero) for _ in range(m)]       # (c_b' + c_w)(i,j)*dx_j
            self.cwj = list(zero)
            self.cbb = list(zero)                          # c_b'(L_s/2, j)*dx_j
        else:
            self.gw = [[cantilever_influence(xi, xj, eiw, shw) * dj for xj, dj in zip(x, dx)]
                       for xi in x]
            cbs = [cantilever_influence(xi, ls2, eib, shb) for xi in x]
            self.aq = [[(cantilever_influence(xi, xj, eib, shb) - cbs[i]) * dj
                        + self.gw[i][j] for j, (xj, dj) in enumerate(zip(x, dx))]
                       for i, xi in enumerate(x)]
            self.cwj = [cantilever_influence(xi, lj2, eiw, shw) for xi in x]
            cbb0 = cantilever_influence(ls2, ls2, eib, shb)
            self.cbb = [(cantilever_influence(ls2, xj, eib, shb) - cbb0) * dj
                        for xj, dj in zip(x, dx)]
        self.sidx = [i for i in range(m) if self.strip[i]]
        self.oidx = [i for i in range(m) if not self.strip[i]]
        self.sw = [dx[i] for i in self.sidx]
        self.kern = [[0.0] * m for _ in range(m)]
        a = st.bite_half_length_m
        for j in self.sidx:
            self._column(j, a)
        self.dw_db = (g.work_roll_diameter_m, g.backup_roll_diameter_m)

    def _column(self, j, a):
        xj, h = self.x[j], self.dx[j] / 2.0
        e, nu, d = self.e, self.nu, self.d_ref
        col = self.kern
        for i, xi in enumerate(self.x):
            col[i][j] = (patch_kernel(a, d, xi - xj - h, xi - xj + h, e, nu)
                         + patch_kernel(a, d, xi + xj - h, xi + xj + h, e, nu))

    def kiss_columns(self, s, k_floor):
        for j in self.oidx:
            self._column(j, hertz_half_width_m(max(s[j], k_floor), self.dw, self.e, self.nu))


class _SetMemory:
    """Memory of the contact-set pairs (WR-BUR, kiss) after each step. A changed set pair that
    was seen before switches ONCE to damped steps and clears the memory ('switch'); a second
    repetition is 'cycling'; otherwise 'step'."""

    def __init__(self):
        self.seen, self.damped = set(), False

    def update(self, key, changed):
        if changed and key in self.seen:
            if not self.damped:
                self.damped, self.seen = True, set()
                return 'switch'
            return 'cycling'
        self.seen.add(key)
        return 'step'


def _held(held, strip):
    if not isinstance(held, (tuple, list)) or len(held) != 2 or held[0] not in HELD:
        raise ValueError('held must be (kind, value) with kind one of ' + ', '.join(HELD))
    kind, val = held
    if kind == 'centre_gauge':
        if val is None:
            val = strip.exit_thickness_m
        return kind, _num('held centre_gauge', val, 0.0, 0.1, lo_open=True)
    if kind == 'screw_load':
        return kind, _num('held screw_load', val, 0.0, None, lo_open=True,
                          words=' (the screws only push)')
    if not isinstance(val, (tuple, list)) or len(val) != 2:
        raise ValueError('held screw_position must be (screw_position_m, '
                         'housing_stiffness_n_m)')
    return kind, (_num('held screw_position_m', val[0]),
                  _num('held housing_stiffness_n_m', val[1], 0.0, None, lo_open=True,
                       words=' (it divides the screw load)'))


def solve_stack(geometry, strip, *, feedback_stiffness_per_width_pa=0.0, bending_n_per_chock=0.0,
                work_roll_camber=None, backup_roll_camber=None, held=('centre_gauge', None),
                kiss=True, entry_deviation_m=None, start=None, numerics=None,
                rigid_beams=False, entry_strain=None, entry_strain_stiffness_per_width_pa=0.0):
    """Solve the stack for one state. Inputs are refused with a ``ValueError`` naming the key;
    a solver outcome is never an exception: the result's ``status`` is one of
    ``SOLVER_STATUSES`` and every non-converged status carries the last state and its
    residual. ``start`` is an earlier result on the same slice layout (warm start).
    ``rigid_beams=True`` sets every beam influence to zero (the half-space-only limit).
    ``entry_strain``: the incoming strip's length strain across the width (a callable or
    ``{'x_m': [...], 'entry_strain': [...]}``, from the strip centre; positive = longer fibre),
    its width-weighted mean removed over the strip slices; it adds
    ``entry_strain_stiffness_per_width_pa*e_in,i`` (Pa, ``N_x'*E_strip``) to each strip row
    (SPEC23 package 6). Without it the solve is the one of package 2, bit for bit."""
    g, st = geometry.validate(), strip.validate()
    nm = (numerics or StackNumerics()).validate()
    k_fb = _num('feedback_stiffness_per_width_pa', feedback_stiffness_per_width_pa, 0.0, 1e16)
    bend = _num('bending_n_per_chock', bending_n_per_chock)
    kind, hval = _held(held, st)
    k_e = _num('entry_strain_stiffness_per_width_pa', entry_strain_stiffness_per_width_pa,
               0.0, 1e16)
    kiss = bool(kiss)
    mod = _Model(g, st, nm, bool(rigid_beams))
    m, x, dx = mod.m, mod.x, mod.dx
    wc = _profile('work_roll_camber', work_roll_camber, 'radius_deviation_m')
    bc = _profile('backup_roll_camber', backup_roll_camber, 'radius_deviation_m')
    ed = _profile('entry_deviation_m', entry_deviation_m, 'entry_deviation_m')
    cwr = _sample('work_roll_camber', wc, x) if wc else [0.0] * m
    cbr = _sample('backup_roll_camber', bc, x) if bc else [0.0] * m
    dent = _deviation_from_mean('entry_deviation_m', ed, mod)
    es = _profile('entry_strain', entry_strain, 'entry_strain')
    ein = _deviation_from_mean('entry_strain', es, mod)
    fin = [k_e * v for v in ein]                 # line load of the entry flatness (N/m)
    p_ref, q_s = st.force_per_width_n_m, st.stiffness_per_width_pa
    q_in, h_ref, big_h = st.entry_stiffness_per_width_pa, st.exit_thickness_m, st.entry_thickness_m
    k_floor = nm.kiss_floor_fraction * p_ref
    q_floor = nm.approach_floor_fraction * p_ref
    j_bur = bend if g.bending_reaction == 'backup_chock' else 0.0
    dw, db = mod.dw_db
    e, nu = g.youngs_modulus_pa, g.poisson_ratio
    ctx = dict(mod=mod, bend=bend, cwr=cwr, cbr=cbr, dent=dent, fin=fin, p_ref=p_ref, q_s=q_s,
               q_in=q_in, h_ref=h_ref, big_h=big_h, k_fb=k_fb, k_floor=k_floor, kind=kind,
               hval=hval, j_bur=j_bur, dw=dw, db=db, e=e, nu=nu, width=st.width_m)

    if start is None:
        lc = math.fsum(dx[i] for i in range(m) if mod.possible[i])
        load = p_ref * st.width_m / 2.0
        q = [load / lc if mod.possible[i] else 0.0 for i in range(m)]
        s = [p_ref if mod.strip[i] else 0.0 for i in range(m)]
        wb = list(mod.possible)
        ks = [False] * m
        y_ax = d_ax = 0.0
    else:
        q, s, wb, ks, y_ax, d_ax = _start(start, mod, kiss)
    n = 2 * m + 2
    iy, idd = 2 * m, 2 * m + 1
    w1, w2 = even_quadratic_weights(x[0], x[1])
    swsum = math.fsum(mod.sw)
    hbar_lag = h_ref if start is None else start['mean_gauge_m']
    memory = _SetMemory()
    status = 'NOT_CONVERGED_ITERATION_LIMIT'
    relax = 1.0
    it = 0
    res_val, h_true = None, None
    for it in range(1, nm.max_iterations + 1):
        mod.kiss_columns(s, k_floor)
        kern, gw = mod.kern, mod.gw
        # gap rows h_i = hrow_i . u + hc_i over the full unknown vector
        hrow, hc = [], []
        for i in range(m):
            gi, ki = gw[i], kern[i]
            row = [-2.0 * v for v in gi]
            row += [2.0 * (u + w) for u, w in zip(gi, ki)]
            row += [2.0, 0.0]
            hrow.append(row)
            hc.append(2.0 * (mod.cwj[i] * bend - cwr[i]))
        hmean = [math.fsum(hrow[i][k] * dx[i] for i in mod.sidx) / swsum for k in range(n)]
        hcmean = math.fsum(hc[i] * dx[i] for i in mod.sidx) / swsum
        active = ([wb[i] for i in range(m)]
                  + [mod.strip[i] or (kiss and ks[i]) for i in range(m)] + [True, True])
        rows, rhs = [], []
        for i in range(m):                                   # (A) WR-BUR in contact
            if not wb[i]:
                continue
            ql = max(q[i], q_floor)
            dl, dd = wr_bur_approach(ql, dw, db, e, nu)
            row = list(mod.aq[i]) + [-v for v in gw[i]] + [0.0, 1.0]
            row[i] += dd
            rows.append(row)
            rhs.append(mod.cwj[i] * bend + cbr[i] + cwr[i] - (dl - dd * ql))
        coef_in = q_in + k_fb * hbar_lag / big_h
        for i in range(m):                                   # (B) gap side
            if mod.strip[i]:
                row = [(q_s + k_fb) * u - k_fb * w for u, w in zip(hrow[i], hmean)]
                row[m + i] += 1.0
                rows.append(row)
                rhs.append(p_ref + q_s * h_ref - (q_s + k_fb) * hc[i] + k_fb * hcmean
                           + coef_in * dent[i] + fin[i])
            elif kiss and ks[i]:
                rows.append(list(hrow[i]))
                rhs.append(-hc[i])
        row = [-v for v in dx] + list(dx) + [0.0, 0.0]       # (C) work-roll balance
        rows.append(row)
        rhs.append(-bend)
        if kind == 'centre_gauge':                           # (D) held quantity
            rows.append([w1 * u + w2 * v for u, v in zip(hrow[0], hrow[1])])
            rhs.append(hval - (w1 * hc[0] + w2 * hc[1]))
        elif kind == 'screw_load':
            rows.append([2.0 * v for v in dx] + [0.0] * (m + 2))
            rhs.append(hval + 2.0 * j_bur)
        else:
            s_pos, k_h = hval
            row = [cb - 2.0 * d / k_h for cb, d in zip(mod.cbb, dx)] + [0.0] * m + [1.0, 1.0]
            rows.append(row)
            rhs.append(s_pos - 2.0 * j_bur / k_h)
        cols = [k for k in range(n) if active[k]]
        red = _solve_dense([[r[k] for k in cols] for r in rows], rhs)
        if red is None or not all(math.isfinite(v) for v in red):
            status = 'SINGULAR_SYSTEM'
            break
        u = [0.0] * n
        for k, v in zip(cols, red):
            u[k] = v
        qn, sn = u[:m], u[m:2 * m]
        hn = [math.fsum(a * b for a, b in zip(hrow[i], u)) + hc[i] for i in range(m)]
        scale = max(abs(v) for v in qn + sn) or 1.0
        tie_f, tie_h = ACTIVE_SET_TIE_FRACTION * scale, ACTIVE_SET_TIE_FRACTION * h_ref
        changed = False
        for i in range(m):
            if wb[i]:
                if qn[i] < -tie_f:
                    wb[i], changed = False, True
            elif mod.possible[i]:
                gap = (u[idd] + math.fsum(a * b for a, b in zip(mod.aq[i], qn))
                       - math.fsum(a * b for a, b in zip(gw[i], sn))
                       - mod.cwj[i] * bend - cbr[i] - cwr[i])
                if gap < -tie_h:
                    wb[i], changed = True, True
            if kiss and not mod.strip[i]:
                if ks[i]:
                    if sn[i] < -tie_f:
                        ks[i], changed = False, True
                elif hn[i] < -tie_h:
                    ks[i], changed = True, True
        err = max(abs(a - b) for a, b in zip(qn + sn, q + s)) / scale
        if relax < 1.0:
            # damped step; an unknown that was not in the system (q_i = 0, s_i = 0 rows) stays
            # exactly zero, and the axis unknowns move with the loads
            qn = [(1.0 - relax) * a + relax * b if active[i] else 0.0
                  for i, (a, b) in enumerate(zip(q, qn))]
            sn = [(1.0 - relax) * a + relax * b if active[m + i] else 0.0
                  for i, (a, b) in enumerate(zip(s, sn))]
            u[iy] = (1.0 - relax) * y_ax + relax * u[iy]
            u[idd] = (1.0 - relax) * d_ax + relax * u[idd]
        q, s = qn, sn
        y_ax, d_ax = u[iy], u[idd]
        hbar_lag = _wmean([hn[i] for i in mod.sidx], mod.sw)
        step = memory.update((tuple(wb), tuple(ks)), changed)
        if step == 'switch':
            relax = nm.damped_relaxation
            continue
        if step == 'cycling':
            status = 'ACTIVE_SET_CYCLING'
            break
        if not changed and err < nm.load_tolerance:
            res_val, h_true = _residual(ctx, q, s, wb, ks, y_ax, d_ax, kiss)
            if res_val <= nm.residual_tolerance:
                status = 'CONVERGED_WITH_DAMPED_STEPS' if memory.damped else 'CONVERGED'
                break
            res_val = None
    if res_val is None:
        res_val, h_true = _residual(ctx, q, s, wb, ks, y_ax, d_ax, kiss)
    return _result(ctx, g, st, nm, status, it, res_val, h_true, q, s, wb, ks, y_ax, d_ax, kiss,
                   held=(kind, hval), entry_dev=dent, rigid=bool(rigid_beams), entry_strain=ein,
                   k_e=k_e)


def _deviation_from_mean(name, fn, mod):
    """Per slice: the profile minus its width-weighted mean over the strip slices (L5), zero
    outside the strip and without a profile. A profile that is the same on every strip slice
    has no deviation: exactly zero (L8), not a round-off remainder of the mean."""
    out = [0.0] * mod.m
    if not fn:
        return out
    raw = _sample(name, fn, mod.x)
    vals = [raw[i] for i in mod.sidx]
    if max(vals) == min(vals):
        return out
    mean = _wmean(vals, mod.sw)
    for i in mod.sidx:
        out[i] = raw[i] - mean
    return out


def _start(start, mod, kiss):
    if not isinstance(start, dict) or 'x_m' not in start:
        raise ValueError('start must be an earlier result of solve_stack')
    if len(start['x_m']) != mod.m or any(abs(a - b) > 1e-12
                                         for a, b in zip(start['x_m'], mod.x)):
        raise ValueError('start must come from the same slice layout')
    m = mod.m
    q = [float(v) for v in start['backup_line_load_n_m']]
    s = [0.0] * m
    it_s = iter(start['strip_line_load_n_m'])
    it_k = iter(start['kiss_line_load_n_m'])
    for i in range(m):
        s[i] = float(next(it_s)) if mod.strip[i] else float(next(it_k))
    wb = [bool(v) and mod.possible[i] for i, v in enumerate(start['contact']['wr_bur'])]
    ks = [bool(v) and kiss and not mod.strip[i]
          for i, v in enumerate(start['contact']['kiss'])]
    return q, s, wb, ks, float(start['Y_m']), float(start['D_m'])


def _residual(c, q, s, wb, ks, y_ax, d_ax, kiss):
    """Largest scaled nonlinear residual (exact approach, exact kiss widths) and the gauge."""
    mod = c['mod']
    m, dx = mod.m, mod.dx
    h_ref, p_ref, bend = c['h_ref'], c['p_ref'], c['bend']
    res = 0.0
    for i in range(m):
        if wb[i]:
            dl = wr_bur_approach(q[i], c['dw'], c['db'], c['e'], c['nu'])[0]
            r = (d_ax + math.fsum(a * b for a, b in zip(mod.aq[i], q))
                 - math.fsum(a * b for a, b in zip(mod.gw[i], s))
                 - mod.cwj[i] * bend - c['cbr'][i] - c['cwr'][i] + dl)
            res = max(res, abs(r) / h_ref)
    mod.kiss_columns(s, c['k_floor'])
    h = []
    for i in range(m):
        gi, ki = mod.gw[i], mod.kern[i]
        h.append(2.0 * (y_ax + math.fsum(gv * (sv - qv) + kv * sv
                                         for gv, kv, sv, qv in zip(gi, ki, s, q))
                        + mod.cwj[i] * bend - c['cwr'][i]))
    for i in mod.oidx:
        if kiss and ks[i]:
            res = max(res, abs(h[i]) / h_ref)
    hbar = _wmean([h[i] for i in mod.sidx], mod.sw)
    coef = c['q_in'] + c['k_fb'] * hbar / c['big_h']
    for i in mod.sidx:
        p = (p_ref - c['q_s'] * (h[i] - h_ref) - c['k_fb'] * (h[i] - hbar)
             + coef * c['dent'][i] + c['fin'][i])
        res = max(res, abs(p - s[i]) / p_ref)
    load = p_ref * c['width'] / 2.0
    bal = math.fsum([sv * d for sv, d in zip(s, dx)] + [-qv * d for qv, d in zip(q, dx)]
                    + [bend])
    res = max(res, abs(bal) / load)
    kind, val = c['kind'], c['hval']
    p_screw = 2.0 * math.fsum(qv * d for qv, d in zip(q, dx)) - 2.0 * c['j_bur']
    if kind == 'centre_gauge':
        w1, w2 = even_quadratic_weights(mod.x[0], mod.x[1])
        res = max(res, abs(w1 * h[0] + w2 * h[1] - val) / h_ref)
    elif kind == 'screw_load':
        res = max(res, abs(p_screw - val) / (2.0 * load))
    else:
        bearing = y_ax + d_ax + math.fsum(a * b for a, b in zip(mod.cbb, q))
        res = max(res, abs(bearing - p_screw / val[1] - val[0]) / h_ref)
    return res, h


def _result(c, g, st, nm, status, it, res, h, q, s, wb, ks, y_ax, d_ax, kiss, *, held,
            entry_dev, rigid, entry_strain, k_e):
    mod = c['mod']
    m, x, dx = mod.m, mod.x, mod.dx
    sidx, oidx = mod.sidx, mod.oidx
    w1, w2 = even_quadratic_weights(x[0], x[1])
    h_c = w1 * h[0] + w2 * h[1]
    hbar = _wmean([h[i] for i in sidx], mod.sw)
    fs = 2.0 * math.fsum(s[i] * dx[i] for i in sidx)
    fk = 2.0 * math.fsum(s[i] * dx[i] for i in oidx)
    kiss_on = [bool(kiss and ks[i]) and not mod.strip[i] for i in range(m)]
    kl = math.fsum(dx[i] for i in oidx if kiss_on[i] and s[i] > 0.0)
    p_screw = 2.0 * math.fsum(qv * d for qv, d in zip(q, dx)) - 2.0 * c['j_bur']
    bearing = y_ax + d_ax + math.fsum(a * b for a, b in zip(mod.cbb, q))
    h_ref = st.exit_thickness_m
    strip_h = [h[i] for i in sidx]
    if min(strip_h) <= 0.0:
        rng = 'NEGATIVE_GAUGE'
    elif max(abs(v - h_ref) for v in strip_h) > LINEAR_LAW_RANGE_FRACTION * h_ref:
        rng = 'OUTSIDE_LINEAR_STRIP_LAW_RANGE'
    else:
        rng = 'INSIDE'
    flags = []
    if status not in CONVERGED_STATUSES:
        flags.append('STACK_NOT_CONVERGED')
    if status == 'CONVERGED_WITH_DAMPED_STEPS':
        flags.append('STACK_CONVERGED_WITH_DAMPED_STEPS')
    if rng != 'INSIDE':
        flags.append('STACK_OUTSIDE_LINEAR_STRIP_LAW')
    if kl > 0.0:
        flags.append('ROLL_KISS_ACTIVE')
    kind, val = held
    held_out = ({'kind': kind, 'screw_position_m': val[0], 'housing_stiffness_n_m': val[1]}
                if kind == 'screw_position' else {'kind': kind, 'value': val})
    num = asdict(nm)
    num.update({'kiss_floor_n_m': c['k_floor'], 'approach_floor_n_m': nm.approach_floor_fraction
                * st.force_per_width_n_m, 'active_set_tie_fraction': ACTIVE_SET_TIE_FRACTION,
                'pivot_tolerance': PIVOT_TOLERANCE, 'slices': m, 'strip_slices': len(sidx),
                'rigid_beams': rigid, 'kiss_model': bool(kiss)})
    return {
        'status': status, 'model_status': STATUS, 'range_status': rng, 'iterations': it,
        'residual': res, 'x_m': list(x), 'dx_m': list(dx), 'strip': list(mod.strip),
        'exit_gauge_m': list(h), 'strip_line_load_n_m': [s[i] for i in sidx],
        'kiss_line_load_n_m': [s[i] for i in oidx], 'backup_line_load_n_m': list(q),
        'contact': {'wr_bur': list(wb), 'kiss': kiss_on}, 'Y_m': y_ax, 'D_m': d_ax,
        'centre_gauge_m': h_c, 'mean_gauge_m': hbar, 'strip_force_n': fs, 'kiss_force_n': fk,
        'kiss_length_per_side_m': kl, 'screw_load_n': p_screw,
        'bearing_axis_position_m': bearing, 'held': held_out,
        'bending_n_per_chock': c['bend'], 'bending_reaction': g.bending_reaction,
        'feedback_stiffness_per_width_pa': c['k_fb'], 'strip_width_m': st.width_m,
        'reference_exit_thickness_m': h_ref, 'entry_thickness_m': st.entry_thickness_m,
        'entry_deviation_m': [entry_dev[i] for i in sidx],
        'entry_strain': [entry_strain[i] for i in sidx],
        'entry_strain_stiffness_per_width_pa': k_e, 'numerics': num,
        'basis': list(BASIS), 'flags': flags, 'limitations': list(LIMITATIONS)}


# ------------------------------------------------------------------ derived quantities
def screw_position_of(state, housing_stiffness_n_m):
    """The screw position ``S`` (m) that holds this state: bearing axis minus ``P/K_h``
    (``K_h`` the housing stiffness of the half stack, N/m; ``P`` the whole-mill screw load)."""
    k_h = _num('housing_stiffness_n_m', housing_stiffness_n_m, 0.0, None, lo_open=True,
               words=' (it divides the screw load)')
    return state['bearing_axis_position_m'] - state['screw_load_n'] / k_h


def gauge_at(state, x_m):
    """Gauge (m, both rolls) at ``x_m`` from the mill centre: linear interpolation between slice
    centres, mirror-symmetric (the first centre's gauge for ``|x| <= x_1``, the last centre's
    beyond the last). Outside the strip this is the roll-surface gap."""
    xv = abs(_num('x_m', x_m))
    if xv > state['x_m'][-1] + state['dx_m'][-1] / 2.0 + 1e-12:
        raise ValueError('x_m must lie on the work-roll barrel')
    return _interp(state['x_m'], state['exit_gauge_m'], xv)


def crown_m(state, edge_distance_m=CROWN_EDGE_DISTANCE_M):
    """Centre gauge (even quadratic) minus the gauge ``edge_distance_m`` inside the strip edge
    (both on the gauge) [D, SPEC23: analyst choice; a C25-type crown, convention from memory]."""
    half = state['strip_width_m'] / 2.0
    e = _num('edge_distance_m', edge_distance_m, 0.0, half, lo_open=True)
    return state['centre_gauge_m'] - gauge_at(state, half - e)


def edge_drop_m(state):
    """Gauge 115 mm from the strip edge minus the gauge 15 mm from it [P3-WEI23 EX]."""
    half = state['strip_width_m'] / 2.0
    if half <= EDGE_DROP_FAR_M:
        raise ValueError('edge drop needs a strip wider than 230 mm')
    return gauge_at(state, half - EDGE_DROP_FAR_M) - gauge_at(state, half - EDGE_DROP_NEAR_M)


def i_units(state, xi=1.0, entry_flatness=None):
    """Exit flatness of the strip slices: ``eps_i = xi*((H_i - H_bar)/H_bar - (h_i -
    h_bar)/h_bar) + entry_flatness_i`` (entry flatness as a strain per strip slice; when not
    given, the state's own ``entry_strain``, zero without one), ``I_i = 1e5*(eps_i -
    mean_w(eps))``, width-weighted means (L5). Returns ``x_m``, ``i_units`` and ``weights``
    (slice widths)."""
    xi = _num('xi', xi, 0.0, 10.0, lo_open=True)
    idx = [i for i, f in enumerate(state['strip']) if f]
    w = [state['dx_m'][i] for i in idx]
    h = [state['exit_gauge_m'][i] for i in idx]
    if min(h) <= 0.0:
        raise ValueError('i_units needs a positive gauge on every strip slice')
    hb = _wmean(h, w)
    big = state['entry_thickness_m']
    if entry_flatness is None:
        entry_flatness = state.get('entry_strain')
    ef = [0.0] * len(idx) if entry_flatness is None else [
        _num('entry_flatness', v) for v in entry_flatness]
    if len(ef) != len(idx):
        raise ValueError('entry_flatness must give one strain per strip slice')
    eps = [xi * (dv / big - (v - hb) / hb) + f
           for dv, v, f in zip(state['entry_deviation_m'], h, ef)]
    eb = _wmean(eps, w)
    return {'x_m': [state['x_m'][i] for i in idx], 'i_units': [1e5 * (v - eb) for v in eps],
            'weights': w}


def zone_readings(state, zone_edges_m, xi=1.0):
    """Zone means of the I-units: for each zone ``[zone_edges_m[k], zone_edges_m[k+1]]`` (mill
    coordinate, m) the overlap-weighted mean over the strip slices and their mirror images
    (the I-units have their strip mean removed). A zone that does not reach the strip has
    status ``OFF_STRIP`` and no value."""
    edges = [_num('zone_edges_m', v) for v in zone_edges_m]
    if len(edges) < 2 or any(b <= a for a, b in zip(edges, edges[1:])):
        raise ValueError('zone_edges_m must be at least two increasing positions')
    iu = i_units(state, xi)
    half = state['strip_width_m'] / 2.0
    out = []
    for a, b in zip(edges, edges[1:]):
        parts = []
        for xc, v, w in zip(iu['x_m'], iu['i_units'], iu['weights']):
            for lo, hi in ((xc - w / 2.0, xc + w / 2.0), (-xc - w / 2.0, -xc + w / 2.0)):
                ov = min(b, hi, half) - max(a, lo, -half)
                if ov > 0.0:
                    parts.append((ov, v))
        cover = math.fsum(p[0] for p in parts)
        if cover > 0.0:
            out.append({'zone_lo_m': a, 'zone_hi_m': b, 'status': 'ON_STRIP',
                        'covered_width_m': cover,
                        'i_units': math.fsum(o * v for o, v in parts) / cover})
        else:
            out.append({'zone_lo_m': a, 'zone_hi_m': b, 'status': 'OFF_STRIP',
                        'covered_width_m': 0.0, 'i_units': None})
    return out


# ================================================================== full-length model (package 7)
# SPEC23 package 7 [derived in SPEC23; the research's sentence (P3 Part 3 item 5, 1.1 "Bending and
# tilt") made precise]. ``x`` over the whole work barrel ``[-L_w/2, L_w/2]`` from the MILL centre;
# the NEAR side is ``x < 0`` (the end ``z = 0`` of the width model's barrel coordinate, ``x = z -
# L/2``), the FAR side ``x > 0``. The tool does not know which side is the drive side. Each roll
# axis of the upper pair (away from the pass line positive; the lower pair mirrors it, pass-line
# symmetry): ``y(x) = a + theta*x + sum_j c(|x|, |x_j|)*F_j`` over the loads on the SAME side of
# the mill centre as ``x`` (``c`` the cantilever influence above), exact for a free beam whose
# loads balance; the balance is two equations per roll. Work roll: ``+s_j*dx_j``, ``-q_j*dx_j``,
# ``+J_L`` at ``-L_J/2``, ``+J_R`` at ``+L_J/2``. Backup roll: ``+q_j*dx_j``, ``-(R_L + Jb_L)`` at
# ``-L_s/2``, ``-(R_R + Jb_R)`` at ``+L_s/2`` (``R`` the screw load per side, ``Jb = J`` for a
# backup-chock bender reaction, else 0). Unknowns ``q_j``, ``s_j``, ``a_w``, ``theta_w``, ``a_b``,
# ``theta_b``, ``R_L``, ``R_R``. Bearing condition per side: a screw load, or a screw position
# ``y_b(+-L_s/2) - R_side/k_side = S_side``; or, for a base state, the gauge at the strip centre
# (linear between the two slice centres beside it; the even quadratic of the half model needs the
# symmetry plane) with ``R_R = R_L``. The kernel has no mirror term. Everything else (strip law,
# kiss law, stop rule, damping, floors, statuses, model range) as the half model.
FULL_HELD = ('centre_gauge', 'screw_load', 'screw_position')
FULL_BASIS = (
    'Full-length four-high stack (both halves of the barrel, upper roll pair; the lower pair '
    'mirrors it): rigid-body translation and rotation per roll, force and moment balance per '
    'roll, the cantilever influence taken from the mill centre for the loads on the same side '
    '[derived in SPEC23 package 7; P3 Part 3 item 5].',
    'Bearing condition per side: screw load, or screw position y_b - R/k_side = S with k_side = '
    'K_h/2 [D, SPEC23: analyst choice; the half stack\'s housing stiffness split equally]; base '
    'state: gauge at the strip centre (linear between the slice centres beside it) with equal '
    'screw loads.',
    'Strip law, kiss law, approach, contact sets, stop rule and damped steps as the half model; '
    'the kernel has no mirror term.')
FULL_LIMITATIONS = (
    'Pass-line symmetry: the lower roll pair mirrors the upper one (a pair that differs top to '
    'bottom is open point O11).',
    'No roll shifting or crossing; the strip law is linear about the case bite.')


def full_slices(geometry, strip, strip_centre_m=0.0, numerics=None):
    """Slice layout of the whole barrel (mill coordinate): breakpoints at both work-barrel
    ends, both backup-barrel ends, both strip edges (and the edge zones inside them), the strip
    centre and the mill centre; each interval cut as the half model's. Returns ``x_m``,
    ``dx_m``, ``edges_m``, ``strip``, ``contact_possible`` and ``centre_index`` (the slices on
    either side of the strip centre). A strip edge outside the shorter barrel is refused."""
    g, st = geometry.validate(), strip.validate()
    nm = (numerics or StackNumerics()).validate()
    xc = _num('strip_centre_m', strip_centre_m, -10.0, 10.0)
    lw, lb, b = g.work_barrel_length_m, g.backup_barrel_length_m, st.width_m
    half_c, half_w = min(lb, lw) / 2.0, lw / 2.0
    lo, hi = xc - b / 2.0, xc + b / 2.0
    if lo < -half_c - BREAKPOINT_MERGE_M or hi > half_c + BREAKPOINT_MERGE_M:
        raise ValueError(f'strip_centre_m: a strip edge leaves the roll barrel (the strip runs '
                         f'from {lo:.6g} to {hi:.6g} m from the mill centre; the shorter barrel '
                         f'from {-half_c:.6g} to {half_c:.6g} m)')
    if nm.edge_zone_m >= b / 2.0:
        raise ValueError('numerics.edge_zone_m must be below half the strip width')
    points = {-half_w, -half_c, lo, 0.0, xc, hi, half_c, half_w}
    if nm.edge_zone_m > 0:
        points.update((lo + nm.edge_zone_m, hi - nm.edge_zone_m))
    points = sorted(points)
    merged = [points[0]]
    for v in points[1:]:
        if v - merged[-1] > BREAKPOINT_MERGE_M:
            merged.append(v)
    tol = BREAKPOINT_MERGE_M
    edges, strip_flag, possible = [merged[0]], [], []
    for a, c in zip(merged, merged[1:]):
        if a >= lo - tol and c <= hi + tol:
            in_edge = nm.edge_zone_m > 0 and (c <= lo + nm.edge_zone_m + tol
                                              or a >= hi - nm.edge_zone_m - tol)
            target, in_strip = (nm.edge_slice_m if in_edge else nm.body_slice_m), True
        else:
            target, in_strip = nm.overhang_slice_m, False
        n = max(1, math.ceil((c - a) / target - 1e-9))
        for k in range(n):
            edges.append(c if k == n - 1 else a + (c - a) * (k + 1) / n)
            strip_flag.append(in_strip)
            possible.append(a >= -half_c - tol and c <= half_c + tol)
    x = [(e0 + e1) / 2.0 for e0, e1 in zip(edges, edges[1:])]
    dx = [e1 - e0 for e0, e1 in zip(edges, edges[1:])]
    ns = sum(strip_flag)
    if ns < 2 * MIN_STRIP_SLICES:
        raise ValueError(f'numerics: the layout gives {ns} strip slices; at least '
                         f'{2 * MIN_STRIP_SLICES} are needed (use thinner slices)')
    if lw > b and len(x) - ns < MIN_OVERHANG_SLICES:
        raise ValueError(f'numerics: the layout gives {len(x) - ns} slices outside the strip; '
                         f'at least {MIN_OVERHANG_SLICES} are needed (use thinner slices)')
    k = min(range(len(edges)), key=lambda i: abs(edges[i] - xc))
    return {'x_m': x, 'dx_m': dx, 'edges_m': edges, 'strip': strip_flag,
            'contact_possible': possible, 'centre_index': (k - 1, k),
            'strip_centre_m': xc, 'strip_edges_m': (lo, hi)}


class _FullModel:
    """Influence matrices of the full-length stack on one layout."""

    def __init__(self, g, st, nm, xc, rigid_beams):
        lay = full_slices(g, st, xc, nm)
        self.lay = lay
        self.x, self.dx = lay['x_m'], lay['dx_m']
        self.strip, self.possible = lay['strip'], lay['contact_possible']
        self.m = m = len(self.x)
        e, nu = g.youngs_modulus_pa, g.poisson_ratio
        self.e, self.nu, self.dw = e, nu, g.work_roll_diameter_m
        self.d_ref = g.work_roll_diameter_m / math.e
        shear_mod = e / (2.0 * (1.0 + nu))
        eiw = e * math.pi * g.work_roll_diameter_m ** 4 / 64.0
        eib = e * math.pi * g.backup_roll_diameter_m ** 4 / 64.0
        shw = g.shear_factor / (shear_mod * math.pi * g.work_roll_diameter_m ** 2 / 4.0)
        shb = g.shear_factor / (shear_mod * math.pi * g.backup_roll_diameter_m ** 2 / 4.0)
        x, dx = self.x, self.dx
        self.ls2, self.lj2 = g.bearing_centre_distance_m / 2.0, g.bending_centre_distance_m / 2.0
        k_b = 0.0 if rigid_beams else 1.0

        def cw(xi, xj):
            return 0.0 if xi * xj <= 0.0 else k_b * cantilever_influence(abs(xi), abs(xj),
                                                                          eiw, shw)

        def cb(xi, xj):
            return 0.0 if xi * xj <= 0.0 else k_b * cantilever_influence(abs(xi), abs(xj),
                                                                          eib, shb)
        ls2, lj2 = self.ls2, self.lj2
        self.gw = [[cw(xi, xj) * dj for xj, dj in zip(x, dx)] for xi in x]
        self.gb = [[cb(xi, xj) * dj for xj, dj in zip(x, dx)] for xi in x]
        self.aq = [[u + v for u, v in zip(rb, rw)] for rb, rw in zip(self.gb, self.gw)]
        self.cwl = [cw(xi, -lj2) for xi in x]          # work roll per unit J_L
        self.cwr = [cw(xi, lj2) for xi in x]           # per unit J_R
        self.cbl = [cb(xi, -ls2) for xi in x]          # backup roll per unit bearing load, near
        self.cbr = [cb(xi, ls2) for xi in x]
        self.cbb_l = [cb(-ls2, xj) * dj for xj, dj in zip(x, dx)]   # bearing per unit q_j*dx_j
        self.cbb_r = [cb(ls2, xj) * dj for xj, dj in zip(x, dx)]
        self.cb0 = k_b * cantilever_influence(ls2, ls2, eib, shb)
        self.sidx = [i for i in range(m) if self.strip[i]]
        self.oidx = [i for i in range(m) if not self.strip[i]]
        self.sw = [dx[i] for i in self.sidx]
        self.kern = [[0.0] * m for _ in range(m)]
        a = st.bite_half_length_m
        for j in self.sidx:
            self._column(j, a)

    def _column(self, j, a):
        xj, h = self.x[j], self.dx[j] / 2.0
        e, nu, d = self.e, self.nu, self.d_ref
        col = self.kern
        for i, xi in enumerate(self.x):
            col[i][j] = patch_kernel(a, d, xi - xj - h, xi - xj + h, e, nu)

    def kiss_columns(self, s, k_floor):
        for j in self.oidx:
            self._column(j, hertz_half_width_m(max(s[j], k_floor), self.dw, self.e, self.nu))


def _pair(name, value):
    """A per-side pair (near, far) from a number (both sides) or a 2-list."""
    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError(f'{name} must be a number or (near side, far side)')
        return _num(name + '[near]', value[0]), _num(name + '[far]', value[1])
    v = _num(name, value)
    return v, v


def _full_held(held, strip):
    if not isinstance(held, (tuple, list)) or len(held) != 2 or held[0] not in FULL_HELD:
        raise ValueError('held must be (kind, value) with kind one of ' + ', '.join(FULL_HELD))
    kind, val = held
    if kind == 'centre_gauge':
        if val is None:
            val = strip.exit_thickness_m
        return kind, _num('held centre_gauge', val, 0.0, 0.1, lo_open=True)
    if kind == 'screw_load':
        if isinstance(val, (tuple, list)):
            pl, pr = _pair('held screw_load', val)
        else:
            pl = pr = _num('held screw_load', val, 0.0, None, lo_open=True,
                           words=' (the screws only push)') / 2.0
        for side, v in (('near', pl), ('far', pr)):
            if not v > 0.0:
                raise ValueError(f'held screw_load[{side}] must be > 0 (the screws only push)')
        return kind, (pl, pr)
    if not isinstance(val, (tuple, list)) or len(val) != 2:
        raise ValueError('held screw_position must be ((S_near, S_far), side_stiffness_n_m)')
    return kind, (_pair('held screw_position_m', val[0]),
                  _num('held side_stiffness_n_m', val[1], 0.0, None, lo_open=True,
                       words=' (it divides the screw load)'))


def solve_full_stack(geometry, strip, *, strip_centre_m=0.0, feedback_stiffness_per_width_pa=0.0,
                     bending_n_per_chock=0.0, work_roll_camber=None, backup_roll_camber=None,
                     held=('centre_gauge', None), kiss=True, entry_deviation_m=None, start=None,
                     numerics=None, rigid_beams=False, entry_strain=None,
                     entry_strain_stiffness_per_width_pa=0.0):
    """Solve the full-length stack for one state (SPEC23 package 7). As ``solve_stack`` with:
    ``strip_centre_m`` (mill coordinate, m; a strip edge outside the shorter barrel is refused
    by name); ``bending_n_per_chock`` a number (both chocks) or ``(near, far)``; cambers,
    entry deviation and entry strain as callables of the MILL coordinate ``x`` (no symmetry
    assumed) or ``{'x_m': [...], ...}`` over it; ``held``: ``('centre_gauge', h)`` (gauge at the
    strip centre and equal screw loads), ``('screw_load', P)`` (total, split equally) or
    ``('screw_load', (R_near, R_far))``, ``('screw_position', ((S_near, S_far), k_side))``
    (``k_side`` N/m per side). ``start``: an earlier result on the same layout."""
    g, st = geometry.validate(), strip.validate()
    nm = (numerics or StackNumerics()).validate()
    k_fb = _num('feedback_stiffness_per_width_pa', feedback_stiffness_per_width_pa, 0.0, 1e16)
    jl, jr = _pair('bending_n_per_chock', bending_n_per_chock)
    kind, hval = _full_held(held, st)
    k_e = _num('entry_strain_stiffness_per_width_pa', entry_strain_stiffness_per_width_pa,
               0.0, 1e16)
    kiss = bool(kiss)
    mod = _FullModel(g, st, nm, strip_centre_m, bool(rigid_beams))
    m, x, dx = mod.m, mod.x, mod.dx
    wc = _profile('work_roll_camber', work_roll_camber, 'radius_deviation_m')
    bc = _profile('backup_roll_camber', backup_roll_camber, 'radius_deviation_m')
    ed = _profile('entry_deviation_m', entry_deviation_m, 'entry_deviation_m')
    cwr = _sample('work_roll_camber', wc, x) if wc else [0.0] * m
    cbr = _sample('backup_roll_camber', bc, x) if bc else [0.0] * m
    dent = _deviation_from_mean('entry_deviation_m', ed, mod)
    es = _profile('entry_strain', entry_strain, 'entry_strain')
    ein = _deviation_from_mean('entry_strain', es, mod)
    fin = [k_e * v for v in ein]
    p_ref, q_s = st.force_per_width_n_m, st.stiffness_per_width_pa
    q_in, h_ref, big_h = st.entry_stiffness_per_width_pa, st.exit_thickness_m, st.entry_thickness_m
    k_floor = nm.kiss_floor_fraction * p_ref
    q_floor = nm.approach_floor_fraction * p_ref
    bur = g.bending_reaction == 'backup_chock'
    jbl, jbr = (jl, jr) if bur else (0.0, 0.0)
    dw, db = g.work_roll_diameter_m, g.backup_roll_diameter_m
    e, nu = g.youngs_modulus_pa, g.poisson_ratio
    # known parts of the work-roll axis (bending) and of the WR-BUR rows
    yj = [mod.cwl[i] * jl + mod.cwr[i] * jr for i in range(m)]
    bj = [mod.cbl[i] * jbl + mod.cbr[i] * jbr for i in range(m)]
    ctx = dict(mod=mod, jl=jl, jr=jr, jbl=jbl, jbr=jbr, yj=yj, bj=bj, cwr=cwr, cbr=cbr,
               dent=dent, fin=fin, p_ref=p_ref, q_s=q_s, q_in=q_in, h_ref=h_ref, big_h=big_h,
               k_fb=k_fb, k_floor=k_floor, kind=kind, hval=hval, dw=dw, db=db, e=e, nu=nu,
               width=st.width_m)
    n = 2 * m + 6
    iaw, itw, iab, itb, irl, irr = range(2 * m, 2 * m + 6)
    if start is None:
        lc = math.fsum(dx[i] for i in range(m) if mod.possible[i])
        load = p_ref * st.width_m
        q = [load / lc if mod.possible[i] else 0.0 for i in range(m)]
        s = [p_ref if mod.strip[i] else 0.0 for i in range(m)]
        wb = list(mod.possible)
        ks = [False] * m
        rig = [0.0, 0.0, 0.0, 0.0, load / 2.0, load / 2.0]
    else:
        q, s, wb, ks, rig = _full_start(start, mod, kiss)
    il, ir = mod.lay['centre_index']
    xc = mod.lay['strip_centre_m']
    wl = (x[ir] - xc) / (x[ir] - x[il])
    wr = 1.0 - wl
    swsum = math.fsum(mod.sw)
    hbar_lag = h_ref if start is None else start['mean_gauge_m']
    memory = _SetMemory()
    status = 'NOT_CONVERGED_ITERATION_LIMIT'
    relax = 1.0
    it = 0
    res_val, h_true = None, None
    for it in range(1, nm.max_iterations + 1):
        mod.kiss_columns(s, k_floor)
        kern, gw = mod.kern, mod.gw
        hrow, hc = [], []
        for i in range(m):
            gi, ki = gw[i], kern[i]
            row = [-2.0 * v for v in gi]
            row += [2.0 * (u + w) for u, w in zip(gi, ki)]
            row += [2.0, 2.0 * x[i], 0.0, 0.0, 0.0, 0.0]
            hrow.append(row)
            hc.append(2.0 * (yj[i] - cwr[i]))
        hmean = [math.fsum(hrow[i][k] * dx[i] for i in mod.sidx) / swsum for k in range(n)]
        hcmean = math.fsum(hc[i] * dx[i] for i in mod.sidx) / swsum
        active = ([wb[i] for i in range(m)]
                  + [mod.strip[i] or (kiss and ks[i]) for i in range(m)] + [True] * 6)
        rows, rhs = [], []
        for i in range(m):                                   # (A) WR-BUR in contact
            if not wb[i]:
                continue
            ql = max(q[i], q_floor)
            dl, dd = wr_bur_approach(ql, dw, db, e, nu)
            row = list(mod.aq[i]) + [-v for v in gw[i]] + [-1.0, -x[i], 1.0, x[i],
                                                           -mod.cbl[i], -mod.cbr[i]]
            row[i] += dd
            rows.append(row)
            rhs.append(yj[i] + bj[i] + cbr[i] + cwr[i] - (dl - dd * ql))
        coef_in = q_in + k_fb * hbar_lag / big_h
        for i in range(m):                                   # (B) gap side
            if mod.strip[i]:
                row = [(q_s + k_fb) * u - k_fb * w for u, w in zip(hrow[i], hmean)]
                row[m + i] += 1.0
                rows.append(row)
                rhs.append(p_ref + q_s * h_ref - (q_s + k_fb) * hc[i] + k_fb * hcmean
                           + coef_in * dent[i] + fin[i])
            elif kiss and ks[i]:
                rows.append(list(hrow[i]))
                rhs.append(-hc[i])
        z6 = [0.0] * 6
        rows.append([-v for v in dx] + list(dx) + z6)                         # WR force
        rhs.append(-(jl + jr))
        rows.append([-v * u for v, u in zip(dx, x)] + [v * u for v, u in zip(dx, x)] + z6)
        rhs.append(-(jr - jl) * mod.lj2)                                      # WR moment
        rows.append(list(dx) + [0.0] * m + [0.0, 0.0, 0.0, 0.0, -1.0, -1.0])  # BUR force
        rhs.append(jbl + jbr)
        rows.append([v * u for v, u in zip(dx, x)] + [0.0] * m
                    + [0.0, 0.0, 0.0, 0.0, mod.ls2, -mod.ls2])                # BUR moment
        rhs.append((jbr - jbl) * mod.ls2)
        if kind == 'centre_gauge':
            rows.append([wl * u + wr * v for u, v in zip(hrow[il], hrow[ir])])
            rhs.append(hval - (wl * hc[il] + wr * hc[ir]))
            rows.append([0.0] * (2 * m) + [0.0, 0.0, 0.0, 0.0, -1.0, 1.0])
            rhs.append(0.0)
        elif kind == 'screw_load':
            rows.append([0.0] * (2 * m) + [0.0, 0.0, 0.0, 0.0, 1.0, 0.0])
            rhs.append(hval[0])
            rows.append([0.0] * (2 * m) + [0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
            rhs.append(hval[1])
        else:
            (s_l, s_r), k_side = hval
            for sign, cbb, side, s_pos, jb in ((-1.0, mod.cbb_l, 0, s_l, jbl),
                                               (1.0, mod.cbb_r, 1, s_r, jbr)):
                row = list(cbb) + [0.0] * m + [0.0, 0.0, 1.0, sign * mod.ls2, 0.0, 0.0]
                row[irl + side] = -mod.cb0 - 1.0 / k_side
                rows.append(row)
                rhs.append(s_pos + mod.cb0 * jb)
        cols = [k for k in range(n) if active[k]]
        red = _solve_dense([[r[k] for k in cols] for r in rows], rhs)
        if red is None or not all(math.isfinite(v) for v in red):
            status = 'SINGULAR_SYSTEM'
            break
        u = [0.0] * n
        for k, v in zip(cols, red):
            u[k] = v
        qn, sn = u[:m], u[m:2 * m]
        hn = [math.fsum(a * b for a, b in zip(hrow[i], u)) + hc[i] for i in range(m)]
        scale = max(abs(v) for v in qn + sn) or 1.0
        tie_f, tie_h = ACTIVE_SET_TIE_FRACTION * scale, ACTIVE_SET_TIE_FRACTION * h_ref
        changed = False
        for i in range(m):
            if wb[i]:
                if qn[i] < -tie_f:
                    wb[i], changed = False, True
            elif mod.possible[i]:
                if _full_wb_gap(ctx, i, qn, sn, u[2 * m:]) < -tie_h:
                    wb[i], changed = True, True
            if kiss and not mod.strip[i]:
                if ks[i]:
                    if sn[i] < -tie_f:
                        ks[i], changed = False, True
                elif hn[i] < -tie_h:
                    ks[i], changed = True, True
        err = max(abs(a - b) for a, b in zip(qn + sn, q + s)) / scale
        rig_new = u[2 * m:]
        if relax < 1.0:
            qn = [(1.0 - relax) * a + relax * b if active[i] else 0.0
                  for i, (a, b) in enumerate(zip(q, qn))]
            sn = [(1.0 - relax) * a + relax * b if active[m + i] else 0.0
                  for i, (a, b) in enumerate(zip(s, sn))]
            rig_new = [(1.0 - relax) * a + relax * b for a, b in zip(rig, rig_new)]
        q, s, rig = qn, sn, list(rig_new)
        hbar_lag = _wmean([hn[i] for i in mod.sidx], mod.sw)
        step = memory.update((tuple(wb), tuple(ks)), changed)
        if step == 'switch':
            relax = nm.damped_relaxation
            continue
        if step == 'cycling':
            status = 'ACTIVE_SET_CYCLING'
            break
        if not changed and err < nm.load_tolerance:
            res_val, h_true = _full_residual(ctx, q, s, wb, ks, rig, kiss)
            if res_val <= nm.residual_tolerance:
                status = 'CONVERGED_WITH_DAMPED_STEPS' if memory.damped else 'CONVERGED'
                break
            res_val = None
    if res_val is None:
        res_val, h_true = _full_residual(ctx, q, s, wb, ks, rig, kiss)
    return _full_result(ctx, g, st, nm, status, it, res_val, h_true, q, s, wb, ks, rig, kiss,
                        rigid=bool(rigid_beams), entry_strain=ein, k_e=k_e)


def _full_wb_gap(c, i, q, s, rig):
    """Geometric gap of WR-BUR slice ``i`` (row (A) without the approach), m."""
    mod = c['mod']
    aw, tw, ab, tb, rl, rr = rig
    return (ab + tb * mod.x[i] - aw - tw * mod.x[i]
            + math.fsum(a * b for a, b in zip(mod.aq[i], q))
            - math.fsum(a * b for a, b in zip(mod.gw[i], s))
            - mod.cbl[i] * (rl + c['jbl']) - mod.cbr[i] * (rr + c['jbr'])
            - c['yj'][i] - c['cbr'][i] - c['cwr'][i])


def _full_start(start, mod, kiss):
    if not isinstance(start, dict) or 'x_m' not in start or 'rigid_body' not in start:
        raise ValueError('start must be an earlier result of solve_full_stack')
    if len(start['x_m']) != mod.m or any(abs(a - b) > 1e-12
                                         for a, b in zip(start['x_m'], mod.x)):
        raise ValueError('start must come from the same slice layout')
    m = mod.m
    q = [float(v) for v in start['backup_line_load_n_m']]
    s = [0.0] * m
    it_s = iter(start['strip_line_load_n_m'])
    it_k = iter(start['kiss_line_load_n_m'])
    for i in range(m):
        s[i] = float(next(it_s)) if mod.strip[i] else float(next(it_k))
    wb = [bool(v) and mod.possible[i] for i, v in enumerate(start['contact']['wr_bur'])]
    ks = [bool(v) and kiss and not mod.strip[i]
          for i, v in enumerate(start['contact']['kiss'])]
    rb = start['rigid_body']
    rig = [float(rb[k]) for k in ('work_axis_at_mill_centre_m', 'work_roll_rotation_rad',
                                  'backup_axis_at_mill_centre_m', 'backup_roll_rotation_rad')]
    rig += [float(start['screw_load_near_side_n']), float(start['screw_load_far_side_n'])]
    return q, s, wb, ks, rig


def _full_gauge(c, q, s, rig):
    mod = c['mod']
    aw, tw = rig[0], rig[1]
    mod.kiss_columns(s, c['k_floor'])
    return [2.0 * (aw + tw * mod.x[i]
                   + math.fsum(gv * (sv - qv) + kv * sv
                               for gv, kv, sv, qv in zip(mod.gw[i], mod.kern[i], s, q))
                   + c['yj'][i] - c['cwr'][i]) for i in range(mod.m)]


def _bearing_axes(c, q, rig):
    """Backup bearing axis positions (near, far), m."""
    mod = c['mod']
    ab, tb, rl, rr = rig[2], rig[3], rig[4], rig[5]
    near = (ab - tb * mod.ls2 + math.fsum(a * b for a, b in zip(mod.cbb_l, q))
            - mod.cb0 * (rl + c['jbl']))
    far = (ab + tb * mod.ls2 + math.fsum(a * b for a, b in zip(mod.cbb_r, q))
           - mod.cb0 * (rr + c['jbr']))
    return near, far


def _full_residual(c, q, s, wb, ks, rig, kiss):
    mod = c['mod']
    m, x, dx = mod.m, mod.x, mod.dx
    h_ref, p_ref = c['h_ref'], c['p_ref']
    res = 0.0
    for i in range(m):
        if wb[i]:
            dl = wr_bur_approach(q[i], c['dw'], c['db'], c['e'], c['nu'])[0]
            res = max(res, abs(_full_wb_gap(c, i, q, s, rig) + dl) / h_ref)
    h = _full_gauge(c, q, s, rig)
    for i in mod.oidx:
        if kiss and ks[i]:
            res = max(res, abs(h[i]) / h_ref)
    hbar = _wmean([h[i] for i in mod.sidx], mod.sw)
    coef = c['q_in'] + c['k_fb'] * hbar / c['big_h']
    for i in mod.sidx:
        p = (p_ref - c['q_s'] * (h[i] - h_ref) - c['k_fb'] * (h[i] - hbar)
             + coef * c['dent'][i] + c['fin'][i])
        res = max(res, abs(p - s[i]) / p_ref)
    load = p_ref * c['width']
    rl, rr = rig[4], rig[5]
    jl, jr, jbl, jbr = c['jl'], c['jr'], c['jbl'], c['jbr']
    wf = math.fsum([(sv - qv) * d for sv, qv, d in zip(s, q, dx)] + [jl, jr])
    wm = math.fsum([(sv - qv) * d * xv for sv, qv, d, xv in zip(s, q, dx, x)]
                   + [(jr - jl) * mod.lj2])
    bf = math.fsum([qv * d for qv, d in zip(q, dx)] + [-rl, -rr, -jbl, -jbr])
    bm = math.fsum([qv * d * xv for qv, d, xv in zip(q, dx, x)]
                   + [(rl + jbl) * mod.ls2, -(rr + jbr) * mod.ls2])
    arm = max(mod.ls2, mod.lj2)
    res = max(res, abs(wf) / load, abs(bf) / load, abs(wm) / (load * arm),
              abs(bm) / (load * arm))
    kind, val = c['kind'], c['hval']
    if kind == 'centre_gauge':
        il, ir = mod.lay['centre_index']
        xc = mod.lay['strip_centre_m']
        wl = (x[ir] - xc) / (x[ir] - x[il])
        res = max(res, abs(wl * h[il] + (1.0 - wl) * h[ir] - val) / h_ref,
                  abs(rr - rl) / load)
    elif kind == 'screw_load':
        res = max(res, abs(rl - val[0]) / load, abs(rr - val[1]) / load)
    else:
        (s_l, s_r), k_side = val
        near, far = _bearing_axes(c, q, rig)
        res = max(res, abs(near - rl / k_side - s_l) / h_ref, abs(far - rr / k_side - s_r) / h_ref)
    return res, h


def full_gauge_at(state, x_m):
    """Gauge (m, both rolls) at the mill coordinate ``x_m`` of a full-length state: linear
    interpolation between slice centres, the first (last) centre's gauge beyond it."""
    xv = _num('x_m', x_m)
    lo = state['x_m'][0] - state['dx_m'][0] / 2.0
    hi = state['x_m'][-1] + state['dx_m'][-1] / 2.0
    if xv < lo - 1e-12 or xv > hi + 1e-12:
        raise ValueError('x_m must lie on the work-roll barrel')
    return _interp(state['x_m'], state['exit_gauge_m'], xv)


def _full_result(c, g, st, nm, status, it, res, h, q, s, wb, ks, rig, kiss, *, rigid,
                 entry_strain, k_e):
    mod = c['mod']
    m, x, dx = mod.m, mod.x, mod.dx
    sidx, oidx = mod.sidx, mod.oidx
    lo, hi = mod.lay['strip_edges_m']
    xc = mod.lay['strip_centre_m']
    il, ir = mod.lay['centre_index']
    wl = (x[ir] - xc) / (x[ir] - x[il])
    h_c = wl * h[il] + (1.0 - wl) * h[ir]
    hbar = _wmean([h[i] for i in sidx], mod.sw)
    fs = math.fsum(s[i] * dx[i] for i in sidx)
    kiss_on = [bool(kiss and ks[i]) and not mod.strip[i] for i in range(m)]
    near = [i for i in oidx if x[i] < xc]
    far = [i for i in oidx if x[i] > xc]
    fk_n = math.fsum(s[i] * dx[i] for i in near)
    fk_f = math.fsum(s[i] * dx[i] for i in far)
    kl_n = math.fsum(dx[i] for i in near if kiss_on[i] and s[i] > 0.0)
    kl_f = math.fsum(dx[i] for i in far if kiss_on[i] and s[i] > 0.0)
    rl, rr = rig[4], rig[5]
    b_near, b_far = _bearing_axes(c, q, rig)
    h_ref = st.exit_thickness_m
    strip_h = [h[i] for i in sidx]
    if min(strip_h) <= 0.0:
        rng = 'NEGATIVE_GAUGE'
    elif max(abs(v - h_ref) for v in strip_h) > LINEAR_LAW_RANGE_FRACTION * h_ref:
        rng = 'OUTSIDE_LINEAR_STRIP_LAW_RANGE'
    else:
        rng = 'INSIDE'
    flags = []
    if status not in CONVERGED_STATUSES:
        flags.append('STACK_NOT_CONVERGED')
    if status == 'CONVERGED_WITH_DAMPED_STEPS':
        flags.append('STACK_CONVERGED_WITH_DAMPED_STEPS')
    if rng != 'INSIDE':
        flags.append('STACK_OUTSIDE_LINEAR_STRIP_LAW')
    if kl_n + kl_f > 0.0:
        flags.append('ROLL_KISS_ACTIVE')
    kind, val = c['kind'], c['hval']
    if kind == 'screw_position':
        held_out = {'kind': kind, 'screw_position_near_m': val[0][0],
                    'screw_position_far_m': val[0][1], 'side_stiffness_n_m': val[1]}
    elif kind == 'screw_load':
        held_out = {'kind': kind, 'screw_load_near_side_n': val[0],
                    'screw_load_far_side_n': val[1]}
    else:
        held_out = {'kind': kind, 'value': val}
    num = asdict(nm)
    num.update({'kiss_floor_n_m': c['k_floor'], 'approach_floor_n_m': nm.approach_floor_fraction
                * st.force_per_width_n_m, 'active_set_tie_fraction': ACTIVE_SET_TIE_FRACTION,
                'pivot_tolerance': PIVOT_TOLERANCE, 'slices': m, 'strip_slices': len(sidx),
                'rigid_beams': rigid, 'kiss_model': bool(kiss)})
    edge_n, edge_f = h[sidx[0]], h[sidx[-1]]
    return {
        'status': status, 'model_status': STATUS, 'model': 'full_length',
        'range_status': rng, 'iterations': it, 'residual': res,
        'x_m': list(x), 'dx_m': list(dx), 'strip': list(mod.strip),
        'strip_centre_m': xc, 'strip_edges_m': [lo, hi],
        'exit_gauge_m': list(h), 'strip_line_load_n_m': [s[i] for i in sidx],
        'kiss_line_load_n_m': [s[i] for i in oidx], 'backup_line_load_n_m': list(q),
        'contact': {'wr_bur': list(wb), 'kiss': kiss_on},
        'rigid_body': {'work_axis_at_mill_centre_m': rig[0], 'work_roll_rotation_rad': rig[1],
                       'backup_axis_at_mill_centre_m': rig[2],
                       'backup_roll_rotation_rad': rig[3]},
        'theta_w_rad': rig[1],
        'centre_gauge_m': h_c, 'mean_gauge_m': hbar, 'strip_force_n': fs,
        'kiss_force_n': fk_n + fk_f, 'kiss_force_near_side_n': fk_n,
        'kiss_force_far_side_n': fk_f, 'kiss_length_near_side_m': kl_n,
        'kiss_length_far_side_m': kl_f,
        'screw_load_n': rl + rr, 'screw_load_near_side_n': rl, 'screw_load_far_side_n': rr,
        'bearing_axis_near_m': b_near, 'bearing_axis_far_m': b_far,
        'exit_wedge_m': edge_f - edge_n, 'held': held_out,
        'bending_n_per_chock': [c['jl'], c['jr']], 'bending_reaction': g.bending_reaction,
        'feedback_stiffness_per_width_pa': c['k_fb'], 'strip_width_m': st.width_m,
        'reference_exit_thickness_m': h_ref, 'entry_thickness_m': st.entry_thickness_m,
        'entry_deviation_m': [c['dent'][i] for i in sidx],
        'entry_strain': [entry_strain[i] for i in sidx],
        'entry_strain_stiffness_per_width_pa': k_e, 'numerics': num,
        'frame': ('mill coordinate x from the mill centre; near side x < 0 (barrel end z = 0), '
                  'far side x > 0; upper roll pair, away from the pass line positive; screw '
                  'loads per side (backup chock), sum = screw load'),
        'basis': list(BASIS) + list(FULL_BASIS), 'flags': flags,
        'limitations': [v for v in LIMITATIONS if not v.startswith('Symmetric mill')]
        + list(FULL_LIMITATIONS)}


def full_screw_positions(state, side_stiffness_n_m):
    """``(S_near, S_far)`` (m) that hold this full-length state: bearing axis minus the side's
    screw load over ``side_stiffness_n_m`` (N/m per side, ``K_h/2`` in the engine)."""
    k = _num('side_stiffness_n_m', side_stiffness_n_m, 0.0, None, lo_open=True,
             words=' (it divides the screw load)')
    return (state['bearing_axis_near_m'] - state['screw_load_near_side_n'] / k,
            state['bearing_axis_far_m'] - state['screw_load_far_side_n'] / k)


def full_i_units(state, xi=1.0):
    """Exit flatness of the strip slices of a full-length state (as ``i_units``, no mirror)."""
    return i_units(state, xi)


def full_zone_readings(state, zone_edges_m, xi=1.0):
    """Zone means of the I-units of a full-length state: overlap-weighted over the strip slices
    (no mirror image); a zone that does not reach the strip is ``OFF_STRIP``."""
    edges = [_num('zone_edges_m', v) for v in zone_edges_m]
    if len(edges) < 2 or any(b <= a for a, b in zip(edges, edges[1:])):
        raise ValueError('zone_edges_m must be at least two increasing positions')
    iu = i_units(state, xi)
    lo, hi = state['strip_edges_m']
    out = []
    for a, b in zip(edges, edges[1:]):
        parts = []
        for xc, v, w in zip(iu['x_m'], iu['i_units'], iu['weights']):
            ov = min(b, xc + w / 2.0, hi) - max(a, xc - w / 2.0, lo)
            if ov > 0.0:
                parts.append((ov, v))
        cover = math.fsum(p[0] for p in parts)
        if cover > 0.0:
            out.append({'zone_lo_m': a, 'zone_hi_m': b, 'status': 'ON_STRIP',
                        'covered_width_m': cover,
                        'i_units': math.fsum(o * v for o, v in parts) / cover})
        else:
            out.append({'zone_lo_m': a, 'zone_hi_m': b, 'status': 'OFF_STRIP',
                        'covered_width_m': 0.0, 'i_units': None})
    return out
