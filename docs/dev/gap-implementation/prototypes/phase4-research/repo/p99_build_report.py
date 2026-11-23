"""Assemble phase4-repo-and-framing.md from the hand-written parts and the generated tables."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out')
PARTS = os.path.join(ROOT, 'parts')


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def h3(cp):
    p = os.path.join(OUT, f'h3_{cp}_tables.md')
    return read(p) if os.path.exists(p) else f'(tables for {cp} not generated)'


NAMES = {'entry_thickness_m': 'entry gauge', 'entry_tension_pa': 'entry tension', 'exit_tension_pa': 'exit tension',
         'friction_coefficient': 'friction coefficient', 'mean_flow_stress_pa': 'flow stress',
         'work_roll_radius_m': 'work roll radius', 'exit_speed_m_s': 'exit speed (friction following the closure)'}
HOLDS = [('position_open_gap', 'position, open gap'), ('constant_force', 'constant strip force'),
         ('position_kiss_pointwise', 'position, kiss spring (pointwise)'), ('position_kiss_kernel', 'position, kiss spring (kernel)')]


def p05():
    out = []
    for cp, title in (('F1', 'F1, 50 → 30 µm'), ('F2', 'F2, 30 → 18 µm')):
        p = os.path.join(OUT, f'p05_{cp}.json')
        if not os.path.exists(p):
            out.append(f'({cp}: not run)')
            continue
        d = json.load(open(p))
        k = d['kiss']
        out.append(f'**{title}.** Base force {d["F0_n"]/1e3:.0f} kN ({d["model"]}); kiss stiffness {k["pointwise"][0]:.3g} / {k["kernel"][0]:.3g} N/m and kiss force '
                   f'{k["pointwise"][1]/1e3:.1f} / {k["kernel"][1]/1e3:.1f} kN (pointwise / kernel, from the base run); {d["solves"]} roll-gap solves.\n')
        out.append('| input | ' + ' | '.join(h for _, h in HOLDS) + ' | engine, linear, position |')
        out.append('|---|' + '---|' * (len(HOLDS) + 1))
        names = []
        for r in d['rows']:
            if r['input'] not in names:
                names.append(r['input'])
        for n in names:
            cells = []
            for h, _ in HOLDS:
                v = [r for r in d['rows'] if r['input'] == n and r['hold'] == h]
                cells.append(' / '.join(f'{x["elasticity_gauge"]:+.4f}' if x['status'] == 'OK' else 'FAILED' for x in v) or 'n/a')
            lin = d['engine_linear'].get('position', {}).get(n)
            if n == 'exit_speed_m_s':
                lin = d['engine_linear'].get('speed_position')
            out.append(f'| {NAMES[n]} | ' + ' | '.join(cells) + f' | {"-" if lin is None else format(lin, "+.4f")} |')
        out.append('')
    return '\n'.join(out)


def timings():
    t = {}
    p = os.path.join(OUT, 'p12_solve_timing.json')
    if os.path.exists(p):
        d = json.load(open(p))
        g = lambda k: d[k]['median_s'] if 'median_s' in d.get(k, {}) else None
        a = g('sheet model (hitchcock), S3 85->50 um')
        b, c = g('mattress, F1 50->30 um'), g('mattress, F2 30->18 um')
        e, f = g('half-space, F1 50->30 um'), g('half-space, F2 30->18 um')
        t['T_HITCH'] = f'{a:.2f} s' if a else 'not timed'
        t['T_MATT'] = f'{b:.2f} s (F1), {c:.2f} s (F2)' if b and c else 'not timed'
        t['T_HALF'] = f'{e:.2f} s (F1), {f:.2f} s (F2)' if e and f else 'not timed'
    p = os.path.join(OUT, 'p08_v1_timing.txt')
    v1 = {}
    if os.path.exists(p):
        for line in read(p).splitlines():
            w = line.split()
            if len(w) >= 5:
                v1[w[0]] = (w[2], float(w[4]))
    def one(k):
        if k not in v1:
            return 'not timed'
        rc, s = v1[k]
        return f'{s:.1f} s' + ('' if rc == '0' else f' (exit code {rc})')
    t['T_V1CHK'] = one('checked_pass')
    t['T_V1SRCH'] = one('schedule_search')
    t['T_V1OPS'] = one('operating_replay')
    t['T_V1T1'] = one('prescribed_transport_t1')
    t['T_V1T2'] = (one('torque_driven_span_reel_t2') + ' and ' + one('two_reel_span_t2'))
    return t


order = ['00_front.md', '01_inventory.md', '02a_limits_top.md', '02b_limits_table.md', '03a_house1.md',
         '03b_house2.md', '03c_house3.md', '03d_roof.md', '04_pass_count.md', '05_coil.md', '06_rejects.md',
         '07_build.md', '09_errors.md']
text = '\n\n'.join(read(os.path.join(PARTS, p)).rstrip() for p in order if os.path.exists(os.path.join(PARTS, p)))
missing = [p for p in order if not os.path.exists(os.path.join(PARTS, p))]
text = text.replace('{{H3_F1_TABLES}}', h3('F1')).replace('{{H3_F2_TABLES}}', h3('F2')).replace('{{P05_TABLES}}', p05())
for k, v in timings().items():
    text = text.replace('{' + k + '}', v)
left = sorted(set(re.findall(r'\{[A-Z0-9_]+\}|\{\{[A-Z0-9_]+\}\}', text)))
open(os.path.join(ROOT, 'phase4-repo-and-framing.md'), 'w', encoding='utf-8').write(text + '\n')
print('written', len(text), 'characters; missing parts', missing, '; placeholders left', left)
