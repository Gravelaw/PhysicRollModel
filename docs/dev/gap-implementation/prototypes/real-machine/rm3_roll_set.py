"""SPEC30 item 3 prototype: two backup rolls of different diameter, and the roll gap of a pair.
Read-only; the engine change is prototyped by a patch applied inside the spawned run process
only (``patch_two_backup_rolls``), never in the repository.

Part A [computed]: the equivalent diameter of a top and a bottom backup roll for a symmetric
stack model (equal bending compliance: 2 / D_eq^4 = 1 / D_t^4 + 1 / D_b^4) against their mean;
the speed and mark-spacing difference of a work-roll pair 50 um apart [RG5 EX] and of backup
rolls 750 / 720 / 727.5 / 740 mm.

Part B [by run, quick profile]: the realistic-header worked example with the audit's R16
observation (transverse marks once per revolution of a 0.72 m backup roll, seen at 10 and
13 m/s) and 0.75 m entered for "the" backup roll: (1) today (one diameter), (2) the proposed
rule: each backup roll tested on its own, the better count kept and the roll named.

    PYTHONDONTWRITEBYTECODE=1 python3 .../rm3_roll_set.py [--work DIR] [--report]
"""
import argparse
import copy
import math

from rm_common import scenario, run_cases, load, work_dir, get

SECOND_BUR_M = 0.72          # the other backup roll (0.75 m entered), the audit's R16
VERDICT_RANK = {'SUPPORTS': 0, 'NEUTRAL': 1, 'NOT_OBSERVED': 2, 'CONTRADICTS': 3}


def patch_two_backup_rolls():
    """The proposed rule in the run process: ``_h_roll(ctx, 'backup')`` is evaluated for the
    entered diameter and for SECOND_BUR_M; the roll whose mark-count evidence ranks better is
    kept (tie: the smaller worst mismatch), its evidence names the roll, and the prediction
    gains ``per_roll``."""
    from physicroll import band_diagnosis as bd
    orig = bd._h_roll

    def two(ctx, which):
        if which != 'backup':
            return orig(ctx, which)
        rows = []
        d0 = ctx.db
        for name, d in (('top (entered)', d0), ('bottom', SECOND_BUR_M)):
            ctx.db = d
            ev, pred = orig(ctx, which)
            mark = ev[1]
            worst = pred.get('mark_count_worst_relative_mismatch')
            rows.append((VERDICT_RANK.get(mark['verdict'], 9),
                         9.0 if worst is None else worst, name, d, ev, pred))
        ctx.db = d0
        rows.sort(key=lambda x: (x[0], x[1]))
        _, _, name, d, ev, pred = rows[0]
        ev = copy.deepcopy(ev)
        ev[1]['criterion'] = ev[1]['criterion'] + f' (the {name.split()[0]} backup roll, D {d:g} m)'
        pred = dict(pred, per_roll=[{'roll': r[2], 'diameter_m': r[3],
                                     'mark_verdict': r[4][1]['verdict'],
                                     'worst_relative_mismatch': r[1]} for r in rows],
                    roll_used=name)
        return ev, pred
    bd._h_roll = two


def _obs(c, pitch):
    o = c['observation']
    o.update({'orientation': 'transverse', 'faces': 'one', 'first_seen': 'bite_exit',
              'band_positions_across_width_m': [],
              'pitch_observations': [{'exit_speed_m_s': 10.0, 'pitch_m': pitch},
                                     {'exit_speed_m_s': 13.0, 'pitch_m': pitch}],
              'disappears_after_work_roll_change': False})
    for k in ('lengthwise_continuity', 'intermittent_duration_s', 'positions_repeat_across_coils',
              'positions_change_after_work_roll_change', 'changes_with_coolant_zone_switching',
              'appearance', 'visible_only_after_tension_release',
              'changes_after_roll_wiper_cleaning', 'tracks_speed_changes'):
        o[k] = None
    return c


def _bur(r):
    h = next(x for x in r['hypotheses'] if x['id'] == 'backup_roll_borne_marks')
    mark = next(e for e in h['evidence'] if e['criterion'].startswith('pitch = pi*D_b'))
    return h, mark


def part_a():
    print('=== Item 3, part A [computed]')
    for dt, db in ((0.75, 0.72), (0.75, 0.7275), (0.75, 0.74), (0.75, 0.70)):
        mean = (dt + db) / 2
        deq = (2 / (dt ** -4 + db ** -4)) ** 0.25
        print(f'  backup rolls {dt * 1e3:g} / {db * 1e3:g} mm: mean {mean * 1e3:.2f} mm, equal-'
              f'compliance diameter {deq * 1e3:.2f} mm ({(deq / mean - 1) * 100:+.3f} % of the '
              f'mean); mark spacings {abs(dt / db - 1) * 100:.2f} % apart (rule tolerance 3 %)')
    dw, dd = 0.270, 50e-6
    print(f'  work-roll pair {dw * 1e3:g} mm, {dd * 1e6:g} um apart [RG5 EX: <= 0.05 mm]: surface '
          f'speeds and mark spacings {dd / dw * 100:.4f} % apart; radius of the mean '
          f'{(dw - dd / 2) / 2 * 1e3:.4f} mm against {dw / 2 * 1e3:g} mm')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=None)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    work = work_dir(a.work)
    part_a()
    base = scenario('realistic_header')
    if not a.report:
        run_cases([('rh_base', copy.deepcopy(base), 'diagnosis', None)], work)
    b = load(work, 'rh_base')
    h, _ = _bur(b)
    pitch1 = h['model_prediction']['pitch_one_mark_m'] * SECOND_BUR_M / h['model_prediction']['roll_diameter_m']
    c = _obs(copy.deepcopy(base), pitch1)
    if not a.report:
        run_cases([('rh_bur_one', copy.deepcopy(c), 'diagnosis', None),
                   ('rh_bur_two', copy.deepcopy(c), 'diagnosis', 'patch_two_backup_rolls')],
                  work, patch_module='rm3_roll_set')
    print('\n=== Item 3, part B [by run, quick profile]: realistic-header example, marks once per '
          f'revolution of a {SECOND_BUR_M} m backup roll ({pitch1 * 1e3:.4g} mm), 0.75 m entered')
    for name, words in (('rh_bur_one', 'today: one backup-roll diameter (0.75 m)'),
                        ('rh_bur_two', 'proposed: both backup rolls (0.75 and 0.72 m) tested')):
        r = load(work, name)
        h, mark = _bur(r)
        lead = [x['id'] for x in r['hypotheses'][:3]]
        print(f'  {words}: pitch check {mark["verdict"]} ({mark["observed"]}); score '
              f'{h["score"]} ({h["standing"]}); leading {lead}')
        if get(h, 'model_prediction', 'per_roll'):
            for x in h['model_prediction']['per_roll']:
                print(f'      {x["roll"]}: D {x["diameter_m"]} m, mark evidence {x["mark_verdict"]}, '
                      f'worst mismatch {x["worst_relative_mismatch"] * 100:.2f} %')
    one, two = load(work, 'rh_bur_one'), load(work, 'rh_bur_two')
    moved = [(x['id'], x['score'], y['score']) for x, y in
             zip(one['hypotheses'], sorted(two['hypotheses'], key=lambda z: [
                 h['id'] for h in one['hypotheses']].index(z['id']))) if x['score'] != y['score']]
    print(f'  scores that move between the two: {moved}')


if __name__ == '__main__':
    main()
