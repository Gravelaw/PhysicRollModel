"""Deterministic, self-contained HTML report of a band root-cause screening result.

Every number shown is read from the ``diagnose`` result dict (display-unit conversions such
as m -> mm are labelled). No JavaScript, no external assets; charts are inline SVG with axis
labels, units, a key, and dash patterns as well as colours. All text is escaped.

A ``physicroll.band_case.v1`` result renders the phase-1 (transverse-band) page unchanged. A
v2 result adds the family statement, the lengthwise sections (across the width, short-lived
bands, how the result changes with gauge), process and dynamics sections and a family column in the
hypothesis table; when the observed or leading family is lengthwise those lead the page and
the chatter sections follow as supporting detail. Sections in a NOT_SUPPLIED / FAILED /
NOT_ASSESSABLE state render one line instead of charts. Optional result keys (the
after-tension-release states and thresholds) are used when present and omitted when absent.
"""
from html import escape
import math
import re

from . import band_faults as bfault
from . import band_history as bhist
from . import band_products as bprod
from . import band_signatures as bsig
from . import view_parts as vparts
from .app_name import APP_NAME, APP_SUBTITLE

COLOURS = ('#0b62a4', '#c2410c', '#15803d', '#7e22ce', '#a16207', '#0e7490', '#374151')
DASHES = ('', '7 4', '2 3', '9 3 2 3', '4 2', '1 2', '12 4')
W, H = 760, 340
ML, MR, MB = 70, 24, 52


def _e(text):
    return escape(str(text), quote=True)


def _n(value, digits=4, unit=''):
    if value is None:
        return 'n/a'
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    if isinstance(value, int):
        text = str(value)
    else:
        text = f'{value:.{digits}g}'
    return text + (f' {unit}' if unit else '')


def _mm(value, digits=4):
    return 'n/a' if value is None else f'{value * 1e3:.{digits}g} mm'


def _val(value):
    """Compact human rendering of nested model-prediction values."""
    if isinstance(value, dict):
        return '; '.join(f'{k}: {_val(v)}' for k, v in value.items())
    if isinstance(value, list):
        return ' | '.join(_val(v) for v in value) if value else 'none'
    if isinstance(value, float):
        return _n(value)
    return 'n/a' if value is None else str(value)


# ------------------------------------------------------------------------------ svg core
class _Axis:
    def __init__(self, lo, hi, p0, p1, log=False):
        if log:
            lo, hi = max(lo, 1e-300), max(hi, 1e-300)
        if hi <= lo:
            hi = lo * 1.1 + 1 if not log else lo * 10
        self.lo, self.hi, self.p0, self.p1, self.log = lo, hi, p0, p1, log

    def __call__(self, v):
        if self.log:
            v = max(v, self.lo)
            t = (math.log10(v) - math.log10(self.lo)) / (math.log10(self.hi) - math.log10(self.lo))
        else:
            t = (v - self.lo) / (self.hi - self.lo)
        return self.p0 + t * (self.p1 - self.p0)

    def ticks(self):
        if self.log:
            out = []
            e0, e1 = math.floor(math.log10(self.lo)), math.ceil(math.log10(self.hi))
            for e in range(e0, e1 + 1):
                for m in (1, 2, 5):
                    v = m * 10 ** e
                    if self.lo * (1 - 1e-9) <= v <= self.hi * (1 + 1e-9):
                        out.append(v)
            if len(out) > 10:
                out = [v for v in out if abs(math.log10(v) - round(math.log10(v))) < 1e-9]
            return out
        span = self.hi - self.lo
        raw = span / 6
        mag = 10 ** math.floor(math.log10(raw))
        step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=10 * mag)
        start = math.ceil(self.lo / step - 1e-9) * step
        out, v = [], start
        while v <= self.hi + 1e-9 * span:
            out.append(0.0 if abs(v) < 1e-12 * span else v)
            v += step
        return out


def _tick_label(v):
    if v == 0:
        return '0'
    a = abs(v)
    if 1e-3 <= a < 1e5:
        return f'{v:.6g}'
    return f'{v:.0e}'.replace('e-0', 'e-').replace('e+0', 'e')


class _Chart:
    """One SVG chart: a key (legend) row block on top, then the plot frame below it."""

    def __init__(self, title, key, height=H):
        self.title, self.h = title, height
        self.key_parts, rows = self._key(key)
        self.mt = 14 + 15 * rows + 8          # plot top below the key
        self.inner = []

    @staticmethod
    def _key(entries):
        parts, x, y, rows = [], ML, 16, 1
        for label, colour, dash, kind in entries:
            width = 34 + 6.3 * len(label)
            if x + width > W - MR and x > ML:
                x, y, rows = ML, y + 15, rows + 1
            if kind == 'dot':
                parts.append(f'<circle cx="{x + 11}" cy="{y - 4}" r="4.5" fill="{colour}" '
                             'stroke="#111" stroke-width="0.6"/>')
            elif kind == 'square':
                parts.append(f'<rect x="{x + 6}" y="{y - 9}" width="10" height="10" '
                             f'fill="none" stroke="{colour}" stroke-width="2.2"/>')
            elif kind == 'block':
                parts.append(f'<rect x="{x}" y="{y - 9}" width="22" height="10" '
                             f'fill="{colour}"/>')
            else:
                parts.append(f'<line x1="{x}" y1="{y - 4}" x2="{x + 22}" y2="{y - 4}" '
                             f'stroke="{colour}" stroke-width="2.4" stroke-dasharray="{dash}"/>')
            parts.append(f'<text x="{x + 27}" y="{y}" class="key">{_e(label)}</text>')
            x += width
        return parts, rows

    def axes(self, x, y, xlabel, ylabel):
        self.x, self.y = x, y
        mt, h = self.mt, self.h
        p = [f'<rect x="{ML}" y="{mt}" width="{W - ML - MR}" height="{h - mt - MB}" '
             'fill="#fbfcfe" stroke="#9aa5b8"/>']
        for v in x.ticks():
            px = x(v)
            p.append(f'<line x1="{px:.1f}" y1="{mt}" x2="{px:.1f}" y2="{h - MB}" '
                     'stroke="#e3e7ef"/>')
            p.append(f'<text x="{px:.1f}" y="{h - MB + 16}" text-anchor="middle" '
                     f'class="tick">{_e(_tick_label(v))}</text>')
        for v in y.ticks():
            py = y(v)
            p.append(f'<line x1="{ML}" y1="{py:.1f}" x2="{W - MR}" y2="{py:.1f}" '
                     'stroke="#e3e7ef"/>')
            p.append(f'<text x="{ML - 6}" y="{py + 4:.1f}" text-anchor="end" '
                     f'class="tick">{_e(_tick_label(v))}</text>')
        p.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{h - 12}" text-anchor="middle" '
                 f'class="axis">{_e(xlabel)}</text>')
        cy = (mt + h - MB) / 2
        p.append(f'<text x="16" y="{cy:.1f}" text-anchor="middle" '
                 f'transform="rotate(-90 16 {cy:.1f})" class="axis">{_e(ylabel)}</text>')
        self.frame = p

    def poly(self, points, colour, dash, width=2.0):
        pts = ' '.join(f'{self.x(a):.1f},{self.y(b):.1f}' for a, b in points)
        self.inner.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" '
                          f'stroke-width="{width}" stroke-dasharray="{dash}" '
                          'stroke-linejoin="round"/>')

    def vline(self, v, colour, dash, label, y_text, anchor='start'):
        px = self.x(v)
        dx = 4 if anchor == 'start' else -4
        self.inner.append(f'<line x1="{px:.1f}" y1="{self.mt}" x2="{px:.1f}" '
                          f'y2="{self.h - MB}" stroke="{colour}" stroke-width="1.6" '
                          f'stroke-dasharray="{dash}"/>')
        self.inner.append(f'<text x="{px + dx:.1f}" y="{y_text:.1f}" text-anchor="{anchor}" '
                          f'class="lab" fill="{colour}">{_e(label)}</text>')

    def render(self, clip_name):
        cid = f'clip-{clip_name}'
        return ''.join(
            [f'<svg viewBox="0 0 {W} {self.h}" role="img" aria-label="{_e(self.title)}" '
             f'xmlns="http://www.w3.org/2000/svg" class="chart"><title>{_e(self.title)}</title>']
            + self.frame
            + [f'<clipPath id="{cid}"><rect x="{ML}" y="{self.mt}" width="{W - ML - MR}" '
               f'height="{self.h - self.mt - MB}"/></clipPath>',
               f'<g clip-path="url(#{cid})">'] + self.inner + ['</g>']
            + self.key_parts + ['</svg>'])


# ------------------------------------------------------------------------------ charts
RANGE_FILL = '#9fc0e6'            # a predicted range on the strip map (issue 100)


def _strip_map(result):
    sm = result['strip_map']
    length = sm['strip_length_m']
    pitch, obs = sm['predicted_pitch_m'], sm['observed_pitch_m']
    key = []
    ranged = bsig.strip_map_range(result)       # issue 100: a range instead of one spacing
    if ranged:
        pitch = None
        key.append((f'predicted bands: a range, {ranged["range_words"]}', RANGE_FILL, '',
                    'block'))
    if pitch:
        key.append((f'predicted bands, pitch {_mm(pitch)} ({sm["predicted_pitch_basis"]})',
                    COLOURS[0], '', 'line'))
    if obs:
        key.append((f'observed pitch {_mm(obs)} at {_n(sm["observed_at_exit_speed_m_s"])} m/s'
                    ' (ticks below the strip)', COLOURS[1], '', 'line'))
    if not key:
        key.append(('no vibration-type hypothesis with positive score and no observed pitch',
                    '#6b7280', '2 3', 'line'))
    key_parts, rows = _Chart._key(key)
    top = 14 + 15 * rows + 10
    bot = top + 62
    height = bot + 56
    x0, x1 = ML, W - MR
    sx = _Axis(0.0, length, x0, x1)
    parts = [f'<svg viewBox="0 0 {W} {height}" role="img" xmlns="http://www.w3.org/2000/svg"'
             ' class="chart" aria-label="strip map"><title>Predicted band positions along '
             'the strip</title>',
             f'<rect x="{x0}" y="{top}" width="{x1 - x0}" height="{bot - top}" fill="#e9edf3" '
             'stroke="#6b7280"/>']
    if ranged:
        parts[0] += f'<desc>{_e(ranged["text_alternative"])}</desc>'
        parts.append(f'<line x1="{sx(0.0):.1f}" y1="{top}" x2="{sx(0.0):.1f}" y2="{bot}" '
                     f'stroke="{COLOURS[0]}" stroke-width="2"/>')
        parts += [f'<rect class="slip-range" x="{sx(a):.1f}" y="{top}" '
                  f'width="{sx(min(b, length)) - sx(a):.1f}" height="{bot - top}" '
                  f'fill="{RANGE_FILL}" stroke="{COLOURS[0]}" stroke-width="0.8"/>'
                  for a, b in ranged['bands_m']]
    for value, colour, y_a, y_b in ((pitch, COLOURS[0], top, bot),
                                    (obs, COLOURS[1], bot + 2, bot + 14)):
        if not value:
            continue
        k, v = 0, 0.0
        while v <= length + 1e-12 and k < 2000:
            parts.append(f'<line x1="{sx(v):.1f}" y1="{y_a}" x2="{sx(v):.1f}" y2="{y_b}" '
                         f'stroke="{colour}" stroke-width="2"/>')
            k += 1
            v = k * value
    for v in sx.ticks():
        parts.append(f'<text x="{sx(v):.1f}" y="{bot + 30}" text-anchor="middle" class="tick">'
                     f'{_e(_tick_label(v))}</text>')
    parts.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{height - 8}" text-anchor="middle" '
                 'class="axis">position along the rolling direction [m] (to scale)</text>')
    return ''.join(parts + key_parts + ['</svg>'])


def _growth_chart(result):
    ch = result['chatter']
    curve = ch['growth_curve']
    xs = [c['exit_speed_m_s'] for c in curve]
    g1 = [c['max_growth_rate_per_s'] for c in curve]
    g0 = [c['max_growth_rate_without_bite_damping_per_s'] for c in curve]
    wb, nb = ch['with_bite_damping'], ch['without_bite_damping']
    key = [(f'beta = {_n(wb["bite_damping_transit_fraction"])} (bite-damping closure)',
            COLOURS[0], DASHES[0], 'line'),
           ('beta = 0 (no bite damping)', COLOURS[1], DASHES[1], 'line')]
    for crit, colour in ((wb, COLOURS[0]), (nb, COLOURS[1])):
        if crit['critical_exit_speed_m_s']:
            key.append((f'critical speed, beta = {_n(crit["bite_damping_transit_fraction"])}: '
                        f'{_n(crit["critical_exit_speed_m_s"])} m/s', colour, '', 'dot'))
    c = _Chart('Chatter growth rate versus exit speed', key)
    lo, hi = min(g1 + g0 + [0.0]), max(g1 + g0 + [0.0])
    pad = 0.06 * (hi - lo or 1)
    c.axes(_Axis(xs[0], xs[-1], ML, W - MR, log=True), _Axis(lo - pad, hi + pad, H - MB, c.mt),
           'exit speed [m/s] (log scale)', 'max growth rate [1/s] (> 0: growing)')
    y0 = c.y(0)
    c.inner.append(f'<line x1="{ML}" y1="{y0:.1f}" x2="{W - MR}" y2="{y0:.1f}" stroke="#111" '
                   'stroke-width="1"/>')
    c.poly(list(zip(xs, g1)), COLOURS[0], DASHES[0], 2.4)
    c.poly(list(zip(xs, g0)), COLOURS[1], DASHES[1], 2.0)
    u = ch['operating_exit_speed_m_s']
    anchor = 'end' if c.x(u) > W - MR - 120 else 'start'
    c.vline(u, '#111', '3 3', f'operating {_n(u)} m/s', c.mt + 14, anchor)
    for crit, colour in ((wb, COLOURS[0]), (nb, COLOURS[1])):
        if crit['critical_exit_speed_m_s']:
            c.inner.append(f'<circle cx="{c.x(crit["critical_exit_speed_m_s"]):.1f}" '
                           f'cy="{y0:.1f}" r="5" fill="{colour}" stroke="#111" '
                           'stroke-width="0.6"/>')
    return c.render('growth')


def _schedule_chart(sweep):
    rows = [r for r in sweep['rows'] if 'rejected' not in r]
    if not rows:
        return '<p>No schedule pass derived; see the table.</p>'
    hs = [r['exit_thickness_m'] * 1e3 for r in rows]
    s1 = [r['critical_exit_speed_m_s'] for r in rows]
    s0 = [r['critical_exit_speed_without_bite_damping_m_s'] for r in rows]
    so = [r['exit_speed_m_s'] for r in rows]
    vals = [v for v in s1 + s0 + so if v is not None]
    c = _Chart('Critical and operating exit speed per pass',
               [(f'critical speed, beta = {_n(sweep["bite_damping_transit_fraction"])}',
                 COLOURS[0], DASHES[0], 'line'),
                ('critical speed, beta = 0', COLOURS[1], DASHES[1], 'line'),
                ('operating exit speed (label: operating / critical, beta as supplied)',
                 COLOURS[2], DASHES[2], 'line')])
    c.axes(_Axis(min(hs) / 1.25, max(hs) * 1.25, ML, W - MR, log=True),
           _Axis(0.0, max(vals) * 1.18, H - MB, c.mt), 'exit gauge [mm] (log scale)',
           'exit speed [m/s]')
    for series, colour, dash, mark in ((s1, COLOURS[0], DASHES[0], 'circle'),
                                       (s0, COLOURS[1], DASHES[1], 'square'),
                                       (so, COLOURS[2], DASHES[2], 'diamond')):
        pts = [(h, v) for h, v in zip(hs, series) if v is not None]
        if len(pts) > 1:
            c.poly(pts, colour, dash, 2.2)
        for h, v in pts:
            px, py = c.x(h), c.y(v)
            if mark == 'circle':
                c.inner.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{colour}"/>')
            elif mark == 'square':
                c.inner.append(f'<rect x="{px - 4:.1f}" y="{py - 4:.1f}" width="8" height="8" '
                               f'fill="{colour}"/>')
            else:
                c.inner.append(f'<path d="M{px:.1f} {py - 6:.1f} L{px + 6:.1f} {py:.1f} '
                               f'L{px:.1f} {py + 6:.1f} L{px - 6:.1f} {py:.1f} Z" '
                               f'fill="{colour}"/>')
    for r, h, v in zip(rows, hs, so):
        # above-right of the operating point: the operating line falls to the right there
        c.inner.append(f'<text x="{c.x(h) + 7:.1f}" y="{c.y(v) - 8:.1f}" class="lab" '
                       f'fill="{COLOURS[2]}">{_e(_n(r["speed_ratio"], 3))}</text>')
    return c.render('sched')


def _freq_speed_chart(result):
    sig = result['signatures']
    modes = result['stand_modes']['structural_modes_for_catalogue']
    u_op = result['inputs']['pass']['exit_speed_m_s']
    obs = sig['observations']
    meas = result['inputs']['observation']['measured_vibration_hz']
    umax = max([u_op] + [o['exit_speed_m_s'] for o in obs]) * 1.35
    fobs = [o['implied_frequency_hz'] for o in obs]
    fmax = max([m['frequency_hz'] for m in modes] + fobs + ([meas] if meas else [])) * 1.15
    key = [('order-locked source, f proportional to speed (grey, labelled at line end)',
            '#8792a6', '', 'line')]
    for i, m in enumerate(modes):
        key.append((f'{m["name"]} {_n(m["frequency_hz"])} Hz', COLOURS[(i + 1) % 7],
                    DASHES[(i + 1) % 7], 'line'))
    key.append(('observed (exit speed, u/p)', COLOURS[1], '', 'dot'))
    if meas:
        key.append(('measured vibration at operating speed', COLOURS[3], '', 'square'))
    c = _Chart('Frequency-speed map: order-locked sources and stand modes', key, H + 60)
    c.axes(_Axis(0.0, umax, ML, W - MR), _Axis(0.0, fmax, c.h - MB, c.mt), 'exit speed [m/s]',
           'frequency [Hz]')
    locked = [e for e in sig['catalogue'] if e['kind'] == 'order_locked' and e['frequency_hz']]
    ends = []
    for e in locked:
        slope = e['frequency_hz'] / u_op
        end_u = min(umax, fmax / slope)
        c.inner.append(f'<line x1="{c.x(0):.1f}" y1="{c.y(0):.1f}" x2="{c.x(end_u):.1f}" '
                       f'y2="{c.y(slope * end_u):.1f}" stroke="#8792a6" stroke-width="1.1"/>')
        ends.append((end_u, slope * end_u, e['id']))
    for i, m in enumerate(modes):
        py = c.y(m['frequency_hz'])
        c.inner.append(f'<line x1="{ML}" y1="{py:.1f}" x2="{W - MR}" y2="{py:.1f}" '
                       f'stroke="{COLOURS[(i + 1) % 7]}" stroke-width="2" '
                       f'stroke-dasharray="{DASHES[(i + 1) % 7]}"/>')
    # line-end labels: right edge (de-overlapped downwards) and top edge (left to right)
    right = sorted((p for p in ends if p[0] >= umax * 0.999), key=lambda p: -p[1])
    last, skipped = None, 0
    for u, f, name in right:
        py = c.y(f) - 2
        if last is not None and py < last + 10:
            py = last + 10
        if py > c.h - MB - 2:
            skipped += 1
            continue
        c.inner.append(f'<text x="{W - MR - 4}" y="{py:.1f}" text-anchor="end" '
                       f'class="small">{_e(name)}</text>')
        last = py
    top = sorted((p for p in ends if p[0] < umax * 0.999), key=lambda p: p[0])
    lastx = None
    for u, f, name in top:
        px = c.x(u)
        if lastx is not None and px - lastx < 70:
            skipped += 1
            continue
        c.inner.append(f'<text x="{px - 3:.1f}" y="{c.mt + 11}" text-anchor="end" '
                       f'class="small">{_e(name)}</text>')
        lastx = px
    c.vline(u_op, '#111', '3 3', f'operating {_n(u_op)} m/s', c.h - MB - 6)
    for o in obs:
        c.inner.append(f'<circle cx="{c.x(o["exit_speed_m_s"]):.1f}" '
                       f'cy="{c.y(o["implied_frequency_hz"]):.1f}" r="5.5" fill="{COLOURS[1]}" '
                       'stroke="#111" stroke-width="0.8"/>')
    if meas:
        px, py = c.x(u_op), c.y(meas)
        c.inner.append(f'<rect x="{px - 6:.1f}" y="{py - 6:.1f}" width="12" height="12" '
                       f'fill="none" stroke="{COLOURS[3]}" stroke-width="2.2"/>')
    note = (f'<p class="note">{skipped} crowded line labels omitted; every order-locked line '
            'is listed in the source table below.</p>' if skipped else '')
    return c.render('fmap') + note


def _spectrum_chart(fr):
    a = fr['work_backup_runout']['spectrum']
    b = fr['entry_thickness']['spectrum']
    xs = [p['frequency_hz'] for p in a]
    vals = [p['exit_thickness_per_unit_disturbance'] for p in a + b]
    vals = [v for v in vals if v > 0]
    c = _Chart('Forced exit-thickness response',
               [('work/backup roll run-out', COLOURS[0], DASHES[0], 'line'),
                ('incoming (entry) thickness ripple', COLOURS[1], DASHES[1], 'line'),
                ('roll 1x / 2x orders at the operating speed', COLOURS[2], '', 'dot')])
    c.axes(_Axis(xs[0], xs[-1], ML, W - MR, log=True),
           _Axis(min(vals) / 1.5, max(vals) * 1.5, H - MB, c.mt, log=True),
           'frequency [Hz] (log scale)', 'exit thickness / disturbance [m/m]')
    for series, colour, dash in ((a, COLOURS[0], DASHES[0]), (b, COLOURS[1], DASHES[1])):
        c.poly([(p['frequency_hz'], p['exit_thickness_per_unit_disturbance']) for p in series
                if p['exit_thickness_per_unit_disturbance'] > 0], colour, dash, 2.1)
    for row in fr['work_backup_runout']['roll_orders']:
        v = row['exit_thickness_per_unit_disturbance']
        if v > 0:
            c.inner.append(f'<circle cx="{c.x(row["frequency_hz"]):.1f}" cy="{c.y(v):.1f}" '
                           f'r="4.5" fill="{COLOURS[2]}" stroke="#111" stroke-width="0.6"/>')
    return c.render('spec')


def _trace_chart(sim):
    xs = sim['strip_position_m']
    ys = [v * 1e6 for v in sim['exit_thickness_perturbation_m']]
    lim = max(abs(v) for v in ys) or 1.0
    c = _Chart('Simulated exit thickness trace',
               [(f'linear RK4 trace at {_n(sim["exit_speed_m_s"])} m/s, beta = '
                 f'{_n(sim["bite_damping_transit_fraction"])}', COLOURS[0], '', 'line')])
    c.axes(_Axis(xs[0], xs[-1], ML, W - MR), _Axis(-lim * 1.1, lim * 1.1, H - MB, c.mt),
           'strip position after the bite [m] (= exit speed x time)',
           'exit thickness perturbation [um]')
    c.poly(list(zip(xs, ys)), COLOURS[0], '', 1.2)
    return c.render('trace')


def _spray_chart(screens, positions):
    cov = screens['spray_coverage']
    prof = screens['coverage_profile']
    length = prof['barrel_length_m']
    key = [('overlapping fans (coverage count)', '#94a3b8', '', 'block'),
           ('nozzle', COLOURS[0], '', 'dot')]
    if cov['blocked_nozzle_indices']:
        key.append(('blocked nozzle', COLOURS[1], '', 'dot'))
    if screens['band_risk_stripes']:
        key.append(('band-risk stripe (blocked nozzle / interior uncovered)', COLOURS[1], '',
                    'block'))
    if positions:
        key.append(('observed band position', COLOURS[3], DASHES[2], 'line'))
    c = _Chart('Spray coverage across the barrel', key)
    c.axes(_Axis(0.0, length, ML, W - MR), _Axis(0.0, cov['max_coverage_count'] + 1.2, H - MB,
                                                 c.mt),
           'position along the roll barrel [m]', 'overlapping fans [count]')
    for z in prof['zones']:
        x0, x1 = c.x(z['start_m']), c.x(z['end_m'])
        y1 = c.y(z['coverage_count'])
        c.inner.append(f'<rect x="{x0:.1f}" y="{y1:.1f}" width="{max(x1 - x0, 0.6):.1f}" '
                       f'height="{c.y(0) - y1:.1f}" fill="#94a3b8"/>')
    for s in screens['band_risk_stripes'] or []:
        x0, x1 = c.x(s['start_m']), c.x(s['end_m'])
        c.inner.append(f'<rect x="{x0:.1f}" y="{c.mt}" width="{max(x1 - x0, 1.5):.1f}" '
                       f'height="{c.y(0) - c.mt:.1f}" fill="{COLOURS[1]}" opacity="0.35"/>')
    top = c.y(cov['max_coverage_count'] + 1.0)
    for i, xp in enumerate(cov['nozzle_positions_m']):
        colour = COLOURS[1] if i in cov['blocked_nozzle_indices'] else COLOURS[0]
        c.inner.append(f'<circle cx="{c.x(xp):.1f}" cy="{top:.1f}" r="3.2" fill="{colour}"/>')
    for p in positions:
        c.vline(p, COLOURS[3], DASHES[2], f'band {_n(p)} m', c.mt + 26)
    return c.render('spray')

# ------------------------------------------------------------------------------ tables
def _table(headers, rows, cls='', widths=None):
    head = ''.join(f'<th scope="col">{_e(h)}</th>' for h in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in row) + '</tr>' for row in rows)
    cols = ('<colgroup>' + ''.join(f'<col style="width:{w}">' for w in widths) + '</colgroup>'
            if widths else '')
    return (f'<div class="scroll"><table class="{cls}">{cols}<thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


# issue 88: plain names for the codes of the result file that label a row of the report (the
# standings in the words of the page, ``band_plain.STANDING_WORDS``; a test holds them equal)
STANDING_LABELS = {'CONSISTENT_LEADING': 'fits best', 'CONSISTENT': 'fits',
                   'WEAKENED': 'weakened', 'NOT_ASSESSABLE': 'cannot tell',
                   'CONTRADICTED': 'does not fit'}
VERDICT_LABELS = {'SUPPORTS': 'speaks for it', 'CONTRADICTS': 'speaks against it',
                  'NEUTRAL': 'neutral', 'NOT_OBSERVED': 'not observed'}


def _standing_badge(standing):
    return (f'<span class="badge {_e(standing.lower())}">'
            f'{_e(STANDING_LABELS.get(standing, _txt(standing)))}</span>')


def _reason(h):
    sup = [e['criterion'] for e in h['evidence'] if e['verdict'] == 'SUPPORTS']
    con = [e['criterion'] for e in h['evidence'] if e['verdict'] == 'CONTRADICTS']
    return (f'score {h["score"]}; supported by {", ".join(sup) or "nothing"}; '
            f'contradicted by {", ".join(con) or "nothing"}')


def _mp_shown(h):
    """model_prediction without the SPEC17 G12 block (rendered as its own table, v2 only)."""
    mp = h['model_prediction']
    if isinstance(mp, dict) and 'candidate_shell_buckling_pitch' in mp:
        return {k: v for k, v in mp.items() if k != 'candidate_shell_buckling_pitch'}
    return mp


def _candidate_pitch_table(h):
    """SPEC17 G12: the candidate tension-line pitch, a short table (candidate, not evidence)."""
    c = (h.get('model_prediction') or {}).get('candidate_shell_buckling_pitch') \
        if isinstance(h.get('model_prediction'), dict) else None
    if not isinstance(c, dict):
        return ''
    head = ('<p><strong>Candidate tension-line pitch (shell buckling of the wound lap or the '
            'strip on a roller; candidate, not evidence).</strong> ')
    if c.get('status') != 'CANDIDATE_NOT_ESTABLISHED':
        return head + _e(_txt(c.get('status'))) + '.</p>'
    rows = [[_e(r['where']), _f(r['radius_m'], 1e3, 4) + ' mm', _mm2(r['pitch_m'], 3)]
            for r in c['rows']]
    obs = c.get('observed_spacing_m')
    return (head + f'{_e(c["formula"])}. Published pitch 5-20 mm; '
            + (f'observed spacing {_mm2(obs, 3)}, inside the candidate range: '
               f'{"yes" if c.get("observed_inside_candidate_range") else "no"}. '
               if _ok(obs) else 'no spacing observed. ')
            + f'{_e(c["note"])}. {_e(c["how_to_test"])}</p>'
            + _table(['radius in the case', 'radius', 'candidate pitch'], rows))


def _loose_target_p(result, h):
    """Issue 95: on the profile / flatness cause, that the entered target has loose edges."""
    from . import band_width as bw
    n = bw.loose_edge_target_of(result.get('inputs'))
    if n is None or h.get('id') != 'profile_flatness_mismatch':
        return ''
    return f'<p>{_e(bw.LOOSE_TARGET_CAUSE.format(words=bw.loose_edge_words(n)))}</p>'


def _slip_range_p(e):
    """Issue 100: a spacing judged with a slip that is not reliable here, in the page's words."""
    if not e.get('slip_range'):
        return ''
    w = bsig.slip_range_words(e['slip_range'])
    return f'<br>{_e(w["seen"])} {_e(w["model"])}'


def _tie_break_p(h):
    """Issue 100: why a cause is listed before another with the same score, or ''."""
    t = bsig.tie_break_words(h.get('order_tie_break'))
    return f'<br><span class="small">{_e(t)}</span>' if t else ''


def _hypothesis_rows(result, family=None):
    """Hypothesis table; with ``family`` (v2) a family column, observed family first."""
    out = []
    hyps = result['hypotheses']
    if family is not None:
        hyps = sorted(hyps, key=lambda h: (h.get('family') != family, h['rank']))
    for h in hyps:
        ev_rows = [[_e(e['criterion']), _e(e['observed']) + _slip_range_p(e), _e(e['expected']),
                    f'<span class="v-{_e(e["verdict"].lower())}">'
                    f'{_e(VERDICT_LABELS.get(e["verdict"], _txt(e["verdict"])))}</span>',
                    _e(e['weight'] or '-'), _e(e['basis'])] for e in h['evidence']]
        t = h['tallies']
        details = (
            f'<details><summary>{_e(h["title"])}: evidence ({t["supports"]} supports, '
            f'{t["contradicts"]} contradicts, {t["neutral"]} neutral, {t["not_observed"]} not '
            'observed)</summary>'
            f'<p><strong>Mechanism.</strong> {_e(h["mechanism"])}</p>'
            + _table(('what is compared', 'observed', 'expected', 'reading', 'weight', 'basis'),
                     ev_rows, 'evidence fixed', ('16%', '31%', '26%', '11%', '8%', '8%'))
            + f'<p><strong>Model prediction.</strong> {_e(_val(_mp_shown(h)))}</p>'
            + (_candidate_pitch_table(h) if family is not None else '')
            + _loose_target_p(result, h)
            + f'<p><strong>Confirming test.</strong> {_e(h["confirming_test"])}</p>'
            f'<p><strong>What to change if this is the cause.</strong> {_e("; ".join(h["levers"]))}</p>'
            + (f'<p><strong>Which way to change it, as computed.</strong> '
               f'{_e("; ".join(h["computed_lever_directions"]))}</p>'
               if h.get('computed_lever_directions') else '')
            + '</details>')
        row = [str(h['rank']), f'<strong>{_e(h["title"])}</strong> (<code>{_e(h["id"])}</code>)'
               f'{_tie_break_p(h)}{details}',
               _standing_badge(h['standing']), str(h['score']),
               f'{t["support_points"]} / {t["contradiction_points"]}']
        if family is not None:
            row.insert(2, _e(h.get('family') or 'n/a'))
        out.append(row)
    if family is not None:
        return _table(('rank', 'cause, with its evidence', 'family', 'standing', 'score',
                       'points + / -'), out, 'hyp fixed', ('3.2rem', 'auto', '6.6rem', '11.5rem',
                                                           '3.8rem', '5.5rem'))
    return _table(('rank', 'cause, with its evidence', 'standing', 'score',
                   'points + / -'), out, 'hyp fixed', ('3.2rem', 'auto', '11.5rem', '3.8rem',
                                                       '5.5rem'))


CSS = ('body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;max-width:64rem;'
       'overflow-wrap:break-word;'
       'margin:1.5rem auto;padding:0 1rem;color:#172033;background:#fff}'
       'h1{font-size:1.6rem;margin-bottom:.2rem}h1,h2,h3{line-height:1.25}'
       'h2{font-size:1.25rem;margin-top:2rem}h3{font-size:1.05rem}'
       'section{border-top:1px solid #ccd3df;padding-top:.4rem}'
       '.warn{border:2px solid #b45309;background:#fff7ed;padding:.7rem 1rem;border-radius:6px}'
       '.lead{border-left:5px solid #0b62a4;background:#f1f6fc;padding:.6rem 1rem}'
       'table{border-collapse:collapse;width:100%;margin:.6rem 0;font-size:.88rem}'
       'th,td{border:1px solid #ccd3df;padding:.3rem .4rem;text-align:left;vertical-align:top;'
       'overflow-wrap:break-word}th{background:#f4f6fa}'
       'table.fixed{table-layout:fixed}table.fixed td{overflow-wrap:anywhere}'
       '.scroll{overflow-x:auto}'
       'table.num td{text-align:right}table.num td:first-child{text-align:left}'
       'details{margin:.3rem 0}summary{cursor:pointer;color:#17428c}'
       '.chart{width:100%;height:auto;max-width:760px;display:block;margin:.4rem 0}'
       '.tick{font-size:11px;fill:#374151}.axis{font-size:12.5px;fill:#111827}'
       '.key{font-size:11.5px;fill:#111827}.lab{font-size:11.5px;font-weight:600;'
       'paint-order:stroke;stroke:#fff;stroke-width:3px}'
       '.small{font-size:10px;fill:#4b5563;paint-order:stroke;stroke:#fff;stroke-width:2.5px}'
       '.note{font-size:.85rem;color:#4b5563}'
       '.badge{font-size:.78rem;padding:.05rem .35rem;border-radius:4px;white-space:nowrap;'
       'border:1px solid #9aa5b8}.consistent_leading{background:#dcfce7;border-color:#15803d}'
       '.contradicted{background:#fee2e2;border-color:#b91c1c}.consistent{background:#ecfeff}'
       '.weakened{background:#fef9c3}.not_assessable{background:#f3f4f6}'
       '.v-supports{color:#15803d;font-weight:600}.v-contradicts{color:#b91c1c;font-weight:600}'
       '.v-not_observed{color:#6b7280}code{font-size:.85em}'
       'table.hyp{min-width:46rem}table.evidence{min-width:38rem}'
       '@media print{details{display:block}summary{display:none}}')


# ------------------------------------------------------------------------------ phase-2 helpers
# Lengthwise-band (case schema v2) sections. Every value is read from the result dict; the
# keys of the engine's follow-up work (tension-release states and thresholds) are used when
# present and the column / line is omitted when absent.
V1_SCHEMA = 'physicroll.band_case.v1'
BAD_STATES = ('NOT_SUPPLIED', 'FAILED', 'NOT_ASSESSABLE')
CSS2 = ('.wide{overflow-x:auto;margin:.4rem 0}.wide .chart{min-width:600px;max-width:none;'
        'margin:0}.state{color:#4b5563;font-style:italic}'
        '.family{border-left:5px solid #7e22ce;background:#faf5ff;padding:.6rem 1rem;'
        'margin:.8rem 0}.family p{margin:.3rem 0}'
        '.divider{border-top:3px double #9aa5b8;margin-top:2.5rem}'
        '.match{color:#15803d;font-weight:600}.miss{color:#6b7280}'
        'table.num td{white-space:nowrap}table.num td:first-child,table.wrapall td,'
        'table.num td .wrap{white-space:normal}table.num td:first-child{min-width:7rem}'
        '.legend{font-size:.85rem;color:#374151;margin:.2rem 0 .6rem}')
C_ACT, C_HEALTHY = '#c2410c', '#374151'
C_RIGID, C_COMP, C_FB = '#a16207', '#7e22ce', '#0b62a4'
C_THR, C_OBS, C_BLOCK, C_EVENT = '#15803d', '#111827', '#b91c1c', '#0e7490'
SOURCE_NAMES = {'steady_stripes': 'steady model stripe (peak)',
                'blocked_or_low_level_nozzles': 'blocked / low-level nozzle',
                'event_nozzles': 'cooling-zone event nozzle',
                'event_stripe_peaks': 'cooling-zone event stripe peak',
                'incoming_ridges': 'incoming ridge',
                'two_tone': 'two-tone edge of a previous (narrower) strip'}
# SPEC29 package 9: the spacing check of a header of mixed spacing (band_width.real_spacing_match)
MIXED_SPACING_STATUSES = ('MATCHES_REAL_NOZZLE_DISTANCE', 'DOES_NOT_MATCH_REAL_NOZZLE_DISTANCE',
                          'NOT_COMPARABLE_MIXED_SPACING')
PITCH_NAMES = {'nozzle_pitch_m': 'nozzle pitch', 'cooling_zone_pitch_m': 'cooling-zone pitch',
               'grinding_feed_pitch_m': 'grinding feed pitch',
               'trough_wavelength_entry_span_m': 'trough wavelength, entry span',
               'trough_wavelength_exit_span_m': 'trough wavelength, exit span'}


def attenuation_text(lp):
    """The band the foil gauge loop reduces (``foil_gauge_control.loop``), one phrase per
    outcome: an edge, no amplification anywhere in the scan, or an edge below the scan not
    found."""
    a = lp.get('attenuates_below_hz')
    if _ok(a):
        return f'disturbances are reduced below {_f(a, digits=3)} Hz'
    if lp.get('attenuation_edge_below_scan_start'):
        return ('the frequency below which disturbances are reduced was not found (it lies '
                'below the scan)')
    from . import foil_gauge
    top = foil_gauge.scan_frequencies()[-1] / (2 * math.pi)
    return ('the loop does not amplify a disturbance at any frequency of the scan (up to '
            f'{_f(top, digits=3)} Hz): it reduces or keeps every one')


def fall_below_text(r):
    """When the hottest point of the coil falls below a limit, one phrase per outcome of
    ``width.coil_temperature.limit_rows[*].time_to_fall_below_status``."""
    t, st = r.get('time_to_fall_below_s'), r.get('time_to_fall_below_status')
    if st in ('COIL_WARMS_NOT_COOLS', 'AT_AMBIENT_ALREADY'):
        return r.get('reason') or 'the coil does not cool: no time to fall below'
    if _ok(t) and (st in (None, 'FOUND') or t > 0):
        return f'falls below after {_f(t / 3600, digits=3)} h'
    if st == 'BELOW_AT_WINDING' or (_ok(t) and t == 0):
        return 'already below at winding'
    if st == 'LIMIT_BELOW_AMBIENT':
        return ('the limit is below the surrounding temperature, so the coil never gets '
                'there')
    hold = r.get('longest_hold_time_s')
    return ('not reached within the longest hold time entered'
            + (f' ({_f(hold / 3600, digits=3)} h)' if _ok(hold) else ''))


def gauge_pitch_sentence(tg):
    """The shortest resolvable pitch of ``measurement.thickness_gauge`` in words, one sentence
    per outcome (``shortest_resolvable_pitch_status`` and ``_limited_by``; a result without the
    status is read as before)."""
    sp = tg.get('shortest_resolvable_pitch_m')
    st = tg.get('shortest_resolvable_pitch_status')
    hi = tg.get('shortest_resolvable_pitch_search_upper_m') or 10.0
    if _ok(sp):
        if tg.get('shortest_resolvable_pitch_limited_by') == 'sampling':
            return (f'Shortest pitch it shows at the operating speed: {_mm2(sp, 3)}, set by the '
                    'sample interval (a shorter pitch is aliased; the spot and time constant '
                    'alone would keep half down to '
                    f'{_mm2(tg.get("shortest_resolvable_pitch_gain_limit_m"), 3)}).'
                    if _ok(tg.get('shortest_resolvable_pitch_gain_limit_m')) else
                    f'Shortest pitch it shows at the operating speed: {_mm2(sp, 3)}, set by the '
                    'sample interval (a shorter pitch is aliased).')
        return (f'Shortest pitch it keeps at least half of at the operating speed: '
                f'{_mm2(sp, 3)}.')
    if st == 'NONE_IN_SEARCH_RANGE' and \
            tg.get('shortest_resolvable_pitch_limited_by') == 'sampling':
        return (f'No pitch up to {_f(hi, 1, 3)} m is shown at the operating speed: the sample '
                'interval aliases every one of them.')
    return (f'No pitch up to {_f(hi, 1, 3)} m is kept at half its amplitude at the operating '
            'speed.')


def _ok(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _f(v, scale=1.0, digits=3, unit=''):
    """Finite-safe number with an optional display scale (labelled by ``unit``)."""
    if not _ok(v):
        return 'n/a'
    x = v * scale
    text = f'{x:.{digits}g}'
    if text in ('-0', '-0.0'):
        text = '0'
    return text + (f' {unit}' if unit else '')


def _um(v, d=3):
    return _f(v, 1e6, d, 'µm')


def _onset_um(x, key, d=3):
    """An onset height, or the feedback model's domain limit that ended its search (never
    shown as an onset)."""
    v = x.get(key)
    dl = x.get(key[:-2] + '_domain_limit_m')
    if not _ok(v) and _ok(dl):
        return f'not reached before the feedback model\'s domain limit (about {_um(dl, d)})'
    return _um(v, d)


def _mm2(v, d=3):
    return _f(v, 1e3, d, 'mm')


def _mpa(v, d=3):
    return _f(v, 1e-6, d, 'MPa')


def _txt(code):
    """State code in plain words (escaped)."""
    return 'n/a' if not code else _e(str(code).lower().replace('_', ' '))


SHORT_STATES = {'MANIFEST_BUCKLE': 'buckled in the mill',
                'LATENT_UNDER_TENSION': 'hidden under mill tension',
                'MANIFEST_AFTER_TENSION_RELEASE': 'visible after tension release',
                'FLAT_AFTER_TENSION_RELEASE': 'flat after tension release',
                'BELOW_REPORTING_THRESHOLD': 'below the reporting threshold'}
VISIBLE_BASIS = {'in_mill_manifest': 'band buckled in the mill',
                 'manifest_after_tension_release': 'band visible only after tension release',
                 'above_reporting_threshold_only': 'above the 2 I-unit reporting threshold only'}
FLAT_AXIS = 'linear'


def _states(in_mill, released=None):
    """The two band states in plain words (escaped)."""
    text = _short(in_mill)
    return text + (f'; {_short(released)}' if released else '')


def _util(v):
    """Buckling utilisation: only values below 1 are meaningful magnitudes."""
    if not _ok(v):
        return 'n/a'
    return '≥ 1' if v >= 1 else f'{v:.2g}'


def _fb_profile_key(st):
    """Linear-feedback I-unit profile when present (the saturated one jumps at band edges)."""
    return 'i_units_linear_feedback' if st.get('i_units_linear_feedback') else \
        'i_units_with_feedback'


def _short(code):
    """Short chart label for a band state (escaped)."""
    return _e(SHORT_STATES.get(code, str(code or 'n/a').lower().replace('_', ' ')))


def _get(d, *path):
    for k in path:
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int) and -len(d) <= k < len(d):
            d = d[k]
        else:
            return None
    return d


def _bad(sec):
    """State line for an absent / not-supplied / failed / not-assessable section, else ''."""
    if sec is None:
        return 'not computed: the inputs it needs are absent'
    if not isinstance(sec, dict):
        return ''
    st = sec.get('status')
    if sec.get('not_supplied') or st == 'NOT_SUPPLIED':
        return 'not supplied: ' + str(sec.get('reason', 'no reason given'))
    if st == 'FAILED':
        return 'failed: ' + str(sec.get('error', sec.get('reason', 'no error text')))
    if st == 'NOT_ASSESSABLE':
        return 'not assessable: ' + str(sec.get('reason', 'no reason given'))
    return ''


def _state_p(text):
    return f'<p class="state">{_e(text)}</p>'


def _ul(items):
    items = [x for x in items if x]
    return '<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>' if items else ''


def _wide(svg):
    return f'<div class="wide">{svg}</div>'


def _key2(entries, x0=ML, width=W):
    """Key rows like ``_Chart._key`` plus marker shapes (cross, triangle, diamond, band)."""
    parts, x, y, rows = [], x0, 16, 1
    for label, colour, dash, kind in entries:
        wdt = 34 + 6.3 * len(label)
        if x + wdt > width - MR and x > x0:
            x, y, rows = x0, y + 15, rows + 1
        cx, cy = x + 11, y - 4
        if kind == 'cross':
            parts.append(_cross(cx, cy, colour))
        elif kind == 'tri':
            parts.append(_tri(cx, cy, colour))
        elif kind == 'diamond':
            parts.append(_diamond(cx, cy, colour))
        elif kind == 'dot':
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="{colour}" '
                         'stroke="#111" stroke-width="0.6"/>')
        elif kind == 'hollow':
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="#fff" stroke="#374151" '
                         'stroke-width="2"/>')
        elif kind == 'square':
            parts.append(f'<rect x="{cx - 5}" y="{cy - 5}" width="10" height="10" '
                         f'fill="{colour}" stroke="#111" stroke-width="0.6"/>')
        elif kind == 'band':
            parts.append(f'<rect x="{x}" y="{y - 10}" width="22" height="12" fill="{colour}" '
                         'stroke="#9aa5b8"/>')
        else:
            sw = 3.4 if kind == 'thick' else 2.4
            parts.append(f'<line x1="{x}" y1="{cy}" x2="{x + 22}" y2="{cy}" stroke="{colour}" '
                         f'stroke-width="{sw}" stroke-dasharray="{dash}"/>')
        parts.append(f'<text x="{x + 27}" y="{y}" class="key">{_e(label)}</text>')
        x += wdt
    return parts, rows


def _cross(x, y, colour, r=5):
    return (f'<path d="M{x - r:.1f} {y - r:.1f} L{x + r:.1f} {y + r:.1f} M{x - r:.1f} '
            f'{y + r:.1f} L{x + r:.1f} {y - r:.1f}" stroke="{colour}" stroke-width="2.4"/>')


def _tri(x, y, colour, r=5.5):
    return (f'<path d="M{x:.1f} {y - r:.1f} L{x + r:.1f} {y + r * 0.8:.1f} '
            f'L{x - r:.1f} {y + r * 0.8:.1f} Z" fill="{colour}" stroke="#111" '
            'stroke-width="0.6"/>')


def _diamond(x, y, colour, r=6):
    return (f'<path d="M{x:.1f} {y - r:.1f} L{x + r:.1f} {y:.1f} L{x:.1f} {y + r:.1f} '
            f'L{x - r:.1f} {y:.1f} Z" fill="{colour}" stroke="#fff" stroke-width="1"/>')


class _Chart2(_Chart):
    """``_Chart`` with the extended key markers of ``_key2``."""
    _key = staticmethod(_key2)


class _SymLog:
    """Signed-log axis: f(v) = sign(v) log10(1 + |v|/c), so small thresholds and large peaks
    share one axis (I-units). Ticks at 0 and signed decades."""

    def __init__(self, lo, hi, p0, p1, c=1.0):
        self.c, self.p0, self.p1 = c, p0, p1
        self.lo, self.hi = min(lo, 0.0), max(hi, 0.0)
        if self.hi - self.lo <= 0:
            self.hi = 1.0
        self.a, self.b = self._f(self.lo), self._f(self.hi)

    def _f(self, v):
        return math.copysign(math.log10(1 + abs(v) / self.c), v)

    def __call__(self, v):
        return self.p0 + (self._f(v) - self.a) / (self.b - self.a) * (self.p1 - self.p0)

    def ticks(self):
        top = max(abs(self.lo), abs(self.hi))
        dec = [10.0 ** k for k in range(0, 9) if 10.0 ** k <= top * (1 + 1e-9)]
        if len(dec) >= 3:
            dec = dec[1:]
        elif len(dec) < 2:
            dec = [v for v in (0.5, 1.0, 2.0, 5.0) if v <= top] or [top]
        out = [0.0]
        for v in dec:
            if v <= self.hi * (1 + 1e-9):
                out.append(v)
            if -v >= self.lo * (1 + 1e-9):
                out.append(-v)
        return sorted(out)


def _place_labels(items, y_rows, char_w=6.4, x_lo=ML, x_hi=W - MR):
    """Greedy label rows: items (x, text) -> list of (x, y, anchor, text) without overlap."""
    placed, out = [], []
    for x, text in sorted(items, key=lambda t: t[0]):
        w = char_w * len(text) + 6
        anchor, a = 'middle', x - w / 2
        if a < x_lo:
            anchor, a = 'start', x_lo + 1
        elif a + w > x_hi:
            anchor, a = 'end', x_hi - 1 - w
        for y in y_rows:
            if all(not (a < b1 and b0 < a + w) for (b0, b1, yy) in placed if yy == y):
                placed.append((a, a + w, y))
                tx = {'middle': x, 'start': a, 'end': a + w}[anchor]
                out.append((tx, y, anchor, text))
                break
    return out


def _pts(xs, ys, fx, fy):
    return ' '.join(f'{fx(a):.1f},{fy(b):.1f}' for a, b in zip(xs, ys) if _ok(a) and _ok(b))


# ------------------------------------------------------------------------------ across the width
def _width_chart(r):
    w = r['width']
    ts, st = w['thermal_steady'], _get(w, 'shape', 'steady')
    obs = [p for p in (_get(r, 'inputs', 'observation', 'band_positions_across_width_m') or [])
           if _ok(p)]
    z = ts['z_m']
    barrel = w.get('barrel_length_m')
    if not _ok(barrel):
        barrel = _get(r, 'inputs', 'width_model', 'roll', 'barrel_length_m')
    if not _ok(barrel):
        barrel = z[-1] + (z[-1] - z[-2]) / 2 if len(z) > 1 else z[-1]
    shape_ok = isinstance(st, dict) and not _bad(st) and st.get('z_m')
    levels = st.get('levels', {}) if shape_ok else {}
    nl = ts.get('nozzle_levels') or []
    npos = ts.get('nozzle_positions_m') or []
    events = _get(w, 'thermal_events', 'events') or []
    ev_noz = {}
    for k, e in enumerate(events):
        for i in e.get('nozzle_indices') or []:
            ev_noz.setdefault(i, []).append(k + 1)
    low = [i for i, lv in enumerate(nl) if _ok(lv) and lv < 1.0]
    key = [('roll radius growth, actual header', C_ACT, '', 'line'),
           ('healthy header (all nozzles at level 1)', C_HEALTHY, '7 4', 'line'),
           ('strip extent', '#e9eef6', '', 'band'),
           ('nozzle', '#6b7280', '', 'line')]
    if low:
        key.append(('blocked / low-level nozzle', C_BLOCK, '', 'cross'))
    if ev_noz:
        key.append(('cooling-zone event nozzle', C_EVENT, '', 'tri'))
    if obs:
        key.append(('observed band position', C_OBS, '6 3', 'diamond'))
    if shape_ok:
        if st.get('i_units_rigid') is not None:
            key.append(('flatness, rigid roll (upper bound)', C_RIGID, '2 3', 'line'))
        key += [('compliance only (bound)', C_COMP, '9 3 2 3', 'line'),
                ('with exit-tension feedback' + (', linear (unsaturated)'
                                                  if _fb_profile_key(st) ==
                                                  'i_units_linear_feedback' else ''),
                 C_FB, '', 'thick'),
                (f'reporting threshold ±{_f(st.get("reporting_threshold_i_units"))} I',
                 C_THR, '4 2', 'line')]
    key_parts, rows = _key2(key)
    top0 = 14 + 15 * rows + 8
    lab_rows = (top0 + 12, top0 + 26) if obs else ()
    t1 = top0 + (32 if obs else 6)          # upper panel top
    b1 = t1 + 180                           # upper panel bottom
    nz = b1 + 22                            # nozzle row
    t2 = nz + 34 if shape_ok else nz
    b2 = t2 + 230 if shape_ok else nz
    height = b2 + MB + (0 if shape_ok else 10)
    sx = _Axis(0.0, barrel, ML, W - MR)
    g_act = [v * 1e6 for v in ts['radius_growth_m']]
    g_h = [v * 1e6 for v in ts.get('healthy_radius_growth_m') or []]
    vals = [v for v in g_act + g_h if _ok(v)]
    lo, hi = min(vals), max(vals)
    pad = 0.08 * (hi - lo or 1.0)
    sy = _Axis(lo - pad, hi + pad * 2.5, b1, t1)
    p = [f'<svg viewBox="0 0 {W} {height}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="across the width"><title>Roll radius growth and strip '
         'flatness across the width, with observed band positions</title>']
    s0, s1 = ts.get('strip_start_m'), ts.get('strip_end_m')
    panels = [(t1, b1)] + ([(t2, b2)] if shape_ok else [])
    for (ta, tb) in panels:
        p.append(f'<rect x="{ML}" y="{ta}" width="{W - ML - MR}" height="{tb - ta}" '
                 'fill="#fbfcfe" stroke="#9aa5b8"/>')
        if _ok(s0) and _ok(s1):
            p.append(f'<rect x="{sx(s0):.1f}" y="{ta}" width="{sx(s1) - sx(s0):.1f}" '
                     f'height="{tb - ta}" fill="#e9eef6"/>')
        for v in sx.ticks():
            p.append(f'<line x1="{sx(v):.1f}" y1="{ta}" x2="{sx(v):.1f}" y2="{tb}" '
                     'stroke="#d8dee8"/>')
    for v in sy.ticks():
        p.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        p.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    cy = (t1 + b1) / 2
    p.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">radius growth [µm]</text>')
    if g_h:
        p.append(f'<polyline points="{_pts(z, g_h, sx, sy)}" fill="none" stroke="{C_HEALTHY}" '
                 'stroke-width="1.8" stroke-dasharray="7 4"/>')
    p.append(f'<polyline points="{_pts(z, g_act, sx, sy)}" fill="none" stroke="{C_ACT}" '
             'stroke-width="2.4"/>')
    if _ok(s0) and _ok(s1):
        p.append(f'<text x="{sx(s0) + 4:.1f}" y="{b1 - 6}" class="small">strip '
                 f'{_e(_f(s0))}–{_e(_f(s1))} m</text>')
    # model stripes: peak annotated
    for sp in ts.get('stripes') or []:
        x = sp.get('peak_position_m')
        if not _ok(x):
            continue
        k = min(range(len(z)), key=lambda i: abs(z[i] - x))
        py = sy(g_act[k])
        p.append(f'<circle cx="{sx(x):.1f}" cy="{py:.1f}" r="3.5" fill="{C_ACT}"/>')
        txt = f'model stripe {"+" if (sp.get("peak_deviation_m") or 0) > 0 else ""}' \
              f'{_um(sp.get("peak_deviation_m"))} at {_f(x, 1, 4)} m'
        anchor = 'start' if sx(x) < W / 2 else 'end'
        dx = 7 if anchor == 'start' else -7
        p.append(f'<text x="{sx(x) + dx:.1f}" y="{max(py - 6, t1 + 12):.1f}" '
                 f'text-anchor="{anchor}" class="lab" fill="{C_ACT}">{_e(txt)}</text>')
    # nozzle row
    p.append(f'<text x="{ML - 6}" y="{nz + 4}" text-anchor="end" class="tick">nozzles</text>')
    p.append(f'<line x1="{ML}" y1="{nz}" x2="{W - MR}" y2="{nz}" stroke="#cbd2dc"/>')
    marks = []
    for i, x in enumerate(npos):
        if not _ok(x):
            continue
        px = sx(x)
        p.append(f'<line x1="{px:.1f}" y1="{nz - 4}" x2="{px:.1f}" y2="{nz + 4}" '
                 'stroke="#6b7280" stroke-width="1.4"/>')
        if i in low:
            p.append(_cross(px, nz - 10, C_BLOCK))
            lv = nl[i]
            marks.append((px, f'#{i} {"off" if lv == 0 else "level " + _f(lv)}'))
        if i in ev_noz:
            p.append(_tri(px, nz + 11, C_EVENT))
    for tx, ty, anc, text in _place_labels(marks, (nz - 17, nz - 30)):
        p.append(f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anc}" class="lab" '
                 f'fill="{C_BLOCK}">{_e(text)}</text>')
    ev_lab = []
    for k, e in enumerate(events):
        xs_ = [x for x in e.get('nozzle_positions_m') or [] if _ok(x)]
        if xs_:
            ev_lab.append((sx(sum(xs_) / len(xs_)), f'event {k + 1}'))
    for tx, ty, anc, text in _place_labels(ev_lab, (nz + 29,)):
        p.append(f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anc}" class="lab" '
                 f'fill="{C_EVENT}">{_e(text)}</text>')
    # lower panel: flatness at three levels
    if shape_ok:
        sz = st['z_m']
        fb_key = _fb_profile_key(st)
        series = [('i_units_rigid', C_RIGID, '2 3', 1.1), ('i_units_compliance_only', C_COMP,
                                                          '9 3 2 3', 1.2),
                  (fb_key, C_FB, '', 3.0)]
        thr = st.get('reporting_threshold_i_units')
        if FLAT_AXIS == 'linear':
            fbv = [v for v in st.get(fb_key) or [] if _ok(v)] + [thr or 1.0, -(thr or 1.0)]
            span = max(fbv) - min(fbv)
            yy = _Axis(min(fbv) - 0.3 * span, max(fbv) + 0.45 * span, b2, t2)
        else:
            allv = [v for k, *_ in series for v in st.get(k) or [] if _ok(v)]
            yy = _SymLog(min(allv + [-(thr or 1.0)]) * 6, max(allv + [thr or 1.0]) * 6, b2, t2)
        for v in yy.ticks():
            p.append(f'<line x1="{ML}" y1="{yy(v):.1f}" x2="{W - MR}" y2="{yy(v):.1f}" '
                     f'stroke="{"#111" if v == 0 else "#d8dee8"}" '
                     f'stroke-width="{1 if v == 0 else 0.8}"/>')
            p.append(f'<text x="{ML - 6}" y="{yy(v) + 4:.1f}" text-anchor="end" class="tick">'
                     f'{_e(_tick_label(v))}</text>')
        cy2 = (t2 + b2) / 2
        p.append(f'<text x="14" y="{cy2:.1f}" text-anchor="middle" transform="rotate(-90 14 '
                 f'{cy2:.1f})" class="axis">flatness [I] '
                 f'({"+ long" if FLAT_AXIS == "linear" else "signed log; + long"})</text>')
        p.append(f'<clipPath id="clip-wlow"><rect x="{ML}" y="{t2}" width="{W - ML - MR}" '
                 f'height="{b2 - t2}"/></clipPath><g clip-path="url(#clip-wlow)">')
        if _ok(thr):
            for v in (thr, -thr):
                p.append(f'<line x1="{ML}" y1="{yy(v):.1f}" x2="{W - MR}" y2="{yy(v):.1f}" '
                         f'stroke="{C_THR}" stroke-width="1.3" stroke-dasharray="4 2"/>')
        for k, colour, dash, wdt in series:
            ys = st.get(k) or []
            if ys:
                p.append(f'<polyline points="{_pts(sz, ys, sx, yy)}" fill="none" '
                         f'stroke="{colour}" stroke-width="{wdt}" stroke-dasharray="{dash}" '
                         'stroke-linejoin="round"/>')
        p.append('</g>')
        fb = (levels.get('with_feedback') or {}).get('bands') or []
        up, dn = [], []
        for b in fb:
            x = b.get('center_m')
            if not _ok(x):
                continue
            t = _short(b.get('state'))
            if b.get('state_after_tension_release'):
                t += f' · {_short(b.get("state_after_tension_release"))}'
            pk = b.get('peak_i_units')
            (up if (pk or 0) >= 0 else dn).append((sx(x), t))
        for items, rows_y in ((up, (t2 + 15, t2 + 29)), (dn, (b2 - 7, b2 - 21))):
            for tx, ty, anc, text in _place_labels(items, rows_y, char_w=6.0):
                p.append(f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anc}" class="lab" '
                         f'fill="{C_FB}">{text}</text>')
    # observed band positions across both panels
    labs = _place_labels([(sx(x), f'observed {_f(x, 1, 4)} m') for x in obs], lab_rows) \
        if obs else []
    for x in obs:
        px = sx(x)
        p.append(f'<line x1="{px:.1f}" y1="{t1}" x2="{px:.1f}" y2="{b2 if shape_ok else b1}" '
                 f'stroke="{C_OBS}" stroke-width="1.6" stroke-dasharray="6 3"/>')
        p.append(_diamond(px, t1, C_OBS, 6.5))
    for tx, ty, anc, text in labs:
        p.append(f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anc}" class="lab" '
                 f'fill="{C_OBS}">{_e(text)}</text>')
    xb = b2 if shape_ok else nz + 30
    for v in sx.ticks():
        p.append(f'<text x="{sx(v):.1f}" y="{xb + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    p.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{xb + 36}" text-anchor="middle" '
             'class="axis">position along the roll barrel [m] (to scale; same axis for both '
             'panels)</text>')
    return ''.join(p + key_parts + ['</svg>'])


def _stripe_table(w):
    rows_src = _get(w, 'shape', 'steady_stripe_table') or []
    st = _get(w, 'shape', 'steady')
    if not rows_src and isinstance(st, dict) and _bad(st):
        # SPEC9 9.1: stripes exist (thermal) but the shape chain is not assessable
        stripes = _get(w, 'thermal_steady', 'stripes') or []
        listed = ', '.join(f'{_f(x.get("peak_position_m"), 1, 4)} m '
                           f'({_um(x.get("peak_deviation_m"))})' for x in stripes)
        return ('<p>Steady radius stripes: ' + (_e(listed) if listed else 'none') + '. Their '
                'flatness, band states and onset heights are '
                + _e(_bad(st)) + '.</p>')
    if not rows_src:
        return '<p>No steady stripe above the stripe threshold.</p>'
    has = lambda k: any(k in x for x in rows_src)  # noqa: E731
    head = ['position', 'peak radius growth', 'half-peak width', 'rigid [I] (bound)',
            'compliance only [I] (bound)', 'with feedback [I]', 'in the mill',
            'after tension release', 'buckling utilisation, mill / released',
            'stripe height for a band: in the mill']
    if has('released_onset_peak_height_m'):
        head.append('after tension release')
    if has('reporting_onset_peak_height_m'):
        head.append('to reach 2 I-units')
    out = []
    for x in rows_src:
        fb = x.get('with_feedback') or {}
        rel = _onset_um(x, 'released_onset_peak_height_m')
        if x.get('released_onset_limited_by_reporting_threshold'):
            rel += ' (upper bound: limited by the reporting threshold)'
        row = [_f(x.get('position_m'), 1, 4, 'm'), _um(x.get('peak_radius_deviation_m')),
               _mm2(x.get('width_at_half_peak_m')),
               _f(_get(x, 'rigid', 'peak_i_units'), digits=4),
               _f(_get(x, 'compliance_only', 'peak_i_units'), digits=4),
               '<strong>' + _f(fb.get('peak_i_units'), digits=4) + '</strong>'
               + (' (saturated: indicative only)' if fb.get('saturated') else ''),
               _short(fb.get('state')),
               _short(fb.get('state_after_tension_release'))
               if fb.get('state_after_tension_release') else 'n/a',
               f'{_util(fb.get("buckling_utilisation"))} / '
               f'{_util(fb.get("released_buckling_utilisation"))}',
               _onset_um(x, 'manifest_onset_peak_height_m')]
        if has('released_onset_peak_height_m'):
            row.append(rel)
        if has('reporting_onset_peak_height_m'):
            row.append(_um(x.get('reporting_onset_peak_height_m')))
        out.append(row)
    return (_table(head, out, 'num wrapall')
            + '<p class="note">Buckling utilisation = compression / buckling stress of the band; '
              'it is shown only below 1, because once a band buckles the saturation of the '
              'feedback inflates the number and it is no longer a meaningful magnitude.</p>')


def _shape_notes(st):
    """Saturated bands (indicative peak) and the whole-sheet after-release indicator."""
    out = []
    fbl = _get(st, 'levels', 'with_feedback') or {}
    sat = [b for b in fbl.get('bands') or [] if b.get('saturated')]
    sb = fbl.get('saturated_bands') or []
    for k, b in enumerate(sat):
        lin = b.get('linear_feedback_peak_i_units')
        out.append(f'Band {_f(b.get("start_m"), 1, 4)}–{_f(b.get("end_m"), 1, 4)} m is slack '
                   'in the mill, so the exit-tension feedback saturates there: saturated peak '
                   f'{_f(b.get("peak_i_units"), digits=3)} I-units (indicative only; the '
                   f'linear-feedback peak plotted is {_f(lin, digits=3)} I-units'
                   + (f', scale factor {_f(sb[k].get("scale_factor"), digits=3)}'
                      if k < len(sb) else '') + ').')
    if st.get('released_global_status'):
        out.append('Whole-sheet indicator after tension release (upper-bound indicator only, '
                   'not charted): ' + _txt(st.get('released_global_status'))
                   + f', utilisation {_util(st.get("released_global_max_utilisation"))}.')
    if st.get('released_status'):
        out.append(f'Bands after tension release: {_txt(st.get("released_status"))}'
                   + (f' ({_f(st.get("manifest_after_release_band_count"))} band(s))'
                      if st.get('manifest_after_release_band_count') is not None else '')
                   + '.')
    return ''.join(f'<p class="note">{x}</p>' for x in out)


def _ripple_line(w):
    rp = _get(w, 'shape', 'nozzle_pattern_ripple')
    if rp is None:
        return '<p>Nozzle-pattern ripple: none (no ripple between nozzles).</p>'
    if _bad(rp):
        return _state_p('Nozzle-pattern ripple ' + _bad(rp))
    return ('<p><strong>Nozzle-pattern ripple</strong> (the regular fan-overlap pattern, not a '
            f'fault): peak-to-peak {_um(rp.get("peak_to_peak_m"))} radius; '
            + (f'{_f(rp.get("linear_feedback_peak_i_units"))} I-units with the linear '
               'exit-tension feedback '
               if _ok(rp.get('linear_feedback_peak_i_units')) else
               f'{_f(rp.get("feedback_peak_i_units"))} I-units with the exit-tension feedback ')
            + f'({_f(rp.get("compliance_only_peak_i_units"))} compliance only, '
            f'{_f(rp.get("rigid_transfer_bound_i_units"))} rigid bound); '
            f'{_f(rp.get("band_count_with_feedback"))} bands; status '
            f'{_txt(rp.get("status"))}.</p>')


def _match_tables(pos):
    obs = pos.get('observed_positions_m') or []
    pred = pos.get('predicted_positions_m') or {}
    pm = pos.get('position_matches') or {}
    out = [f'<p>Observed positions {_e(", ".join(_f(x, 1, 4) for x in obs) or "none")} m; '
           f'match tolerance {_mm2(pos.get("tolerance_m"))} '
           f'({_e(pos.get("tolerance_basis") or "basis not given")}).</p>']
    if obs and pm:
        found = {i: [] for i in range(len(obs))}
        for name, m in pm.items():
            for j, row in enumerate(m.get('matches') or []):
                if row.get('matched') and j in found:
                    found[j].append(f'{SOURCE_NAMES.get(name, name.replace("_", " "))} '
                                    f'({_f(row.get("nearest_predicted_position_m"), 1, 4)} m)')
        items = [f'<strong>{_f(x, 1, 4)} m</strong>: '
                 + (_e('; '.join(found[i])) if found[i]
                    else '<span class="miss">no predicted source within tolerance</span>')
                 for i, x in enumerate(obs)]
        out.append('<h3>Which predicted source each observed band matches</h3>' + _ul(items))
        rows = []
        for name, plist in pred.items():
            m = pm.get(name) or {}
            cells = []
            for row in m.get('matches') or []:
                d = row.get('distance_m')
                if row.get('matched'):
                    cells.append(f'<span class="match">match</span> '
                                 f'{_f(row.get("nearest_predicted_position_m"), 1, 4)} m '
                                 f'(Δ {_mm2(d, 2)})')
                elif _ok(d):
                    cells.append(f'<span class="miss">nearest '
                                 f'{_f(row.get("nearest_predicted_position_m"), 1, 4)} m '
                                 f'(Δ {_mm2(d, 3)})</span>')
                else:
                    cells.append('<span class="miss">nothing predicted</span>')
            cells += [''] * (len(obs) - len(cells))
            rows.append([_e(SOURCE_NAMES.get(name, name.replace('_', ' '))),
                         _e(', '.join(_f(x, 1, 4) for x in plist) or 'none')] + cells[:len(obs)]
                        + [_txt(m.get('status'))])
        out.append(_table(['predicted source', 'predicted positions [m]']
                          + [f'observed {_f(x, 1, 4)} m' for x in obs] + ['status'], rows))
    elif not obs:
        out.append('<p>No observed band positions supplied: positions not matched.</p>')
    gaps = pos.get('observed_gaps_m')
    sa = pos.get('spacing_analysis')
    sm = pos.get('spacing_matches') or {}
    if gaps:
        line = (f'Gaps between bands: {_e(", ".join(_mm2(g, 4) for g in gaps))} '
                f'({_e(pos.get("observed_gaps_basis") or "")})')
        if isinstance(sa, dict):
            line += (f'; mean {_mm2(sa.get("mean_gap_m"), 4)}, coefficient of variation '
                     f'{_f(sa.get("coefficient_of_variation"), digits=2)}: '
                     f'{_txt(sa.get("status"))}')
        out.append(f'<h3>Which pitch the gaps are multiples of</h3><p>{line}.</p>')
        rows, notes = [], []
        pitches = pos.get('pitches_m') or {}
        for name, m in sm.items():
            pname = PITCH_NAMES.get(name, name.replace('_', ' '))
            if not isinstance(m, dict):
                continue
            if m.get('status') in MIXED_SPACING_STATUSES:      # SPEC29 package 9
                if m['status'] == 'NOT_COMPARABLE_MIXED_SPACING':
                    notes.append('The nozzles are not all the same distance apart: a band '
                                 'spacing alone is not compared with them (enter the band '
                                 'positions to compare each gap with the real nozzles).')
                    continue
                cells = []
                for g in m.get('gaps') or []:
                    txt = (f'real nozzle distance {_mm2(g.get("real_nozzle_distance_m"), 4)} '
                           f'(Δ {_mm2(g.get("difference_m"), 2)})')
                    cells.append(f'<span class="match">{_e(txt)}</span>' if g.get('matches')
                                 else f'<span class="miss">no ({_e(txt)})</span>')
                cells += [''] * (len(gaps) - len(cells))
                rows.append([_e('nozzle positions (not all the same distance apart)'),
                             'real distances'] + cells[:len(gaps)] + [_txt(m.get('status'))])
                continue
            if 'gaps' not in m:
                if str(m.get('status', '')).startswith('NOT_COMPARABLE'):
                    notes.append(f'The {_e(pname)} ({_mm2(m.get("candidate_pitch_m"), 4)}) is '
                                 'not compared: the smallest gap is '
                                 f'{_f(m.get("min_gap_in_pitches"), digits=3)} pitches, beyond '
                                 'the 8 pitches over which a multiple can be told apart.')
                else:
                    notes.append(f'{_e(pname)}: {_txt(m.get("status"))}.')
                continue
            cells = []
            for g in m.get('gaps') or []:
                dev = g.get('deviation_in_pitches')
                txt = (f'{_f(g.get("nearest_multiple"))} × ({"+" if (dev or 0) >= 0 else ""}'
                       f'{_f(dev, digits=2)} pitch)')
                cells.append(f'<span class="match">{_e(txt)}</span>' if g.get('matched')
                             else f'<span class="miss">no ({_e(txt)})</span>')
            cells += [''] * (len(gaps) - len(cells))
            pv = m.get('candidate_pitch_m', pitches.get(name))
            rows.append([_e(pname), _mm2(pv, 4)] + cells[:len(gaps)]
                        + [_txt(m.get('status'))])
        if rows:
            out.append(_table(['pitch', 'value'] + [f'gap {_mm2(g, 4)}' for g in gaps]
                              + ['status'], rows))
        out += [f'<p>{x}</p>' for x in notes]
    return ''.join(out)


def _span_alignment_line(name, t, g):
    """SPEC19 package 12: one line per span with an alignment survey (taper, roller
    deflection, foil factor; the comparison with a supplied plant stress)."""
    parts = [f'<strong>{_e(name.replace("_", " ").capitalize())}, roller alignment '
             f'({_e(g.get("provenance"))}):</strong> ']
    mis, teq = g.get('misalignment_rad'), g.get('taper_equivalent_misalignment_rad')
    parts.append('misalignment ' + ('not entered' if mis is None else
                                    f'{_f(mis, 1e3, 4)} mm/m') + '; taper ')
    if teq is None:
        parts.append('not entered')
    else:
        parts.append(f'{_f(g.get("taper_radius_difference_m"), 1e6, 4)} um radius difference '
                     f'on a {_f(g.get("roller_radius_m"), 1, 4)} m roller, equivalent to '
                     f'{_f(teq, 1e3, 4)} mm/m')
    sh = g.get('shear_stress_pa')
    if sh is not None:
        parts.append(f'; combined {_f(g.get("combined_misalignment_rad"), 1e3, 4)} mm/m (added '
                     f'in magnitude, worst case), shear {_mpa(sh)}, lateral compression '
                     f'{_mpa(g.get("computed_lateral_compressive_stress_pa"))}')
    cw = g.get('critical_misalignment_wrinkles_rad')
    parts.append(f'. Critical misalignment {_f(g.get("critical_misalignment_troughs_rad"), 1e3, 4)}'
                 ' mm/m for troughs, '
                 + ('roller wrinkles not assessed (no roller radius)' if cw is None else
                    f'{_f(cw, 1e3, 4)} mm/m for roller wrinkles') + '. ')
    rd = g.get('roller_deflection')
    if isinstance(rd, dict):
        parts.append(f'Roller deflection: load {_f(rd["load_per_length_n_m"], 1, 5)} N/m, '
                     f'mid-length curvature {_f(rd["mid_length_curvature_per_m"], 1, 4)} 1/m, '
                     f'end slope {_f(rd["end_slope_mm_per_m"], 1, 3)} mm/m, mid deflection '
                     f'{_f(rd["mid_deflection_m"], 1e6, 4)} um; no lateral stress is derived '
                     'from it. ')
    ff = g.get('foil_factor_context') or {}
    parts.append(_e(ff.get('note', '')))
    sc = g.get('supplied_vs_computed')
    if isinstance(sc, dict):
        parts.append(f' The supplied plant stress {_mpa(sc["supplied_pa"])} drives the screen '
                     f'({_txt(sc["status_from_supplied"])}); the stress computed from the '
                     f'alignment, {_mpa(sc["computed_pa"])}, would give '
                     f'{_txt(sc["status_from_computed"])}'
                     + (' (the same).' if sc['statuses_agree'] else ' (they differ).'))
    return '<p>' + ''.join(parts) + '</p>'


def _other_width_results(w):
    out = []
    tr = w.get('troughs')
    if isinstance(tr, dict) and tr:
        rows, span_lines = [], []
        for name in ('entry_span', 'exit_span'):
            t = tr.get(name)
            if not isinstance(t, dict):
                continue
            if 'error' in t or t.get('status') == 'NOT_ASSESSABLE':
                rows.append([_e(name.replace('_', ' ')),
                             f'<em>{_e(t.get("error") or t.get("reason"))}</em>', '', '', '',
                             '', '', '', ''])
                continue
            ratio = t.get('observed_spacing_to_wavelength_ratio')
            g = t.get('generators') if isinstance(t.get('generators'), dict) else {}
            computed = g.get('status') == 'COMPUTED'
            lat = g.get('computed_lateral_compressive_stress_pa') if computed else None
            rows.append([_e(name.replace('_', ' ')), _txt(t.get('status')),
                         _mm2(t.get('wrinkle_wavelength_m'), 4),
                         _f(t.get('expected_trough_count_across_width'), digits=3),
                         _mpa(t.get('trough_critical_lateral_stress_pa')),
                         _mpa(t.get('roller_wrinkle_critical_lateral_stress_pa')),
                         'not observed' if ratio is None else _f(ratio, digits=3),
                         'no alignment survey' if lat is None else _mpa(lat),
                         'no alignment survey' if not computed else
                         _f(g.get('critical_misalignment_troughs_rad'), 1e3, 4) + ' mm/m'])
            if computed:
                span_lines.append(_span_alignment_line(name, t, g))
        out.append('<h3>Tension troughs (span wrinkling)</h3>'
                   + _table(('span', 'status', 'wrinkle wavelength', 'expected troughs across '
                             'the width', 'trough onset lateral stress', 'roller wrinkle lateral '
                             'stress', 'observed spacing / wavelength',
                             'lateral compression from the roller alignment',
                             'critical misalignment (troughs)'), rows))
        out += span_lines
        notes = {t.get('wide_foil_note') for t in tr.values()
                 if isinstance(t, dict) and t.get('wide_foil_note')}
        for n in sorted(notes):      # SPEC17 X12
            out.append(f'<p class="note">{_e(n)}</p>')
    tt = w.get('two_tone')
    if isinstance(tt, dict):
        out.append(f'<p><strong>Two-tone (previous strip edges):</strong> {_txt(tt.get("status"))}'
                   '; band positions '
                   + _e(', '.join(_f(x, 1, 4) for x in tt.get('band_positions_m') or []) or 'none')
                   + ' m.</p>')
    elif 'two_tone' in w:
        out.append('<p><strong>Two-tone:</strong> not supplied (no previous strip widths).</p>')
    if 'grinding_feed_pitch_m' in w:
        g = w.get('grinding_feed_pitch_m')
        out.append('<p><strong>Grinding feed marks:</strong> '
                   + (f'feed pitch {_mm2(g, 4)} (tested against the gaps above).</p>' if _ok(g)
                      else 'not supplied.</p>'))
    ridges = _get(w, 'shape', 'ridges')
    if ridges:
        rows = []
        for x in ridges:
            if 'rejected' in x:
                rows.append([_f(x.get('position_m'), 1, 4, 'm'),
                             f'<em>rejected: {_e(x["rejected"])}</em>', '', '', '', '', ''])
                continue
            c = x.get('coil') or {}
            est = (' (proportional estimate, no bite)'
                   if x.get('transfer_basis') == 'PROPORTIONAL_TRANSFER_LIMIT_NO_BITE' else '')
            rows.append([_f(x.get('position_m'), 1, 4, 'm'), _um(x.get('entry_ridge_height_m')),
                         _um(x.get('exit_ridge_height_m')) + est,
                         _f(x.get('peak_i_units'), digits=3), _txt(x.get('state')),
                         _txt(c.get('status')) if c else 'no coil data',
                         _f(c.get('ridge_to_critical_ratio'), digits=3) if c else 'n/a'])
        out.append('<h3>Incoming ridges and coil build-up</h3>'
                   + _table(('position', 'entry ridge', 'exit ridge', 'flatness [I]',
                             'in-mill state', 'coil build-up', 'ridge / critical (outer lap)'),
                            rows, 'num'))
    elif ridges is not None:
        out.append('<p><strong>Incoming ridges:</strong> none supplied.</p>')
    cr = _get(w, 'shape', 'crown')
    if isinstance(cr, dict):
        if _bad(cr):
            out.append(_state_p('Crown: ' + _bad(cr)))
        else:
            win = cr.get('shohet_townsend_window') or {}
            out.append(f'<p><strong>Crown:</strong> healthy-header thermal crown '
                       f'{_um(cr.get("healthy_thermal_crown_m"))}; Shohet–Townsend flatness '
                       f'window {_f(win.get("lower_bound_i_units"), digits=3)} to '
                       f'{_f(win.get("upper_bound_i_units"), digits=3)} I-units at this gauge; '
                       'profile heredity '
                       + (_e(cr['heredity_status']) if cr.get('heredity_status')
                          else _txt(cr.get('classification'))) + '.</p>')
    fails = w.get('failures') or []
    if fails:
        out.append('<p class="warn">Parts of the width model failed: '
                   + _e('; '.join(str(f) for f in fails)) + '</p>')
    return ''.join(out)


def _width_section(r):
    w = r.get('width')
    head = '<section><h2>Across the width: predicted against observed bands</h2>'
    if _bad(w):
        return head + _state_p(_bad(w)) + '</section>'
    ts = w.get('thermal_steady')
    sc = w.get('shape_chain')
    pre = ''
    if isinstance(sc, dict) and sc.get('status') == 'NOT_ASSESSABLE':
        pre = ('<p class="warn">Strip-shape chain not assessable: '
               + _e(sc.get('reason') or 'no reason given') + '. Thickness transfer, flatness, '
               'band states, onset heights and the case-pass gauge trend are not computed; '
               'troughs, coil ridges, positions and pitches below need no bite and are '
               'evaluated.</p>')
    elif isinstance(sc, dict) and sc.get('basis') == 'shape_inputs_supplied':
        pre = ('<p class="note">Strip-shape chain from SUPPLIED shape inputs (not verified by '
               'the tool): ' + _e(sc.get('provenance') or 'no provenance given') + '.</p>')
    if not isinstance(ts, dict) or _bad(ts) or not ts.get('z_m'):
        body = pre + _state_p('Steady roll thermal solution ' + (_bad(ts) or 'not available'))
    else:
        st = _get(w, 'shape', 'steady')
        intro = ('<p>Upper panel: steady roll radius growth with the actual spray header and '
                 'with a healthy header, nozzle positions on the axis. Lower panel, same x '
                 'axis: flatness of the exit strip at three levels of the strip-shape chain. '
                 'Dashed vertical lines: the observed band positions. The thick line is the '
                 'level with the exit-tension feedback (linear, before saturation); the rigid '
                 'and compliance-only curves are bounds and run off the scale.')
        if isinstance(st, dict) and not _bad(st):
            lin = st.get('linear_feedback_peak_i_units')
            intro += ((f' Peak flatness {_f(lin, digits=3)} I-units with linear feedback'
                       if _ok(lin) else
                       f' Peak flatness {_f(st.get("feedback_peak_i_units"), digits=4)} I-units '
                       'with feedback')
                      + f' (bounds: {_f(st.get("compliance_only_peak_i_units"), digits=4)} '
                      f'compliance only, {_f(st.get("rigid_transfer_bound_i_units"), digits=4)} '
                      f'rigid); status {_txt(st.get("status"))}.'
                      + (f' The rigid curve is omitted: {_e(st["rigid_level_reason"])}.'
                         if st.get('rigid_level_reason') else ''))
        intro += '</p>'
        body = pre + intro + _wide(_width_chart(r))
        if isinstance(st, dict) and _bad(st):
            body += _state_p('Flatness (shape chain) ' + _bad(st))
        if isinstance(st, dict) and not _bad(st):
            body += _shape_notes(st)
        body += ('<h3>Steady stripes</h3>' + _stripe_table(w) + _ripple_line(w))
        body += _edge_falloff_block(ts)                          # SPEC23 package 8
        body += _spray_rows_block(ts)                            # SPEC23 package 9
        body += _spray_layout_block(ts)                          # SPEC29 package 9
        body += _width_coupling_block(w)
        body += _lateral_flow_block(w)
    pos = w.get('positions')
    if isinstance(pos, dict) and not _bad(pos):
        body += _match_tables(pos)
    else:
        body += _state_p('Position match ' + (_bad(pos) or 'not available'))
    body += _other_width_results(w)
    body += _strip_temperature_block(r, w)
    body += _friction_stripe_block(w)
    body += _local_block(w)
    body += _roll_profile_block(r, w)
    body += _roll_stack_block(w)
    body += _surface_cycle_block(w)
    body += _buckling_fe_block(w)
    body += _coil_winding_block(w)
    body += _coil_temperature_block(w)
    return head + body + '</section>'


def _cw_extra(cw):
    out = []
    if cw.get('nip'):
        n = cw['nip']
        out.append(f'Ironing roll: wound-in tension {_mpa(n["wound_in_tension_pa"])} against '
                   f'{_mpa(n["winding_tension_pa"])} winding tension'
                   + (' (capped at yield)' if n.get('capped_at_yield') else '') + '.')
    nf = cw.get('nip_film')                  # issue 95: written only with a roll diameter
    if isinstance(nf, dict):
        out.append(nf['sentence'] if nf.get('used') else
                   'Air past the ironing roll: no published formula used: '
                   + str(nf.get('reason')) + '.')
    if cw.get('air_cases'):
        a = cw['air_cases']
        out.append('Two bounds of the nip effect: ' + a['none']['words'] + ' (the table above) and '
                   + a['entrained_film']['words'] + '. ' + cw.get('air_cases_note', ''))
    if cw.get('air_entrainment'):
        e = cw['air_entrainment']
        if 'film_at_core_m' in e:
            out.append(f'Entrained air film {_um(e["film_at_core_m"])} at the core and '
                       f'{_um(e["film_at_outer_radius_m"])} at the outer radius ({e["note"]}).')
        else:
            out.append('Entrained air film: not assessed: '
                       + str(e.get('reason') or e.get('error') or '') + '.')
    if cw.get('deflector_roll'):
        d = cw['deflector_roll']
        if 'film_m' in d:
            out.append(f'Deflector roll: air film {_um(d["film_m"])}; traction '
                       f'{_txt(d.get("traction"))}.')
        else:
            out.append('Deflector roll air film: not assessed: ' + str(d.get('error')) + '.')
    return ''.join(f'<p>{_e(x)}</p>' for x in out)


CT_REGIME_FALLBACK = 'the coil is hotter than its surroundings and cools down'


def _coil_temperature_block(w):
    ct = w.get('coil_temperature')
    if not isinstance(ct, dict):
        return ''
    head = '<h3>Coil temperature after winding</h3>'
    if _bad(ct):
        return head + _state_p('Coil temperature ' + _bad(ct))
    rows = ''.join(f'<tr><td>{_f(r["time_s"] / 3600, digits=3)} h</td>'
                   f'<td>{_f(r["hottest_k"] - 273.15, digits=3)} °C</td>'
                   f'<td>{_f(r["mean_k"] - 273.15, digits=3)} °C</td>'
                   f'<td>{_f(r["outer_surface_mid_width_k"] - 273.15, digits=3)} °C</td></tr>'
                   for r in ct.get('cooling') or [])
    lims = ''.join(f'<li>{_e(r["limit"].replace("_", " "))} {_f(r["limit_k"] - 273.15)} °C '
                   f'[{_e(", ".join(r["source"] or []))}]: {_e(r["at_winding"].lower())} at '
                   f'winding; {_e(fall_below_text(r))}</li>' for r in ct.get('limit_rows') or [])
    return (head + f'<p>Winding temperature {_f(ct["winding_temperature_k"] - 273.15)} °C: the '
            'modelled strip exit temperature of the case pass, an upper bound (no loss between '
            'the roll gap and the coil); '
            + _e(ct.get('regime_words') or CT_REGIME_FALLBACK) + '. Radial conductivity '
            f'{_f(ct["conductivities"]["radial_w_mk"])} W/mK, axial '
            f'{_f(ct["conductivities"]["axial_w_mk"])} W/mK.</p><table><tr><th>after</th>'
            '<th>hottest</th><th>mean</th><th>outer surface</th></tr>' + rows + '</table>'
            + (f'<ul>{lims}</ul>' if lims else '') + '<p class="warn">'
            + _e(' '.join(ct.get('limitations') or [])) + '</p>')


def _coil_winding_block(w):
    """SPEC19 package 10: winding the coil lane by lane (only with width_model.coil_winding)."""
    cw = w.get('coil_winding')
    if not isinstance(cw, dict) or cw.get('not_supplied'):
        return ''
    head = '<h3>Winding the coil lane by lane</h3>'
    if _bad(cw) or cw.get('status') == 'SOLVE_FAILED':
        return head + _state_p('Winding by lanes ' + (_bad(cw) or 'failed: '
                                                     + str(cw.get('reason'))))
    rows = []
    for x, p in zip(cw.get('lanes') or [], cw.get('per_lane') or []):
        rows.append(f'<tr><td>{_f(x["centre_m"], 1e3, 4, "mm")}</td>'
                    f'<td>{_f(x["thickness_deviation_m"], 1e6, 3, "µm")}</td>'
                    f'<td>{_mpa(p["max_wound_on_tension_pa"])}</td>'
                    f'<td>{_mpa(p["min_hoop_stress_pa"])}</td>'
                    f'<td>{_mpa(p["max_pressure_pa"])}</td>'
                    f'<td>{_f(p["yielding_length_fraction"])}</td>'
                    f'<td>{_f(p["effective_compaction_factor"])}</td></tr>')
    bes = ''.join(f'<tr><td>{_e(b["source"])}</td><td>{_f(b["position_m"], 1e3, 4, "mm")}</td>'
                  f'<td>{_txt(b.get("linear_status"))}</td>'
                  f'<td>{_f(b.get("linear_compaction_factor"))}</td>'
                  f'<td>{_txt(b["lane_model_state"])}</td>'
                  f'<td>{_f(b.get("effective_compaction_factor"))}</td>'
                  f'<td>{_e("yes" if b.get("agrees") else "no" if "agrees" in b else "-")}</td>'
                  f'</tr>' for b in cw.get('beside_linear_criterion') or [])
    return (head + '<p>The exit thickness and length profile of the case pass wound into the '
            'coil lane by lane, with the tension shared between the lanes. <strong>The coil '
            'verdicts above use the present linear criterion</strong>; this block changes no '
            'verdict or score.</p><table><tr><th>lane centre</th><th>thickness deviation</th>'
            '<th>largest wound-on tension</th><th>lowest hoop stress</th><th>largest pressure'
            '</th><th>yielding length share</th><th>effective compaction factor</th></tr>'
            + ''.join(rows) + '</table>' + _cw_extra(cw) + '<table><tr><th>source</th><th>position</th>'
            '<th>linear criterion</th><th>its compaction factor</th><th>lane model</th>'
            '<th>effective factor</th><th>agree</th></tr>' + bes + '</table><p class="warn">'
            + _e(cw.get('stack_sentence', '')) + '</p>')


def _width_coupling_block(w):
    """SPEC19 package 8: the levels of the steady profile with the width-coupling kernel as one
    more row, and the warn paragraph with the three closures."""
    st = _get(w, 'shape', 'steady')
    wc = _get(w, 'shape', 'width_coupling')
    if not isinstance(wc, dict) or not isinstance(st, dict) or _bad(st):
        return ''
    if _bad(wc):
        return _state_p('Width coupling (second estimate of the tension feedback) ' + _bad(wc))
    kl = wc.get('kernel_level') or {}
    rows = [('rigid (bound)', st.get('rigid_transfer_bound_i_units')),
            ('compliance only (bound)', st.get('compliance_only_peak_i_units')),
            ('with width coupling (kernel)', kl.get('peak_i_units')),
            ('with feedback (linear, the level the shortlist uses)',
             st.get('linear_feedback_peak_i_units'))]
    body = ''.join(f'<tr><td>{_e(n)}</td><td>{_f(abs(v) if _ok(v) else None, digits=4)}</td></tr>'
                   for n, v in rows)
    return ('<h3>Flatness levels of the steady profile</h3><table><tr><th>level</th>'
            '<th>peak [I-units]</th></tr>' + body + '</table><p class="warn">'
            + _e(wc.get('finding', '')) + ' ' + _e(wc.get('meaning', '')) + ' The standard levels '
            'above are the ones the shortlist uses. Published mill models use the pointwise '
            'tension feedback in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on entry and '
            'exit; P3-MAS83 FT flow chart]; none of them validates its size for a narrow band '
            'at foil gauge, and P3-ZHA23 [EX] names the assumption that the stress at the bite '
            'exit equals the far-field stress, which the kernel removes. The kernel is a '
            're-derivation with an assumed lateral closure.</p>'
            + _between_block(_get(w, 'shape', 'band_state_between_estimates'))
            + _wc_package6(wc))


def _between_block(bt):
    """SPEC29 A12 fix 6: hidden or buckled, by each of the two estimates."""
    if not isinstance(bt, dict):
        return ''
    rows = [[_e(b['label'] if b['what'] == 'event' else
                f'steady band at {b["position_m"] * 1e3:.4g} mm'),
             _short(b['first_estimate_state']), _short(b['second_estimate_state'])]
            for b in bt['bands']]
    g = bt['plant_zone_gain']
    return ('<h3>Hidden or buckled in the mill, by each estimate</h3>'
            + _table(['band', 'standard level', 'second estimate'], rows)
            + (f'<p class="warn">{_e(bt["sentence"])}</p>' if bt.get('sentence') else '')
            + f'<p class="note">Published plant value for comparison: about '
            f'{g["i_units_per_zone"]:g} I-units for one coolant zone at '
            f'{g["exit_thickness_m"] * 1e3:g} mm exit gauge ({_e(g["note"])}) '
            f'[{_e(g["source"])}].</p>')


def _wc_package6(wc):
    """SPEC23 package 6: the entry-tension row and the span check of the width coupling."""
    out = ''
    et = wc.get('pointwise_with_entry_tension')
    if isinstance(et, dict) and et.get('status') == 'COMPUTED':
        out += ('<p>Pointwise feedback with the entry-tension term (P3-OGA91 eq. 19, the same '
                f'strain on both sides): {_f(et.get("feedback_stiffness_per_width_pa"))} Pa per '
                f'width, {_f(et.get("ratio_to_pointwise"), digits=4)} times the standard value; '
                'nothing reads it.</p>')
    sc = wc.get('span_check')
    if isinstance(sc, dict) and sc.get('rows'):
        rows = [[_e(r['span'].replace('_length_m', '').replace('_', ' ')),
                 _e(r['wavelength'].replace('_', ' ')), _mm2(r.get('wavelength_m')),
                 _f(r.get('kappa_l'), digits=3), _txt(r.get('status'))] for r in sc['rows']]
        out += ('<p>Span check (finite spans are checked, not built): '
                + _e(sc.get('sentence', '')) + '</p>'
                + _table(['span', 'wavelength', 'length', 'kappa x span', 'status'], rows))
    return out


def _lateral_flow_block(w):
    """SPEC23 package 6: the lateral-flow filter beside the standard levels (only with
    width_model.lateral_flow)."""
    lf = _get(w, 'shape', 'lateral_flow')
    if not isinstance(lf, dict) or lf.get('not_supplied'):
        return ''
    head = '<h3>Sideways metal flow in the roll gap (option, beside the standard levels)</h3>'
    if _bad(lf):
        return head + _state_p('Lateral-flow filter ' + _bad(lf))
    lin, ker = lf.get('linear_feedback') or {}, lf.get('kernel_level') or {}

    def cell(v, digits=4):
        return _f(v, digits=digits) if _ok(v) else 'not formed'
    rows = [[_e('linear feedback (pointwise)'), cell(lin.get('peak_i_units')),
             cell(lin.get('unfiltered_peak_i_units')),
             cell(lin.get('peak_ratio_to_unfiltered'))
             if lin.get('peak_ratio_to_unfiltered') is not None else
             _e(lin.get('peak_ratio_reason') or 'not formed')],
            [_e('kernel level'), cell(ker.get('peak_i_units')),
             cell(ker.get('unfiltered_peak_i_units')),
             cell(ker.get('peak_ratio_to_unfiltered'))
             if ker.get('peak_ratio_to_unfiltered') is not None else
             _e(ker.get('reason') or 'not formed')]]
    cos = [[_mm2(r['wavelength_m']), cell(r.get('filter'), 3), cell(r.get('no_feedback'), 3),
            cell(r.get('kernel'), 3), cell(r.get('pointwise'), 3)]
           for r in lf.get('single_cosine_band_ratio') or []]
    return (head + '<p>' + _e(lf.get('how_to_read', '')) + ' ' + _e(lf.get('finding', ''))
            + ' Used by the shortlist: ' + _e(lf.get('used_by_the_evidence', '')) + '.</p>'
            + _table(['level', 'peak with the filter [I-units]', 'peak without [I-units]',
                      'ratio'], rows)
            + _table(['wavelength', 'filter', 'band ratio, no feedback', 'kernel level',
                      'pointwise'], cos)
            + '<p class="warn">' + _e(' '.join(lf.get('limitations') or [])) + '</p>')


FALLOFF_FIT_WORDS = {
    'FITTED': 'fitted', 'FITTED_HEAT_INPUT_IN_WINDOW': 'fitted, with a heater in the window',
    'OVERHANG_SHORTER_THAN_FIT_WINDOW': 'not fitted: the barrel ends before 2.5 decay lengths',
    'TOO_FEW_CELLS_IN_FIT_WINDOW': 'not fitted: too few cells in the window',
    'GROWTH_CHANGES_SIGN_IN_FIT_WINDOW': 'not fitted: the growth changes sign there',
    'GROWTH_DOES_NOT_DECAY_IN_FIT_WINDOW': 'not fitted: the growth does not fall there',
    'NOT_FORMED_NO_DECAY_LENGTH': 'not fitted: no decay length'}
FALLOFF_WORDS = {'COMPUTED': None,
                 'NO_OVERHANG': 'no roll beyond the strip edge',
                 'NO_MANTLE_COOLING_ON_OVERHANG': 'no cooling of the roll beyond the edge, so no '
                                                  'decay length'}


def _edge_falloff_block(ts):
    """SPEC23 package 8: the fall-off of the roll growth beyond each strip edge."""
    ef = ts.get('edge_falloff') if isinstance(ts, dict) else None
    if not isinstance(ef, dict):
        return ''
    head = '<h3>Roll growth beyond the strip edges</h3>'
    if _bad(ef):
        return head + _state_p('Fall-off beyond the strip edge ' + _bad(ef))
    rows = []
    for side in ('near', 'far'):
        e = (ef.get('edges') or {}).get(side) or {}
        words = FALLOFF_WORDS.get(e.get('status'))
        if words:
            rows.append([_e(side), _mm2(e.get('overhang_m'), 4), _e(words), '', '', ''])
            continue
        rows.append([_e(side), _mm2(e.get('overhang_m'), 4),
                     _f(e.get('mantle_htc_w_m2k'), digits=4, unit='W/m²K'),
                     _f(e.get('biot'), digits=3), _mm2(e.get('decay_length_m')),
                     (_mm2(e.get('fitted_decay_length_m')) + ' ' if _ok(
                         e.get('fitted_decay_length_m')) else '')
                     + _e(FALLOFF_FIT_WORDS.get(e.get('fit_status'), _txt(e.get('fit_status'))))])
    ends = ts.get('roll_ends')
    end_text = ('Barrel ends: no end loss entered (insulated ends).' if not isinstance(ends, dict)
                else 'Barrel ends as entered: end coefficients '
                + ' / '.join(_f(v, digits=4) for v in ends.get('end_htc_w_m2k') or [])
                + ' W/m²K (near / far), heaters ' + _f(ends.get('heater_power_w'), digits=4)
                + ' W in all, heat into the roll through the ends '
                + _f(ends.get('end_heat_into_roll_near_w'), digits=4) + ' W near and '
                + _f(ends.get('end_heat_into_roll_far_w'), digits=4) + ' W far.')
    return (head + '<p>Heat enters the roll only under the strip; beyond each edge the growth '
            'falls off along the barrel. The decay length comes from a closed form with the '
            'mean cooling of the roll beyond the edge; the fitted length is read from the '
            'computed growth. ' + _e(end_text) + '</p>'
            + _table(['edge', 'roll beyond the edge', 'mean cooling there', 'Biot number',
                      'decay length (closed form)', 'decay length (fitted)'], rows))


ROLE_WORDS = {'basic': 'basic (lubrication)', 'selective': 'selective', 'edge': 'edge',
              'hot_edge': 'hot edge'}
OIL_CHOICE_WORDS = {
    'header': 'Oil supply after a valve event: taken from the rows entered, which say which '
              'rows keep supplying when a zone closes (the rows that stay on go on, the switched '
              'rows stop); the oil held as before the event (carry-over) is reported beside it.',
    'entered': 'Oil supply after a valve event: as entered in the case; it takes precedence '
               'over the header.',
    None: 'Oil supply after a valve event: not decided by this header, so both bounds are '
          'reported (oil held as before, oil following the valves).'}


def _num_or(v, digits=3, unit='', none='not computed'):
    return _f(v, digits=digits, unit=unit) if _ok(v) else none


def _oil_bound_words(e):
    """SPEC23 package 9: which bound the spray header (or the entry) chose for an event."""
    ob = e.get('oil_supply_bound')
    if not isinstance(ob, dict):
        return ''
    ratio = ob.get('supply_to_need_ratio_at_worst_lane')
    tail = ''
    if _ok(ratio):
        tail = (' The rows still supplying give ' + _f(ratio, digits=3) + ' times what the film '
                'needs at the worst lane, so the two values '
                + ('coincide.' if ob.get('bounds') == 'COINCIDE' else 'differ.'))
    if ob.get('chosen_by') == 'header':
        return (' The header\'s rows say which keep supplying, so the value with the oil '
                'following the valves is taken.' + tail)
    if ob.get('chosen_by') == 'entered':
        return (' The case enters which bound to take: the oil '
                + ('held.' if ob.get('chosen') == 'held' else 'following the valves.') + tail)
    return ' The header does not decide between the two bounds for this event.' + tail


def _spray_rows_block(ts):
    """SPEC23 package 9: the rows of a multi-row spray header (nothing for a single row)."""
    sr = ts.get('rows') if isinstance(ts, dict) else None
    if not isinstance(sr, dict) or sr.get('not_supplied'):
        return ''
    head = '<h3>Spray rows of the header</h3>'
    if _bad(sr):
        return head + _state_p('Spray rows ' + _bad(sr))
    rows = []
    for r in sr.get('rows') or []:
        rows.append([
            _e(str(r.get('index'))), _e(ROLE_WORDS.get(r.get('role'), _txt(r.get('role')))),
            _num_or(r.get('flow_share'), 3),
            'yes' if r.get('zone_controlled') else 'no',
            'yes' if r.get('stays_on_when_zone_closes') else 'no',
            _num_or(r.get('coolant_temperature_k'), 4, 'K')
            + (' (own)' if r.get('coolant_temperature_entered') else ' (case coolant)'),
            (_e(str(r.get('layout_words'))) if r.get('layout_words')     # SPEC29 package 9
             else _e(str(r.get('nozzle_count'))) + ' at ' + _mm2(r.get('nozzle_pitch_m')))
            + (f' ({_e(SIDE_WORDS.get(r.get("side"), str(r.get("side"))))})'
               if r.get('side') else ''),
            _num_or(r.get('mean_weight_over_strip'), 3) + ' / '
            + _num_or(r.get('healthy_mean_weight_over_strip'), 3),
            _num_or(r.get('heat_out_w'), 4, 'W')])
    ob = sr.get('oil_supply_bound') or {}
    choice = OIL_CHOICE_WORDS.get(ob.get('chosen_by'), OIL_CHOICE_WORDS[None])
    if ob.get('chosen_by') is None and ob.get('basis'):
        choice += ' Reason: ' + str(ob['basis']) + '.'
    return (head + '<p>The header has several rows per work roll; each row adds its own '
            'cooling with its share of the header flow, at its own coolant temperature where '
            'one is entered (a row hotter than the roll heats it). Weight 1 is a healthy header '
            'row. Header mean weight over the strip '
            + _num_or(sr.get('header_mean_weight_over_strip'), 3) + '. '
            + _e(choice) + '</p>'
            + _table(['row', 'role', 'share of the flow', 'switched by the zone valves',
                      'stays on when a zone closes', 'coolant', 'nozzles',
                      'mean weight over the strip (actual / healthy)', 'heat removed'], rows))


SIDE_WORDS = {'entry': 'entry side', 'exit': 'exit side'}


def _spray_layout_block(ts):
    """SPEC29 package 9: a header whose nozzles are not all the same distance apart (nothing
    without an entered layout)."""
    sl = ts.get('spray_layout') if isinstance(ts, dict) else None
    if not isinstance(sl, dict) or sl.get('status') != 'ENTERED':
        return ''
    parts = []
    h = sl.get('header')
    if isinstance(h, dict):
        parts.append(
            'The nozzles of the header are not all the same distance apart: '
            + _e(str(h.get('words'))) + f' (covered length {_mm2(h.get("covered_length_m"), 4)}, '
            f'mean spacing {_mm2(h.get("mean_spacing_m"), 4)}, smallest '
            f'{_mm2(h.get("smallest_spacing_m"), 4)}). The cooling follows the real positions: '
            'with equal nozzles a block at a finer spacing gets more coolant per metre of barrel '
            'than a coarser one.')
        bl = [b for b in h.get('mean_healthy_weight_by_block') or []
              if _ok(b.get('mean_healthy_weight'))]
        if bl:
            parts.append('Mean healthy weight in each block (1 is the header mean): '
                         + '; '.join(f'{_e(b["block"])}: {_f(b["mean_healthy_weight"], digits=3)}'
                                     for b in bl) + '.')
    for r in sl.get('rows') or []:
        if isinstance(r.get('layout'), dict):
            parts.append(f'Row {_e(str(r.get("index")))}: ' + _e(str(r['layout'].get('words')))
                         + '.')
    sides = ([f'header: {SIDE_WORDS.get(sl["side"], sl["side"])}'] if sl.get('side') else []) + [
        f'row {r.get("index")}: {SIDE_WORDS.get(r["side"], r["side"])}'
        for r in sl.get('rows') or [] if r.get('side')]
    if sides:
        parts.append('Side of the roll sprayed from (recorded, not modelled): '
                     + _e(', '.join(sides)) + '.')
    return '<h3>Nozzle layout of the header</h3><p>' + ' '.join(parts) + '</p>'


EDGE_WORDS = {'TIGHT_EDGE': 'tight', 'TIGHT_EDGE_ABOVE_ENTERED_LIMIT': 'tight, above the limit',
              'EDGE_AT_MEAN_TENSION': 'at the mean tension', 'LOOSE_EDGE': 'loose',
              'EDGE_SLACK_OUTSIDE_LINEAR_MODEL': 'slack: outside the linear model',
              'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL': 'tight enough to yield: outside the linear '
                                                 'model'}


def _edge_cell(et, side, what):
    """One cell of the edge indicator (``what``: 'i', 'tension', 'load', 'status')."""
    if not isinstance(et, dict) or et.get('status') != 'COMPUTED':
        if isinstance(et, dict) and et.get('status'):
            return _txt(et.get('status'))
        return 'not formed'
    e = (et.get('edges') or {}).get(side) or {}
    if what == 'i':
        return _f_step(e.get('mean_i_units'), digits=4, step=STEP_I_UNITS)
    if what == 'load':
        return _f(e.get('line_load_over_centre'), digits=4)
    if what == 'status':
        return _e(EDGE_WORDS.get(e.get('status'), _txt(e.get('status'))))
    if e.get('tension_deviation_status') == 'OUTSIDE_LINEAR_MODEL':
        return 'not given (slack edge)'
    return _f_step(e.get('tension_deviation_pa'), 1e-6, 4, step=STEP_MPA)


STACK_LEVEL_NAMES = (('pointwise', 'pointwise level (published form)'),
                     ('kernel', 'kernel level (second estimate)'))
STACK_ENTRY_TENSION_NAME = ('pointwise_with_entry_tension',
                            'pointwise with the entry-tension term (option)')


def _stack_cell(lv, path, scale=1.0, digits=4, unit='', step=None):
    """A roll-stack value (``scale``d); with ``step`` a value smaller than the step of its unit
    is printed as 0 (lesson 11: no rounding-level number, no signed zero)."""
    v = _get(lv, *path)
    return _f_step(v, scale, digits, unit, step) if _ok(v) else 'not formed'


# display steps of the roll-stack tables (lesson 11; display rules, not physics)
STEP_UM_GAUGE = 0.001     # crown, edge drop, wedge, gauge differences, µm
STEP_UM_TILT = 0.01       # screw position difference, µm
STEP_KN = 0.01            # forces, kN
STEP_MPA = 0.01           # edge tension, MPa
STEP_I_UNITS = 0.1        # flatness, I-units
STEP_URAD = 0.001         # work-roll rotation, µrad


def _f_step(v, scale=1.0, digits=4, unit='', step=None):
    if step is not None and _ok(v) and abs(v * scale) < step:
        return '0' + (f' {unit}' if unit else '')
    return _f(v, scale, digits, unit)


def _stack_search_cell(d, scale, digits, unit):
    if not isinstance(d, dict):
        return 'not formed'
    if d.get('status') == 'FOUND':
        v = d.get('bending_n_per_chock', d.get('value'))
        return _f(v, scale, digits, unit) + (f' (touch {d["rolls_touch"]})'
                                             if d.get('rolls_touch') else '')
    return _txt(d.get('status'))


def _stack_chart(levels):
    series = []
    for k, (name, label) in enumerate(STACK_LEVEL_NAMES):
        prof = _get(levels, name, 'base', 'profile')
        if not isinstance(prof, dict):
            continue
        pts = [(x, h) for x, h, f in zip(prof['x_m'], prof['exit_gauge_m'], prof['on_strip'])
               if f]
        pts = [(-x, h) for x, h in reversed(pts)] + pts
        series.append((label, COLOURS[k], DASHES[k], pts))
    if not series:
        return ''
    xs = [p[0] for s in series for p in s[3]]
    ys = [p[1] * 1e6 for s in series for p in s[3]]
    lo, hi = min(ys), max(ys)
    pad = max(hi - lo, 1e-3) * 0.15
    c = _Chart('Exit gauge across the strip in the roll stack model (both feedback levels)',
               [(lbl, col, dash, 'line') for lbl, col, dash, _ in series])
    c.axes(_Axis(min(xs) * 1e3, max(xs) * 1e3, ML, W - MR), _Axis(lo - pad, hi + pad, H - MB,
                                                                  c.mt),
           'position from the mill centre [mm]', 'exit gauge [µm]')
    for lbl, col, dash, pts in series:
        c.poly([(x * 1e3, h * 1e6) for x, h in pts], col, dash)
    return c.render('roll-stack')


def _roll_stack_block(w):
    """SPEC23 package 3: "What the rolls do", both feedback levels side by side (only with
    width_model.roll_stack)."""
    sec = w.get('roll_stack')
    if not isinstance(sec, dict) or sec.get('not_supplied'):
        return ''
    head = '<h3>What the rolls do (roll stack model, beside the shape chain)</h3>'
    if _bad(sec):
        return head + _state_p('Roll stack ' + _bad(sec))
    gc = _get(sec, 'cambers', 'ground_camber')                     # SPEC30 package 2
    if isinstance(gc, dict) and gc.get('entered') is False and gc.get('sentence'):
        head += '<p class="note">' + _e(gc['sentence']) + '</p>'
    lv = sec.get('levels') or {}
    rows = []
    names = STACK_LEVEL_NAMES + ((STACK_ENTRY_TENSION_NAME,)
                                 if STACK_ENTRY_TENSION_NAME[0] in lv else ())

    def row(label, fn):
        rows.append([_e(label)] + [fn(lv.get(n) or {}) for n, _ in names])
    row('level', lambda d: _txt(d.get('status'))
        + (f' ({_e(d.get("reason"))})' if d.get('reason') else ''))
    row('feedback stiffness per width [Pa]',
        lambda d: _stack_cell(d, ('feedback_stiffness_per_width_pa',)))
    row('screw load [kN]', lambda d: _stack_cell(d, ('base', 'screw_load_n'), 1e-3))
    row('strip force [kN]', lambda d: _stack_cell(d, ('base', 'strip_force_n'), 1e-3))
    row('kiss force (work rolls touching outside the strip) [kN]',
        lambda d: _stack_cell(d, ('base', 'kiss_force_n'), 1e-3, step=STEP_KN))
    row('kiss share of the screw load [%]',
        lambda d: _stack_cell(d, ('base', 'kiss_share_of_screw_load'), 100.0))
    row('kiss length per side [mm]',
        lambda d: _stack_cell(d, ('base', 'kiss_length_per_side_m'), 1e3))
    row('crown 25 mm from the edge [µm]', lambda d: _stack_cell(d, ('base', 'crown_25_mm_m'),
                                                                 1e6, step=STEP_UM_GAUGE))
    row('edge drop 115-15 mm [µm]', lambda d: _stack_cell(d, ('base', 'edge_drop_m'), 1e6,
                                                          step=STEP_UM_GAUGE))
    row('kiss stiffness, mean gauge [N/m]',
        lambda d: _stack_cell(d, ('kiss_stiffness', 'kiss_stiffness_mean_gauge_n_m'))
        + f' ({_txt(_get(d, "kiss_stiffness", "status"))})')
    row('share of a load step reaching the strip',
        lambda d: _stack_cell(d, ('kiss_stiffness', 'load_share_to_strip')))
    row('bending for a flat low-order profile [kN per chock]',
        lambda d: _stack_search_cell(d.get('bending_for_flat_low_order'), 1e-3, 5, ''))
    row('kiss onset: added work-roll camber on radius [µm]',
        lambda d: _stack_search_cell(_get(d, 'kiss_onset', 'added_camber'), 1e6, 4, ''))
    row('kiss onset: bending [kN per chock]',
        lambda d: _stack_search_cell(_get(d, 'kiss_onset', 'bending'), 1e-3, 4, ''))
    row('kiss onset: strip width [m]',
        lambda d: _stack_search_cell(_get(d, 'kiss_onset', 'strip_width'), 1.0, 4, ''))
    if any(isinstance(_get(lv.get(n) or {}, 'with_entry_profile'), dict)
           and not _get(lv.get(n) or {}, 'with_entry_profile', 'not_supplied')
           for n, _ in names):                                   # SPEC23 package 6
        row('incoming strip: entry crown 25 mm from the edge [µm]',
            lambda d: _stack_cell(d, ('with_entry_profile', 'entry_crown_25_mm_m'), 1e6))
        row('exit crown change from the incoming profile [µm]',
            lambda d: _stack_cell(d, ('with_entry_profile', 'exit_crown_change_m'), 1e6))
        row('proportional crown (h/H) x entry crown [µm]',
            lambda d: _stack_cell(d, ('with_entry_profile', 'proportional_crown_m'), 1e6))
        row('effective heredity coefficient',
            lambda d: (_stack_cell(d, ('with_entry_profile', 'effective_heredity_coefficient'))
                       + (f' ({_txt(_get(d, "with_entry_profile", "status"))})'
                          if _get(d, 'with_entry_profile', 'status') else '')))
    if any(isinstance(_get(lv.get(n) or {}, 'edge_tension'), dict) for n, _ in names):
        row('strip edge, mean over the last 25 mm [I-units]',          # SPEC23 package 8
            lambda d: _edge_cell(d.get('edge_tension'), 'far', 'i'))
        row('edge tension above the mean exit tension [MPa]',
            lambda d: _edge_cell(d.get('edge_tension'), 'far', 'tension'))
        row('edge line load over the centre value',
            lambda d: _edge_cell(d.get('edge_tension'), 'far', 'load'))
        row('strip edge', lambda d: _edge_cell(d.get('edge_tension'), 'far', 'status'))
    sentences = []
    for n, label in names:
        d = lv.get(n) or {}
        parts = [_get(d, k, 'sentence') for k in ('kiss_stiffness', 'bending_influence',
                                                  'bending_for_flat_low_order')]
        parts += [_get(d, 'kiss_onset', k, 'sentence') for k in ('added_camber', 'bending',
                                                                'strip_width')]
        we = _get(d, 'with_entry_profile')
        if isinstance(we, dict) and not we.get('not_supplied'):
            parts.append(we.get('sentence') or we.get('reason'))
        et = _get(d, 'edge_tension')
        if isinstance(et, dict):
            parts.append(et.get('sentence') or et.get('reason'))
        parts = [x for x in parts if x]
        if parts:
            sentences.append(f'<li><strong>{_e(label)}:</strong> {_e(" ".join(parts))}</li>')
    held = sec.get('held_when_actuator_moves') or {}
    def cap(t):
        return _e(t[:1].upper() + t[1:])
    full = _full_length_block(sec, names)                        # SPEC23 package 7
    if full:
        head += ('<p class="warn">' + _e(HALF_TABLE_WITH_FULL_LENGTH) + '</p>')
    return (head + '<p>' + cap(sec.get('how_to_read_the_levels', '')) + '. Held '
            'when an actuator moves: ' + _txt(held.get('value')) + ' (' + _e(held.get('source', ''))
            + '). Used by the shortlist: ' + _e(sec.get('used_by_the_evidence', '')) + '.</p>'
            + _wide(_stack_chart(lv))
            + _table(['quantity'] + [lbl for _, lbl in names], rows)
            + (f'<ul>{"".join(sentences)}</ul>' if sentences else '')
            + _edge_context_line(lv, names)
            + full
            + '<p class="warn">' + cap(sec.get('transfer_note', '')) + '.</p>')


HALF_TABLE_WITH_FULL_LENGTH = (
    'A tilt, an entry wedge or an off-centre strip is entered, so the full-length model is the '
    'one that applies: the pass runs in its state (the "Full length" table below: screw loads, '
    'kiss and edge per side). The chart, the table and the sentences just below are the '
    'symmetric half model without the tilt, wedge or strip offset, kept as the reference of the '
    'kiss stiffness, bending and onset searches, which the full-length model does not form.')


def _edge_context_line(lv, names):
    """SPEC23 package 8: the published context of the edge indicator (never a default)."""
    for n, _ in names:
        et = _get(lv.get(n) or {}, 'edge_tension')
        if isinstance(et, dict) and et.get('context'):
            lim = et.get('edge_tension_limit_pa')
            return ('<p class="note">' + _e(et['context']) + ' Edge tension limit: '
                    + (_mpa(lim, 4) + ' (entered).' if _ok(lim) else
                       'none entered, so the edge is reported and not judged.') + '</p>')
    return ''


def _full_length_block(sec, names):
    """SPEC23 package 7: the full-length model (tilt, entry wedge, off-centre strip) per level;
    empty when the half model applies (no level carries a full-length block)."""
    lv = sec.get('levels') or {}
    blocks = {n: (lv.get(n) or {}).get('full_length') for n, _ in names}
    if not any(isinstance(b, dict) and not b.get('not_supplied', True) for b in blocks.values()):
        return ''
    inp = sec.get('full_length_inputs') or {}
    rows = []

    def row(label, fn):
        rows.append([_e(label)] + [fn(blocks.get(n) or {}) for n, _ in names])

    def st(path, scale=1.0, digits=4, step=None):
        return lambda d: _stack_cell(d, ('state',) + path, scale, digits, step=step)
    row('full-length model', lambda d: (_txt(d.get('status')) if d.get('status') else
                                        'not formed')
        + (f' ({_e(d.get("reason") or d.get("error"))})'
           if (d.get('reason') or d.get('error')) else ''))
    row('screw load, near side [kN]', st(('screw_load_near_side_n',), 1e-3, step=STEP_KN))
    row('screw load, far side [kN]', st(('screw_load_far_side_n',), 1e-3, step=STEP_KN))
    row('kiss force, near side [kN]', st(('kiss_force_near_side_n',), 1e-3, step=STEP_KN))
    row('kiss force, far side [kN]', st(('kiss_force_far_side_n',), 1e-3, step=STEP_KN))
    row('gauge at the strip centre [µm]', st(('centre_gauge_m',), 1e6, step=STEP_UM_GAUGE))
    row('exit wedge, far edge minus near edge [µm]',
        st(('exit_wedge_m',), 1e6, step=STEP_UM_GAUGE))
    row('crown 25 mm from the near / far edge [µm]',
        lambda d: _stack_cell(d, ('state', 'crown_25_mm_near_m'), 1e6, step=STEP_UM_GAUGE)
        + ' / ' + _stack_cell(d, ('state', 'crown_25_mm_far_m'), 1e6, step=STEP_UM_GAUGE))
    row('work-roll rotation [µrad]', st(('work_roll_rotation_rad',), 1e6, step=STEP_URAD))
    row('tilt influence on the order-1 flatness [I-units per µm]',
        lambda d: _stack_cell(d, ('tilt_influence', 'per_um', 'low_order_i_units', 1))
        + (f' ({_txt(_get(d, "tilt_influence", "status"))})'
           if _get(d, 'tilt_influence', 'status') else ''))
    row('tilt for a level strip [µm]',
        lambda d: (_f_step(_get(d, 'tilt_for_level_strip', 'screw_position_difference_m'), 1e6,
                           4, '', STEP_UM_TILT)
                   if _get(d, 'tilt_for_level_strip', 'status') == 'FOUND'
                   else (_txt(_get(d, 'tilt_for_level_strip', 'status'))
                         if _get(d, 'tilt_for_level_strip', 'status') else 'not formed')))
    row('strip edge near / far, mean over the last 25 mm [I-units]',      # SPEC23 package 8
        lambda d: _edge_cell(d.get('edge_tension'), 'near', 'i') + ' / '
        + _edge_cell(d.get('edge_tension'), 'far', 'i'))
    row('edge tension above the mean, near / far [MPa]',
        lambda d: _edge_cell(d.get('edge_tension'), 'near', 'tension') + ' / '
        + _edge_cell(d.get('edge_tension'), 'far', 'tension'))
    row('strip edge near / far', lambda d: _edge_cell(d.get('edge_tension'), 'near', 'status')
        + ' / ' + _edge_cell(d.get('edge_tension'), 'far', 'status'))
    sentences = []
    for n, label in names:
        d = blocks.get(n) or {}
        parts = [d.get('state_sentence'), _get(d, 'tilt_influence', 'sentence'),
                 _get(d, 'tilt_for_level_strip', 'sentence'),
                 _get(d, 'edge_tension', 'sentence')]
        parts = [x for x in parts if x]
        if parts:
            sentences.append(f'<li><strong>{_e(label)}:</strong> {_e(" ".join(parts))}</li>')
    return ('<h4>Full length: tilt, entry wedge, off-centre strip</h4><p>Strip centre '
            + _f(inp.get('strip_centre_offset_m'), 1e3, 4, ' mm') + ' from the mill centre, '
            'screw position difference ' + _f(inp.get('screw_position_difference_m'), 1e6, 4,
                                              ' µm')
            + ', entry wedge ' + _f(inp.get('entry_wedge_m'), 1e6, 4, ' µm') + '. Frame: '
            + _e(inp.get('frame', '')) + '.</p>'
            + _table(['quantity'] + [lbl for _, lbl in names], rows)
            + (f'<ul>{"".join(sentences)}</ul>' if sentences else ''))


FE_WORDS = {'FLAT': 'flat', 'BUCKLES': 'waves', 'NO_COMPRESSION': 'no compression',
            'NOT_DECIDED_ONE_MODE': 'not decided (one mode)',
            'WHOLE_SHEET_MODE_NOT_A_BAND': 'whole-sheet mode, not a band',
            'LIFTS': 'lifts', 'LIES_FLAT': 'lies flat'}


def _buckling_fe_block(w):
    """SPEC19 package 6: buckling with a wavelength search, beside the sine-mode states (only
    with model_options.buckling_model = 'sine_mode_and_fe')."""
    bf = _get(w, 'shape', 'buckling_fe')
    if not isinstance(bf, dict) or bf.get('not_supplied'):
        return ''
    head = '<h3>Waves with a wavelength search (beside the standard states)</h3>'
    if _bad(bf):
        return head + _state_p('Wavelength search ' + _bad(bf))
    rows = []
    for p in bf.get('profiles') or []:
        for key, label in (('in_mill', 'in the mill'), ('after_release', 'after release')):
            st = p.get(key) or {}
            rows.append(f'<tr><td>{_e(p["label"])}</td><td>{label}</td>'
                        f'<td>{_e(FE_WORDS.get(st.get("state"), str(st.get("state"))))}</td>'
                        f'<td>{_f(st.get("utilisation"))}</td>'
                        f'<td>{_mm2(st.get("half_wavelength_m"))}</td>'
                        f'<td>{_mm2(st.get("mode_width_10_percent_m"))}</td>'
                        f'<td>{_f(st.get("mode_peak_position_m"), 1e3, 4, "mm")}</td>'
                        f'<td>{_e(str(st.get("at_search_limit") or "-").lower())}</td>'
                        f'<td>{_e((st.get("post_buckling") or {}).get("wording", "-"))}</td></tr>')
        tb = p.get('on_table') or {}
        if tb:
            rows.append(f'<tr><td>{_e(p["label"])}</td><td>on a table</td>'
                        f'<td>{_e(FE_WORDS.get(tb.get("state"), str(tb.get("state"))))}</td>'
                        f'<td>{_f(tb.get("scale_to_lift"))} (scale to lift)</td>'
                        f'<td>{_mm2(tb.get("half_wavelength_m"))}</td>'
                        f'<td>{_mm2(tb.get("mode_width_10_percent_m"))}</td>'
                        f'<td>{_f(tb.get("mode_peak_position_m"), 1e3, 4, "mm")}</td>'
                        f'<td>{_e(str(tb.get("at_search_limit") or "-").lower())}</td>'
                        f'<td>{_e(tb.get("wording", "-"))}</td></tr>')
    brow = []
    for p in bf.get('profiles') or []:
        for b in p.get('bands') or []:
            std = _states(b['sine_mode_state'], b['sine_mode_state_after_tension_release'])
            fe_m = FE_WORDS.get(b['in_mill']['wavelength_search_state'], '')
            fe_r = FE_WORDS.get(b['after_release']['wavelength_search_state'], '')
            ot = b.get('on_table') or {}
            fe_t = FE_WORDS.get(ot.get('table_state'), '-') + (
                f' ({ot["note"]})' if ot.get('note') else '')
            brow.append(f'<tr><td>{_e(p["label"])}</td><td>{_mm2(b["start_m"])} to '
                        f'{_mm2(b["end_m"])}</td><td>{_f(b["peak_i_units"])}</td>'
                        f'<td>{std}</td><td>{_e(fe_m)}; {_e(fe_r)}</td><td>{_e(fe_t)}</td></tr>')
    return (head + '<p>Linear buckling of the modelled flatness profile (free strip edges, '
            'exit tension in the mill, none after release) with a search over wavelengths. '
            'Utilisation 1 or more means the profile waves. Wave heights are one-mode upper '
            'estimates (of the order of), with the support named; on a table a gravity '
            'criterion decides whether the sheet lifts. <strong>The standard result above is '
            'the one the shortlist uses</strong>; this table changes no state or score.</p>'
            '<table><tr><th>profile</th><th>state</th><th>result</th><th>utilisation</th>'
            '<th>half-wave</th><th>mode width (10 %)</th><th>mode peak</th>'
            '<th>search limit</th><th>wave (upper estimate)</th></tr>' + ''.join(rows)
            + '</table><table><tr><th>profile</th><th>band</th><th>peak I-units</th>'
            '<th>standard states</th><th>wavelength search (mill; after release)</th>'
            '<th>on a table</th></tr>'
            + ''.join(brow) + '</table><p class="warn">'
            + _e(' '.join(bf.get('limitations') or [])) + '</p>')


def _surface_cycle_chart(rc):
    cols = (C_FB, C_ACT, C_THR)
    cyc = [c for c in rc.get('cycles') or [] if c.get('surface_temperature_k')]
    if not cyc:
        return ''
    key = [(f'{c["station"]} (z {_f(c["z_m"], digits=4)} m)', col, '', 'line')
           for c, col in zip(cyc, cols)]
    c2 = _Chart2('Roll surface temperature within one revolution', key, 300)
    ys = [t for c in cyc for t in c['surface_temperature_k']]
    lo, hi = min(ys), max(ys)
    pad = 0.05 * (hi - lo or 1.0)
    c2.axes(_Axis(0.0, 360.0, ML, W - MR), _Axis(lo - pad, hi + pad, c2.h - MB, c2.mt),
            'angle from the bite exit, direction of rotation [deg]', 'surface temperature [K]')
    for c, col in zip(cyc, cols):
        pts = sorted(zip(c['angle_from_bite_exit_deg'], c['surface_temperature_k']))
        c2.poly(pts, col, '', 1.8)
    return _wide(c2.render('skin'))


def _surface_cycle_block(w):
    """SPEC18 package 10: "Roll surface within one revolution" (nothing without a layout)."""
    rc = w.get('roll_surface_cycle')
    if not isinstance(rc, dict) or rc.get('not_supplied'):
        return ''
    out = ['<h3>Roll surface within one revolution</h3>']
    if _bad(rc):
        return ''.join(out) + _state_p(_bad(rc))
    out.append('<p class="note">One-way skin layer on top of the circumferential-mean roll '
               'temperature: it changes no stripe, shape or score. Layout used (angles from the '
               'bite exit in the direction of rotation; ' + _e(rc.get('layout_provenance') or '')
               + '): ' + _e('; '.join(f'{x["region"]} {x["start_deg"]:.1f} to '
                                      f'{x["end_deg"]:.1f} deg'
                                      for x in rc.get('layout_used') or [])) + '.</p>')
    out.append(_surface_cycle_chart(rc))
    rows = [[_e(c['station']), _f(c['z_m'], digits=4, unit='m'),
             _f(c['bite_entry_temperature_k'], digits=5, unit='K'),
             _f(c['bite_exit_temperature_k'], digits=5, unit='K'),
             _f(c['minimum_temperature_k'], digits=5, unit='K'),
             _f(c['mean_surface_temperature_k'], digits=5, unit='K'),
             _f(c['mean_model_surface_temperature_k'], digits=5, unit='K')]
            for c in rc.get('cycles') or []]
    out.append(_table(('station', 'z', 'before the bite', 'after the bite', 'lowest', 'mean',
                       'mean of the model'), rows, 'num'))
    ts = rc.get('time_scales') or {}
    out.append(f'<p>Time scales of this model: one revolution {_f(ts.get("per_revolution_s"))} '
               f's (skin depth {_f(ts.get("skin_depth_m"), 1e3, 3, "mm")}), surface film '
               f'{_f(ts.get("surface_film_s"))} s, roll body {_f(ts.get("bulk_s"))} s. The '
               'published flatness response to one cooling zone is about 20 s [Dohmae & Okamura '
               '2012]: a comparison, not an explanation.</p>')
    if rc.get('bias_sentence'):
        out.append(f'<p class="warn">{_e(rc["bias_sentence"])}</p>')
    return ''.join(out)


def _roll_profile_block(r, w):
    """SPEC17 package 8 (G13): a measured roll ground profile through the existing transfer."""
    rp = w.get('roll_profile')
    if not isinstance(rp, dict):
        return ''
    head = '<h3>Measured roll profile</h3>'
    if rp.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(rp.get('error')))
    if rp.get('not_supplied'):
        return (head + '<p>No measured roll profile (width_model.roll_ground_profile): a '
                'grinder report of one roll can be put through the same transfer as a thermal '
                'stripe.</p>')
    if rp.get('status') == 'NOT_ASSESSABLE':
        return head + _state_p('Not assessable: ' + str(rp.get('reason')))
    zp = rp['removed_polynomial_z_m']
    meas, poly = rp['measured_on_strip_m'], rp['removed_polynomial_m']
    loc = rp['local_radius_deviation_m']
    key = [('measured radius deviation', C_HEALTHY, '', 'line'),
           ('removed polynomial (crown / camber, not used here)', C_COMP, '7 4', 'line'),
           ('local deviation (put through the transfer)', C_ACT, '', 'thick')]
    key_parts, rows_k = _key2(key)
    top = 14 + 15 * rows_k + 10
    bot = top + 180
    height = bot + MB
    sx = _Axis(zp[0], zp[-1], ML, W - MR)
    vals = [v * 1e6 for v in meas + poly + [loc[i] for i in range(len(loc))] if _ok(v)] + [0.0]
    lo, hi = min(vals), max(vals)
    pad = 0.08 * (hi - lo or 1.0)
    sy = _Axis(lo - pad, hi + pad, bot, top)
    c = [f'<svg viewBox="0 0 {W} {height}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="measured roll profile"><title>Measured roll radius '
         'deviation, removed polynomial and local deviation</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" '
         'fill="#fbfcfe" stroke="#9aa5b8"/>']
    for v in sy.ticks():
        c.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        c.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    loc_strip = [v for x, v in zip(rp['z_m'], loc) if zp[0] - 1e-12 <= x <= zp[-1] + 1e-12]
    z_strip = [x for x in rp['z_m'] if zp[0] - 1e-12 <= x <= zp[-1] + 1e-12]
    for xs, ys, col, dash, wd in ((zp, meas, C_HEALTHY, '', 1.6), (zp, poly, C_COMP, '7 4', 1.6),
                                  (z_strip, loc_strip, C_ACT, '', 2.6)):
        c.append(f'<polyline points="{_pts(xs, [v * 1e6 for v in ys], sx, sy)}" fill="none" '
                 f'stroke="{col}" stroke-width="{wd}" stroke-dasharray="{dash}"/>')
    cy = (top + bot) / 2
    c.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">radius deviation [µm]</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">position on the barrel [m]</text>')
    c += key_parts
    c.append('</svg>')
    srows = []
    for s in rp.get('stripe_table') or []:
        fb = s.get('with_feedback') or {}
        srows.append([_f(s['position_m'], 1, 4) + ' m', _um(s['peak_radius_deviation_m']),
                      _mm2(s.get('width_at_half_peak_m'), 3), _f(fb.get('peak_i_units'), 1, 4),
                      _txt(fb.get('state')), _txt(fb.get('state_after_tension_release'))])
    sm = _get(r, 'measurement', 'shapemeter') or {}
    shp = next((x for x in sm.get('profiles') or [] if x.get('name') == 'roll_ground_profile'),
               None)
    sm_line = ''
    if shp:
        sm_line = ('<p>Shapemeter readings: '
                   + _e('; '.join(f'{_f(b["peak_i_units"], 1, 3)} I-units at '
                                  f'{_f(b["peak_position_m"], 1, 4)} m reads '
                                  f'{_f(b["zone_reading_i_units"], 1, 3)} '
                                  f'({b["shows"]})' for b in shp['bands']) or 'no band')
                   + ' (section "What a shapemeter would show").</p>')
    stc = rp.get('stiffness_check') or {}
    st_line = ''
    if _ok(stc.get('roll_term_pa')):
        st_line = (f'<p class="note">Stiffness indicator: strip foundation modulus '
                   f'{_f(stc.get("strip_foundation_modulus_pa"), 1e-9, 4)} kN/mm² against the '
                   f'roll term {_f(stc["roll_term_pa"], 1e-9, 4)} kN/mm² at '
                   f'{_mm2(stc.get("wavelength_m"), 3)} (ratio '
                   f'{_f(stc.get("ratio_strip_to_roll"), 1, 3)}); published: '
                   f'{_e(stc.get("published_context"))}. {_e(stc.get("basis"))}.</p>')
    return (head + f'<p>Supplied profile ({_e(rp["provenance"])}), de-trended with a polynomial '
            f'of order {_e(rp["detrend_order"])} (peak-to-peak '
            f'{_um(rp["removed_polynomial_peak_to_peak_m"])} removed; it belongs to the crown '
            f'model and is not used here), on {_e(rp["rolls_carrying"])} roll(s); with '
            f'feedback the largest band is {_f(rp.get("feedback_peak_i_units"), 1, 4)} '
            f'I-units (compliance only {_f(rp.get("compliance_only_peak_i_units"), 1, 4)}, '
            f'rigid bound {_f(rp.get("rigid_transfer_bound_i_units"), 1, 4)}).</p>'
            + _wide(''.join(c))
            + _table(['stripe peak', 'radius deviation', 'half-peak width', 'I with feedback',
                      'in the mill', 'after tension release'], srows)
            + sm_line + st_line + _roll_profile_checks(rp)
            + '<p class="warn">' + _e(' '.join(rp.get('limitations') or [])) + '</p>')


def _roll_profile_checks(rp):
    """SPEC20 parts 3 and 4: de-trending order and station grid of a measured profile."""
    out = []
    ds = rp.get('detrend_sensitivity')
    if isinstance(ds, dict):
        out.append(f'<p>De-trending with order 2 finds {len(ds["bands_order_2"])} band(s), '
                   f'with order 4 {len(ds["bands_order_4"])}; the local deviation differs by '
                   f'up to {_um(ds["largest_local_deviation_difference_m"])} at '
                   f'{_f(ds["largest_difference_position_m"], 1, 4)} m.</p>')
        if ds.get('sentence'):
            out.append(f'<p class="warn">{_e(ds["sentence"])}</p>')
    g = rp.get('grid')
    if isinstance(g, dict) and g.get('sentence'):
        out.append(f'<p class="warn">The station grid: {_e(g["sentence"])}.</p>')
    return ''.join(out)


def _friction_stripe_block(w):
    """SPEC17 package 7: a friction or oil-film stripe as a band source (screening)."""
    fs = w.get('friction_stripes')
    if not isinstance(fs, dict):
        return ''
    head = '<h3>A friction or oil-film stripe as a band source</h3>'
    if fs.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(fs.get('error')))
    if fs.get('not_supplied'):
        return (head + '<p>No friction-stripe screen requested '
                '(width_model.friction_stripe_screen): a local friction or oil-film difference '
                'across the width is a second band source beside the roll bump.</p>')
    if fs.get('status') == 'NOT_ASSESSABLE' and not fs.get('per_pass'):
        return head + _state_p('Not assessable: ' + str(fs.get('reason')))
    rows = []
    for x in fs.get('per_pass') or []:
        if 'rejected' in x:
            rows.append([_e(x['label']), _f(x['exit_thickness_m'], 1e6, 3), '–', '–', '–',
                         '–', f'<em>rejected: {_e(x["rejected"])}</em>'])
            continue
        mark = []
        if x.get('is_case_pass'):
            mark.append('case pass')
        if x.get('bite_credibility'):
            mark.append(_txt(x['bite_credibility']))
        rows.append([_e(x['label']), _f(x['exit_thickness_m'], 1e6, 3),
                     _f(x['force_per_width_n_m'], 1e-3, 4),
                     _f(x['load_exponent_in_friction'], 1, 3),
                     _f(x['i_units_per_percent_friction_with_feedback'], 1, 3),
                     _f(x['i_units_per_percent_friction_compliance_only'], 1, 4),
                     _e(', '.join(mark)) or ''])
    out = [head, '<p>A local difference of friction at one width position (roughness, roll '
           'coating, oil supply or temperature) changes the local roll force like a roll bump. '
           'I-units at the centre of a 1 % friction stripe (Gaussian, half-peak width '
           f'{_mm2(fs.get("reference_half_peak_width_m"), 3)}), with the exit-tension feedback '
           'and compliance only; both levels belong together.</p>',
           _table(['pass', 'exit gauge [µm]', 'F/w [kN/m]', 'load exponent in friction',
                   'I per +1 % friction, with feedback', 'I per +1 % friction, compliance only',
                   'marks'], rows),
           f'<p>{_e(fs.get("trend_text"))}</p>']
    cp = fs.get('case_pass') or {}
    ref = fs.get('reference') or {}
    if cp:
        thr = ref.get('friction_change_fraction_for_reporting_threshold') or 0
        out.append(f'<p>Case pass: load exponent {_f(cp.get("load_exponent_in_friction"), 1, 3)}'
                   f' against the published {_e(cp.get("published_load_exponent"))} '
                   f'{_e(cp.get("published_load_exponent_note"))}; about '
                   f'{_f(100 * thr, 1, 2)}'
                   ' % friction difference reaches the 2 I-unit threshold with the feedback.</p>')
    out.append(f'<p class="note">{_e(fs.get("sign_note"))}</p>')
    st = fs.get('stripes') or []
    if st:
        srows = [[_e(s.get('label') or str(s['index'] + 1)), _f(s['position_m'], 1, 4) + ' m',
                  _mm2(s['half_peak_width_m'], 3), _f(100 * s['friction_change_fraction'], 1, 3)
                  + ' %', _f(s['peak_local_thickness_change_m'], 1e9, 3) + ' nm',
                  _f(s['peak_i_units'], 1, 4), _txt(s['state']),
                  _txt(s['state_after_tension_release'])] for s in st]
        out.append('<p>Supplied stripes (case pass, with feedback):</p>'
                   + _table(['stripe', 'position', 'half-peak width', 'friction change',
                             'thickness change', 'peak [I]', 'in the mill',
                             'after tension release'], srows))
    else:
        out.append('<p>No stripe supplied: the table above is the sensitivity only.</p>')
    cv = fs.get('conversion_placeholder')
    if isinstance(cv, dict):
        out.append('<div class="warn"><p><strong>Placeholder friction closure, not fitted '
                   '(PLACEHOLDER_FRICTION_CLOSURE_NOT_FITTED):</strong> per kelvin of oil '
                   f'temperature dmu = {_f(cv["friction_change_per_kelvin_oil"], 1, 3)} '
                   f'({_f(100 * (cv["friction_change_per_kelvin_oil_fraction"] or 0), 1, 3)} % '
                   'of the friction used); per +10 % roll roughness dmu = '
                   f'{_f(cv["friction_change_per_10_percent_roll_roughness"], 1, 3)}. '
                   f'{_e(cv["note"])}</p></div>')
    out.append('<p class="warn">' + _e(' '.join(fs.get('limitations') or [])) + '</p>')
    return ''.join(out)


def _local_chart(ls):
    z = ls['z_m']
    lines = [('roll growth', ls.get('roll_growth_i_units'), C_FB, '', 2.0),
             ('oil film', ls.get('film_i_units'), C_ACT, '7 4', 1.6),
             ('softer metal', ls.get('flow_stress_i_units'), C_THR, '2 3', 1.6),
             ('strip temperature (hot only)', ls.get('strip_temperature_i_units'), C_EVENT,
              '9 3 2 3', 1.6),
             ('mechanical net', ls.get('mechanical_net_i_units'), C_OBS, '', 3.0),
             ('as measured hot', ls.get('as_measured_hot_i_units'), C_COMP, '4 2', 2.0)]
    lines = [x for x in lines if isinstance(x[1], list) and len(x[1]) == len(z)]
    key_parts, rows = _key2([(a, c, d, 'thick' if wd >= 3 else 'line')
                             for a, _, c, d, wd in lines])
    top = 14 + 15 * rows + 10
    bot = top + 200
    sx = _Axis(z[0], z[-1], ML, W - MR)
    vals = [v for x in lines for v in x[1] if _ok(v)] + [0.0]
    lo, hi = min(vals), max(vals)
    pad = 0.08 * (hi - lo or 1.0)
    sy = _Axis(lo - pad, hi + pad, bot, top)
    c = [f'<svg viewBox="0 0 {W} {bot + MB}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="local sources of a hot roll stripe"><title>Roll growth, '
         'oil film, softer metal and strip temperature terms and their sums</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" '
         'fill="#fbfcfe" stroke="#9aa5b8"/>']
    for v in sy.ticks():
        c.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        c.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for _, ys, col, dash, wd in lines:
        c.append(f'<polyline points="{_pts(z, ys, sx, sy)}" fill="none" stroke="{col}" '
                 f'stroke-width="{wd}" stroke-dasharray="{dash}"/>')
    cy = (top + bot) / 2
    c.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">flatness [I-units]</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">position on the barrel [m]</text>')
    c += key_parts
    c.append('</svg>')
    return ''.join(c)


def _local_row(name, x):
    def lv(a, b):
        return _f(x.get(a), 1, 3) + (f' ({_f(x.get(b), 1, 3)})' if _ok(x.get(b)) else '')
    return [_e(name), _f(x.get('position_m'), 1, 4) + ' m',
            _f(x.get('roll_growth_i_units'), 1, 3),
            lv('film_i_units', 'film_i_units_compliance_only'),
            lv('flow_stress_i_units', 'flow_stress_i_units_compliance_only')
            if x.get('flow_stress_i_units') is not None else 'missing',
            _f(x.get('strip_temperature_i_units'), 1, 3)
            if x.get('strip_temperature_i_units') is not None else 'missing',
            _f(x.get('mechanical_net_at_weight_0_i_units'), 1, 3) + ' / '
            + _f(x.get('mechanical_net_i_units'), 1, 3) + ' / '
            + _f(x.get('mechanical_net_at_weight_1_i_units'), 1, 3),
            _txt(x.get('net_sign_at_weight_0')) + ' / ' + _txt(x.get('net_sign')) + ' / '
            + _txt(x.get('net_sign_at_weight_1')),
            _f(x.get('as_measured_hot_i_units'), 1, 3)]


def _local_block(w):
    """SPEC19 packages 1 and 2: local state across the width and the local sources of a hot
    stripe. Nothing is rendered without width_model.local_coupling."""
    st, ls = w.get('local_state'), w.get('local_sources')
    if not isinstance(st, dict) or st.get('not_supplied'):
        return ''
    out = ['<h3>A hot stripe: roll growth, oil film, softer metal, strip temperature</h3>']
    if _bad(st):
        out.append(_state_p('Local state across the width ' + _bad(st)))
    else:
        a = st.get('at_largest_change') or {}
        cp = st.get('coupling') or {}
        sup = st.get('supply') or {}
        fs = a.get('flow_stress_change_fraction')
        out.append(
            '<p>Local state relative to a healthy, fully supplied header (a uniform lane at '
            'the smooth film of the pass), not a change from the starting state '
            f'({_e(st.get("roll_surface_temperature_basis"))}). At the largest roll surface '
            f'difference, {_f(a.get("roll_surface_temperature_change_k"), 1, 3)} K at '
            f'{_f(a.get("z_m"), 1, 4)} m: inlet oil {_f(a.get("inlet_temperature_change_k"), 1, 3)}'
            f' K warmer (inlet weight {_f(cp.get("inlet_roll_temperature_weight"), 1, 3)}, '
            'assumed), viscosity ratio '
            f'{_f(a.get("viscosity_ratio"), 1, 6)}, film ratio {_f(a.get("film_ratio"), 1, 4)}, '
            f'friction difference {_f(a.get("friction_change"), 1, 3)} '
            f'({_f(100 * (a.get("friction_change_fraction") or 0), 1, 3)} % of the pass '
            'friction), flow stress difference '
            + (f'{_f(100 * fs, 1, 3)} %' if _ok(fs) else
               'not evaluated (' + _e(st.get('flow_stress_change_reason')) + ')')
            + ', strip exit temperature difference '
            f'{_f(a.get("strip_exit_temperature_change_k"), 1, 3)} K (strip-to-roll coupling '
            f'{_f(cp.get("strip_roll_temperature_coupling"), 1, 3)}).'
            + (' Oil supply of a healthy nozzle: a film of '
               f'{_f(sup.get("healthy_supplied_film_m"), 1e6, 3)} µm, '
               f'{_f(sup.get("ratio_to_smooth_film"), 1, 4)} times the smooth inlet film; '
               'a nozzle starves the film below a level of '
               f'{_f(sup.get("level_below_which_starved"), 1, 3)}.'
               if not sup.get('not_supplied') and sup else '')
            + '</p>')
    if not isinstance(ls, dict) or _bad(ls):
        out.append(_state_p('Local sources ' + (_bad(ls) or 'not computed')))
        return ''.join(out)
    out.append(_wide(_local_chart(ls)))
    head = ['', 'position', 'roll growth', 'oil film (compliance only)',
            'softer metal (compliance only)', 'strip temperature',
            'mechanical net at inlet weight 0 / entered / 1', 'sign 0 / entered / 1',
            'as measured hot']
    rows = [_local_row('band of ' + _txt(b.get('band_of')), b) for b in ls.get('at_bands') or []]
    if rows:
        out.append('<p>At every band of the roll-growth term and of the mechanical net '
                   '[I-units, + loose, - tight; relative to a healthy, fully supplied header]:'
                   '</p>' + _table(head, rows, 'wrapall'))
    else:
        out.append('<p>No band of the roll-growth term or of the mechanical net.</p>')
    texts = [b.get('net_text') for b in ls.get('at_bands') or [] if b.get('net_text')]
    erows, ranges = [], []
    for e in ls.get('events') or []:
        fv = e.get('with_supply_following_valves') or {}
        for key, what in (('at_20_s', 'after about 20 s'), ('at_peak', 'at its peak')):
            x = e.get(key) or {}
            erows.append(_local_row(f'{e.get("label")} {what} '
                                    f'({_f(x.get("time_after_start_s"), 1, 3)} s)', x))
            if fv.get(key):
                erows.append(_local_row(f'{e.get("label")} {what}, oil following the valves',
                                        fv[key]))
            if x.get('net_text'):
                texts.append(f'{e.get("label")} {what}: {x["net_text"]}')
        nb = (e.get('net_bounds_i_units') or {}).get('at_20_s')
        if isinstance(nb, dict):
            # the range first: the two oil-supply bounds and the inlet weights 0 to 1
            ranges.append(
                f'{e.get("label")} after about 20 s: the net lies between '
                f'{_f(nb["smallest_over_weights_0_to_1_i_units"], 1, 3)} and '
                f'{_f(nb["largest_over_weights_0_to_1_i_units"], 1, 3)} I-units over both '
                'oil-supply bounds and inlet weights 0 to 1: '
                f'{_f(nb["held_i_units"], 1, 3)} with the oil held as before the event, '
                f'{_f(nb["following_valves_i_units"], 1, 3)} with the oil following the valves'
                + (' (opposite signs)' if e.get('sign_depends_on_oil_supply_bound') else '')
                + '.' + _oil_bound_words(e))
    texts = ranges + texts
    if erows:
        out.append('<p>Valve events, at the event\'s monitor position (changes from the '
                   'starting steady state):</p>'
                   + _table(head, erows, 'wrapall'))
    out.append(_ul([_e(t) for t in texts]))
    co = ls.get('compliance_only') or {}
    miss = ls.get('missing_terms') if isinstance(ls.get('missing_terms'), dict) else {}

    def level(term, words):
        a, b = co.get(f'{term}_peak_i_units_with_feedback'), co.get(f'{term}_peak_i_units')
        if _ok(a) and _ok(b):
            return (f'{words} peaks at {_f(a, 1, 3)} I-units with the exit-tension feedback '
                    f'and {_f(b, 1, 3)} compliance only' if term == 'film' else
                    f'{words} at {_f(a, 1, 3)} and {_f(b, 1, 3)}')
        why = miss.get(term)
        return f'{words} is not computed' + (f' ({_e(why)})' if why else '')
    out.append(f'<p>Transfer levels: {level("film", "the film term")}; '
               f'{level("flow_stress", "the softer-metal term")}. {_e(co.get("note"))}</p>')
    sens = ls.get('sensitivities') or {}
    sc = _get(ls, 'time_scales', 'model_scales') or {}
    out.append(f'<p>Force sensitivities from the {_e(sens.get("sensitivity_bite_model"))} bite '
               f'({_e(sens.get("basis"))}): load exponent '
               f'{_f(sens.get("load_exponent_in_friction"), 1, 3)} in friction, '
               f'{_f(sens.get("load_exponent_in_flow_stress"), 1, 3)} in flow stress. Time '
               f'scales: roll growth follows the roll body ({_f(sc.get("bulk_s"), 1, 3)} s); '
               'the film, softer-metal and strip-temperature terms follow the roll surface '
               f'({_f(sc.get("surface_film_s"), 1, 3)} s).</p>')
    out.append(f'<p class="note">{_e(ls.get("sign_note"))}</p>')
    out.append('<p class="warn">The film term uses a friction law whose slope has no support '
               'in data, and an oil temperature weight that was assumed. Read the signs, not '
               'the digits.</p>')
    return ''.join(out)


def _strip_temperature_block(r, w):
    """SPEC17 package 6: flatness measured hot against after cooling (supplied scan)."""
    s = w.get('strip_temperature')
    if not isinstance(s, dict):
        return ''
    head = '<h3>Strip temperature and flatness</h3>'
    if s.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(s.get('error')))
    if s.get('not_supplied'):
        from .strip_shape import ALUMINIUM_EXPANSION_PER_K
        return (head + '<p>No strip temperature scan: a 1 K hotter fibre reads about '
                f'{_f(ALUMINIUM_EXPANSION_PER_K * 1e5, digits=2)} I-units loose at the '
                'shapemeter (textbook expansion coefficient of aluminium, 23.6e-6 /K, from '
                'memory in the reports).</p>')
    z, temps = s['z_m'], s['temperature_k']
    prof = s['profiles']
    mech, hot = prof['mechanical'], prof['as_measured_hot']
    th = s['thermal_i_units']
    k = max(range(len(th)), key=lambda i: abs(th[i]))
    key = [('mechanical (model today; also after cooling)', C_FB, '', 'thick'),
           ('as measured hot (no temperature compensation)', C_ACT, '', 'line'),
           ('thermal term alone', C_EVENT, '7 4', 'line')]
    key_parts, rows = _key2(key)
    top = 14 + 15 * rows + 10
    bot = top + 200
    height = bot + MB
    sx = _Axis(z[0], z[-1], ML, W - MR)
    vals = [v for v in mech['i_units'] + hot['i_units'] + th if _ok(v)] + [0.0]
    lo, hi = min(vals), max(vals)
    pad = 0.08 * (hi - lo or 1.0)
    sy = _Axis(lo - pad, hi + pad, bot, top)
    c = [f'<svg viewBox="0 0 {W} {height}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="flatness measured hot and after cooling"><title>Flatness '
         'as measured hot and the mechanical flatness</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" '
         'fill="#fbfcfe" stroke="#9aa5b8"/>']
    for v in sy.ticks():
        c.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        c.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for ys, col, dash, wd in ((mech['i_units'], C_FB, '', 3.0), (hot['i_units'], C_ACT, '', 2.0),
                              (th, C_EVENT, '7 4', 1.6)):
        c.append(f'<polyline points="{_pts(z, ys, sx, sy)}" fill="none" stroke="{col}" '
                 f'stroke-width="{wd}" stroke-dasharray="{dash}"/>')
    cy = (top + bot) / 2
    c.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">flatness [I-units]</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">position on the barrel [m]</text>')
    c += key_parts
    c.append('</svg>')
    rows_t = []
    for name in ('mechanical', 'as_measured_hot', 'after_cooling',
                 'after_cooling_if_hot_reading_held_flat'):
        pr = prof[name]
        big = max(pr['bands'], key=lambda b: abs(b['peak_i_units']), default=None)
        rows_t.append([_e(name.replace('_', ' ')), _e(pr['meaning']),
                       _f(big['peak_i_units'], 1, 4) if big else 'below the threshold',
                       _txt(big['state']) if big else '–',
                       _txt(big['state_after_tension_release']) if big else '–'])
    sc = _get(r, 'inputs', 'width_model', 'strip_temperature') or {}
    scan = ('; '.join(f'{_f(x, 1, 3)} m {_f(v - 273.15, 1, 5)} °C'
                      for x, v in zip(sc.get('positions_m') or [], sc.get('temperature_k') or [])))
    scan = f' Scan: {_e(scan)}.' if scan else ''
    return (head + f'<p>Supplied scan ({_e(s["provenance"])}): mean '
            f'{_f(s["mean_temperature_k"] - 273.15, 1, 4)} °C, largest deviation '
            f'{_f(s["max_temperature_deviation_k"], 1, 3)} K; expansion coefficient '
            f'{_f(s["expansion_coefficient_per_k"], 1e6, 3)}e-6 /K '
            f'({_e(s["expansion_coefficient_basis"])}), '
            f'{_f(s["i_units_per_kelvin"], digits=3)} I-units per kelvin.{scan}</p>'
            + _wide(''.join(c))
            + _table(['profile', 'meaning', 'largest band peak [I]', 'in the mill',
                      'after tension release'], rows_t, 'wrapall')
            + '<p class="warn">The temperature profile was supplied, not computed. Flatness '
              'measured hot and flatness after the coil has cooled differ by the thermal term: '
              f'{_f(th[k], 1, 3)} I-units at {_f(z[k], 1e3, 4)} mm.</p>')


# ------------------------------------------------------------------------------ short-lived bands
def _visible(e):
    """(threshold [m], start, end, colour, visible time) of the visible band, or None."""
    basis = e.get('visible_time_basis')
    name, colour = {'manifest_after_tension_release': ('released', C_COMP),
                    'above_reporting_threshold_only': ('reporting', C_HEALTHY)}.get(
                        basis, ('manifest', C_THR))
    thr = e.get(f'{name}_threshold_m')
    t_on = e.get(f'time_to_{name}_threshold_s')
    if not (_ok(thr) and _ok(t_on)):
        return None
    fade = e.get(f'fade_time_below_{name}_threshold_s')
    t_off = (e.get('duration_s') or 0.0) + fade if _ok(fade) else None
    above = e.get('visible_time_s', e.get(f'time_above_{name}_threshold_s'))
    return thr, t_on, t_off, colour, above


def _event_chart(e, k):
    h = e.get('history') or {}
    ts = h.get('time_s') or []
    ys = [v * 1e6 if _ok(v) else None for v in h.get('radius_deviation_m') or []]
    if len(ts) < 2 or not any(_ok(v) for v in ys):
        return '<p>No history recorded for this event.</p>'
    dur = e.get('duration_s') or 0.0
    life = e.get('band_life_s') or e.get('band_life_lower_bound_s') or 0.0
    xmax = min(ts[-1], max(2.5 * max(dur, life), dur * 1.5, ts[1] * 10))
    sel = [(t, v) for t, v in zip(ts, ys) if _ok(v) and t <= xmax * 1.0001]
    thr = [('manifest_threshold_m', 'in-mill manifest threshold', C_THR, '4 2')]
    if _ok(e.get('released_threshold_m')):
        thr.append(('released_threshold_m', 'after-release threshold', C_COMP, '9 3 2 3'))
    vals = [v for _, v in sel] + [e[k_] * 1e6 for k_, *_ in thr if _ok(e.get(k_))] + [0.0]
    key = [(f'radius deviation at {_f(e.get("monitor_position_m"), 1, 4)} m', C_ACT, '',
            'line'),
           (f'event interval ({_f(dur)} s, nozzles off / reduced)'
            + (f'; band life {_f(life, digits=3)} s from the event start' if _ok(life) and life
               else ''), '#fde7d4', '', 'band')]
    for k_, label, colour, dash in thr:
        if _ok(e.get(k_)):
            lim = (k_ == 'released_threshold_m'
                   and e.get('released_threshold_limited_by_reporting_threshold'))
            key.append((f'{label} {_um(e[k_])}'
                        + (' (set by the 2 I-unit reporting threshold)' if lim else ''),
                        colour, dash, 'line'))
    vis = _visible(e)
    if vis:
        basis = VISIBLE_BASIS.get(e.get('visible_time_basis'), 'above the threshold')
        key.append((f'visible: {basis}', vis[3], '', 'thick'))
    c = _Chart2(f'Event {k + 1}: radius deviation against time', key, 280)
    c.axes(_Axis(0.0, xmax, ML, W - MR), _Axis(min(vals) * 1.1, max(vals) * 1.18, c.h - MB,
                                               c.mt),
           'time from the event start [s]', 'radius deviation [µm]')
    c.inner.append(f'<rect x="{c.x(0):.1f}" y="{c.mt}" width="{c.x(dur) - c.x(0):.1f}" '
                   f'height="{c.h - MB - c.mt}" fill="#fde7d4"/>')
    for k_, label, colour, dash in thr:
        v = e.get(k_)
        if not _ok(v):
            continue
        py = c.y(v * 1e6)
        c.inner.append(f'<line x1="{ML}" y1="{py:.1f}" x2="{W - MR}" y2="{py:.1f}" '
                       f'stroke="{colour}" stroke-width="1.6" stroke-dasharray="{dash}"/>')
    c.poly(sel, C_ACT, '', 2.4)
    # time the band is visible: bracket on the threshold that defines it
    if vis:
        thr_m, t_on, t_off, colour, above = vis
        py = c.y(thr_m * 1e6)
        t_off = t_off if _ok(t_off) else xmax
        c.inner.append(f'<line x1="{c.x(t_on):.1f}" y1="{py:.1f}" '
                       f'x2="{c.x(min(t_off, xmax)):.1f}" y2="{py:.1f}" stroke="{colour}" '
                       'stroke-width="5" opacity="0.55"/>')
        for t in (t_on, t_off):
            if t <= xmax:
                c.inner.append(f'<circle cx="{c.x(t):.1f}" cy="{py:.1f}" r="4" '
                               f'fill="{colour}" stroke="#111" stroke-width="0.6"/>')
        if _ok(above):
            c.inner.append(f'<text x="{c.x((t_on + min(t_off, xmax)) / 2):.1f}" '
                           f'y="{py + 17:.1f}" text-anchor="middle" class="lab" '
                           f'fill="{colour}">visible {_e(_f(above, digits=3))} s</text>')
    tp, pk = e.get('time_of_peak_s'), e.get('peak_deviation_m')
    if _ok(tp) and _ok(pk) and tp <= xmax:
        c.inner.append(f'<text x="{c.x(tp) + 6:.1f}" y="{c.y(pk * 1e6) - 6:.1f}" class="lab" '
                       f'fill="{C_ACT}">peak {_e(_um(pk))}</text>')
    note = ''
    if ts[-1] > xmax:
        note = (f'<p class="note">Time axis cut at {_f(xmax, digits=3)} s; the simulated trace '
                f'runs to {_f(ts[-1], digits=4)} s and ends at {_um(h["radius_deviation_m"][-1])}.'
                '</p>')
    return _wide(c.render(f'ev{k}')) + note


def _beyond(e):
    if 'FADE_BEYOND_ATTRIBUTION_WINDOW' in (e.get('flags') or []):
        return (f'not attributable after {_f(e.get("attribution_window_end_s"), digits=4)} s: '
                'a later event switches nozzles in the same neighbourhood')
    return 'fades beyond the run'


def _stripes_text(e):
    st = e.get('stripes') or []
    return '; '.join(f'{"governing: " if s.get("governing") else ""}'
                     f'{", ".join("#" + str(i) for i in s.get("nozzle_indices") or [])} at '
                     f'{_f(s.get("monitor_position_m"), 1, 4)} m, peak '
                     f'{_um(s.get("peak_deviation_m"))} at {_f(s.get("time_of_peak_s"), unit="s")}'
                     for s in st) or 'n/a'


def _event_table(events):
    def nozz(e):
        ids = ', '.join(f'#{i}' for i in e.get('nozzle_indices') or [])
        ps = ', '.join(_f(x, 1, 4) for x in e.get('nozzle_positions_m') or [])
        return f'{_e(ids)} at {_e(ps)} m, level {_f(e.get("level"))}'

    def rate(e, k):
        return _f(e.get(k), 1e6, 3, 'µm/s')

    def life(e):
        if _ok(e.get('band_life_s')):
            return (f'<strong>{_f(e["band_life_s"], digits=3)} s</strong> '
                    f'({_e(e.get("band_life_basis") or "")} threshold)')
        if _ok(e.get('band_life_lower_bound_s')):
            return f'> {_f(e["band_life_lower_bound_s"], digits=3)} s ({_beyond(e)})'
        return 'no band (threshold not reached)'
    def visible(e):
        v = e.get('visible_time_s')
        if _ok(v):
            return (f'<strong>{_f(v, digits=3)} s</strong> '
                    f'({_e(VISIBLE_BASIS.get(e.get("visible_time_basis"), "basis not given"))})')
        if _ok(e.get('visible_time_lower_bound_s')):
            return f'> {_f(e["visible_time_lower_bound_s"], digits=3)} s ({_beyond(e)})'
        return 'not visible' if 'visible_time_s' in e else 'n/a'

    def opt(k, unit='s'):
        return lambda e: (_f(e.get(k), unit=unit) if _ok(e.get(k)) else
                          'not reached' if k.startswith('time_to') else 'n/a')
    rows = [('start in the timeline', lambda e: _f(e.get('start_s'), unit='s')),
            ('nozzles', nozz),
            ('duration', lambda e: _f(e.get('duration_s'), unit='s')),
            ('initial growth rate, analytic',
             lambda e: rate(e, 'analytic_initial_growth_rate_m_s')),
            ('initial growth rate, simulated',
             lambda e: rate(e, 'simulated_initial_growth_rate_m_s')
             + f' (first {_f(e.get("initial_rate_window_s"))} s)'),
            ('peak radius deviation', lambda e: _um(e.get('peak_deviation_m'))
             + f' at {_f(e.get("time_of_peak_s"), unit="s")}')]
    if any(len(e.get('stripes') or []) > 1 for e in events):
        rows.append(('stripes (one monitor per group of adjacent nozzles)', _stripes_text))
    if any(e.get('flags') for e in events):
        rows.append(('attribution flags',
                     lambda e: _e(', '.join(e.get('flags') or []) or 'none')))
    rows += [('time to half peak', lambda e: _f(e.get('time_to_half_peak_s'), unit='s')),
             ('in-mill manifest threshold', lambda e: _onset_um(e, 'manifest_threshold_m')),
             ('time to the in-mill threshold',
              lambda e: _f(e.get('time_to_manifest_threshold_s'), unit='s')
              if _ok(e.get('time_to_manifest_threshold_s')) else 'not reached')]
    if any('released_threshold_m' in e for e in events):
        rows += [('after-release threshold',
                  lambda e: _onset_um(e, 'released_threshold_m')
                  + (' (set by the reporting threshold)'
                     if e.get('released_threshold_limited_by_reporting_threshold') else '')),
                 ('time to the after-release threshold', opt('time_to_released_threshold_s'))]
        if any('time_above_released_threshold_s' in e for e in events):
            rows += [('time above the after-release threshold',
                      opt('time_above_released_threshold_s')),
                     ('fade time after the event (below after-release threshold)',
                      opt('fade_time_below_released_threshold_s'))]
    rows += [('reporting threshold (2 I-units)', lambda e: _um(e.get('reporting_threshold_m'))),
             ('time to the reporting threshold',
              lambda e: _f(e.get('time_to_reporting_threshold_s'), unit='s')
              if _ok(e.get('time_to_reporting_threshold_s')) else 'not reached'),
             ('fade time after the event (below in-mill threshold)',
              lambda e: _f(e.get('fade_time_below_manifest_threshold_s'), unit='s')
              if _ok(e.get('fade_time_below_manifest_threshold_s')) else 'n/a'),
             ('time above the in-mill threshold',
              lambda e: _f(e.get('time_above_manifest_threshold_s'), unit='s')),
             ('band life (from the event start)', life),
             ('visible time', visible),
             ('state at peak, in the mill (with feedback)',
              lambda e: _short(e.get('peak_state_with_feedback')))]
    if any('peak_state_after_tension_release' in e for e in events):
        rows.append(('state at peak, after tension release',
                     lambda e: _short(e.get('peak_state_after_tension_release'))
                     if e.get('peak_state_after_tension_release') else 'n/a'))
    rows += [('flatness at peak, rigid / compliance / feedback [I]',
              lambda e: ' / '.join(_f(_get(e, 'peak_stripe_states', lv, 'peak_i_units'),
                                      digits=4)
                                   for lv in ('rigid', 'compliance_only', 'with_feedback'))),
             ('local cooling before / during',
              lambda e: f'{_f(e.get("local_htc_before_w_m2k"), digits=4)} / '
                        f'{_f(e.get("local_htc_during_w_m2k"), digits=4)} W/(m²K)')]
    body = []
    for label, fn in rows:
        cells = []
        for e in events:
            if 'shape_error' in e and label.startswith('state'):
                word = ('not assessable' if 'NOT_ASSESSABLE' in str(e['shape_error'])
                        else 'shape failed')
                cells.append(f'<em>{word}: {_e(e["shape_error"])}</em>')
            else:
                cells.append(fn(e))
        body.append([_e(label)] + cells)
    return _table(['quantity'] + [f'event {k + 1}' + (f': {_e(e["label"])}' if e.get('label')
                                                      else '')
                                  for k, e in enumerate(events)], body,
                  'num wrapall')


def _events_section(r):
    head = '<section><h2>Short-lived bands (cooling-zone switching events)</h2>'
    w = r.get('width')
    if _bad(w):
        return head + _state_p(_bad(w)) + '</section>'
    te = w.get('thermal_events')
    if not isinstance(te, dict) or _bad(te):
        return head + _state_p(_bad(te) or 'not available') + '</section>'
    events = te.get('events') or []
    obs = _get(r, 'inputs', 'observation') or {}
    out = ['<p>A spray zone switched off (or down) heats the roll locally; the band appears '
           'when the stripe crosses the threshold for a manifest buckle and disappears after '
           'the zone returns, once the stripe falls below it again. '
           f'{_e(te.get("band_life_definition") or "")}'
           + (f' {_e(te["visible_time_definition"])}' if te.get('visible_time_definition')
              else '') + '</p>']
    seen = []
    if _ok(obs.get('intermittent_duration_s')):
        seen.append(f'observed short-lived band duration '
                    f'<strong>{_f(obs["intermittent_duration_s"], digits=3)} s</strong>')
    if obs.get('lengthwise_continuity'):
        seen.append(f'lengthwise continuity: {_e(obs["lengthwise_continuity"])}')
    if seen:
        out.append('<p>Observation: ' + '; '.join(seen) + '.</p>')
    if not events:
        out.append('<p>No events.</p>')
    for k, e in enumerate(events):
        lab = f': {_e(e["label"])}' if e.get('label') else ''
        out.append(f'<h3>Event {k + 1}{lab} (nozzles '
                   f'{_e(", ".join("#" + str(i) for i in e.get("nozzle_indices") or []))}, '
                   f'{_f(e.get("duration_s"))} s)</h3>' + _event_chart(e, k))
        if e.get('neighbour_bands_text'):
            out.append(f'<p class="note">{_e(e["neighbour_bands_text"])}</p>')
    if events:
        out.append(_event_table(events))
    for name, label in (('growth_rate_note', 'Why the band appears within seconds'),
                        ('open_discrepancy', 'Open discrepancy')):
        if te.get(name):
            out.append(f'<p><strong>{_e(label)}.</strong> {_e(te[name])}</p>')
    return head + ''.join(out) + '</section>'


# ------------------------------------------------------------------------------ thin gauge
ONSET_SERIES = (
    # key, label, colour, dash, marker, key of the "limited by the reporting threshold" flag
    ('manifest_onset_stripe_height_m', 'in the mill, model stripe', C_FB, '', 'o', None),
    ('released_onset_stripe_height_m', 'after tension release, model stripe', C_FB, '2 3', 'o',
     'released_onset_limited_by_reporting_threshold'),
    ('manifest_onset_height_reference_m', 'in the mill, Gaussian reference', C_ACT, '7 4', 's',
     None),
    ('released_onset_height_reference_m', 'after tension release, Gaussian reference', C_ACT,
     '9 3 2 3', 's', 'released_onset_reference_limited_by_reporting_threshold'),
    ('reporting_onset_stripe_height_m', 'to reach 2 I-units (reporting), model stripe',
     '#6b7280', '1 3', '', None))


def _gauge_charts(rows, ref_peak=None):
    # thick -> thin by exit gauge; a not-credible extended-domain bite carries no trend line
    ok = sorted((x for x in rows if 'rejected' not in x and _ok(x.get('exit_thickness_m'))
                 and x.get('bite_credibility') != NOT_CREDIBLE),
                key=lambda x: -x['exit_thickness_m'])
    if len(ok) < 2:
        return ''
    hs = [x['exit_thickness_m'] * 1e3 for x in ok]
    xa = _Axis(min(hs) / 1.3, max(hs) * 1.3, ML, W - MR, log=True)
    series = [x for x in ONSET_SERIES if any(_ok(r.get(x[0])) for r in ok)]
    out = []
    vals = [x[k] * 1e6 for k, *_ in series for x in ok if _ok(x.get(k)) and x[k] > 0]
    ref = abs(ref_peak) * 1e6 if _ok(ref_peak) and ref_peak else None
    limited = any(x.get(lk) for *_, lk in series if lk for x in ok)
    if vals:
        key = [(lab, col, d, 'thick' if not d else 'line') for _, lab, col, d, _m, _l in series]
        if ref:
            key.append((f'model stripe peak {_f(ref)} µm: a band where it lies above a curve',
                        C_OBS, '3 3', 'line'))
            vals.append(ref)
        if limited:
            key.append(('hollow marker: limited by the reporting threshold (upper bound)',
                        '#ffffff', '', 'hollow'))
        c = _Chart2('Stripe height needed for a band against exit gauge', key, 330)
        c.axes(xa, _Axis(min(vals) / 1.5, max(vals) * 2.6, c.h - MB, c.mt, log=True),
               'exit gauge [mm] (log scale)', 'stripe height for a band [µm] (log)')
        if ref:
            c.inner.append(f'<line x1="{ML}" y1="{c.y(ref):.1f}" x2="{W - MR}" '
                           f'y2="{c.y(ref):.1f}" stroke="{C_OBS}" stroke-width="1.6" '
                           'stroke-dasharray="3 3"/>')
        _pass_labels(c, ok)
        for k, lab, col, d, mk, lk in series:
            pts = [(x['exit_thickness_m'] * 1e3, x[k] * 1e6, bool(lk and x.get(lk)))
                   for x in ok if _ok(x.get(k)) and x[k] > 0]
            if len(pts) > 1:
                c.poly([(a, b) for a, b, _ in pts], col, d, 2.4 if not d else 1.8)
            for a, b, lim in pts:
                fill = '#fff' if lim else col
                if mk == 'o':
                    c.inner.append(f'<circle cx="{c.x(a):.1f}" cy="{c.y(b):.1f}" r="4.5" '
                                   f'fill="{fill}" stroke="{col}" stroke-width="2"/>')
                elif mk == 's':
                    c.inner.append(f'<rect x="{c.x(a) - 4.5:.1f}" y="{c.y(b) - 4.5:.1f}" '
                                   f'width="9" height="9" fill="{fill}" stroke="{col}" '
                                   'stroke-width="2"/>')
        out.append(_wide(c.render('onset')))
        if limited:
            out.append('<p class="note">Hollow markers: the after-release onset there is set by '
                       'the 2 I-unit reporting threshold (a band must first be reported), so '
                       'those heights are upper bounds of the buckling onset; the stripe would '
                       'buckle after tension release at a lower height.</p>')
    iser = [('linear_feedback_i_units', 'with feedback, linear (unsaturated)', C_FB, '', 'thick'),
            ('feedback_i_units', 'with feedback, saturated (indicative only)', C_FB, '2 3',
             'line'),
            ('compliance_only_i_units', 'compliance only', C_COMP, '9 3 2 3', 'line'),
            ('shohet_townsend_half_width_i_units', 'Shohet–Townsend half-width (dead band)',
             C_THR, '7 4', 'line')]
    vals = [x[k] for k, *_ in iser for x in ok if _ok(x.get(k)) and x[k] > 0]
    if vals:
        c = _Chart2('Flatness of the same roll stripe and the flatness dead band against gauge',
                   [(lab, col, d, kind) for _, lab, col, d, kind in iser], 300)
        c.axes(xa, _Axis(min(vals) / 1.6, max(vals) * 2.8, c.h - MB, c.mt, log=True),
               'exit gauge [mm] (log scale)', 'I-units (log)')
        _pass_labels(c, ok)
        for k, lab, col, d, kind in iser:
            pts = [(x['exit_thickness_m'] * 1e3, x[k]) for x in ok if _ok(x.get(k)) and x[k] > 0]
            if len(pts) > 1:
                c.poly(pts, col, d, 3.2 if kind == 'thick' else 2.0)
            for a, b in pts:
                c.inner.append(f'<circle cx="{c.x(a):.1f}" cy="{c.y(b):.1f}" r="3.2" '
                               f'fill="{col}"/>')
        out.append(_wide(c.render('gaugei')))
    return ''.join(out)


def _pass_labels(c, rows):
    """Short pass names (first word of the label) along the top of a gauge chart."""
    items = [(c.x(x['exit_thickness_m'] * 1e3), _sc_short_label(str(x.get('label', '')))[:8])
             for x in rows]
    for tx, ty, anc, text in _place_labels(items, (c.mt + 13,), char_w=6.4):
        c.inner.append(f'<text x="{tx:.1f}" y="{ty}" text-anchor="{anc}" class="small">'
                       f'{_e(text)}</text>')


GAUGE_HEADING = 'How the result changes with gauge'
ONSET_SEARCH_CEILING_M = 50e-6   # band_width.ONSET_SEARCH_MAX_M: onsets are searched up to it
NOT_CREDIBLE = 'FORCE_OUTSIDE_REPORTED_RANGE'
GAUGE_TREND_TOL = 1.1   # thin/thick onset ratio within 1/1.1 .. 1.1: "roughly unchanged"


def _onset_direction(ok, key, limited_key):
    """(phrase, sign) for one onset column across the assessable passes, thick -> thin.
    sign: -1 falls toward the thin pass, +1 rises, 0 roughly unchanged, None not stated."""
    vals = [x.get(key) for x in ok]
    above = []
    if not all(_ok(v) and v > 0 for v in vals):
        # SPEC12 stage A: an onset not reached on the THIN end of the assessable passes lies
        # above the engine's 50 um search ceiling (a lower bound); anything else is not stated
        n = len(vals)
        while n and not (_ok(vals[n - 1]) and vals[n - 1] > 0):
            n -= 1
        if n < 1 or n == len(vals) or not all(_ok(v) and v > 0 for v in vals[:n]):
            return 'is not stated (not reached on every assessable pass)', None
        if any(_ok(x.get(key[:-2] + '_domain_limit_m')) for x in ok[n:]):
            # the search ended at the feedback model's domain, not at the ceiling: no bound
            return ('is not stated (on ' + ', '.join(str(x.get('label', '')) for x in ok[n:])
                    + ' the search ended where the feedback model leaves its domain)'), None
        above = [str(x.get('label', '')) for x in ok[n:]]
        vals = vals[:n] + [ONSET_SEARCH_CEILING_M] * (len(vals) - n)
    a, b = vals[0], vals[-1]
    lim = [bool(limited_key and x.get(limited_key)) for x in ok]
    ua = ('≤ ' if lim[0] else '') + _um(a)
    ub = ('≤ ' if lim[-1] else '') + _um(b)
    q = b / a
    steps = [y / x for x, y in zip(vals, vals[1:])]
    if q < 1 / GAUGE_TREND_TOL:
        sign, verb = -1, 'falls'
        every = all(t < 1 for t in steps)
    elif q > GAUGE_TREND_TOL:
        sign, verb = 1, 'rises'
        every = all(t > 1 for t in steps)
    else:
        return f'is roughly unchanged ({ua} to {ub}, x{_f(q, digits=2)})', 0
    note = ('on every pass' if every else 'overall, not on every pass') if len(vals) > 2 else ''
    if any(lim):
        note += ('; ' if note else '') + 'reporting-threshold upper bounds'
    if above:
        ub = f'above {_um(ONSET_SEARCH_CEILING_M)}'
        note += (('; ' if note else '') + 'not reached within the '
                 f'{_um(ONSET_SEARCH_CEILING_M)} search on ' + ', '.join(above))
        return (f'{verb} from {ua} to {ub} (x{_f(q, digits=2)} or more'
                f'{", " + note if note else ""})', sign)
    return f'{verb} from {ua} to {ub} (x{_f(q, digits=2)}{", " + note if note else ""})', sign


def gauge_direction(g):
    """Public name (SPEC16) of the gauge-direction sentence: one sentence on the direction of
    the gauge trend for this case, from the ``width.gauge_trend`` rows ``g``."""
    return _gauge_direction(g)


def _gauge_direction(g):
    """One sentence on the direction of the gauge trend for this case, from the rows."""
    rows = [x for x in g.get('rows') or [] if isinstance(x, dict)]
    ok = sorted((x for x in rows if 'rejected' not in x and _ok(x.get('exit_thickness_m'))
                 and x.get('bite_credibility') != NOT_CREDIBLE),
                key=lambda x: -x['exit_thickness_m'])     # thick -> thin by exit gauge
    bad = [str(x.get('label', '')) for x in rows if 'rejected' in x]
    tail = (' Not assessable (excluded from the direction): ' + ', '.join(bad) + '.') if bad else ''
    nc = [x for x in rows if x.get('bite_credibility') == NOT_CREDIBLE]
    if nc:
        # SPEC12 B: an extended-domain bite with a force outside the reported battery-foil
        # range carries no trend; the row stays in the table
        tail += (' Not credible (excluded from the direction): '
                 + '; '.join(f'{x.get("label", "")} (extended-domain bite force '
                             f'{_f(x.get("separating_force_per_width_n_m"), 1e-6, 3)} kN/mm, '
                             f'x{_f(x.get("bite_force_ratio_to_reported_range"), digits=2)} '
                             'the nearer end of the 0.9-2.3 kN/mm reported for battery-foil '
                             'passes)' for x in nc) + '.')
    if len(ok) < 2:
        return 'Fewer than two assessable passes: no gauge direction stated.' + tail
    mill, sm = _onset_direction(ok, 'manifest_onset_stripe_height_m', None)
    rel, sr = _onset_direction(ok, 'released_onset_stripe_height_m',
                               'released_onset_limited_by_reporting_threshold')
    signs = {sm, sr}
    if signs == {-1}:
        verdict = 'thinner is worse for this mechanism in the model'
    elif signs == {1}:
        verdict = 'thinner is less sensitive for this mechanism in the model'
    elif signs == {0}:
        verdict = 'gauge makes little difference for this mechanism in the model'
    elif None in signs:
        verdict = 'the direction is not fully determined'
    else:
        verdict = 'the direction is mixed for this mechanism in the model'
    a, b = ok[0], ok[-1]
    return (f'Direction for this case (model stripe, thick to thin, {a.get("label", "")} to '
            f'{b.get("label", "")}): the in-mill onset stripe height {mill}, and the '
            f'after-release onset {rel}; {verdict}.' + tail)


def _gauge_section(r):
    head = f'<section><h2>{GAUGE_HEADING}</h2>'
    w = r.get('width')
    if _bad(w):
        return head + _state_p(_bad(w)) + '</section>'
    g = w.get('gauge_trend')
    if not isinstance(g, dict) or _bad(g):
        return head + _state_p(_bad(g) or 'not available') + '</section>'
    rows = g.get('rows') or []
    ref_desc = g.get('reference_stripe_description') or g.get('onset_50mm_reference_basis')
    out = [f'<p class="lead">{_e(_gauge_direction(g))}</p>',
           f'<p>{_e(g.get("text") or "")}</p>']
    if g.get('own_stripe_text'):
        out.append(f'<p><strong>The stripe each pass would produce itself.</strong> '
                   f'{_e(g["own_stripe_text"])}</p>')
    if g.get('bite_free_text'):
        out.append(f'<p><strong>Bite-free thresholds.</strong> {_e(g["bite_free_text"])}</p>')
    out += [
           f'<p class="note">Model stripe: {_e(g.get("reference_stripe_basis") or "n/a")} '
           f'(peak {_um(g.get("reference_stripe_peak_m"))} at '
           f'{_f(g.get("reference_stripe_position_m"), 1, 4)} m). Reference stripe: '
           f'{_e(ref_desc or "n/a")}.</p>']
    out.append(_gauge_charts(rows, g.get('reference_stripe_peak_m')))

    def onset(x, k, lk=None):
        v = _onset_um(x, k)
        return ('≤ ' + v + ' (limited)') if lk and x.get(lk) else v
    cols = [('in the mill', lambda x: _short(x.get('state'))
             + (' (feedback saturated)' if x.get('saturated') else '')),
            ('after tension release', lambda x: _short(x.get('state_after_tension_release'))
             if x.get('state_after_tension_release') else 'n/a'),
            ('utilisation mill / released',
             lambda x: f'{_util(x.get("buckling_utilisation"))} / '
                       f'{_util(x.get("released_buckling_utilisation"))}')]
    short = {'manifest_onset_stripe_height_m': 'onset in mill, model',
             'released_onset_stripe_height_m': 'onset released, model',
             'manifest_onset_height_reference_m': 'onset in mill, Gaussian',
             'released_onset_height_reference_m': 'onset released, Gaussian',
             'reporting_onset_stripe_height_m': '2 I-units, model'}
    for k, lab, *_r, lk in ONSET_SERIES:
        if any(k in x for x in rows):
            cols.append((short.get(k, lab), lambda x, k=k, lk=lk: onset(x, k, lk)))
    if any('reporting_onset_height_reference_m' in x for x in rows):
        cols.append(('2 I-units, Gaussian',
                     lambda x: _um(x.get('reporting_onset_height_reference_m'))))
    cols += [('linear feedback [I]', lambda x: '<strong>' + _f(x.get('linear_feedback_i_units'),
                                                               digits=3) + '</strong>'),
             ('saturated feedback [I] (indicative)',
              lambda x: _f(x.get('feedback_i_units'), digits=3) if x.get('saturated')
              else 'not saturated'),
             ('compliance only [I]', lambda x: _f(x.get('compliance_only_i_units'), digits=4)),
             ('S–T half-width [I]',
              lambda x: _f(x.get('shohet_townsend_half_width_i_units'), digits=3)),
             ('band buckling stress', lambda x: _mpa(x.get('band_buckling_stress_pa'))),
             ('effective buckling width', lambda x: _mm2(x.get('effective_buckling_width_m'))),
             ('critical ridge height (coil)', lambda x: _um(x.get('critical_ridge_height_m')))]
    # bite-free columns: shown for a pass without a roll bite too; the span thresholds exist
    # only for foil-regime cases or schedules with such a pass
    free = {'S–T half-width [I]', 'critical ridge height (coil)'}
    for key, label, fn in (
            ('trough_critical_lateral_stress_exit_span_pa', 'trough onset, exit / entry span',
             lambda x: f'{_f(x.get("trough_critical_lateral_stress_exit_span_pa"), 1e-3, 3)}'
                       f' / {_f(x.get("trough_critical_lateral_stress_entry_span_pa"), 1e-3, 3)}'
                       ' kPa'),
            ('roller_wrinkle_critical_lateral_stress_exit_span_pa',
             'roller-wrinkle threshold, exit / entry span',
             lambda x: _mpa(x.get('roller_wrinkle_critical_lateral_stress_exit_span_pa'))
             + ' / ' + _mpa(x.get('roller_wrinkle_critical_lateral_stress_entry_span_pa')))):
        if any(key in x for x in rows):
            cols.append((label, fn))
            free.add(label)
    body = []
    for x in rows:
        mark = ''
        if x.get('bite_credibility') == NOT_CREDIBLE:
            mark = (' <em>(bite NOT CREDIBLE: force '
                    f'×{_f(x.get("bite_force_ratio_to_reported_range"), digits=2)} outside the '
                    'reported battery-foil range; excluded from the direction)</em>')
        elif x.get('bite_credibility'):
            mark = (' <em>(extended-domain bite: force inside the reported battery-foil range, '
                    'unvalidated)</em>')
        lead = [_e(x.get('label', '')) + mark, _mm2(x.get('exit_thickness_m')),
                _mpa(x.get('exit_tension_pa'))]
        if 'rejected' in x:
            outside = bool(x.get('rejected_outside_model_range'))
            cells, first = [], True
            for name, fn in cols:
                if name in free:
                    cells.append(fn(x))
                elif first:
                    cells.append(f'<em>{"not assessed" if outside else "no roll-bite result"}'
                                 f': {_e(x["rejected"])}</em>')
                    first = False
                else:
                    cells.append(f'<em>{"not assessed" if outside else "no roll-bite result"}'
                                 '</em>')
            body.append(lead + cells)
            continue
        body.append(lead + [fn(x) for _, fn in cols])
    out.append(_table(['pass', 'exit gauge', 'exit tension'] + [c for c, _ in cols], body,
                      'num wrapall'))
    out.append('<p class="note">Onset columns: stripe height for a band in the mill and after '
               'tension release, for the model stripe shape and the Gaussian reference; '
               '"2 I-units": height to reach the reporting threshold; "≤ ... (limited)": set by '
               'the reporting threshold, an upper bound. Buckling utilisation is shown only '
               'below 1: above 1 the band has buckled and the feedback saturation inflates the '
               'number.</p>')
    return head + ''.join(out) + '</section>'


# ------------------------------------------------------------------------------ process
def _logged_friction_row(r, label):
    """SPEC26: the ``process.route_friction`` row of a pass whose friction was left empty for
    a logged roll force (``label``: 'case pass' or a route row's label), else None. A pass
    with an entered friction gives None, so its cells render as before."""
    inputs = r.get('inputs') or {}
    src = (inputs.get('pass') if label == 'case pass' else
           next((x for x in inputs.get('schedule') or [] if x.get('label') == label), None))
    if not isinstance(src, dict) or src.get('friction_coefficient') is not None:
        return None
    return next((x for x in _get(r, 'process', 'route_friction', 'rows') or []
                 if x.get('label') == label), None)


def _fric_cell(r, label, text):
    """A cell that prints a pass's friction: as before, or for a friction left empty the
    friction used with where it came from (never a blank or a null)."""
    row = _logged_friction_row(r, label)
    if row is None:
        return text
    from . import band_process as bproc
    return _e(bproc.friction_cell_words(row))


def _friction_chart(fc, used=None, sup_words=None):
    pts = [(q['exit_speed_m_s'], q['friction_coefficient']) for q in fc.get('points') or []
           if _ok(q.get('exit_speed_m_s')) and _ok(q.get('friction_coefficient'))]
    if len(pts) < 2:
        return ''
    sup = fc.get('supplied_friction_coefficient')
    u_op, mu_op = fc.get('operating_exit_speed_m_s'), fc.get('operating_friction_coefficient')
    key = [('placeholder closure mu(u) (slope is the useful output)', C_FB, '', 'line')]
    if _ok(u_op) and _ok(mu_op):
        key.append((f'closure at the operating speed {_f(u_op)} m/s: {_f(mu_op)}', C_ACT, '',
                    'dot'))
    if _ok(sup):
        key.append((sup_words or f'supplied friction {_f(sup)}', C_THR, '7 4', 'line'))
    if _ok(used) and _ok(u_op):
        key.append((f'used in the model at the operating speed: {_f(used)}', C_THR, '',
                    'square'))
    c = _Chart2('Friction against exit speed', key, 300)
    ys = [b for _, b in pts] + [v for v in (sup, used) if _ok(v)]
    lo, hi = min(ys), max(ys)
    pad = 0.08 * (hi - lo or 0.01)
    c.axes(_Axis(pts[0][0], pts[-1][0], ML, W - MR, log=True),
           _Axis(max(0.0, lo - pad), hi + pad, c.h - MB, c.mt),
           'exit speed [m/s] (log scale)', 'friction coefficient [-]')
    c.poly(pts, C_FB, '', 2.4)
    if _ok(sup):
        py = c.y(sup)
        c.inner.append(f'<line x1="{ML}" y1="{py:.1f}" x2="{W - MR}" y2="{py:.1f}" '
                       f'stroke="{C_THR}" stroke-width="1.8" stroke-dasharray="7 4"/>')
    if _ok(u_op) and _ok(mu_op):
        c.vline(u_op, '#111', '3 3', f'operating {_f(u_op)} m/s',
                c.mt + 14, 'end' if c.x(u_op) > W / 2 else 'start')
        if _ok(used):
            c.inner.append(f'<rect x="{c.x(u_op) - 5:.1f}" y="{c.y(used) - 5:.1f}" width="10" '
                           f'height="10" fill="{C_THR}" stroke="#111" stroke-width="0.6"/>')
        c.inner.append(f'<circle cx="{c.x(u_op):.1f}" cy="{c.y(mu_op):.1f}" r="5.5" '
                       f'fill="{C_ACT}" stroke="#111" stroke-width="0.8"/>')
    return _wide(c.render('fric'))


def _friction_chart_words(r):
    """The chart's label for the pass under study's friction when it was left empty for a
    logged roll force (None: the label as before)."""
    row = _logged_friction_row(r, 'case pass')
    if row is None:
        return None
    from . import band_process as bproc
    return 'friction of the pass ' + bproc.friction_cell_words(row)


def _sub_bad(sec, name):
    b = _bad(sec)
    return _state_p(f'{name} {b}') if b else ''


def _process_section(r):
    head = '<section><h2>Process: friction, flow stress, pass heating</h2>'
    pr = r.get('process')
    out = []
    if _bad(pr):
        out.append(_state_p(_bad(pr)))
    else:
        fc, fr = pr.get('friction_speed_curve'), pr.get('friction')
        out.append('<h3>Friction against speed</h3>')
        if _bad(fc) and _bad(fr):
            out.append(_state_p('Friction ' + _bad(fc)))
        else:
            if not _bad(fc):
                notes = [fc.get('note')] + ([fr.get('note')] if isinstance(fr, dict)
                                            and fr.get('note') else [])
                flags = sorted(set((fc.get('flags') or [])
                                   + ((fr or {}).get('flags') or [] if isinstance(fr, dict)
                                      else [])))
                ls = isinstance(fr, dict) and fr.get('status') == (
                    'UNVALIDATED_LOAD_SHARING_ON_A_PUBLISHED_CONTACT_RATIO_CURVE')
                out.append('<p class="warn"><strong>'
                           + ('Load sharing on a published curve.' if ls
                              else 'Placeholder closure.') + '</strong> '
                           + _e(' '.join(n for n in notes if n))
                           + (f' Flags: {_e(", ".join(flags))}.' if flags else '') + '</p>')
                sl = fc.get('mean_slope_per_m_s')
                sp = fc.get('mean_slope_speeds_m_s') or []
                out.append(f'<p>Mean slope {_f(sl, digits=3)} per m/s'
                           + (f' between {_f(sp[0])} and {_f(sp[-1])} m/s' if len(sp) == 2
                              else '') + '.</p>'
                           + _friction_chart(fc, _get(fr, 'operating',
                                                      'used_friction_coefficient'),
                                             _friction_chart_words(r)))
            else:
                out.append(_sub_bad(fc, 'Friction-speed curve'))
            if isinstance(fr, dict) and not _bad(fr):
                rows = []
                for x in [fr.get('operating')] + list(fr.get('schedule') or []):
                    if not isinstance(x, dict):
                        continue
                    rows.append([_e(x.get('label', '')), _f(x.get('exit_speed_m_s'), unit='m/s'),
                                 _fric_cell(r, x.get('label'),
                                            _f(x.get('supplied_friction_coefficient'))),
                                 _f(x.get('computed_friction_coefficient')),
                                 f'<strong>{_f(x.get("used_friction_coefficient"))}</strong>',
                                 _txt(x.get('regime')), _f(x.get('film_ratio'), digits=3),
                                 _f(x.get('dmu_dexit_speed_per_m_s'), digits=3)])
                out.append(_table(('pass', 'exit speed', 'supplied', 'closure (placeholder)',
                                   'used', 'regime', 'film ratio Λ', 'dμ/du [1/(m/s)]'),
                                  rows, 'num'))
            else:
                out.append(_sub_bad(fr, 'Friction per pass'))
        fs = pr.get('flow_stress')
        out.append('<h3>Flow stress per pass</h3>')
        if _bad(fs):
            out.append(_state_p(_bad(fs)))
        else:
            law = fs.get('law') or {}
            out.append(f'<p>{_e(fs.get("law_type") or "")} law '
                       f'({_e(law.get("provenance") or "")}); '
                       f'{"computed" if fs.get("use_computed_flow_stress") else "supplied"} '
                       f'values used. {_e(fs.get("note") or "")} Flags: '
                       f'{_e(", ".join(fs.get("flags") or []) or "none")}.</p>')
            rows = [[_e(x.get('label', '')),
                     f'{_mm2(x.get("entry_thickness_m"))} → {_mm2(x.get("exit_thickness_m"))}',
                     f'{_f(x.get("entry_equivalent_strain"))} → '
                     f'{_f(x.get("exit_equivalent_strain"))}',
                     _mpa(x.get('supplied_mean_flow_stress_pa'), 4),
                     _mpa(x.get('computed_mean_flow_stress_pa'), 4),
                     f'<strong>{_mpa(x.get("used_mean_flow_stress_pa"), 4)}</strong>']
                    for x in fs.get('passes') or []]
            out.append(_table(('pass', 'gauge', 'equivalent strain', 'supplied', 'computed',
                               'used'), rows, 'num'))
            out.append(_rate_temperature_block(fs))
        he = pr.get('heating')
        out.append('<h3>Pass heating</h3>')
        if _bad(he):
            out.append(_state_p(_bad(he)))
        else:
            out.append(f'<p>{_e(he.get("note") or "")}</p>')
            if he.get('operating_pass_note'):
                out.append(f'<p class="warn">{_e(he["operating_pass_note"])}</p>')
            rows = []
            for x in [he.get('operating')] + list(he.get('schedule') or []):
                if not isinstance(x, dict):
                    continue
                if x.get('rejected'):
                    rows.append([_e(x.get('label', '')), _mm2(x.get('exit_thickness_m')),
                                 _f(x.get('exit_speed_m_s'), unit='m/s'),
                                 f'<em>not assessable: {_e(x["rejected"])}</em>', '', '', '',
                                 '', '', ''])
                    continue
                t = x.get('exit_temperature_k')
                lim = x.get('temperature_limit_k')
                hot = _ok(t) and _ok(lim) and t > lim
                rows.append([_e(x.get('label', '')), _mm2(x.get('exit_thickness_m')),
                             _f(x.get('exit_speed_m_s'), unit='m/s'),
                             _f(x.get('bite_heat_per_width_w_m'), 1e-3, 4, 'kW/m'),
                             _f(x.get('plastic_power_per_width_w_m'), 1e-3, 4, 'kW/m'),
                             _f(x.get('friction_power_per_width_w_m'), 1e-3, 4, 'kW/m'),
                             _f(x.get('strip_temperature_rise_k'), digits=3, unit='K'),
                             ('<strong>' if hot else '') + _f(t, digits=4, unit='K')
                             + (f' ({_f(t - 273.15, digits=3)} °C)' if _ok(t) else '')
                             + (' above limit</strong>' if hot else ''),
                             _f(lim, digits=4, unit='K'),
                             _f(x.get('heat_to_each_work_roll_per_width_w_m'), 1e-3, 4,
                                'kW/m')])
            out.append(_table(('pass', 'exit gauge', 'exit speed', 'bite heat per width',
                               'plastic work', 'interface slip', 'strip temperature rise',
                               'strip exit temperature', 'limit', 'heat to each work roll'),
                              rows, 'num'))
            out.append(_heat_share_lines(he))
    out.append(_speed_consistent_block(r))
    out.append(_friction_identification_block(r))
    out.append(_route_friction_block(r))
    out.append(_mill_limits_block(r))
    return head + ''.join(out) + '</section>'


ML_WORDS = {'WITHIN_DECLARED_LIMIT': 'within', 'OUTSIDE_DECLARED_LIMIT': 'ABOVE THE LIMIT',
            'BELOW_DECLARED_MINIMUM': 'BELOW THE MINIMUM',
            'OUTSIDE_ENTERED_POWER_CURVE': 'speed outside the entered curve',
            'FITS_A_DECLARED_SPOOL': 'fits a spool', 'NO_MATCHING_SPOOL': 'NO MATCHING SPOOL',
            'NOT_EVALUATED_LIMIT_NOT_ENTERED': 'no limit entered',
            'NOT_EVALUATED_NO_BITE': 'no roll-gap result',
            'NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN': 'braking: limit not known',
            'NOT_EVALUATED_NO_MODEL': 'not modelled yet',
            'NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN': 'entry coil mass not known',
            'NOT_EVALUATED_COIL_NOT_ENTERED': 'no coil entered',
            'SOME_OUTSIDE': 'SOME OUTSIDE', 'ALL_EVALUATED_WITHIN': 'all checked, all within',
            'WITHIN_WHERE_EVALUATED': 'within where checked', 'NONE_EVALUATED': 'none checked'}
ML_CHECK_WORDS = {'maximum': 'maximum', 'minimum': 'minimum', 'power_curve': 'power curve',
                  'spool': 'spool', 'range': 'range'}


def _ml_value(v, unit):
    from .mill_limits import fmt
    return fmt(v, unit) if _ok(v) else 'not computed'


def _mill_limits_block(r):
    """SPEC23 package 1: the passes against the entered mill limits (nothing when the case
    has no mill_limits): one table, passes as columns, statuses as words."""
    from .mill_limits import WORDS
    ml = r.get('mill_limits')
    if not isinstance(ml, dict) or ml.get('not_supplied'):
        return ''
    out = ['<h3>Mill limits</h3>']
    if _bad(ml):
        return ''.join(out) + _state_p(_bad(ml))
    out.append('<p class="warn"><strong>Rule check against the limits you entered.</strong> '
               f'Limits from: {_e(ml.get("provenance") or "")}. Empty limits are unknown, not '
               'unlimited; one steady speed per pass.</p>')
    passes = ml.get('passes') or []
    heads = ['quantity'] + [_sc_short_label(x.get('label')) for x in passes]
    rows = [['roll-gap model'] + [_txt(x.get('bite_model')) if x.get('bite_model')
                                  else 'none' for x in passes]]
    for key, unit in (('force_n', 'N'), ('torque_per_work_roll_nm', 'N m'),
                      ('forward_slip_fraction', ''), ('roll_surface_speed_m_s', 'm/s'),
                      ('roll_mechanical_power_w', 'W'), ('motor_power_w', 'W'),
                      ('entry_reel_tension_n', 'N'), ('exit_reel_tension_n', 'N')):
        rows.append([_e(WORDS.get(key, key.replace('_', ' ')))]
                    + [_e(_ml_value(x.get(key), unit)) for x in passes])
    keys = []
    for x in passes:
        for c in x.get('checks') or []:
            if (c['quantity'], c['check']) not in keys:
                keys.append((c['quantity'], c['check']))
    for q, chk in keys:
        cells = []
        for x in passes:
            c = next((c for c in x.get('checks') or [] if (c['quantity'], c['check'])
                      == (q, chk)), None)
            word = ML_WORDS.get(c['status'], c['status']) if c else ''
            cells.append(f'<strong>{_e(word)}</strong>' if word.isupper() else _e(word))
        rows.append([_e(f'{WORDS.get(q, q)}: {ML_CHECK_WORDS.get(chk, chk)}')] + cells)
    rows.append(['pass'] + [_e(ML_WORDS.get(x.get('pass_status'), '')) for x in passes])
    out.append(_table(heads, rows, 'num'))
    for x in passes:                                             # SPEC23 package 7
        for c in x.get('checks') or []:
            if c.get('load_from') == 'full_length':
                out.append(f'<p class="note">{_e(x.get("label", ""))}, '
                           f'{_e(WORDS.get(c["quantity"], c["quantity"]))}: '
                           f'{_e(c.get("reason") or "")} {_e(c.get("basis") or "")}</p>')
    cw = ml.get('case_wide') or {}
    crow = [[_e(f'{WORDS.get(c["quantity"], c["quantity"])}: '
                f'{ML_CHECK_WORDS.get(c["check"], c["check"])}'),
             _e(ML_WORDS.get(c['status'], c['status'])), _e(c.get('reason') or '')]
            for c in cw.get('checks') or []]
    out.append('<p>Roll, strip and coil sizes (the whole case): '
               + _e(ML_WORDS.get(cw.get('status'), '')) + '.</p>')
    out.append(_table(('check', 'status', 'reason'), crow))
    flags = ml.get('flags') or []
    if flags:
        out.append(f'<p>Flags: {_e(", ".join(flags))}.</p>')
    out.append(_ul([_e(t) for t in ml.get('limitations') or []]))
    return ''.join(out)


def _ident_cell(x):
    """One identified value with its first-order interval, or the outcome."""
    if not isinstance(x, dict):
        return 'n/a'
    if x.get('value') is None:
        st = x.get('status') or ''
        return f'<em>{_txt(st)}</em>' + (f': {_e(x["reason"])}' if x.get('reason') else '')
    iv = (x.get('uncertainty') or {}).get('interval') or []
    text = _f(x['value'], digits=4) + (f' ({_f(iv[0], digits=3)} to {_f(iv[1], digits=3)})'
                                       if len(iv) == 2 else '')
    if x.get('weakly_determined'):
        text += ' <em>weakly determined</em>'
    if x.get('multiple_roots'):
        text += ' <em>several roots</em>'
    return text


def _rate_temperature_block(fs):
    """SPEC18 package 8: the strain-rate and temperature factor of the flow stress (nothing
    without ``hardening.rate_temperature``)."""
    rt = fs.get('rate_temperature')
    if not isinstance(rt, dict):
        return ''
    applied = rt.get('applied')
    out = ['<h4>Strain rate and temperature factor</h4>',
           '<p class="warn"><strong>'
           + ('Applied: the flow stress of every pass below was multiplied by this factor, and '
              'every result computed from it uses the factored value.' if applied else
              'Reported only: the flow stress used is not factored.')
           + '</strong> ' + _e(rt.get('note') or '')
           + f' Rate sensitivity {_f(rt.get("rate_sensitivity"), digits=3)} at '
           f'{_f(rt.get("reference_strain_rate_per_s"), digits=3)} /s, temperature coefficient '
           f'{_f(rt.get("temperature_coefficient_per_k"), digits=3)} /K from '
           f'{_f(rt.get("reference_temperature_k"), digits=4)} K ({_e(rt.get("provenance") or "")}).'
           '</p>']
    rows = []
    for x in fs.get('passes') or []:
        if x.get('rate_temperature_rejected'):
            rows.append([_e(x.get('label', '')), '', '', '', '',
                         f'<em>not used: {_e(x["rate_temperature_rejected"])}</em>', ''])
            continue
        if 'strain_rate_per_s' not in x:
            continue
        rows.append([_e(x.get('label', '')),
                     _f(x.get('strain_rate_per_s'), digits=4, unit='/s')
                     + ' (from the undeformed arc)',
                     _f(x.get('bite_temperature_k'), digits=4, unit='K'),
                     _e(x.get('bite_temperature_basis') or ''),
                     _f(x.get('rate_factor'), digits=4) + ' × '
                     + _f(x.get('temperature_factor'), digits=4),
                     f'<strong>{_f(x.get("rate_temperature_factor"), digits=4)}</strong>',
                     _mpa(x.get('flow_stress_with_rate_temperature_pa'), 4)])
    out.append(_table(('pass', 'strain rate', 'temperature', 'which temperature',
                       'rate × temperature factor', 'factor', 'factored flow stress'),
                      rows, 'num'))
    cons = [[_e(c.get('consumer', '')), 'yes' if c.get('uses_factor') else 'no',
             _e(c.get('how_shown', ''))] for c in rt.get('consumers') or []]
    out.append(_table(('consumer', 'uses the factored flow stress', 'how the result shows it'),
                      cons))
    return ''.join(out)


RF_MODEL_SHORT = {'hitchcock': 'sheet (Hitchcock flattening)',
                  'experimental_mattress': 'experimental foil',
                  'reduced_half_space': 'reduced half-space foil'}
RF_SOURCE_WORDS = {'entered': 'entered', 'backed_out_of_logged_force': 'backed out of your '
                   'logged roll force', 'computed_closure': 'the tool\'s friction law (not fitted)'}
RF_FLOW_STRESS_WORDS = {'entered': 'as entered', 'estimated': 'estimated',
                        'hardening_law': 'from your hardening law'}


def _rf_end(ends, side):
    e = (ends or {}).get(side)
    if not isinstance(e, dict):
        return 'not computed'
    if e.get('status') == 'FOUND':
        return _sc_g(e['value'])
    return {'ABOVE_MODEL_REACH': 'above the model\'s reach',
            'BELOW_MODEL_REACH': 'below the model\'s reach'}.get(e.get('status'),
                                                                  'refused by the model')


def _route_friction_block(r):
    """SPEC26 package 2: "Friction of the route passes", only when a pass carries a logged roll
    force (``process.route_friction``): per pass the friction used and where it came from, the
    roll-gap model, the flow stress it rests on and the friction at a 5 % different flow
    stress; under the table each pass's own sentence (which carries the roll-contact condition
    where the rolls touch)."""
    from . import band_process as bproc
    from .setup_check import q as _sc_q
    rf = (r.get('process') or {}).get('route_friction')
    if not isinstance(rf, dict) or rf.get('not_supplied'):
        return ''
    out = ['<h3>Friction of the route passes</h3>']
    if _bad(rf):
        return ''.join(out) + _state_p(_bad(rf))
    rows, words = [], []
    from .setup_check import route_friction_rows
    # by pass identity (0: the record of the pass under study), never by label: a route row
    # may be labelled 'case pass' too
    for i, x in sorted(route_friction_rows(r).items()):
        name = ('the pass under study' if i == 0 else x['label'] if x.get('label') == 'case pass'
                else _sc_short_label(x.get('label')))
        ends = x.get('flow_stress_ends') or {}
        rc = x.get('roll_contact') or {}
        used = _sc_g(x['friction_used']) if x.get('friction_used') is not None else 'no friction'
        if (x.get('friction_source') == 'backed_out_of_logged_force'
                and rc.get('status') == 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT'):
            used += (' (the upper end; from the roll contact alone '
                     + (f'{_sc_g(rc["lower_friction"])} to {used})'
                        if rc.get('lower_friction') is not None else f'at or below {used})'))
        rows.append([_e(name), _e(used),
                     _e(RF_SOURCE_WORDS.get(x.get('friction_source'), '')),
                     _e(RF_MODEL_SHORT.get(x.get('model'), 'the roll-gap model')),
                     _e(f'{_sc_q(x.get("flow_stress_used_pa"), "Pa")}, '
                        f'{RF_FLOW_STRESS_WORDS.get(x.get("flow_stress_source"), "")}'),
                     _e(f'{_rf_end(ends, "lower")} / {_rf_end(ends, "higher")}'),
                     _e(_sc_q((x.get('measured') or {}).get('measured_roll_force_n'), 'N'))])
        words.append(f'<b>{_e(name)}</b>: {_e(x.get("words") or "")}')
    out.append('<p>The friction of a pass with a logged roll force and no friction of its own '
               'is backed out of that force in the pass\'s own roll-gap model (a screening '
               'model) and then used where an entered friction would be; an entered friction is '
               'kept and the value from the force shown beside it. It rests on the flow stress '
               'of the pass: the last but one column gives it at a 5 % lower and higher flow '
               'stress.</p>')
    out.append(_table(('pass', 'friction used', 'where it came from', 'roll-gap model',
                       'flow stress', 'at 5 % lower / higher flow stress', 'logged roll force'),
                      rows, 'num'))
    out.append(_ul(words))
    out.append(_ul([_e(t) for t in rf.get('limitations') or []]))
    return ''.join(out)


def _friction_identification_block(r):
    """SPEC18 package 7: friction from the entered pass records (nothing without records)."""
    fid = (r.get('process') or {}).get('friction_identification')
    if not isinstance(fid, dict) or fid.get('not_supplied'):
        return ''
    out = ['<h3>Friction from your pass records</h3>']
    if _bad(fid):
        return ''.join(out) + _state_p(_bad(fid))
    out.append('<p class="warn"><strong>Not applied.</strong> '
               + _e(fid.get('how_to_use') or '') + '. Bite model: '
               + _txt(fid.get('bite_model')) + '; calibrated: no.</p>')
    rows = []
    for x in fid.get('rows') or []:
        j = x.get('friction_joint') or {}
        ag = x.get('agreement') or {}
        rows.append([_e(x.get('label', '')), _f(x.get('exit_speed_m_s'), unit='m/s'),
                     _ident_cell(x.get('friction_from_force')),
                     _ident_cell(x.get('friction_from_slip')),
                     _ident_cell(x.get('friction_from_torque')),
                     _f(j.get('value'), digits=4) if j.get('value') is not None
                     else _ident_cell(j),
                     _txt(ag.get('outcome')),
                     f'{_f(x.get("load_exponent_in_friction"), digits=3)} / '
                     f'{_f(x.get("slip_exponent_in_friction"), digits=3)}'])
    out.append(_table(('record', 'exit speed', 'from force', 'from slip', 'from torque',
                       'joint', 'agreement', 'load / slip exponent'), rows, 'num'))
    out.append(f'<p>{_e((fid.get("summary") or {}).get("sentence") or "")} Intervals: '
               'first-order propagation of the entered uncertainties.</p>')
    sc = fid.get('suggested_contact_friction')
    if isinstance(sc, dict) and not _bad(sc):
        out.append(f'<p>Contact friction implied by the load-sharing closure: '
                   f'{_f(sc.get("contact_friction"), digits=4)}'
                   + (f', spread {_f(sc.get("spread"), digits=3)}' if sc.get('spread') else '')
                   + (f', slope {_f(sc.get("slope_per_ln_film_ratio"), digits=3)} per unit '
                      'ln(film ratio)' if sc.get('slope_per_ln_film_ratio') is not None else '')
                   + f'. {_e(sc.get("note") or "")}</p>')
    flags = fid.get('flags') or []
    if flags:
        out.append(f'<p>Flags: {_e(", ".join(flags))}.</p>')
    return ''.join(out)


def _heat_share_lines(he):
    """SPEC18 package 9: entered against computed strip share per pass (nothing without a
    computed heat partition)."""
    lines, warn = [], []
    for x in [he.get('operating')] + list(he.get('schedule') or []):
        part = x.get('heat_partition') if isinstance(x, dict) else None
        if not isinstance(part, dict) or part.get('strip_heat_fraction_computed') is None:
            continue
        f_c, f_s = part['strip_heat_fraction_computed'], part['supplied_strip_heat_fraction']
        lines.append(f'{_e(x.get("label", ""))}: heat share to the strip: entered '
                     f'{_f(f_s, digits=2)}, computed {_f(f_c, digits=2)}')
        if abs(f_c - f_s) > 0.1:
            warn.append(_e(x.get('label', '')))
    if not lines:
        return ''
    op = (he.get('operating') or {}).get('heat_partition') or {}
    lo, hi = (op.get('measured_strip_share_foil_mill') or {}).get('range') or (0.11, 0.33)
    out = ('<p>Computed bite heat partition (interface model: lumped strip on a half-space roll, '
           'conductance of the oil film; measured on a foil mill: '
           f'{_f(lo)} to {_f(hi)}, abstract only):</p>' + _ul(lines))
    if warn:
        out += ('<p class="warn">The entered and computed strip shares differ by more than 0.1 '
                f'for {", ".join(warn)}; the '
                + ('computed' if 'STRIP_HEAT_FRACTION_COMPUTED_FROM_INTERFACE_MODEL'
                   in ((he.get('operating') or {}).get('flags') or []) else 'entered')
                + ' value drives the results.</p>')
    return out


def _speed_consistent_block(r):
    ch = r.get('chatter') or {}
    out = ['<h3>Chatter critical speed with speed-dependent friction</h3>']
    if _bad(ch):
        return ''.join(out) + _state_p('Chatter ' + _bad(ch))
    sc = ch.get('speed_consistent')
    if 'speed_consistent' not in ch:
        out.append(_state_p('not computed by this engine version'))
    elif _bad(sc):
        out.append(_state_p(_bad(sc)))
    else:
        rows = [[f'fixed friction '
                 + _fric_cell(r, 'case pass', _f(sc.get("fixed_friction_coefficient"))),
                 _f(sc.get('fixed_friction_critical_exit_speed_m_s'), digits=4, unit='m/s'),
                 _f(sc.get('fixed_friction_critical_exit_speed_without_bite_damping_m_s'),
                    digits=4, unit='m/s'), ''],
                [f'speed-consistent μ(u), {_f(sc.get("friction_used_at_operating_speed"))} at '
                 'the operating speed',
                 '<strong>' + _f(sc.get('speed_consistent_critical_exit_speed_m_s'), digits=4,
                                 unit='m/s') + '</strong>',
                 _f(sc.get('speed_consistent_critical_exit_speed_without_bite_damping_m_s'),
                    digits=4, unit='m/s'),
                 f'{_txt(sc.get("status"))} / {_txt(sc.get("status_without_bite_damping"))}']]
        beta = sc.get('bite_damping_transit_fraction')
        out.append(_table(('friction', f'critical exit speed, beta = {_f(beta)}',
                           'critical, beta = 0', 'status (beta / 0)'), rows, 'num'))
        low = sc.get('lowest_assessable_exit_speed_m_s')
        if isinstance(low, dict) and low:
            out.append('<p class="warn">Already unstable at the lowest assessable speed ('
                       + _e(', '.join(f'{k.replace("_", " ")}: {_f(v, digits=4, unit="m/s")}'
                                      for k, v in sorted(low.items())))
                       + '): the crossing lies at or below it, and the lower scan speeds have '
                       'no roll bite with the operating bite\'s model.</p>')
        out.append(f'<p class="note">{_e(sc.get("friction_law") or "")} '
                   f'{_e(sc.get("note") or "")}</p>')
    if ch.get('reliability') or _ok(ch.get('span_wave_limit_hz')):
        out.append(f'<p>Model reliability: <strong>{_txt(ch.get("reliability"))}</strong>; '
                   f'span-wave limit {_f(ch.get("span_wave_limit_hz"), digits=4, unit="Hz")} '
                   f'({_e(ch.get("span_wave_limit_basis") or "basis not given")}).</p>')
    return ''.join(out)


# ------------------------------------------------------------------------------ dynamics
def _gc_block(gc):
    out = ['<h3>Gauge control (AGC)</h3>']
    if _bad(gc):
        return out[0] + _state_p(_bad(gc))
    if gc.get('foil_regime_note'):
        out.append(f'<p class="warn">{_e(gc["foil_regime_note"])}</p>')
    inp = gc.get('inputs') or {}
    ff = inp.get('force_filter_hz')
    out.append(f'<p>Loop: bandwidth {_f(inp.get("bandwidth_hz"), unit="Hz")}, compensation '
               f'gain {_f(inp.get("compensation_gain"))}, force filter '
               f'{_f(ff, unit="Hz") if ff is not None else "none"}. '
               f'Eccentricity amplification with the loop against without: '
               f'<strong>×{_f(gc.get("eccentricity_amplification_vs_no_agc"))}</strong>. '
               f'Static numbers: {_e(gc.get("static_formulas_label") or "n/a")}.</p>')
    rows = []
    for dk, label in (('runout', 'roll run-out'), ('entry_thickness', 'incoming thickness')):
        d = gc.get(dk) or {}
        for x in d.get('responses') or []:
            rows.append([_e(label), _txt(x.get('source')), _f(x.get('frequency_hz'), digits=4),
                         _f(x.get('no_agc_exit_thickness_per_unit_disturbance')),
                         _f(x.get('with_agc_exit_thickness_per_unit_disturbance')),
                         f'<strong>{_f(x.get("agc_to_no_agc_magnitude_ratio"))}</strong>'])
    if rows:
        out.append(_table(('disturbance', 'roll order', 'frequency [Hz]',
                           'exit / disturbance, no loop [m/m]', 'with loop [m/m]',
                           'loop / no loop'), rows, 'num'))
    cl = gc.get('chatter_with_loop') or {}
    rows, flag_lines = [], []
    for k, label in (('supplied_loop', 'supplied loop'),
                     ('with_25_hz_force_filter', 'with a 25 Hz force filter')):
        x = cl.get(k)
        if not isinstance(x, dict):
            continue
        if _bad(x):
            rows.append([_e(label), f'<em>{_e(_bad(x))}</em>', '', '', '', ''])
            continue
        rows.append([_e(label), _f(x.get('critical_exit_speed_without_agc_m_s'), digits=4),
                     f'<strong>{_f(x.get("critical_exit_speed_with_agc_m_s"), digits=4)}</strong>',
                     _f(x.get('critical_speed_relative_change'), 100, 3, '%'),
                     _f(x.get('critical_exit_speed_with_agc_without_bite_damping_m_s'), digits=4)
                     + f' ({_txt(x.get("critical_status_with_agc_without_bite_damping"))})',
                     _n(x.get('stable_at_operating_speed'))])
        if x.get('flags'):
            flag_lines.append(f'{_e(label)}: {_e(", ".join(x["flags"]))}')
    if rows:
        out.append('<p><strong>Chatter critical speed with the loop.</strong> '
                   + _e(' '.join(gc.get('limitations') or [])) + '</p>')
        out.append(_table(('loop', 'u_crit, no loop [m/s]', 'u_crit with loop [m/s]', 'change',
                           'with loop, beta = 0 [m/s]', 'stable at operating speed'),
                          rows, 'num'))
        if flag_lines:
            out.append('<p class="note">Flags. ' + '; '.join(flag_lines) + '.</p>')
    sc = gc.get('speed_change_gauge_shift')
    if isinstance(sc, dict) and not _bad(sc):
        out.append(f'<p><strong>Gauge shift for the speed change</strong> '
                   f'{_f(sc.get("from_exit_speed_m_s"))} → {_f(sc.get("to_exit_speed_m_s"))} '
                   f'm/s (friction {_f(sc.get("friction_at_low_speed"))} → '
                   f'{_f(sc.get("friction_at_operating_speed"))}, placeholder closure slope): '
                   f'exit gauge {_um(sc.get("exit_thickness_change_m"))} with the loop, '
                   f'{_um(sc.get("exit_thickness_change_without_agc_m"))} without; separating '
                   f'force {_f(sc.get("separating_force_change_n"), 1e-3, 3, "kN")}.</p>')
    return ''.join(out)


def _drive_block(dr):
    out = ['<h3>Drive train (torsional)</h3>']
    if _bad(dr):
        return out[0] + _state_p(_bad(dr))
    pitch = {x.get('name'): x for x in dr.get('pitch_at_operating_speed_m') or []}
    resp = {}
    for x in _get(dr, 'roll_speed_ripple', 'responses') or []:
        resp[x.get('frequency_hz')] = x
    rows = []
    for m in dr.get('catalogue_modes') or []:
        f = m.get('frequency_hz')
        rr = resp.get(f) or {}
        rows.append([_e(m.get('name', '')), _f(f, digits=4, unit='Hz'),
                     _mm2(_get(pitch, m.get('name'), 'strip_pitch_m'), 4),
                     _f(rr.get('exit_thickness_per_unit_disturbance'), 1e6, 3, 'µm per m/s')])
    if rows:
        out.append(_table(('mode', 'frequency', 'strip pitch at the operating speed',
                           'exit gauge per roll-speed ripple'), rows, 'num'))
    else:
        out.append('<p>No elastic torsional mode.</p>')
    return ''.join(out)


def _incoming_block(iv):
    out = ['<h3>Incoming hardness variation</h3>']
    if _bad(iv):
        return out[0] + _state_p(_bad(iv))
    st = iv.get('static') or {}
    out.append(f'<p>Flow-stress variation amplitude {_mpa(iv.get("flow_stress_amplitude_pa"))}'
               f' ({_f(_get(iv, "inputs", "flow_stress_variation_fraction"), 100, 3, "%")}). '
               f'Static exit-gauge change {_um(st.get("exit_thickness_change_m"))} with the '
               f'loop, {_um(st.get("exit_thickness_change_without_agc_m"))} without '
               f'({_f(st.get("relative_exit_thickness_change"), 100, 3, "%")} of the gauge).</p>')
    cs = iv.get('coil_synchronous')
    if isinstance(cs, dict) and cs.get('harmonics'):
        rows = [[_f(x.get('order')), _f(x.get('frequency_hz'), digits=4, unit='Hz'),
                 _f(x.get('exit_strip_pitch_m'), digits=4, unit='m'),
                 _um(x.get('exit_thickness_amplitude_no_agc_m')),
                 _um(x.get('exit_thickness_amplitude_with_agc_m'))] for x in cs['harmonics']]
        out.append(f'<p>Coil-synchronous (decoiler {_f(cs.get("decoiler_rotation_hz"), digits=4)}'
                   ' Hz):</p>' + _table(('order', 'frequency', 'pitch on the exit strip',
                                         'exit gauge amplitude, no loop', 'with loop'), rows,
                                        'num'))
    return ''.join(out)


def _dynamics_section(r):
    fgc = r.get('foil_gauge_control')
    supplied = isinstance(fgc, dict) and not fgc.get('not_supplied')
    gc = _gc_block(r.get('gauge_control'))
    if supplied:      # SPEC19 package 13 (X7): the pointer only when the section exists
        gc += ('<p class="note">This gaugemeter block describes gauge control by roll force at '
               'an open roll gap. Gauge control by speed and entry tension, the actuators at '
               'foil gauge, is in the block "Gauge control by speed and tension" below.</p>')
    return ('<section><h2>Gauge control, drive and incoming variation</h2>'
            + gc + (_foil_gauge_block(fgc) if supplied else '')
            + _drive_block(r.get('drive'))
            + _incoming_block(r.get('incoming_variation')) + '</section>')


def _foil_gauge_block(s):
    """SPEC19 package 13: foil gauge control by speed and entry tension (analyst loop)."""
    out = ['<h3>Gauge control by speed and tension</h3>']
    if _bad(s):
        return out[0] + _state_p(_bad(s))
    out.append(f'<p class="warn">{_e(s.get("regime"))} The loop is the tool\'s own structure '
               '(an analyst control law), not the plant\'s controller.</p>')
    out.append(f'<p>Bite model: {_e(s.get("bite_model"))}; sensitivities from '
               f'{_e(s.get("sensitivity_basis"))}; friction closure: '
               f'{_e(s.get("friction_closure") or "none (no tribology)")}.</p>')
    rows = []
    labels = (('dh_dentry_tension_m_per_pa', 'entry_tension_percent_per_mpa',
               'entry tension', '% of gauge per MPa'),
              ('dh_dexit_tension_m_per_pa', 'exit_tension_percent_per_mpa', 'exit tension',
               '% of gauge per MPa'),
              ('dh_dfriction_m', 'friction_percent_per_percent', 'friction',
               '% of gauge per 1 % friction'),
              ('dh_dflow_stress_m_per_pa', 'flow_stress_percent_per_percent', 'flow stress',
               '% of gauge per 1 % flow stress'),
              ('dh_dentry_thickness', 'entry_thickness_percent_per_percent', 'entry gauge',
               '% of gauge per 1 % entry gauge'))
    modes = s.get('sensitivities_by_gap_mode') or {}
    names = [m for m in ('constant_force', 'position', 'supplied_modulus') if m in modes]
    for key, pkey, label, unit in labels:
        rows.append([_e(label), _e(unit)] + [
            f'{_f(modes[m].get(key), digits=4)} ({_f((modes[m].get("percent") or {}).get(pkey), digits=3)})'
            for m in names])
    rows.append([_e('gap'), _e('dh/dS')] + [_f(modes[m].get('dh_dgap'), digits=3)
                                            for m in names])
    out.append(_table(['input', 'unit of the percent'] + [_txt(m) for m in names], rows,
                      'num'))
    out.append(_kiss_beside_block(s.get('with_roll_stack')))       # SPEC23 package 4
    sp = s.get('speed') or {}
    if sp.get('dh_du_m_per_m_s') is None:
        out.append(_state_p('speed effect: ' + str(sp.get('reason', 'not available'))))
    else:
        out.append(f'<p>Speed effect dh/du {_f(sp["dh_du_m_per_m_s"], digits=4)} m per m/s '
                   f'({_f(sp.get("percent_per_m_s"), digits=3)} % of gauge per m/s), from the '
                   f'friction slope {_f(sp.get("friction_slope_per_m_s"), digits=4)} per m/s. '
                   f'<strong>{_e(sp.get("words"))}</strong></p>')
    lp = s.get('loop') or {}
    out.append(f'<p>Loop: dead time {_f(lp.get("dead_time_s"), digits=4)} s, crossover '
               f'{_f(lp.get("crossover_rad_s"), digits=4)} rad/s ({_e(lp.get("crossover_source"))}), '
               f'phase margin {_f(lp.get("phase_margin_deg"), digits=3)} degrees, gain margin '
               f'{_f(lp.get("gain_margin"), digits=3)}'
               + (' (<strong>marginally stable</strong>: a phase margin below 10 degrees or a '
                  'gain margin below 1.5)' if lp.get('stability_status') == 'MARGINALLY_STABLE'
                  else '')
               + f'; {_e(attenuation_text(lp))}; peak amplification '
               f'{_f(lp.get("peak_sensitivity"), digits=3)} at '
               f'{_f(lp.get("peak_sensitivity_hz"), digits=3)} Hz.</p>')
    rows = [[_e(x['name']), _f(x['frequency_hz'], digits=4), _f(x['magnitude'], digits=4),
             'amplified' if x['amplifies'] else 'reduced'] for x in lp.get('sensitivity_at') or []]
    if rows:
        out.append(_table(('frequency of', 'Hz', 'gauge error left |S|', ''), rows, 'num'))
    rows = []
    for d in s.get('disturbances') or []:
        if d.get('open_loop_gauge_change_m') is None:
            rows.append([_e(d['disturbance']), f'<em>{_e(d.get("reason", ""))}</em>', '', '', ''])
            continue
        share = (f'<em>{_e(d["reason"])}</em>' if d.get('reason') else
                 _f(d['trim_share_of_limit'], 100, 3, '%'))
        sat = d['trim_saturates']
        rows.append([_e(d['disturbance']), _um(d['open_loop_gauge_change_m'], 4),
                     _mpa(d['trim_needed_pa'], 4), share,
                     'n/a' if sat is None else ('yes' if sat else 'no')])
    out.append(_table(('disturbance', 'gauge change without the loop', 'tension trim needed',
                       'share of the trim limit', 'trim saturates'), rows, 'num'))
    st = s.get('step_response') or {}
    if st.get('not_run'):
        out.append(_state_p(st.get('reason', '')))
    else:
        lin, lim = st.get('linear_no_limits') or {}, st.get('with_limits') or {}
        settle = (f'within 5 % after {_f(lin["settling_time_s"], digits=3)} s'
                  if _ok(lin.get('settling_time_s')) else
                  f'not within 5 % by the end of the {_f(lin.get("horizon_s") or 20, digits=3)} '
                  's run')
        out.append(f'<p>1 % entry gauge step: without limits {settle}, overshoot '
                   f'{_f(lin.get("overshoot_fraction"), 100, 2, "%")}; with the trim limit: '
                   f'{_txt(lim.get("status"))}.</p>')
    out.append(_reel_lines(s.get('reels'), s.get('pass_chain')))
    out.append(_ul([_e(x) for x in s.get('limitations') or []]))
    return ''.join(out)


def _reel_lines(reels, chain):
    """SPEC19 package 14: reels and run-out, pass chaining (nothing when neither exists)."""
    out = []
    if isinstance(reels, dict) and not reels.get('not_supplied'):
        out.append('<h4>Reels and coil run-out</h4>'
                   f'<p class="note">{_e(reels.get("band_connection"))}</p>')
        rows = []
        for side in ('entry', 'exit'):
            r = reels.get(side)
            if not isinstance(r, dict):
                continue
            sw = r.get('radius_sweep') or []
            rows.append([_e(side), _f(r['coil_radius_m'], digits=3),
                         _f(r['once_per_revolution_hz'], digits=4),
                         _f(r['coil_on_span_hz'], digits=4), _f(r['damping_ratio'], digits=3),
                         _f(r['tension_ripple_pa'] / 1e3, digits=4),
                         _um(r['gauge_ripple_closed_loop_m'], 4),
                         _f(r['gauge_ripple_closed_loop_fraction'], 100, 3, '%'),
                         _f(r['exit_strip_pitch_m'], digits=4) + ' m'
                         + (f' ({_f(sw[-1]["exit_strip_pitch_m"], digits=4)} m at the core)'
                            if sw else ''),
                         'yes' if any(a.get('resonance_crossing') for a in sw) else 'no',
                         _e(r.get('regulator'))])
        out.append(_table(('reel', 'coil radius [m]', 'once per revolution [Hz]',
                           'coil on span [Hz]', 'damping ratio', 'tension ripple [kPa]',
                           'gauge ripple with the loop', 'share of gauge',
                           'mark pitch on the exit strip', 'resonance met during the coil',
                           'regulator (the tool\'s own)'), rows, 'num'))
    if isinstance(chain, dict) and not chain.get('not_supplied'):
        out.append('<h4>Ripple carried from pass to pass</h4>'
                   f'<p>Passes chained: {_e(", ".join(chain.get("passes_chained") or []))}. '
                   f'{_e(chain.get("length_tracking"))}; {_e(chain.get("loop_settings"))}.</p>')
        rows = []
        for c in chain.get('chains') or []:
            for r in c.get('rows') or []:
                if r.get('ends_chain'):
                    rows.append([_f(c['first_entry_pitch_m'], digits=4), _e(r['label']),
                                 f'<em>{_e(r.get("reason"))}</em>', '', '', '', ''])
                    continue
                note = ', '.join(x for x, k in (('near the stand resonance',
                                                 'near_stand_resonance'),
                                                ('near the tension-loop peak',
                                                 'near_tension_loop_peak')) if r.get(k))
                rows.append([_f(c['first_entry_pitch_m'], digits=4), _e(r['label']),
                             _f(r['frequency_hz'], digits=4), _f(r['exit_pitch_m'], digits=4),
                             _f(r['amplitude_ratio'], digits=3),
                             _f(r['cumulative_relative_ratio'], digits=3), _e(note or '-')])
        out.append(_table(('first entry pitch [m]', 'pass', 'frequency [Hz]',
                           'exit pitch [m]', 'amplitude ratio', 'relative ripple, cumulative',
                           'meets'), rows, 'num'))
    return ''.join(out)


# ------------------------------------------------------------------------------ foil regime
CSS3 = ('.foil{border:3px solid #b91c1c;background:#fef2f2;padding:.7rem 1rem;'
        'border-radius:6px;margin:1rem 0}.foil h2{margin-top:.2rem;color:#7f1d1d}'
        '.foil p{margin:.35rem 0}')
BITE_MODEL_NAMES = {'hitchcock': 'slab + circular (Hitchcock) flattening',
                    'experimental_mattress': 'EXPERIMENTAL mattress (elastic-foundation) model',
                    'reduced_half_space': 'REDUCED half-space foil model',
                    'supplied': 'supplied sensitivities', None: 'no bite'}


def _foil_block(r):
    """SPEC9 9.2: the foil-regime warning, shown near the top of a foil case (exit < 100 um)."""
    fr = r.get('foil_regime')
    if not isinstance(fr, dict):
        return ''
    b = fr.get('bite') or {}
    wr = fr.get('wrinkle_rule') or {}
    pq = fr.get('product_question') or {}
    srcs = []
    for x in fr.get('closed_gap_onset_sources') or []:
        g = (list(x.get('onset_exit_gauge_m') or []) + [None, None])[:2]
        rng = (f'{_um(g[0])} to {_um(g[1])}' if _ok(g[0]) and _ok(g[1]) else
               f'below {_um(g[1])}' if _ok(g[1]) else
               f'from {_um(g[0])}' if _ok(g[0]) else 'n/a')
        srcs.append(f'{_e(x.get("source"))}: {_e(x.get("text"))} [{_e(x.get("tag"))}] '
                    f'({_e(rng)})')
    lo, hi = (fr.get('closed_gap_onset_range_m') or [None, None])[:2]
    fpw = b.get('separating_force_per_width_n_m')
    rng = b.get('reported_battery_foil_load_per_width_n_m') or [None, None]
    inside = b.get('force_per_width_within_reported_range')
    rows = []
    for x in fr.get('schedule_bites') or []:
        rows.append([_e(x.get('label')), _um(x.get('exit_thickness_m')),
                     _e(BITE_MODEL_NAMES.get(x.get('bite_model'), str(x.get('bite_model'))))
                     if not x.get('rejected') else f'<em>rejected: {_e(x["rejected"])}</em>',
                     _f(x.get('separating_force_per_width_n_m'), 1e-6, 3, 'kN/mm')])
    sched = (_table(('pass', 'exit gauge', 'bite model', 'force per width'), rows)
             if rows else '')
    return ('<div class="foil"><h2>Foil gauge: closed-gap rolling likely, not modelled</h2>'
            f'<p><strong>{_e(fr.get("case_position_text") or "")}</strong> Reported onsets of '
            f'closed-gap rolling (work rolls touching outside the strip) range from '
            f'{_um(lo)} to {_um(hi)}; the sources disagree:</p>' + _ul(srcs)
            + '<p><strong>What this means for the results below.</strong></p>'
            + _ul([_e(x) for x in fr.get('implications') or []])
            + f'<p><strong>Bite model for the case pass:</strong> '
            f'{_e(BITE_MODEL_NAMES.get(b.get("model"), str(b.get("model"))))}. '
            f'{_e(b.get("reliability") or "")} Force per width {_f(fpw, 1e-6, 3, "kN/mm")} '
            f'(battery-foil passes are reported at {_f(rng[0], 1e-6, 2)}–'
            f'{_f(rng[1], 1e-6, 2, "kN/mm")} [V S3, S4]; '
            + ('inside' if inside else 'outside' if inside is False else 'not assessed')
            + ').'
            + (f' Forward slip {_f(b.get("forward_slip_fraction"), digits=3)}.'
               if _ok(b.get('forward_slip_fraction')) else '')
            + (f' Hitchcock rejected the pass: {_e(b["fallback_reason"])}.'
               if b.get('fallback_reason') else '')
            + (f' Bite error: {_e(b["bite_error"])}.' if b.get('bite_error') else '')
            + '</p>' + sched
            + (f'<p class="warn"><strong>Extended roll-bite domain.</strong> '
               f'{_e(_get(fr, "extended_bite_domain", "text"))}</p>'
               if _get(fr, 'extended_bite_domain', 'text') else '')
            + _force_records_lines(fr)
            + _friction_range_table(fr)
            + (f'<p class="warn"><strong>Below the roll-bite model floor.</strong> '
               f'{_e(_get(fr, "below_bite_model_floor", "text"))}</p>'
               if _get(fr, 'below_bite_model_floor', 'text') else '')
            + f'<p><strong>Wrinkle rule of thumb.</strong> {_e(wr.get("source_rule") or "")} '
            f'At this exit tension ({_mpa(wr.get("exit_tension_pa"))}) the onset is '
            f'<strong>{_f(wr.get("wrinkle_onset_i_units"), digits=3)} I-units</strong>; '
            f'{_e(wr.get("comparison_text") or "")}</p>'
            f'<p><strong>Ask the plant.</strong> {_e(pq.get("text") or "")}</p>'
            '<p class="note">Flags: ' + _e(', '.join(fr.get('flags') or [])) + '. '
            + _e(' '.join(fr.get('limitations') or [])) + '</p></div>')


def _friction_range_table(fr):
    """SPEC29 A12: each pass at both ends of the friction range of published passes near its
    entry gauge (``foil_regime.friction_range``)."""
    fb = fr.get('friction_range')
    if not isinstance(fb, dict) or not fb.get('passes'):
        return ''
    rows = []
    for x in fb['passes']:
        lo, hi = (list(x.get('friction_range') or []) + [None, None])[:2]
        ends = [('no roll gap' if e.get('force_per_width_n_m') is None else
                 _f(e['force_per_width_n_m'], 1e-6, 3)) for e in x.get('ends') or []]
        pos = {'inside': 'inside', 'below': 'below the range',
               'above': 'above the range'}.get(x.get('position'), 'n/a')
        rows.append([_e(x.get('label')), _um(x.get('entry_thickness_m')),
                     f'{_f(x.get("friction_coefficient"), digits=3)} ({pos})',
                     f'{_f(lo, digits=3)} to {_f(hi, digits=3)}',
                     ' to '.join(ends) + ' kN/mm'])
    return ('<p><strong>Friction near this gauge in published passes.</strong> '
            + _e(fb.get('sentence') or '') + '</p>'
            + _table(('pass', 'entry gauge', 'friction used', 'published range',
                      'force over that range'), rows))


def _force_records_lines(fr):
    """SPEC29 package 3: one sentence per extended-domain pass the report marks not credible,
    against the published force records of its gauge class (reference only; after the mark)."""
    out = []
    for x in _get(fr, 'extended_bite_domain', 'passes') or []:
        rec = x.get('force_records') if isinstance(x, dict) else None
        if x.get('bite_credibility') == NOT_CREDIBLE and isinstance(rec, dict):
            out.append(f'<p class="note">{_e(x.get("label") or "")}: '
                       f'{_e(rec.get("sentence") or "")} (Reference only; the mark above is '
                       'unchanged.)</p>')
    return ''.join(out)


# ------------------------------------------------------------------------------ product check
PC_WORDS = {'WITHIN_PUBLISHED_RANGE': 'within', 'BELOW_PUBLISHED_RANGE': 'BELOW',
            'ABOVE_PUBLISHED_RANGE': 'ABOVE', 'NO_PUBLISHED_RANGE': 'no published range',
            'INCONSISTENT_WITH_PUBLISHED_MODE': 'INCONSISTENT',
            'ABOVE_PUBLISHED_LIMIT': 'ABOVE LIMIT', 'NOT_ASSESSABLE': 'not assessable',
            'ABOVE_ENTERED_LIMIT': 'ABOVE YOUR LIMIT', 'WITHIN_ENTERED_LIMIT': 'within your limit'}
PC_ITEMS = ('final_gauge', 'per_pass_reduction', 'final_pass_reduction', 'final_pass_entry_gauge',
            'exit_speed', 'rolled_mode', 'single_sheet_final_gauge', 'alloy', 'temper',
            'mean_flow_stress_indicator')


def _product_block(r):
    """SPEC12 B2: compact product check (verdict words per pass and item, nearest passes)."""
    pc = r.get('product_check')
    head = '<section><h2>Product check (published envelope, literature survey)</h2>'
    if not isinstance(pc, dict):
        return ''
    if pc.get('not_supplied'):
        return (head + _state_p('not supplied: ' + str(pc.get('reason')) + '. Catalogue ids: '
                                + ', '.join(pc.get('product_ids') or [])) + '</section>')
    rows = pc.get('rows') or []
    items = [i for i in PC_ITEMS if any(f.get('item') == i for x in rows
                                         for f in x.get('findings') or [])]
    body = []
    for x in rows:
        by = {f.get('item'): f for f in x.get('findings') or []}
        cells = []
        for i in items:
            f = by.get(i)
            if not f:
                cells.append('–')
                continue
            word = PC_WORDS.get(f.get('verdict'), str(f.get('verdict')))
            cells.append(f'<strong>{_e(word)}</strong>' if word.isupper() else _e(word))
        body.append([_e(x.get('label', '')) + (' <em>(final pass)</em>' if x.get('is_final_pass')
                                               else ''),
                     f'{_um(x.get("entry_thickness_m"))} → {_um(x.get("exit_thickness_m"))}']
                    + cells)
    near = []
    for key, label in (('case_pass', 'case pass'), ('final_pass', 'final pass')):
        lst = _get(pc, 'nearest_published_schedules', key) or []
        txt = '; '.join(f'{_e(n.get("schedule"))} step {_f(n.get("step"))}: '
                        f'{_um(_get(n, "entry_m", 0))} → {_um(_get(n, "exit_m", 0))}'
                        + (' (doubled)' if n.get('doubled') else '')
                        + f' [{_e(n.get("source_read_status") or "")}]' for n in lst)
        near.append(f'<li>{_e(label)}: {txt or "none"}</li>')
    return (head + f'<p>Product <code>{_e(pc.get("product_id"))}</code> '
            f'({_e(pc.get("product_name") or "")}); alloy used {_e(pc.get("alloy_designation_used"))}'
            f', temper {_e(pc.get("temper_used"))}. {_e(pc.get("note") or "")}</p>'
            + _table(['pass', 'gauges'] + [i.replace('_', ' ') for i in items], body, 'wrapall')
            + '<p>Nearest published passes:</p><ul>' + ''.join(near) + '</ul>'
            + '<p class="note">Flags: ' + _e(', '.join(pc.get('flags') or []) or 'none') + '. '
            + _e(' '.join(pc.get('limitations') or [])) + '</p></section>')


MS_WORDS = {'INSIDE_TYPICAL_RANGE': 'inside typical', 'BELOW_STANDARD_MINIMUM':
            'BELOW STANDARD MINIMUM', 'ABOVE_TYPICAL_RANGE': 'above typical',
            'BETWEEN_STANDARD_MINIMUM_AND_TYPICAL_RANGE': 'between minimum and typical',
            'BELOW_TYPICAL_RANGE': 'below typical (no standard minimum)',
            'AT_OR_ABOVE_STANDARD_MINIMUM_NO_TYPICAL_PUBLISHED':
                'at or above minimum (no typical published)',
            'NO_PUBLISHED_VALUE': 'no published value',
            'OUTSIDE_PUBLISHED_BANDS': 'outside the published bands'}


def _mpa_txt(v):
    return _f(v, 1e-6, 3) if _ok(v) else "–"


def _material_block(r):
    """SPEC13 2.6: literature alloy and temper for the final gauge, and the case against it."""
    ms = r.get('material_selection')
    head = '<section><h2>Material selection (literature proposal, to confirm with the plant)</h2>'
    if not isinstance(ms, dict):
        return ''
    if ms.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(ms.get('error'))) + '</section>'
    if ms.get('not_supplied'):
        return (head + _state_p('not supplied: ' + str(ms.get('reason')) + '. '
                                + str(ms.get('hint') or '')) + '</section>')
    opts = ms.get('options') or {}
    rows = []
    for o in opts.get('options') or []:
        lo, hi = (o.get('typical_rm_pa') or [None, None])[:2]
        typ = ('–' if not _ok(lo) and not _ok(hi) else
               f'{_mpa_txt(lo)}–{_mpa_txt(hi)}' if _ok(hi) else f'≥{_mpa_txt(lo)}')
        rows.append([_e(o.get('alloy')), _e(str(o.get('grade', '')).replace('_', '-')),
                     _e('/'.join(o.get('temper_labels') or [])),
                     _mpa_txt(o.get('standard_min_rm_pa')), typ,
                     _e(o.get('usual_for') or '–'), _e(o.get('evidence')),
                     _e(', '.join(o.get('sources') or []))])
    props = []
    for g, p in (ms.get('proposals') or {}).items():
        if p.get('status') != 'LITERATURE_PROPOSAL_TO_CONFIRM_WITH_PLANT':
            props.append(f'<li>{_e(g)}: none ({_e(p.get("reason"))})</li>')
            continue
        t = p.get('tensile_strength_pa') or {}
        lo, hi = (t.get('range_pa') or [None, None])[:2]
        weak = 'no usual choice' in str(p.get('rule'))
        props.append(
            f'<li>{_e(g.replace("_", "-"))}: <strong>{_e(p.get("alloy"))}-{_e(p.get("temper"))}'
            f'</strong>, Rm {_mpa_txt(t.get("value_pa"))} MPa used (range {_mpa_txt(lo)}–'
            f'{_mpa_txt(hi)} MPa), Rp0.2 {_mpa_txt(_get(p, "proof_strength", "value_pa"))} MPa '
            f'({"published" if _get(p, "proof_strength", "published") else "assumed"}); '
            + (f'<strong>evidence WEAK (fallback rule: no usual choice of this grade at this '
               f'gauge)</strong>' if weak else f'evidence {_e(p.get("evidence"))}')
            + f'. Rule: {_e(p.get("rule"))}.</li>')
    cmp_ = ms.get('comparison') or {}
    prow = [[_e(x.get('label')), _um(x.get('exit_thickness_m')), _e(x.get('band_label') or '–'),
             _mpa_txt(x.get('mean_flow_stress_pa')), _e(x.get('option') or '–'),
             _mpa_txt(x.get('standard_min_pa')),
             _e(MS_WORDS.get(x.get('verdict'), str(x.get('verdict'))))]
            for x in cmp_.get('passes') or []]
    ys = cmp_.get('yield_stress') or {}
    fb, cb = ms.get('final_pass_band') or {}, ms.get('case_pass_band') or {}
    return (head + f'<p>{_e(ms.get("sentence"))}</p>'
            + f'<p>Final pass {_e(ms.get("final_pass_label"))} '
              f'({_um(ms.get("final_exit_thickness_m"))}): band {_e(fb.get("band_label") or fb.get("reason"))}; '
              f'case pass: band {_e(cb.get("band_label") or cb.get("reason"))}.</p>'
            + '<h3>Options at the final gauge</h3><p class="note">' + _e(opts.get('ordering_rule'))
            + '</p>' + _table(['alloy', 'grade', 'temper', 'GB min [MPa]', 'typical Rm [MPa]',
                               'usual choice', 'evidence', 'sources'], rows, 'wrapall')
            + '<h3>Proposals</h3><ul>' + ''.join(props) + '</ul>'
            + '<h3>The case against the band</h3>'
            + f'<p>Alloy: {_e(_get(cmp_, "alloy", "text"))} Temper: '
              f'{_e(_get(cmp_, "temper", "verdict"))}. Yield stress '
              f'{_mpa_txt(ys.get("value_pa"))} MPa: {_e(ys.get("verdict"))} '
              f'(proof strength {"published" if ys.get("published") else "assumed"}).</p>'
            + _table(['pass', 'exit', 'band', 'flow stress [MPa]', 'compared with',
                      'standard min [MPa]', 'verdict'], prow, 'wrapall')
            + f'<p class="note">{_e(cmp_.get("flow_stress_caveat"))} {_e(ms.get("note"))} '
              f'Flags: {_e(", ".join(ms.get("flags") or []) or "none")}. '
              + _e(' '.join(ms.get('limitations') or [])) + '</p></section>')


TC_UNITS = {'degC': ('°C', 1.0), 'fraction': ('', 1.0), 'W/m^2K': ('kW/m²K', 1e-3),
            'm': ('µm', 1e6), 'm^2/s': ('cSt', 1e6)}


def _tc_val(f, key):
    v = f.get(key)
    unit, k = TC_UNITS.get(f.get('unit'), ('', 1.0))
    if not _ok(v):
        return '–'
    return _f(v * k, 1.0, 3) + (f' {unit}' if unit else '')


def _tc_rows(fs, label_key='item'):
    rows = []
    for f in fs:
        lo, hi = _tc_val(f, 'published_low'), _tc_val(f, 'published_high')
        rng = f'{lo} – {hi}' if lo != '–' and hi != '–' else (f'≤ {hi}' if hi != '–' else lo)
        if f.get('entered_high') is not None:      # SPEC29 A14: the limit you entered
            rng = f'≤ {_tc_val(f, "entered_high")} (entered)'
        word = PC_WORDS.get(f.get('verdict'), str(f.get('verdict')))
        rows.append([_e(str(f.get(label_key) or f.get('item')).replace('_', ' ')),
                     _tc_val(f, 'value'), rng,
                     f'<strong>{_e(word)}</strong>' if word.isupper() else _e(word),
                     _e(', '.join(f.get('sources') or [])), _e(f.get('read_status') or '–'),
                     _e(' '.join(x for x in (f.get('conversion'), f.get('note')) if x))])
    return rows


RC_WORDS = {
    'ABOVE_90_C_ELONGATION_DECAY_REPORTED': 'AT OR ABOVE 90 °C',
    'NOT_ABOVE_90_C': 'below 90 °C',
    'NOT_APPLICABLE_NOT_BATTERY_FOIL': 'not battery foil',
    'NOT_ASSESSABLE_NO_COIL_TEMPERATURE': 'no coil temperature',
    'BELOW_PUBLISHED_SOFTENING_ONSET': 'below the published onset',
    'INSIDE_PUBLISHED_ONSET_RANGE': 'INSIDE THE PUBLISHED ONSET RANGE',
    'ABOVE_PUBLISHED_SOFTENING_ONSET': 'ABOVE THE PUBLISHED ONSET',
    'NO_PUBLISHED_ONSET_FOR_THIS_ALLOY': 'no published onset for this alloy',
    'ONSET_STATED_FOR_ANOTHER_TEMPER': 'stated for another temper',
    'LIMIT_FOUND': 'limit found',
    'GAUGE_NOT_COVERED_BY_TABLE': 'NO PUBLISHED LIMIT AT THIS GAUGE',
    'GRADE_NOT_CAPTURED_IN_SOURCE': 'not captured in the source',
    'BY_AGREEMENT_NO_NUMBER': 'by agreement (no number)',          # SPEC29 package 2
    'CHECKED': 'checked', 'NOT_ASSESSABLE': 'not assessable',
    'NO_TABLE_FOR_PRODUCT': 'no table for this product',
    'NO_PRODUCT_ENTERED': 'no product entered'}


def _recipe_block(r):
    """SPEC23 package 10: the two recipe rules (nothing when the case has no recipe_checks):
    each row a status in words and its plain sentence."""
    rc = r.get('recipe_checks')
    if not isinstance(rc, dict) or rc.get('not_supplied'):
        return ''
    head = '<section><h2>Recipe rules: softening of the coil, pinhole limit by gauge</h2>'
    if _bad(rc):
        return head + _state_p(_bad(rc)) + '</section>'
    out = [head, '<p class="warn"><strong>Rule checks against published limits, not a '
           'model.</strong> ' + _e(rc.get('note') or '') + f' Inputs from: '
           f'{_e(rc.get("provenance") or "")}.</p>']
    sf = rc.get('softening') or {}
    out.append('<h3>Softening of the coil</h3>')
    out.append(f'<p>{_e((sf.get("coil_temperature") or {}).get("sentence") or "")}</p>')
    rows = []
    bt = sf.get('battery_90_c') or {}
    rows.append(['battery foil, 90 °C statement [' + _e(bt.get('source') or '') + ']',
                 _e(RC_WORDS.get(bt.get('status'), '')), _e(bt.get('sentence') or '')])
    on = sf.get('onset') or {}
    rows.append([_e(f'softening onset, alloy {on.get("alloy") or ""}'),
                 _e(RC_WORDS.get(on.get('status'), '')), _e(on.get('sentence') or '')])
    for x in on.get('rows') or []:
        rows.append([_e(f'{x["group"]} [{x["source"]}; {x["read_tag"]}]'),
                     _e(RC_WORDS.get(x.get('status'), '')), _e(x.get('sentence') or '')])
    out.append(_table(('row', 'status', 'what it means'), rows, 'wrapall'))
    st = sf.get('storage_softening')
    if isinstance(st, dict):                    # SPEC29 package 6: context, not a limit
        out.append(f'<p class="note">In storage (context, not a limit): '
                   f'{_e(st.get("sentence") or "")}</p>')
    pn = rc.get('pinholes') or {}
    out.append('<h3>Pinhole acceptance limit at the final gauge</h3>')
    out.append(f'<p>{_e(pn.get("sentence") or "")} '
               f'{_e((pn.get("final_gauge") or {}).get("sentence") or "")}</p>')
    prow = []
    for s in pn.get('standards') or []:
        for x in s.get('rows') or []:
            band = (x.get('band') or {}).get('label') or 'none'
            lim = x.get('limit_per_m2')
            prow.append([_e(s['standard']), _e(x['grade'].replace('_', ' ')), _e(band),
                         _e(f'{lim:g}') if _ok(lim) else '',
                         _e(RC_WORDS.get(x.get('status'), '')),
                         _e(f'{x["source"]}; {x["read_tag"]}'), _e(x.get('sentence') or '')])
    if prow:
        out.append(_table(('standard', 'grade', 'gauge band', 'maximum per m²', 'status',
                           'source', 'what it means'), prow, 'wrapall'))
    ctx = pn.get('context')
    if isinstance(ctx, dict) and ctx.get('sentence'):     # SPEC29 package 14: context only
        out.append(f'<p class="note">{_e(ctx["sentence"])}</p>')
    out.append('<h3>What the sources do not give</h3>')
    out.append(_ul([_e(t) for t in rc.get('missing') or []]))
    flags = rc.get('flags') or []
    if flags:
        out.append(f'<p>Flags: {_e(", ".join(flags))}.</p>')
    out.append(_ul([_e(t) for t in rc.get('limitations') or []]))
    return ''.join(out) + '</section>'


# ============================================================================== set-up check
# SPEC24 packages 4 to 9: the part "Set-up check" of the report (only with ``setup_check``).
# Package 9 lays the part out for a plant reader: the answer on the first screen (scope, route,
# per checked pass the margin closest to an entered or published limit), one table per checked
# pass (the final pass open, the others collapsed), then Part B (what moves it, windows). Every
# status is shown in words with a mark and a colour computed from the same status (L17); the
# long sentences, the estimates and the provenance open on demand. Presentation only: every
# number, status and sentence is read from the result.
SETUP_STATUS_WORDS = {
    'WITHIN_LIMIT': 'within the limit', 'OUTSIDE_LIMIT': 'outside the limit',
    'WITHIN_FOR_EVERY_ESTIMATE': 'within the limit for each estimate',
    'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside the limit for each estimate',
    'DEPENDS_ON_THE_ESTIMATE': 'depends on the estimate',
    'NO_PUBLISHED_LIMIT': 'no published limit',
    'LIMIT_ONLY_NO_MODEL': 'limit only; the tool has no model for this',
    'INFORMATION_ONLY': 'published window, for information',
    'NO_MODEL': 'the tool has no model for this',
    'SET_BEFORE_OR_AFTER_ROLLING': 'set before or after rolling: the tool cannot say',
    'ARISES_IN_DOUBLED_PASS_NOT_MODELLED': 'arises in the doubled pass: not modelled',
    'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED': 'not known whether the last pass is doubled',
    'LIMIT_NOT_ENTERED': 'no limit entered', 'CASE_PASS_ONLY': 'pass under study only',
    'NOT_ASSESSABLE': 'not assessable',
    'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED': 'limit in another unit or condition: not compared',
    'NOT_ASSESSED_NEEDS_YOUR_VALUE': 'not assessed: needs your value',
    'DEPENDS_ON_THE_FRICTION_RANGE': 'depends on the friction within the range your force '
                                     'allows',
    'NO_COMPARISON_OTHER_ALLOY': 'no comparison: the tool applies the band only to '
                                 'Al-Mg alloys with 2 % Mg or more',
    'NO_COMPARISON_NEEDS_TENSILE_STRENGTH': 'no comparison: enter the tensile strength',
    'FORWARD_SLIP_NOT_USED': 'not assessed: the model overstates the forward slip'}
# not compared, with a value and a limit to show side by side: drawn as a row of its group
SC_SIDE_BY_SIDE = ('NO_COMPARISON_OTHER_ALLOY', 'NO_COMPARISON_NEEDS_TENSILE_STRENGTH',
                   'FORWARD_SLIP_NOT_USED')
SC_NOT_ASSESSED = ('NOT_ASSESSABLE', 'FORWARD_SLIP_NOT_USED', 'LIMIT_NOT_ENTERED', 'NOT_ASSESSED_NEEDS_YOUR_VALUE',
                   'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED')
SC_CLOSE_FRACTION = 0.10   # SPEC24 package 9: amber "within 10 %" (as band_plain.ML_CLOSE_FRACTION)
# the mark, colour class and legend words of each kind of status (one source for all three)
SC_KINDS = {'within': 'within', 'close': 'close', 'outside': 'outside',
            'depends': 'depends on the estimate', 'not_assessed': 'not assessed',
            'no_comparison': 'no comparison'}
SC_KIND_LEGEND = {'within': 'within the limit', 'close': 'within, less than 10 % of the limit left',
                  'outside': 'outside the limit', 'depends': 'depends on the estimate',
                  'not_assessed': 'not assessed: no limit entered, a value needed, a limit in '
                                  'another unit, or not assessable',
                  'no_comparison': 'no comparison: no limit that applies, or no model'}
SC_ORIGIN_WORDS = {'entered': 'entered', 'published': 'published',
                   'computed': 'computed by the tool',
                   'tool_threshold': 'threshold set by the tool', 'none': ''}


def sc_origin_words(row, words=None):
    """Where a row's limit comes from in words. The herringbone band is stored under 'published'
    but is the tool's reading (``setup_check.HERRINGBONE_BASIS``)."""
    o = row.get('limit_origin') or ''
    if row.get('class_id') == 'herringbone' and o == 'published':
        return 'our reading'
    return (SC_ORIGIN_WORDS if words is None else words).get(o, '')


SC_GROUPS = (('product', 'What the product must meet'), ('pass_and_mill', 'The pass and the mill'),
             ('marks', 'Marks and defects on the strip'))
SC_COLUMNS = ('what is checked', 'value', 'limit', 'margin', 'status')
SC_STATEMENT = ('A margin from a screening model compared with a literature limit; not a verdict '
                'on the product.')
# A7: the roll model's two estimates in user text (internal names only in the provenance line)
SC_LEVEL_INTERNAL = {'pointwise': 'pointwise level of the roll model',
                     'kernel': 'kernel level of the roll model'}
SC_LEVELS_OF = 'the two tension-feedback levels of the roll model (pointwise and kernel)'
SC_LEVEL_FALLBACK = {'pointwise': 'by the first estimate of the roll model',
                     'kernel': 'by the second estimate of the roll model'}
SC_LEVEL_WHAT = {'pointwise': 'strip tension acting at each place across the width on its own '
                              '(the form of the published mill models)',
                 'kernel': 'strip tension spreading sideways across the width (the tool\'s '
                           'second estimate)'}
# A6: an input path in the provenance text, in the app's words
SC_INPUT_WORDS = (('setup_check.product', 'the product entered for the set-up check'),
                  ('material.product', 'the product under What are you rolling'))
SC_DOUBLED_WORDS = {'no': 'the last pass is not doubled',
                    'yes': 'the last pass is a double pass, checked apart as an estimate',
                    'either': 'whether the last pass is doubled is not known',
                    'inferred_yes': 'whether the last pass is doubled is not known',
                    'not_known': 'whether the last pass is doubled is not known'}
SC_NOT_CHECKED = 'whether it is rolled doubled is not answered'


def sc_unsaid(p):
    """True when no row of a checked pass is compared because "rolled doubled?" is unanswered."""
    return any(x.get('status') == 'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED'
               for x in p.get('rows') or [])


SC_NO_RESULT = 'the roll-gap model gave no result for this pass'


def sc_not_calculated(p):
    """True when the roll-gap model gave no result for a checked pass: a row that needs none (the
    speed) is then not named as its closest limit (``setup_check.not_calculated``)."""
    return SC_NO_RESULT in ((p.get('model_range') or {}).get('reasons') or ())


SC_FROM_WORDS = {'main_result': 'the main result (the pass under study)',
                 'setup_lean': 'this pass computed as the pass under study of its own case'}
SC_LOOP_WORDS = {'CREDITED': 'the gauge loop credited for the once-per-revolution part only',
                 'NO_GAUGE_LOOP_ENTERED': 'no gauge control credited'}
# SVG marks (aria-hidden; the words beside them carry the meaning)
_SC_MARK = {
    'within': '<circle cx="6" cy="6" r="5"/><path d="M3.3 6.2l1.9 1.9 3.6-3.9" class="k"/>',
    'close': '<path d="M6 1 11 10.6H1z"/>',
    'outside': '<rect x="1" y="1" width="10" height="10" rx="1.5"/>'
               '<path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>',
    'depends': '<circle cx="6" cy="6" r="4.8" class="o"/><path d="M6 1.2a4.8 4.8 0 0 1 0 9.6z"/>',
    'not_assessed': '<circle cx="6" cy="6" r="4.6" class="o"/><path d="M3.4 6h5.2" class="k2"/>',
    'no_comparison': '<circle cx="6" cy="6" r="4.6" class="o d"/>'}


def _sc_icon(kind):
    return (f'<svg class="mk" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">'
            f'{_SC_MARK[kind]}</svg>')


def _sc_chip(kind, words, cls='st'):
    return f'<span class="{cls} k-{kind}">{_sc_icon(kind)}{_e(words)}</span>'


def _sc_low_fraction(row):
    fr = row.get('margin_fraction_range')
    if fr and all(_ok(x) for x in fr):
        return min(fr)
    return row.get('margin_fraction') if _ok(row.get('margin_fraction')) else None


def sc_status_kind(row):
    """The kind of a table row's status (colour, mark and legend): the one place it is formed,
    so the word and the colour always come from the same status (L17)."""
    st = row.get('status')
    if st in ('OUTSIDE_LIMIT', 'OUTSIDE_FOR_EVERY_ESTIMATE'):
        return 'outside'
    if st in ('DEPENDS_ON_THE_ESTIMATE', 'DEPENDS_ON_THE_FRICTION_RANGE'):
        return 'depends'
    if st in ('WITHIN_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE'):
        f = _sc_low_fraction(row)
        return 'close' if f is not None and f < SC_CLOSE_FRACTION else 'within'
    if st in SC_NOT_ASSESSED:
        return 'not_assessed'
    return 'no_comparison'


def sc_status_words(row):
    """(kind, words) of a table row's status."""
    kind = sc_status_kind(row)
    w = SETUP_STATUS_WORDS.get(row.get('status'), _txt(row.get('status')))
    if kind == 'close':
        w += (': at the limit, which counts as within it' if row.get('margin') == 0
              else ', less than 10 % of the limit left')
    return kind, w


def _sc_names(sc, label, r=None):
    """{level: plain name} of the roll model's two estimates on a pass (A7): the pass's own
    ``estimate_names`` (package 9); for an older result the pass under study's from the main
    result's roll stack, else the neutral first / second estimate."""
    for p in sc.get('passes') or []:
        if p.get('label') == label and isinstance(p.get('estimate_names'), dict):
            return p['estimate_names']
    case = (sc.get('route') or {}).get('case_pass_label')
    rs = _get(r or {}, 'width', 'roll_stack')
    if label == case and isinstance(rs, dict):
        from .band_plain import _level_plain
        try:
            lp = _level_plain(rs)
            return {k: lp[k][1] for k in lp}
        except Exception:                   # noqa: BLE001 (wording only)
            pass
    return dict(SC_LEVEL_FALLBACK)


def sc_plain(text, names):
    """A sentence of the set-up check with the roll model's estimates under their plain names
    and an input path in the app's words (A6, A7); every other word unchanged."""
    if not isinstance(text, str):
        return text
    for k, internal in SC_LEVEL_INTERNAL.items():
        n = names.get(k) or SC_LEVEL_FALLBACK[k]
        text = text.replace('for the ' + internal, n).replace('the ' + internal, n)
        text = text.replace(internal, n)
    text = text.replace(SC_LEVELS_OF, 'the two estimates of the roll model')
    for a, b in SC_INPUT_WORDS:
        text = text.replace(a, b)
    return text


def _q(v, u):
    from .setup_check import q
    return q(v, u)


def _g3(x):
    from .setup_check import _g
    return _g(x)


def _sc_diff_unit(u):
    return {'K': 'K difference', 'fraction': 'points'}.get(u, u or '')


def _sc_span(a, b, u):
    """'94.3 to 97.3 kN per chock' (the unit once when both ends carry the same one)."""
    qa, qb = _q(a, u), _q(b, u)
    na, _, ua = qa.partition(' ')
    nb, _, ub = qb.partition(' ')
    return f'{na} to {qb}' if ua and ua == ub else f'{qa} to {qb}'


# The roll-kiss class compares the bending in use (the value) with the bending above which the
# work rolls clear each other outside the strip (the limit, computed by the roll model: the rolls
# touch below it). Its value is a setting, not a quantity that grows towards the limit, so a
# share of the limit carries no information (it is always 100 % when the bending in use is 0):
# it is shown as "bending in use", "the rolls clear above", "... short" and no share.
SC_KISS = ('roll_kiss',)


def _sc_value(row):
    pre = 'bending in use: ' if row.get('class_id') in SC_KISS else ''
    if row.get('value_range') and row['value_range'][0] != row['value_range'][1]:
        return pre + _sc_span(row['value_range'][0], row['value_range'][1], row['value_unit'])
    return pre + _q(row['value'], row['value_unit']) if row.get('value') is not None else ''


SC_LIMIT_KIND = {'maximum': 'at most ', 'minimum': 'at least '}


def _sc_limit(row):
    """The limit with its kind ('at most 3 %'), '' without one."""
    lim, u = row.get('limit'), row.get('limit_unit') or ''
    pre = SC_LIMIT_KIND.get(row.get('limit_kind'), '')
    if row.get('class_id') in SC_KISS:
        pre = 'the rolls clear above '
    if row.get('status') == 'NO_COMPARISON_OTHER_ALLOY' and row.get('limit_band'):
        return 'band ' + _sc_span(*row['limit_band'], u)
    if row.get('limit_range'):
        a, b = row['limit_range'][:2]
        return pre + (_q(a, u) if a == b else _sc_span(a, b, u))
    if lim is None:
        return ''
    if isinstance(lim, list):
        return _sc_span(lim[0], lim[1], u)
    return pre + _q(lim, u)


def _sc_has_limit(row):
    return row.get('limit') is not None or bool(row.get('limit_range'))


def _sc_margin(row):
    """'room 4.13 MN (69.1 % of the limit)', 'outside by 0.76 to 3.64 percentage points', 'none:
    at the limit'; a fraction only where it is at most 100 % of the limit (A6 (b)); a fraction
    quantity in percentage points (A6, the herringbone fix)."""
    u = _sc_diff_unit(row.get('value_unit'))
    kiss = row.get('class_id') in SC_KISS
    mr = row.get('margin_range')
    if mr and mr[0] != mr[1]:
        a, b = sorted(mr[:2])
        if a >= 0:
            out = f'room {_sc_span(a, b, u)}'
        elif b <= 0:
            out = (f'{_sc_span(-b, -a, u)} short' if kiss
                   else f'outside by {_sc_span(-b, -a, u)}')
        else:
            out = f'outside by {_q(-a, u)} to room {_q(b, u)}'
        fr = row.get('margin_fraction_range') or []
        if kiss:
            return out
        if len(fr) == 2 and all(_ok(x) and abs(x) <= 1 for x in fr) and a * b > 0:
            lo, hi = sorted(abs(x) for x in fr)
            out += (f' ({_g3(100 * lo)} % of the limit)' if _g3(100 * lo) == _g3(100 * hi)
                    else f' ({_g3(100 * lo)} % to {_g3(100 * hi)} % of the limit)')
        return out
    m = row.get('margin')
    if m is None:
        return ''
    if m == 0:
        return 'none: at the limit'
    if kiss:
        return f'room {_q(m, u)}' if m > 0 else f'{_q(-m, u)} short'
    out = f'room {_q(m, u)}' if m > 0 else f'outside by {_q(-m, u)}'
    f = row.get('margin_fraction')
    if _ok(f) and abs(f) <= 1:
        out += f' ({_g3(100 * abs(f))} % of the limit)'
    return out


def _sc_loop(sc, label):
    """The words of the gauge loop's credit on a pass (A8: the budget row's condition)."""
    gt = sc.get('gauge_tolerance') or {}
    for e in gt.get('passes') or []:
        if e.get('label') == label:
            for b in (e.get('budgets') or {}).values():
                if isinstance(b, dict):
                    st = (b.get('loop') or {}).get('status')
                    return SC_LOOP_WORDS.get(st or 'NO_GAUGE_LOOP_ENTERED',
                                             'no gauge control credited')
    return 'no gauge control credited'


SC_BUDGET_CLASSES = ('thickness', 'off_gauge_speed_change')


def _sc_condition(row, sc, label):
    """The few words the status cell carries beside the status: the budget's condition (A8),
    a limit the tool computes itself (A6 (a)), the reason of a row not assessable."""
    st = row.get('status')
    out = []
    if row.get('class_id') in SC_BUDGET_CLASSES and st in (
            'WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE',
            'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE'):
        held = (sc.get('gauge_tolerance') or {}).get('held') or 'a held screw position'
        out.append(f'at {held}, {_sc_loop(sc, label)}')
    if _sc_has_limit(row) and row.get('limit_origin') == 'computed':
        out.append('against a limit the tool computes itself')
    elif _sc_has_limit(row) and row.get('limit_origin') == 'tool_threshold':
        out.append('against a threshold the tool sets itself')
    if st == 'NOT_ASSESSABLE':
        out.append(_sc_reason(row))
    if row.get('class_id') == 'herringbone' and st in SC_MARGIN_STATUSES:
        out.append('the tool applies the band to Al-Mg alloys with 2 % Mg or more')
    if row.get('target_note'):                                  # issue 95: a loose-edge target
        out.append('your target has loose edges on purpose')
    return '; '.join(x for x in out if x)


def _sc_reason(row):
    """The plain reason of a row not assessable: its ``reason`` when that is words, else the
    clause after "not assessable:" of its own sentence (a reason code never reaches the page)."""
    why = row.get('reason') or ''
    if why and not why.replace('_', '').isupper():
        return why
    t = row.get('sentence') or ''
    i = t.find('not assessable: ')
    if i < 0:
        return ''
    t = t[i + len('not assessable: '):]
    j = t.find('. ')
    return t[:j] if j >= 0 else t.rstrip('.')


def _sc_title(row):
    """Where the limit comes from, for the title attribute of the origin mark."""
    s = row.get('limit_source') or {}
    ids = ', '.join(s.get('sources') or [])
    parts = [s.get('standard') or '']
    if ids:
        parts.append(ids)
    if s.get('read_tag'):
        parts.append('read as ' + s['read_tag'])
    return '; '.join(x for x in parts if x)


SC_NO_LIMIT = {'LIMIT_NOT_ENTERED': 'none entered', 'NO_PUBLISHED_LIMIT': 'none published',
               'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED': 'in another unit (see details)',
               'LIMIT_ONLY_NO_MODEL': 'published (see details)',
               'INFORMATION_ONLY': 'published window (see details)'}


def _sc_limit_cell(row):
    lim = _sc_limit(row)
    if not lim:
        st = row.get('status')
        if st in SC_MARGIN_STATUSES:
            words = 'a check without a number'
        elif st in ('NO_MODEL', 'SET_BEFORE_OR_AFTER_ROLLING') and \
                (row.get('limit_source') or {}).get('sources'):
            words = 'published (see details)'
        else:
            words = SC_NO_LIMIT.get(st, 'not compared')
        return f'<span class="mute">{_e(words)}</span>'
    og = row.get('limit_origin')
    word = sc_origin_words(row)
    chip = (f' <span class="og og-{_e(og)}" title="{_e(_sc_title(row))}">{_e(word)}</span>'
            if word else '')
    return f'{_e(lim)}{chip}'


def _sc_estimates(row, names):
    est = row.get('estimates') or []
    if len(est) < 2:
        return ''
    u, lu = row.get('value_unit') or '', row.get('limit_unit') or row.get('value_unit') or ''
    items = []
    for e in est:
        t = f'{sc_plain(e.get("name") or "", names)}: '
        bits = []
        if e.get('value') is not None:
            bits.append(_q(e['value'], u))
        if isinstance(e.get('limit'), (int, float)) and row.get('estimates_are') == 'limit':
            bits.append('limit ' + _q(e['limit'], lu))
        if e.get('margin') is not None:
            m = e['margin']
            bits.append(('room ' if m >= 0 else 'outside by ')
                        + _q(abs(m), _sc_diff_unit(u)))
        items.append(_e(t + ', '.join(bits)))
    return ('<p class="sub">The estimates' + (f' ({_e(sc_plain(row["estimates_of"], names))})'
                                               if row.get('estimates_of') else '') + ':</p>'
            + _ul(items))


def _sc_budget(sc, row, label):
    """The gauge budget of a thickness row: the contribution of each disturbance per gauge
    estimate, and the disturbances (``setup_check.gauge_words``)."""
    if row.get('class_id') != 'thickness':
        return ''
    gt = sc.get('gauge_tolerance') or {}
    e = next((x for x in gt.get('passes') or [] if x.get('label') == label), None)
    if not e:
        return ''
    names = {'gap_open': 'with the gap open',
             'rolls_touch': 'with the work rolls touching outside the strip',
             'rolls_touch_other': 'with the work rolls touching, the roll model\'s other '
                                  'estimate'}
    items = []
    for k, b in (e.get('budgets') or {}).items():
        if isinstance(b, dict) and b.get('terms'):
            items.append(_e(names.get(k, k) + ': ' + '; '.join(t['words'] for t in b['terms'])))
    dist = [_e(d['sentence']) for d in gt.get('disturbances') or [] if d.get('sentence')]
    return (('<p class="sub">What the gauge variation is made of (worst-case sum):</p>'
             + _ul(items) if items else '')
            + ('<p class="sub">The disturbances:</p>' + _ul(dist) if dist else ''))


def _sc_noise(row):
    """SPEC29 package 15: the gauge's noise beside the budget of the thickness row of the
    last checked pass ('' elsewhere)."""
    mn = row.get('measurement_noise')
    if not isinstance(mn, dict) or not mn.get('sentence'):
        return ''
    return f'<p class="note">{_e(mn["sentence"])}</p>'


def _sc_prov(row, names):
    """The provenance line: where the values come from, the engine paths and the internal
    names of the roll model's estimates (the only place those appear)."""
    bits = []
    cf = row.get('computed_from')
    if cf:
        bits.append('values from ' + SC_FROM_WORDS.get(cf, cf))
    if row.get('engine_path'):
        bits.append('engine paths ' + ', '.join(row['engine_path']))
    if any(SC_LEVEL_INTERNAL[k] in (e.get('name') or '') for e in row.get('estimates') or []
           for k in SC_LEVEL_INTERNAL) or SC_LEVEL_INTERNAL['pointwise'] in (row.get('sentence')
                                                                          or ''):
        bits.append('the roll model\'s estimates in the engine: '
                    + '; '.join(f'{SC_LEVEL_INTERNAL[k]} = {names.get(k, "")}'
                                for k in SC_LEVEL_INTERNAL))
    return (f'<p class="prov">Provenance: {_e("; ".join(bits))}.</p>' if bits else '')


def _sc_row_details(row, sc, label, names):
    s = row.get('limit_source') or {}
    src = ''
    if _sc_has_limit(row) or s.get('sources'):
        lim = (s.get('standard') or '') + (f'; {s["note"]}' if s.get('note') else '')
        ids = ', '.join(s.get('sources') or [])
        src = ('<p class="src">Limit: ' + _e(sc_plain(lim, names))
               + (f'. Sources: {_e(ids)}' if ids else '')
               + (f', read as {_e(s["read_tag"])}' if s.get('read_tag') else '') + '.</p>')
    ends = ''
    fr = _sc_fr(row)
    if fr:
        ends = ''.join(
            f'<p>At friction {_e(_sc_g(e["friction"]))}, the '
            f'{"lower" if e["end"] == "lower" else "upper"} end of the range your force allows: '
            f'{_e(sc_plain(e["row"].get("sentence") or "", names))}</p>'
            for e in fr['ends'] if e.get('row'))
    body = (f'<p>{_e(sc_plain(row.get("sentence") or "", names))}</p>' + ends
            + _sc_estimates(row, names) + _sc_budget(sc, row, label) + _sc_noise(row) + src
            + _sc_prov(row, names))
    return f'<details class="more"><summary>details</summary>{body}</details>'


SC_MARGIN_STATUSES = ('WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE',
                      'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE',
                      'DEPENDS_ON_THE_FRICTION_RANGE')
# a check with a status and no number: what kind of check it is (value when within, outside)
SC_NO_NUMBER = {'model_domain': ('inside its range', 'outside its range')}
SC_NO_VALUE_WORDS = {'NO_MODEL': 'no model', 'LIMIT_ONLY_NO_MODEL': 'no model',
                     'SET_BEFORE_OR_AFTER_ROLLING': 'not modelled',
                     'ARISES_IN_DOUBLED_PASS_NOT_MODELLED': 'not modelled',
                     'NOT_ASSESSED_NEEDS_YOUR_VALUE': 'needs your value'}


def _sc_value_cell(row):
    """The value, or in a few words what the row holds instead: the kind of check for a row
    with a status and no number, 'no model', 'needs your value', 'no value'."""
    val = _sc_value(row)
    if val:
        return _e(val)
    st = row.get('status')
    if st in SC_MARGIN_STATUSES:
        within, outside = SC_NO_NUMBER.get(row.get('class_id'), ('within', 'outside'))
        return _e(outside if sc_status_kind(row) == 'outside' else within)
    return f'<span class="mute">{_e(SC_NO_VALUE_WORDS.get(st, "no value"))}</span>'


SC_RESTS_TAG = 'rests on the flow stress'


def _sc_fr(row):
    """The friction range of a row of a pass on a logged force where the rolls touch (SPEC26
    package 2 review), or None: its value, limit and margin cells then show both ends."""
    fr = row.get('friction_range')
    if not isinstance(fr, dict) or fr.get('status') not in (
            'SAME_STATUS_AT_BOTH_ENDS', 'STATUS_DIFFERS_BETWEEN_THE_ENDS'):
        return None
    return fr


def _sc_value_text(row):
    fr = _sc_fr(row)
    if fr and fr.get('value_words'):
        return _e(fr['value_words'])
    if fr and fr.get('status') == 'STATUS_DIFFERS_BETWEEN_THE_ENDS':
        return '<span class="mute">see the margin at each end</span>'
    return _sc_value_cell(row)


def _sc_limit_text(row):
    fr = _sc_fr(row)
    if fr:
        lims = [(e['friction'], _sc_limit(e['row'])) for e in fr['ends'] if e.get('row')]
        if len(lims) == 2 and lims[0][1] != lims[1][1] and all(x for _, x in lims):
            return _e('; '.join(f'{lim} at {_sc_g(mu)}' for mu, lim in lims))
    return _sc_limit_cell(row)


def _sc_margin_text(row):
    fr = _sc_fr(row)
    if fr and fr.get('margin_words'):
        return fr['margin_words']
    return _sc_margin(row)


def _sc_row_html(row, sc, label, names, weakest=None, rests=()):
    """One class: a row of the five columns and, under it across the whole width, its details
    (closed). ``rests``: the classes of a pass whose friction was backed out of its logged
    force that rest on the flow stress (SPEC26 package 2), marked; nothing else changes."""
    kind, words = sc_status_words(row)
    cond = _sc_condition(row, sc, label)
    is_w = bool(weakest and weakest.get('class_id') == row.get('class_id'))
    tag = ' <span class="tag">closest on this pass</span>' if is_w else ''
    if row.get('class_id') in rests:
        tag += f' <span class="tag">{SC_RESTS_TAG}</span>'
    name = f'<span class="nm">{_e(row.get("plain_name") or row.get("name") or "")}</span>{tag}'
    status = _sc_chip(kind, words) + (f'<span class="cond">{_e(sc_plain(cond, names))}</span>'
                                      if cond else '')
    return (f'<tr class="r-{kind} rm"><td>{name}</td>'
            f'<td>{_sc_value_text(row)}</td>'
            f'<td>{_sc_limit_text(row)}</td><td>{_e(_sc_margin_text(row))}</td><td>{status}</td>'
            '</tr>'
            f'<tr class="det"><td colspan="5">{_sc_row_details(row, sc, label, names)}</td></tr>')


def _sc_table(rows, sc, label, names, weakest=None, grouped=True, rests=()):
    head = ''.join(f'<th scope="col">{_e(h)}</th>' for h in SC_COLUMNS)
    body = []
    groups = SC_GROUPS if grouped else ((None, None),)
    for g, title in groups:
        rs = [x for x in rows if g is None or x.get('group') == g]
        if g is not None and not rs:
            continue
        if title:
            body.append(f'<tr class="grp"><th colspan="5" scope="rowgroup">{_e(title)}</th></tr>')
        body += [_sc_row_html(x, sc, label, names, weakest, rests) for x in rs]
    left = [x for x in rows if grouped and x.get('group') not in dict(SC_GROUPS)]
    body += [_sc_row_html(x, sc, label, names, weakest, rests) for x in left]
    return (f'<div class="scroll"><table class="sct"><colgroup><col class="c1"><col class="c2">'
            f'<col class="c3"><col class="c4"><col class="c5"></colgroup><thead><tr>{head}</tr>'
            f'</thead><tbody>{"".join(body)}</tbody></table></div>')


def _sc_counts(rows):
    n = {}
    for x in rows:
        k = sc_status_kind(x)
        n[k] = n.get(k, 0) + 1
    return ''.join(_sc_chip(k, f'{n[k]} {SC_KINDS[k]}', 'cnt') for k in SC_KINDS if n.get(k))


def _sc_short_label(label):
    """The code of a pass label ('F2' of 'F2 finishing'); a numbered pass keeps its number
    ('pass 2': issue 100, unnamed passes all read "pass")."""
    words = (label or '').split(' ')
    numbered = words[0].lower() == 'pass' and len(words) > 1 and words[1][:1].isdigit()
    return ' '.join(words[:2 if numbered else 1])


def _sc_takeaway(row, sc, label, names):
    """One sentence for the summary: the row, its value against its limit and origin, the
    status in words with its condition."""
    kind, words = sc_status_words(row)
    lim = _sc_limit(row)
    og = sc_origin_words(row)
    val = _sc_value(row)
    t = row.get('plain_name') or ''
    if val and lim:
        t += (f': {val}; {lim}' if row.get('class_id') in SC_KISS else
              f': {val} against {lim}') + (f' ({og})' if og else '')
    t += f'; {words}'
    m = _sc_margin(row)
    if _sc_fr(row) and _sc_fr(row).get('margin_words'):
        m = ''
        t += f' ({_sc_fr(row)["margin_words"]})'
    if m.startswith('outside by '):
        t += ', by ' + m[len('outside by '):]
    elif m.startswith('room ') or m.endswith(' short'):
        t += ', ' + m
    cond = _sc_condition(row, sc, label)
    if cond:
        t += f', {cond}'
    return kind, sc_plain(t, names) + '.'


def _sc_summary(sc, r):
    out = []
    route_w = (sc.get('weakest') or {}).get('label')
    for p in sc.get('passes') or []:
        w = p.get('weakest') or {}
        names = _sc_names(sc, p['label'], r)
        pn = p.get('pass_name') or p['label']
        who = _e(pn) + (' <span class="tag">pass under study</span>' if p.get('is_case_pass')
                        else '')
        row = next((x for x in p.get('rows') or [] if x.get('class_id') == w.get('class_id')),
                   None)
        if sc_not_calculated(p):
            out.append(f'<li>{_sc_chip("no_comparison", "not calculated")}<b>{who}</b>: '
                       f'{SC_NO_RESULT}. Its roll force, slip and thickness are not checked.</li>')
            continue
        if row is None and sc_unsaid(p):
            out.append(f'<li>{_sc_chip("no_comparison", "not checked")}<b>{who}</b>: '
                       f'{SC_NOT_CHECKED}. Each row says what it would be if the pass is rolled '
                       'single.</li>')
            continue
        if row is None:
            out.append(f'<li>{_sc_chip("no_comparison", "no margin")}<b>{who}</b>: no row has '
                       'a margin against an entered or published limit.</li>')
            continue
        kind, t = _sc_takeaway(row, sc, p['label'], names)
        extra = (' <span class="tag">closest of the route</span>' if p['label'] == route_w
                 else '')
        out.append(f'<li>{_sc_chip(kind, SC_KINDS[kind])}<b>{who}</b>{extra}: {_e(t)}</li>')
    return ('<p class="lab2">Closest to an entered or published limit, per checked pass:</p>'
            '<ul class="sum">' + ''.join(out) + '</ul>')


def _sc_route(sc):
    rt = sc.get('route') or {}
    case = rt.get('case_pass_label')

    def lab(x):
        return f'<span title="{_e(x)}">{_e(_sc_short_label(x))}</span>'
    checked = rt.get('checked_labels') or []
    route = ' → '.join(lab(x) for x in rt.get('labels') or []) or 'no pass'
    t = f'Route: {route}'
    if case:
        t += f' (pass under study: {lab(case)})'
    t += '. Checked: ' + (', '.join(lab(x) for x in checked) if checked else 'no pass') + '.'
    if rt.get('left_out'):
        t += ' Left out, not on this route: ' + ', '.join(lab(x) for x in rt['left_out']) + '.'
    dbl = SC_DOUBLED_WORDS.get(rt.get('last_pass_doubled'))
    if rt.get('doubled_pass_in_route') is False:
        dbl = 'the double pass to the product gauge is not in the route'
    if dbl:
        t += f' {_e(dbl[0].upper() + dbl[1:])}.'
    return f'<p class="route">{t}</p>'


def _sc_legend(sc=None):
    legend = dict(SC_KIND_LEGEND)
    if any(x.get('status') == 'DEPENDS_ON_THE_FRICTION_RANGE'
           for p in (sc or {}).get('passes') or [] for x in p.get('rows') or []):
        legend['depends'] += (', or on the friction within the range your logged roll force '
                              'allows')
    marks = ' '.join(_sc_chip(k, w, 'lg') for k, w in legend.items())
    return (f'<p class="legend">{marks}<br>The limit says where it comes from: '
            '<span class="og og-entered">entered</span> <span class="og og-published">'
            'published</span> <span class="og og-computed">computed by the tool</span> '
            '<span class="og og-tool_threshold">threshold set by the tool</span>; hover it for '
            'the source, or open a row\'s details.</p>')


def _sc_how_to_read(sc, r):
    names = _sc_names(sc, (sc.get('route') or {}).get('case_pass_label'), r)
    est = [f'“{_e(names.get(k, ""))}”: the roll model with {_e(SC_LEVEL_WHAT[k])}'
           for k in SC_LEVEL_INTERNAL]
    return ('<details class="how"><summary>How to read this part</summary>'
            '<p>Each row compares one model value of the pass with one limit. The margin is the '
            'room left to the limit (or how far the value is past it); the status says it in '
            'words. A row against a limit the tool computes itself is a screening number, '
            'read apart from the published and entered limits.</p>'
            '<p>Where the roll model gives two estimates, both are shown. They are named by how '
            'strongly strip tension acts on the gauge, read from each pass\'s own result:</p>'
            + _ul(est) + '<p>The gauge variation of a thickness row is what the model expects '
            'at a held screw position from the stated disturbances, not a prediction of the '
            'mill\'s gauge performance.</p></details>')


def _sc_computed(sc, r):
    near = sc.get('closest_to_computed_limits') or []
    if not near:
        return ''
    rows = {(p['label'], x.get('class_id')): x for p in sc.get('passes') or []
            for x in p.get('rows') or []}
    items = []
    for x in near:
        names = _sc_names(sc, x.get('label'), r)
        row = rows.get((x.get('label'), x.get('class_id')))
        kind = sc_status_kind(row) if row else 'no_comparison'
        words = sc_status_words(row)[1] if row else ''
        items.append(f'{_sc_chip(kind, words)} <b>{_e(_sc_short_label(x.get("label")))}</b>: '
                     f'{_e(sc_plain(x["sentence"], names))}')
    return ('<details class="near"><summary>Closest to a limit the tool computes itself '
            f'({len(near)}): screening numbers, read apart</summary><p class="note">These '
            'limits are results of the tool\'s own models, not published or entered limits.'
            '</p>' + _ul(items) + '</details>')


def _sc_pass(p, sc, r, is_open):
    names = _sc_names(sc, p['label'], r)
    mr = p.get('model_range') or {}
    pn = p.get('pass_name') or p['label']
    rows = p.get('rows') or []
    doubt = ''
    if mr.get('status') == 'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL':
        doubt = _state_p('Doubtful: ' + '; '.join(mr.get('reasons') or []) + '.')
    summ = (f'<summary><span class="pn">{_e(pn)}</span>'
            + (' <span class="tag">pass under study</span>' if p.get('is_case_pass') else '')
            + (' <span class="tag t-doubt">doubtful</span>' if doubt else '')
            + f'<span class="cnts">{_sc_counts(rows)}</span></summary>')
    fs = p.get('friction_source') or {}
    fric = ''.join(f'<p class="note">{_e(sc_plain(fs[k], names))}</p>'
                   for k in ('words', 'held_words') if fs.get(k))
    return (f'<details class="pass"{" open" if is_open else ""}>{summ}{doubt}{fric}'
            + _sc_table(rows, sc, p['label'], names,
                        None if sc_not_calculated(p) else p.get('weakest'),
                        rests=fs.get('rests_on_flow_stress') or ()) + '</details>')


def _has_key(obj, key):
    """True when a dict anywhere in ``obj`` carries ``key`` (SPEC30 package 2)."""
    if isinstance(obj, dict):
        return key in obj or any(_has_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_has_key(v, key) for v in obj)
    return False


SETUP_ROWS_TITLE = 'Set-up check: every check, pass by pass'


def _sc_last_pass(sc, r):
    """Issue 88: the last checked pass in short, for the pages before the appendices: the rows
    with a margin, without their details (every row with its details is in the appendix)."""
    passes = sc.get('passes') or []
    if not passes:
        return ''
    last = ((sc.get('route') or {}).get('checked_labels') or [passes[-1]['label']])[-1]
    p = next((x for x in passes if x['label'] == last), passes[-1])
    rows = [x for x in p.get('rows') or [] if x.get('status') in SC_MARGIN_STATUSES]
    if not rows:
        return ''
    head = ''.join(f'<th scope="col">{_e(h)}</th>' for h in SC_COLUMNS)
    body = ''.join(
        f'<tr><td>{_e(x.get("plain_name") or x.get("name") or "")}</td>'
        f'<td>{_sc_value_text(x)}</td><td>{_sc_limit_text(x)}</td>'
        f'<td>{_e(_sc_margin_text(x))}</td><td>{_sc_chip(*sc_status_words(x))}</td></tr>'
        for x in rows)
    more = len(p.get('rows') or []) - len(rows)
    return (f'<h3>{_e(p.get("pass_name") or p["label"])}: the checks with a limit</h3>'
            f'<div class="scroll"><table class="sct2"><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div><p class="note">'
            + (f'{more} more checks of this pass have no comparison. ' if more else '')
            + 'Every check of every pass, with its conditions and sources, is under '
            f'“{_e(SETUP_ROWS_TITLE)}”.</p>')


def _setup_check_block(r):
    """The set-up part whole: what stands before the appendices and what stands in them."""
    return ''.join(_setup_check_parts(r))


def _setup_check_parts(r):
    """SPEC24 packages 4 to 9: the part "Set-up check: the closest limits"
    (nothing when the case has no setup_check). First screen: product and scope, route, per
    checked pass the margin closest to an entered or published limit, the statement that it is
    not a verdict; then one table per checked pass (the last open), the route rows, the classes
    without a model collapsed, and Part B when the sensitivity run is in the result.

    Issue 88: in two parts, (before the appendices, in the appendices)."""
    sc = r.get('setup_check')
    if not isinstance(sc, dict) or sc.get('not_supplied'):
        return '', ''
    head = '<section class="sc"><h2>Set-up check: the closest limits</h2>'
    if _bad(sc):
        return (head + _state_p(_bad(sc)) + _along_coil_block(sc.get('along_coil'))
                + '</section>'), ''
    pr = sc.get('product') or {}
    scope = sc.get('product_scope') or {}
    out = [head, '<div class="top">']
    out.append(f'<p class="prod">Product: <strong>{_e(pr.get("name") or "")}</strong>.</p>')
    if scope.get('sentence'):
        out.append(f'<p class="warn">{_e(scope["sentence"])}</p>')
    out.append(_sc_route(sc))
    out.append(_sc_summary(sc, r))
    out.append(f'<p class="stmt">{_e(SC_STATEMENT)}</p>')
    out.append(_sc_legend(sc))
    out.append('</div>')
    names = _sc_names(sc, (sc.get('route') or {}).get('case_pass_label'), r)
    first = out + [_drawn('The last checked pass', lambda: _sc_last_pass(sc, r)),
                   # each part on its own: one that cannot be drawn says so (issue 100)
                   _drawn('Strip break indicators',                     # issue 95 rank 5
                          lambda: _break_part(sc.get('break_indicators'), names)),
                   _drawn('Output and drive energy',                    # issue 95 rank 7
                          lambda: _output_part(sc.get('output_energy'), names)), '</section>']
    out = [f'<section class="sc"><h2>{_e(SETUP_ROWS_TITLE)}</h2>', _recipe_part(sc)]
    out.append(_sc_how_to_read(sc, r))
    out.append(_sc_computed(sc, r))
    passes = sc.get('passes') or []
    if passes:
        out.append('<h3>The table, pass by pass</h3>')
        last = (sc.get('route') or {}).get('checked_labels') or [passes[-1]['label']]
        for p in passes:
            out.append(_sc_pass(p, sc, r, p['label'] == last[-1]))
    route_rows = sc.get('route_rows') or []
    hide = ('NO_MODEL', 'SET_BEFORE_OR_AFTER_ROLLING', 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED')
    shown = [x for x in route_rows if x['status'] not in hide]
    hidden = [x for x in route_rows if x['status'] in hide]
    if shown or hidden:
        out.append('<h3>The route and the final gauge</h3>')
    names = _sc_names(sc, (sc.get('route') or {}).get('case_pass_label'), r)
    if shown:
        out.append(_sc_table(shown, sc, None, names, grouped=False))
    if hidden:
        out.append(f'<details class="nm-list"><summary>Classes the tool has no model for, '
                   f'classes set before or after rolling and classes of the doubled pass '
                   f'({len(hidden)})</summary>'
                   + _ul([_sc_chip('no_comparison', SETUP_STATUS_WORDS.get(x['status'], ''))
                          + ' ' + _e(sc_plain(x['sentence'], names)) for x in hidden])
                   + '</details>')
    counts = sc.get('status_counts') or {}
    notes = [_e(sc_plain(t, names)) for t in sc.get('sentences') or []]
    gc = _get(r, 'width', 'roll_stack', 'cambers', 'ground_camber')    # SPEC30 package 2
    if (isinstance(gc, dict) and gc.get('entered') is False and gc.get('sentence')
            and _has_key(sc.get('passes'), 'camber_basis')):
        notes.append(_e(gc['sentence']))
    out.append('<details class="how"><summary>How this check was made, and its limits'
               '</summary>' + _ul(notes)
               + '<p>Rows by status: ' + _e('; '.join(
                   f'{SETUP_STATUS_WORDS.get(k, _txt(k))} {v}' for k, v in sorted(counts.items())))
               + '.</p>' + _ul([_e(sc_plain(t, names)) for t in sc.get('limitations') or []])
               + (f'<p class="prov">Inputs from: {_e(sc_plain(sc["provenance"], names))}.</p>'
                  if sc.get('provenance') else '') + '</details>')
    out.append(_drawn('Surface for coating',                        # issue 95 rank 9
                      lambda: _coating_part(sc.get('surface_for_coating'))))
    out.append(_drawn('After the mill: final anneal',
                      lambda: _anneal_part(sc.get('final_anneal'))))
    out.append(_drawn('Between the passes',                         # SPEC30 package 6
                      lambda: _between_passes_part(sc.get('between_passes'))))
    out.append(_drawn('Over the full length',                       # SPEC30 package 8
                      lambda: _full_length_part(sc.get('full_length'))))
    out.append(_drawn('What moves it', lambda: _sensitivity_block(sc.get('sensitivity'), sc, r)))
    out.append(_drawn('Along the coil', lambda: _along_coil_block(sc.get('along_coil'))))
    out.append(_drawn('The doubled last pass', lambda: _doubled_pass_part(sc.get('doubled_pass'))))
    return ''.join(first), ''.join(out) + '</section>' + _drawn(
        'The strip outside the tolerance', lambda: _off_gauge_part(sc.get('off_gauge_length')))


def _break_part(b, names):
    """Issue 95 rank 5: "Strip break indicators" ('' without the block): per checked pass each
    row's sentence and what it is compared with, the stock against the producers' printed
    requirements, how it is read and its limits, and every source by its id, with how it was
    read. Read from the result; no status or mark of the limits."""
    if not isinstance(b, dict):
        return ''
    head = '<h3>Strip break indicators</h3>'
    if _bad(b):
        return head + _state_p(_bad(b))

    def t(x):
        return _e(sc_plain(x or '', names))
    rows = [[_e(p['pass_name']), t(x['sentence']), t(' '.join(x['details']))]
            for p in b['passes'] for x in p['rows']]
    st = b['stock']
    src = bprod.sources()
    cited = [f'{_e(x["id"])} ({_e(src[x["id"]].title)}; {_e(src[x["id"]].report_tag)}): '
             f'{_e(x["use"])}' for x in list(b['sources']) + list(st['sources'])]
    return (head + f'<p class="small">{_e(b["statement"])}</p>'
            + _table(('pass', 'indicator', 'how it is formed'), rows, 'wrapall')
            + f'<p><b>The stock.</b> {_e(st["sentence"])}</p>'
            + (_ul([t(x['sentence']) for x in st['rows']]) if st['rows'] else '')
            + '<details class="how"><summary>How the indicators are read, their limits and their '
              'sources</summary>' + _ul([_e(x) for x in b['basis'] + b['limitations']])
            + '<p>Sources:</p>' + _ul(cited) + '</details>')


def _figures_table(t):
    """A table of figures: the first column text, every other a right-aligned number."""
    def tr(tag, cells):
        return '<tr>' + ''.join(
            f'<{tag}' + (' scope="col"' if tag == 'th' else '')
            + (' style="text-align:right"' if i else '') + f'>{_e(c)}</{tag}>'
            for i, c in enumerate(cells)) + '</tr>'
    return (f'<div class="scroll"><table class="num"><thead>{tr("th", t["head"])}</thead><tbody>'
            + ''.join(tr('td', x['cells']) for x in t['rows']) + '</tbody></table></div>')


def _cited(items):
    src = bprod.sources()
    return _ul([f'{_e(x["id"])} ({_e(src[x["id"]].title)}; {_e(src[x["id"]].report_tag)}): '
                f'{_e(x["use"])}' for x in items])


def _figures_how(summary, b):
    """How the figures are formed, their limits and every source by its id."""
    return (f'<details class="how"><summary>{_e(summary)}</summary>'
            + _ul([_e(x) for x in list(b['basis']) + list(b['limitations'])])
            + ('<p>Sources:</p>' + _cited(b['sources']) if b['sources'] else '') + '</details>')


def _output_part(b, names):
    """Issue 95 rank 7: "Output and drive energy" ('' without the block): per checked pass and
    for the route, computed figures without a status or mark of the limits."""
    if not isinstance(b, dict):
        return ''
    from . import output_energy as oe
    head = f'<h3>{_e(oe.TITLE)}</h3>'
    if _bad(b):
        return head + _state_p(_bad(b))
    return (head + f'<p>{_e(b["statement"])}</p>'
            + f'<p><b>{_e(b["drives_only"])}</b></p>' + _figures_table(oe.energy_table(b))
            + _ul([_e(sc_plain(x, names)) for x in b['notes']])
            + _figures_how('How output and drive energy are formed, their limits and their '
                           'sources', b))


def _coating_part(b):
    """Issue 95 rank 9: "Surface for coating" ('' without the block): the wetting requirement with
    what is published to move it, and the roughness beside a published window. No status or mark
    of the limits."""
    if not isinstance(b, dict):
        return ''
    from . import after_mill as am
    head = f'<h3>{_e(am.COATING_TITLE)}</h3>'
    if _bad(b):
        return head + _state_p(_bad(b))
    w, r = b['wetting'], b['roughness']
    lines = [f'{_e(m["text"])} ({_e(m["read"])}: {_e(", ".join(m["sources"]))})'
             for m in w['movers'] if m['applies']]
    return (head + f'<p class="small">{_e(b["statement"])}</p>'
            + f'<p><b>{_e(w["requirement_sentence"])}</b> {_e(w["no_prediction"])}</p>'
            + (f'<p>{_e(w["answers_sentence"])}</p>' if w['answers_sentence'] else '')
            + f'<p>{_e(w["lead"])}</p>' + _ul(lines)
            + f'<p class="small">{_e(w["note"])} {_e(w["pens"])}</p>'
            + f'<p>{_e(r["sentence"])}</p>'
            + (f'<p><b>{_e(r["hint"])}</b></p>' if r.get('hint') else '')
            + (_ul([_e(x) for x in r['caveats']]) if r['caveats'] else '')
            + (f'<p class="small">{_e(r["reference"])}</p>' if r.get('reference') else '')
            + _figures_how('How these lines are chosen, their limits and their sources', b))


def _anneal_part(b):
    """Issue 95 rank 9: "After the mill: final anneal" ('' without the block, so for every hard
    product): the published rule as a time range, the answers beside it and the stated facts; in
    the short form of a partly annealed temper no rule and no range. No status or mark of the
    limits."""
    if not isinstance(b, dict):
        return ''
    from . import after_mill as am
    head = f'<h3>{_e(am.ANNEAL_TITLE)}</h3>'
    if _bad(b):
        return head + _state_p(_bad(b))
    rng = b['time_range']
    beside = [b[k]['sentence'] for k in ('temperature', 'time') if b[k]]
    return (head + f'<p><b>{_e(b["caveat"])}</b></p>'
            + f'<p class="small">{_e(b["annealed_sentence"])}</p>'
            + (f'<p>{_e(b["rule_sentence"])}</p>' if b['rule_sentence'] else '')
            + f'<p>{_e(b["time_range_sentence"])}</p>'
            + (f'<p>{_e(rng["doubled_sentence"])}</p>' if (rng or {}).get('doubled_sentence')
               else '')
            + (f'<p class="small">{_e(rng["examples_sentence"])}</p>' if rng else '')
            + (_ul([_e(x) for x in beside]) if beside else '')
            + '<p>Published beside it:</p>'
            + _ul([f'{_e(x["text"])} ({_e(x["read"])}: {_e(", ".join(x["sources"]))})'
                   for x in b['facts']])
            + _figures_how('Why no time range is given, the limits and the sources'
                           if b.get('form') == 'SHORT' else
                           'How the time range is formed, its limits and its sources', b))


def _off_gauge_part(b):
    """Issue 95 rank 7: the strip outside the thickness tolerance at head and tail, a
    section of its own after "Along the coil" ('' without the block)."""
    if not isinstance(b, dict) or b.get('not_supplied'):
        return ''
    from . import output_energy as oe
    head = f'<section><h3>{_e(oe.OG_TITLE)}</h3>'
    if _bad(b):
        return head + _state_p(_bad(b)) + '</section>'
    out = [head, f'<p>{_e(b["statement"])}</p>']
    for p in b['passes']:
        out.append(f'<p>{_e(p["sentence"])}</p>')
        if p['status'] == 'COMPUTED':
            out.append(f'<p>Tolerance: {_e(p["tolerance_words"])}.</p>'
                       + _figures_table(oe.off_gauge_table(p)))
    out.append(_ul([_e(x) for x in b['notes']]) if b['notes'] else '')
    if any(p['status'] == 'COMPUTED' for p in b['passes']):
        out.append(_figures_how('How this length is formed, its limits and its sources', b))
    return ''.join(out) + '</section>'


def _full_length_part(b):
    """SPEC30 package 8: "The full-length roll model beside the rows" ('' when it does not
    apply): per pass why it applies, the tilt for a level strip and the kiss force near and far
    (pointwise level, else kernel), and the sentence. Read from the result."""
    if not isinstance(b, dict) or not b.get('passes'):
        return ''

    def um(v):
        return '-' if v is None else f'{abs(v) * 1e6:.3g} µm'

    def kn(v):
        return '-' if v is None else f'{v / 1e3:.4g} kN'
    rows = []
    for p in b['passes']:
        lv = p['levels'].get('pointwise') or p['levels'].get('kernel') or {}
        rows.append([_e(p['pass_name']), _e('; '.join(p.get('reason_words') or [])),
                     _e(um(lv.get('tilt_for_level_strip_m'))),
                     _e(kn(lv.get('kiss_force_near_side_n'))),
                     _e(kn(lv.get('kiss_force_far_side_n')))])
    return ('<details class="acd"><summary>The full-length roll model beside the rows</summary>'
            + _table(('pass', 'why it applies', 'tilt for a level strip', 'kiss near side',
                      'kiss far side'), rows, 'wrapall')
            + _ul([_e(p['sentence']) for p in b['passes']] + [_e(b.get('statement') or '')])
            + '</details>')


def _between_passes_part(b):
    """SPEC30 package 6: "Between the passes" ('' when no wait is entered): a table of the
    route's passes with the wait, the entry and exit temperature and where the entry comes from,
    the published limit lines of a battery product, the sentences. Read from the result."""
    if not isinstance(b, dict):
        return ''
    from . import between_passes as bpw
    head = '<details class="acd"><summary>Between the passes</summary>'
    if b.get('status') == 'FAILED':
        return head + _state_p('Between the passes: ' + str(b.get('error'))) + '</details>'

    def t(k):
        return '-' if k is None else bpw.temperature_words(k)
    rows = [[_e(e['pass_name']),
             _e('-' if e.get('wait_s') is None else bpw.wait_words(e['wait_s'])),
             _e(t(e.get('entry_temperature_k'))),
             _e(t(e.get('entry_temperature_hottest_k')) if e.get('source') == 'chain' else '-'),
             _e(t(e.get('exit_temperature_k'))),
             _e('after the wait' if e.get('source') == 'chain' else 'entered')]
            for e in b.get('passes') or []]
    lim = [[_e(x['quantity']), _e(t(x.get('value_k'))), _e(t(x['limit_k'])),
            _e({'ABOVE': 'above', 'WITHIN': 'within'}.get(x['verdict'], 'not computed')),
            _e(' '.join(x.get('source') or []))] for x in b.get('limits') or []]
    return (head
            + (_table(('pass', 'wait before it', 'enters at (coil mean)', 'hottest point',
                       'leaves at', 'entry from'), rows, 'wrapall') if rows else '')
            + (_table(('published limit, final pass', 'value', 'limit', 'status', 'source'),
                      lim, 'wrapall') if lim else '')
            + _ul([_e(x) for x in b.get('sentences') or []])
            + (f'<p class="prov">Waits from: {_e(b["provenance"])}.</p>'
               if b.get('provenance') else '')
            + '</details>')


def _doubled_estimate_line(e):
    """One sentence of a doubled-pass estimate (``thin_gauge.one_strip``)."""
    if not isinstance(e, dict):
        return ''
    if e.get('status') == 'FAILED':
        return 'No estimate: ' + str(e.get('error'))
    return str(e.get('sentence') or '')


def _doubled_pass_part(d):
    """SPEC29 package 12: "The doubled pass, estimated as one strip of twice the gauge" ('' when
    the set-up check has no doubled last pass). An estimate: not the headline, not counted."""
    if not isinstance(d, dict):
        return ''
    head = ('<details class="acd"><summary>The doubled pass, estimated as one strip of twice '
            'the gauge</summary>')
    if d.get('status') == 'FAILED':
        return head + _state_p('The estimate: ' + str(d.get('error'))) + '</details>'

    def val(v, unit):
        return '-' if v is None else f'{v:.4g} {unit}'
    rows = ''.join(f'<tr><td>{_e(x["name"])}</td><td>{_e(val(x["value"], x["unit"]))}</td>'
                   f'<td>{_e(val(x["limit"], x["unit"]))}</td>'
                   f'<td>{_e(x["status_words"])}</td></tr>'
                   for x in d.get('limit_rows') or [])
    sheet = [_e(x['sentence']) for x in d.get('per_sheet_rows') or [] if x.get('sentence')]
    for x in d.get('per_sheet_rows') or []:
        if x.get('item') == 'pinholes':
            for st in x.get('standards') or []:
                for pr in st.get('rows') or []:
                    if pr.get('sentence'):
                        sheet.append(_e(pr['sentence']))
    return (head + f'<p class="warn">{_e(d.get("sentence") or "")}</p>'
            + ('<table><tr><th>quantity</th><th>estimate</th><th>entered limit</th>'
               '<th>status</th></tr>' + rows + '</table>' if rows else '')
            + (f'<p>{_e(fr["sentence"])}</p>' if (fr := d.get('friction_range') or {}).get(
                'sentence') else '')
            + _doubled_checks_part(d.get('pack'))
            + ('<p>Per sheet, without a roll gap:</p>' + _ul(sheet) if sheet else '')
            + ('<p class="note">Not built here: ' + _e('; '.join(d.get('not_built') or []))
               + '.</p>' if d.get('not_built') else '')
            + _doubled_rules_part(d.get('rules'))
            + '</details>')


def _doubled_checks_part(k):
    """The rows of the double pass computed on its own, as an estimate; '' without the block."""
    if not isinstance(k, dict):
        return ''
    if k.get('status') != 'ESTIMATE':
        return (f'<p class="note">The checks of the double pass were not computed: '
                f'{_e(k.get("reason") or "")}.</p>')
    names = k.get('estimate_names') or dict(SC_LEVEL_FALLBACK)
    rows = [[_e(r.get('plain_name') or r.get('name') or ''),
             _e(SC_KINDS.get(sc_status_kind(r), '')), _e(sc_plain(r.get('sentence') or '', names))]
            for r in k.get('rows') or []]
    left = [_e(x['reason'][:1].upper() + x['reason'][1:] + '.') for x in k.get('left_out') or []]
    return ('<p>The same checks as for the other passes, as estimates (not counted):</p>'
            + _table(('check', 'status', 'what it means'), rows, 'wrapall')
            + _ul([_e(t) for t in k.get('notes') or []] + left))


def _doubled_rules_part(rules):
    """SPEC29 package 14: the rule rows of the doubled pass (published practice; marks, never
    blocks); '' without them."""
    if not isinstance(rules, dict) or not rules.get('rows'):
        return ''
    rows = [[_e(x.get('name') or ''), _e(x.get('status_words') or ''),
             _e(x.get('sentence') or '')] for x in rules['rows']]
    return ('<p>Published practice of the doubled pass (rules that mark and never block):</p>'
            + _table(('rule', 'status', 'what it means'), rows, 'wrapall'))


# ============================================================================== along the coil
# SPEC25 package 8: the part "Along the coil" inside the set-up part, in the design of SPEC24
# package 9: the answer first (the not-a-verdict statement, the ramp sentence, per pass at most
# six takeaways, each with its status as word, mark and colour from the same status), then each
# part of the block as its own collapsed details with its table, sentences and chart (inline
# SVG drawn from the same rows as the table, L17), then the out-of-scope statement, visible.
# Presentation only: every number, status and sentence is read from the result. Nothing is
# rendered when the block is absent or not supplied, so a result without it renders as before.
AC_STATEMENT = ('A screening of one coil run from the values entered: not a record of the mill '
                'and not a verdict.')
AC_ENDS_NOTE = ('Friction against speed is not known for this mill: each friction end is one of '
                'the tool\'s assumptions (or your own statement), not a bound, and a mill can lie '
                'outside all of them.')
# A line with nothing to compare (the timeline, the roll gap at lower speed) has its own mark and
# word; "no comparison" stays for a row where a limit was looked for and none exists.
_SC_MARK['computed'] = '<path d="M6 1.3 10.7 6 6 10.7 1.3 6z" class="o"/>'
AC_KINDS = dict(SC_KINDS, computed='computed, no limit')
AC_KIND_LEGEND = dict(SC_KIND_LEGEND, computed='computed, no limit: a result of the tool with '
                                               'no limit to compare it with')
AC_MAIN_CHECK_WORDS = {'main_drive_power_curve': 'the main-drive power curve',
                       'max_torque_per_work_roll_nm': 'the maximum torque per work roll'}
AC_TITLES = {'timeline': 'The coil', 'speed_states': 'The roll gap at lower speed',
             'main_drive': 'The main drive (the rolls)',
             'reels': 'The reels', 'crown': 'Crown and bending', 'tail': 'The tail'}
AC_DETAILS = {'timeline': 'The coil: phases, times and speeds',
              'speed_states': 'The roll gap at each speed, as if steady',
              'reels': 'The reels: torque and tension through the ramps',
              'crown': 'Roll crown and bending along the coil',
              'tail': 'The tail: the entry tension falling to zero'}
AC_PHASE_SHORT = {'threading': 'threading', 'tension_on': 'tension on', 'ramp_up': 'speeding up',
                  'steady': 'run at speed', 'deceleration': 'slowing down', 'tailout': 'tail'}
AC_STATE_WORDS = {'BITE_REFUSED': 'refused by the roll-gap model',
                  'OUTSIDE_LAW_RANGE': 'outside the speeds of the law you entered',
                  'FAILED': 'the solve failed', 'NO_FRICTION': 'no friction from the law here'}
AC_TAIL_NOT_COMPARED = {
    'NOT_COMPARED_NOT_THE_FINAL_PASS': 'not compared with the tolerance: not the final pass',
    'NOT_COMPARED_NO_TOLERANCE': 'not compared: no thickness tolerance to compare with',
    'NOT_COMPARED_NO_STATE': 'not compared: no state of the tail to compare'}
AC_CROWN_LEVEL_WORDS = {
    'WITHIN_RANGE_THROUGHOUT': 'within the bender range at every time computed',
    'OUTSIDE_RANGE_AT_SOME_TIME': 'outside the bender range at some times, by an amount not known',
    'NOT_ASSESSED_AT_SOME_TIME': 'not assessed at some times',
    'NO_RANGE_ENTERED': 'no bender range entered', 'NOT_DEFINED': 'not defined on this pass'}
_AC_COLOUR = ('var(--more)', 'var(--less)')
_AC_DASH = ('', '6 3')


def _cap(t):
    return t[:1].upper() + t[1:] if t else t


def _ac_kind(margin, ref):
    """within, or close when less than 10 % of the limit is left (SPEC24 package 9's rule)."""
    if margin is not None and ref and abs(margin) < SC_CLOSE_FRACTION * abs(ref):
        return 'close'
    return 'within'


def _ac_left(c):
    """What is left to a limit a check is within: the share of the limit, or, where the limit
    is zero (no share can be formed: ``margin_fraction`` null), the absolute margin."""
    from . import setup_check as sc
    if c.get('margin_fraction') is None:
        return f'{sc.q(abs(c["margin"]), c["unit"])} left'
    return f'{sc.q(abs(c["margin_fraction"]), "fraction")} of it left'


def _ac_speeds(us):
    from . import coil_course as cc
    return cc._join([_sc_g(u) for u in us]) + ' m/s'


def _ac_not_computed(part):
    """The one line of a part that is not computed (its own sentence: what it needs)."""
    return part.get('sentence') or _bad(part) or 'not computed'


def _ac_refusals(xs):
    """'refused by the roll-gap model at 0.3, 1 and 2 m/s' of the states that have none."""
    groups = {}
    for x in xs:
        k = 'NO_FRICTION' if x.get('friction_coefficient') is None and \
            x.get('status') == 'COMPUTED' else x.get('status')
        groups.setdefault(k, []).append(x['exit_speed_m_s'])
    return '; '.join(f'{AC_STATE_WORDS.get(k, "not computed")} at {_ac_speeds(us)}'
                     for k, us in groups.items())


def _ac_ok(x):
    return x.get('status') == 'COMPUTED' and x.get('friction_coefficient') is not None


def _ac_why(x):
    return 'NO_FRICTION' if x.get('status') == 'COMPUTED' else x.get('status')


def _ac_runs(xs):
    """The states in order, consecutive states without a value and with the same reason
    grouped in one row (each computed state alone)."""
    out = []
    for x in xs:
        if out and not _ac_ok(x) and not _ac_ok(out[-1][-1]) and \
                _ac_why(x) == _ac_why(out[-1][-1]):
            out[-1].append(x)
        else:
            out.append([x])
    return out


# ------------------------------------------------------------------------------ the takeaways
def _ac_line_timeline(tl):
    from . import coil_course as cc
    from . import setup_check as sc
    if tl.get('status') not in cc.TIMELINE_STATUSES:
        return 'not_assessed', _ac_not_computed(tl)
    steady = next((p for p in tl['phases'] if p['phase'] == 'steady'), None)
    t = f'{cc.time_words(tl["total_time_s"])} from threading to the end of the tail'
    if steady and tl.get('status') == 'COMPUTED':
        t += (f'; {sc.q(steady["exit_length_share"], "fraction")} of the strip at the run speed '
              f'of {cc.speed_words(tl["run_speed_m_s"])}')
    elif tl.get('peak_exit_speed_m_s') is not None:
        t += (f'; the run speed of {cc.speed_words(tl["run_speed_m_s"])} is not reached (the '
              f'speed peaks at {cc.speed_words(tl["peak_exit_speed_m_s"])})')
    tr = tl.get('slow_down_trigger') or {}
    if tr.get('time_s') is not None:
        t += (f'; the slow-down starts at {cc.time_words(tr["time_s"])}, with the entry coil '
              f'{sc.q(tr["height_above_core_m"], "m")} above its core')
    return 'computed', t + '.'


def _ac_line_states(st):
    from . import coil_course as cc
    from . import coil_states as cs
    from . import setup_check as sc
    if st.get('status') != 'COMPUTED':
        return 'not_assessed', _ac_not_computed(st)
    screw = st.get('held_screw_words') or cs.HELD_SCREW_WORDS['position']
    out = []
    for end in st.get('ends') or []:
        xs = (st.get('states') or {}).get(end) or []
        w = (st.get('end_words') or {}).get(end, end)
        if end == 'friction_held' and cs.held_end_sentence(st) is not None:
            out.append(f'{w}: nothing changes with speed (roll force '
                       f'{sc.q(xs[-1]["held_gauge"]["force_n"], "N")} at every speed)')
            continue
        ok = [x for x in xs if _ac_ok(x)]
        bad = [x for x in xs if not _ac_ok(x)]
        if not ok:
            out.append(f'{w}: no state at any speed ({_ac_refusals(bad)})')
            continue
        lo = ok[0]
        t = f'{w}: the lowest speed with a state is {cc.speed_words(lo["exit_speed_m_s"])}'
        g = (lo.get('held_screw') or {}).get('gap_open') or {}
        if g.get('status') == 'COMPUTED' and lo['exit_speed_m_s'] < st['run_speed_m_s']:
            t += (f'; there, {screw}, the strip comes out {cs.change_words(g["change_fraction"])} '
                  'with the gap open')
        if bad:
            t += f'; {_ac_refusals(bad)}'
        out.append(t)
    return 'computed', '; '.join(out) + '.'


def _ac_line_reels(rb):
    from . import mill_limits as ml
    from . import reel_budget as rbm
    from . import setup_check as sc
    if rb.get('status') != 'COMPUTED':
        return 'not_assessed', _ac_not_computed(rb)
    evaluated, needs, errs, slack = [], [], [], []
    for name in ('unwind', 'rewind'):
        r = rb['reels'][name]
        if r.get('status') != 'COMPUTED':
            needs.append(r.get('sentence') or '')
            continue
        for pt in r.get('points') or []:
            evaluated += [(c, name, pt) for c in pt.get('checks') or []
                          if c['status'] in rbm.EVALUATED]
            te = (pt.get('tension_error') or {}).get('without_compensation') or {}
            if te.get('tension_error_n') is not None and te.get('share_of_set_tension') is not None:
                errs.append((abs(te['share_of_set_tension']), name, r, pt, te))
        slack += [(name, h) for h in r.get('lowest_holdable_tension') or []
                  if h.get('estimate') == 'without_compensation'
                  and h.get('status') == 'SET_TENSION_BELOW']
    if evaluated:
        c, name, pt = min(evaluated, key=lambda x: (x[0]['margin_fraction']
                                                   if x[0]['margin_fraction'] is not None
                                                   else math.inf))
        kind = ('outside' if c['status'] != ml.WITHIN else
                _ac_kind(c['margin'], c['limit']))
        t = (f'closest entered reel-drive limit: the {name} reel motor\'s '
             f'{rbm.LIMIT_WORDS.get(c["check"], c["check"])}, {sc.q(c["value"], c["unit"])} '
             f'against {sc.q(c["limit"], c["unit"])} {rbm.PHASE_WORDS[pt["phase"]]}, '
             + (_ac_left(c) if c['status'] == ml.WITHIN else
                f'outside by {sc.q(abs(c["margin"]), c["unit"])}'))
    else:
        kind = 'not_assessed'
        t = ('the reel drive limits are not entered, so the reel motors are not checked (the '
             'main drive has its own line)')
    parts = [t] + [x for x in needs if x]
    if errs:
        _, name, r, pt, te = max(errs, key=lambda x: x[0])
        x = te['tension_error_n']
        c = (f'computed by the tool, without inertia compensation: the {name} tension '
             f'({r["strip"]}) would {"drop" if x < 0 else "rise"} by up to '
             f'{sc.q(abs(x), "N")} ({sc.q(abs(te["share_of_set_tension"]), "fraction")} of the '
             f'set tension) {rbm.PHASE_WORDS[pt["phase"]]}')
        if slack:
            c += ': the strip would go slack ' + ' and '.join(
                f'on the {n} reel' + ('' if (n, h['phase']) == (name, pt['phase']) else
                                      f' {rbm.PHASE_WORDS[h["phase"]]}') for n, h in slack)
        else:
            c += '; the set tension stays above the lowest tension held at every ramp'
        parts.append(c)
    return kind, '; '.join(p.rstrip('.') for p in parts) + '.'


def _ac_crown_level(lv, rng):
    s = lv.get('summary') or {}
    st = s.get('status')
    if lv.get('status') != 'COMPUTED' or st is None:
        return 'not_assessed', None
    if st == 'WITHIN_RANGE_THROUGHOUT':
        ca = s.get('closest_approach') or {}
        ref = (rng or [None, None])[1 if ca.get('nearer_end') == 'upper' else 0]
        return _ac_kind(ca.get('margin_n_per_chock'), ref), ca
    if st == 'OUTSIDE_RANGE_AT_SOME_TIME':
        return 'outside', None
    return 'not_assessed', None


def _ac_merge(kinds):
    ks = set(kinds)
    if ks and ks <= {'within', 'close'}:
        return 'close' if 'close' in ks else 'within'
    if ks == {'outside'}:
        return 'outside'
    if 'outside' in ks:
        return 'depends'
    return 'not_assessed'


def _ac_line_crown(cr):
    from . import coil_crown as ccr
    from . import setup_check as sc
    if cr.get('status') != 'COMPUTED':
        return 'not_assessed', _ac_not_computed(cr)
    names = cr.get('estimate_names') or {}
    rng = cr.get('range_n_per_chock')
    kinds, out = [], []
    for end in cr.get('ends') or []:
        e = (cr.get('by_end') or {}).get(end) or {}
        w = (cr.get('end_words') or {}).get(end, end)
        if e.get('status') != 'COMPUTED':
            out.append(f'{w}: not formed ({e.get("reason") or "no state"})')
            continue
        clauses, closest = [], []
        lv_all = e.get('levels') or {}
        for lvl in [k for k in ccr.LEVELS if k in lv_all] + [k for k in lv_all
                                                              if k not in ccr.LEVELS]:
            lv = lv_all[lvl]
            k, ca = _ac_crown_level(lv, rng)
            kinds.append(k)
            nm = names.get(lvl, lvl)
            if ca:
                closest.append((ca, nm))
            else:
                st = (lv.get('summary') or {}).get('status')
                clauses.append(f'{nm}, {AC_CROWN_LEVEL_WORDS.get(st, "not assessed")}')
        if closest:
            ca0 = closest[0][0]
            same = all(c['time_s'] == ca0['time_s'] and c['nearer_end'] == ca0['nearer_end']
                       for c, _ in closest)
            at = ccr.at_words(ca0['time_s'], ca0['phase'])
            t = (f'{w}: the bending for a flat strip stays within the bender range you entered '
                 f'({_sc_span(rng[0], rng[1], "N")} per chock) at every time computed; ')
            if same:
                t += (f'closest to its {ca0["nearer_end"]} end at {at}: '
                      + ' and '.join(f'{sc.q(c["margin_n_per_chock"], "N")} per chock {nm}'
                                     for c, nm in closest))
            else:
                t += 'closest ' + '; '.join(
                    f'{sc.q(c["margin_n_per_chock"], "N")} per chock to its {c["nearer_end"]} '
                    f'end at {ccr.at_words(c["time_s"], c["phase"])} {nm}' for c, nm in closest)
            clauses.insert(0, t)
        elif clauses:
            clauses[0] = f'{w}: {clauses[0]}'
        else:
            clauses = [f'{w}: no level computed']
        out.append('; '.join(clauses))
    if not kinds:
        kinds = ['not_assessed']
    return _ac_merge(kinds), '; '.join(out) + '.'


def _ac_line_tail(tl):
    from . import coil_tail as ct
    from . import setup_check as sc
    if tl.get('status') != 'COMPUTED':
        return 'not_assessed', _ac_not_computed(tl)
    names = tl.get('estimate_names') or {}
    screw = tl.get('held_screw_words') or ''
    tol = tl.get('tolerance') or {}
    st = tol.get('status')
    out = []
    if st in ct.COMPARE_STATUSES[:5]:
        kind = {'WITHIN_LIMIT': 'within', 'WITHIN_FOR_EVERY_ESTIMATE': 'within',
                'OUTSIDE_LIMIT': 'outside', 'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside',
                'DEPENDS_ON_THE_ESTIMATE': 'depends'}[st]
        if kind == 'within':
            kind = _ac_kind(tol.get('margin_fraction'), 1.0)
        lim = sc.q(tol['limit_fraction'], 'fraction')
        for end in tl.get('ends') or []:
            # an estimate without a second response has no gauge and no words: left out, as the
            # engine's own sentence does (coil_tail._tolerance_sentence)
            b = {k: v for k, v in ((tol.get('by_end') or {}).get(end) or {}).items()
                 if v.get('status') != 'NOT_FORMED_NO_SECOND_RESPONSE'}
            w = tl['end_words'][end]
            if all(v.get('status') == 'NOT_FORMED_EVERY_STATE_REFUSED' for v in b.values()):
                out.append(f'{w}: every state of the tail is refused')
                continue
            out.append(f'{w}, {screw}: ' + '; '.join(
                f'{names.get(r, r)}, the gauge {b[r]["words"]}' for r in ct.ESTIMATES if r in b))
        t = f'against the ±{lim} tolerance, {tol.get("condition") or ""}: ' + '; '.join(out)
    else:
        kind = 'no_comparison'
        z = next((x for x in (tl.get('states') or {}).get('friction_held') or []
                  if x['entry_tension_fraction'] == 0.0 and x['status'] == 'COMPUTED'), None)
        t = AC_TAIL_NOT_COMPARED.get(st, 'not compared with the tolerance')
        if z:
            g = z['held_screw']
            t += (f'; at no entry tension, with friction held, {screw}, the strip comes out '
                  + ' and '.join(f'{ct.change_words(g[r]["change_fraction"])} {names.get(r, r)}'
                                 for r in ct.ESTIMATES if g.get(r, {}).get('status') ==
                                 'COMPUTED'))
    return kind, t + '.'


AC_LINES = (('timeline', _ac_line_timeline), ('speed_states', _ac_line_states),
            ('reels', _ac_line_reels), ('crown', _ac_line_crown), ('tail', _ac_line_tail))


def ac_takeaways(p):
    """[(part, kind, words)] of a pass of the block: one per part present (at most six), the
    status kind (mark and colour) and the words formed from the same values (L17)."""
    out = []
    for key, fn in AC_LINES:
        part = p.get(key)
        if isinstance(part, dict):
            kind, words = fn(part)
            out.append((key, kind, words))
            md = part.get('main_drive') if key == 'reels' else None
            if isinstance(md, dict) and md.get('status') == 'COMPUTED':
                out.append(('main_drive',) + _ac_line_main_drive(md))
    return out


def _ac_line_main_drive(md):
    """The main drive's closest entered limit per friction end with states (the headline rule:
    entered limits only), the speeds it is not checked at, and the limits not entered. Its own
    line, so a "within" here never reads as covering the reel drives."""
    from . import coil_course as cc
    from . import mill_limits as ml
    from . import setup_check as sc
    out, kinds, missing = [], [], set()
    groups = {}
    for end, rows in (md.get('ends') or {}).items():
        w = (md.get('end_words') or {}).get(end, end)
        ev = [(c, r) for r in rows for c in r.get('checks') or []
              if c['status'] in (ml.WITHIN, ml.OUTSIDE)]
        missing |= {c['check'] for r in rows for c in r.get('checks') or []
                    if c['status'] == ml.NOT_ENTERED}
        refused = [r['exit_speed_m_s'] for r in rows if r.get('state_status') != 'COMPUTED']
        if not ev:
            out.append(f'{w}: no entered limit checked' + (
                f' (no state at {_ac_speeds(refused)})' if refused else ''))
            kinds.append('not_assessed')
            continue
        c, r = min(ev, key=lambda x: (x[0]['margin_fraction'] if x[0]['margin_fraction']
                                      is not None else math.inf))
        within = c['status'] == ml.WITHIN
        kinds.append(_ac_kind(c['margin'], c['limit']) if within else 'outside')
        t = (f'{sc.q(c["value"], c["unit"])} against '
             f'{AC_MAIN_CHECK_WORDS.get(c["check"], c["check"])} of '
             f'{sc.q(c["limit"], c["unit"])} (entered) at {cc.speed_words(r["exit_speed_m_s"])}, '
             + (_ac_left(c) if within else
                f'outside by {sc.q(abs(c["margin"]), c["unit"])}'))
        groups.setdefault(t, []).append((w, refused))
    for t, ws in groups.items():
        names = cc._join([w for w, _ in ws])
        ref = '; '.join((f'{w}: ' if len(ws) > 1 else '')
                        + f'not checked at {_ac_speeds(rf)}, no state there'
                        for w, rf in ws if rf)
        out.insert(0, f'closest entered limit, {names}: {t}' + (f' ({ref})' if ref else ''))
    if missing:
        out.append('not checked, no limit entered: ' + cc._join(
            [AC_MAIN_CHECK_WORDS.get(k, k) for k in sorted(missing)]))
    return _ac_merge(kinds), '; '.join(out) + '.'



def _ac_summary(p):
    items = ''.join(f'<li>{_sc_chip(kind, AC_KINDS[kind])}<b>{_e(AC_TITLES[key])}</b>: '
                    f'{_e(words)}</li>' for key, kind, words in ac_takeaways(p))
    return (f'<p class="lab2">{_e(p.get("pass_name") or p.get("label") or "")}</p>'
            f'<ul class="sum">{items}</ul>')


# ------------------------------------------------------------------------------ charts
class _AcPlot:
    """One plot frame of the along-coil charts: linear axes, ticks, grid and labels in the
    tokens of the set-up part (both themes)."""

    def __init__(self, x0, x1, y0, y1, left, top, width, height):
        self.ax = _Axis(x0, x1, left, left + width)
        self.ay = _Axis(y0, y1, top + height, top)
        self.l, self.t, self.w, self.h = left, top, width, height

    def x(self, v):
        return self.ax(v)

    def y(self, v):
        return self.ay(v)

    def frame(self, xlabel, ylabel, xticks=None, xtick_fmt=_tick_label, ylab_y=None,
              yticks=None):
        out = [f'<rect x="{self.l}" y="{self.t}" width="{self.w}" height="{self.h}" '
               'class="fr"/>']
        for v in (yticks if yticks is not None else self.ay.ticks()):
            py = self.y(v)
            out.append(f'<line x1="{self.l}" y1="{py:.1f}" x2="{self.l + self.w}" '
                       f'y2="{py:.1f}" class="gl"/><text x="{self.l - 4}" y="{py + 4:.1f}" '
                       f'text-anchor="end" class="tk">{_e(_tick_label(v))}</text>')
        for v in (xticks if xticks is not None else self.ax.ticks()):
            px = self.x(v)
            out.append(f'<line x1="{px:.1f}" y1="{self.t + self.h}" x2="{px:.1f}" '
                       f'y2="{self.t + self.h + 4}" class="axl"/><text x="{px:.1f}" '
                       f'y="{self.t + self.h + 16}" text-anchor="middle" class="tk">'
                       f'{_e(xtick_fmt(v))}</text>')
        if ylabel:
            yy = self.t - 5 if ylab_y is None else ylab_y
            out.append(f'<text x="{self.l - 34}" y="{yy}" class="axt">{_e(ylabel)}</text>')
        if xlabel:
            out.append(f'<text x="{self.l + self.w / 2:.1f}" y="{self.t + self.h + 31}" '
                       f'text-anchor="middle" class="axt">{_e(xlabel)}</text>')
        return out


def _ac_svg(width, height, label, parts):
    return (f'<svg viewBox="0 0 {width} {height}" class="acs" style="max-width:{width}px" '
            f'role="img" aria-label="{_e(label)}"><title>{_e(label)}</title>'
            + ''.join(parts) + '</svg>')


def _ac_dot(px, py, colour, data, shape='circle'):
    attrs = ''.join(f' data-{k}="{_e(v) if isinstance(v, str) else repr(v)}"'
                    for k, v in data.items()) if data else ''
    cls = 'pt' if data else 'kp'
    if shape == 'square':
        return (f'<rect x="{px - 2.8:.1f}" y="{py - 2.8:.1f}" width="5.6" height="5.6" '
                f'fill="{colour}" class="{cls}"{attrs}/>')
    return f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.8" fill="{colour}" class="{cls}"{attrs}/>'


def _ac_line(pts, colour, dash='', width=1.8, cls=''):
    if len(pts) < 2:
        return ''
    return (f'<polyline fill="none" stroke="{colour}" stroke-width="{width}" '
            f'stroke-dasharray="{dash}" stroke-linejoin="round"'
            + (f' class="{cls}"' if cls else '') + ' points="'
            + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts) + '"/>')


def _ac_phase_marks(phases, p, t0, t1, y_text, char=6.7, group=True):
    """Dashed phase boundaries inside [t0, t1] and the phase names above the plot: a phase
    wide enough carries its own name, consecutive narrow ones one name for the group ("a to
    b"), a name that would overlap the one before moves to a second row."""
    out, placed, groups, run = [], [], [], []
    for ph in phases:
        a, b = max(ph['start_time_s'], t0), min(ph['end_time_s'], t1)
        if b <= a:
            continue
        if ph['start_time_s'] > t0:
            px = p.x(ph['start_time_s'])
            out.append(f'<line x1="{px:.1f}" y1="{p.t}" x2="{px:.1f}" y2="{p.t + p.h}" '
                       'class="pb"/>')
        name = AC_PHASE_SHORT.get(ph['phase'], ph['phase'])
        wide = not group or p.x(b) - p.x(a) >= char * len(name) + 8
        if wide:
            if run:
                groups.append(run)
                run = []
            groups.append([(a, b, name)])
        else:
            run.append((a, b, name))
    if run:
        groups.append(run)
    for i, g in enumerate(groups):
        name = g[0][2] if len(g) == 1 else f'{g[0][2]} to {g[-1][2]}'
        if group and len(g) > 1 and i == 0 and g[0][0] <= t0:
            name = 'start'
        elif group and len(g) > 1 and i == len(groups) - 1 and g[-1][1] >= t1:
            name = 'end'
        wd = char * len(name)
        cx = (p.x(g[0][0]) + p.x(g[-1][1])) / 2
        lo = min(max(cx - wd / 2, p.l), p.l + p.w - wd)
        row = 0
        while any(r == row and lo < b2 + 6 and lo + wd > a2 - 6 for a2, b2, r in placed):
            row += 1
        placed.append((lo, lo + wd, row))
        out.append(f'<text x="{lo:.1f}" y="{y_text + 13 * row}" class="phn">{_e(name)}</text>')
    rows = 1 + max((r for _, _, r in placed), default=0)
    return out, rows


def _ac_clip(pts, t0, t1):
    """The polyline of (t, v) points inside [t0, t1], the ends cut where they cross (the
    profile is straight between its points, so the cut is exact)."""
    out = []
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if b < t0 or a > t1:
            continue
        sa, sb = max(a, t0), min(b, t1)
        for t in (sa, sb):
            v = vb if b == a else va + (vb - va) * (t - a) / (b - a)
            if not out or out[-1] != (t, v):
                out.append((t, v))
    return out


def ac_profile(tl):
    """The rolled phases and the vertices (time, exit speed) of the speed profile: the start of
    the first phase and the end of every phase, the values of the table's rows."""
    rolled = [ph for ph in tl.get('phases') or [] if ph['rolled']]
    pts = [(rolled[0]['start_time_s'], rolled[0]['start_exit_speed_m_s'])] if rolled else []
    pts += [(ph['end_time_s'], ph['end_exit_speed_m_s']) for ph in rolled]
    return rolled, pts


def _ac_t(t):
    """A time on a chart title: whole seconds from 100 s up (the axis reads them)."""
    return f'{t:.0f}' if abs(t) >= 100 else _sc_g(t)


def _ac_key(entries):
    """The key of a chart as an HTML list under it (wraps at any width): a swatch of each
    series' line and mark beside its name."""
    items = []
    for label, c, d, shape in entries:
        mark = ''
        if shape == 'square':
            mark = f'<rect x="10.2" y="2.2" width="5.6" height="5.6" fill="{c}"/>'
        elif shape == 'circle':
            mark = f'<circle cx="13" cy="5" r="2.8" fill="{c}"/>'
        items.append(f'<li><svg class="sw" viewBox="0 0 26 10" width="26" height="10" '
                     f'aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="{c}" '
                     f'stroke-width="2" stroke-dasharray="{d}"/>{mark}</svg>{_e(label)}</li>')
    return '<ul class="ackey">' + ''.join(items) + '</ul>'


def _ac_nice_ceil(x):
    if x <= 0:
        return 1.0
    mag = 10 ** math.floor(math.log10(x))
    return next(m * mag for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if m * mag >= x)


def ac_windows(tl):
    """The start and end windows drawn magnified, or None when the coil is short enough to
    read whole: the start up to a little past the end of speeding up, the end from a little
    before the slow-down."""
    rolled, _ = ac_profile(tl)
    total = tl.get('total_time_s') or 0.0
    up = next((ph for ph in rolled if ph['phase'] == 'ramp_up'), None)
    down = next((ph for ph in rolled if ph['phase'] == 'deceleration'), None)
    if not (up and down) or total <= 0 or up['end_time_s'] > 0.15 * total or \
            total - down['start_time_s'] > 0.15 * total:
        return None
    a = _ac_nice_ceil(1.2 * up['end_time_s'])
    b = total - _ac_nice_ceil(1.2 * (total - down['start_time_s']))
    return (0.0, a), (b, total)


def _ac_speed_panel(rolled, pts, t0, t1, vmax, width, title, cls, mag=None):
    L, R = 40, 12
    probe = _AcPlot(t0, t1, 0.0, vmax, L, 0, width - L - R, 10)
    _, rows = _ac_phase_marks(rolled, probe, t0, t1, 0, group=mag is not None)
    top = 46 + 13 * (rows - 1) + 9
    ph = 92
    p = _AcPlot(t0, t1, 0.0, vmax, L, top, width - L - R, ph)
    out = [f'<text x="{L - 34}" y="15" class="ttl">{_e(title)}</text>']
    if mag:
        for a, b in mag:  # the windows drawn magnified (shaded on the whole coil)
            out.append(f'<rect x="{p.x(a):.1f}" y="{p.t}" width="{max(p.x(b) - p.x(a), 3):.1f}"'
                       f' height="{p.h}" class="mag"/>')
    out += p.frame('time from the start of threading, s', 'exit speed, m/s', ylab_y=31)
    marks, _ = _ac_phase_marks(rolled, p, t0, t1, 46, group=mag is not None)
    out += marks
    seg = _ac_clip(pts, t0, t1)
    out.append(_ac_line([(p.x(t), p.y(v)) for t, v in seg], 'var(--acc)', width=2.2))
    out += [_ac_dot(p.x(t), p.y(v), 'var(--acc)', {'t': t, 'v': v, 's': cls})
            for t, v in pts if t0 <= t <= t1]
    return _ac_svg(width, top + ph + 38, title, out)


def _ac_timeline_svg(tl):
    """The speed profile of the coil against time: the whole coil and, when the ramps and the
    tail are a small part of it, the start and the end again with their own time axes, named
    as magnified. Every vertex is a phase boundary of the table (L17)."""
    from . import coil_course as cc
    rolled, pts = ac_profile(tl)
    if len(pts) < 2:
        return ''
    vmax = max(v for _, v in pts) * 1.12 or 1.0
    total = pts[-1][0]
    win = ac_windows(tl)
    whole = _ac_speed_panel(rolled, pts, 0.0, total, vmax, 420,
                            f'The whole coil: {cc.time_words(total)}', 'whole', mag=win or ())
    if not win:
        return f'<div class="acc">{whole}</div>'
    (a0, a1), (b0, b1) = win
    start = _ac_speed_panel(rolled, pts, a0, a1, vmax, 330,
                            f'Start, magnified: the first {_ac_t(a1 - a0)} s', 'start')
    end = _ac_speed_panel(rolled, pts, b0, b1, vmax, 330,
                          f'End, magnified: the last {_ac_t(b1 - b0)} s', 'end')
    note = (f'<p class="cap">The shaded strips of the whole coil are drawn again below, '
            f'magnified, each with its own time axis: the first {_ac_t(a1 - a0)} s and the '
            f'last {_ac_t(b1 - b0)} s of a coil of {cc.time_words(total)}. Points: the phase '
            'boundaries of the table; between them the speed is a straight line (constant '
            'acceleration).</p>')
    return (f'<div class="acc">{whole}{note}<div class="acpair">{start}{end}</div></div>')


def ac_range_view(lo, hi, rng):
    """(span, drawn ends, ends stated): the plotted span of the bending and the bender range
    ends drawn inside it (an end is drawn when it lies within one data span of the points) or
    stated with their distance (A8 (i))."""
    span = (hi - lo) or max(abs(hi) * 0.05, 1.0)
    a, b = lo, hi
    drawn, stated = [], []
    for which, end in (('lower', (rng or [None, None])[0]), ('upper', (rng or [None, None])[1])):
        if end is None:
            continue
        dist = (lo - end) if which == 'lower' else (end - hi)
        if dist <= span:
            drawn.append((which, end))
            a, b = min(a, end), max(b, end)
        else:
            stated.append((which, end, dist))
    pad = 0.08 * (b - a or span)
    return (a - pad, b + pad), drawn, stated


def _crown_svg(e, names, tl=None, rng=None):
    """The bending for a flat strip of both levels against time, one line each under its
    plain name, points only where computed (a time without a value breaks the line), the
    bender range ends drawn when in sight or stated with their distance, and the crown on its
    own small panel below; phase boundaries dashed and named. Every point is a table row (L17)."""
    from . import setup_check as sc
    from . import coil_crown as ccr
    lv_all = e.get('levels') or {}
    order = [k for k in ccr.LEVELS if k in lv_all] + [k for k in lv_all if k not in ccr.LEVELS]
    levels = [(k, lv_all[k]) for k in order if lv_all[k].get('rows')]
    rec = e.get('records') or {}
    times = rec.get('times_s') or []
    t_end = (times[-1] if times else 0.0) or max(
        (r['time_s'] for _, lv in levels for r in lv['rows']), default=1.0) or 1.0
    vals = [r['bending_for_flat_n_per_chock'] / 1e3 for _, lv in levels for r in lv['rows']
            if r['bending_for_flat_n_per_chock'] is not None]
    rng_k = [None if x is None else x / 1e3 for x in (rng or [None, None])]
    W_, L, R = 470, 52, 14
    phases = [ph for ph in (tl or {}).get('phases') or [] if ph['rolled']]
    probe = _AcPlot(0.0, t_end, 0.0, 1.0, L, 0, W_ - L - R, 10)
    _, rows = _ac_phase_marks(phases, probe, 0.0, t_end, 0) if phases else ([], 0)
    top = 30 + 13 * max(rows - 1, 0) + 9 if phases else 22
    out = []
    if vals:
        (y0, y1), drawn, stated = ac_range_view(min(vals), max(vals), rng_k)
    else:
        (y0, y1), drawn, stated = (0.0, 1.0), [], []
    p = _AcPlot(0.0, t_end, y0, y1, L, top, W_ - L - R, 150)
    out += p.frame(None, 'bending for a flat strip, kN per chock', ylab_y=14)
    if phases:
        marks, _ = _ac_phase_marks(phases, p, 0.0, t_end, 30)
        out += marks
    for which, end in drawn:
        py = p.y(end)
        ty = py + (13 if which == 'upper' else -5)
        out.append(f'<line x1="{p.l}" y1="{py:.1f}" x2="{p.l + p.w}" y2="{py:.1f}" '
                   f'class="rg"/><text x="{p.l + p.w / 2:.1f}" y="{ty:.1f}" '
                   f'text-anchor="middle" class="rgt">{_e(which)} end of the bender range, '
                   f'{_e(_sc_g(end))} kN</text>')
    key = []
    for i, (lvl, lv) in enumerate(levels):
        c, d = _AC_COLOUR[i % 2], _AC_DASH[i % 2]
        shape = 'circle' if i % 2 == 0 else 'square'
        runs, run = [], []
        for r in lv['rows']:
            v = r['bending_for_flat_n_per_chock']
            if v is None:
                runs.append(run)
                run = []
                continue
            run.append((p.x(r['time_s']), p.y(v / 1e3), r))
        runs.append(run)
        for xs in runs:
            out.append(_ac_line([(x, y) for x, y, _ in xs], c, d))
            out += [_ac_dot(x, y, c, {'t': r['time_s'], 'v': r['bending_for_flat_n_per_chock'],
                                      's': lvl}, shape) for x, y, r in xs]
        key.append((f'bending for a flat strip, {names.get(lvl, lvl)}', c, d, shape))
    y = top + 150 + 22
    # the crown, on its own small panel
    cv = [v * 1e6 for v in rec.get('crowns_m') or [] if v is not None]
    c_hi = max(cv + [0.0]) * 1.1 or 1.0
    cp = _AcPlot(0.0, t_end, min(cv + [0.0]), c_hi, L, y + 14, W_ - L - R, 60)
    c_tk = [v for v in _Axis(0.0, c_hi, 0, 1).ticks()]
    c_tk = c_tk[::max(1, math.ceil(len(c_tk) / 3))]
    out += cp.frame('time from the start of threading, s', 'roll crown, µm', ylab_y=cp.t - 6,
                    yticks=c_tk)
    out += [f'<line x1="{p.x(ph["start_time_s"]):.1f}" y1="{cp.t}" '
            f'x2="{p.x(ph["start_time_s"]):.1f}" y2="{cp.t + cp.h}" class="pb"/>'
            for ph in phases if ph['start_time_s'] > 0]
    out.append(_ac_line([(cp.x(t), cp.y(v * 1e6)) for t, v in zip(times, rec.get('crowns_m')
                                                                   or []) if v is not None],
                        'var(--free)', width=1.6, cls='crl'))
    first = levels[0][1]['rows'] if levels else []
    out += [_ac_dot(cp.x(r['time_s']), cp.y(r['crown_m'] * 1e6), 'var(--free)',
                    {'t': r['time_s'], 'v': r['crown_m'], 's': 'crown'})
            for r in first if r.get('crown_m') is not None]
    y = cp.t + cp.h + 34
    key.append(('roll crown (line: every recorded time; points: the times of the table)',
                'var(--free)', '', 'circle'))
    if drawn:
        key.append(('the bender range you entered, where it is within the plotted span',
                    'var(--end)', '8 3', None))
    cap = [f'{_cap(which)} end of the bender range, {_sc_g(end)} kN per chock: '
           f'{_sc_g(dist)} kN {"below the lowest" if which == "lower" else "above the highest"}'
           ' point, off the chart.' for which, end, dist in stated]
    if not rng:
        cap.append('No bender range entered: none drawn.')
    cap.append('Dashed vertical lines: phase boundaries. The start (threading, tension coming '
               'on, speeding up) and the end (slowing down, tail) are narrow at this scale; the '
               'table below gives each time.')
    return (_ac_svg(W_, y, 'bending for a flat strip and roll crown against time', out)
            + _ac_key(key) + f'<p class="cap">{_e(" ".join(cap))}</p>')


def _ac_tail_svg(tl, end):
    """The gauge change at a held screw position against the entry tension, per gauge
    response: the re-solved points joined, the linear estimate as a dotted line, the
    tolerance as a horizontal line when it is compared. Every point is a table row (L17)."""
    from . import coil_tail as ct
    from . import setup_check as sc
    names = tl.get('estimate_names') or {}
    xs = [x for x in (tl.get('states') or {}).get(end) or [] if x['status'] == 'COMPUTED']
    lin = (tl.get('linear') or {}).get('rows') or [] if end == 'friction_held' else []
    tol = tl.get('tolerance') or {}
    lim = tol.get('limit_fraction') if tol.get('status') in ct.COMPARE_STATUSES[:5] else None
    vals = [100 * x['held_screw'][r]['change_fraction'] for x in xs for r in ct.ESTIMATES
            if x['held_screw'].get(r, {}).get('status') == 'COMPUTED']
    vals += [100 * r['change_fraction'][k] for r in lin for k in ct.ESTIMATES
             if r['change_fraction'].get(k) is not None]
    if not vals:
        return ''
    hi = max(vals + [0.0] + ([100 * lim] if lim else []))
    lo = min(vals + [0.0])
    W_, L, R = 440, 46, 14
    p = _AcPlot(0.0, 100.0, lo, hi * 1.12 or 1.0, L, 26, W_ - L - R, 150)
    out = p.frame('entry tension, % of its run value', 'exit gauge change, % (thicker above 0)',
                  xticks=[0, 25, 50, 75, 100], ylab_y=14)
    if lim:
        py = p.y(100 * lim)
        out.append(f'<line x1="{p.l}" y1="{py:.1f}" x2="{p.l + p.w}" y2="{py:.1f}" class="tol"/>'
                   f'<text x="{p.l + p.w - 4}" y="{py - 4:.1f}" text-anchor="end" class="tolt">'
                   f'thickness tolerance, +{_e(sc.q(lim, "fraction"))}</text>')
    key = []
    for i, r in enumerate(ct.ESTIMATES):
        c, shape = _AC_COLOUR[i], ('circle', 'square')[i]
        pts = sorted((x['entry_tension_fraction'], x['held_screw'][r]['change_fraction'])
                     for x in xs if x['held_screw'].get(r, {}).get('status') == 'COMPUTED')
        out.append(_ac_line([(p.x(100 * f), p.y(100 * v)) for f, v in pts], c))
        out += [_ac_dot(p.x(100 * f), p.y(100 * v), c, {'f': f, 'v': v, 's': r}, shape)
                for f, v in pts]
        lp = sorted((x['entry_tension_fraction'], x['change_fraction'][r]) for x in lin
                    if x['change_fraction'].get(r) is not None)
        out.append(_ac_line([(p.x(100 * f), p.y(100 * v)) for f, v in lp], c, '2 3', 1.3,
                            cls=f'lin-{r}'))
        key.append((f're-solved, {names.get(r, r)}', c, '', shape))
    if lin:
        key.append(('dotted: the gauge budget\'s linear estimate, in the colour of its '
                    'response', 'var(--mute)', '2 3', None))
    if lim:
        key.append(('the product\'s thickness tolerance', 'var(--out)', '8 3', None))
    return (_ac_svg(W_, p.t + p.h + 36, 'tail: exit gauge change against the entry tension',
                    out) + _ac_key(key)
            + '<p class="cap">Each point is the roll gap re-solved at that entry tension, as if '
              'steady, the screw at its run position; the tail runs from the right (the run '
              'tension) to the left (no tension).</p>')


# ------------------------------------------------------------------------------ the parts
def _ac_details(key, body, is_open=False):
    return (f'<details class="acd"{" open" if is_open else ""}><summary>{_e(AC_DETAILS[key])}'
            f'</summary>{body}</details>')


def _ac_timeline_body(tl, statement=''):
    from . import coil_course as cc
    rows = []
    for ph in tl.get('phases') or []:
        if ph['rolled']:
            speed = (cc.speed_words(ph['start_exit_speed_m_s'])
                     if ph['start_exit_speed_m_s'] == ph['end_exit_speed_m_s'] else
                     f'{cc.speed_words(ph["start_exit_speed_m_s"])} to '
                     f'{cc.speed_words(ph["end_exit_speed_m_s"])}')
            dur = cc.time_words(ph['duration_s'])
            start = cc.time_words(ph['start_time_s'])
        else:
            speed, dur, start = 'not rolled', 'stays on the spool', ''
        rows.append([_e(_cap(ph['words'])), _e(start), _e(dur),
                     _e(cc.length_words(ph['exit_length_m'])),
                     _e(f'{_sc_g(100 * ph["exit_length_share"])} %'), _e(speed)])
    return ((f'<p>{_e(statement)}</p>' if statement else '') + _ac_timeline_svg(tl)
            + _table(['Phase', 'Starts at', 'Duration', 'Exit strip', 'Share of the coil',
                      'Exit speed'], rows, cls='ac',
                     widths=['23%', '14%', '15%', '11%', '11%', '26%'])
            + _ul([_e(t) for t in tl.get('sentences') or []]))


def _along_coil_pass(p, is_last, ac=None):
    """The details of one pass: each part present in its own collapsed details (the
    timeline open on the last pass); a part that is not computed is its line in the summary."""
    out = []
    tl = p.get('timeline') or {}
    from . import coil_course as cc
    if tl.get('status') in cc.TIMELINE_STATUSES:
        out.append(_ac_details('timeline', _ac_timeline_body(tl, (ac or {}).get('statement')),
                               is_open=is_last))
    film = (ac or {}).get('bearing_film_sentence')
    for key, fn in (('speed_states', lambda x: _speed_states_block(x, film)),
                    ('reels', _reels_block),
                    ('crown', lambda x: _crown_block(x, tl)), ('tail', _tail_block)):
        part = p.get(key)
        if isinstance(part, dict) and part.get('status') == 'COMPUTED':
            out.append(_ac_details(key, fn(part)))
    return ''.join(out)


def _ac_inputs(ac):
    items = []
    for x in ac.get('inputs_used') or []:
        v = x.get('value')
        unit = {'wraps': 'laps'}.get(x.get('unit'), x.get('unit') or '')
        val = (f'{_sc_g(v)} {unit}'.strip() if isinstance(v, (int, float))
               and not isinstance(v, bool) else str(v))
        items.append(_e(f'{_cap(x.get("name") or "")}: {val} ({x.get("source") or ""})'))
    return items


def _along_coil_block(ac):
    """SPEC25 package 8: the part "Along the coil" of the set-up check (nothing when the block
    is absent or not supplied, so a result without it renders as before)."""
    if not isinstance(ac, dict) or ac.get('not_supplied'):
        return ''
    from . import benchmarks
    head = '<div class="acp"><h3>Along the coil</h3>'
    if _bad(ac):
        return head + _state_p(_bad(ac)) + '</div>'
    passes = list((ac.get('passes') or {}).values())
    out = [head, '<div class="top">',
           f'<p class="stmt">{_e(AC_STATEMENT)}</p>',
           f'<p>{_e(ac.get("ramp_sentence") or "")}</p>']
    out += [_ac_summary(p) for p in passes]
    if any(isinstance(p.get('speed_states'), dict) and
           p['speed_states'].get('status') == 'COMPUTED' for p in passes):
        out.append(f'<p class="ends">{_e(AC_ENDS_NOTE)} {_e(benchmarks.steel_law_sentence())}'
                   '</p>')
    out.append(_sc_legend_short({k for p in passes for _, k, _ in ac_takeaways(p)}))
    out.append('</div>')
    for i, p in enumerate(passes):
        if len(passes) > 1:
            out.append(f'<h4>{_e(p.get("pass_name") or p.get("label") or "")}</h4>')
        out.append(_along_coil_pass(p, i == len(passes) - 1, ac))
    how = (_ul(_ac_inputs(ac)) and '<p class="sub">The inputs used:</p>' + _ul(_ac_inputs(ac)))
    how += _ul([_e(t) for t in ac.get('limitations') or []])
    how += ''.join(f'<p class="prov">{_e(t)}</p>' for t in ac.get('basis') or [])
    if ac.get('provenance'):
        how += f'<p class="prov">Provenance: {_e(ac["provenance"])}.</p>'
    out.append('<details class="acd"><summary>How the timeline was formed: inputs, limits and '
               f'basis</summary>{how}</details>')
    out.append('<div class="oos"><p class="lab2">Not covered along the coil:</p>'
               + _ul([_e(t) for t in ac.get('out_of_scope') or []]) + '</div>')
    out.append('</div>')
    return ''.join(out)


def _sc_legend_short(kinds):
    marks = ' '.join(_sc_chip(k, w, 'lg') for k, w in AC_KIND_LEGEND.items() if k in kinds)
    return f'<p class="legend">{marks}</p>'


def _part_how(part):
    """The part's limitations in words and its basis lines (provenance)."""
    lim = _ul([_e(t) for t in part.get('limitations') or []])
    basis = ''.join(f'<p class="prov">{_e(t)}</p>' for t in part.get('basis') or [])
    if not (lim or basis):
        return ''
    return (f'<details class="more"><summary>how this part is computed</summary>{lim}{basis}'
            '</details>')


def _ac_reading(words):
    return f'<p class="lab2 rd">{_e(_cap(words))}</p>'


def _speed_states_block(st, film_sentence=None):
    """SPEC25 package 3, laid out by package 8: the roll gap at each speed as if steady, the two
    readings in two tables (a row never holds a number of the other reading, A6 (b)), the entry
    tension that would hold both gauge and screw in its own small table, the sentences."""
    if not isinstance(st, dict):
        return ''
    if st.get('status') != 'COMPUTED':
        return _state_p(st.get('sentence') or st.get('error') or '')
    from . import coil_course as cc
    from . import coil_states as cs
    from . import setup_check as sc
    names = st.get('estimate_names') or {}
    h_run = st['run_state']['exit_thickness_m']
    screw = st.get('held_screw_words') or cs.HELD_SCREW_WORDS['position']
    film = any(x.get('held_screw_with_bearing_film') for xs in (st.get('states') or {}).values()
               for x in xs)
    g_rows, s_rows, t_rows = [], [], []
    t_run = st['run_state'].get('entry_tension_pa')
    for end in st.get('ends') or []:
        xs = (st.get('states') or {}).get(end) or []
        w = st['end_words'][end]
        if end == 'friction_held' and cs.held_end_sentence(st) is not None:
            x = xs[-1]
            sp = (f'every speed, {cc.speed_words(xs[0]["exit_speed_m_s"])} to '
                  f'{cc.speed_words(x["exit_speed_m_s"])}')
            g_rows.append([_e(sp), _e(w), _e(_sc_g(x['friction_coefficient'])),
                           _e(sc.q(x['held_gauge']['force_n'], 'N')), _e('no screw move')]
                          + ([_e('no screw move')] if film else []))
            run = _e(f'the run gauge (roll force {sc.q(x["held_gauge"]["force_n"], "N")})')
            s_rows.append([_e(sp), _e(w), run, run] + (['', ''] if film else []))
            t_rows.append([_e(sp), _e(w), _e(_ac_tension_words(x, t_run))])
            continue
        for grp in _ac_runs(xs):
            if len(grp) > 1 or not _ac_ok(grp[0]):
                k = _ac_why(grp[0])
                sp = _ac_speeds([x['exit_speed_m_s'] for x in grp])
                why = _e(f'not computed: {AC_STATE_WORDS.get(k, "not computed")}')
                fr = [_sc_g(x['friction_coefficient']) for x in grp
                      if x.get('friction_coefficient') is not None]
                fr = fr[0] if len(fr) == 1 else (f'{fr[0]} to {fr[-1]}' if fr else '')
                g_rows.append([_e(sp), _e(w), _e(fr), why, ''] + ([''] if film else []))
                s_rows.append([_e(sp), _e(w), why, ''] + (['', ''] if film else []))
                continue
            x = grp[0]
            sp = cc.speed_words(x['exit_speed_m_s'])
            hg = x['held_gauge']
            g_rows.append([_e(sp), _e(w), _e(_sc_g(x['friction_coefficient'])),
                           _e(sc.q(hg['force_n'], 'N')),
                           _e(cs.move_words(hg['screw_move_m']['gap_open'], h_run))]
                          + ([_e(cs.move_words(hg.get('screw_move_with_bearing_film_m'), h_run)
                                 if hg.get('screw_move_with_bearing_film_m') is not None
                                 else 'not computed')] if film else []))
            row = [_e(sp), _e(w)] + [_e(cs.screw_cell(x['held_screw'].get(e) or {}))
                                     for e in cs.ESTIMATES]
            if film:
                f = x.get('held_screw_with_bearing_film') or {}
                row += [_e(cs.screw_cell(f.get(e) or {})) for e in cs.ESTIMATES]
            s_rows.append(row)
            t_rows.append([_e(sp), _e(w), _e(_ac_tension_words(x, t_run))])
    est = [names.get(e, cs.ESTIMATE_WORDS[e]) for e in cs.ESTIMATES]
    g_head = ['Exit speed', 'Friction end', 'Friction', 'Roll force', 'Screw move'] + (
        ['Screw move with the bearing oil film'] if film else [])
    s_head = ['Exit speed', 'Friction end'] + [f'Exit gauge {e} (roll force there)'
                                               for e in est] + (
        [f'With the bearing oil film, {e}' for e in est] if film else [])
    sents = [_e(t) for t in st.get('sentences') or []]
    return (f'<p>{sents[0] if sents else ""} Two readings, each in its own table: '
            f'{_e(cs.HELD_GAUGE_WORDS)}, and {_e(screw)}.</p>'
            + _ac_reading(cs.HELD_GAUGE_WORDS) + _table(g_head, g_rows, cls='ac')
            + _ac_reading(screw) + _table(s_head, s_rows, cls='ac')
            + '<p class="lab2 rd">The entry tension that would hold both the gauge and the screw '
              'at their run values</p>'
            + _table(['Exit speed', 'Friction end', 'Entry tension'], t_rows, cls='ac')
            + _ul(sents[1:])
            + (f'<p>{_e(film_sentence)}</p>' if film_sentence else '')
            + _part_how(st))


def _ac_tension_words(x, t_run=None):
    """The entry tension that would hold both the gauge and the screw at their run values: the
    speed states' own sentence for its status (formed here for a result without it)."""
    from . import coil_states as cs
    t = x.get('entry_tension_to_hold_gauge_and_screw') or {}
    return t.get('sentence') or cs.tension_sentence(t, t_run)


_REEL_CHECK_SHORT = {'max_motor_torque_n_m': 'maximum torque',
                     'min_motor_torque_n_m': 'lowest steady torque',
                     'max_motor_power_w': 'maximum power', 'max_motor_speed_rad_s': 'maximum speed'}


def _reel_limits_cell(checks):
    from . import mill_limits as ml
    from . import setup_check as sc
    if all(c['status'] == ml.NOT_ENTERED for c in checks):
        return 'not checked: no limit entered'
    out = []
    for c in checks:
        w = _REEL_CHECK_SHORT[c['check']]
        if c['status'] == ml.WITHIN:
            out.append(f'{w}: within, {_ac_left(c)}')
        elif c['status'] in (ml.OUTSIDE, ml.BELOW):
            out.append(f'{w}: outside by {sc.q(abs(c["margin"]), c["unit"])}')
        elif c['status'] == ml.REGENERATIVE:
            out.append(f'{w}: not checked (the reel would have to change from braking to '
                       'driving or back)')
        else:
            out.append(f'{w}: not checked, not entered')
    return '; '.join(out)


def _reel_error_cell(pt, est):
    from . import setup_check as sc
    te = (pt.get('tension_error') or {}).get(est)
    if te is None:
        return 'no ramp'
    if te['status'] == 'NOT_SHOWN_COMPENSATION_OFF':
        return 'not shown: no compensation on this drive'
    if te['status'] == 'NO_ACCELERATION':
        return 'no acceleration'
    if te['status'] == 'ONE_LISTING_STATED_BAND':
        t = (f'±{sc.q(te["tension_error_magnitude_n"], "N")} (±3 % of the set tension, one '
             'listing\'s band, not this mill)')
    else:
        x = te['tension_error_n']
        t = (f'{"-" if x < 0 else "+"}{sc.q(abs(x), "N")} '
             f'({sc.q(abs(te["share_of_set_tension"]), "fraction")} of the set tension)')
    g = ((pt.get('gauge_error_left') or {}).get(est) or {})
    parts = []
    for r in ('gap_open', 'rolls_touch'):
        v = g.get(r)
        if v is None:
            continue
        parts.append(reel_gauge_words(v['signed_fraction'], v['magnitude_fraction']))
    if parts:
        t += '; gauge ' + ' / '.join(parts)
    return t


def reel_gauge_words(signed, magnitude):
    """The gauge error one reel's tension error leaves, with its direction: the engine's signed
    fraction is the gauge elasticity to that tension times the signed tension error, so above
    zero the strip comes out thicker and below zero thinner (the tail's sign: less entry tension,
    a thicker strip); a band without a sign reads "up to ... either way"."""
    from . import setup_check as sc
    if signed is None:
        return f'up to {sc.q(magnitude, "fraction")} either way'
    if magnitude == 0:
        return 'no change'
    return f'{sc.q(magnitude, "fraction")} {"thicker" if signed > 0 else "thinner"}'


def _reel_error_html(pt, est):
    """The tension-error cell with the gauge error it leaves on its own line."""
    t = _reel_error_cell(pt, est)
    a, sep, b = t.partition('; gauge ')
    return _e(a) + (f'<br><span class="mute">gauge {_e(b)}</span>' if sep else '')


def _reels_block(rb):
    """SPEC25 package 5, laid out by package 8: per reel one small table (phase and point, coil
    radius, motor torque at the motor shaft, its parts at the reel shaft, against the drive's
    limits when any is entered, the two tension-error estimates with the gauge error each
    leaves, the lowest tension held, computed by the tool), its sentences; a reel that is not
    computed its "needs" line and the reel-shaft values only; then the gauge error both reels
    leave against the tolerance and the main drive. Nothing without the key."""
    if not isinstance(rb, dict):
        return ''
    if rb.get('status') != 'COMPUTED':
        return _state_p(rb.get('sentence') or rb.get('error') or '')
    from . import mill_limits as ml
    from . import reel_budget as rbm
    from . import setup_check as sc
    out = [f'<p>{_e(rb["sentences"][0])}</p>']
    for name in ('unwind', 'rewind'):
        r = rb['reels'][name]
        out.append(f'<h5>{_e(name[:1].upper() + name[1:])} reel ({_e(r["strip"])})</h5>')
        if r['status'] != 'COMPUTED':
            out.append(_state_p(r.get('sentence') or ''))
            part = r.get('points_without_drive') or []
            if part:
                out.append(_table(
                    ['Phase', 'Coil radius', 'Reel speed at the reel shaft',
                     'Tension torque at the reel shaft',
                     'The coil\'s own inertia torque at the reel shaft (no motor in it)'],
                    [[_e(f'{rbm.PHASE_WORDS[p["phase"]]}, {p["point"]}'),
                      _e(sc.q(p['coil_radius_m'], 'm')),
                      _e(f'{sc._g(p["speed_reel_shaft_rad_s"])} rad/s'),
                      _e(sc.q(p['tension_torque_reel_shaft_n_m'], 'N m')),
                      _e(rbm._signed(p['coil_inertia_torque_reel_shaft_n_m'], 'N m'))]
                     for p in part], cls='ac'))
                out.append(_ul([_e(t) for t in r['sentences'][1:]]))
            continue
        limits = any(c['status'] != ml.NOT_ENTERED for pt in r['points'] for c in pt['checks'])
        has_loss = any(pt['loss_torque_reel_shaft_n_m'] is not None for pt in r['points'])
        rows = []
        for pt in r['points']:
            t, i, loss = rbm.parts(pt, r['side'])
            rows.append([
                _e(f'{AC_PHASE_SHORT.get(pt["phase"], pt["phase"])}, {pt["point"]}'),
                _e(sc.q(pt['coil_radius_m'], 'm')),
                _e(sc.q(pt['torque_motor_shaft_n_m'], 'N m')),
                _e(f'{sc.q(t, "N m")} / {rbm._signed(i, "N m")}'
                   + (f' / {rbm._signed(loss, "N m")}' if loss is not None else ''))]
                + ([_e(_reel_limits_cell(pt['checks']))] if limits else [])
                + [_reel_error_html(pt, 'without_compensation'),
                   _reel_error_html(pt, 'with_compensation'),
                   _e(sc.q(pt['lowest_holdable_tension_n'], 'N')
                      if pt.get('lowest_holdable_tension_n') is not None else 'no ramp')])
        miss = ((['not checked against the drive\'s limits (none entered)'] if not limits
                 else []) + (['the drive\'s loss torque not included'] if not has_loss else []))
        if miss:
            out.append(f'<p class="needs">{_e(_cap(" and ".join(miss)))}: the lines under the '
                       'table name what to enter.</p>')
        out.append(_table(['Phase', 'Coil radius', 'Motor torque at the motor shaft',
                           'At the reel shaft: tension / inertia'
                           + (' / loss' if has_loss else '')]
                          + (['Against the drive\'s limits'] if limits else [])
                          + ['Tension error without inertia compensation (computed by the '
                             'tool); the gauge it leaves, gap open / rolls touching',
                             'With compensation: tension error; gauge error it leaves',
                             'Lowest tension held without compensation (computed by the tool)'],
                          rows, cls='ac rt',
                          widths=None if limits else ['11%', '7%', '9%', '12%', '23%', '22%',
                                                      '16%']))
        out.append(_ul([_e(t) for t in r['sentences']]))
    ge = rb.get('gauge_error') or {}
    if ge.get('status') == 'COMPUTED':
        rows = []
        names = {'gap_open': 'gap open', 'rolls_touch': 'rolls touching'}
        for ph in ge['phases']:
            cells = []
            for est in rbm.TENSION_ESTIMATES:
                v = ph['values'].get(est)
                cells.append('not shown' if v is None else ' / '.join(
                    f'{sc.q(v[r]["magnitude_sum_fraction"], "fraction")} {names[r]}'
                    for r in rbm.STATUS_RESPONSES if r in v))
            kind = {'WITHIN_LIMIT': 'within', 'WITHIN_FOR_EVERY_ESTIMATE': 'within',
                    'OUTSIDE_LIMIT': 'outside', 'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside',
                    'DEPENDS_ON_THE_ESTIMATE': 'depends'}.get(ph.get('status'), 'not_assessed')
            rows.append([_e(rbm.PHASE_WORDS[ph['phase']]), _e(cells[0]), _e(cells[1]),
                         _sc_chip(kind, SC_KINDS[kind]) + _e(ph['status_words'])])
        out.append('<h5>Both reels: the gauge error the tension errors leave</h5>')
        out.append(_table(['Ramp', 'Gauge error left by both reels, the two reels\' parts '
                           'added at their worst (a sum of magnitudes), without compensation',
                           'The same sum with compensation',
                           'Against the product\'s thickness tolerance'],
                          rows, cls='ac'))
    out.append(_ul([_e(t) for t in ge.get('sentences') or []]))
    md = (rb.get('main_drive') or {}).get('sentences') or []
    if md:
        out.append('<h5>The main drive at each speed</h5>' + _ul([_e(t) for t in md]))
    out.append(_part_how(rb))
    return ''.join(out)


_CROWN_ROOM = {'WITHIN_RANGE': None, 'OUTSIDE_AMOUNT_NOT_KNOWN': 'outside, amount not known',
               'NO_RANGE_ENTERED': 'no bender range entered',
               'NOT_ASSESSABLE': 'not assessed'}


def _crown_cells(r):
    from . import coil_course as cc
    from . import coil_crown as ccr
    from . import setup_check as sc
    kiss = ('not known' if r['kiss_on'] is None else
            f'yes, {sc.q(r["kiss_force_n"], "N")}' if r['kiss_on'] else 'no')
    if r['bending_status'] == 'WITHIN_RANGE':
        room = (f'{sc.q(r["margin_to_range_n_per_chock"], "N")} per chock to the '
                f'{r["nearer_end"]} end')
    else:
        room = _CROWN_ROOM[r['bending_status']]
    point = {'start': 'start of', 'end': 'end of', 'inside': 'during'}[r['point']]
    return [_e(cc.time_words(r['time_s'])),
            _e(f'{point} {cc.PHASE_WORDS[r["phase"]]}'),
            _e(cc.speed_words(r['exit_speed_m_s'])), _e(ccr.um(r['crown_m'])), _e(kiss),
            _e(ccr._bending_words(r)), _e(room)]


def _crown_block(cr, tl=None):
    """SPEC25 package 6, laid out by package 8: per friction end formed one chart (the bending
    for a flat strip of both levels against time with the bender range ends, the crown on its
    own small panel, phase boundaries named) and per level one small table; an end not formed
    is named with its reason, not drawn; the sentences. Nothing without the key."""
    if not isinstance(cr, dict):
        return ''
    if cr.get('status') != 'COMPUTED':
        return _state_p(cr.get('sentence') or cr.get('error') or '')
    names = cr.get('estimate_names') or {}
    out = [f'<p>{_e(" ".join(cr["sentences"][:3]))}</p>']
    for end, e in (cr.get('by_end') or {}).items():
        words = (cr.get('end_words') or {}).get(end, end)
        out.append(f'<h5>{_e(words[:1].upper() + words[1:])}</h5>')
        if e.get('status') != 'COMPUTED':
            out.append(_state_p(f'Not formed, not drawn: {e.get("reason") or ""}.'))
            continue
        out.append(f'<div class="acc">{_crown_svg(e, names, tl, cr.get("range_n_per_chock"))}'
                   '</div>')
        from . import coil_crown as ccr
        for lvl in [k for k in ccr.LEVELS if k in e['levels']] + [
                k for k in e['levels'] if k not in ccr.LEVELS]:
            lv = e['levels'][lvl]
            nm = names.get(lvl, lvl)
            if lv.get('status') != 'COMPUTED':
                out.append(_state_p(f'{nm[:1].upper()}{nm[1:]}: not assessed along the coil: '
                                    f'{lv.get("reason") or ""}.'))
                continue
            out.append(f'<p class="lab2">{_e(nm[:1].upper() + nm[1:])}</p>')
            out.append(_table(['Time', 'Phase', 'Exit speed', 'Roll crown',
                               'Work rolls touch outside the strip', 'Bending for a flat strip',
                               'Room to the bender range'],
                              [_crown_cells(r) for r in lv['rows']], cls='ac'))
    out.append(_ul([_e(t) for t in cr['sentences'][3:]]))
    out.append(_part_how(cr))
    return ''.join(out)


def _tail_screw_cell(g):
    from . import coil_tail as ct
    from . import setup_check as sc
    if g.get('status') == 'COMPUTED':
        return f'{ct.change_words(g["change_fraction"])}, roll force {sc.q(g["force_n"], "N")}'
    if g.get('status') == 'NOT_APPLICABLE_ROLLS_APART':
        return 'the work rolls do not touch outside the strip'
    return 'not computed'


def _tail_block(tl):
    """SPEC25 package 7, laid out by package 8: per formed friction end one chart (the gauge
    change at a held screw position against the entry tension, per gauge response, with the
    linear estimate and the tolerance), the two readings in two tables, the trough threshold
    of the entry span in its own, the sentences. Nothing without the key."""
    if not isinstance(tl, dict):
        return ''
    if tl.get('status') != 'COMPUTED':
        return _state_p(tl.get('sentence') or tl.get('error') or '')
    from . import coil_states as cs
    from . import coil_tail as ct
    from . import setup_check as sc
    names = tl.get('estimate_names') or {}
    h_run = (tl.get('run_state') or {}).get('exit_thickness_m') or 1.0
    lin = {r['entry_tension_fraction']: r for r in (tl.get('linear') or {}).get('rows') or []}
    tr = {r['entry_tension_fraction']: r
          for r in (tl.get('trough_threshold') or {}).get('rows') or []}
    screw = tl.get('held_screw_words') or ''
    g_rows, s_rows = [], []
    charts = []
    for end in tl['ends']:
        xs = [y for y in tl['states'][end]]
        w = tl['end_words'][end]
        if xs and all(x['status'] != 'COMPUTED' for x in xs):
            why = ('refused by the roll-gap model' if all(x['status'] == 'BITE_REFUSED'
                                                           for x in xs)
                   else 'no state from the law')
            cell = _e(f'not computed: {why} at every tension')
            g_rows.append([_e('every tension'), _e(w), cell, ''])
            s_rows.append([_e('every tension'), _e(w), cell, '', ''])
            charts.append(f'<p class="state">{_e(_cap(w))}: not drawn, {_e(why)} at every '
                          'tension of the tail.</p>')
            continue
        svg = _ac_tail_svg(tl, end)
        if svg:
            charts.append(f'<p class="lab2">{_e(_cap(w))}</p><div class="acc">{svg}</div>')
        for f in tl['fractions']:
            x = next(y for y in xs if y['entry_tension_fraction'] == f)
            share = _e(ct.share_words(f))
            if x['status'] != 'COMPUTED':
                cell = _e('not computed: refused by the roll-gap model'
                          if x['status'] == 'BITE_REFUSED' else
                          'not computed: no friction from the law here')
                g_rows.append([share, _e(w), cell, ''])
                s_rows.append([share, _e(w), cell, '', ''])
                continue
            hg = x['held_gauge']
            g_rows.append([share, _e(w),
                           _e(f'{sc.q(hg["force_n"], "N")} (the run value)'
                              if hg['force_change_fraction'] == 0 else
                              f'{sc.q(hg["force_n"], "N")} '
                              f'({"+" if hg["force_change_fraction"] > 0 else "-"}'
                              f'{sc.q(abs(hg["force_change_fraction"]), "fraction")})'),
                           _e(cs.move_words(hg.get('screw_move_m'), h_run))])
            lr = lin.get(f) if end == 'friction_held' else None
            s_rows.append([share, _e(w)]
                          + [_e(_tail_screw_cell(x['held_screw'].get(e) or {}))
                             for e in ct.ESTIMATES]
                          + [_e('' if lr is None else ' / '.join(
                              ct.change_words(lr['change_fraction'][e]) for e in ct.ESTIMATES
                              if lr['change_fraction'][e] is not None))])
    t_rows = [[_e(ct.share_words(f)),
               _e('not assessed' if tr.get(f) is None else
                  'no threshold (no tension)' if tr[f]['status'] ==
                  'TROUGH_MARGIN_GONE_NO_TENSION' else
                  sc.q(tr[f]['share_of_run_value'], 'fraction'))] for f in tl['fractions']]
    sents = [_e(t) for t in tl.get('sentences') or []]
    est = [names.get(e, cs.ESTIMATE_WORDS[e]) for e in ct.ESTIMATES]
    return (f'<p>{sents[0] if sents else ""}</p>' + ''.join(charts)
            + _ac_reading(tl.get('held_gauge_words') or cs.HELD_GAUGE_WORDS)
            + _table(['Entry tension', 'Friction end', 'Roll force (change from the run)',
                      'Screw move'], g_rows, cls='ac')
            + _ac_reading(screw)
            + _table(['Entry tension', 'Friction end']
                     + [f'Exit gauge {e} (roll force there)' for e in est]
                     + ['The gauge budget\'s linear estimate, gap open / rolls touching '
                        '(friction held)'], s_rows, cls='ac')
            + '<p class="lab2 rd">The trough threshold of the entry span, as a share of its '
              'run value (the same for every end)</p>'
            + _table(['Entry tension', 'Trough threshold'], t_rows, cls='ac')
            + _ul(sents[1:]) + _part_how(tl))


def _sc_g(x):
    from . import setup_check
    return setup_check._g(x)


# SPEC24 package 9: the style of the set-up part, added only when the part is on the page (the
# HTML of a result without it is unchanged). Colours are tokens with a dark theme; the dark
# theme covers the whole page when the part is on it (charts of the other sections keep a light
# card). Text contrast at least 4.5:1 in both themes; every status has a word and a mark.
CSS4 = (
    ':root{--bg:#fff;--fg:#172033;--mute:#4b5563;--line:#ccd3df;--head:#f4f6fa;--acc:#17428c;'
    '--ok:#166534;--ok-bg:#dcfce7;--cl:#854d0e;--cl-bg:#fef3c7;--out:#991b1b;--out-bg:#fee2e2;'
    '--dep:#9a3412;--dep-bg:#ffedd5;--na:#374151;--na-bg:#eceff3;--more:#1d4ed8;--less:#c2410c;'
    '--free:#0e7490;--end:#b45309;--gap:#6b7280;--track:#d5dbe5;--now:#111827;--box:#f1f6fc;'
    '--ends:#fff7ed;--ends-line:#d97706}'
    '.sc .top{border-left:5px solid #0b62a4;background:var(--box);padding:.5rem 1rem;'
    'margin:.6rem 0;border-radius:0 6px 6px 0}.sc .top p{margin:.35rem 0}'
    '.sc .sum{list-style:none;padding:0;margin:.3rem 0}.sc .sum li{margin:.3rem 0;'
    'padding-left:0}.sc .lab2{font-weight:600}.sc .stmt{font-weight:600}'
    '.sc .st,.sc .cnt,.sc .lg,.sc .ws{display:inline-flex;align-items:center;gap:.3em;'
    'font-size:.8rem;line-height:1.25;padding:.08rem .4rem;border-radius:4px;'
    'border:1px solid currentColor;margin:0 .35rem .15rem 0;white-space:normal}'
    '.sc .mk{flex:none;fill:currentColor;stroke:none}.sc .mk .k,.sc .mk .k2,.sc .mk .k3'
    '{fill:none;stroke-width:1.6;stroke-linecap:round}.sc .mk .k{stroke:var(--bg)}'
    '.sc .mk .k2,.sc .mk .k3{stroke:currentColor}.sc .mk .o{fill:none;stroke:currentColor;'
    'stroke-width:1.5}.sc .mk .d{stroke-dasharray:2 1.6}.sc .mk .dd{stroke-dasharray:1.5 1.5}'
    '.sc .k-within{color:var(--ok);background:var(--ok-bg)}'
    '.sc .k-close{color:var(--cl);background:var(--cl-bg)}'
    '.sc .k-outside{color:var(--out);background:var(--out-bg)}'
    '.sc .k-depends{color:var(--dep);background:var(--dep-bg)}'
    '.sc .k-not_assessed,.sc .k-no_comparison{color:var(--na);background:var(--na-bg)}'
    '.sc .k-no_comparison{border-style:dashed}'
    '.sc .ws{color:var(--na);background:var(--na-bg)}.sc .w-free{color:var(--free)}'
    '.sc .w-end,.sc .w-bracket{color:var(--cl);background:var(--cl-bg)}'
    '.sc .w-gap{border-style:dashed}.sc .w-none{border-style:dotted}'
    '.sc .w-out{color:var(--out);background:var(--out-bg)}'
    '.sc .og{font-size:.75rem;padding:0 .35rem;border-radius:4px;border:1px solid var(--line);'
    'color:var(--mute);white-space:nowrap;cursor:help}'
    '.sc .og-computed,.sc .og-tool_threshold{border-style:dashed}'
    '.sc .tag{font-size:.75rem;padding:0 .35rem;border-radius:4px;background:var(--head);'
    'color:var(--mute);border:1px solid var(--line);white-space:nowrap}'
    '.sc .t-doubt{color:var(--out)}.sc .mute{color:var(--mute)}'
    '.sc .cond{display:block;font-size:.8rem;color:var(--mute);margin-top:.15rem}'
    '.sc .legend{font-size:.8rem;color:var(--mute);margin:.4rem 0}'
    '.sc table.sct{table-layout:fixed;min-width:44rem}.sc .sct col.c1{width:30%}'
    '.sc .sct col.c2{width:15%}.sc .sct col.c3{width:17%}.sc .sct col.c4{width:15%}'
    '.sc .sct col.c5{width:23%}.sc .sct td{overflow-wrap:anywhere}'
    '.sc tr.grp th{background:var(--head);font-size:.78rem;text-transform:uppercase;'
    'letter-spacing:.04em;color:var(--mute)}.sc .nm{font-weight:600}'
    '.sc tr.rm td{border-bottom:0}.sc tr.det td{border-top:0;padding:0 .4rem .25rem}'
    '.sc details.more{margin:0}.sc details.more>summary{font-size:.76rem}'
    '.sc details.more[open]{background:var(--head);padding:.3rem .5rem;border-radius:4px}'
    '.sc details.more p,.sc details.more li{font-size:.84rem}.sc .sub{margin:.3rem 0 .1rem;'
    'font-weight:600}.sc .prov,.sc .src{color:var(--mute);font-size:.8rem}'
    '.sc details.pass{border:1px solid var(--line);border-radius:6px;margin:.5rem 0;'
    'padding:0 .6rem}.sc details.pass>summary{padding:.45rem 0;font-weight:600}'
    '.sc details.pass[open]>summary{border-bottom:1px solid var(--line);margin-bottom:.3rem}'
    '.sc .pn{margin-right:.5rem}.sc .cnts{display:block;font-weight:400;margin-top:.25rem}'
    '.sc details.how>summary,.sc details.near>summary,.sc details.nm-list>summary'
    '{font-weight:600}'
    '.sc .ends{border:1px solid var(--ends-line);background:var(--ends);padding:.4rem .8rem;'
    'border-radius:6px;margin:.6rem 0}.sc .ends p{margin:.2rem 0}'
    '.sc .mv{border-top:1px solid var(--line);padding:.3rem 0}.sc .mvh{margin:.3rem 0}'
    '.sc table.mvt{table-layout:fixed;min-width:40rem}.sc table.mvt td{vertical-align:middle}'
    '.sc .mvt col.m2{width:13rem}.sc .mvt col.m3{width:236px}'
    '.sc tr.mvh th{background:transparent;font-weight:600;padding-top:.5rem}'
    '.sc tr.mvh .cond{display:inline;margin-left:.5rem}.sc tr.gapr td{padding:.1rem .4rem .4rem}'
    '.sc td.bc{padding:.15rem .3rem}.sc .mbar,.sc .wbar{display:block}'
    '.sc .mbar .more{fill:var(--more)}.sc .mbar .less{fill:var(--less)}'
    '.sc .mbar .axis0{stroke:var(--now);stroke-width:1}'
    '.sc .wbar .track{fill:var(--track)}.sc .wbar .now{stroke:var(--now);stroke-width:2}'
    '.sc .wbar .seg.free{fill:var(--free)}.sc .wbar .seg.end,.sc .wbar .seg.bracket'
    '{fill:var(--end)}.sc .wbar .seg.bracket2{fill:var(--end);opacity:.35}'
    '.sc .wbar .stop{stroke:var(--now);stroke-width:2}'
    '.sc table.wt{min-width:61rem;font-size:.82rem;table-layout:fixed}'
    '.sc .wt col.w1{width:8rem}.sc .wt col.w2{width:4.6rem}.sc .wt col.w3{width:172px}'
    '.sc .wt col.w4{width:7rem}.sc .wt col.w6{width:auto}.sc .wt col.w7{width:12.6rem}'
    '.sc .wsl{display:block;white-space:nowrap;margin-bottom:.15rem}'
    '.sc .wt .ws{white-space:nowrap}.sc .wt th[scope=row]{font-weight:600;'
    'background:transparent}.sc .wt .endn{font-weight:400;padding-left:1.2rem}'
    '.sc tr.set2 td,.sc tr.set2 th{border-bottom-style:dashed}.sc .dir{font-weight:700}'
    '.sc .wlg{list-style:none;padding:0;margin:.4rem 0;font-size:.8rem;color:var(--mute)}'
    '.sc .wlg li{margin:.2rem 0}.sc .wt td .ws{margin-bottom:.1rem}'
    '.sc .wout{font-size:.88rem}.sc table.mx{font-size:.75rem;min-width:70rem}'
    '.sc h4{margin:1rem 0 .3rem}.sc h5{margin:.8rem 0 .2rem;font-size:.95rem}'
    '@media (prefers-color-scheme:dark){:root{--bg:#0f141c;--fg:#e6eaf0;--mute:#b3bccb;'
    '--line:#3b4657;--head:#1a2230;--acc:#9cc3ff;--ok:#86efac;--ok-bg:#0d2a19;--cl:#fcd34d;'
    '--cl-bg:#33270a;--out:#fca5a5;--out-bg:#3a1414;--dep:#fdba74;--dep-bg:#3a1f0b;'
    '--na:#d1d8e3;--na-bg:#242c39;--more:#7fb0ff;--less:#ff9a62;--free:#5fd4e6;--end:#fbbf24;'
    '--gap:#9ca3af;--track:#465163;--now:#f3f4f6;--box:#122133;--ends:#2a1d0c;'
    '--ends-line:#b77412}'
    'body{color:var(--fg);background:var(--bg)}section{border-top-color:var(--line)}'
    'th,td{border-color:var(--line)}th{background:var(--head)}summary{color:var(--acc)}'
    '.note,.state,.legend{color:var(--mute)}'
    '.warn{background:#2b1c0a;border-color:#d97706}.lead{background:#10233a}'
    '.family{background:#211336}.foil{background:#2b1111;border-color:#ef4444}'
    '.foil h2{color:#fecaca}.badge{color:#172033}.v-supports,.match{color:#86efac}'
    '.v-contradicts{color:#fca5a5}.v-not_observed,.miss{color:#a3acb9}'
    '.divider{border-top-color:#5b6576}'
    '.chart{background:#fff;border-radius:4px}}'
    '@media print{.sc summary{display:list-item}.sc details.more>summary{display:none}'
    '.sc .top,.sc .st,.sc .cnt,.sc .ws,.sc .ends{-webkit-print-color-adjust:exact;'
    'print-color-adjust:exact}.sc details.pass{break-inside:auto}}')

# SPEC25 package 8: the style of the part "Along the coil", added only when the part is on the
# page (every other report is unchanged). The charts use the tokens of CSS4, so both themes hold.
CSS5 = (
    '.sc .acp{margin-top:1.6rem;border-top:2px solid var(--line);padding-top:.2rem}'
    '.sc .acp>h3{font-size:1.15rem;margin:.6rem 0 .2rem}'
    '.sc .top .ends{font-size:.84rem;margin:.5rem 0 .3rem}'
    '.sc details.acd{border:1px solid var(--line);border-radius:6px;margin:.5rem 0;'
    'padding:0 .6rem}.sc details.acd>summary{padding:.45rem 0;font-weight:600}'
    '.sc details.acd[open]>summary{border-bottom:1px solid var(--line);margin-bottom:.3rem}'
    '.sc .acc{margin:.5rem 0}.sc .acpair{display:flex;flex-wrap:wrap;gap:.4rem 1rem}'
    '.sc .acpair .acs{flex:1 1 300px;min-width:0}'
    '.sc .acs{width:100%;height:auto;display:block}'
    '.sc .k-computed{color:var(--acc);background:var(--box)}'
    '.sc .acs text{fill:var(--fg);font-size:13px}.sc .acs .tk{font-size:12px;fill:var(--mute)}'
    '.sc .acs .axt{font-size:12.5px}.sc .acs .ttl{font-weight:700;font-size:13.5px}'
    '.sc .acs .phn{font-size:12px;fill:var(--mute)}'
    '.sc .acs .fr{fill:none;stroke:var(--line)}.sc .acs .gl{stroke:var(--line);'
    'stroke-opacity:.55}.sc .acs .axl{stroke:var(--mute)}'
    '.sc .acs .pb{stroke:var(--gap);stroke-dasharray:3 3}'
    '.sc .acs .mag{fill:var(--cl-bg);stroke:var(--cl);stroke-width:.8}'
    '.sc .acs .rg{stroke:var(--end);stroke-width:1.6;stroke-dasharray:8 3}'
    '.sc .acs .tol{stroke:var(--out);stroke-width:1.6;stroke-dasharray:8 3}'
    '.sc .acs .rgt{fill:var(--end);font-size:12px;font-weight:600}'
    '.sc .acs .tolt{fill:var(--out);font-size:12px;font-weight:600}'
    '.sc .cap{font-size:.82rem;color:var(--mute);margin:.2rem 0 .5rem}'
    '.sc .rd{margin:.8rem 0 .1rem}.sc .needs{color:var(--mute);font-size:.88rem}'
    '.sc .oos{border:1px dashed var(--line);border-radius:6px;padding:.2rem .8rem;'
    'margin:.7rem 0}.sc .oos p{margin:.3rem 0}.sc table.ac{min-width:36rem}'
    '.sc table.rt{min-width:48rem}.sc .ackey{list-style:none;padding:0;margin:.1rem 0 .3rem;'
    'font-size:.82rem}.sc .ackey li{margin:.1rem 0}.sc .ackey .sw{vertical-align:middle;'
    'margin-right:.45rem}'
    '@media print{.sc details.acd{border:0;padding:0}}')


# ============================================================================== the recipe
# SPEC27 package 6: the part "Recipe" inside the set-up part, first when the result carries a
# recipe (``setup_check.recipe`` supplied): the not-a-verdict statement; the proposed passes with
# what set each value and what binds it; per pass of the record one state table (the quantities
# as rows, the ten states of the coil as columns; a list per state on a narrow screen); the
# plant's values beside the tool's; what the recipe does not cover. Presentation only: every
# number, status and sentence is read from the result (the record's and the comparison's own
# words); nothing is rendered when the block is absent or not supplied, so every other report is
# unchanged, and its style (CSS6) is added only when the part is on the page.
RC_CELL_KIND = {'COMPUTED': 'computed', 'NEEDS_INPUT': 'not_assessed', 'NO_MODEL': 'no_comparison',
                'NO_VALUE_AT_ANY_END': 'not_assessed', 'NOT_COMPUTED': 'not_assessed'}
RC_CMP_KIND = {'INSIDE_WINDOW': 'within', 'OUTSIDE_WINDOW': 'outside',
               'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL': 'computed',
               'NOT_COMPARED_NO_MODEL': 'no_comparison', 'NOT_COMPARED_NO_VALUE': 'not_assessed'}
# the short names of the friction ends and of the parts of a value inside the state table (the
# key above the table gives each in full)
RC_END_SHORT = {'friction_held': 'held', 'placeholder_law': 'placeholder law',
                'load_sharing_law': 'closure', 'entered_law': 'your law'}
RC_PART_SHORT = (('with the work rolls touching outside the strip', 'rolls touching'),
                 ('with the work rolls touching, the other estimate', 'rolls touching, other'),
                 ('with the gap open', 'gap open'), ('pointwise level', 'pointwise'),
                 ('kernel level', 'kernel'), ('without inertia compensation', 'no compensation'),
                 ('with inertia compensation', 'compensated'))
# the column heads of the state table (the full words head each state's list and the sentences)
RC_STATE_SHORT = {'threading': 'threading', 'tension_on': 'tension coming on',
                  'ramp_up': 'speeding up', 'reach_run': 'reaching the run speed',
                  'run': 'the run', 'slow_down': 'slow-down trigger', 'ramp_down': 'slowing down',
                  'quick_stop': 'a quick stop', 'tail': 'the tail', 'heel': 'the heel'}
RC_POINT_WORDS = {'start': 'at the start of the state', 'end': 'at the end of the state'}
RC_PASS_COLUMNS = ('Pass', 'Entry → exit', 'Reduction', 'Run speed', 'Entry tension',
                   'Exit tension', 'Roll force', 'Main drive', 'Strip exit')


_RC_NUM_UNIT = re.compile(r'(\d) (?=[^\s,;:]*[^\s\d,;:])')


def _rc_nb(html):
    """A number kept with its unit on one line in a narrow table cell; the text only (inside a
    tag it broke the ``viewBox`` of a mark, which was then not drawn)."""
    return ''.join(x if x.startswith('<') else _RC_NUM_UNIT.sub('\\1\u00a0', x)
                   for x in re.split(r'(<[^>]*>)', html))


def _rc_cap(t):
    return t[:1].upper() + t[1:] if t else t


def _rc_short(t):
    for a, b in RC_PART_SHORT:
        t = t.replace(a, b)
    return t


def _rc_cells(p):
    return {c['id']: c for c in p.get('rows') or []}


def _rc_ordered(x, order=None):
    """The block with every dict in a fixed order (friction ends in their order, the parts of a
    value in the record's order of key words, the rest sorted), so a result read back from its
    file (its keys sorted there) renders as the one written."""
    from . import recipe_record as rec
    if isinstance(x, list):
        return [_rc_ordered(y) for y in x]
    if not isinstance(x, dict):
        return x
    return {k: _rc_ordered(y, RC_END_SHORT if k in ('by_end', 'end_words') else None)
            for k, y in _rc_items(x, order or rec.KEY_WORDS)}


def _rc_val(c):
    """The value of a run-row cell in the record's words, '' where it has none."""
    from . import recipe_record as rec
    if not c or c.get('status') != 'COMPUTED':
        return ''
    return rec.value_words(c)


def _rc_gauges(c):
    from . import recipe_record as rec
    v = (c or {}).get('value') or {}
    if not isinstance(v, dict) or v.get('exit_thickness_m') is None:
        return ''
    return f'{rec._q(v["entry_thickness_m"], "m")} → {rec._q(v["exit_thickness_m"], "m")}'


def _rc_tension(c):
    from . import recipe_record as rec
    v = (c or {}).get('value') or {}
    if not isinstance(v, dict) or v.get('stress_pa') is None:
        return ''
    if 'reel_force_n' not in v:
        # issue 93: the record leaves the reel force out of a pass of your recipe whose reel
        # tension row has no check value (its limit not entered, or not known whether the
        # last pass is doubled): the stress alone
        return rec._q(v['stress_pa'], 'Pa')
    return f'{rec._q(v["stress_pa"], "Pa")} ({rec._q(v["reel_force_n"], "N")})'


def _rc_margin_unit(c):
    u = c.get('unit') or ''
    return 'N' if u == 'Pa, N' else u


def _rc_room(c):
    """The room to the limit of a run-row cell: the search's own margin where a proposed value
    was set by it (L27), else the cell's margin; in the words of the set-up table."""
    b = c.get('binds') or {}
    m = b.get('margin') if b.get('margin') is not None else c.get('margin')
    if m is None or (isinstance(c.get('value'), str) and not c.get('limit')):
        return ''
    return _sc_margin({'margin': m, 'value_unit': _rc_margin_unit(c)})


def _rc_check_chip(c):
    """The set-up table's status of the row, its colour from the same margin the room shows
    (at the limit, or less than 10 % of a single limit left, reads "close", L17)."""
    st = c.get('check_status')
    if not st:
        return ''
    bm = (c.get('binds') or {}).get('margin')
    m = bm if bm is not None else c.get('margin')
    lim = c.get('limit')
    f = None
    if m == 0:
        f = 0.0
    elif m is not None and isinstance(lim, (int, float)) and lim:
        f = m / abs(lim)
    kind, words = sc_status_words({'status': st, 'margin': m, 'margin_fraction': f})
    return _sc_chip(kind, words)


def _rc_overview(passes):
    rows = []
    for p in passes:
        cs = _rc_cells(p)
        tag = ' <span class="tag">proposed</span>' if p.get('proposed') else ''
        rows.append([f'<b>{_e(_sc_short_label(p["label"]))}</b>{tag}',
                     _e(_rc_gauges(cs.get('run.gauges'))),
                     _e(_rc_val(cs.get('run.reduction'))),
                     _e(_rc_val(cs.get('run.exit_speed'))),
                     _e(_rc_tension(cs.get('run.entry_tension'))),
                     _e(_rc_tension(cs.get('run.exit_tension'))),
                     _e(_rc_val(cs.get('run.roll_force'))),
                     _e(_rc_val(cs.get('run.motor_power'))),
                     _e(_rc_val(cs.get('run.strip_exit_temperature')))])
    return _rc_table(RC_PASS_COLUMNS, rows, 'rco')


def _rc_table(heads, rows, cls, cols=''):
    """A table whose cells carry their column head (``data-l``), so that on a narrow screen
    each row reads as a card of labelled lines (CSS6)."""
    head = ''.join(f'<th scope="col">{_e(h)}</th>' for h in heads)
    body = ''.join('<tr>' + ''.join(f'<td data-l="{_e(h)}">{c}</td>' for h, c in zip(heads, r))
                   + '</tr>' for r in rows)
    return (f'<div class="scroll"><table class="{cls} rck">{cols}<thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def _rc_run_table(p):
    """The run row of one pass: each quantity with its value, what set it (and what binds it,
    L27), the limit with the room left, and the set-up table's status where it has one."""
    from . import recipe_record as rec
    body = []
    for c in p.get('rows') or []:
        if c.get('status') != 'COMPUTED':
            kind = RC_CELL_KIND.get(c.get('status'), 'not_assessed')
            body.append([_e(_rc_cap(c['plain_name'])), _e(c.get('sentence') or ''), '', '',
                         _sc_chip(kind, rec.STATUS_WORDS.get(c['status'], ''))])
            continue
        if c.get('quantity_id') == 'weakest':
            continue                     # the set-up table above names it, with its condition
        b = c.get('binds') or {}
        set_by = b.get('what') or c.get('source_words') or ''
        if b.get('nearest_limit'):
            set_by += f'; nearest limit: {b["nearest_limit"]}'
        lim = c.get('limit_words') or ''
        if lim.startswith('against '):
            lim = lim[len('against '):]
        room = _rc_room(c)
        val = _rc_gauges(c) if c['quantity_id'] == 'gauges' else (
            _rc_tension(c) if c['quantity_id'] in ('entry_tension', 'exit_tension') else
            _rc_val(c))
        body.append([_e(_rc_cap(c['plain_name'])), _e(_rc_short(val)), _e(_rc_cap(set_by)),
                     _e(_rc_cap(lim)) + (f'<span class="cond">{_e(room)}</span>' if room
                                         else ''), _rc_check_chip(c)])
    return _rc_table(('Quantity', 'Value', 'What set it', 'Limit and room', 'Set-up table'),
                     body, 'rcr', '<colgroup><col class="r1"><col class="r2"><col class="r3">'
                     '<col class="r4"><col class="r5"></colgroup>')


def _rc_passes(block, sc):
    """(2) The proposed passes: the overview, the search's words (the count under each tier
    set, the closest blocking limit, the marks), then per pass what binds each value."""
    passes = block.get('passes')
    search = block.get('search') if isinstance(block.get('search'), dict) else {}
    sp = {x.get('pass'): x for x in search.get('passes') or []}
    out = []
    if _bad(passes):
        return _state_p('The run rows of the passes: ' + _bad(passes))
    if not passes:
        return ''
    proposed = any(p.get('proposed') for p in passes)
    out.append('<h4>' + ('The proposed passes' if proposed else 'The passes') + '</h4>')
    out.append(_rc_overview(passes))
    for i, p in enumerate(passes):
        s = sp.get(i + 1) if p.get('proposed') else None
        lines = [_e(t) for t in (s or {}).get('sentences') or []]
        summ = (f'<summary><span class="pn">{_e(p.get("pass_name") or p["label"])}</span>'
                + (' <span class="tag">proposed</span>' if p.get('proposed') else '')
                + '<span class="cnts">what set each value and what binds it</span></summary>')
        out.append(f'<details class="pass">{summ}' + _ul(lines) + _rc_run_table(p)
                   + '</details>')
    return ''.join(out)


def _rc_items(d, order):
    """The items of a dict in a fixed order (the keys of ``order`` first, the rest sorted), so
    a result read back from its file renders as the one written (its keys are sorted there)."""
    rank = {k: i for i, k in enumerate(order)}
    return sorted(d.items(), key=lambda kv: (rank.get(kv[0], len(rank)), kv[0]))


def _rc_parts(d, unit):
    """The parts of a value (two estimates, two responses), one line each."""
    from . import recipe_record as rec
    parts = [(_rc_short(rec._kw(k)), x['words'] if x.get('words') else
              _rc_short(rec._words(x.get('value'), unit)))
             for k, x in _rc_items(d, rec.KEY_WORDS)
             if isinstance(x, dict) and x.get('value') is not None]
    if len(parts) > 1 and len({w for _, w in parts}) == 1:
        return [' and '.join(k for k, _ in parts) + ': ' + parts[0][1]]   # the same for both
    return [f'{k} {w}' for k, w in parts]


def _rc_numbers(x):
    if isinstance(x, dict):
        if isinstance(x.get('value'), (int, float)) and not isinstance(x['value'], bool):
            return [x['value']]
        return [v for k, y in x.items() if k in ('by_level', 'by_response') or
                isinstance(y, dict) for v in _rc_numbers(y)]
    return []


def _rc_points(points, unit):
    """A value at each speed of a ramp, in the table as its smallest and largest value and the
    number of speeds (each speed is in the cell's sentence below the table)."""
    from . import recipe_record as rec
    got = [p for p in points if p.get('status') == 'COMPUTED' or (
        p.get('status') is None and _rc_numbers(p))]
    vals = [v for p in got for v in _rc_numbers(p)]
    out = ''
    if vals:
        lo, hi = min(vals), max(vals)
        what = 'speeds' if any('exit_speed_m_s' in p for p in got) else 'points'
        out = (f'{rec._q(lo, unit)} at {len(got)} {what}' if lo == hi else
               f'{rec._q(lo, unit)} to {rec._q(hi, unit)} over {len(got)} {what}')
    n = len(points) - len(got)
    if n:
        out += ('; ' if out else '') + f'no value at {n} speed' + ('s' if n > 1 else '')
    return out


def _rc_value_lines(x, unit):
    """[lines] of one reading of a state cell (a friction end, or the cell itself)."""
    from . import recipe_record as rec
    if x.get('points'):
        return [_rc_points(x['points'], unit)]
    if x.get('value_words'):
        return [x['value_words']]
    if x.get('value') is not None:
        return [_rc_short(rec._words(x['value'], unit))]
    for k in ('by_level', 'by_response'):
        if x.get(k):
            return _rc_parts(x[k], unit)
    return []


def _rc_end_lines(c, end_words):
    """The value of a state cell per friction end, one line each; a refused end reads "no
    value" with its reason on hover (never filled from the other end, L15)."""
    from . import recipe_record as rec
    out = []
    for e, x in _rc_items(c['by_end'], RC_END_SHORT):
        name = RC_END_SHORT.get(e) or rec._end_words(end_words, e)
        if x.get('status') == 'REFUSED':
            out.append(f'<span class="rf" title="{_e(x.get("reason") or "")}">{_e(name)}: no '
                       'value</span>')
            continue
        lines = _rc_value_lines(x, c['unit'])
        out.append(f'<span class="en">{_e(name)}:</span> ' + '<br>'.join(_e(t) for t in lines))
    return '<br>'.join(out)


def _rc_cell_html(c, end_words):
    from . import recipe_record as rec
    st = c.get('status')
    if st != 'COMPUTED':
        kind = RC_CELL_KIND.get(st, 'not_assessed')
        return (f'<span class="mkw" title="{_e(c.get("reason") or "")}">{_sc_icon(kind)}'
                f'{_e(rec.STATUS_WORDS.get(st, ""))}</span>')
    if c.get('by_end'):
        return _rc_end_lines(c, end_words)
    if c['quantity_id'] in ('entry_tension', 'exit_tension'):
        return _e(_rc_tension(c))
    if c['quantity_id'] == 'gauges':
        return _e(_rc_gauges(c))
    if c.get('value_words'):
        return _e(c['value_words'])
    lines = _rc_value_lines(c, c['unit'])
    return '<br>'.join(_e(t) for t in lines) if lines else _e(rec.value_words(c, end_words))


def _rc_row_head(name, cells):
    # an entered or published limit heads its row; a limit the tool computes stays with the
    # cell's words below the table (read apart, as in the set-up part)
    lim = next((c.get('limit_words') for c in cells.values()
                if c.get('limit_words') and c.get('limit') is not None
                and c.get('limit_origin') in ('entered', 'published')), '')
    if lim.startswith('against '):
        lim = lim[len('against '):]
    return (f'<th scope="row">{_e(_rc_cap(name))}'
            + (f'<span class="cond">{_e(_rc_cap(lim))}</span>' if lim else '') + '</th>')


def _rc_glance_nums(x, part=None):
    """The numbers a cell part holds (its value, the named part of its value, its levels,
    responses and speeds), skipping a refused or not computed part."""
    if isinstance(x, list):
        return [v for y in x for v in _rc_glance_nums(y, part)]
    if not isinstance(x, dict) or x.get('status') not in (None, 'COMPUTED'):
        return []
    v = x.get('value')
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [v]
    if isinstance(v, dict) and part and isinstance(v.get(part), (int, float)):
        return [v[part]]
    out = []
    for k in ('by_level', 'by_response'):
        if isinstance(x.get(k), dict):
            out += [n for y in x[k].values() for n in _rc_glance_nums(y, part)]
    if isinstance(x.get('points'), list):
        out += _rc_glance_nums(x['points'], part)
    return out


def _rc_glance_span(x, unit, part):
    """A value in short: one number, or the smallest to the largest (its parts, speeds)."""
    from . import recipe_record as rec
    vals = _rc_glance_nums(x, part)
    if not vals:
        return ''
    lo, hi = min(vals), max(vals)
    t, u = rec._q(lo, unit), rec._q(hi, unit)
    if u != t:
        a, _, rest = t.partition(' ')
        t = (f'{a} to {u}' if rest and u.endswith(' ' + rest) else f'{t} to {u}')
    pts = x.get('points') if isinstance(x, dict) else None
    if isinstance(pts, list) and any(p.get('status') not in (None, 'COMPUTED') for p in pts):
        t += ', not at every speed'
    return t


def _rc_glance_cell(c, fam):
    """One cell of the recipe at a glance: its status mark where it has no value, else the value
    in short (per friction end on its own line, "no value" where an end is refused)."""
    from . import recipe_record as rec
    if c.get('status') != 'COMPUTED':
        return _rc_cell_html(c, {})
    part = rec.FAMILY_PART.get(fam)
    unit = rec.UNIT_OF.get(part, c['unit']) if part else c['unit']
    if c.get('by_end'):
        out = []
        for e, x in _rc_items(c['by_end'], RC_END_SHORT):
            name = RC_END_SHORT.get(e, e.replace('_', ' '))
            v = ('no value' if x.get('status') == 'REFUSED'
                 else _rc_glance_span(x, unit, part) or 'no value')
            cls = 'ln rf' if v == 'no value' else 'ln'
            out.append(f'<span class="{cls}"><span class="en">{_e(name)}:</span> {_e(v)}</span>')
        return ''.join(out)
    v = _rc_glance_span(c, unit, part)
    return _e(v or c.get('value_words') or _rc_short(rec.value_words(c)))


def _rc_glance(cells, order, words):
    """(3a) The recipe at a glance: one row per family of the settings and expected values that
    recur across the states (``recipe_record.FAMILIES``), the states as columns."""
    from . import recipe_record as rec
    by = {}
    for c in cells:
        f = rec.cell_family(c)
        if f:
            by.setdefault(f, {}).setdefault(c['state'], []).append(c)
    head = '<th scope="col">Setting or value</th>' + ''.join(
        f'<th scope="col" title="{_e(_rc_cap(words.get(s, s)))}">'
        f'{_e(_rc_cap(RC_STATE_SHORT.get(s) or words.get(s, s)))}</th>' for s in order)
    body = []
    for fam, name, note, states in rec.FAMILIES:
        got = by.get(fam)
        if not got:
            continue
        flat = {f'{s}{i}': c for s, cs in got.items() for i, c in enumerate(cs)}
        th = _rc_row_head(name, flat)
        if note:
            th = th.replace('</th>', f'<span class="nt">{_e(_rc_cap(note))}</span></th>', 1)
        if fam in rec.EVERY_STATE_FAMILIES:
            c = next(iter(got.values()))[0]
            tds = (f'<td colspan="{len(order)}" class="c-{RC_CELL_KIND.get(c["status"], "na")}"'
                   f' data-l="Every state"><div>{_rc_glance_cell(c, fam)}</div></td>')
            body.append(f'<tr>{th}{tds}</tr>')
            continue
        tds = []
        for s in order:
            lab = f' data-l="{_e(_rc_cap(RC_STATE_SHORT.get(s) or words.get(s, s)))}"'
            cs = got.get(s) or []
            if s not in states:
                tds.append(f'<td class="na"{lab}><div><span class="na">not applicable</span></div></td>')
            elif not cs:
                tds.append(f'<td class="nc"{lab}></td>')
            elif len(cs) == 1:
                tds.append(f'<td class="c-{RC_CELL_KIND.get(cs[0]["status"], "na")}"{lab}>'
                           f'<div>{_rc_glance_cell(cs[0], fam)}</div></td>')
            else:
                lines = [(RC_POINT_WORDS.get(c.get('point'), '').replace(' of the state', '')
                          .replace('at the ', ''), _rc_glance_cell(c, fam)) for c in cs]
                if len({v for _, v in lines}) == 1:
                    inner = (f'<span class="ln"><span class="en">'
                             f'{_e(" and ".join(k for k, _ in lines))}:</span> {lines[0][1]}'
                             '</span>')
                else:
                    inner = ''.join(f'<span class="ln"><span class="en">{_e(k)}:</span> {v}'
                                    '</span>' for k, v in lines)
                tds.append(f'<td class="c-computed"{lab}><div>{inner}</div></td>')
        body.append(f'<tr>{th}{_rc_nb("".join(tds))}</tr>')
    key = ('<p class="legend"><span class="na">not applicable</span>: the setting does not '
           'belong to that state. A blank cell: the record gives no value of it in that '
           'state. Every cell of a state, also those not in this table, is in the state\'s list '
           'below. On a narrow screen each setting is a card that lists only the states with a '
           'value or a mark.</p>')
    return (f'<div class="rcm"><table class="rcg"><thead><tr>{head}</tr></thead><tbody>'
            + ''.join(body) + '</tbody></table></div>' + key)


def _rc_states(st):
    """(3) The states of one pass: the recipe at a glance (the settings that recur across the
    states, the states as columns), then one list per state with every cell of that state, then
    every cell's sentence."""
    from . import recipe_record as rec
    order = st.get('order') or [s for s, _, _ in rec.STATES]
    words = dict(rec.STATE_WORDS, **(st.get('state_words') or {}))
    ends = st.get('end_words') or {}
    # the closest margin of the pass is named, with its condition, by the set-up part's summary
    every_cell = st.get('cells') or []
    cells = [c for c in every_cell if c.get('quantity_id') != 'weakest']
    table = _rc_glance(cells, order, words)
    lst = []
    for s in order:
        items = [f'<li><span class="nm">{_e(_rc_cap(c["plain_name"]))}</span>: '
                 f'{_rc_cell_html(c, ends)}</li>' for c in cells if c['state'] == s]
        if items:
            op = ' open' if not lst else ''
            lst.append(f'<details class="rcl-s"{op}><summary>{_e(_rc_cap(words.get(s, s)))} '
                       f'<span class="mute">({len(items)})</span></summary><ul>'
                       + ''.join(items) + '</ul></details>')
    n = (st.get('counts') or {}).get('by_status') or {}
    counts = ' '.join(_sc_chip(RC_CELL_KIND[k], f'{n[k]} {rec.STATUS_WORDS[k]}', 'cnt')
                      for k in rec.STATUSES if n.get(k))
    key = '; '.join(f'“{RC_END_SHORT.get(e, e)}”: {w}'
                    for e, w in _rc_items(ends, RC_END_SHORT))
    key_html = (f'<p class="legend">Where a value rests on friction it is given per friction end: '
                f'{_e(key)}. An end with no value is refused by the roll-gap model there '
                '(the reason is in the cell\'s words in the lists below); it is never filled '
                'from the other end. Each '
                'friction end is one of the tool\'s assumptions, not a bound.</p>' if ends
                else '')
    every = _ul([_e(c.get('sentence') or '') for c in every_cell])
    return (f'<h4>The states of the coil: {_e(st.get("pass_name") or st.get("label") or "")}'
            f'</h4><p class="cnts">{counts}</p>{key_html}'
            '<p class="lab2">The recipe at a glance:</p>' + table
            + '<p class="lab2">Every value, state by state:</p><div class="rcl">'
            + ''.join(lst) + '</div><details class="acd"><summary>Every cell in words, with its '
            f'limit and reason ({len(every_cell)})</summary>{every}</details>')


def _rc_tool_lines(e):
    """The tool's value of a comparison entry, one line per reading (friction end, part)."""
    from . import recipe_record as rec
    out = []
    unit = e.get('words_unit') or ''
    for r in e.get('readings') or []:
        name = ''
        if r.get('end') is not None:
            name = RC_END_SHORT.get(r['end'], r['end'].replace('_', ' '))
        if r.get('sub'):
            name = (name + ', ' if name else '') + _rc_short(rec._kw(r['sub']))
        pre = f'{name}: ' if name else ''
        if r.get('status') != 'COMPUTED':
            out.append(f'<span class="ln rf" title="{_e(r.get("reason") or "")}">{_e(pre)}no '
                       'value</span>')
            continue
        d = r.get('difference')
        dw = '' if d is None else rec._difference_words(d, e['value'], r['tool'], unit)
        out.append(f'<span class="ln">{_e(pre + rec._q(r["tool"], unit))}'
                   + (f'<span class="cond">{_e(dw)}</span>' if dw else '') + '</span>')
    return ''.join(out)


def _rc_cmp_status(e):
    from . import recipe_record as rec
    st = e.get('status')
    chip = _sc_chip(RC_CMP_KIND.get(st, 'not_assessed'), rec.STATUS_PLAIN.get(st, ''))
    if st in ('INSIDE_WINDOW', 'OUTSIDE_WINDOW'):
        lims = (e.get('window') or {}).get('limits') or []
        if st == 'OUTSIDE_WINDOW':
            lims = [x for x in lims if not x.get('plant_within')] or lims
        why = 'from ' + ' and '.join(x.get('words') or '' for x in lims)
        if st == 'OUTSIDE_WINDOW' and lims and all(x.get('marks') for x in lims):
            why += ' (a limit that only marks: it does not stop a pass)'
    else:
        why = e.get('reason') or ''
    return chip + (f'<span class="cond">{_e(why)}</span>' if why else '')


def _rc_cmp_table(entries, with_state=True):
    from . import recipe_record as rec
    body = []
    for e in entries:
        what = _rc_cap(e.get('name') or '')
        if with_state:
            what += f' ({rec.STATE_WORDS.get(e.get("state"), e.get("state") or "")})'
        yours = rec._q(e.get('value'), e.get('words_unit') or '')
        body.append([_e(what), _e(yours), _rc_tool_lines(e), _rc_cmp_status(e)])
    return _rc_table(('Quantity', 'Your value', 'The tool\'s value', 'Status'), body, 'rcc',
                     '<colgroup><col class="q1"><col class="q2"><col class="q3"><col class="q4">'
                     '</colgroup>')


def _rc_comparison(cmp_):
    """(4) The plant's values beside the tool's (a comparison, never a verdict, L29)."""
    if not isinstance(cmp_, dict) or cmp_.get('not_supplied'):
        return ''
    head = '<h4>Your recipe values beside the tool\'s</h4>'
    if _bad(cmp_):
        return head + _state_p(_bad(cmp_))
    out = [head, _ul([_e(t) for t in cmp_.get('sentences') or []])]
    if cmp_.get('provenance'):
        out.append(f'<p class="prov">Your values from: {_e(cmp_["provenance"])}.</p>')
    if cmp_.get('cells'):
        out.append('<p class="lab2">Your values of the states of the coil:</p>')
        out.append(_rc_cmp_table(cmp_['cells']))
    for r in cmp_.get('run_rows') or []:
        summ = f'<summary>{_e(r.get("sentence") or "")}</summary>'
        out.append(f'<details class="acd">{summ}'
                   + (_rc_cmp_table(r['entries'], with_state=False) if r.get('entries') else '')
                   + '</details>')
    return ''.join(out)


def _recipe_part(sc):
    """SPEC27 package 6: the part "Recipe" of the set-up part ('' without a supplied recipe,
    so a result without it renders as before)."""
    from . import recipe_record as rec
    block = sc.get('recipe') if isinstance(sc, dict) else None
    if not isinstance(block, dict) or block.get('not_supplied'):
        return ''
    block = _rc_ordered(block)
    head = '<div class="rcp"><h3>Recipe</h3>'
    record = block.get('record') if isinstance(block.get('record'), dict) else {}
    statement = record.get('statement') or rec.STATEMENT
    oos = record.get('out_of_scope') or list(rec.OUT_OF_SCOPE)
    out = [head, '<div class="top">', f'<p class="stmt">{_e(statement)}</p>']
    if _bad(block):
        return (''.join(out) + _state_p(_bad(block)) + '</div></div>')
    search = block.get('search')
    if isinstance(search, dict) and not search.get('not_supplied'):
        out.append(_bad(search) and _state_p(_bad(search))
                   or _ul([_e(t) for t in search.get('sentences') or []]))
    for t in block.get('sentences') or []:
        if t.startswith('The set-up check in this result checks the proposed passes'):
            out.append(f'<p>{_e(t)}</p>')
    out.append('</div>')
    out.append(_rc_passes(block, sc))
    states = block.get('states')
    if _bad(states):
        out.append(_state_p('The state table: ' + _bad(states)))
    elif isinstance(states, dict):
        order = [p.get('label') for p in block.get('passes') or [] if isinstance(p, dict)]
        for _, st in _rc_items(states, order):       # in the order of the passes
            out.append(_rc_states(st))
    out.append(_rc_comparison(block.get('comparison')))
    dp = block.get('doubled_pass')
    if isinstance(dp, dict) and isinstance(dp.get('estimate'), dict):
        # SPEC29 package 12: the doubled pass after the proposal, an estimate
        out.append('<p class="warn"><strong>The doubled pass, estimated as one strip of twice '
                   'the gauge:</strong> ' + _e(_doubled_estimate_line(dp['estimate'])) + '</p>')
    how = _ul([_e(t) for t in (block.get('sentences') or [])
               + (record.get('sentences') or [])])
    how += _ul([_e(t) for t in block.get('limitations') or []])
    how += ''.join(f'<p class="prov">{_e(t)}</p>' for t in record.get('basis') or [])
    if block.get('provenance'):
        how += f'<p class="prov">Provenance: {_e(block["provenance"])}.</p>'
    out.append('<details class="acd"><summary>How the recipe was formed: the check, the rules, '
               f'the limits</summary>{how}</details>')
    out.append('<div class="oos"><p class="lab2">Not covered by the recipe:</p>'
               + _ul([_e(t) for t in oos]) + '</div>')
    out.append('</div>')
    return ''.join(out)


# SPEC27 package 6: the style of the part "Recipe", added only when the part is on the page.
# The state table is wider than the page column on a wide screen; on a narrow one it gives way
# to a list per state; on paper the table is printed.
CSS6 = (
    '.sc .rcp{margin:1rem 0 1.6rem;border-bottom:2px solid var(--line);padding-bottom:.6rem}'
    '.sc .rcp>h3{font-size:1.15rem;margin:.6rem 0 .2rem}'
    '.sc .rcp h4{margin:1.1rem 0 .3rem}'
    '.sc .k-computed{color:var(--acc);background:var(--box)}'
    '.sc table.rco{min-width:52rem;font-size:.84rem}.sc table.rco td{white-space:nowrap}'
    '.sc table.rcr{table-layout:fixed;min-width:46rem;font-size:.84rem}'
    '.sc .rcr col.r1{width:19%}.sc .rcr col.r2{width:17%}.sc .rcr col.r3{width:27%}'
    '.sc .rcr col.r4{width:23%}.sc .rcr col.r5{width:14%}'
    '.sc table.rcc{table-layout:fixed;min-width:42rem;font-size:.84rem}'
    '.sc .rcc col.q1{width:26%}.sc .rcc col.q2{width:14%}.sc .rcc col.q3{width:28%}'
    '.sc .rcc col.q4{width:32%}'
    '.sc .rcm{overflow-x:auto;width:min(96vw,92rem);position:relative;left:50%;'
    'transform:translateX(-50%);margin:.4rem 0}'
    '.sc table.rcg{table-layout:fixed;width:100%;min-width:48rem;font-size:.78rem;'
    'line-height:1.3;margin:0}'
    '.sc .rcg th[scope=row]{font-weight:600;background:var(--head);width:12.5rem}'
    '.sc .rcg thead th:first-child{width:12.5rem}'
    '.sc .rcg td.c-no_comparison,.sc .rcg td.c-not_assessed{color:var(--mute)}'
    '.sc .rcg td{overflow-wrap:break-word}.sc .rcg .cond,.sc .rcg .nt{font-weight:400}'
    '.sc .rcg .nt{display:block;color:var(--mute);font-size:.72rem;font-style:italic}'
    '.sc .rcg .ln{display:block}.sc .rf{color:var(--mute)}.sc .rcg .en{color:var(--mute)}'
    '.sc .rcg td.na{background:var(--box)}'
    '.sc span.na{color:var(--mute);font-style:italic;font-size:.72rem}'
    '.sc .mkw{display:inline-flex;gap:.25em;align-items:center}'
    '.sc .mkw .mk{flex:none}.sc .c-no_comparison .mk .o{stroke:var(--na)}'
    '.sc .rcc .ln{display:block;margin-bottom:.3rem}.sc .rcc .ln:last-child{margin-bottom:0}'
    '.sc .rcl ul{padding-left:1.1rem;margin:.2rem 0 .5rem}'
    '.sc .rcl li{margin:.25rem 0;font-size:.88rem}'
    '.sc details.rcl-s{border:1px solid var(--line);border-radius:6px;margin:.35rem 0;'
    'padding:0 .6rem}.sc details.rcl-s>summary{padding:.4rem 0;font-weight:600}'
    '.sc details.pass .cnts{font-size:.84rem}'
    '@media (max-width:760px){.sc .rcm{width:auto;left:0;transform:none;overflow:visible}'
    '.sc table.rcg{min-width:0;table-layout:auto}.sc table.rcg thead{display:none}'
    '.sc table.rcg,.sc .rcg tbody,.sc .rcg tr,.sc .rcg th,.sc .rcg td{display:block;'
    'width:auto}.sc .rcg tr{border:1px solid var(--line);border-radius:6px;margin:.5rem 0;'
    'padding:.2rem 0}.sc .rcg th[scope=row]{width:auto;background:none;border:0;'
    'padding:.3rem .6rem}.sc .rcg td{border:0;padding:.15rem .6rem;display:grid;'
    'grid-template-columns:7.5rem 1fr;align-items:baseline}'
    '.sc .rcg td.na,.sc .rcg td.nc{display:none}'
    '.sc .rcg td::before{content:attr(data-l);color:var(--mute);font-size:.8rem}'
    '.sc table.rck{min-width:0;table-layout:auto}.sc table.rck thead{display:none}'
    '.sc table.rck,.sc .rck tbody,.sc .rck tr,.sc .rck td{display:block;width:auto}'
    '.sc .rck tr{border:1px solid var(--line);border-radius:6px;margin:.5rem 0;padding:.2rem 0}'
    '.sc .rck td{border:0;padding:.15rem .6rem}.sc .rck td:empty{display:none}'
    '.sc .rck td::before{content:attr(data-l);display:block;font-size:.72rem;'
    'color:var(--mute);text-transform:uppercase;letter-spacing:.03em}'
    '.sc .rck td:first-child{font-weight:600}.sc .rck td:first-child::before{display:none}'
    '.sc table.rco td{white-space:normal;display:grid;grid-template-columns:8rem 1fr;'
    'align-items:baseline}.sc .rco td::before{text-transform:none;font-size:.8rem}}'
    '@media print{.sc .rcm{width:auto;left:0;transform:none;overflow:visible}'
    '.sc .rcc .ln{display:block;margin-bottom:.3rem}.sc .rcc .ln:last-child{margin-bottom:0}'
    '.sc table.rcg{min-width:0;font-size:.66rem}.sc details.rcl-s{display:block}}')


# ------------------------------------------------------------------------------ Part B
SENS_CELL_WORDS = {'NO_LINK_IN_MODEL': 'the model has no link here',
                   'NO_EFFECT_AT_THIS_POINT': 'no effect at this point (below what the model '
                                              'resolves)',
                   'LINEAR': 'linear (the two steps agree)', 'NONLINEAR': 'not linear',
                   'STATUS_CHANGED_IN_STEP': 'changes within the step',
                   'FAILED': 'a state did not finish', 'NOT_ASSESSABLE': 'not assessable',
                   # SPEC25 package 1: the end of a law you entered
                   'OUTSIDE_LAW_RANGE': 'outside the range of the law you entered',
                   'BITE_REFUSED': 'the law you entered gives a friction the roll gap refuses'}
# window statuses: words, and the kind that sets the mark and colour (one table, L17)
SC_WINDOW = {
    'CONFIRMED': ('w-end', 'ends here (checked)', 'the window ends where a margin is used up, '
                  'at the linear estimate; one re-solved state there bears it out'),
    'LINEAR_ESTIMATE_ONLY': ('w-end', 'linear estimate only', 'the re-solved state does not '
                             'bear the linear estimate out'),
    'NO_MARGIN_USED_UP_IN_RANGE': ('w-free', 'none used up in range', 'no margin against an '
                                   'entered or published limit is used up up to the end of the '
                                   'range searched, checked by one re-solved state there; the '
                                   'range is the tool\'s, not the mill\'s'),
    'NO_LINK_IN_MODEL': ('w-gap', 'no link in the model', 'no window: the tool has no link from '
                         'this setting to a margin; a gap of the model that says nothing about '
                         'the mill'),
    'CHECK_STATE_LOST_A_ROW': ('w-none', 'not established', 'a row that had a margin at the '
                               'operating point cannot be assessed in the check state, so the '
                               'window ends there'),
    'USED_UP_AMOUNT_NOT_KNOWN': ('w-bracket', 'amount not known', 'a margin is used up '
                                 'somewhere in a bracket: the re-solved state is past the limit '
                                 'by an amount the model does not give'),
    'NOT_ESTABLISHED': ('w-none', 'not established', 'the margins change within the steps of '
                        'the difference, or a state did not finish'),
    'ALREADY_OUTSIDE': ('w-out', 'others already outside', 'margins already outside at the '
                        'operating point; every window is among the other margins')}
_SC_WMARK = {'w-end': '<path d="M1 6h7" class="k3"/><path d="M9 1.5v9" class="k3"/>',
             'w-free': '<path d="M1 6h8.5" class="k3"/><path d="M8 3l3 3-3 3" class="k3"/>',
             'w-gap': '<path d="M1 6h2.5M5 6h2M8.5 6h2.5" class="k3"/>',
             'w-none': '<circle cx="6" cy="6" r="4.6" class="o d"/>',
             'w-bracket': '<path d="M1 6h4" class="k3"/><path d="M6 6h5" class="k3 dd"/>'
                          '<path d="M5.5 2.5v7M11 2.5v7" class="k2"/>',
             'w-out': '<rect x="1" y="1" width="10" height="10" rx="1.5"/>'
                      '<path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>'}
SC_END_WORDS = {'friction_held': 'friction held',
                'placeholder_law': 'friction from the tool\'s unfitted placeholder law',
                'load_sharing_law': 'friction from the load-sharing closure',
                'entered_law': 'friction from the law you entered'}     # SPEC25 package 1


SC_SETTING_SHORT = {'work_roll_camber': ('the work-roll camber', 'added, parabolic, on radius')}


def _sc_setting_name(s):
    """(short name, qualifier) of a setting for the windows table."""
    if s.get('name') in SC_SETTING_SHORT:
        return SC_SETTING_SHORT[s['name']]
    w = s.get('words') or s.get('name') or ''
    head, _, rest = w.partition(' (')
    return head, rest[:-1] if rest.endswith(')') else rest


def _sc_wchip(status):
    kind, words, _ = SC_WINDOW.get(status, ('w-none', _txt(status), ''))
    return (f'<span class="ws {kind}"><svg class="mk" viewBox="0 0 12 12" width="12" '
            f'height="12" aria-hidden="true">{_SC_WMARK[kind]}</svg>{_e(words)}</span>')


def _sc_set_unit(s):
    return 'K difference' if s.get('unit') == 'K' else (s.get('unit') or '')


def _sc_change(s, dx):
    """A change of a setting in its unit, with its share for a relative setting."""
    t = _q(dx, _sc_set_unit(s))
    if s.get('kind') == 'rel' and s.get('value'):
        t += f' ({_g3(100 * dx / abs(s["value"]))} %)'
    return t


def _sc_step(s):
    st, si = (s.get('steps') or [None])[0], (s.get('steps_si') or [None])[0]
    if si is None:
        return ''
    if s.get('kind') == 'rel' and st is not None:
        return f'+{_g3(100 * st)} % ({_q(si, _sc_set_unit(s))})'
    return '+' + _q(si, _sc_set_unit(s))


def _sc_bring_back(b, settings, names):
    s = settings.get(b.get('setting')) or {}
    verb = 'lowering' if b.get('direction') == 'lower' else 'raising'
    t = f'{verb} {s.get("words") or b.get("setting")} by about {_sc_change(s, b["change"])}'
    if b.get('estimate'):
        t += f' ({sc_plain(b["estimate"], names)})'
    t += ' brings it back (linear estimate, not checked)'
    e = b.get('ended_first_by')
    if e:
        t += f', but the same move first uses up {e["plain_name"][0].lower()}' \
             f'{e["plain_name"][1:]}'
    return t


def _sc_statement(ps, settings, names, rows):
    out = [f'<h4>On {_e(ps.get("pass_name") or ps.get("label"))}: what is already outside</h4>']
    items = []
    for a in ps.get('already_outside') or []:
        row = rows.get(a.get('class_id'))
        kind, words = sc_status_words(row) if row else ('outside', 'outside the limit')
        bb = a.get('brought_back_by') or []
        how = ('; '.join(_sc_bring_back(b, settings, names) for b in bb) if bb else
               'no setting of the list brings it back within its limit inside the range '
               'searched (linear estimates)')
        items.append(f'{_sc_chip(kind, words)} <b>{_e(a["plain_name"])}</b>: {_e(how)}.')
    out.append(_ul(items) if items else
               '<p>No margin against an entered or published limit is outside at the operating '
               'point.</p>')
    nc = ps.get('not_counted') or []
    if nc:
        out.append(f'<details><summary>Not counted in any window ({len(nc)}): not assessable at '
                   'the operating point</summary>'
                   + _ul([f'{_e(x["plain_name"])}: {_e(sc_plain(x["reason"], names))}'
                          for x in nc]) + '</details>')
    out.append('<details><summary>The full statement</summary>'
               f'<p>{_e(sc_plain(ps.get("sentence") or "", names))}</p></details>')
    return ''.join(out)


def _sc_cell_unit(sv, m):
    """The unit of a margin's cells (one unit per margin of a pass)."""
    for c in sv.get('cells') or []:
        if c.get('class_id') == m.get('class_id') and c.get('pass_label') == m.get('label'):
            return c.get('unit')
    return ''


SC_BAR_W, SC_BAR_H = 160, 14
SC_MOVE_W = 220


def sc_move_bar(c, cmax):
    """A bar of one margin change: to the right more room, to the left less; length in
    proportion to the largest change of the same margin (L17: drawn from the same value as its
    label). Returns '' for a zero change."""
    if not _ok(c) or not _ok(cmax) or cmax <= 0 or c == 0:
        return ''
    mid = SC_MOVE_W / 2
    ln = (mid - 4) * abs(c) / cmax
    x = mid if c > 0 else mid - ln
    cls = 'more' if c > 0 else 'less'
    return (f'<svg class="mbar" viewBox="0 0 {SC_MOVE_W} {SC_BAR_H}" width="{SC_MOVE_W}" '
            f'height="{SC_BAR_H}" role="img" aria-label="{cls} room">'
            f'<rect class="{cls}" x="{x:.1f}" y="2" width="{ln:.1f}" height="{SC_BAR_H - 4}" '
            f'data-change="{c!r}"/><path class="axis0" d="M{mid} 0V{SC_BAR_H}"/></svg>')


def _sc_moves(sv, sc, r, rows_by_label):
    """"What moves it": per group of limits one table; per margin at risk a header row (status,
    name, margin), one row per setting that moves it most (step, effect, bar) and one line on
    the settings with no link or no effect; the full sentences collapsed below."""
    moves = sv.get('moves') or []
    if not moves:
        return ''
    out = ['<h4>What moves it</h4><p class="note">Per margin at risk, the settings that move it '
           'most, each for the smaller step of the run with the other settings held. A bar to '
           'the right gives more room to the limit, to the left less; bars compare the settings '
           'of one margin.</p>']
    settings_by = {p['label']: {s['name']: s for s in p.get('settings') or []}
                   for p in sv.get('passes') or []}
    groups = (('entered_or_published', 'Against entered or published limits'),
              ('computed_by_the_tool', 'Beside, against a limit the tool computes itself'))
    full = []
    for g, title in groups:
        ms = [m for m in moves if m.get('group') == g]
        if not ms:
            continue
        trs = [f'<tr class="grp"><th colspan="3" scope="rowgroup">{_e(title)}</th></tr>']
        for m in ms:
            names = _sc_names(sc, m.get('label'), r)
            row = rows_by_label.get(m.get('label'), {}).get(m.get('class_id'))
            kind, words = sc_status_words(row) if row else ('no_comparison', '')
            settings = settings_by.get(m.get('label'), {})
            mm = m.get('moved_most_by') or []
            cmax = max([abs(x['change_per_step']) for x in mm
                        if _ok(x.get('change_per_step'))] or [0])
            marg = _sc_margin(row) if row else ''
            trs.append(f'<tr class="mvh"><th colspan="3" scope="rowgroup">'
                       f'{_sc_chip(kind, words)} {_e(m.get("plain_name"))} on '
                       f'{_e(m.get("pass_name") or "")}'
                       + (f'<span class="cond">{_e(marg)}</span>' if marg else '')
                       + '</th></tr>')
            for x in mm:
                s = settings.get(x.get('setting')) or {}
                c = x.get('change_per_step')
                u = _sc_cell_unit(sv, m) or _sc_diff_unit((row or {}).get('value_unit'))
                sub = [sc_plain(x['estimate'], names)] if x.get('estimate') else []
                if x.get('end'):
                    sub.append(SC_END_WORDS.get(x['end'], x['end']))
                sub.append(SENS_CELL_WORDS.get(x.get('status'), _txt(x.get('status'))))
                eff = ('more room' if _ok(c) and c > 0 else 'less room') + (
                    f': {_q(abs(c), u)}' if _ok(c) else '')
                trs.append(f'<tr><td><b>{_e(s.get("words") or x.get("setting"))}</b> '
                           f'{_e(_sc_step(s))}<span class="cond">{_e("; ".join(sub))}</span>'
                           f'</td><td>{_e(eff)}</td><td class="bc">{sc_move_bar(c, cmax)}</td>'
                           '</tr>')
            if not mm:
                trs.append('<tr><td colspan="3">No setting of the list moves it.</td></tr>')
            gap = []
            for key, what in (('not_linked_in_the_model', 'no link in the model (a gap of the '
                               'model that says nothing about the mill)'),
                              ('no_effect_at_this_point', 'no effect at this point (below what '
                               'the model resolves)')):
                ks = m.get(key) or []
                if ks:
                    gap.append(f'{what}: ' + ', '.join(settings.get(k, {}).get('words', k)
                                                      for k in ks))
            if gap:
                trs.append(f'<tr class="gapr"><td colspan="3"><span class="cond">'
                           f'{_e("; ".join(gap))}.</span></td></tr>')
            full.append(_e(sc_plain(m.get('sentence') or '', names)))
        out.append('<div class="scroll"><table class="mvt"><colgroup><col class="m1"><col '
                   'class="m2"><col class="m3"></colgroup><thead><tr><th scope="col">setting '
                   'and step</th><th scope="col">effect on the margin</th><th scope="col">'
                   'less room · more room</th></tr></thead><tbody>' + ''.join(trs)
                   + '</tbody></table></div>')
    out.append(f'<details><summary>The full sentence for each margin ({len(full)})</summary>'
               + _ul(full) + '</details>')
    return ''.join(out)


def sc_window_extent(w, s):
    """What a window's bar may show in one direction, from the window alone (L17): (kind, near,
    far) in the setting's own unit as changes from the operating point. ``kind`` is 'free' (no
    margin used up to the range end: near = far = the range end), 'end' (a margin used up at
    the linear change), 'bracket' (used up between near and far, the amount not known) or
    None (nothing to draw)."""
    st = w.get('window_status')
    v = w.get('value')
    rng = w.get('range') or [None, None]
    if st == 'NO_MARGIN_USED_UP_IN_RANGE' and _ok(v):
        end = rng[1] if w.get('direction') == 'raise' else rng[0]
        if _ok(end):
            d = abs(end - v)
            return 'free', d, d
    if st in ('CONFIRMED', 'LINEAR_ESTIMATE_ONLY') and _ok(w.get('linear_change')):
        return 'end', abs(w['linear_change']), abs(w['linear_change'])
    if st == 'USED_UP_AMOUNT_NOT_KNOWN':
        b = (w.get('check') or {}).get('between') or []
        if len(b) == 2 and _ok(b[0]) and _ok(b[1]):
            return 'bracket', abs(b[0]), abs(b[1])
    return None, None, None


def sc_window_bar(ws, s):
    """The range bar of one setting at one end: the range searched (track), the operating
    point (tick) and, per direction, only what the window holds (sc_window_extent)."""
    v = s.get('value')
    rng = s.get('range') or []
    if not (_ok(v) and len(rng) == 2 and _ok(rng[0]) and _ok(rng[1])):
        return ''
    pts = [rng[0], rng[1], v]
    segs = []
    for w in ws:
        kind, near, far = sc_window_extent(w, s)
        if kind is None:
            continue
        sgn = 1 if w.get('direction') == 'raise' else -1
        segs.append((kind, sgn, near, far, w.get('direction')))
        pts += [v + sgn * near, v + sgn * far]
    lo, hi = min(pts), max(pts)
    if hi <= lo:
        return ''
    x0, x1 = 6.0, SC_BAR_W - 6.0

    def x(t):
        return x0 + (x1 - x0) * (t - lo) / (hi - lo)
    out = [f'<svg class="wbar" viewBox="0 0 {SC_BAR_W} 22" width="{SC_BAR_W}" height="22" '
           'role="img" aria-label="range searched and the window each way">',
           f'<rect class="track" x="{x(rng[0]):.1f}" y="9" width="{x(rng[1]) - x(rng[0]):.1f}" '
           'height="4"/>']
    for kind, sgn, near, far, d in segs:
        a, b = sorted((x(v), x(v + sgn * near)))
        out.append(f'<rect class="seg {kind}" x="{a:.1f}" y="7" width="{max(b - a, 0):.1f}" '
                   f'height="8" data-dir="{d}" data-kind="{kind}" data-to="{near!r}"/>')
        if kind == 'bracket' and far > near:
            a2, b2 = sorted((x(v + sgn * near), x(v + sgn * far)))
            out.append(f'<rect class="seg bracket2" x="{a2:.1f}" y="7" width="{b2 - a2:.1f}" '
                       f'height="8" data-dir="{d}" data-kind="bracket_unknown" '
                       f'data-to="{far!r}"/>')
        if kind == 'end':
            xe = x(v + sgn * near)
            out.append(f'<path class="stop" d="M{xe:.1f} 3V19" data-dir="{d}"/>')
    out.append(f'<path class="now" d="M{x(v):.1f} 2V20"/></svg>')
    return ''.join(out)


def _sc_amount(w, s, names):
    st = w.get('window_status')
    rng = w.get('range') or [None, None]
    if st == 'NO_LINK_IN_MODEL':
        return 'no window: a gap of the model'
    if st in ('NOT_ESTABLISHED', 'CHECK_STATE_LOST_A_ROW'):
        return 'not established'
    if st == 'NO_MARGIN_USED_UP_IN_RANGE':
        end = rng[1] if w.get('direction') == 'raise' else rng[0]
        return f'to the range end, {_q(end, s.get("unit"))}' if _ok(end) else \
            'to the range end'
    if st in ('CONFIRMED', 'LINEAR_ESTIMATE_ONLY') and _ok(w.get('linear_change')):
        if w['linear_change'] == 0:
            return 'none: a margin is at its limit'
        # a check state with another estimate past its limit already: used up at or before
        t = ('at or before about ' if (w.get('check') or {}).get('beyond') else 'about ') + \
            _sc_change(s, w['linear_change'])
        other = [x for x in w.get('ending_estimates') or []
                 if x.get('estimate') != (w.get('ending') or {}).get('estimate')
                 and _ok(x.get('linear_change'))]
        if other:
            t += '; ' + ', '.join(_sc_change(s, x['linear_change']) for x in other) + \
                ' by the other estimate'
        return t
    if st == 'USED_UP_AMOUNT_NOT_KNOWN':
        b = (w.get('check') or {}).get('between') or []
        if len(b) == 2 and _ok(b[0]) and _ok(b[1]):
            return (f'between about {_sc_change(s, b[0])} and {_sc_change(s, b[1])}'
                    if b[0] > 0 else f'at or before {_sc_change(s, b[1])}')
    return 'not established'


def _sc_short_name(name):
    """A row's plain name without its bracket ('Herringbone (pass reduction ...)' ->
    'Herringbone'); the windows table gives the full name in its sentences."""
    return (name or '').split(' (')[0]


def _sc_ends_it(w, names):
    st = w.get('window_status')
    e = w.get('ending') or {}

    def nm(x):
        return _sc_short_name(x['plain_name']) + (f' ({sc_plain(x["estimate"], names)})'
                                                  if x.get('estimate') else '')
    t = ''
    if st == 'NO_MARGIN_USED_UP_IN_RANGE':
        t = 'nothing in the range searched'
    elif st == 'NO_LINK_IN_MODEL':
        t = 'no link from this setting to a margin'
    elif st == 'USED_UP_AMOUNT_NOT_KNOWN':
        ck = w.get('check') or {}
        rows = ck.get('used_up_rows') or ck.get('beyond') or []
        seen = []
        for x in rows:
            if _sc_short_name(x['plain_name']) not in seen:
                seen.append(_sc_short_name(x['plain_name']))
        t = '; '.join(seen)
    elif st == 'CHECK_STATE_LOST_A_ROW':
        lost = (w.get('check') or {}).get('lost') or []
        t = 'a row lost in the check state: ' + '; '.join(
            sorted(set(_sc_short_name(x['plain_name']) for x in lost)))
    elif e:
        t = nm(e)
    b = w.get('beside')
    if b and b.get('within_range') and _ok(b.get('linear_change')):
        og = SC_ORIGIN_WORDS.get(b.get('limit_origin'), '')
        what = 'a threshold the tool sets' if og.startswith('threshold') else \
            'a limit the tool computes'
        t += f'{"; " if t else ""}beside, against {what}: {_sc_short_name(b["plain_name"])}'
    return t


def _sc_windows(sv, sc, r):
    wins = sv.get('windows') or []
    if not wins:
        return ''
    out = ['<h4>How far each setting can go</h4>']
    for p in sv.get('passes') or []:
        label = p['label']
        names = _sc_names(sc, label, r)
        ws_p = [w for w in wins if w.get('label') == label]
        if not ws_p:
            continue
        outside = []
        for w in ws_p:
            for a in w.get('already_outside') or []:
                if a['plain_name'] not in outside:
                    outside.append(a['plain_name'])
        if outside:
            out.append(f'<p class="wout">{_sc_wchip("ALREADY_OUTSIDE")} On '
                       f'{_e(p.get("pass_name") or label)}, already outside at the operating '
                       f'point: {_e("; ".join(outside))}. Every window below is among the other '
                       'margins, ended only by a margin against an entered or published limit.'
                       '</p>')
        body = []
        for s in p.get('settings') or []:
            ends = s.get('ends') or [None]
            short, qual = _sc_setting_name(s)
            name = _e(short) + (f'<span class="cond">{_e(qual)}</span>' if qual else '')
            now = _e(_q(s.get('value'), s.get('unit'))) if s.get('value') is not None else ''
            if len(ends) > 1:
                body.append(f'<tr class="set2"><th scope="row">{name}</th><td>{now}</td>'
                            '<td colspan="5"><span class="cond">two ends, one row each: the '
                            'tool\'s two assumptions on friction (see “Friction ends” above)</span>'
                            '</td></tr>')
            for end in ends:
                ws = [w for w in ws_p if w.get('setting') == s['name']
                      and (end is None or w.get('end') == end)]
                up = next((w for w in ws if w.get('direction') == 'raise'), None)
                dn = next((w for w in ws if w.get('direction') == 'lower'), None)
                if up is None and dn is None:
                    continue
                cells = []
                for w in (dn, up):
                    cells.append(_e(_sc_amount(w, s, names)) if w else '')
                why = []
                stat = []
                pair = [('↓', dn), ('↑', up)]
                same = (dn is not None and up is not None
                        and _sc_ends_it(dn, names) == _sc_ends_it(up, names))
                for arrow, w in ([('↕', dn)] if same else pair):
                    if w is not None and _sc_ends_it(w, names):
                        why.append(f'<span class="dir">{arrow}</span> '
                                   f'{_e(_sc_ends_it(w, names))}')
                same = (dn is not None and up is not None
                        and dn.get('window_status') == up.get('window_status')
                        and bool(dn.get('only_no_effect')) == bool(up.get('only_no_effect')))
                for arrow, w in ([('↕', dn)] if same else pair):
                    if w is None:
                        continue
                    stat.append(f'<span class="wsl"><span class="dir">{arrow}</span> '
                                + _sc_wchip(w.get('window_status')) + '</span>'
                                + ('<span class="cond">the change is below what the model '
                                   'resolves</span>' if w.get('only_no_effect') else ''))
                first = (f'<th scope="row" class="endn">{_e(SC_END_WORDS.get(end, end))}</th>'
                         '<td></td>' if len(ends) > 1 else
                         f'<th scope="row">{name}</th><td>{now}</td>')
                bar = sc_window_bar([x for x in (dn, up) if x], s)
                body.append(f'<tr>{first}<td class="bc">{bar}</td><td>{cells[0]}</td>'
                            f'<td>{cells[1]}</td><td>{"<br>".join(why)}</td>'
                            f'<td>{"<br>".join(stat)}</td></tr>')
        out.append('<div class="scroll"><table class="wt"><colgroup><col class="w1"><col '
                   'class="w2"><col class="w3"><col class="w4"><col class="w4"><col class="w6">'
                   '<col class="w7"></colgroup><thead><tr><th scope="col">setting'
                   '</th><th scope="col">now</th><th scope="col">range searched</th>'
                   '<th scope="col">how far down</th><th scope="col">how far up</th>'
                   '<th scope="col">what ends it</th><th scope="col">status</th></tr></thead>'
                   f'<tbody>{"".join(body)}</tbody></table></div>')
    out.append('<ul class="wlg">' + ''.join(
        f'<li>{_sc_wchip(k)} {_e(v[2])}.</li>' for k, v in SC_WINDOW.items()) + '</ul>')
    out.append('<p class="note">The bar: the range searched (grey), the operating point (black '
               'tick) and, each way, only what the run holds: solid to where a margin is used up '
               '(end mark), solid to the end of the range when no margin is used up there, '
               'light where it is used up by an amount not known; nothing is drawn where there '
               'is no window. One setting at a time, the others held.</p>')
    return ''.join(out)


def _sc_matrix(sv, sc, r):
    cells = sv.get('cells') or []
    if not cells:
        return ''
    out = []
    for p in sv.get('passes') or []:
        label = p['label']
        names = _sc_names(sc, label, r)
        sets = [s['name'] for s in p.get('settings') or []]
        swords = {s['name']: s.get('words') or s['name'] for s in p.get('settings') or []}
        rows = {}
        for c in cells:
            if c.get('pass_label') != label:
                continue
            k = (c.get('class_id'), c.get('estimate'), c.get('plain_name'))
            rows.setdefault(k, {}).setdefault(c.get('setting'), []).append(c)
        trs = []
        for (cid, est, pn), by in rows.items():
            tds = []
            for sname in sets:
                cs = by.get(sname) or []
                parts = []
                for c in cs:
                    lead = (SC_END_WORDS.get(c['end'], c['end']) + ': '
                            if c.get('end') and len(cs) > 1 else '')
                    if c.get('status') in ('LINEAR', 'NONLINEAR') and \
                            _ok((c.get('change_per_step') or [None])[0]):
                        v = c['change_per_step'][0]
                        parts.append(lead + ('+' if v > 0 else '−') + _q(abs(v), c.get('unit')))
                    else:
                        parts.append(lead + SENS_CELL_WORDS.get(c.get('status'),
                                                                _txt(c.get('status'))))
                tds.append('<td>' + '<br>'.join(_e(x) for x in parts) + '</td>')
            rn = pn + (f' ({sc_plain(est, names)})' if est else '')
            trs.append(f'<tr><th scope="row">{_e(rn)}</th>{"".join(tds)}</tr>')
        head = ''.join(f'<th scope="col">{_e(swords[s])}</th>' for s in sets)
        out.append(f'<p class="sub">{_e(p.get("pass_name") or label)}: change of each margin, '
                   'in its own unit, for the smaller step of each setting (+ more room, − less '
                   'room).</p><div class="scroll"><table class="mx"><thead><tr><th scope="col">'
                   f'margin</th>{head}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
    return ('<details><summary>Every cell: each margin against each setting</summary>'
            + ''.join(out) + '</details>')


def _sensitivity_block(sv, sc=None, r=None):
    """SPEC24 packages 7, 8 and 9: Part B of the set-up check (nothing when it was not run):
    per pass the statement, the note on the friction ends above anything that shows an end,
    what moves each margin at risk (with bars), the windows as one table with a range bar,
    the full sentences and the cells collapsed."""
    if not isinstance(sv, dict) or sv.get('not_supplied'):
        return ''
    sc = sc or {}
    out = ['<h3>Part B: what moves it, and how far a setting can go</h3>']
    if _bad(sv):
        return out[0] + _state_p(_bad(sv))
    pn = ', '.join(p.get('pass_name') or p['label'] for p in sv.get('passes') or [])
    out.append(f'<p>From {_e(sv.get("state_count", ""))} re-solved states of {_e(pn)}, one '
               'setting at a time with the others held; a window is a linear estimate checked '
               'by one re-solved state.</p>')
    rows_by_label = {p['label']: {x['class_id']: x for x in p.get('rows') or []}
                     for p in sc.get('passes') or []}
    settings_by = {p['label']: {s['name']: s for s in p.get('settings') or []}
                   for p in sv.get('passes') or []}
    for ps in sv.get('pass_statements') or []:
        names = _sc_names(sc, ps.get('label'), r)
        out.append(_sc_statement(ps, settings_by.get(ps.get('label'), {}), names,
                                 rows_by_label.get(ps.get('label'), {})))
        fe = ps.get('friction_ends') or {}
        if fe.get('sentence'):
            out.append(f'<div class="ends"><p><strong>Friction ends.</strong> '
                       f'{_e(sc_plain(fe["sentence"], names))}</p></div>')
    out.append(_sc_moves(sv, sc, r, rows_by_label))
    out.append(_sc_windows(sv, sc, r))
    names = _sc_names(sc, (sc.get('route') or {}).get('case_pass_label'), r)
    full = [_e(sc_plain(w['sentence'], _sc_names(sc, w.get('label'), r)))
            for w in sv.get('setting_windows') or []]
    terms = sv.get('speed_terms') or {}          # SPEC24 package 8
    full += [_e(sc_plain(t['sentence'], names)) for t in terms.values()]
    if full:
        out.append(f'<details><summary>The full sentence for each setting ({len(full)})'
                   '</summary>' + _ul(full) + '</details>')
    out.append(_sc_matrix(sv, sc, r))
    counts = sv.get('margin_cell_counts') or {}
    out.append('<details class="how"><summary>How Part B was made, and its limits</summary>'
               '<p>Margin cells by status: ' + _e('; '.join(
                   f'{SENS_CELL_WORDS.get(k, _txt(k))} {v}' for k, v in sorted(counts.items())))
               + '.</p>' + _ul([_e(sc_plain(t, names)) for t in sv.get('limitations') or []])
               + '</details>')
    return ''.join(out)


def _thermal_block(r):
    """SPEC14 Part 2: process temperatures against the literature (and the sensitivity)."""
    tc = r.get('thermal_check')
    head = '<section><h2>Process temperatures</h2>'
    if not isinstance(tc, dict):
        return ''
    if tc.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(tc.get('error'))) + '</section>'
    if tc.get('not_supplied'):
        return head + _state_p('not supplied: ' + str(tc.get('reason'))) + '</section>'
    cols = ['item', 'value', 'published', 'verdict', 'sources', 'read status', 'note']
    out = [head, f'<p>{_e(tc.get("note"))} ' + _e(' '.join(tc.get('texts') or [])) + '</p>',
           '<h3>Case inputs against the literature</h3>',
           _table(cols, _tc_rows(tc.get('inputs') or []), 'wrapall')]
    sp = next((f for f in tc.get('inputs') or []
               if f.get('item') == 'spray_heat_transfer_coefficient'
               and f.get('basis_comparable')), None)
    if sp is not None:
        # SPEC17 A5 / X3: the bases of the model and published coefficients
        line = ('The model\'s spray coefficient is an average around the roll. The published '
                '2.5-4.3 kW/m²K is an average over the roll-wall patch of one cooling zone '
                '[SN14]. The two are not on the same basis and are not comparable')
        if _ok(sp.get('footprint_equivalent_w_m2k')):
            line += (f'; with a wetted arc of {_f(math.degrees(sp["spray_wetted_arc_rad"]))} '
                     f'degrees the model value corresponds to '
                     f'{_f(sp["footprint_equivalent_w_m2k"], 1e-3, 4)} kW/m²K inside the jet '
                     'zone')
        out.append(f'<p class="note">{_e(line)}.</p>')
        pb = sp.get('plausibility_band')       # SPEC29 package 17: reference bands
        if isinstance(pb, dict) and pb.get('sentence'):
            out.append(f'<p class="note">{_e(pb["sentence"])}</p>')
    lim = tc.get('coil_limits_c') or {}
    out.append('<h3>Modelled outputs against the literature</h3>')
    if tc.get('battery_coil_limits_apply'):
        out.append(f'<p>Battery-foil coil limits [PT-T1, PT-T2]: ≤{_f(lim.get("entering_final_pass"))} °C '
                   f'entering the final pass, ≤{_f(lim.get("leaving_final_pass"))} °C leaving it; '
                   f'above {_f(lim.get("elongation_decay_above"))} °C elongation decays for '
                   'weeks.</p>')
    temps = tc.get('strip_exit_temperatures') or []
    if tc.get('operating_pass_note'):
        out.append(f'<p class="warn">{_e(tc["operating_pass_note"])}</p>')
    if temps:
        for f in temps:
            f.setdefault('label', f.get('item'))
        out.append(_table(['pass (strip exit, modelled)', 'value', 'limit', 'verdict',
                           'sources', 'read status', 'note'], _tc_rows(temps, 'label'),
                          'wrapall'))
    out.append(_table(cols, _tc_rows(tc.get('outputs') or []), 'wrapall'))
    g = tc.get('growth') or {}
    if g.get('text'):
        out.append(f'<p>{_e(g["text"])}</p>')
    pr = tc.get('property_risk')
    if pr:
        out.append(f'<p><strong>Property risk (literature, not a model):</strong> passes '
                   f'{_e(", ".join(pr["passes"]))}. {_e(pr["literature_statement"])} '
                   f'[{_e(", ".join(pr["sources"]))}] {_e(pr["note"])}</p>')
    q = tc.get('quarter_barrel_note')
    if q:
        out.append(f'<p class="note">{_e(q["text"])}</p>')
    fl = tc.get('fire_limits')
    if isinstance(fl, dict):
        # SPEC17 A10: rule check against the user's limits only
        if fl.get('rows'):
            rows = [[_e(x.get('label') or x['item']), _f(x['value_k'] - 273.15, 1, 4),
                     _f(x['limit_k'] - 273.15, 1, 4), _f(x['margin_k'], 1, 3),
                     _txt(x['verdict']), _e(x['limit_basis'])] for x in fl['rows']]
            out.append('<h3>Fire limits</h3>'
                       + _table(['item', 'value [°C]', 'limit [°C]', 'margin [K]', 'verdict',
                                 'limit'], rows, 'wrapall')
                       + f'<p class="note">{_e(fl.get("note"))}</p>')
        else:
            out.append('<p class="note">Fire limits not checked: no flash point given.</p>')
    ts = _get(r, 'width', 'thermal_sensitivity')
    if isinstance(ts, dict) and ts.get('status') == 'EVALUATED':
        rows = []
        for x in ts.get('rows') or []:
            ev = (x.get('events') or [{}])[0] if x.get('events') else {}
            rows.append([_f(x.get('strip_heat_share'), 1, 2),
                         _f(x.get('spray_htc_w_m2k'), 1e-3, 3),
                         _um(x.get('stripe_peak_m')),
                         _e(_short(x.get('state_in_mill'))) if x.get('state_in_mill') else '–',
                         _f(x.get('ratio_stripe_to_in_mill_onset'), 1, 3),
                         _um(ev.get('peak_deviation_m')) if ev else '–',
                         _e(_short(ev.get('in_mill'))) if ev.get('in_mill') else '–',
                         _f(ev.get('visible_time_s'), 1, 3) if ev else '–'])
        out.append('<h3>Sensitivity of the stripe to the heat partition and the spray '
                   'coefficient</h3>'
                   f'<p class="note">{_e(ts.get("share_conversion"))}; {_e(ts.get("note"))} '
                   f'{_e(ts.get("linearity_note"))}. {_e(ts.get("spray_rows_note") or "")}'
                   + (f' {_e(ts["independent_sources_note"])}.'
                      if ts.get('independent_sources_note') else '') + '</p>'
                   + _table(['strip share', 'spray [kW/m²K]', 'stripe (radius)', 'in mill',
                             'stripe / in-mill onset', 'event peak', 'event in mill',
                             'event visible [s]'], rows, 'wrapall'))
        if ts.get('low_spray_words'):
            out.append(f'<p>{_e(ts["low_spray_words"])}</p>')
        if ts.get('per_pass_text'):
            out.append(f'<p>{_e(ts["per_pass_text"])}</p>')
        if ts.get('per_pass_onset_shape_basis'):
            out.append('<p class="note">The per-pass onsets are those of '
                       f'{_e(ts["per_pass_onset_shape_basis"])}.</p>')
        elif ts.get('per_pass_onsets_not_given_reason'):
            out.append('<p class="note">No per-pass onset or ratio: '
                       f'{_e(ts["per_pass_onsets_not_given_reason"])}.</p>')
    elif isinstance(ts, dict) and ts.get('status') == 'NOT_EVALUATED_SCALING_CHECK_FAILED':
        out.append('<h3>Sensitivity of the stripe to the heat partition and the spray '
                   f'coefficient</h3><p class="note">Not shown: {_e(ts.get("reason"))}.</p>')
    out.append('</section>')
    return ''.join(out)


# ------------------------------------------------------------------------------ shapemeter
def _shapemeter_chart(sm, prof, model):
    """Zone readings as bars, the fine model profile as a line, the threshold dashed."""
    zones = sm['zones']
    lay = sm['zone_layout']
    x0 = min(zones[0]['start_m'], lay['strip_start_m'])
    x1 = max(zones[-1]['end_m'], lay['strip_end_m'])
    thr = sm.get('threshold_i_units')
    vals = [v for v in prof['readings_i_units'] if _ok(v)] + [v for v in model['i_units']
                                                              if _ok(v)]
    if _ok(thr):
        vals += [thr, -thr]
    lo, hi = min(vals + [0.0]), max(vals + [0.0])
    pad = 0.08 * (hi - lo or 1.0)
    key = [('zone reading (would show)', '#93c5fd', '', 'square'),
           ('model profile (fine grid)', C_FB, '', 'thick')]
    if _ok(thr):
        key.append((f'threshold ±{_f(thr)} I', C_THR, '4 2', 'line'))
    key.append(('spray nozzle', '#6b7280', '', 'line'))
    key_parts, rows = _key2(key)
    top = 14 + 15 * rows + 10
    bot = top + 220
    height = bot + MB
    sx = _Axis(x0, x1, ML, W - MR)
    sy = _Axis(lo - pad, hi + pad, bot, top)
    p = [f'<svg viewBox="0 0 {W} {height}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="shapemeter zone readings"><title>What a shapemeter would '
         'show: zone readings of the steady model profile</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" fill="#fbfcfe" '
         'stroke="#9aa5b8"/>']
    for v in sy.ticks():
        p.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        p.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        p.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    y0 = sy(0.0)
    for z, rd in zip(zones, prof['readings_i_units']):
        if not _ok(rd):
            continue
        ya, yb = sorted((sy(rd), y0))
        p.append(f'<rect x="{sx(z["start_m"]) + 0.5:.1f}" y="{ya:.1f}" '
                 f'width="{max(sx(z["end_m"]) - sx(z["start_m"]) - 1, 0.5):.1f}" '
                 f'height="{max(yb - ya, 0.5):.1f}" fill="#93c5fd" stroke="#3b82f6" '
                 'stroke-width="0.6"/>')
    p.append(f'<polyline points="{_pts(model["z_m"], model["i_units"], sx, sy)}" fill="none" '
             f'stroke="{C_FB}" stroke-width="2.2"/>')
    if _ok(thr):
        for v in (thr, -thr):
            p.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                     f'stroke="{C_THR}" stroke-dasharray="4 2"/>')
    for x in sm.get('_nozzle_positions_m') or []:
        p.append(f'<line x1="{sx(x):.1f}" y1="{bot}" x2="{sx(x):.1f}" y2="{bot - 6}" '
                 'stroke="#6b7280"/>')
    cy = (top + bot) / 2
    p.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">flatness [I-units]</text>')
    p.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">position on the barrel [m]</text>')
    p += key_parts
    p.append('</svg>')
    return ''.join(p)


def _dilution_rows(dt):
    return [[_mm2(x['band_width_m'], 3), _f(x['tophat_centred'], 1, 4),
             _f(x['tophat_on_boundary'], 1, 4), _f(x['gaussian_centred'], 1, 4),
             _f(x['gaussian_on_boundary'], 1, 4)] for x in dt.get('rows') or []]


def _loop_chart(fc):
    h = fc.get('history') or {}
    t, y = h.get('time_s') or [], h.get('max_abs_residual_i_units') or []
    if len(t) < 2:
        return ''
    against = ' against the target' if fc.get('target') else ''            # issue 95
    key_parts, rows = _key2([(f'largest zone error{against} after the low-order part [I-units]',
                              C_FB, '', 'thick'), ('dead band', C_THR, '7 4', 'line')])
    top = 14 + 15 * rows + 10
    bot = top + 180
    sx = _Axis(0.0, t[-1], ML, W - MR)
    db = (fc.get('parameters') or {}).get('dead_band_i_units') or 0.0
    hi = max(max(y), db) * 1.08 or 1.0
    sy = _Axis(0.0, hi, bot, top)
    c = [f'<svg viewBox="0 0 {W} {bot + MB}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="largest zone error against time"><title>Largest zone error '
         'of the simulated loop</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" '
         'fill="#fbfcfe" stroke="#9aa5b8"/>']
    for v in sy.ticks():
        c.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        c.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    c.append(f'<polyline points="{_pts(t, y, sx, sy)}" fill="none" stroke="{C_FB}" '
             'stroke-width="2.4"/>')
    c.append(f'<line x1="{ML}" y1="{sy(db):.1f}" x2="{W - MR}" y2="{sy(db):.1f}" '
             f'stroke="{C_THR}" stroke-dasharray="7 4"/>')
    cy = (top + bot) / 2
    c.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">zone error [I-units]</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">time [s]</text>')
    c += key_parts
    c.append('</svg>')
    return _wide(''.join(c))


def _valve_map(fc):
    vm = fc.get('valve_map') or {}
    t, lv = vm.get('time_s') or [], vm.get('levels') or []
    if len(t) < 2 or not lv:
        return ''
    nk = len(lv[0])
    top, rowh = 20, 12
    bot = top + nk * rowh
    sx = _Axis(0.0, t[-1], ML, W - MR)
    c = [f'<svg viewBox="0 0 {W} {bot + MB}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="valve levels of the control zones against time"><title>'
         'Valve map: control zones against time, darker = more coolant</title>']
    dead = {x['control_zone']: x for x in fc.get('control_zones_without_authority') or []}
    for k in range(nk):
        y0 = top + k * rowh
        c.append(f'<text x="{ML - 6}" y="{y0 + rowh - 2}" text-anchor="end" class="tick">'
                 f'{k}{" (no authority)" if k in dead else ""}</text>')
        i = 0
        while i < len(t) - 1:                      # one rectangle per run of equal levels
            v = lv[i][k]
            j = i + 1
            while j < len(t) - 1 and lv[j][k] == v:
                j += 1
            shade = int(round(235 - 175 * v))
            wd = max(sx(t[j]) - sx(t[i]), 0.5)
            c.append(f'<rect x="{sx(t[i]):.1f}" y="{y0}" width="{wd:.1f}" '
                     f'height="{rowh - 1}" fill="rgb({shade},{shade},{min(255, shade + 20)})"/>')
            i = j
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">time [s]; rows: control zones; darker = valve more open</text>')
    c.append('</svg>')
    note = ''.join(f'<p class="note">Control zone {k}: no authority '
                   f'({_e(x["reason"])}, nozzles {_e(", ".join(str(i) for i in x["nozzle_indices"]))}'
                   '): held at its starting level, not a valve the loop chose to leave.</p>'
                   for k, x in sorted(dead.items()))
    return _wide(''.join(c)) + note


def _flatness_loop_block(r):
    """SPEC19 package 4: what such a flatness control loop would do (simulation; the tool's own
    control law). Nothing is rendered without width_model.flatness_control."""
    fc = _get(r, 'width', 'flatness_control')
    if not isinstance(fc, dict) or fc.get('not_supplied'):
        return ''
    out = ['<h3>What the flatness control would do</h3>']
    if _bad(fc):
        return out[0] + _state_p('Flatness loop ' + _bad(fc))
    su = fc.get('set_up') or {}
    num = su.get('numerics') or {}
    par = fc.get('parameters') or {}
    out.append(f'<p class="warn">{_e(fc.get("what_it_is"))}</p>')
    out.append(f'<p>{len(su.get("control_zones") or [])} control zones '
               f'({_e(su.get("control_zone_basis"))}), valve levels '
               f'{_e(", ".join(_f(v, 1, 3) for v in par.get("valve_levels") or []))}, minimum '
               f'on / off {_f(par.get("minimum_on_time_s"), 1, 3)} / '
               f'{_f(par.get("minimum_off_time_s"), 1, 3)} s, dead band '
               f'{_f(par.get("dead_band_i_units"), 1, 3)} I-units, control every '
               f'{_f(num.get("control_interval_s"), 1, 3)} s over {_f(fc.get("horizon_s"), 1, 4)} '
               f's. The loop reads: {_e(fc.get("reading_basis"))}. Source: '
               f'{_e(fc.get("provenance"))}.</p>')
    tgt = fc.get('target')
    if isinstance(tgt, dict):                                              # issue 95
        out.append(f'<p>The loop aims at your target ({_e(tgt.get("words"))}), so every zone '
                   'error here is against that target, not against a flat strip. '
                   f'{_e(tgt.get("split_sentence"))} Target per zone [I-units, + loose, - tight]: '
                   + _e(', '.join(_f(v, 1, 3) for v in tgt.get('i_units') or []))
                   + f'. Where it comes from: {_e(tgt.get("basis"))}.</p>')
    out.append(f'<p><strong>{_e(fc.get("status_sentence"))}</strong> Largest zone error '
               f'{_f(fc["initial"]["max_abs_residual_i_units"], 1, 3)} I-units at the start; in '
               'the last window '
               f'{_f(fc["last_window"]["max_abs_residual_i_units_lowest"], 1, 3)} to '
               f'{_f(fc["last_window"]["max_abs_residual_i_units_highest"], 1, 3)} I-units with '
               f'{_f(fc["last_window"]["valve_changes"])} valve changes.'
               + (f' {_e(fc["end_state_note"])}' if fc.get('end_state_note') else '') + '</p>')
    lc = fc.get('limit_cycle')
    if isinstance(lc, dict):
        out.append(f'<p>Repeating pattern (estimate): period about '
                   f'{_f(lc.get("period_estimate_s"), 1, 3)} s, amplitude about '
                   f'{_f(lc.get("amplitude_i_units"), 1, 3)} I-units; zones still switching: '
                   + _e(', '.join(str(k) for k in lc.get('zones_switching_in_last_window') or []))
                   + '.</p>')
    out.append(_loop_chart(fc))
    out.append(_valve_map(fc))
    rows = [[_f(o['zone']), _f(o.get('residual_start_i_units'), 1, 3),
             _f(o.get('residual_largest_i_units'), 1, 3), _f(o.get('residual_end_i_units'), 1, 3),
             _f(o.get('time_above_reporting_threshold_s'), 1, 4),
             _e(str(o.get('outcome') or 'no strip').lower())]
            for o in fc.get('zone_outcomes') or [] if o.get('outcome')]
    out.append('<p>Per shapemeter zone (after the low-order part; "made" = a band the switching '
               'itself would make, above the reporting threshold for more than 20 s, which a '
               'shapemeter would show):</p>'
               + _table(['zone', 'at the start [I]', 'largest [I]', 'at the end [I]',
                         'time above 2 I-units [s]', 'could the control'], rows))
    ev = fc.get('predicted_events') or []
    if ev:
        erows = [[_f(e['start_s'], 1, 4), _f(e['duration_s'], 1, 4) if e['duration_s'] is not None
                  else 'open at the end', _e(', '.join(str(i) for i in e['nozzle_indices'])),
                  _f(e['level'], 1, 3), _f(e['changes'])] for e in ev[:10]]
        out.append(f'<p>Predicted valve events (first {len(erows)} of '
                   f'{_f(fc.get("predicted_event_count"))}; {_e(fc.get("predicted_events_note"))}'
                   '):</p>' + _table(['start [s]', 'duration [s]', 'nozzles', 'mean valve level',
                                      'valve changes'], erows))
    lo = fc.get('low_order') or {}
    out.append('<p class="warn">Low-order part'
               + (' (against the target)' if isinstance(tgt, dict) else '')
               + ' at the end: edge minus centre '
               f'{_f(lo.get("edge_to_centre_i_units"), 1, 3)} I-units. '
               f'{_e(lo.get("sentence"))}'
               + (f' {_e(lo["low_order_with_bending"])}' if lo.get('low_order_with_bending')
                  else '') + '</p>')
    out.append(_loop_bending_block(fc.get('bending')))
    return ''.join(out)


def _v(v, scale=1.0, digits=4, missing='not formed'):
    """A number for the SPEC23 package 4 tables; a missing value in words, never n/a."""
    return _f(v, scale, digits) if _ok(v) else _e(missing)


TANGENT_WORDS = {'ABOVE_THRESHOLD': 'above the threshold: the bending result is indicative',
                 'WITHIN_THRESHOLD': 'within the threshold',
                 'NO_BENDING_CHANGE': 'no bending change: nothing to check',
                 'NOT_EVALUATED': 'not checked',
                 'NOT_AVAILABLE': 'not checked: the roll stack is not available',
                 'NOT_CONVERGED': 'not checked: the roll stack did not converge'}


def _loop_bending_block(b):
    """SPEC23 package 4: the bender as a computed actuator of the spray loop (only with
    ``bending_from_roll_stack``)."""
    if not isinstance(b, dict) or b.get('not_supplied') or b.get('status') == 'NOT_SUPPLIED':
        return ''
    out = ['<h4>The bender as a computed actuator</h4>',
           '<p>With this option the loop also moves the bender. Its effect on the shapemeter '
           'comes from the roll stack at the <strong>pointwise level</strong>, the level that '
           'drives the controller (one level must; the loop\'s spray readings use the pointwise '
           'transfer); the kernel level\'s effect is shown beside it and not used.</p>']
    if b.get('status') != 'ACTUATOR_ON':
        out.append(_state_p(b.get('sentence') or 'The loop ran without the bender.'))
        if b.get('influence_model_note'):                       # SPEC23 package 7
            out.append(f'<p class="note">{_e(b["influence_model_note"])}</p>')
        return ''.join(out)
    lo = b.get('low_order_left_to_bending_after_fit') or {}
    tc = b.get('tangent_check') or {}
    other = b.get('other_level') or {}
    rows = [['bending in use [kN per chock]', _v(b.get('bending_in_use_n_per_chock'), 1e-3)],
            ['bending range [kN per chock]',
             ' to '.join(_v(x, 1e-3) for x in b.get('bending_range_n_per_chock') or [])
             or 'not entered'],
            ['bending change at the start / at the end [kN per chock]',
             f'{_v(b.get("setting_start_n_per_chock"), 1e-3)} / '
             f'{_v(b.get("setting_end_n_per_chock"), 1e-3)}'],
            ['bending at the end [kN per chock]', _v(b.get('bending_end_n_per_chock'), 1e-3)],
            ['control steps with the bending at a range limit',
             _v(b.get('control_steps_at_range_limit'))]]
    for when in ('start', 'end'):
        r = lo.get(when) or {}
        bf, af = r.get('before_fit_i_units') or [], r.get('after_fit_i_units') or []
        rows.append([f'order-2 part at the {when}, before / after the bender [I-units]',
                     f'{_v(bf[2] if len(bf) > 2 else None, 1, 4)} / '
                     f'{_v(af[2] if len(af) > 2 else None, 1, 4)}'])
    if _ok(tc.get('miss_fraction')):
        rows.append(['straight-line effect against the recomputed rolls at the end bending: '
                     'order-2 change predicted / recomputed [I-units]',
                     f'{_v(tc.get("predicted_order2_change_i_units"), 1, 4)} / '
                     f'{_v(tc.get("re_solved_order2_change_i_units"), 1, 4)}'])
        rows.append(['largest zone miss of the straight-line effect',
                     f'{_f(tc["miss_fraction"], 100, 3, "%")} '
                     f'(threshold {_f(tc.get("threshold_fraction"), 100, 3, "%")})'])
        rows.append(['kiss force at the start / at the end bending [kN]',
                     f'{_v(tc.get("kiss_force_start_n"), 1e-3)} / '
                     f'{_v(tc.get("kiss_force_end_n"), 1e-3)}'])
    rows.append(['check against the recomputed rolls',
                 _e(TANGENT_WORDS.get(tc.get('status'), 'not checked'))])
    ratio = other.get('weighted_ratio_to_used')
    rows.append(['kernel level (beside, not used): its effect over the pointwise one',
                 _v(ratio, 1, 3, other.get('reason') or 'not formed')])
    out.append(_table(['quantity', 'value'], rows, 'num'))
    sent = [b.get('sentence'), b.get('range_limit_sentence'), b.get('kiss_onset_sentence'),
            tc.get('sentence'), b.get('influence_model_note')]
    out.append(_ul([_e(x) for x in sent if x]))
    out.append(f'<p class="warn">{_e(b.get("linearisation") or "")} The tilt is not '
               'modelled.</p>')
    return ''.join(out)


BESIDE_WORDS = {'COMPUTED': 'computed', 'OPEN_GAP': 'the gap stays open in the stack',
                'KISS_SET_CHANGED_WITHIN_STEP': 'computed over a changing contact',
                'NOT_FORMED': 'not formed', 'NOT_AVAILABLE': 'level not available'}


def _kiss_beside_block(wb):
    """SPEC23 package 4: the roll stack's kiss stiffness beside the foil gauge sensitivities
    (only with ``width_model.roll_stack``)."""
    if not isinstance(wb, dict) or wb.get('not_supplied') or wb.get('status') == 'NOT_SUPPLIED':
        return ''
    out = ['<h4>Kiss stiffness from the roll stack, beside</h4>']
    if wb.get('status') == 'NOT_ASSESSABLE':
        out.append(_state_p('Kiss stiffness from the roll stack: not assessable: '
                            + str(wb.get('reason') or 'the roll stack is not available')))
        return ''.join(out)
    entered = wb.get('compared_with') == 'entered'
    out.append('<p>The roll stack gives a stiffness of the work rolls touching outside the strip '
               'and the share of a load step that reaches the strip; the gauge sensitivities '
               'with it are shown here beside the ones above, which still use the '
               + ('entered value' if entered else 'value zero') + '. Both feedback levels are '
               'shown; neither is chosen.</p>')
    if wb.get('model_note'):                                     # SPEC23 package 7
        out.append(f'<p class="warn">{_e(wb["model_note"])}</p>')
    lv = wb.get('levels') or {}
    names = [n for n in ('pointwise', 'kernel') if n in lv]
    head = {'pointwise': 'pointwise level (published form)',
            'kernel': 'kernel level (second estimate)'}

    def sens(d, key, pkey):
        g = d.get('sensitivities')
        if not isinstance(g, dict):
            return 'not formed'
        return (f'{_v(g.get(key), 1, 4)} ({_v((g.get("percent") or {}).get(pkey), 1, 3)} % per '
                'MPa)')

    def ratio(d):
        if not entered:
            return 'no value entered: compared with zero'
        if d.get('ratio_status') == 'ENTERED_ZERO':
            return 'the entered value is zero'
        return _v(d.get('ratio_stack_to_entered'), 1, 3)
    rows = [['status'] + [_e(BESIDE_WORDS.get(lv[n].get('status'), 'not formed'))
                          for n in names],
            ['kiss stiffness against the mean gauge [N/m]']
            + [_v(lv[n].get('kiss_stiffness_n_m')) for n in names],
            ['kiss stiffness against the centre gauge [N/m]']
            + [_v(lv[n].get('kiss_stiffness_centre_gauge_n_m')) for n in names],
            ['share of a 1 % load step reaching the strip [%]']
            + [_v(lv[n].get('load_share_to_strip'), 100, 3) for n in names],
            ['factor on every sensitivity against the ones above']
            + [_v(lv[n].get('factor_against_main_sensitivities'), 1, 4) for n in names],
            ['dh/d(entry tension) [m/Pa]']
            + [sens(lv[n], 'dh_dentry_tension_m_per_pa', 'entry_tension_percent_per_mpa')
               for n in names],
            ['dh/d(exit tension) [m/Pa]']
            + [sens(lv[n], 'dh_dexit_tension_m_per_pa', 'exit_tension_percent_per_mpa')
               for n in names],
            ['stack value over the entered value'] + [ratio(lv[n]) for n in names]]
    out.append(_table(['quantity'] + [head[n] for n in names], rows, 'num'))
    out.append(_ul([_e(f'{head[n]}: {lv[n].get("sentence")}') for n in names
                    if lv[n].get('sentence')]))
    out.append(f'<p class="warn">{_e(wb.get("note"))}</p>')
    return ''.join(out)


STEP_COLOURS = {'roll_growth_only': C_FB, 'roll_growth_plus_strip_temperature': C_EVENT,
                'mechanical_net': C_THR, 'as_measured_hot': C_ACT}


def _step_test_block(r):
    """SPEC19 package 5: the zone step test emulation (only with width_model.zone_step_test)."""
    zt = _get(r, 'width', 'zone_step_test')
    if not isinstance(zt, dict) or zt.get('not_supplied'):
        return ''
    head = '<h3>A zone step test, emulated</h3>'
    if _bad(zt):
        return head + _state_p('Zone step test ' + _bad(zt))
    ser = {k: v for k, v in (zt.get('series') or {}).items()
           if isinstance(v, dict) and 'fits' in v}
    lines = []
    for name, v in ser.items():
        f = next((x for x in v['fits'] if x['window_s'] == 60.0), v['fits'][-1])
        lines.append((name, v, f))
    key_parts, rows = _key2([(n.replace('_', ' '), STEP_COLOURS.get(n, C_OBS), '', 'line')
                             for n, _, _ in lines] + [('first-order fit (60 s or the longest '
                                                       'window)', C_HEALTHY, '4 2', 'line')])
    top = 14 + 15 * rows + 10
    bot = top + 180
    t_end = max(v['time_s'][-1] for _, v, _ in lines)
    sx = _Axis(0.0, t_end, ML, W - MR)
    vals = [y for _, v, _ in lines for y in v['reading_i_units'] if _ok(y)] + [0.0]
    lo, hi = min(vals), max(vals)
    pad = 0.08 * (hi - lo or 1.0)
    sy = _Axis(lo - pad, hi + pad, bot, top)
    c = [f'<svg viewBox="0 0 {W} {bot + MB}" role="img" xmlns="http://www.w3.org/2000/svg" '
         'class="chart" aria-label="emulated zone step test"><title>Reading of the shapemeter '
         'zone after one spray zone is switched</title>',
         f'<rect x="{ML}" y="{top}" width="{W - ML - MR}" height="{bot - top}" '
         'fill="#fbfcfe" stroke="#9aa5b8"/>']
    for v in sy.ticks():
        c.append(f'<line x1="{ML}" y1="{sy(v):.1f}" x2="{W - MR}" y2="{sy(v):.1f}" '
                 'stroke="#d8dee8"/>')
        c.append(f'<text x="{ML - 6}" y="{sy(v) + 4:.1f}" text-anchor="end" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for v in sx.ticks():
        c.append(f'<text x="{sx(v):.1f}" y="{bot + 16}" text-anchor="middle" class="tick">'
                 f'{_e(_tick_label(v))}</text>')
    for name, v, f in lines:
        col = STEP_COLOURS.get(name, C_OBS)
        c.append(f'<polyline points="{_pts(v["time_s"], v["reading_i_units"], sx, sy)}" '
                 f'fill="none" stroke="{col}" stroke-width="2"/>')
        if f.get('time_constant_s'):
            ts_ = [x for x in v['time_s'] if x <= f['window_s'] + 1e-9]
            fit = [0.0 if x <= f['dead_time_s'] else f['gain_i_units'] * (
                1 - math.exp(-(x - f['dead_time_s']) / f['time_constant_s'])) for x in ts_]
            c.append(f'<polyline points="{_pts(ts_, fit, sx, sy)}" fill="none" stroke="{col}" '
                     'stroke-width="1.2" stroke-dasharray="4 2"/>')
    cy = (top + bot) / 2
    c.append(f'<text x="14" y="{cy:.1f}" text-anchor="middle" transform="rotate(-90 14 '
             f'{cy:.1f})" class="axis">zone reading [I-units]</text>')
    c.append(f'<text x="{(ML + W - MR) / 2:.1f}" y="{bot + 34}" text-anchor="middle" '
             'class="axis">time after the switch [s]</text>')
    c += key_parts
    c.append('</svg>')
    wins = zt.get('fit_windows_s') or []
    rows_t = []
    for name, v, _ in lines:
        rows_t.append([_e(v['meaning'])] + [
            (_f(f['time_constant_s'], 1, 3) + ' s' if f.get('time_constant_s') else
             _e(str(f.get('status')).lower().replace('_', ' '))) for f in v['fits']])
    return (head + f'<p>Nozzles {_e(", ".join(str(i) for i in zt["nozzle_indices"]))} to level '
            f'{_f(zt["level"], 1, 3)} for {_f(zt["hold_s"], 1, 4)} s, read at shapemeter zone '
            f'{_f(zt["shapemeter_zone_index"])}; transport delay '
            f'{_f(zt["transport_delay_s"], 1, 3)} s, display filter '
            f'{_f(zt["display_time_constant_s"], 1, 3)} s. Source: {_e(zt["provenance"])}.</p>'
            + _wide(''.join(c))
            + _table(['series', *[f'fitted constant, {_f(w_, 1, 4)} s test' for w_ in wins]],
                     rows_t, 'wrapall')
            + f'<p>{_e(zt.get("finding"))}</p>'
            + f'<p class="note">Time scales of this roll model: one revolution '
              f'{_f(_get(zt, "time_scales", "model_scales", "per_revolution_s"), 1, 3)} s, the '
              f'surface film {_f(_get(zt, "time_scales", "model_scales", "surface_film_s"), 1, 3)}'
              f' s, the roll body {_f(_get(zt, "time_scales", "model_scales", "bulk_s"), 1, 3)} '
              f's; {_e(_get(zt, "time_scales", "surface_path"))}.</p>')


def _measurement_section(r):
    """SPEC17 package 4: what a shapemeter would show (zone means of the model profile)."""
    m = r.get('measurement')
    if not isinstance(m, dict):
        return ''
    head = '<section><h2>What a shapemeter would show</h2>'
    if m.get('status') == 'FAILED':
        return head + _state_p('Failed: ' + str(m.get('error'))) + '</section>'
    sm = m.get('shapemeter') if not m.get('not_supplied') else None
    if not isinstance(sm, dict) or sm.get('not_supplied'):
        from .band_sensors import dilution
        d = dilution(0.020, 0.052)['tophat_centred']
        return (head + '<p>No shapemeter was described. Add measurement.shapemeter (zone width '
                'and count) to see what each zone would read; a band narrower than a zone is '
                f'diluted (a 20 mm band reads {100 * d:.0f} % of its peak as the mean of a '
                '52 mm zone).</p>' + _gauge_html(m) + '</section>')
    lay = sm.get('zone_layout') or {}
    zw = sm['zones'][0]['width_m'] if sm.get('zones') else None
    out = [head, f'<p>{_f(lay.get("zone_count"))} zones of {_mm2(zw, 3)} '
           f'({_f(lay.get("first_edge_m"), 1, 4)}-{_f(lay.get("last_edge_m"), 1, 4)} m on the '
           f'barrel; {_f(lay.get("covered_zone_count"))} zones over the strip). Source: '
           f'{_e(sm.get("provenance"))}. Each reading is the mean of the modelled flatness over '
           'the zone minus the mean over the zones; neighbour spreading '
           f'{_f(sm.get("neighbour_spreading_fraction"), 1, 3)} '
           f'({_e(sm.get("neighbour_spreading_basis"))}).</p>']
    if sm.get('status') == 'NOT_ASSESSABLE':
        out.append(_state_p('Not assessable: ' + str(sm.get('reason'))))
    profs = sm.get('profiles') or []
    steady = next((x for x in profs if x['name'] == 'steady'), None)
    model = _get(r, 'width', 'shape', 'steady')
    if steady is not None and isinstance(model, dict):
        lay_noz = []
        nm = sm.get('nozzle_map') or {}
        tsn = _get(r, 'width', 'thermal_steady', 'nozzle_positions_m') or []
        for z in nm.get('zones') or []:
            lay_noz += [tsn[i] for i in z['nozzle_indices'] if i < len(tsn)]
        view = dict(sm, _nozzle_positions_m=lay_noz)
        out.append(_shapemeter_chart(view, steady, {'z_m': model['z_m'],
                                                    'i_units': model['i_units_with_feedback']}))
    from . import band_width as bw
    loose = bw.loose_edge_target_of(r.get('inputs'))
    if loose is not None:                                                 # issue 95
        out.append('<p class="note">'
                   + _e(bw.LOOSE_TARGET_READINGS.format(words=bw.loose_edge_words(loose)))
                   + '</p>')
    thr = sm.get('threshold_i_units')
    if profs:
        out.append(f'<p class="note">Threshold {_f(thr)} I-units: '
                   f'{_e(sm.get("threshold_basis"))}.</p>')
    for pr in profs:
        if pr['bands']:
            rows = [[_f(b['peak_position_m'], 1, 4) + ' m', _f(b['peak_i_units'], 1, 4),
                     _mm2(b['half_peak_width_m'], 3), _f(b['zone_index']),
                     _f(b['zone_reading_i_units'], 1, 4), _f(b['reading_to_peak_ratio'], 1, 3),
                     _e(b['shows'] or 'n/a')] for b in pr['bands']]
            out.append(f'<h3>{_e(pr["label"])}</h3>'
                       + _table(['band (peak position)', 'model peak [I]', 'half-peak width',
                                 'zone', 'zone reading [I]', 'reading / peak', 'shapemeter'],
                                rows))
        else:
            out.append(f'<p><strong>{_e(pr["label"])}:</strong> profile peak '
                       f'{_f(pr["profile_max_abs_i_units"], 1, 4)} I-units; the largest zone '
                       f'reading is {_f(pr["max_abs_reading_i_units"], 1, 4)} I-units (zone '
                       f'{_f(pr["max_abs_zone_index"])}).</p>')
    dt = sm.get('dilution_table') or {}
    out.append('<h3>Dilution: zone reading of a band of peak 1 in a '
               f'{_mm2(dt.get("zone_width_m"), 3)} zone</h3>'
               + _table(['band width', 'top-hat, centred in a zone',
                                      'top-hat, on a zone boundary', 'Gaussian, centred',
                                      'Gaussian, on a boundary'], _dilution_rows(dt)))
    nm = sm.get('nozzle_map') or {}
    if nm and not nm.get('not_supplied'):
        out.append(f'<p>Nozzles per zone: {_f(nm.get("nozzles_per_zone_min"))} to '
                   f'{_f(nm.get("nozzles_per_zone_max"))}'
                   + (f'; zones without a nozzle: '
                      f'{_e(", ".join(str(j) for j in nm["zones_without_nozzle"]))}'
                      if nm.get('zones_without_nozzle') else '')
                   + f'. {_e(nm.get("statement"))}</p>')
    from .band_sensors import NO_CONTROLLER
    out.append(f'<p class="warn">{_e(NO_CONTROLLER)} The readings are zone means of a modelled '
               'stress, not a forecast of the operator\'s screen: a band below the threshold '
               'would probably not show, and it can still be on the strip.</p>')
    out.append(_flatness_loop_block(r))
    out.append(_step_test_block(r))
    out.append(_gauge_html(m))
    out.append('</section>')
    return ''.join(out)


def _gauge_html(m):
    """SPEC17 package 5: what the thickness gauge keeps of each mark pitch ('' without one)."""
    tg = m.get('thickness_gauge') if isinstance(m, dict) else None
    if not isinstance(tg, dict) or tg.get('not_supplied'):
        return ''
    if tg.get('status') == 'FAILED':
        return _state_p('Thickness gauge: failed: ' + str(tg.get('error')))
    rows = [[_e(x['source']), _mm2(x['pitch_m'], 4), _f(x['exit_speed_m_s'], 1, 4),
             _f(x['frequency_hz'], 1, 4), _f(x['spot_gain'], 1, 3),
             _f(x['time_constant_gain'], 1, 3), _f(x['combined_gain'], 1, 3),
             'n/a' if x['aliased'] is None else ('yes' if x['aliased'] else 'no'),
             'yes' if x['resolvable'] else 'no (keeps less than half)'] for x in tg['rows']]
    out = ['<h3>What the thickness gauge keeps</h3>',
           f'<p>Spot {_mm2(tg["spot_length_m"], 3)} along the strip, first-order time constant '
           f'{_f(tg["time_constant_s"], 1e3, 3)} ms (averaging length '
           f'{_mm2(tg["averaging_length_time_constant_m"], 3)} at the operating speed). Source: '
           f'{_e(tg["provenance"])}. The gauge keeps about the fraction below of a mark of '
           'that pitch (a spot average and a first-order lag only; real gauges have other '
           'filters).</p>']
    if rows:
        out.append(_table(['source', 'pitch', 'exit speed [m/s]', 'frequency [Hz]', 'spot',
                           'time constant', 'kept (combined)', 'aliased', 'resolvable'], rows))
    out.append('<p>' + _e(gauge_pitch_sentence(tg)) + '</p>')
    if tg.get('not_detected_note'):
        out.append(f'<p class="warn">{_e(tg["not_detected_note"])}</p>')
    if tg.get('bands_under_gauge') is not None:
        out.append('<p>Modelled lengthwise bands under the gauge: '
                   + (_e(', '.join(f'{_f(b["start_m"], 1, 4)}-{_f(b["end_m"], 1, 4)} m'
                                   for b in tg['bands_under_gauge']))
                      or 'none') + '.</p>')
    return ''.join(out)


# ------------------------------------------------------------------------------ family + layout
def _family_block(r):
    fs = r.get('family_summary') or {}
    counts = fs.get('not_contradicted_per_family') or {}
    obs = _get(r, 'inputs', 'observation') or {}
    seen = []
    if obs.get('orientation'):
        seen.append(f'orientation {_e(obs["orientation"])}')
    if obs.get('lengthwise_continuity'):
        seen.append(f'continuity {_e(obs["lengthwise_continuity"])}')
    pos = [x for x in obs.get('band_positions_across_width_m') or [] if _ok(x)]
    if pos:
        seen.append(f'positions {_e(", ".join(_f(x, 1, 4) for x in pos))} m across the width')
    if _ok(obs.get('intermittent_duration_s')):
        seen.append(f'short-lived bands last about {_f(obs["intermittent_duration_s"])} s')
    for k, label in (('worse_at_thinner_gauge', 'worse at thinner gauge'),
                     ('visible_only_after_tension_release',
                      'visible only after tension release'),
                     ('positions_repeat_across_coils', 'positions repeat across coils')):
        if obs.get(k) is not None:
            seen.append(f'{label}: {"yes" if obs[k] else "no"}')
    cnt = ', '.join(f'{_e(k)} {_f(v)}' for k, v in sorted(counts.items()))
    return ('<div class="family"><h2 style="margin-top:.2rem">Along or across the strip</h2>'
            f'<p>{_e(fs.get("text") or "No family summary in the result.")}</p>'
            f'<p>Observed family: <strong>{_txt(fs.get("observed_family"))}</strong>; '
            f'family of the leading hypothesis: <strong>{_txt(fs.get("leading_family"))}'
            f'</strong>. Not-contradicted hypotheses per family: {cnt or "n/a"}.</p>'
            + (f'<p class="note">Observed: {"; ".join(seen)}.</p>' if seen else '') + '</div>')


def _runners_up(r, family):
    hs = [h for h in r['hypotheses'] if h.get('family') == family
          and h['standing'] == 'CONSISTENT' and h['score'] > 0][:3]
    if not hs:
        return ''
    items = ''.join(f'<li>{_e(h["title"])} (<code>{_e(h["id"])}</code>): {_e(_reason(h))}</li>'
                    for h in hs)
    return (f'<p>Also consistent in the {_e(family)} family (no strong contradiction, lower '
            f'score):</p><ul>{items}</ul>')


# ------------------------------------------------------------------------------ phase-1 blocks
# issue 99: the first line of every report of the app: its name
NAME_LINE = (f'<p class="small-p"><strong>{_e(APP_NAME)}</strong> · {_e(APP_SUBTITLE)}</p>')


ABOUT_TITLE = 'About this report'


def _about(r, *lines):
    """Issue 88: the appendix that says what the result is in full: its status, the case, where
    the values come from, and the notes the result carries (plain sentences, then their codes)."""
    from . import band_plain as bpl
    from .report_front import entered_by_a_person, inputs_line
    # a run whose values a person entered is not labelled synthetic: the sentence above says what
    # the app knows of its values
    flags = [f for f in r.get('flags') or []
             if f != 'SYNTHETIC_INPUTS' or not entered_by_a_person(r)]
    notes = [n['text'] + (' ' + n['what_to_do'] if n['what_to_do'] else '')
             for n in bpl._flags_plain(r) if n['described']]
    provenance = r.get('provenance') or (r.get('inputs') or {}).get('provenance') or ''
    if entered_by_a_person(r):
        provenance = provenance.replace(': the case is synthetic.', '.')
    return (f'<section class="about"><h2>{ABOUT_TITLE}</h2>'
            f'<p>Case: <strong>{_e(r["case_name"])}</strong></p>'
            f'<p><strong>Not compared with plant data.</strong> '
            + ' '.join(lines) + f' Inputs: {_e(inputs_line(r))}</p>'
            f'<p class="small-p">Provenance: {_e(provenance)}</p>'
            + (f'<h3>Notes on this result ({len(notes)})</h3>' + _ul([_e(n) for n in notes])
               if notes else '')
            + f'<p class="note">Status in the result file: {_e(r["status"])}. Flags: '
            f'{_e(", ".join(flags) or "none")}</p></section>')


def _drawn_pair(r):
    """The set-up part: before the appendices, and in them."""
    x = _drawn('Set-up check', lambda: _setup_check_parts(r))
    return x if isinstance(x, tuple) else (x or '', '')


def _page(r, run, css, head_title, main, appendices):
    """The report: the first page that stands alone, what the page of the app shows first, then
    the appendices. The key at the end lists the source codes of all of it."""
    from . import report_front as front
    body, extra = ''.join(x for x in main if x), ''.join(x for x in appendices if x)
    extra = _drawn(front.ENTERED_TITLE, lambda: front.entered_appendix(r)) + extra
    codes = front.source_codes(body + extra)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{_e(head_title)}</title><style>{css}{front.PRINT_CSS}</style>'
            f'<style id="front-css">{front.CSS}</style></head><body>'
            + NAME_LINE + vparts.part(
                'The first page', lambda: front.first_page(r, codes, run),
                f'<h1>{_e(front.title(r))}</h1><p class="warn">'
                + _e(vparts.failed_text('The first page')) + '</p>')
            + f'<div class="report-body">{body}</div>'
            + f'<div class="appendices"><p class="small-p"><strong>Appendices</strong></p>{extra}'
            + front.sources_appendix(codes) + '</div></body></html>\n')


def _lead_block(r, extra=''):
    lead = [h for h in r['hypotheses'] if h['standing'] == 'CONSISTENT_LEADING']
    if lead:
        items = ''.join(f'<li><strong>{_e(h["title"])}</strong> (<code>{_e(h["id"])}</code>): '
                        f'{_e(_reason(h))}{_tie_break_p(h)}</li>' for h in lead)
        return (f'<div class="lead"><h2 style="margin-top:.2rem">The causes that fit best</h2>'
                f'<ul>{items}</ul>{extra}</div>')
    return ('<div class="lead"><h2 style="margin-top:.2rem">The causes that fit best</h2>'
            '<p>None: no hypothesis reaches a score of 3 without a strong contradiction. '
            f'Take the measurements below.</p>{extra}</div>')


_CITED = re.compile(r'\b(?:PT-T|BF-S)\d+\b')


def _read_as(text):
    """Issue 100: the sources a check cites with their read level, as the rows of the other
    tables give them ("PT-T1 EX"); '' for a check that cites none."""
    known = bprod.sources()
    ids = [i for i in dict.fromkeys(_CITED.findall(text)) if i in known]
    return ('<br><span class="small">Sources (read as): '
            + _e('; '.join(f'{i} {known[i].report_tag}' for i in ids)) + '</span>') if ids else ''


def _next_blocks(r):
    # issue 95: the separating check of each change named under "What changed before it
    # started" follows the engine's list (never a repeat); nothing is added without one
    more = bhist.checks(((r.get('inputs') or {}).get('observation') or {}),
                        r['recommended_next_measurements'])
    nm = ''.join(f'<li>{_e(x)}{_read_as(x)}</li>'
                 for x in list(r['recommended_next_measurements']) + more)
    return [f'<h2>What to check next</h2><p class="note">{_e(bfault.STANDSTILL_LINE)}</p>'
            f'<ol>{nm}</ol>']


def _history_block(r):
    """Issue 95: "What changed before it started" (published cases, not a model): one row per
    change ticked or history question answered yes, with its mechanism and sources; '' when
    nothing was named (every committed report)."""
    v = bhist.view((r.get('inputs') or {}).get('observation') or {})
    if v is None:
        return ''
    rows = ''.join(
        f'<tr><td>{_e(x["label"])}</td><td>{_e(x["defects"])}</td><td>{_e(x["mechanism"])}</td>'
        f'<td>{_e(x["check"])}</td><td>'
        + _e('; '.join(f'{s["id"]} {s["read"]}' for s in x['sources']))
        + (f'<br>{_e(x["note"])}' if x['note'] else '') + '</td></tr>' for x in v['rows'])
    return (f'<section><h2>{_e(v["title"])}</h2><p>{_e(v["lead"])}</p>'
            '<table><thead><tr><th>Named</th><th>Defects published for it</th>'
            '<th>Mechanism as published</th><th>The check that separates it</th>'
            f'<th>Sources (read as)</th></tr></thead><tbody>{rows}</tbody></table></section>')


def _key_numbers(r):
    p = r['inputs']['pass']
    # flow stress and friction may be replaced by computed values (effective_inputs); show the
    # value every section used, and the supplied one beside it when they differ
    used = r.get('effective_inputs', {}).get('pass', p)

    def used_value(key, unit=''):
        text = _n(used[key], unit=unit)
        if p[key] is None:        # SPEC26: a friction left empty for a logged roll force
            from .setup_check import route_friction_rows
            row = route_friction_rows(r).get(0)       # the record of the pass under study
            from . import band_process as bproc
            return (_e(bproc.friction_cell_words(row)) if row is not None
                    else text + ' (none entered)')
        if used[key] != p[key]:
            text += f' (computed; supplied {_n(p[key], unit=unit)})'
        return text
    rows = [['operating exit speed', _n(p['exit_speed_m_s'], unit='m/s')],
            ['pass gauge', f'{_mm(p["entry_thickness_m"])} -> {_mm(p["exit_thickness_m"])}'],
            ['mean flow stress used', used_value('mean_flow_stress_pa', 'Pa')],
            ['friction coefficient used', used_value('friction_coefficient')]]
    if r['bite']:
        b = r['bite']
        # foil_bite marks its bites source 'supplied'; name the model actually used
        src = ('experimental_mattress' if 'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL' in
               (b.get('flags') or []) else 'reduced_half_space'
               if 'BITE_FROM_REDUCED_HALF_SPACE_MODEL' in (b.get('flags') or [])
               else b['source'])
        rows += [['roll-gap model used', _txt(src)],
                 ['separating force', _n(b['separating_force_n'], unit='N')],
                 ['contact radius ratio R\'/R', _n(b['contact_radius_ratio'])],
                 ['forward slip', _n(b['forward_slip_fraction'])],
                 ['strip modulus Q_s', _n(b['strip_modulus_n_m'], unit='N/m')]]
    else:
        rows.append(['roll gap', f'Not assessed: {_e(r["bite_error"])}'])
    sm = r['stand_modes']
    rows += [['mill modulus K_mill', _n(sm['mill_modulus_n_m'], unit='N/m')],
             ['Q_s / K_mill', _n(sm['strip_to_mill_modulus_ratio'])]]
    for m in sm['structural_modes_for_catalogue']:
        rows.append([f'mode {_e(m["name"])} ({_e(m["family"])})',
                     _n(m['frequency_hz'], unit='Hz')])
    return '<h3>Main numbers of the roll-gap model</h3>' + _table(('quantity', 'value'), rows)


def _strip_section(r):
    sm2 = r['strip_map']
    if sm2.get('status') == 'FAILED':
        return ('<section><h2>What the model predicts on the strip</h2>'
                + _state_p('Failed: ' + str(sm2.get('error'))) + '</section>')
    ranged = bsig.strip_map_range(r)
    if ranged:
        return ('<section><h2>What the model predicts on the strip</h2>'
                '<p>Shaded: where the leading vibration-type hypothesis '
                f'(<code>{_e(sm2["hypothesis_id"])}</code>) puts its marks, each as a range; ticks '
                'below the strip at the observed pitch. Horizontal axis to scale.</p>'
                + _strip_map(r) + f'<p>{_e(ranged["caption"])}</p></section>')
    return ('<section><h2>What the model predicts on the strip</h2>'
            f'<p>Bands drawn at the predicted pitch of the leading vibration-type hypothesis '
            f'(<code>{_e(sm2["hypothesis_id"] or "none")}</code>); ticks below the strip at the '
            'observed pitch. Horizontal axis to scale.</p>' + _strip_map(r) + '</section>')


def _chatter_section(r):
    ch = r['chatter']
    if ch.get('status') == 'NOT_ASSESSABLE':
        return (f'<section><h2>Chatter: the speed where vibration starts to grow</h2><p>Not assessed: '
                f'{_e(ch["reason"])}</p></section>')
    wb, nb = ch['with_bite_damping'], ch['without_bite_damping']
    rows = []
    for label, d in ((f'beta = {_n(wb["bite_damping_transit_fraction"])}', wb),
                     ('beta = 0', nb)):
        rows.append([label, _n(d['critical_exit_speed_m_s'], unit='m/s'),
                     _txt(d['critical_status']), _n(d['speed_ratio'], 3),
                     _n(d['onset_frequency_hz'], unit='Hz'), _mm(d['onset_strip_pitch_m']),
                     _n(d['max_growth_rate_per_s'], unit='1/s'),
                     _n(d['stable_at_operating_speed'])])
    return ('<section><h2>Chatter: the speed where vibration starts to grow</h2>'
            '<p>Largest real part of the eigenvalues of the linear third-octave model versus '
            'exit speed. Positive = growing vibration. The bite-damping closure (fraction '
            'beta of the transit time) is a declared heuristic, so the beta = 0 curve is '
            'shown as the cautious bound.</p>'
            + (f'<p class="warn">{_e(ch["operating_speed_outside_scanned_range"]["note"])}. '
               'Here "stable over scanned range" does not mean stable at the operating speed: '
               'read the last column.</p>'
               if ch.get('operating_speed_outside_scanned_range') else '')
            + _growth_chart(r)
            + _table(('closure', 'critical exit speed', 'status', 'operating / critical',
                      'onset frequency', 'onset pitch', 'growth at operating speed',
                      'stable at operating speed'), rows, 'num') + '</section>')


def _schedule_section(r):
    sw = r['schedule_sweep']
    if not sw:
        return '<section><h2>The chatter check for every pass of the route</h2><p>No schedule supplied.</p></section>'
    rows = []
    for x in sw['rows']:
        if 'rejected' in x:
            rows.append([_e(x['label']), _mm(x['entry_thickness_m']),
                         _mm(x['exit_thickness_m']), _n(x['exit_speed_m_s']),
                         _fric_cell(r, x['label'], _n(x['friction_coefficient'])),
                         f'<em>rejected: {_e(x["rejected"])}</em>', '', '', '', '', '', '',
                         '', ''])
            continue
        rows.append([_e(x['label']), _mm(x['entry_thickness_m']), _mm(x['exit_thickness_m']),
                     _n(x['exit_speed_m_s']),
                     _fric_cell(r, x['label'], _n(x['friction_coefficient'])),
                     _n(x['contact_radius_ratio'], 3), _n(x['strip_to_mill_modulus_ratio'], 3),
                     _n(x['critical_exit_speed_m_s'], 4),
                     _n(x['critical_exit_speed_without_bite_damping_m_s'], 4),
                     f'<strong>{_n(x["speed_ratio"], 3)}</strong>',
                     _n(x['onset_frequency_hz'], 4), _mm(x['pitch_at_operating_speed_m']),
                     _n(x['relative_ripple_per_um_runout_at_work_roll_2x'], 3),
                     _n(x['thermal_gap_closure_fraction_upper_bound'], 3)])
    rows2 = []
    for x in sw['rows']:
        same = x['at_case_friction']
        rows2.append([_e(x['label']), _fric_cell(r, x['label'], _n(x['friction_coefficient'])),
                      _fric_cell(r, 'case pass', _n(same['friction_coefficient'])),
                      _n(same.get('critical_exit_speed_m_s'), 4) if 'rejected' not in same
                      else f'<em>rejected: {_e(same["rejected"])}</em>',
                      _n(same.get('critical_exit_speed_without_bite_damping_m_s'), 4),
                      _n(x.get('bending_strain_smallest_deflector'), 3)])
    return ('<section><h2>The chatter check for every pass of the route</h2>'
            f'<p>{_e(sw["note"])}</p>' + _schedule_chart(sw)
            + _table(('pass', 'entry', 'exit', 'speed [m/s]', 'friction', "R'/R",
                      'Q_s/K_mill', 'u_crit beta [m/s]', 'u_crit 0 [m/s]',
                      'operating / u_crit', 'onset [Hz]', 'pitch at speed',
                      'rel. ripple per um run-out (WR 2x)',
                      'thermal gap closure (upper bound)'), rows, 'num')
            + '<h3>Every pass at one friction (the effect of gauge alone)</h3>'
            + _table(('pass', 'schedule friction', 'case friction', 'u_crit beta [m/s]',
                      'u_crit 0 [m/s]', 'bending strain t/D, smallest deflector'), rows2,
                     'num') + '</section>')


def _freq_section(r):
    sig = r['signatures']
    pse = sig['pitch_speed_exponent']
    law = (f'Pitch-speed exponent {_n(pse["slope"], 3)}: {_e(pse["classification"])}.'
           if pse else _e(sig.get('law_note', 'No pitch observations.')))
    obs_rows = []
    for o in sig['observations']:
        hits = ', '.join(f'{h["id"]} ({h["relative_pitch_mismatch"]:.1%})'
                         for h in o['matches'][:4]) or 'none within 8 %'
        if o.get('slip_range_matches'):         # issue 100: the slip is not reliable here
            hits += ('; within the range of the forward slip: '
                     + ', '.join(h['id'] for h in o['slip_range_matches'][:4]))
        obs_rows.append([_n(o['exit_speed_m_s'], unit='m/s'), _mm(o['pitch_m']),
                         _n(o['implied_frequency_hz'], unit='Hz'), _e(hits)])
    res_rows = []
    for name, rs in sorted(sig['resonance_speeds'].items()):
        for c in rs['crossings'][:8]:
            res_rows.append([_e(name), _n(rs['mode_frequency_hz'], unit='Hz'), _e(c['id']),
                             _n(c['resonant_exit_speed_m_s'], unit='m/s'),
                             _mm(c['strip_pitch_m'])])
    return ('<section><h2>Vibration sources against speed</h2>'
            '<p>Order-locked sources (roll orders, gear meshes, bearing defects, deflectors) '
            'are straight lines through the origin; stand modes are horizontal. Observed '
            f'points are (exit speed, u/p). {law}</p>' + _freq_speed_chart(r)
            + (_table(('exit speed', 'pitch', 'implied frequency u/p',
                       'catalogue matches (pitch mismatch)'), obs_rows) if obs_rows else '')
            + '<details><summary>Source catalogue at the operating speed ('
            + str(len(sig['catalogue'])) + ' entries)</summary>'
            + _table(('source', 'kind', 'order of work-roll rotation', 'frequency',
                      'strip pitch', 'pitch-speed law'),
                     [[_e(e['id']), _e(e['kind']), _n(e['order_of_work_roll_rotation']),
                       _n(e['frequency_hz'], unit='Hz'), _mm(e['strip_pitch_m']),
                       _e(e['pitch_speed_law'])] for e in sig['catalogue']]) + '</details>'
            + ('<h3>Speeds where a source meets a natural frequency of the stand (up to '
               f'{_n(_speed_envelope(r))} m/s)</h3>' + _table(('mode', 'mode frequency', 'source',
                                                         'resonant exit speed', 'pitch'),
                                                        res_rows)
               if res_rows else '<p>No order-locked source crosses the listed modes within '
               'the realistic speed envelope.</p>') + '</section>')


def _forced_section(r):
    fr = r['forced_response']
    if fr.get('status') == 'NOT_ASSESSABLE':
        return (f'<section><h2>How much roll run-out shows on the strip</h2><p>Not assessed: '
                f'{_e(fr["reason"])}</p></section>')
    rows = []
    for dist, label in (('work_backup_runout', 'per 1 um work/backup run-out'),
                        ('entry_thickness', 'per 1 um incoming thickness ripple')):
        for row in fr[dist]['roll_orders']:
            rows.append([_e(label), _e(row['source']), _n(row['frequency_hz'], unit='Hz'),
                         _n(row['exit_ripple_per_um_m'] * 1e9, 4, 'nm'),
                         _n(row['relative_exit_ripple_per_um'], 3)])
    warn = ''
    if fr['operating_point_unstable']:
        warn = ('<p class="warn">The operating point is linearly unstable, so this forced '
                'response is formal only (no steady state exists).</p>')
    sim = r['time_simulation']
    trace = ''
    if isinstance(sim, dict) and _bad(sim):
        trace = '<h3>Computed exit thickness over time</h3>' + _state_p(_bad(sim))
    elif sim:
        trace = ('<h3>Computed exit thickness over time</h3>'
                 '<p>Initial gap perturbation '
                 f'{_n(sim["initial_gap_perturbation_m"] * 1e6)} um; '
                 f'measured from the trace: {_n(sim["dominant_frequency_hz"])} Hz, growth '
                 f'{_n(sim["growth_rate_per_s"])} 1/s (eigenvalues: '
                 f'{_n(sim["eigen_dominant_frequency_hz"])} Hz, '
                 f'{_n(sim["eigen_max_growth_rate_per_s"])} 1/s); predicted strip pitch '
                 f'{_mm(sim["predicted_strip_pitch_from_trace_m"])}; linear range exceeded: '
                 f'{_n(sim["linear_range_exceeded"])}.</p>' + _trace_chart(sim))
    return ('<section><h2>How much roll run-out shows on the strip</h2>' + warn
            + '<p>Exit-thickness response per unit roll run-out (eccentricity, '
            'out-of-round, backup-roll marks) and per unit incoming thickness ripple.</p>'
            + _spectrum_chart(fr)
            + _table(('disturbance', 'source', 'frequency', 'exit ripple',
                      'relative to exit gauge'), rows, 'num') + trace + '</section>')


def _levers_blocks(r):
    s = []
    lv = r['levers']
    if lv.get('status') == 'NOT_ASSESSABLE':
        s.append(f'<section><h2>What moves the chatter speed, and other checks</h2><p>Not assessed: {_e(lv["reason"])}</p>')
    else:
        rows = []
        for x in lv['rows']:
            if 'rejected' in x:
                rows.append([_e(x['change']), f'<em>rejected: {_e(x["rejected"])}</em>', '', ''])
            else:
                rows.append([_e(x['change']), _n(x['critical_exit_speed_m_s'], unit='m/s'),
                             _n(x['critical_exit_speed_without_bite_damping_m_s'], unit='m/s'),
                             _n(x['ratio_to_baseline'], 3)])
        dirs = ''.join(f'<li>{_e(d["direction"])}</li>' for d in lv['directions'])
        s.append('<section><h2>What moves the chatter speed, and other checks</h2>'
                 + (f'<p class="warn">{_e(lv["foil_regime_note"])}</p>'
                    if lv.get('foil_regime_note') else '')
                 + f'<p>Baseline critical exit speed {_n(lv["baseline_critical_exit_speed_m_s"])} '
                 f'm/s (beta = {_n(lv["bite_damping_transit_fraction"])}), '
                 f'{_n(lv["baseline_critical_exit_speed_without_bite_damping_m_s"])} m/s with '
                 f'beta = 0. {_e(lv["note"])}</p>'
                 + _table(('change', 'critical exit speed', 'critical, beta = 0',
                           'ratio to baseline'), rows, 'num') + f'<ul>{dirs}</ul>')
    scr = r['screens']
    if isinstance(scr['spray_coverage'], dict) and \
            scr['spray_coverage'].get('status') == 'NOT_ASSESSED_HEADER_OF_ROWS':
        s.append('<h3>Coolant spray coverage</h3>'
                 + _state_p('Not assessed: ' + str(scr['spray_coverage'].get('reason'))))
    elif scr['spray_coverage']:
        cov = scr['spray_coverage']
        th = scr['thermal']
        s.append('<h3>Coolant spray coverage</h3>'
                 f'<p>Status {_txt(cov["status"])}: {_n(cov["active_nozzle_count"])} of '
                 f'{_n(cov["nozzle_count"])} nozzles active, overlap fraction '
                 f'{_n(cov["overlap_fraction"], 3)}. {_e(scr["band_risk_rule"])} '
                 'Free thermal growth upper bound '
                 f'{_n(th["radius_growth_upper_bound_m"] * 1e6)} um '
                 f'closes the local gap by {_n(th["local_gap_closure_fraction"], 3)} of the exit '
                 'gauge (upper bound).</p>'
                 + _spray_chart(scr, r['inputs']['observation']['band_positions_across_width_m']))
    else:
        s.append('<p>No coolant data supplied: spray coverage not screened.</p>')
    s.append('</section>')
    rows = [['yield-point (Lüders) marks: is the metal prone', _txt(scr['luders_susceptibility']['status'])],
            ['yield-point (Lüders) marks: does the pass suppress them', _txt(scr['pass_reduction_vs_luders']['status'])],
            ['herringbone', _txt(scr['herringbone']['status']) + ', contact length '
             + _mm(scr['herringbone']['contact_length_m'])],
            ['forward slip', _txt(scr['forward_slip']['status']) if scr['forward_slip']
             else 'not assessed']]
    for w in scr['bending_windows']:
        rows.append([f'bending window {_e(w["location"])} (D = {_n(w["diameter_m"])} m)',
                     _txt(w['status']) + (f', strain {_n(w["bending_surface_strain"], 3)}'
                                        if 'bending_surface_strain' in w else '')])
    if scr['film']:
        rows.append(['inlet film (formula quoted from memory)',
                     f'{_n(scr["film"]["film_thickness_m"] * 1e6)} um, oil film ÷ roughness '
                     f'{_n(scr["film_regime"]["film_ratio"], 3)} '
                     f'({_e(scr["film_regime"]["regime"])})'])
    if scr.get('status') == 'FAILED':
        rows.insert(0, ['these checks', 'Failed: ' + _e(scr.get('error', ''))])
    s.append('<h3>Other checks</h3>' + _table(('check', 'result'), rows))
    return s


def _drawn(title, make):
    """One part of the report: where it cannot be drawn (in the app), a line says so."""
    return vparts.part(title, make, '<section><p class="warn">'
                       + _e(vparts.failed_text(title)) + '</p></section>')


def _hyp_section(r, family=None):
    extra = ''
    if family is not None:
        extra = (' Grouped by family, the observed family'
                 + (f' ({_e(family)})' if family else '') + ' first; rank is the overall rank.')
    return ('<section><h2>Every cause, with its evidence</h2>'
            f'<p>{_e(r["score_note"])} Does not fit: at least one strong '
            'contradiction. Fits best: the highest score without one, at least 3. '
            f'Cannot tell: no evidence for or against.{extra}</p>'
            + _hypothesis_rows(r, family) + '</section>')


def _lim_section(r):
    lim = ''.join(f'<li>{_e(x)}</li>' for x in r['limitations'])
    dis = ''.join(f'<li>{_e(x)}</li>' for x in r['source_disagreements'])
    src = ''.join(f'<li>{_e(x)}</li>' for x in r['sources'])
    return ('<section><h2>Limitations and sources</h2>'
            f'<ul>{lim}</ul><h3>Known disagreements in the literature</h3><ul>{dis}</ul>'
            f'<h3>Sources</h3><ol>{src}</ol></section>')


def _notes_block(r):
    notes = [x for x in _get(r, 'inputs', 'notes') or [] if isinstance(x, str)]
    if not notes:
        return ''
    return '<p class="note">Case notes:</p>' + _ul([_e(x) for x in notes])


# ------------------------------------------------------------------------------ entry point
def render_band_report(result, run=None):
    """Render the screening result as one self-contained HTML string (deterministic).

    A ``physicroll.band_case.v1`` result renders exactly the phase-1 page. Any other schema
    also gets the family statement, the lengthwise sections, the process / dynamics sections
    and a family column; when the observed or leading family is ``lengthwise`` the page leads
    with those and moves the transverse (chatter) sections to a supporting-detail block.

    ``run`` (issue 88): the run's own record, ``date`` (an ISO time) and ``version``, shown on the
    first page; without it (a report made from a saved result, every committed one) the page says
    that they are not recorded.
    """
    r = result
    if r.get('path') in SETUP_PATHS:              # SPEC24 package 10: a set-up-path result
        return _setup_path_report(r, run)
    if r.get('fault_kind'):                       # issue 95 (ranks 2, 6): not bands
        return _fault_report(r, run)
    v1 = r.get('case_schema', V1_SCHEMA) == V1_SCHEMA
    css = CSS
    foil = _foil_block(r) + _product_block(r) + _material_block(r)
    if foil:
        css += CSS3
    about = _about(r, 'This is an unvalidated screening result. It ranks candidate mechanisms by '
                   'an ordinal evidence tally; it does not certify a cause. '
                   + _e(r['score_note']))
    # issue 88: the order of the page: the causes, what to check next, what changed before; the
    # engineering detail behind them as appendices
    if v1:
        main = [_lead_block(r)] + _next_blocks(r)
        s = [_hyp_section(r), _key_numbers(r), _strip_section(r), _chatter_section(r),
             _schedule_section(r), _freq_section(r), _forced_section(r)]
        s += _levers_blocks(r)
        s.insert(1, foil)
    else:
        css = css + CSS2
        fs = r.get('family_summary') or {}
        lengthwise = 'lengthwise' in (fs.get('observed_family'), fs.get('leading_family'))
        fam = fs.get('observed_family') or fs.get('leading_family')
        main = [_drawn('The leading cause',
                       lambda: _lead_block(r, _runners_up(r, fam) if fam else ''))]
        main += _next_blocks(r)
        # issue 95: only when something was named
        main.append(_drawn('What changed before it started', lambda: _history_block(r)))
        first, rows = _drawn_pair(r)
        main.append(first)
        s = [rows, _drawn('The family of the marks', lambda: _family_block(r))]
        transverse = [_drawn('Key numbers', lambda: _key_numbers(r)),
                      _drawn('The strip', lambda: _strip_section(r)),
                      _drawn('Chatter', lambda: _chatter_section(r)),
                      _drawn('The route', lambda: _schedule_section(r)),
                      _drawn('Frequencies', lambda: _freq_section(r)),
                      _drawn('Forced response', lambda: _forced_section(r))]
        transverse += _levers_blocks(r)
        new = [_drawn('Across the width', lambda: _width_section(r)),
               _drawn('Measurements', lambda: _measurement_section(r)),
               _drawn('Events', lambda: _events_section(r)),
               _drawn('Gauge', lambda: _gauge_section(r))]
        tail = [_drawn('The process', lambda: _process_section(r)),
                _drawn('Temperature', lambda: _thermal_block(r)),
                _drawn('Recipe checks', lambda: _recipe_block(r)),
                _drawn('Mill dynamics', lambda: _dynamics_section(r))]
        s.append(_hyp_section(r, fam or ''))
        if lengthwise:
            s += new
            s.append(foil)
            s.append('<section class="divider"><h2>Marks across the strip (chatter): '
                     'supporting detail for this case</h2><p>The sections below test the '
                     'transverse family (marks across the strip, repeating along its length). '
                     'The evidence for this case points to the lengthwise family, so they are '
                     'kept as supporting detail and for the exclusions they give.</p></section>')
            s += transverse
            s += tail
        else:
            s += transverse
            s.append(foil)
            s += new + tail
    if not v1:
        s.append(_drawn('Case notes', lambda: _notes_block(r)))
    s.append(_drawn('Limitations and sources', lambda: _lim_section(r)))
    s.append(about)
    s = [x for x in s if x]
    if any(x.startswith('<section class="sc">') for x in main + s):
        css += CSS4                      # SPEC24 package 9: only with the set-up part
    if any('<div class="acp">' in x for x in s):
        css += CSS5                      # SPEC25 package 8: only with the along-coil part
    if any('<div class="rcp">' in x for x in s):
        css += CSS6                      # SPEC27 package 6: only with the recipe part
    return _page(r, run, css, f'{APP_NAME}: {r["case_name"]}', main, s)


# Issue 95 (ranks 2 and 6): the report of another kind of fault than bands (``band_faults``): published rules, no
# model. The rows with their mechanism, the answers for and against, the separating check, what
# is computed, and the sources by id with how each was read; the history block; the limitations.
def _fault_report(r, run=None):
    v = r['fault_view']
    known = bprod.sources()
    about = _about(r, _e(v['statement']) + ' Trust level: Low '
                   f'({_e(bfault.trust_reason(v["kind"]))}) The band '
                   'screening (roll gap, scores) was not run for this kind of fault.')
    s = [f'<div class="lead"><p><strong>{_e(bfault.headline(v))}</strong></p></div>']
    rows = []
    for x in v['rows']:
        comp = x.get('computed')
        extra = ''
        if comp:
            extra = ('<br><em>Computed:</em> ' + ' '.join(_e(t) for t in comp['lines'])
                     + (f' {_e(comp["note"])}' if comp.get('note') else '')
                     + (f' Formula: {_e(comp["source"])}.' if comp.get('source') else ''))
        rows.append(
            f'<tr><td><strong>{_e(x["name"])}</strong> (<code>{_e(x["id"])}</code>)'
            + (f'<br>Also called: {_e(x["also_called"])}' if x.get('also_called') else '')
            + f'</td><td>{_e(x["standing_words"])}</td>'
            f'<td>{_e("; ".join(x["speaks_for"]) or "none")}</td>'
            f'<td>{_e("; ".join(x["speaks_against"]) or "none")}</td>'
            f'<td>{_e(x["mechanism"])}</td><td>{_e(x["check"])}{extra}</td><td>'
            + _e('; '.join(f'{c["id"]} {c["read"]}' for c in x['sources']))
            + (f'<br>{_e(x["note"])}' if x['note'] else '') + '</td></tr>')
    s.append('<section><h2>The causes, from published rules</h2><p>Fits: an answer speaks for '
             'it and none against. Does not fit: an answer speaks against it. Open: no answer '
             'speaks to it. An unanswered question never counts against a cause.</p>'
             + (f'<p>{_e(v["also_called_line"])}</p>' if v.get('also_called_line') else '')
             + (f'<p>{_e(v["route"]["text"])}</p>' if v.get('route') else '') +
             '<table><thead><tr><th>Cause</th><th>Standing</th><th>Speaks for</th>'
             '<th>Speaks against</th><th>Mechanism as published</th>'
             '<th>The check that separates it</th><th>Sources (read as)</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></section>')
    s += _next_blocks(r)
    hist = _drawn('What changed before it started', lambda: _history_block(r))
    if hist:
        s.append(hist)
    lim = ''.join(f'<li>{_e(x)}</li>' for x in r['limitations'])
    ids = []
    for x in v['rows']:
        ids += [c['id'] for c in x['sources'] if c['id'] not in ids]
    src = ''.join(f'<li><code>{_e(i)}</code> {_e(known[i].title)}. {_e(known[i].urls[0])} '
                  f'(read: {_e(known[i].read_status.replace("_", " "))}'
                  + (f'; {_e(known[i].note)}' if known[i].note else '') + ')</li>'
                  for i in ids if i in known)
    limits = (f'<section><h2>Limitations and sources</h2><ul>{lim}</ul><h3>Sources</h3>'
              f'<ol>{src}</ol></section>')
    return _page(r, run, CSS + CSS2, f'{APP_NAME}: {v["kind_words"]}: {r["case_name"]}', s,
                 [limits, about])


# SPEC24 package 10: the report of a result of the set-up path (``diagnose(path='setup')``, as
# the app's set-up check runs it). The sections the set-up path does not compute are left out
# and one line near the top says which; the set-up part comes first. A diagnosis-path result
# (every committed report) is rendered by the code above, unchanged.
SETUP_PATHS = ('setup', 'setup_lean')
SETUP_PATH_LEFT_OUT = (
    'This run checked a set-up; the cause shortlist, the strip spans and the frequency checks '
    'were not computed. Not in this report: the candidate causes and their scores, what to '
    'measure next, the strip map, the frequency and forced-response checks, the chatter levers, '
    'the event and gauge-trend sections.')


def _setup_path_report(r, run=None):
    about = _about(r, f'A screening result. {_e(SC_STATEMENT)}')
    first, rows = _drawn_pair(r)
    main = [f'<p class="small-p">{_e(SETUP_PATH_LEFT_OUT)}</p>', first]
    s = [rows, _drawn('Foil', lambda: _foil_block(r)),
         _drawn('The product', lambda: _product_block(r)),
          _drawn('The material', lambda: _material_block(r)),
          _drawn('Case notes', lambda: _notes_block(r)),
          _drawn('Key numbers', lambda: _key_numbers(r)),
          _drawn('Chatter', lambda: _chatter_section(r)),
          _drawn('The route', lambda: _schedule_section(r)),
          _drawn('Across the width', lambda: _width_section(r)),
          _drawn('Measurements', lambda: _measurement_section(r)),
          _drawn('The process', lambda: _process_section(r)),
          _drawn('Temperature', lambda: _thermal_block(r)),
          _drawn('Recipe checks', lambda: _recipe_block(r)),
          _drawn('Mill dynamics', lambda: _dynamics_section(r)),
          _drawn('Limitations and sources', lambda: _lim_section(r))]
    s.append(about)
    css = CSS + CSS2 + CSS3 + CSS4
    if any('<div class="acp">' in x for x in main + s if x):
        css += CSS5                      # SPEC25 package 8: only with the along-coil part
    if any('<div class="rcp">' in x for x in main + s if x):
        css += CSS6                      # SPEC27 package 6: only with the recipe part
    return _page(r, run, css, f'{APP_NAME}: Set-up check: {r["case_name"]}', main, s)


def _speed_envelope(result):
    """Realistic speed envelope used for resonant crossings (from the result)."""
    for rs in result['signatures']['resonance_speeds'].values():
        return rs['realistic_max_exit_speed_m_s']
    return None
