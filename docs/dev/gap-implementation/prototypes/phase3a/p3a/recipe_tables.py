"""SPEC23 package 10 prototype: the sourced pinhole acceptance tables by gauge (as transcribed in
the product reports; tags as there) and the gauge-band lookup rule (closed upper bound of the
lower band; a gauge in no band is 'not covered'), and the softening-onset statements by alloy.
No model: lookups only."""
GBT3198 = {'source': 'PK-S14', 'read': 'standard text F (excerpts); the pinhole table is a third-party transcription V',
           'grades': ('ultra_high', 'high', 'ordinary'), 'unit': 'per m2',
           'bands_um': [((6.0, 6.0), (500, 1000, 1500)), ((6.5, 7.0), (150, 300, 500)), ((7.0, 9.0), (100, 150, 200)),
                        ((9.0, 12.0), (20, 50, 100)), ((20.0, 40.0), (0, 5, 10))]}
GBT33143 = {'source': 'BF-S2', 'read': 'EX', 'grades': ('ultra_high', 'high', 'ordinary'), 'unit': 'per m2',
            'bands_um': [((0.0, 10.0), (15, 20, 30)), ((10.0, 13.0), (6, 10, 15)), ((13.0, 15.0), (3, 5, 10)),
                         ((15.0, 20.0), (0, 3, None))]}
TZZB2638 = {'source': 'BG-G3', 'read': 'as the grade report', 'grades': ('single',), 'unit': 'per m2',
            'bands_um': [((8.0, 10.0), (20,)), ((10.0, 13.0), (10,)), ((13.0, 15.0), (5,)), ((15.0, 20.0), (0,))]}
def lookup(table, gauge_um, grade_index=0, tol=1e-9):
    hits = [(lo, hi, v) for (lo, hi), v in table['bands_um'] if lo - tol <= gauge_um <= hi + tol]
    if not hits:
        return 'GAUGE_NOT_COVERED_BY_TABLE', None, None
    lo, hi, v = min(hits, key=lambda t: t[1])            # closed upper bound of the lower band wins
    val = v[grade_index]
    return ('LIMIT_FOUND' if val is not None else 'GRADE_NOT_CAPTURED_IN_SOURCE'), (lo, hi), val
for name, t in (('GB/T 3198-2020', GBT3198), ('GB/T 33143-2022', GBT33143), ('T/ZZB 2638', TZZB2638)):
    for g in (6.0, 6.2, 9.0, 10.0, 12.0, 15.0, 18.0, 20.0, 30.0):
        print('%-16s %5.1f um: %s' % (name, g, lookup(t, g, 2 if len(t['grades']) == 3 else 0)))
SOFTENING = [('8079, 8021', 'softening start 200-220 C', 'TM-LB6', 'EX (figure values partly unreadable)'),
             ('1050', 'softening start above 260 C', 'TM-LB6', 'EX'),
             ('8021 foil 40 um', 'softening from 180 C at 40 C/h', 'TM-LB18', 'EX'),
             ('99.5 % Al', 'above 200 C needed before softening shows', 'PT-T4', 'as in band_products'),
             ('battery foil (1060, 1235, 1100), 13 um', 'elongation decays with time above 90 C (>20 % at worst; a 98 C coil decays for over 60 days; <=80 C coils settle in 16-20 days)', 'PT-T1 PT-T2', 'figures not seen by the report')]
for row in SOFTENING:
    print('softening:', ' | '.join(row))
