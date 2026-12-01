"""Write report.md from summary.json and equations.json (every number comes from those files).

    python3.12 make_report.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(HERE + '/summary.json'))
R = {x['id']: x for x in json.load(open(HERE + '/equations.json'))}
EXTRA = json.load(open(HERE + '/report_notes.json')) if os.path.exists(
    HERE + '/report_notes.json') else {}

CAT_TEXT = {
    'a': 'implemented, executed in a plain run, and changing the result there',
    'b': 'implemented, acting only when optional inputs are given (a worked example)',
    'c': 'implemented and executed, but no measured change in any result',
    'd': 'implemented, executed only by the test suite',
    'e': 'implemented, never executed (plain runs, worked examples, traced tests)',
    'f': 'written in the document, no code found that evaluates it',
    'g': 'mapping unconfirmed',
    'pending': 'executed, perturbation not finished',
}


def esc(s):
    return s.replace('|', '\\|').replace('\n', ' ')


def loc(x):
    if not x['code']:
        return 'none found'
    parts = []
    for c in x['code']:
        fns = sorted({f[0] for f in c['functions']})
        parts.append(f"{c['file']}:{','.join(map(str, c['lines']))} ({', '.join(fns)})")
    return '; '.join(parts)


def _short(runs):
    return ', '.join(runs[:3]) + (f' (+{len(runs) - 3} more)' if len(runs) > 3 else '')


def where(x):
    if x['executed_P']:
        return 'P: ' + _short(x['executed_P'])
    if x['executed_D']:
        return 'D: ' + _short(x['executed_D'])
    if x['executed_T']:
        return 'T only: ' + _short(x['executed_T'])
    return 'never'


def reach_detail(x):
    r = x.get('reaches') or '-'
    pt = x.get('perturbation') or []
    tops = []
    for d in pt:
        if d.get('top_keys'):
            tops = [k for k, _ in d['top_keys'][:3]]
            break
    errs = [d.get('error') for d in pt if d.get('status') == 'error under perturbation']
    s = r
    if tops:
        s += ' (' + ', '.join(tops) + ')'
    if errs and r == 'error under perturbation':
        s += ': ' + esc(errs[0][:120])
    return s


def table(ids, cols):
    out = ['| ' + ' | '.join(h for h, _ in cols) + ' |',
           '|' + '---|' * len(cols)]
    for i in ids:
        x = R[i]
        out.append('| ' + ' | '.join(esc(str(f(x))) for _, f in cols) + ' |')
    return '\n'.join(out)


def section6():
    p2 = HERE + '/summary2.json'
    L = ['\n## 6. Can a relation move the ranking of a worked example?\n']
    if not os.path.exists(p2):
        return L + ['Not run.']
    s2 = json.load(open(p2))
    cm = s2['can_move']
    L.append(
        f"Method: every record of categories (a), (b) and (c) ({s2['records_abc']}) was perturbed on each "
        "cause-path worked example that carries observations and executes it (battery_foil, "
        "lengthwise_bands, thin_gauge_chatter, bearing_order, realistic_header, mill_data, run as "
        "`band_cli` runs them), at factors 2 and 0.5; at 1.05 only where 2 or 0.5 moved a hypothesis "
        "(`perturb2.py`, `plan2.json`, `perturb2/`). Criteria with a comparison were scaled at their "
        "thresholds. Records with the same statements on one example share a run "
        f"({s2['pairs']} record-example pairs). {s2['executed_on_examples']} of the "
        f"{s2['records_abc']} records execute on at least one of the six examples.\n")
    L.append('| effect on at least one example | records |\n|---|---|')
    for k, w in (('score', 'a hypothesis score changes'), ('standing', 'a standing changes'),
                 ('order', 'the order of the shortlist changes'),
                 ('leader', 'the leading cause changes')):
        L.append(f'| {w} | {cm[k]} |')
    L.append(f"| no score changes at factor 2 or 0.5 (executed on the examples) | {s2['no_score_at_2_or_0.5']} |\n")
    lc = s2['leader_changes']
    L.append(f"### Records that changed the leading cause ({len({x['id'] for x in lc})} records, {len(lc)} cases)\n")
    if lc:
        L.append('| id | formula | example | factor | leader before | leader after |\n|---|---|---|---|---|---|')
        for x in sorted(lc, key=lambda x: (x['id'], x['example'], x['factor'])):
            L.append(f"| {x['id']} | {esc(x['formula'][:70])} | {x['example']} | {x['factor']} | "
                     f"{', '.join(x['before'])} | {', '.join(x['after'])} |")
    else:
        L.append('None.')
    five = []
    for x in R.values():
        for ex, e in (x.get('shortlist_effect') or {}).items():
            d = e.get('1.05')
            if isinstance(d, dict) and (d.get('score') or d.get('standing')):
                five.append(x['id'])
                break
    L.append(f"\nA 5 % change was enough to move a score or standing for {len(set(five))} records: "
             + (', '.join(sorted(set(five))) or 'none') + '.\n')
    L.append(f"The {s2['no_score_at_2_or_0.5']} records that run on these examples but moved no score "
             "at 2 or 0.5 feed the cards and the report, not the ranking. The result sections they move "
             "(first pass and this pass; number of these records moving each): "
             + ', '.join(f'{k} {v}' for k, v in s2['no_score_sections'][:12]) + '.\n')
    L.append('Per record and example, `equations.csv` column `shortlist_effect` says which of score, '
             'standing, order, leader moved; `equations.json` keeps the before/after score, standing '
             'and rank of every hypothesis that moved.\n')
    if s2['incomplete'] or s2['errors']:
        L.append(f"Not complete: {len(s2['incomplete'])} records lack a factor-2 or 0.5 run on some "
                 f"example ({', '.join(s2['incomplete'][:40])}); runs that failed or timed out: "
                 f"{len(s2['errors'])}.\n")
    L.append('**Limits.** Six synthetic examples, four of them lengthwise cases on nearly the same '
             'battery-foil pass; a factor of 2 or 0.5 on one relation is a probe of whether the '
             'ranking can react, not an uncertainty estimate. A relation that moves no score here '
             'can still move one in a case whose observations sit near its thresholds.\n')
    # proposals
    acts = EXTRA.get('actions', {})
    L.append('\n## 7. Proposed actions for categories (c) and (f) (proposals only, nothing changed)\n')
    L.append('| id | cat | formula | action | detail |\n|---|---|---|---|---|')
    for c in ('c', 'f'):
        for i in S['category_ids'].get(c, []):
            a = acts.get(i, ('?', ''))
            L.append(f"| {i} | {c} | {esc(R[i]['formula'][:60])} | {a[0]} | {esc(a[1])} |")
    cnt = {}
    for i, a in acts.items():
        cnt[a[0]] = cnt.get(a[0], 0) + 1
    L.append('\nCounts: ' + ', '.join(f'{k}: {v}' for k, v in sorted(cnt.items())) + '.\n')
    L.append('\n## 8. Category (d) by the feature that would switch it on\n')
    L.append('| feature | records | guided app can switch it on? | ids |\n|---|---|---|---|')
    for g in EXTRA.get('d_groups', []):
        L.append(f"| {esc(g['feature'])} | {g['count']} | {esc(g['app'])} | {', '.join(g['ids'])} |")
    return L


def main():
    k = S['kinds_distinct']
    kr = S['kinds_raw']
    cats = S['categories']
    coded = k.get('model', 0) + k.get('criterion', 0) + k.get('definition', 0)
    L = []
    L.append('# Do the documented equations contribute to the output?\n')
    L.append(f"Audit of `physicroll` at commit 6748fcc, document `docs/band-diagnosis.md`. "
             f"Every number below is read from the files of this folder "
             f"(`summary.json`, `equations.json`).\n")
    L.append('## 1. Counts\n')
    L.append(f"- Raw hits of the extraction rule (`extract.py`): **{S['raw_hits']}** "
             f"({S['raw_fenced']} fenced-block lines, {S['raw_inline']} inline code spans on one "
             f"line, {S['raw_inline_wrapped']} inline spans that wrap over a line break).")
    L.append(f"- Distinct texts after merging exact duplicates: **{S['distinct']}** records.")
    L.append('- Per kind (distinct records / raw hits):')
    for kind in ('model', 'criterion', 'definition', 'published_reference', 'not_an_equation'):
        L.append(f"  - {kind}: {k.get(kind, 0)} / {kr.get(kind, 0)}")
    L.append(f"\nThe slide's \"260+ equations\" counted every formula-like line. Honestly it should "
             f"read: **{coded} distinct relations the tool is meant to evaluate** "
             f"({k.get('model', 0)} model relations, {k.get('criterion', 0)} criteria, "
             f"{k.get('definition', 0)} definitions), plus {k.get('published_reference', 0)} "
             f"published relations quoted for comparison. {k.get('not_an_equation', 0)} of the "
             f"distinct hits are not equations (settings, key paths, file names, sign conventions, "
             f"worked numbers, test expectations). "
             f"Of the {coded}, the measured answer to \"does it contribute\" is in section 2.\n")
    if EXTRA.get('counts_note'):
        L.append(EXTRA['counts_note'] + '\n')
    L.append('## 2. Summary (model + criterion + definition records)\n')
    L.append('| category | records |\n|---|---|')
    for c in ('a', 'b', 'c', 'd', 'e', 'f', 'g', 'pending'):
        if c in cats or c != 'pending':
            L.append(f"| ({c}) {CAT_TEXT[c]} | {cats.get(c, 0)} |")
    L.append(f"| total | {sum(cats.values())} |\n")
    if EXTRA.get('summary_note'):
        L.append(EXTRA['summary_note'] + '\n')
    cols = [('id', lambda x: x['id']), ('doc line', lambda x: ','.join(map(str, x['doc_lines']))),
            ('formula', lambda x: x['formula'][:90]), ('code', loc),
            ('executed', where), ('finding', lambda x: (EXTRA.get('notes', {}).get(x['id'])
                                                        or x.get('reading_note') or x['note'])[:330])]
    L.append('## 3. The records that do not (measurably) contribute\n')
    for c in ('c', 'd', 'e', 'f', 'g', 'pending'):
        ids = S['category_ids'].get(c, [])
        if not ids:
            continue
        L.append(f"### ({c}) {CAT_TEXT[c]}: {len(ids)}\n")
        L.append(table(ids, cols + ([('reaches', reach_detail)] if c in ('c', 'pending') else [])))
        L.append('')
    L.append('### For reference: (a) and (b)\n')
    L.append('Listed with the parts of the result that moved, in `equations.csv` '
             '(columns executed_P, executed_D, reaches). Breakdown of reaches over the coded '
             'records (None = not executed in P or D, or no code): ' + ', '.join(f'{a}: {b}' for a, b in sorted(S['reaches'].items())) + '.\n')
    L.append('## 4. Method, limits, reproduction\n')
    L.append(open(HERE + '/method.md').read())
    L.append('\n## 5. Spot check (15 records, `random.Random(%d).sample`)\n' % S['spot_check_seed'])
    L.append(table(S['spot_check'], [('id', lambda x: x['id']),
                                    ('doc line', lambda x: ','.join(map(str, x['doc_lines']))),
                                    ('kind', lambda x: x['kind']),
                                    ('formula', lambda x: x['formula'][:80]), ('code', loc),
                                    ('executed', where), ('reaches', reach_detail)]))
    L += section6()
    open(HERE + '/report.md', 'w').write('\n'.join(L) + '\n')
    print('report.md written')


if __name__ == '__main__':
    main()
