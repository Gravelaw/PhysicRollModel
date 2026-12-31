"""The doubled last pass checked like the other passes, as an estimate (``setup_check.
doubled_pass.pack``).

Two sheets rolled together are taken as one strip of twice the gauge (``thin_gauge.one_strip``).
For a symmetric pack this is exact for the roll force of a slab model: the plane between the two
sheets carries no shear. The pack is then computed as the pass under study of its own case, as
every other pass of the route is (``setup_check.sub_case``, the lean set-up path), and the rows of
the set-up table are formed from that state by the fillers of the table. So force, torque, power,
reel tension, bending, touching rolls, flatness, chatter, skidding, temperature and gauge
variation get a value and, where a limit is entered or published, a comparison.

What stays an estimate, and why it is never the headline and never counted: no published roll
force model of two sheets exists to check it against, the friction is fitted to published double
passes and holds a factor of about two (``friction_start.PACK_ANCHORS``), and what happens
between the sheets (slip, unequal sheets, the matt side, pinholes) is not in it.

The product's thickness tolerance is judged per sheet: each sheet is taken as half the pack, so
the gauge variation of the pack as a share of its gauge is also that of the sheet.
"""

import json

from . import friction_start
from . import thin_gauge

STATUS = 'ESTIMATE'
NOT_COMPUTED = 'NOT_COMPUTED'
# classes that depend on how one thin sheet buckles or winds on its own: the pack's gauge is not
# the right one, and the sheet has no state of its own
PER_SHEET_CLASSES = {
    'troughs_creases': 'troughs and creases form in each thin sheet, not in the pack, and need '
                       'the sideways stress of the spans',
    'coil_ridges': 'a ridge in the coil depends on how the two loose sheets wind on each other',
    'coil_build': 'the build of the coil depends on how the two loose sheets wind on each other'}
# the exit temperature limits are for single-sheet passes: a doubled last pass is not compared with
# them (``exit_temperature``, SPEC29 A14)
LEFT_OUT = dict(PER_SHEET_CLASSES, softening_in_coil='the exit temperature limits are for passes of '
                'one sheet; the double pass is not compared with them')
# rows judged on the finished sheet: the tolerance and its gauge band are per sheet
PER_SHEET_GAUGE_TREATMENTS = ('NEW_GAUGE',)
EXTRA_READ_PATHS = (('foil_regime', 'thin_fallback_not_used'),
                    ('foil_regime', 'extended_bite_domain', 'passes'))
NOTES = (
    'The reel tensions are for both sheets together. Where the two sheets come from two unwind '
    'reels, each reel carries half.',
    'The thickness tolerance is compared per sheet; every other row is for the two sheets as one '
    'strip.')
SENTENCE = ('The double pass, computed like the other passes with the two sheets as one strip of '
            'twice the gauge. An estimate: not counted and not the headline.')


def pack_pass(last):
    """The route's doubled pass (gauges per sheet) as a pass of one strip of twice the gauge."""
    s = last['src']
    return dict(last, is_case_pass=False,
                src=dict(s, entry_thickness_m=2 * s['entry_thickness_m'],
                         exit_thickness_m=2 * s['exit_thickness_m']))


def why_not(case, sc, last):
    """The reason the pack is not computed on its own, or '' when it is."""
    if last['is_case_pass']:
        return 'the doubled pass is the pass under study'
    if sc['per_pass'] != 'all':
        return 'only when every pass is computed on its own (setup_check.per_pass "all")'
    sheets = (sc.get('doubled_inputs') or {}).get('sheets') or 2
    if sheets != 2:
        return thin_gauge.MORE_THAN_TWO_SENTENCE
    floor = thin_gauge.doubled_floor(last['src']['exit_thickness_m'], 'the route', last['label'])
    return floor['sentence'] if floor['level'] == 'refuse' else ''


def pack_case(case, last):
    """The case of the pack on its own: the doubled pass as a single strip of twice the gauge
    (``material.final_pass_doubled`` false, so that it is not doubled a second time)."""
    from . import setup_check as sc
    sub = sc.sub_case(case, pack_pass(last))
    sub['material']['final_pass_doubled'] = False
    return sub


def pack_state(sub):
    """The state of the pack: as ``setup_check.sub_state``, keeping also what the rows of a pass
    under study read. Module level, so that a spawned process can run it."""
    from . import band_diagnosis as bd
    from . import band_process as bproc
    from . import setup_check as sc
    from . import setup_sensitivity as se
    try:
        r = bd.diagnose(sub, path='setup', lean=True, setup_forces=True)
    except Exception as exc:                # noqa: BLE001 (the pack fails alone, L6)
        return {'status': 'FAILED', 'reason': bproc.failed('doubled pass state', exc)['error']}
    return {'status': 'COMPUTED',
            'state': sc.reduce_state(json.loads(bd.result_json(r)),
                                     se.SENS_READ_PATHS + EXTRA_READ_PATHS)}


