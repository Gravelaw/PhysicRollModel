"""Along the coil, part 5 (SPEC25 package 7): the tail estimate.

At the tail the entry coil runs out and the entry tension falls. Per pass of
``setup_check.along_coil.passes`` the roll gap is solved again at entry tensions of
``TAIL_FRACTIONS`` of the pass's own entry tension, the exit tension held at its run value, at
the tail speed of the coil timeline (the run speed when the timeline is not computed; the basis
says which), once per friction end of the speed states (``coil_states.pass_ends``: friction held,
the tool's unfitted placeholder law, the load-sharing law and the law you entered when entered).
Each state is formed by the speed states' own helper (``coil_states.PassStates.solve`` with the
entry tension set after the end's friction at that speed is formed), so one place decides what a
state and an end are; each is quasi-static, the roll gap as if it ran steady at that tension: how
fast the tension falls is not modelled, and the strip's end leaving the entry coil (pinching,
fold-over) is not computed (out of scope, SPEC25 "Scope").

Per state, two readings kept apart (SPEC25 A6 (b)):

- ``held_gauge``: the roll force with the exit gauge held at the run gauge of the pass,
  and the screw move that holds it, ``-(F - F_run)/M``;
- ``held_screw``: the screw at its run position, per gauge response (``gap_open``,
  ``rolls_touch``) the exit gauge from ``(M + K)(h - h_run) = F(h) - F_run`` (the speed states'
  ``solve_gauge``) and the roll force at that response's own solution.

Beside them, per fraction: the linear estimate ``e_se (fraction - 1)`` of the set-up check's
gauge budget (its relative gauge elasticity to the entry tension, each gauge response, C6),
which is the run state's (friction held) and is compared with the re-solved gauge with friction
held; and the trough threshold of the entry span (``strip_shape.trough_critical_lateral_stress_
pa`` at the entry gauge, entry span and tension, the width section's inputs) as a share of its
run value, which is the square root of the fraction by the formula; at no tension the span has
no threshold (``TROUGH_MARGIN_GONE_NO_TENSION``). With a lateral compression of the entry span
in the pass's own state (entered, or computed from the roller alignment) the fraction at which
troughs are expected is given as an interval of the grid.

Against the product's thickness tolerance (the final checked pass only; the class
compared, as the reel budget reads it): per friction end and gauge response the interval of the
grid in which the tail gauge leaves the tolerance ("between 25 % and 50 % of the entry
tension"; no root is searched, L3), and a status over the states at no entry tension that
carries its condition ("at the tail only, over {L} of strip, at a held screw position, no gauge
control credited"). It is not added to the thickness budget and changes no row of the table.

Errors (L6): each pass is formed in its own guard; a state the roll gap refuses reads refused
with its reason and is never filled from another end, fraction or model (L15)."""
import json

from . import band_process as bproc
from . import coil_course as cc
from . import setup_check as sc

TAIL_FRACTIONS = (1.0, 0.5, 0.25, 0.1, 0.02, 0.0)   # [D, SPEC25: analyst choice] (package 7)
ESTIMATES = ('gap_open', 'rolls_touch')
PASS_STATUSES = ('COMPUTED', 'NOT_COMPUTED_NO_STATE', 'NOT_COMPUTED_NO_ENTRY_TENSION',
                 'NOT_A_CHECKED_PASS', 'FAILED')
STATE_STATUSES = ('COMPUTED', 'BITE_REFUSED', 'OUTSIDE_LAW_RANGE')
TROUGH_STATUSES = ('THRESHOLD_COMPUTED', 'TROUGH_MARGIN_GONE_NO_TENSION', 'NOT_ASSESSABLE')
LATERAL_STATUSES = ('TROUGHS_EXPECTED_AT_THE_RUN_TENSION', 'TROUGHS_EXPECTED_BETWEEN',
                    'TROUGHS_EXPECTED_AT_NO_TENSION_ONLY', 'NO_LATERAL_COMPRESSION',
                    'LATERAL_STRESS_NOT_KNOWN', 'NOT_ASSESSABLE')
LEAVE_STATUSES = ('LEAVES_BETWEEN', 'OUTSIDE_AT_THE_RUN_TENSION',
                  'OUTSIDE_FROM_THE_HIGHEST_TENSION_COMPUTED', 'WITHIN_DOWN_TO_NO_TENSION',
                  'WITHIN_AT_EVERY_TENSION_COMPUTED', 'NOT_FORMED_EVERY_STATE_REFUSED')
