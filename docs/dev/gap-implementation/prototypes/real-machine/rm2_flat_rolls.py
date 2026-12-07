"""SPEC30 item 2 prototype: which committed results are made with flat ground rolls, and which of
their values the camber reaches. Read-only; no engine run.

Printed per committed result: whether it carries a roll stack, its ground cambers, and the
set-up rows whose value reads the roll stack (bending range, roll kiss, flatness, edge tension,
the touching-rolls estimate of the thickness row): those are the places a mark "made with flat
rolls: no ground camber entered" would be added (added keys). The size of a 20 um camber is
the audit's run R4 (ia_audit.out); the published work-roll crowns are the repository's
roll-grinding note (RG1 FT, RG2 VP, RG3 VP).
"""
import glob
import json
from pathlib import Path

from rm_common import ART, get

STACK_ROWS = ('bending_range', 'roll_kiss', 'flatness', 'edge_tension', 'profile', 'thickness')


def main():
    print('=== Item 2: results made with flat ground rolls [read from the committed results]')
    n = 0
    for f in sorted(glob.glob(str(ART / '*.result.json'))):
        r = json.loads(Path(f).read_text())
        rs = get(r, 'inputs', 'width_model', 'roll_stack')
        name = Path(f).name.replace('.result.json', '')
        if not rs:
            print(f'  {name}: no roll stack (no mark: nothing reads a camber)')
            continue
        wc, bc = rs.get('work_roll_ground_camber'), rs.get('backup_roll_ground_camber')
        rows = {}
        for p in get(r, 'setup_check', 'passes') or []:
            for row in p['rows']:
                if row['class_id'] in STACK_ROWS:
                    rows[row['class_id']] = rows.get(row['class_id'], 0) + 1
        flat = wc is None and bc is None
        n += flat
        print(f'  {name}: roll stack; work camber {wc}, backup camber {bc} -> '
              f'{"FLAT: mark" if flat else "entered"}; set-up rows reading the stack: '
              f'{rows or "no set-up check"}')
    print(f'  results that would gain the mark: {n}')
    print('  sizes of 20 um of work-roll camber on the radius [audit R4, by run]: kiss force -33 %, '
          'bending for a flat strip -37 % (303 -> 190 kN per chock), flatness row -41 %, thickness '
          'budget with the rolls touching +23 % (2.83 -> 3.47 % of gauge)')
    print('  published work-roll crowns, basis not stated [RG1 FT]: 40-90 um (finishing 80-90); '
          'battery foil 40 then 60 [RG2 VP, unit printed as per mille]; 90 and 120 um on the '
          'diameter on a 1600 mm face [RG3 VP]; read on the diameter: 20-45 um on the radius')


if __name__ == '__main__':
    main()
