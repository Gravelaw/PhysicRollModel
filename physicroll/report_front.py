"""Issue 88: the first page of the engineering report, which stands alone, and what it points to.

``first_page(result, run)`` is one A4 page for a reader who reads nothing else: the date of the
run and the app's version, the result as the page shows it, what was entered, what the result is
and is not, and how to read the source codes. "Print a one-page summary" of the app prints this
same page. ``entered_appendix`` lists every value of the case and ``sources_appendix`` every source
code the report uses.

The words of the result are those of the app's summary (``band_plain``), taken as they are. The
date and the version come from the run's own record (``run``: ``date``, an ISO time, and
``version``); a report made from a saved result alone says that they are not recorded, so a
committed report is the same each time it is made.
"""
from datetime import datetime
from html import escape
import re

from . import band_faults as bfault
from . import band_plain as bpl
from . import band_products as bprod
from . import value_origin as vorigin
from . import view_parts as vparts
from .app_name import APP_NAME

ENTERED_TITLE = 'What was entered, in full'
SOURCES_TITLE = 'Key to the source codes, in full'
# what fits on one page in the widest font a machine may use (``tests_browser/test_report_print``)
MAX_ROWS = 9                 # causes or passes in the table of the result
MAX_CHECKS = 5
MAX_ENTERED = 26             # answers on the page, and their characters
MAX_ENTERED_CHARS = 1100
MAX_VALUE_CHARS = 90         # one answer; a longer one is in the appendix
MAX_CELL_CHARS = 130
NO_DATE = 'not recorded: this report was made from a saved result'
NO_VERSION = 'not recorded with the saved result'

IS_WORDS = {
    'causes': ('a shortlist of causes that fit what was entered, from a screening model.',
               'a finding, or a proof of the cause. Nothing in it was compared with plant data.'),
    'fault': ('a list of causes from published rules, sorted by how the answers fit them.',
              'a model result, a finding, or a proof of the cause. Nothing in it was compared '
              'with plant data.'),
    'setup': ('a screening: values from a model, each beside an entered or published limit.',
              'a decision on the product, or an approval of the set-up. Nothing in it was compared '
              'with plant data.')}
TRUST_WORDS = {'LOW': 'Low', 'MODERATE': 'Moderate', 'FAIR': 'Fair'}
READ_KEY = (('FT', 'full text'), ('EX', 'excerpt'), ('AB', 'abstract'),
            ('VP', 'vendor or trade page'))
READ_WORDS = {'full_text': 'read in full text', 'excerpt': 'read as an excerpt',
              'abstract_or_snippet': 'read as an abstract or a search result',
              'vendor_or_trade_page': 'a vendor or trade page',
              'memory_unverified': 'quoted from memory, not checked'}

# the page's own style, used by the report and by the app's one-page print of the same page
CSS = ('.repfront{font-size:.9rem;line-height:1.35;color:#111827}'
       '.repfront h2{font-size:1rem;margin:.7rem 0 .15rem}'
       '.repfront p{margin:.15rem 0;max-width:none}.repfront .big{font-size:1.05rem;font-weight:600}'
       '.repfront table{border-collapse:collapse;width:100%;margin:.25rem 0;font-size:.84rem}'
       '.repfront th,.repfront td{border:1px solid #ccd3df;padding:.12rem .35rem;text-align:left;'
       'vertical-align:top}.repfront th{background:#f4f6fa}'
       '.repfront dl{display:grid;grid-template-columns:max-content 1fr;gap:.05rem .8rem;'
       'margin:.3rem 0;max-width:none}.repfront dt,.repfront .soft{color:#4b5563}'
       '.repfront dd{margin:0}.repfront ul{columns:2;column-gap:1.6rem;margin:.2rem 0;padding:0;'
       'list-style:none;font-size:.84rem;max-width:none}.repfront ul li{break-inside:avoid;'
       'padding-left:.7rem;text-indent:-.7rem;margin:0}'
       '.repfront ol{margin:.15rem 0;padding-left:1.3rem;max-width:none}.repfront ol li{margin:0}'
       '@media print{.repfront{font-size:8.6pt;break-after:page}'
       '.repfront h2{font-size:9.5pt;margin:5pt 0 1pt}.repfront .big{font-size:10.5pt}'
       '.repfront table,.repfront ul{font-size:8pt}}')