COMPARE_STATUSES = ('WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE',
                    'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE',
                    'NOT_COMPARED_NOT_THE_FINAL_PASS', 'NOT_COMPARED_NO_TOLERANCE',
                    'NOT_COMPARED_NO_STATE')
LINEAR_STATUSES = ('COMPUTED', 'NOT_COMPUTED_NO_ELASTICITIES')

STEADY_SENTENCE = ('This is the roll gap solved as if steady at each tension; how fast the '
                   'tension falls is not modelled.')
SWEEP_SENTENCE = ('It is a sweep of the entry tension only: what the strip does when its end '
                  'leaves the entry coil (tail pinching and fold-over) is not computed.')
NO_TENSION_TROUGH = ('no tension: the entry span has no trough threshold; any lateral '
                     'compression creases it')
REELS_POINTER = ('The trough threshold is about the strip in the entry span; the lowest tension '
                 'a reel holds during a ramp and the reel-tension range you entered (the reels '
                 'part) are about the reel drive, and neither is used here.')
COMPARE_WORDS = {'WITHIN_LIMIT': 'within the tolerance', 'OUTSIDE_LIMIT': 'outside the tolerance',
                 'WITHIN_FOR_EVERY_ESTIMATE': 'within the tolerance for every estimate',
                 'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside the tolerance for every estimate',
                 'DEPENDS_ON_THE_ESTIMATE': ('within the tolerance for some estimates and outside '
                                             'for others')}

BASIS = (
    'Tail estimate [SPEC25 package 7]: the entry tension at 1, 0.5, 0.25, 0.1, 0.02 and 0 of '
    'the pass\'s entry tension [D, SPEC25: analyst choice], the exit tension, gauges and flow '
    'stress at their run values, the pass\'s own roll-gap model; each state solved as if steady '
    'at that tension (how fast the tension falls is not modelled).',
    'Friction at the tail: one set of states per friction end of the speed states, the end\'s '
    'friction at the tail speed formed by the speed states\' own helper with the run tensions '
    '(the entry tension does not enter the friction of an end; it enters the roll gap); one '
    'nominal roll-gap solve per state and search step, no derived sensitivities.',
    'Two readings of each state, kept apart: the gauge held at the run gauge of the pass, the '
    'roll force and the screw move that holds it, -(F - F_run)/M; and the screw held '
    'at its run position, (M + K)(h - h_run) = F(h) - F_run for the gap open and for the work '
    'rolls touching outside the strip (the speed states\' gauge equation and search, with the '
    'state\'s entry tension in F), each with the roll force at its own solution.',
    'Linear estimate: e_se (fraction - 1), with e_se the relative gauge elasticity to the entry '
    'tension of the set-up check\'s gauge budget for each gauge response, at the run state '
    '(friction as the set-up used it); compared with the re-solved gauge with friction held.',
    'Trough threshold of the entry span: -(pi h / a) sqrt(E sigma / (3 (1 - nu^2))) [Good 2009] '
    'at the entry gauge h, the entry span a and the entry tension sigma (the width section\'s '
    'inputs); as a share of its run value it is the square root of the fraction; at no tension '
    'it is zero. Troughs are expected where the lateral compression of the entry span reaches '
    'the threshold (the width section\'s rule), reported between two fractions of the grid.',
    'Against the product\'s thickness tolerance (the final checked pass, the class the '
    'thickness row compares with): the exit gauge change at the held screw position of each end and gauge response '
    'at each fraction; the interval of the grid in which it first leaves the tolerance; no root '
    'is searched. At the tail only, over the tail\'s exit strip, no gauge control credited; not '
    'added to the thickness budget.',
)
LIMITATIONS = (
    'The tail estimate is a sweep of the entry tension with the roll gap as if steady at each '
    'tension: no time, no inertia, no control acting; the strip\'s end leaving the entry coil '
    '(tail pinching, fold-over) is not modelled.',
    'Friction at the tail speed is not known for this mill: each end is one of the tool\'s '
    'assumptions (or your own statement), and a mill can lie outside all of them.',
)


# ============================================================================== words
def pct(f):
    return f'{sc._g(100.0 * f)} %'


def share_words(f):
    """A fraction of the entry tension in plain words."""
    if f == 1.0:
        return 'the run entry tension'
    if f == 0.0:
        return 'no entry tension'
    return f'{pct(f)} of the entry tension'