def friction_range(case, last):
    """The pack's force at both ends of the friction range of published double passes, or None.
    Shown beside the estimate; nothing reads it."""
    from .band_diagnosis import NominalPassStates
    src, ns = pack_pass(last)['src'], NominalPassStates(case)

    def solve(mu):
        return ns.state(dict(src, friction_coefficient=mu))
    return friction_start.range_row('The double pass', src, solve,
                                    width_m=case['pass']['width_m'], pack=True)


def rows(mctx, last, sub, state):
    """The rows of the set-up table for the pack, from its own state. ``mctx``: the table's
    context (the gauge variation the pass before leaves, the route's stock gauge)."""
    from . import setup_check as sc
    s = last['src']
    sp = dict(pack_pass(last), is_case_pass=True, row_index=0)
    # the same pass with the gauges of one sheet, for the rows judged on the finished sheet
    sheet = dict(sp, src=dict(s))
    c = sc._Ctx(sub, state, [sp])
    c.checked, c.last_label = [sp], sp['label']
    c.product_id, c.sc = mctx.product_id, mctx.sc
    c.doubled, c.doubled_from = 'no', 'the pack taken as one strip'
    c.case_scope = 'this_pass'
    c.states = {sp['label']: {'label': sp['label'], 'status': 'CASE_PASS'}}
    c.local_states = {sp['label']: state}
    c.model_ranges = {sp['label']: sc.model_range(c, sp)}
    c.loops, c.flat_passes, c.flat_classes = {}, [], None
    c.gauge_forces = None
    carry0, stock = None, None
    if mctx.checked:
        before = mctx.gauge_by_label[mctx.checked[-1]['label']].get('budgets') or {}
        carry0 = {e: (before.get(e) or {}).get('exit') for e in sc.GAUGE_ESTIMATES}
        # twice the stock gauge: the stock over the pack's exit is then the stock over the sheet's
        stock = 2 * mctx.checked[0]['src']['entry_thickness_m']
    c.gauge = sc.gauge_block(c, mctx.sc, stock=stock, carry0=carry0)
    for e in c.gauge['passes']:              # each sheet takes half of the pack's edge drop
        if e.get('edge_drop_m'):
            e['edge_drop_m'] = {k: None if v is None else v / 2
                                for k, v in e['edge_drop_m'].items()}
    c.gauge_by_label = {e['label']: e for e in c.gauge['passes']}
    names = sc._level_words(c, sp)
    out = []
    for reg in mctx.per_pass_reg:
        if reg['id'] in LEFT_OUT:
            continue
        per_sheet = (reg['treatment'] in PER_SHEET_GAUGE_TREATMENTS
                     or reg['id'] in sc.GAUGE_BUDGET_IDS)
        row = sc._pass_row(c, reg, sheet if per_sheet else sp, 'no')
        row.pop('measurement_noise', None)   # the gauge measures the pack, not one sheet
        row['estimate'] = True
        row['gauge_of'] = 'sheet' if per_sheet else 'pack'
        out.append(row)
    return out, names


def block(mctx, last, job):
    """``setup_check.doubled_pass.pack``. ``job``: ``{'sub', 'state', 'why_not'}`` as the section
    prepared it (the state is computed beside those of the other passes)."""
    from . import band_process as bproc
    from . import setup_check as sc
    base = {'label': last['label'], 'counted': False, 'headline': False}
    if job['why_not']:
        return dict(base, status=NOT_COMPUTED, reason=job['why_not'], rows=[])
    st = job['state']
    if st['status'] != 'COMPUTED':
        return dict(base, status=NOT_COMPUTED, rows=[],
                    reason='the computation of the double pass did not finish: ' + st['reason'])
    try:
        rs, names = rows(mctx, last, job['sub'], st['state'])
    except bproc.SECTION_ERRORS as exc:
        return dict(base, status=NOT_COMPUTED, rows=[],
                    reason=bproc.failed('doubled_pass.pack', exc)['error'])
    counts = {}
    for r in rs:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    weakest = sc._weakest(rs)
    ids = {r['id'] for r in mctx.per_pass_reg}
    return dict(base, status=STATUS, reason='', rows=rs, weakest=weakest, status_counts=counts,
                left_out=[{'class_id': k, 'reason': w} for k, w in LEFT_OUT.items()
                          if k in ids],
                estimate_names=names, notes=list(NOTES), sentence=SENTENCE)