PRINT_CSS = ('@page{size:A4;margin:11mm}@media print{html{font-size:11.5px}body{font-size:8.6pt;line-height:1.3;'
             'margin:0;max-width:none;padding:0}'
             'body h1{font-size:14pt;margin:0 0 2pt}.appendices{break-before:page}'
             'h2,h3,h4{break-after:avoid}tr,li{break-inside:avoid}'
             # a closed fold prints its title (before, it printed nothing at all)
             'details:not([open])>summary::after{content:" (closed: open it on the screen)";'
             'font-weight:400;color:#4b5563}'
             'body summary{display:block;list-style:none;font-weight:600}'
             # nothing wider than the paper, so that no page is printed smaller than another
             'body table,body .wide .chart{min-width:0!important}'
             'body td,body th,body td *{white-space:normal!important;'
             'overflow-wrap:anywhere;min-width:0!important}'
             'body .sc td:first-child{min-width:7.5em!important}body .note,body .small-p{font-size:inherit}'
             'body .scroll,body .wide,body .rcm{overflow:visible;'
             'width:auto!important;left:0!important;transform:none!important}'
             'body td,body th{padding:1pt 3pt}body table{font-size:7.8pt}'
             'body h2{font-size:11pt;margin:8pt 0 2pt}body h3{font-size:9.5pt;'
             'margin:6pt 0 2pt}body p{margin:2pt 0}.appendices{font-size:8pt}'
             'body svg{max-width:100%}.keyed table{table-layout:fixed}'
             '.keyed th:first-child{width:38%}.srckey th:first-child{width:12%!important}'
             '.srckey th:last-child{width:22%}body .chart{max-width:150mm}}')


def _e(x):
    return escape(str(x), quote=True)


def kind_of(result):
    """'setup', 'fault' or 'causes': the type of the result."""
    if result.get('path') in ('setup', 'setup_lean'):
        return 'setup'
    return 'fault' if result.get('fault_kind') else 'causes'


# ------------------------------------------------------------------------------ the run
def run_date(iso):
    """'2026-12-23 10:40 (UTC+01:00)': the recorded time on the clock of this computer."""
    try:
        t = datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except ValueError:
        return NO_DATE
    if t.tzinfo is None:
        return t.strftime('%Y-%m-%d %H:%M')
    t = t.astimezone()
    off = t.strftime('%z')
    return t.strftime('%Y-%m-%d %H:%M') + f' (UTC{off[:3]}:{off[3:5]})'


def _version(v, code=None):
    if not v:
        return NO_VERSION
    return f'{APP_NAME} ' + ('from a source checkout, no version'
                             + (f', code state {code}' if code else '')
                             if v == 'source checkout'
                             else str(v))


# ------------------------------------------------------------------------------ what was entered
def _list_words(q, items, fault):
    """Every entry of a list answer with its fields' labels."""
    out = []
    for x in items:
        if not isinstance(x, dict):
            out.append(str(x))
            continue
        bits = []
        for f in q.fields:
            v = x.get(f.name)
            if v is None or v == []:
                continue
            unit = bpl.unit_label(f.unit) if f.unit else ''
            bits.append(f'{q.field_label(f, fault)} {_value(f, v)}'
                        + (f' {unit}' if unit else ''))
        out.append(', '.join(bits))
    return '; '.join(out)


def _value(q, v):
    from .band_sheet import value_text
    kind = getattr(q, 'kind', 'number')
    if kind == 'number' and isinstance(v, float):
        return f'{v:.6g}' if 1e-4 <= abs(v) < 1e6 else value_text(q, v)
    if kind in ('numbers', 'positions', 'nozzles') and isinstance(v, list):
        if kind == 'nozzles' and v and len(set(v)) == 1:
            return ('all ' if v[0] == 1 else 'every one of ') + str(len(v)) + (
                ' at full flow' if v[0] == 1 else f' at {v[0]:g}')
        return ', '.join(f'{x:.6g}' if isinstance(x, float) else str(x) for x in v)
    return value_text(q, v)