def change_words(c):
    if c is None:
        return 'not computed'
    if abs(c) < GAUGE_SAME:
        return 'the same as in the run'
    return f'{sc.q(abs(c), "fraction")} {"thicker" if c > 0 else "thinner"}'


# a change below this share of the gauge prints "the same as in the run" (as the speed states)
GAUGE_SAME = 1e-6


def interval_words(lo, hi):
    """An interval of the grid of fractions, lower first."""
    return f'between {pct(lo)} and {pct(hi)} of the entry tension'


# ============================================================================== arithmetic
def trough_rows(thickness_m, span_m, tension_pa, youngs_modulus_pa, poisson_ratio,
                fractions=TAIL_FRACTIONS):
    """The trough threshold of the entry span at each fraction of the entry tension and its
    share of the run value (``strip_shape.trough_critical_lateral_stress_pa``, the width
    section's formula and inputs); at no tension ``TROUGH_MARGIN_GONE_NO_TENSION``."""
    from . import strip_shape as ss
    try:
        run = ss.trough_critical_lateral_stress_pa(thickness_m, span_m, tension_pa,
                                                   youngs_modulus_pa, poisson_ratio)
    except ValueError as exc:
        return {'status': 'NOT_ASSESSABLE', 'reason': str(exc), 'rows': []}
    rows = []
    for f in fractions:
        t = tension_pa if f == 1.0 else f * tension_pa
        if not t > 0:
            rows.append({'entry_tension_fraction': f, 'status': 'TROUGH_MARGIN_GONE_NO_TENSION',
                         'trough_critical_lateral_stress_pa': 0.0, 'share_of_run_value': 0.0,
                         'words': NO_TENSION_TROUGH})
            continue
        thr = ss.trough_critical_lateral_stress_pa(thickness_m, span_m, t, youngs_modulus_pa,
                                                   poisson_ratio)
        rows.append({'entry_tension_fraction': f, 'status': 'THRESHOLD_COMPUTED',
                     'trough_critical_lateral_stress_pa': thr, 'share_of_run_value': thr / run})
    return {'status': 'COMPUTED', 'run_value_pa': run, 'rows': rows}


def troughs_expected(rows, lateral_pa):
    """Where along the grid troughs are expected in the entry span: the width section's rule,
    a lateral compression at or above the threshold's size; an interval of the grid, never a
    root (L3)."""
    if lateral_pa is None:
        return {'status': 'LATERAL_STRESS_NOT_KNOWN'}
    if not lateral_pa > 0:
        return {'status': 'NO_LATERAL_COMPRESSION'}
    prev = None
    for r in rows:
        if lateral_pa >= abs(r['trough_critical_lateral_stress_pa']):
            if prev is None:
                return {'status': 'TROUGHS_EXPECTED_AT_THE_RUN_TENSION',
                        'from_fraction': r['entry_tension_fraction']}
            if r['entry_tension_fraction'] == 0.0 and prev == rows[-2]['entry_tension_fraction']:
                return {'status': 'TROUGHS_EXPECTED_AT_NO_TENSION_ONLY',
                        'interval_fractions': [0.0, prev]}
            return {'status': 'TROUGHS_EXPECTED_BETWEEN',
                    'interval_fractions': [r['entry_tension_fraction'], prev]}
        prev = r['entry_tension_fraction']
    return {'status': 'NO_LATERAL_COMPRESSION'}       # not reached: zero tension has no threshold


def leave_interval(values, limit):
    """Where the tail gauge first leaves the tolerance ``limit`` (a share of the gauge) along
    ``values`` ``[(fraction, change or None)]`` in falling tension (None: the state is refused):
    an interval of the grid, never a root (L3). A refused state is never read from its
    neighbours: it is named, and an interval across it says so."""
    last_in, gap, refused, computed = None, [], [], False
    for f, c in values:
        if c is None:
            gap.append(f)
            refused.append(f)
            continue
        computed = True
        m, _, _, ref = sc.margin_of(abs(c), limit, 'maximum')
        if sc.is_within(m, ref):
            last_in, gap = f, []
            continue
        if last_in is None:
            return {'status': ('OUTSIDE_AT_THE_RUN_TENSION' if f == values[0][0]
                               else 'OUTSIDE_FROM_THE_HIGHEST_TENSION_COMPUTED'),
                    'first_outside_fraction': f, 'refused_fractions': refused}
        return {'status': 'LEAVES_BETWEEN', 'interval_fractions': [f, last_in],
                'refused_inside_fractions': gap, 'refused_fractions': refused}
    if not computed:
        return {'status': 'NOT_FORMED_EVERY_STATE_REFUSED', 'refused_fractions': refused}
    return {'status': 'WITHIN_DOWN_TO_NO_TENSION' if not refused
            else 'WITHIN_AT_EVERY_TENSION_COMPUTED', 'refused_fractions': refused}


