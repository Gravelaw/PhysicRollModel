"""Package 1: which catalogue fields the contradicted statements touch, and which of those the
product survey reads (final_gauge_m, rolled_mode, schedules, final_pass, per_pass_reduction,
tempers[0], strength, alloys[0], pass_speed_m_s; band_survey.py)."""
import json
from physicroll import band_products as bp
def r(x):
    return None if x is None else (x.low, x.high, x.unit, x.sources, x.note[:60])
for pid in ('capacitor_anode_foil_low_voltage', 'capacitor_cathode_foil', 'container_foil_wrinkle_wall',
            'household_foil', 'pharma_strip_pack_foil', 'battery_tab_foil', 'closure_sheet',
            'hvac_fin_stock', 'can_end_stock', 'can_body_stock', 'pharma_blister_lidding', 'litho_sheet'):
    p = bp.product(pid)
    print('==', pid, p.family, 'rolled', p.rolled_mode, 'schedules', [s.label for s in p.schedules])
    print('   final_gauge', r(p.final_gauge_m))
    print('   tempers', [t.name for t in p.tempers], 'alloys', [a.name for a in p.alloys][:6])
    print('   strength', [(s.alloys, s.temper, s.rm_pa and (s.rm_pa.low, s.rm_pa.high), s.sources) for s in p.strength][:6])
    for f in ('thickness_tolerance', 'flatness_requirement', 'pinholes', 'disagreements', 'other_requirements'):
        for s in getattr(p, f):
            print('   ', f, '|', s.text[:150], '|', s.sources)