def _question(qid):
    return bpl.QUESTION_BY_ID.get(qid) or bpl.RECIPE_QUESTION_BY_ID.get(qid)


def _wording(q, way, fault):
    if way == 'setup':
        w = bpl.SETUP_WORDS
        return w['route_wording'] if q.id == 'route' else (
            (w.get('wordings') or {}).get(q.id) or q.wording)
    return next((k[1] for k in getattr(q, 'kind_words', ()) if k[0] == fault), q.wording)


_TWIN_WORDS = {bpl.STRETCH_ID: 'mill modulus', bpl.HOUSING_ID: 'housing stiffness'}


def _answers(result, unshown=None):
    """Every value of the case the form can show: [(question, words, value words, whose)], in the
    form's order. ``whose``: 'given' (the person's), 'start' (the starting point's) or 'case' (a
    value of the case whose origin the case does not note). ``unshown`` takes the questions whose
    value in a case file has a shape the form cannot show; they are not in the list."""
    case = result['inputs']
    a = bpl.answers_from_case(case, [] if unshown is None else unshown)
    values, origins = a['values'], a['origins']
    way = 'setup' if kind_of(result) == 'setup' else 'causes'
    fault = result.get('fault_kind') or bfault.BANDS
    notes = [n for n in case.get('notes') or [] if isinstance(n, str)]
    app = any(n.startswith(vorigin.ORIGIN_NOTE) for n in notes)
    seen = next((n.rsplit('observations answered by the person: ', 1)[-1].rstrip('.')
                 for n in notes if n.startswith(vorigin.START_NOTE)), '')
    seen = {x.strip() for x in seen.split(',')}

    def eff(qid):
        return values.get(qid)
    out = []
    for qid, v in values.items():
        q = _question(qid)
        if q is None or v is None or v == []:
            continue
        if qid in bpl.QUESTION_BY_ID and bpl._hidden_in_form(q, eff, origins, way):
            continue
        if q.id == 'product':
            words = bpl._product_name(v)
        elif q.kind == 'list' and isinstance(v, list):
            words = _list_words(q, v, fault)
        else:
            words = _value(q, v)
            unit = bpl.unit_label(q.unit) if getattr(q, 'unit', None) else ''
            words += f' {unit}' if unit else ''
        whose = ('case' if not app else
                 'given' if origins.get(qid) in vorigin.GIVEN or qid in seen else
                 'start' if qid in origins or q.step == 'see' else 'case')
        # the mill modulus of the whole stand and the housing stiffness are one spring said twice:
        # where the person gave one, the other follows from it
        twin = {bpl.STRETCH_ID: bpl.HOUSING_ID, bpl.HOUSING_ID: bpl.STRETCH_ID}.get(qid)
        if app and whose == 'start' and origins.get(twin) in vorigin.GIVEN:
            whose, words = 'case', f'{words}, worked out from the {_TWIN_WORDS[twin]}'
        out.append((q, _wording(q, way, fault).rstrip('?'), words, whose,
                    origins.get(qid) if origins.get(qid) in vorigin.GIVEN else ''))
    return out


FIRST_IDS = ('product', 'entry_gauge', 'exit_gauge', 'width', 'strip_width', 'exit_speed',
             'friction', 'flow_stress', 'entry_tension', 'exit_tension', 'route')


def _route_short(result):
    rows = [r for r in result['inputs'].get('schedule') or [] if isinstance(r, dict)]
    return ', '.join(bpl.um_pass_words(str(r.get('label') or '')) for r in rows)