def leave_words(lv):
    st = lv['status']
    ref = lv.get('refused_fractions') or []
    tail = ('' if not ref else ' (not computed at ' + cc._join(share_words(f) for f in ref)
            + ': refused)')
    if st == 'LEAVES_BETWEEN':
        lo, hi = lv['interval_fractions']
        inside = lv.get('refused_inside_fractions') or []
        t = f'leaves it {interval_words(lo, hi)}'
        if inside:
            t += (' (the state at ' + cc._join(share_words(f) for f in inside)
                  + ' between them is refused)')
        return t
    if st == 'OUTSIDE_AT_THE_RUN_TENSION':
        return 'is outside it already at the run entry tension (at the tail speed)'
    if st == 'OUTSIDE_FROM_THE_HIGHEST_TENSION_COMPUTED':
        return (f'is outside it from the highest tension computed, '
                f'{share_words(lv["first_outside_fraction"])}{tail}')
    if st == 'WITHIN_DOWN_TO_NO_TENSION':
        return 'stays within it down to no entry tension'
    if st == 'WITHIN_AT_EVERY_TENSION_COMPUTED':
        return f'stays within it at every tension computed{tail}'
    return 'is not compared: every state is refused'


# ============================================================================== one pass
def _state(ps, end, u, f, t_run):
    t = t_run if f == 1.0 else f * t_run
    out, solved = ps.solve(end, u, derive=False, entry_tension_pa=t)
    row = dict({'entry_tension_fraction': f, 'entry_tension_pa': t}, **out)
    if solved is None:
        return row
    F = solved['st']['force_n']
    row['status'] = 'COMPUTED'
    row['held_gauge'] = {
        'force_n': F, 'force_change_fraction': F / ps.f_run - 1.0,
        'screw_move_m': ((ps.f_run - F) / ps.modulus + 0.0 if ps.modulus > 0 else None)}
    row['held_screw'] = ps._gauges(solved['src'], solved['st'])
    return row


def _elasticities(ctx, p):
    g = (getattr(ctx, 'gauge_by_label', None) or {}).get(p['label'])
    if not g or g.get('status') != 'COMPUTED':
        return None, 'the gauge elasticities of this pass are not computed'
    out = {}
    for e in ESTIMATES:
        el = (g.get('elasticities') or {}).get(e)
        out[e] = None if el is None else el['entry_tension']
    if all(v is None for v in out.values()):
        return None, 'the gauge elasticities of this pass are not computed'
    return out, ''


def lateral_of(state):
    """(lateral compression of the entry span, where it comes from) in the pass's own state
    (``width.troughs.entry_span``: the value that drives the width section's trough screen,
    entered or computed from the roller alignment), or (None, None)."""
    from . import band_width as bw
    tr = sc._get(state, 'width', 'troughs', 'entry_span')
    lat = tr.get('lateral_compressive_stress_pa') if isinstance(tr, dict) else None
    if lat is None:
        return None, None
    return lat, ('computed from the roller alignment you entered'
                 if tr.get('lateral_stress_basis') == bw.SPAN_LATERAL_BASIS_COMPUTED
                 else 'entered')


