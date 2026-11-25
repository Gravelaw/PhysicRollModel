"""Parse the two product-requirement matrices (foil Part 3, strip 'The matrix') and count rows by
tool-today class, by origin, and by the engine result / new comparison a set-up check would use.
usage: python3 -B m01_matrix.py [--rows]"""
import re, sys, json, collections
R = '/home/user/PhysicRollModel/docs/research/band-screening-2026-11/'

def table(path, heading):
    lines = open(path, encoding='utf-8').read().split('\n')
    i = next(k for k, l in enumerate(lines) if l.startswith(heading))
    rows, started = [], False
    for l in lines[i + 1:]:
        if l.startswith('|'):
            started = True
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            rows.append(cells)
        elif started:
            break
    hdr = rows[0]
    return hdr, [r for r in rows[2:]]

FOIL_GROUPS = {
    '`household_foil`, `household_foil_heavy_duty`': ['household_foil', 'household_foil_heavy_duty'],
    '`container_foil_wrinkle_wall`, `container_foil_smooth_wall`, `container_foil_retortable`':
        ['container_foil_wrinkle_wall', 'container_foil_smooth_wall', 'container_foil_retortable'],
    'same three': ['container_foil_wrinkle_wall', 'container_foil_smooth_wall', 'container_foil_retortable'],
}

def products_of(cell):
    if cell in FOIL_GROUPS:
        return FOIL_GROUPS[cell]
    return [cell.strip('`')]

# reject class -> category used for the package split
def category(cls):
    c = cls.lower()
    if 'thickness' in c:
        return 'thickness'
    if 'flatness' in c or 'wave' in c or 'waviness' in c:
        return 'flatness'
    if 'profile' in c or 'crown' in c:
        return 'profile'
    if 'pinhole' in c or c.startswith('holes'):
        return 'pinholes'
    if 'chatter' in c:
        return 'chatter'
    if 'herringbone' in c:
        return 'herringbone'
    if 'softening' in c:
        return 'softening'
    if 'strength' in c or 'elongation' in c or 'temper' in c:
        return 'strength'
    if 'coil build' in c or 'telescop' in c:
        return 'coil_build'
    if 'side camber' in c:
        return 'side_camber'
    if 'torn' in c:
        return 'reduction_rule'
    return 'other'

def tool(cell):
    c = cell.lower()
    if 'per pass' in c:
        return 'per_pass'
    if 'case pass' in c:
        return 'case_pass'
    if 'input check' in c:
        return 'input_check'
    if 'rule only' in c or 'limit, no margin' in c:
        return 'rule_only'
    if c.startswith('nothing'):
        return 'nothing'
    if 'not listed' in c:
        return 'not_listed'
    if c.startswith('as collector') or c == 'n/a':
        return 'as_other'
    return 'other:' + cell

def origin(cell):
    c = cell.lower()
    r = bool(re.search(r'\brolling\b|\br\b|final pass|last pass|every pass|any pass|doubled pass|r,|r and|^r', c))
    u = 'upstream' in c or re.search(r'\bu\b', cell) is not None
    d = 'downstream' in c or re.search(r'\bd\b', cell) is not None or 'anneal' in c or 'slitt' in c
    return ''.join(x for x, f in (('R', r), ('U', u), ('D', d)) if f) or '?'

def load():
    out = []
    h, rows = table(R + 'product-requirements-foil.md', '## Part 3. Matrix')
    for r in rows:
        for p in products_of(r[0]):
            out.append({'src': 'foil', 'product': p, 'cls': r[1], 'limit': r[2], 'arises': r[3],
                        'drivers': r[4], 'read': r[5], 'tool': r[6], 'doubled': 'doubled' in r[6].lower()})
    h, rows = table(R + 'product-requirements-strip.md', '## The matrix')
    for r in rows:
        out.append({'src': 'strip', 'product': r[0].strip('`'), 'cls': r[1], 'limit': r[2],
                    'arises': r[3], 'drivers': r[4], 'read': r[5], 'tool': r[6], 'doubled': False})
    return out

if __name__ == '__main__':
    rows = load()
    hf, rf = table(R + 'product-requirements-foil.md', '## Part 3. Matrix')
    hs, rs = table(R + 'product-requirements-strip.md', '## The matrix')
    print('matrix lines: foil', len(rf), 'strip', len(rs), 'total', len(rf) + len(rs))
    print('product-expanded rows:', len(rows))
    prods = sorted({r['product'] for r in rows})
    print('products named:', len(prods))
    for k in ('src', ):
        pass
    for src, n in ((s, len([r for r in (rf if s == 'foil' else rs)])) for s in ('foil', 'strip')):
        print(src, n)
    # by tool today and category on the matrix lines (not expanded)
    lines = [dict(src='foil', product=r[0], cls=r[1], arises=r[3], tool=r[6]) for r in rf] + \
            [dict(src='strip', product=r[0], cls=r[1], arises=r[3], tool=r[6]) for r in rs]
    print('\nTool today (matrix lines):', collections.Counter(tool(l['tool']) for l in lines))
    print('Category (matrix lines):', collections.Counter(category(l['cls']) for l in lines))
    print('Doubled-marked lines:', sum('doubled' in l['tool'].lower() for l in lines))
    ct = collections.Counter((l['src'], category(l['cls']), tool(l['tool'])) for l in lines)
    print('\nsrc, category, tool -> lines')
    for k in sorted(ct):
        print('  ', k, ct[k])
    print('\nOrigin (matrix lines):', collections.Counter(origin(l['arises']) for l in lines))
    if '--rows' in sys.argv:
        for l in lines:
            print(l['src'], '|', l['product'], '|', l['cls'], '|', category(l['cls']), '|', tool(l['tool']), '|', origin(l['arises']))
    json.dump(rows, open('m01_matrix.json', 'w'), indent=1, ensure_ascii=False)