def _front_answers(result, answers):
    """The answers of the first page: the person's own (all of a case file), what was seen first,
    then the product and the pass, until the page's share is full. Returns (items, how many of
    them are not shown)."""
    own = [x for x in answers if x[3] == 'given'] or answers

    def rank(x):
        q = x[0]
        return (0 if q.step == 'see' else 1 if q.id in FIRST_IDS else 2)
    items, used, left = [], 0, 0
    for q, words, value, _, origin in sorted(own, key=rank):
        if q.id == 'route':
            value = _route_short(result) or value
        n = len(words) + len(value)
        if len(value) > MAX_VALUE_CHARS or len(items) >= MAX_ENTERED \
                or used + n > MAX_ENTERED_CHARS:
            left += 1
            continue
        items.append((words, value + (f' ({origin})' if origin else '')))
        used += n
    return items, left


def entered_by_a_person(result):
    """Whether the app built the case from a form a person filled in (not a worked example left
    as it is, nor a case file read by the command line)."""
    case = result.get('inputs') or {}
    notes = [n for n in case.get('notes') or [] if isinstance(n, str)]
    return any(n.startswith(vorigin.ORIGIN_NOTE) for n in notes) and (
        vorigin.whose(case) != 'the worked example\'s'
        or any(x[3] == 'given' for x in _answers(result)))


def inputs_line(result):
    """Where the values come from, in one or two sentences: what the report called "synthetic"
    whenever the mill values were not marked as the person's own, a real complaint included."""
    case = result['inputs']
    notes = [n for n in case.get('notes') or [] if isinstance(n, str)]
    if not any(n.startswith(vorigin.ORIGIN_NOTE) for n in notes):
        return ('A worked example or a test case: its file marks the values as made up, not '
                'measured on a mill.' if result.get('synthetic') else
                'Values of a case file, given as real ones; the app has not checked them.')
    given = sum(1 for x in _answers(result) if x[3] == 'given')
    whose = vorigin.whose(case)
    if not entered_by_a_person(result):
        return 'A worked example of the app, as it is: its values are made up, not a mill\'s.'
    rest = (f'the others are {whose} values' if whose else
            'the others are the opened case file\'s values')
    return (f'Entered by the user: {given} value{"s" if given != 1 else ""}; {rest}. '
            + ('The mill values are marked as the mill\'s own; the app has not checked them.'
               if not result.get('synthetic') else
               'The mill values are not marked as the mill\'s own.'))


# ------------------------------------------------------------------------------ the result
def _cut(text, n=MAX_CELL_CHARS):
    return text if len(text) <= n else text[:n].rsplit(' ', 1)[0].rstrip(',;:') + ' …'


def _table(heads, rows):
    return ('<table><thead><tr>' + ''.join(f'<th scope="col">{_e(h)}</th>' for h in heads)
            + '</tr></thead><tbody>' + ''.join(
                '<tr>' + ''.join(f'<td>{_e(_cut(c))}</td>' for c in r) + '</tr>' for r in rows)
            + '</tbody></table>')


def _more(n, what):
    return f'<p class="soft">{n} more {what} in the full report.</p>' if n > 0 else ''


def _checks(summary):
    hl = summary['headline']
    cs = [c for c in hl.get('checks') or [] if not c.get('beyond')]
    hist = [c['first'] for c in summary.get('next_checks') or [] if c.get('first')]
    cs = ([c for c in cs if not c['answered']] + hist + [c for c in cs if c['answered']])
    cs = cs[:MAX_CHECKS]
    if not cs:
        return ''
    return f'<h2>Check first</h2><p class="soft">{_e(bfault.STANDSTILL_LINE)}</p><ol>' + ''.join(
        f'<li>{_e(c["short"])} <span class="soft">{_e(c["cause"])}'
        + (', answered' if c.get('answered') else '') + '</span></li>' for c in cs) + '</ol>'