def pass_tail(case, p, ctx, ent, is_final):
    """``tail`` of one pass (see the module docstring)."""
    from . import band_width as bw
    from . import coil_states as cs
    from . import reel_budget as rbm
    name = ent['pass_name']
    base, why = sc._state_of(ctx, p)
    if base is None:
        why = ('the pass is not computed on its own (setup_check.per_pass does not select it)'
               if why == 'NOT_SELECTED' else why)
        return _not('NOT_COMPUTED_NO_STATE', f'The tail estimate of {name} is not computed: '
                    f'{why}.')
    try:
        ps = cs.PassStates(case, p, base, sc._level_words(ctx, p))
    except cs._NoState as exc:
        return _not('NOT_COMPUTED_NO_STATE', f'The tail estimate of {name} is not computed: '
                    f'{exc}.')
    t_run = ps.src['entry_tension_pa']
    if not t_run > 0:
        return _not('NOT_COMPUTED_NO_ENTRY_TENSION', f'The tail estimate of {name} is not '
                    'computed: the pass is rolled with no entry tension, so there is none to '
                    'fall at the tail.')
    tl = ent.get('timeline') or {}
    if tl.get('status') in cc.TIMELINE_STATUSES:
        u, speed_from = tl['tail_speed_m_s'], 'tail_speed'
        tail_len = next(x['exit_length_m'] for x in tl['phases'] if x['phase'] == 'tailout')
        heel_len = next(x['exit_length_m'] for x in tl['phases'] if x['phase'] == 'heel')
    else:
        u, speed_from = cc._run_speed(case, p), 'run_speed_no_timeline'
        tail_len = heel_len = None
    ends = cs.pass_ends(case, ps)
    states = {e: [_state(ps, e, u, f, t_run) for f in TAIL_FRACTIONS] for e in ends}
    el, el_why = _elasticities(ctx, p)
    linear = {'status': 'NOT_COMPUTED_NO_ELASTICITIES', 'reason': el_why}
    if el is not None:
        linear = {'status': 'COMPUTED', 'entry_tension_elasticity': el,
                  'rows': [{'entry_tension_fraction': f,
                            'change_fraction': {e: (None if el[e] is None else
                                                    el[e] * (f - 1.0) + 0.0)
                                                for e in ESTIMATES}}
                           for f in TAIL_FRACTIONS]}
    trough = trough_rows(ps.src['entry_thickness_m'], ps.case['spans']['entry_span_length_m'],
                         t_run, ps.case['material']['youngs_modulus_pa'],
                         bw.STRIP_POISSON_RATIO)
    lat, lat_from = lateral_of(base)
    if trough['status'] == 'COMPUTED':
        trough['lateral_compressive_stress_pa'] = lat
        trough['lateral_stress_from'] = lat_from
        trough['expected'] = troughs_expected(trough['rows'], lat)
    gauge_ctx = getattr(ctx, 'gauge', None) or {}
    held = gauge_ctx.get('held') or sc.GAP_MODE_WORDS['position']
    cond = ('at the tail only, ' + (f'over {cc.length_words(tail_len)} of strip, '
                                    if tail_len is not None else
                                    'over a length of strip that needs the coil timeline, ')
            + f'at {held}, no gauge control credited')
    tol = rbm._tolerance(ctx, ps.h_run) if is_final else None
    compare = _compare(states, ends, tol, cond, is_final)
    out = {'status': 'COMPUTED', 'label': p['label'], 'pass_name': name,
           'tail_speed_m_s': u, 'speed_from': speed_from,
           'tail_exit_length_m': tail_len, 'heel_exit_length_m': heel_len,
           'run_entry_tension_pa': t_run, 'fractions': list(TAIL_FRACTIONS),
           'bite_model': ps.model_name, 'gap_mode': ps.gap_mode,
           'held_gauge_words': cs.HELD_GAUGE_WORDS,      # one wording with the speed states
           'held_screw_words': cs.HELD_SCREW_WORDS[ps.gap_mode],
           'mill_modulus_n_m': ps.modulus,
           'kiss_stiffness_n_m': {e: ps.kiss[e][0] for e in ESTIMATES},
           'estimate_names': dict(ps.names),
           'run_state': {'force_n': ps.f_run, 'exit_thickness_m': ps.h_run,
                         'entry_tension_pa': t_run,
                         'friction_coefficient': ps.src['friction_coefficient']},
           'ends': list(ends), 'end_words': {e: cs.END_WORDS[e] for e in ends},
           'states': states,
           'state_count': sum(len(v) for v in states.values()),
           'roll_gap_solves': len(ps.cache.store),
           'linear': linear, 'trough_threshold': trough, 'tolerance': compare,
           'not_in_the_thickness_budget': True,
           'basis': list(BASIS) + ([] if speed_from == 'tail_speed' else [
               'The coil timeline of this pass is not computed, so the states are at the run '
               'speed and the length of strip the tail concerns is not known.']),
           'limitations': list(LIMITATIONS)}
    film = ((case.get('setup_check') or {}).get('along_coil') or {}).get('bearing_oil_film')
    if film is not None:
        out['basis'].append('The bearing oil film you entered is not included in the tail '
                            'estimate: the tail is at one speed, and the film\'s change with '
                            'speed is in the speed states.')
    out['sentences'] = _sentences(out, name, tol)
    out['sentence'] = out['sentences'][0]
    return out


