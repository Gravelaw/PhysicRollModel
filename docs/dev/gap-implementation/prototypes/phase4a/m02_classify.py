"""Classify the 152 matrix lines (m01) by what a set-up check does with each, and count by
catalogue family and by package. Rules are keyword rules on the reject class, the "arises in"
cell and the "tool today" cell; every line's class is printed for review (m02_classify.out).

Treatments:
  EXIST_EVERY   an engine result exists for every pass today (package 3 fills it)
  EXIST_CASE    an engine result exists for the case pass only (package 3 case pass; package 4
                every pass)
  NEW_GAUGE     thickness against the tolerance class: new comparison (package 5)
  NEW_FLAT_I    flatness against a limit in I-units: new comparison (package 5), with the
                existing per-pass flatness values (package 4)
  FLAT_OTHER    flatness limit in another unit (wave height, sag): "not compared" (package 5)
  RULE_LIMIT    a published limit at the final gauge, no model (pinholes): rule row (package 3)
  ROUTE_WINDOW  a published reduction window of the route (information row, package 3)
  NO_MODEL      arises in rolling, no model: "no model" row (package 3)
  OUTSIDE       set before or after rolling only: "the tool cannot say" row (package 3)
  DOUBLED       arises in the doubled pass, which is not modelled (package 3)
  NOTHING       the line holds no class (as another product; nothing found)"""
import collections, json, re
import m01_matrix as m
from physicroll import band_products as bp

FAM = {p.id: p.family for p in bp.products()}

def treat(l):
    c, a, t = l['cls'].lower(), l['arises'].lower(), l['tool'].lower()
    if c.startswith('all classes') or c == 'any':
        return 'NOTHING'
    if 'doubled' in t and ('bright spots' in c or 'broken matt' in c or 'lustre' in c or 'stripes, colour' in c):
        return 'DOUBLED'
    if 'thickness' in c:
        return 'NEW_GAUGE'
    if 'flatness' in c or c.startswith('waves') or 'waviness' in c:
        return 'NEW_FLAT_I' if re.search(r'\d\s*i\b|i-units', l['limit'].lower()) else 'FLAT_OTHER'
    if 'profile' in c:
        return 'EXIST_CASE'
    if 'pinhole' in c or c.startswith('holes'):
        return 'RULE_LIMIT'
    if 'chatter' in c or 'herringbone' == c or c.startswith('herringbone'):
        return 'EXIST_EVERY'
    if 'softening' in c:
        return 'EXIST_EVERY'
    if 'coil build' in c:
        return 'EXIST_EVERY'          # ridge criterion per pass; telescoping: no model (row)
    if ('strength' in c or 'elongation' in c) and 'per pass' in t:
        return 'EXIST_EVERY'          # entered strength of the final pass against the minimum
    if ('strength' in c or 'elongation' in c) and 'input check' in t:
        return 'EXIST_EVERY'
    if 'cube texture' in c or 'sag' in c or 'torn' in c or 'earing' in c or 'corrosion rate' in c:
        return 'ROUTE_WINDOW'
    only_out = not re.search(r'\br\b|rolling|final pass|last pass|any pass|every pass|r,|^r|r and|mill exit|last cold', a)
    if 'doubled' in a and only_out:
        return 'DOUBLED'
    if only_out:
        return 'OUTSIDE'
    return 'NO_MODEL'

PACKAGE = {'EXIST_EVERY': 3, 'EXIST_CASE': 4, 'NEW_GAUGE': 5, 'NEW_FLAT_I': 5, 'FLAT_OTHER': 5,
           'RULE_LIMIT': 3, 'ROUTE_WINDOW': 3, 'NO_MODEL': 3, 'OUTSIDE': 3, 'DOUBLED': 3,
           'NOTHING': 3}

h, rf = m.table(m.R + 'product-requirements-foil.md', '## Part 3. Matrix')
h, rs = m.table(m.R + 'product-requirements-strip.md', '## The matrix')
lines = [dict(src='foil', product=r[0], cls=r[1], limit=r[2], arises=r[3], tool=r[6]) for r in rf] + \
        [dict(src='strip', product=r[0], cls=r[1], limit=r[2], arises=r[3], tool=r[6]) for r in rs]
out = []
by_t = collections.Counter()
by_fam = collections.defaultdict(collections.Counter)
for l in lines:
    tr = treat(l)
    prods = m.products_of(l['product'].strip()) if l['src'] == 'foil' else [l['product'].strip('`')]
    fams = sorted({FAM.get(p, '?') for p in prods})
    by_t[tr] += 1
    for f in fams:
        by_fam[f][tr] += 1
    out.append((l['src'], l['product'], l['cls'], tr, ','.join(fams), l['arises']))
print('lines', len(lines))
print('by treatment', dict(by_t))
print('by package', dict(collections.Counter(PACKAGE[t] for t in by_t.elements())))
for f in sorted(by_fam):
    print(f, dict(by_fam[f]), 'total', sum(by_fam[f].values()))
print()
for o in out:
    print(' | '.join(o))