def _setup_lines(view):
    """The result of a set-up check: the headline with its conditions and one row per pass."""
    if not view.get('available'):
        return f'<p class="big">The set-up check could not be shown: {_e(view["reason"])}.</p>'
    h = view['headline']
    out = [f'<p class="big">{_e(h.get("short") or h["text"])}</p>']
    out += [f'<p>{_e(t)}</p>' for t in (h.get('conditions') or [])
            if isinstance(t, str)] if isinstance(h.get('conditions'), list) else (
                [f'<p>{_e(h["conditions"])}</p>'] if h.get('conditions') else [])
    out += [f'<p>{_e(view[k])}</p>' for k in ('scope_short', 'doubled_short', 'closest_counts')
            if view.get(k)]
    rows = [(bpl.um_pass_words(p['pass_name']),
             p['closest']['name'] if p['closest'] else p['not_checked'] or 'no margin',
             p['closest']['margin'] if p['closest'] else '') for p in view['passes']]
    # the last checked passes when there are more than the page holds
    out.append(_table(('Pass', 'Closest to an entered or published limit', 'Room to the limit'),
                      rows[-MAX_ROWS:]))
    out.append(_more(len(rows) - MAX_ROWS, 'passes'))
    if view.get('trust_line'):
        out.append(f'<p>{_e(view["trust_line"])}</p>')
    return ''.join(out)


def _cause_lines(s):
    hl = s['headline']
    out = [f'<p>{_e(hl["screened"])}</p>', f'<p class="big">{_e(hl.get("lead") or hl["text"])}</p>']
    out += [f'<p>{_e(t)}</p>' for t in [hl.get('also')] + list(hl.get('limits') or []) if t]
    if s.get('fault_kind'):
        rows = [(r['name'], r['standing_words']) for r in s['fault_view']['rows']]
    else:
        by = {c['id']: c for c in s['causes']}
        rows = [(by[i]['name'], by[i]['standing_words']) for i in s['shortlist_ids']]
    half = MAX_ROWS - 1
    out.append(_table(('Cause', 'Against what was entered'), rows[:half]))
    out.append(_more(len(rows) - half, 'causes'))
    t = s['trust']
    out.append(f'<p><strong>Trust level: {TRUST_WORDS[t["level"]]}.</strong> '
               f'{_e(t.get("short") or "")}</p>')
    return ''.join(out)


def source_codes(html):
    """The source codes a report's text uses, in the order of the source list."""
    text = re.sub(r'<style.*?</style>|<[^>]+>', ' ', html, flags=re.S)
    words = set(re.findall(r'[A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*', text))
    return [i for i in bprod.sources() if i in words]


def _key(codes):
    if not codes:
        return '<p>This report uses no source codes: its sources are named in full.</p>'
    ex = codes[0]
    return (f'<p>A code such as {_e(ex)} names a published source: “{_e(_cut(bprod.sources()[ex].title, 90))}”. '
            f'The {len(codes)} code{"s" if len(codes) != 1 else ""} of this report '
            f'{"are" if len(codes) != 1 else "is"} listed at the end of the full report. Letters beside a code say how the '
            'source was read: ' + ', '.join(f'{k} {w}' for k, w in READ_KEY) + '.</p>')


TITLES = {'causes': 'Marks and bands on the strip: what could cause them', 'setup': 'Set-up check'}


def title(result):
    if kind_of(result) == 'fault':
        return result['fault_view']['kind_words'] + ': causes from published rules'
    return TITLES[kind_of(result)]


