"""Follow-up analysis: shortlist effects on the six cause-path worked examples (perturb2/).

    python3.12 shortlist_analysis.py   # after build_report.py: adds shortlist_examples and
                                       # shortlist_effect to equations.json / equations.csv,
                                       # writes summary2.json
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EX = ['battery_foil', 'lengthwise_bands', 'thin_gauge_chatter', 'bearing_order',
      'realistic_header', 'mill_data']


def load(rep, fac, run):
    p = f'{HERE}/perturb2/{rep}__{fac}__{run}.json'
    return json.load(open(p)) if os.path.exists(p) else None


def flags(d):
    if not d or d.get('status') != 'ok':
        return None
    return {'score': bool(d['score_changed']), 'standing': bool(d['standing_changed']),
            'order': d['order_changed'], 'leader': d['leader_changed'],
            'any_result': d['changed_any']}


def main():
    plan = json.load(open(HERE + '/plan2.json'))
    rows = json.load(open(HERE + '/equations.json'))
    by = {}
    for k, v in plan.items():
        by.setdefault(v['record'], []).append(v)
    leader, counts = [], {'score': set(), 'standing': set(), 'order': set(), 'leader': set()}
    executed, no_score, incomplete, errors = set(), set(), set(), []
    for x in rows:
        x['shortlist_examples'] = []
        x['shortlist_effect'] = None
        if x['id'] not in by:
            continue
        eff = {}
        for v in by[x['id']]:
            ex = v['run'][len('D_cli_'):]
            x['shortlist_examples'].append(ex)
            executed.add(x['id'])
            e = {'mode': v['mode'], 'shared_run_of': v['rep'] if v['rep'] != x['id'] else None}
            for fac in ('2', '0.5', '1.05'):
                d = load(v['rep'], fac, v['run'])
                if d is None:
                    continue
                if d.get('status') != 'ok':
                    e[fac] = {'status': d.get('status'), 'error': d.get('error')}
                    errors.append((x['id'], ex, fac, d.get('status')))
                    continue
                f = flags(d)
                e[fac] = dict(f, hypotheses_moved=d['hypotheses_moved'],
                              leader_before=d['leader_before'], leader_after=d['leader_after'],
                              top_keys=d.get('top_keys'))
                for k in counts:
                    if f[k]:
                        counts[k].add(x['id'])
                if f['leader']:
                    leader.append({'id': x['id'], 'formula': x['formula'], 'example': ex,
                                   'factor': d['factor'], 'before': d['leader_before'],
                                   'after': d['leader_after']})
            if '2' not in e or '0.5' not in e:
                incomplete.add(x['id'])
            eff[ex] = e
        x['shortlist_effect'] = eff
        moved_score = any(isinstance(e.get(f), dict) and e[f].get('score')
                          for e in eff.values() for f in ('2', '0.5'))
        if not moved_score and x['id'] not in incomplete:
            no_score.add(x['id'])
    json.dump(rows, open(HERE + '/equations.json', 'w'), indent=1, ensure_ascii=False)
    # csv with the two new columns
    old = list(csv.reader(open(HERE + '/equations.csv')))
    head = old[0]
    if 'shortlist_examples' not in head:
        head = head + ['shortlist_examples', 'shortlist_effect']
    out = [head]
    rid = {x['id']: x for x in rows}
    for r in old[1:]:
        x = rid[r[0]]
        eff = x['shortlist_effect'] or {}
        words = []
        for ex, e in eff.items():
            moved = [k for k in ('score', 'standing', 'order', 'leader')
                     if any(isinstance(e.get(f), dict) and e[f].get(k) for f in ('2', '0.5', '1.05'))]
            five = isinstance(e.get('1.05'), dict) and e['1.05'].get('score')
            words.append(f"{ex}: {'+'.join(moved) if moved else 'no score'}"
                         + (' (also at 1.05)' if five else ''))
        out.append(r[:14] + [';'.join(x['shortlist_examples']), '; '.join(words)])
    csv.writer(open(HERE + '/equations.csv', 'w', newline='')).writerows(out)
    # sections moved (first pass and this pass) of records that moved no score
    sect = {}
    for i in no_score:
        x = rid[i]
        keys = set()
        for d in x.get('perturbation') or []:
            for k, _ in d.get('top_keys') or []:
                keys.add(k)
        for e in (x['shortlist_effect'] or {}).values():
            for f in ('2', '0.5'):
                if isinstance(e.get(f), dict):
                    for k, _ in e[f].get('top_keys') or []:
                        keys.add(k)
        for k in keys:
            sect[k] = sect.get(k, 0) + 1
    coded = [x for x in rows if x['kind'] in ('model', 'criterion', 'definition')]
    s2 = {'records_abc': sum(1 for x in coded if x['category'] in ('a', 'b', 'c')),
          'executed_on_examples': len(executed),
          'can_move': {k: len(v) for k, v in counts.items()},
          'can_move_ids': {k: sorted(v) for k, v in counts.items()},
          'leader_changes': leader,
          'no_score_at_2_or_0.5': len(no_score), 'no_score_ids': sorted(no_score),
          'no_score_sections': sorted(sect.items(), key=lambda kv: -kv[1]),
          'incomplete': sorted(incomplete), 'errors': errors,
          'pairs': len(plan), 'runs_done': len(os.listdir(HERE + '/perturb2'))}
    json.dump(s2, open(HERE + '/summary2.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in s2.items() if k not in ('can_move_ids', 'no_score_ids', 'leader_changes')}, indent=1))
    print('leader changes', len(leader))


if __name__ == '__main__':
    main()