def _compare(states, ends, tol, cond, is_final):
    if not is_final:
        return {'status': 'NOT_COMPARED_NOT_THE_FINAL_PASS', 'condition': cond,
                'status_words': f'{cond}: not compared (not the final checked pass)'}
    if tol is None:
        return {'status': 'NOT_COMPARED_NO_TOLERANCE', 'condition': cond,
                'status_words': (f'{cond}: not compared (no thickness tolerance is compared on '
                                 'this pass)')}
    lim = tol['limit_fraction']
    by = {}
    est = []
    for e in ends:
        for r in ESTIMATES:
            vals = []
            for x in states[e]:
                g = (x.get('held_screw') or {}).get(r) or {}
                vals.append((x['entry_tension_fraction'],
                             g.get('change_fraction') if g.get('status') == 'COMPUTED'
                             else None))
            na = all(((x.get('held_screw') or {}).get(r) or {}).get('status') in
                     ('NOT_APPLICABLE_ROLLS_APART', 'NOT_AVAILABLE') for x in states[e]
                     if x['status'] == 'COMPUTED') and any(x['status'] == 'COMPUTED'
                                                         for x in states[e])
            if na:
                by.setdefault(e, {})[r] = {'status': 'NOT_FORMED_NO_SECOND_RESPONSE'}
                continue
            lv = leave_interval(vals, lim)
            lv['words'] = leave_words(lv)
            by.setdefault(e, {})[r] = lv
            zero = vals[-1][1]
            if zero is not None:
                est.append({'name': f'{e}.{r}', 'estimate': f'{e}.{r}', 'value': abs(zero),
                            'limit': lim})
    out = {'condition': cond, 'tolerance': tol, 'limit_fraction': lim, 'by_end': by}
    if not est:
        out.update(status='NOT_COMPARED_NO_STATE',
                   status_words=f'{cond}: not compared (no state at no entry tension)')
        return out
    j = sc.judge(est, 'maximum')
    out.update(status=j['status'], margin_fraction=j['margin_fraction'],
               judged_at='no entry tension',
               judged=[{k: x[k] for k in ('estimate', 'value', 'within')}
                       for x in (j['estimates'] or [dict(est[0], within=j['status'] ==
                                                         'WITHIN_LIMIT')])],
               status_words=f'{cond}: {COMPARE_WORDS[j["status"]]} at no entry tension')
    return out


def _not(status, sentence):
    return {'status': status, 'sentence': sentence, 'sentences': [sentence]}


# ============================================================================== sentences
def _screw_clause(x, names):
    parts = []
    for e in ESTIMATES:
        g = x['held_screw'][e]
        if g['status'] == 'COMPUTED':
            parts.append(f'{change_words(g["change_fraction"])} {names[e]} (roll force '
                         f'{sc.q(g["force_n"], "N")})')
        elif g['status'] == 'NOT_APPLICABLE_ROLLS_APART':
            parts.append('the work rolls do not touch outside the strip, so there is no second '
                         'response')
        else:
            parts.append(f'not computed {names[e]} ({g.get("reason") or "no solution"})')
    return ' and '.join(parts)


def _end_sentence(o, end, name):
    words = o['end_words'][end]
    xs = o['states'][end]
    done = [x for x in xs if x['status'] == 'COMPUTED']
    if not done:
        r = xs[0].get('reason') or 'the roll-gap model refuses the pass'
        return (f'With {words}, the tail of {name} is not computed: {r}; at every tension of '
                'the tail the state is refused, and no other end or model is used in its place.')
    x = done[-1]
    lead = ('If the entry tension falls to zero at the tail' if x['entry_tension_fraction'] == 0
            else f'At {share_words(x["entry_tension_fraction"])}, the lowest tension of the tail '
                 'computed at this end,')
    hg = x['held_gauge']
    mv = hg['screw_move_m']
    move = ('the roll force is held' if mv is None else
            f'the screw would {"close" if mv < 0 else "open"} the gap by {sc.q(abs(mv), "m")}')
    t = (f'{lead} with {words} (friction {sc._g(x["friction_coefficient"])}): '
         f'{o["held_gauge_words"]}, the roll force would be {sc.q(hg["force_n"], "N")} '
         f'({sc.q(abs(hg["force_change_fraction"]), "fraction")} '
         f'{"more" if hg["force_change_fraction"] >= 0 else "less"} than in the run) and '
         f'{move}; {o["held_screw_words"]}, the strip of {name} would come out '
         f'{_screw_clause(x, o["estimate_names"])}.')
    refused = [y for y in xs if y['status'] != 'COMPUTED']
    if refused:
        t += (' Not computed at ' + cc._join(share_words(y['entry_tension_fraction'])
                                             for y in refused)
              + f': {refused[0].get("reason") or "refused"}.')
    return t