def first_page(result, codes=(), run=None):
    """The first page as HTML (``<h1>`` and ``<div class="repfront">``)."""
    run = run or {}
    kind = kind_of(result)
    # a part of the summary that cannot be drawn and is not on this page (a drawing of an older
    # result) does not stop the page; the app reports it with the summary itself
    with vparts.guarded(lambda: None):
        # a lean set-up run (``setup_lean``) has the set-up summary too
        s = bpl.setup_summary(result) if kind == 'setup' else bpl.plain_summary(result)
    answers = _answers(result)
    items, left = _front_answers(result, answers)
    is_, is_not = IS_WORDS[kind]
    out = ['<dl>', f'<dt>Case</dt><dd><strong>{_e(result["case_name"])}</strong></dd>',
           f'<dt>Date of the run</dt><dd>{_e(run_date(run["date"]) if run.get("date") else NO_DATE)}</dd>',
           f'<dt>Version</dt><dd>{_e(_version(run.get("version")))}</dd>',
           f'<dt>Inputs</dt><dd>{_e(inputs_line(result))}</dd></dl>', '<h2>The result</h2>']
    if kind == 'setup':
        out.append(_setup_lines(s['setup_view']))
    else:
        out.append(_cause_lines(s))
        sc = result.get('setup_check')
        if kind == 'causes' and isinstance(sc, dict) and not sc.get('not_supplied'):
            with vparts.guarded(lambda: None):
                v = bpl.setup_view(result)
            if v.get('available') and v['headline'].get('short'):
                # with the condition of its number, in the page's words (``screen_text``)
                cond = v['headline'].get('conditions')
                line = v['headline']['short']
                if isinstance(cond, str) and cond:
                    line = f'{line.rstrip(".")} ({cond}).'
                out.append(f'<p><strong>Set-up check.</strong> {_e(bpl.screen_text(line))} '
                           f'{_e(bpl.screen_text(v["closest_counts"]))}</p>')
        out.append(_checks(s))
    out.append(f'<h2>What this is, and what it is not</h2><p>It is {_e(is_)} '
               f'It is not {_e(is_not)}</p>')
    out.append('<h2>What was entered</h2><ul>' + ''.join(
        f'<li>{_e(w)}: <strong>{_e(v)}</strong></li>' for w, v in items) + '</ul>')
    rest = len(answers) - len(items)
    if rest:
        out.append(f'<p class="soft">{rest} more value{"s" if rest != 1 else ""} of the case'
                   + (f', {left} of them entered,' if left and left != rest else '')
                   + f' {"are" if rest != 1 else "is"} in the full report under “{ENTERED_TITLE}”.</p>')
    out.append('<h2>Key to the source codes</h2>' + _key(codes))
    return f'<h1>{_e(title(result))}</h1><div class="repfront">' + ''.join(out) + '</div>'


# ------------------------------------------------------------------------------ the appendices
WHOSE_TITLES = (('given', 'Entered by the user'), ('start', 'From the starting point'),
                ('case', 'Other values of the case'))


def entered_appendix(result):
    unshown = []
    answers = _answers(result, unshown)
    app = any(x[3] != 'case' for x in answers)
    out = [f'<section class="entered keyed"><h2>{ENTERED_TITLE}</h2>']
    for who, head in WHOSE_TITLES:
        rows = [x for x in answers if x[3] == who]
        if not rows:
            continue
        if app:
            out.append(f'<h3>{head} ({len(rows)})</h3>')
        out.append('<table><thead><tr><th scope="col">Question</th><th scope="col">Answer</th></tr>'
                   '</thead><tbody>' + ''.join(
                       f'<tr><td>{_e(w)}</td><td>{_e(v)}{f" ({o})" if o else ""}</td></tr>'
                       for _, w, v, _, o in rows) + '</tbody></table>')
    if unshown:
        way = 'setup' if kind_of(result) == 'setup' else 'causes'
        fault = result.get('fault_kind') or bfault.BANDS
        out.append('<p>Not listed, because the case file gives them in a form the questions cannot '
                   'show (for example one value per roll end); they are in the case file: '
                   + _e('; '.join(_wording(q, way, fault).rstrip('?') for q in unshown)) + '.</p>')
    return ''.join(out) + '</section>'


def sources_appendix(codes):
    if not codes:
        return ''
    known = bprod.sources()
    return (f'<section class="srckey keyed"><h2>{SOURCES_TITLE}</h2><table><thead><tr>'
            '<th scope="col">Code</th><th scope="col">Source</th><th scope="col">How it was read'
            '</th></tr></thead><tbody>' + ''.join(
                f'<tr><td><code>{_e(i)}</code></td><td>{_e(known[i].title)}. '
                f'{_e(known[i].urls[0] if known[i].urls else "")}</td>'
                f'<td>{_e(READ_WORDS.get(known[i].read_status, known[i].read_status))} '
                f'({_e(known[i].report_tag)})</td></tr>' for i in codes)
            + '</tbody></table></section>')