def _linear_sentence(o):
    lin = o['linear']
    if lin['status'] != 'COMPUTED':
        return (f'The linear estimate of the gauge budget is not shown: {lin["reason"]}.')
    held = o['states'].get('friction_held') or []
    names = o['estimate_names']
    parts = []
    for e in ESTIMATES:
        if lin['entry_tension_elasticity'][e] is None:
            continue
        pick = []
        for f in (0.5, 0.0):
            lr = next(r for r in lin['rows'] if r['entry_tension_fraction'] == f)
            x = next((y for y in held if y['entry_tension_fraction'] == f), None)
            g = ((x or {}).get('held_screw') or {}).get(e) or {}
            res = g.get('change_fraction') if g.get('status') == 'COMPUTED' else None
            pick.append(f'{change_words(lr["change_fraction"][e])} against '
                        f'{change_words(res)} re-solved at {share_words(f)}')
        k = lin['entry_tension_elasticity'][e]
        per = (f'{sc.q(abs(k) * 0.01, "fraction")} {"thicker" if k < 0 else "thinner"} for each '
               '1 % less entry tension')
        parts.append(f'{names[e]} ({per}): ' + ', and '.join(pick))
    return ('The gauge budget\'s linear estimate (its gauge elasticity to the entry tension '
            'times the fall of the tension, at the run state) beside the gauge re-solved with '
            'friction held, the screw at its run position: ' + '; '.join(parts)
            + '. The straight line holds for a small fall of the tension; the table shows where '
              'it stops holding.')


def _trough_sentences(o):
    tr = o['trough_threshold']
    if tr['status'] != 'COMPUTED':
        return [f'The trough threshold of the entry span is not assessed: {tr["reason"]}.']
    by = {r['entry_tension_fraction']: r for r in tr['rows']}
    falls = [f'{pct(by[f]["share_of_run_value"])} at {share_words(f)}'
             for f in (0.5, 0.1, 0.02) if f in by]
    out = [f'The trough threshold of the entry span ({sc.q(abs(tr["run_value_pa"]), "Pa")} of '
           'lateral compression at the run entry tension) falls with the square root of the '
           'entry tension: to ' + cc._join(falls) + ', and it is zero at no entry tension. '
           + NO_TENSION_TROUGH[:1].upper() + NO_TENSION_TROUGH[1:] + '.']
    ex = tr.get('expected') or {}
    st = ex.get('status')
    lat = tr.get('lateral_compressive_stress_pa')
    if st == 'LATERAL_STRESS_NOT_KNOWN':
        out.append('No lateral compression of the entry span is entered or computed for this '
                   'pass, so the entry tension at which troughs start is not known.')
    else:
        lead = (f'With the lateral compression of the entry span of {sc.q(lat, "Pa")} '
                f'({tr.get("lateral_stress_from")}), ')
        if st == 'TROUGHS_EXPECTED_AT_THE_RUN_TENSION':
            out.append(lead + 'troughs are expected in the entry span already at the run entry '
                              'tension.')
        elif st == 'TROUGHS_EXPECTED_BETWEEN':
            lo, hi = ex['interval_fractions']
            out.append(lead + f'troughs are expected in the entry span once the tension falls '
                              f'{interval_words(lo, hi)}.')
        elif st == 'TROUGHS_EXPECTED_AT_NO_TENSION_ONLY':
            out.append(lead + 'troughs are expected in the entry span only below '
                              f'{share_words(ex["interval_fractions"][1])}, as the tension '
                              'reaches zero.')
        else:
            out.append(lead + 'there is no lateral compression, so no trough is expected.')
    out.append(REELS_POINTER)
    return out


def _tolerance_sentence(o, tol, name):
    c = o['tolerance']
    if c['status'] == 'NOT_COMPARED_NOT_THE_FINAL_PASS':
        return (f'The tail gauge of {name} is not compared with the product\'s tolerance: this '
                'is not the final checked pass.')
    if c['status'] == 'NOT_COMPARED_NO_TOLERANCE':
        return (f'The tail gauge of {name} is not compared: no thickness tolerance of the product '
                'is compared on this pass.')
    names = o['estimate_names']
    parts = []
    for e in o['ends']:
        lvs = [(r, c['by_end'][e][r]) for r in ESTIMATES
               if c['by_end'][e][r]['status'] != 'NOT_FORMED_NO_SECOND_RESPONSE']
        if all(lv['status'] == 'NOT_FORMED_EVERY_STATE_REFUSED' for _, lv in lvs):
            parts.append(f'with {o["end_words"][e]}, not compared: every state of the tail is '
                         'refused')
            continue
        if len(lvs) > 1 and len({lv['words'] for _, lv in lvs}) == 1:     # said once
            parts.append(f'with {o["end_words"][e]}, ' + ' and '.join(names[r] for r, _ in lvs)
                         + f', the gauge {lvs[0][1]["words"]}')
            continue
        parts.append(f'with {o["end_words"][e]}, ' + ' and '.join(
            f'{names[r]}, the gauge {lv["words"]}' for r, lv in lvs))
    return (f'Against the product\'s thickness tolerance of ±{sc.q(tol["limit_fraction"], "fraction")}'
            f' ({sc._plain_std(tol["name"])}), the tail gauge at the held screw position: '
            + '; '.join(parts) + f'. Status: {c["status_words"]}. This is not added to the '
            'thickness budget of the table.')


def _sentences(o, name, tol):
    speed = (f'at the tail speed of {cc.speed_words(o["tail_speed_m_s"])}'
             if o['speed_from'] == 'tail_speed' else
             f'at the run speed of {cc.speed_words(o["tail_speed_m_s"])} (the coil timeline of '
             'this pass is not computed)')
    out = [f'Tail of {name}: the entry tension falls from its run value of '
           f'{sc.q(o["run_entry_tension_pa"], "Pa")} to zero {speed}, the exit tension and the '
           f'screw position stay at their run values. {STEADY_SENTENCE} {SWEEP_SENTENCE}']
    if o['tail_exit_length_m'] is not None:
        out[0] += (f' The tail is {cc.length_words(o["tail_exit_length_m"])} of exit strip; the '
                   f'heel ({cc.length_words(o["heel_exit_length_m"])} in exit-gauge terms) stays '
                   'on the spool and is not rolled.')
    out += [_end_sentence(o, e, name) for e in o['ends']]
    out.append(_linear_sentence(o))
    out += _trough_sentences(o)
    out.append(_tolerance_sentence(o, tol, name))
    return out


# ============================================================================== block
def add_to_block(block, case, checked, ctx):
    """Add ``tail`` beside the timeline, speed states, reels and crown to every pass of the
    along-coil block (in place)."""
    by_label = {p['label']: p for p in checked or []}
    last = checked[-1]['label'] if checked else None
    for lab, ent in (block.get('passes') or {}).items():
        p = by_label.get(lab)
        name = ent['pass_name']
        try:
            if p is None:
                r = _not('NOT_A_CHECKED_PASS', f'{name} is not a checked pass, so it has no tail '
                         'estimate.')
            elif ctx is None:
                r = _not('NOT_COMPUTED_NO_STATE', f'The tail estimate of {name} is not computed: '
                         'the set-up table did not finish.')
            else:
                r = pass_tail(case, p, ctx, ent, lab == last)
        except bproc.SECTION_ERRORS as exc:
            r = dict(bproc.failed(f'{cc.WHERE} tail of {name}', exc), sentences=[], sentence='')
        ent['tail'] = r
        block['sentences'] = list(block.get('sentences') or []) + list(r.get('sentences') or [])
    json.dumps(block, allow_nan=False)
    return block


def all_sentences(block):
    """Every plain sentence of the tail part of a block (for the wording tests)."""
    out = []
    for p in (block or {}).get('passes', {}).values():
        t = p.get('tail') or {}
        out += t.get('sentences') or []
        c = t.get('tolerance') or {}
        if c.get('status_words'):
            out.append(c['status_words'])
    return out


def worst_gap_open_change(tail):
    """The largest re-solved gauge change with the gap open over the computed states of a tail
    (the register's demo number, L-COIL-16)."""
    vals = [abs(x['held_screw']['gap_open']['change_fraction'])
            for xs in (tail.get('states') or {}).values() for x in xs
            if x['status'] == 'COMPUTED' and x['held_screw']['gap_open']['status'] == 'COMPUTED']
    return max(vals) if vals else None

