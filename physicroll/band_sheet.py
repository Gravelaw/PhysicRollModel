"""A data sheet to take to the shopfloor (SPEC28 package 7b).

An engineer who collects the values away from the computer downloads, for the way in, starting
point and product chosen in the band app, the list of values the app asks for: what each means,
its unit, the values it may take and what the tool uses when it is left empty. The sheet comes as
an Excel workbook, a JSON file or a page to print; the workbook and the JSON are read back, and
the app shows what it read before any answer changes.

Standard library only. The workbook is written as XML text in a zip (``zipfile``) and read with
``xml.etree`` after the safety rules of SPEC28 7b.4: a file is data, nothing in it is evaluated.

    make(way_in, preset, product, groups, answers)  -> the sheet (head and rows)
    to_xlsx(sheet), to_json(sheet), to_html(sheet)  -> bytes
    read_xlsx(data), read_json(data), read(data)    -> what the file holds, by id
    judge(read, answers, preset, way_in)            -> the review: each row with its status

The sheet is made from the app's own question tables (``band_plain``); nothing is asked that the
form does not ask, and the question tables are not changed. No unit is converted (O32), no
handwriting or free text is read (A6).
"""
from datetime import date
import html
import io
import json
import math
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET

from . import band_faults as bfault
from . import band_history as bhist
from . import band_plain as bpl
from . import band_products as bprod
from .app_name import APP_NAME

FORMAT = 'physicroll.band_sheet.v1'
RENAMED_IDS = {}                       # ids renamed since v1: old id -> new id (none yet)
FORMS = {'xlsx': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'xlsx'),
         'json': ('application/json', 'json'),
         'html': ('text/html', 'html')}
# 7b.4: the file limits (register part 4)
MAX_FILE_BYTES = 700 * 1024            # analyst choice: fits the 1 MiB body in base64
ZIP_MAX_PARTS = 50                     # analyst choice (7b.4)
ZIP_MAX_TOTAL = 20 * 1024 * 1024       # analyst choice (7b.4)
ZIP_MAX_PART = 5 * 1024 * 1024         # analyst choice (7b.4)
ZIP_MAX_RATIO = 100                    # analyst choice (7b.4)
MAX_ROWS = 3000                        # analyst choice (7b.4)
MAX_CELL = 500                         # analyst choice (7b.4)
JSON_MAX_DEPTH = 6                     # analyst choice (7b.4)
EXTRA_ITEMS = 3                        # analyst choice: empty list entries beyond the start's
MAX_COLS = 60                          # columns of a row that are looked at (extra ones ignored)
NAME_MAX = 200                         # the case name, as the app takes it

WAY_TITLES = {w[0]: w[1] for w in bpl.WAYS_IN}
STEP_TITLES = dict(bpl.STEPS)
# sheet names may not hold "?" (Excel refuses it), so the step titles lose their question mark
SHEET_NAMES = {'see': 'What do you see', 'rolling': 'What are you rolling', 'mill': 'Your mill'}
HOW_TO = ('Fill in only what you know.',
          'Leave the rest empty: the tool then uses the default shown.',
          'Keep the unit shown: the app does not convert units.',
          'Write "measured" beside each value you measured; empty means estimated.',
          'Upload the file in the app under "Fill in from a data sheet".')
HEAD_IDS = ('sheet_format', 'sheet_tool', 'sheet_made', 'sheet_way_in', 'sheet_start',
            'sheet_product')     # never a question id
CASE_NAME_ID = 'case_name'
ORIGIN_WORDS = ('measured', 'estimated')
UNKNOWN_ID_TEXT = 'the tool does not know this row. Get a new data sheet to enter it.'
NOT_FILLED = 'Fill in on the sheet "Lists"'
WRITE_NUMBER = 'text where a number is needed. Write a number only.'
FILE_DAMAGED_TEXT = 'This file is damaged and could not be read. Get a new data sheet.'
PASSWORD_TEXT = 'This workbook is protected with a password. Save it without one.'
PART_TOO_LARGE_TEXT = ('A part of this workbook is larger than 5 MB, too large for a data sheet. '
                       'Get a new data sheet.')
SKIPPED = ('blocked_nozzles',)         # a view of the nozzle levels in the form, never typed

QALL = dict(bpl.QUESTION_BY_ID, **bpl.RECIPE_QUESTION_BY_ID)
# issue 73: {question id: (choice question id, choice values)} of the values a choice makes
# necessary (their default text says so)
NEEDED_WITH = bpl.needed_with_choice()

# the words of the review (7b.3)
STATUS_WORDS = {'accepted': 'accepted', 'out_of_range': 'out of range',
                'not_understood': 'not understood', 'unit': 'unit does not match',
                'hidden': 'not asked with your other answers', 'unknown_id': 'unknown id',
                'not_for_way': 'not for this way in', 'empty': 'empty'}
LOOK = ('out_of_range', 'not_understood', 'unit')
UNUSED = ('hidden', 'unknown_id', 'not_for_way')

OTHER_FORMAT_TEXT = 'This sheet was made by another version of the tool; get a new sheet.'
NOT_A_SHEET_TEXT = ('This file is not a data sheet of this app. Choose the Excel workbook or '
                    'the JSON file you got with "Get a data sheet".')
# a macro-enabled workbook (.xlsm) is read like any other: only the cell values of the known
# columns, never the macro part (owner's word of 2026-12-22: a filled sheet saved by an Excel
# that saves macro-enabled by default must still upload); the review says so
MACRO_NOTE = 'This workbook holds macros. The app read only the values and ran nothing.'
TOO_LARGE_TEXT = 'A data sheet is normally far smaller: check that you chose the right file.'


class SheetError(ValueError):
    """A file refused whole, with its reason in plain words."""


# ============================================================================= helpers
def num_text(x):
    """A number as the sheet writes it: whole numbers without a point, others in the shortest
    form that reads back to the same double."""
    if isinstance(x, bool):
        return 'yes' if x else 'no'
    if isinstance(x, int):
        return str(x)
    x = float(x)
    if x.is_integer() and abs(x) < 1e15:
        return str(int(x))
    return repr(x)


def _readable(x):
    """A number for a sentence: at most six significant figures, thousands set apart."""
    if isinstance(x, int) or (isinstance(x, float) and x.is_integer() and abs(x) < 1e15):
        t = f'{int(x):,}'.replace(',', '\u00a0')       # a space that does not break
        return t if abs(int(x)) >= 10000 else t.replace('\u00a0', '')
    t = f'{x:.6g}'
    if 'e' in t:
        return t
    whole, _, frac = t.partition('.')
    if abs(float(x)) >= 10000:
        whole = f'{int(whole):,}'.replace(',', '\u00a0')
    return whole + ('.' + frac if frac else '')


def _unit(q):
    return bpl.unit_label(q.unit) if q.unit else ''


def _with_unit(text, label):
    return f'{text} {label}' if label else text


def _wording(q, way):
    w = bpl.SETUP_WORDS
    if way == 'setup':
        if q.id == 'route':
            return w['route_wording']
        return (w.get('wordings') or {}).get(q.id) or q.wording
    return q.wording


def _help(q, way):
    """The whole help: a sheet has no folds, so what the page puts behind "More about this
    question" follows the short help (issue 88, family 9)."""
    w = bpl.SETUP_WORDS
    if way == 'setup':
        if q.id == 'route':
            return w['route_help']
        if q.id == 'product':
            return bpl.help_text(w['product_help'], w['product_help_more'])
        if q.id in w['helps']:
            return bpl.help_text(w['helps'][q.id], w['helps_more'][q.id])
    return q.full_help


def _choice_label(choices, v):
    for value, label in choices:
        if value == v:
            return label
    return None


def value_text(q, v):
    """A display value (the form's units) as the text of a cell."""
    if v is None:
        return ''
    kind = getattr(q, 'kind', 'number')
    if isinstance(v, str) and kind != 'choice':
        return v                                     # text as typed (a cell filled by hand)
    if kind == 'choice':
        lab = _choice_label(q.choices, v)
        if lab is None and isinstance(v, list):      # passes named by a case file (ac_passes)
            return '; '.join(str(x) for x in v) + ';'
        return lab if lab is not None else (num_text(v) if isinstance(v, (int, float))
                                            else str(v))
    if kind == 'yesno':
        return 'yes' if v else 'no'
    if kind == 'ticks':                              # issue 95: the labels ticked, with ";"
        if not isinstance(v, list):
            return str(v)
        return '; '.join(_choice_label(q.choices, x) or str(x) for x in v)
    if kind in ('numbers', 'positions', 'nozzles'):
        return '; '.join(num_text(x) for x in v) if isinstance(v, list) else str(v)
    if kind == 'list':
        n = len(v) if isinstance(v, list) else 0
        return f'{n} entr{"y" if n == 1 else "ies"}'
    if kind == 'number':
        return num_text(v)
    return str(v)


def _range_text(q):
    unit = q.unit
    if q.kind == 'number' and unit and unit != 'pos_mm':
        lab = bpl.unit_label(unit)
        lo = None if q.lo_si is None else bpl.from_si(q.lo_si, unit)
        hi = None if q.hi_si is None else bpl.from_si(q.hi_si, unit)
        whole = unit in bpl.INTEGER_UNITS
        if lo is not None and q.lo_si is not None and 0 < q.lo_si <= 1e-6:
            t = 'more than 0'
            t = t + (f', up to {_with_unit(_readable(hi), lab)}' if hi is not None else '')
        elif lo is not None and hi is not None:
            t = f'{_readable(lo)} to {_with_unit(_readable(hi), lab)}'
        elif lo is not None:
            t = f'at least {_with_unit(_readable(lo), lab)}'
        elif hi is not None:
            t = f'up to {_with_unit(_readable(hi), lab)}'
        else:
            t = 'a number'
        return t + (' (a whole number)' if whole else '')
    if q.kind == 'number':
        return 'a whole number' if unit in bpl.INTEGER_UNITS else 'a number'
    if q.kind == 'choice':
        return 'one of the choices'
    if q.kind == 'ticks':
        return 'one or more of the choices, separated by ;'
    if q.kind == 'yesno':
        return 'yes or no'
    if q.kind == 'nozzles':
        return ('the flow level of each nozzle in order (1 = full flow, 0 = blocked), '
                'separated by ;')
    if q.kind in ('numbers', 'positions'):
        return 'numbers separated by ;'
    if q.kind == 'list':
        return 'a list: one row per entry on the sheet "Lists"'
    return 'text'


def _field_range(f):
    if f.kind == 'choice':
        return 'one of the choices'
    if f.kind == 'yesno':
        return 'yes or no'
    if f.kind == 'numbers':
        return 'numbers separated by ;'
    if f.kind == 'text':
        return 'text'
    return 'a whole number' if f.unit in bpl.INTEGER_UNITS else 'a number'


def _shown(q, pre_values):
    """The page's ``shown``: a question whose answer the starting point cannot hold is not
    asked (a section the form may create counts as a place for it)."""
    if q.unknown != 'preset':
        return True
    if q.id in pre_values:
        return True
    for sec in bpl.SECTIONS:
        if q.key.startswith(sec + '.'):
            parent = sec.rsplit('.', 1)[0] if '.' in sec else ''
            if not parent:
                return True
            for k in pre_values:
                qq = QALL.get(k)
                if qq is not None and qq.key.startswith(parent + '.'):
                    return True
    return False


def _family(values):
    o = values.get('orientation')
    if o == 'longitudinal':
        return 'lengthwise'
    return 'transverse' if o else None


def _is_foil(values):
    g = values.get('exit_gauge')
    return isinstance(g, (int, float)) and not isinstance(g, bool) and g < 100


FAMILY_WORDS = {'lengthwise': 'only for stripes along the strip',
                'transverse': 'only for marks across the strip',
                'foil': 'only for foil (exit gauge below 100 µm)'}


def _condition(q, way, values):
    """The words "only if ..." of a question that the other answers may hide."""
    parts = []
    if q.show_if:
        dep = QALL.get(q.show_if[0])
        labs = [(_choice_label(dep.choices, v) or str(v)) for v in q.show_if[1]] if dep else []
        if dep is not None:
            parts.append(f'only if "{_wording(dep, way)}" is ' + ' or '.join(f'"{x}"'
                                                                           for x in labs))
    for k, dep, vs in q.kind_show:                         # issue 101
        d = QALL[dep]
        if k == _kind(values) and None not in vs and values.get(dep) not in vs:
            parts.append(f'only if "{_wording(d, way)}" is '
                         + ' or '.join(f'"{_choice_label(d.choices, v) or v}"' for v in vs))
    if q.show_rule:
        parts.append(bpl.SHOW_RULES[q.show_rule])         # issue 95 rank 9
    kinds = bpl.fault_kinds_of(q) if q.step == 'see' else ()
    if kinds and bfault.BANDS not in kinds and _kind(values) not in kinds:
        # issue 95 (rank 2): a question of another kind of fault, on the band sheet
        parts.append(f'only if "{_wording(bpl.QUESTION_BY_ID["fault_kind"], way)}" is '
                     + ' or '.join(f'"{bfault.KIND_WORDS[k]}"' for k in kinds))
    if q.step == 'see' and q.family != 'both' and _kind(values) == bfault.BANDS:
        fam = _family(values)
        if q.family == 'foil' and not _is_foil(values):
            parts.append(FAMILY_WORDS['foil'])
        elif q.family != 'foil' and fam is None:
            parts.append(FAMILY_WORDS[q.family])
    return '; '.join(parts)


def _kind(values):
    """The kind of fault of the answers (issue 95, rank 2): bands when none is chosen."""
    k = values.get('fault_kind')
    return k if k in bfault.KIND_IDS else bfault.BANDS


def _kind_text(q, values, which):
    """The wording ('wording') or help ('help') of a reused question of step 1 in the words of
    the kind of fault chosen, else None."""
    for k, w, h in q.kind_words:
        if k == _kind(values):
            return w if which == 'wording' else bpl.help_text(h, q.more_of(k))
    return None


def _obs_ok(q, values):
    """The page's ``obsVisible`` for a sheet: with no kind of band chosen both kinds are in."""
    if q.family == 'both':
        return True
    fam = _family(values)
    if q.family == 'foil':
        return fam != 'transverse' and (fam is None or _is_foil(values))
    return fam is None or q.family == fam


def group_choices(way_in):
    """The groups the download dialog offers to tick: (id, title) in the form's order."""
    out = []
    if way_in == 'setup':
        out += [(g[0], g[1]) for g in bpl.SETUP_MILL_FOLDS]
        out += [(g[0], g[1]) for g in bpl.RECIPE_FOLDS if g[0] == 'recipe_values']
    out += [(g[0], g[1]) for g in bpl.ADDON_GROUPS]
    return out


def asked_ids(way_in):
    """Every question id the form of a way in can ask (whatever the other answers)."""
    if way_in == 'setup':
        ids = [q.id for q in bpl.QUESTIONS if q.step != 'see'] + [q.id for q in
                                                                  bpl.RECIPE_QUESTIONS]
    else:
        ids = [q.id for q in bpl.QUESTIONS if q.id not in bpl.SETUP_ONLY_IDS]
    return [i for i in ids if i not in SKIPPED]


# ============================================================================= the plan
def _plan(way, values, pre_values, groups):
    """[(step, group title, [questions])] in the form's order (``05_input.js``)."""
    Q = bpl.QUESTION_BY_ID
    out = []

    def add(step, title, qs):
        qs = [q for q in qs if q is not None and q.id not in SKIPPED]
        if qs:
            out.append((step, title, qs))

    def rest_groups(step, qs):
        seen = []
        for q in qs:
            if q.group not in seen:
                seen.append(q.group)
        for g in seen:
            add(step, 'Other values' if g == 'More details' else g,
                [q for q in qs if q.group == g])

    if way == 'causes':
        # issue 95 (rank 2): "What kind of fault is it?" first; bands (or nothing chosen) give
        # the band questions as before and, last, one group per other kind with its own
        # questions ("only if" that kind); another kind gives its questions in its words
        kind = _kind(values)
        add('see', bpl.FAULT_GROUP, [Q['fault_kind']])
        obs = [q for q in bpl.QUESTIONS if q.step == 'see'
               and q.id not in ('orientation', 'fault_kind')]
        hist = [q for q in obs if q.group == bpl.HISTORY_GROUP]
        if kind == bfault.BANDS:
            band = [q for q in obs if bfault.BANDS in bpl.fault_kinds_of(q)]
            add('see', 'Ask first', [Q['orientation']] + [q for q in band if q.ask_first
                                                           and _obs_ok(q, values)])
            more = [q for q in band if not q.ask_first and _obs_ok(q, values)]
            add('see', 'More details', [q for q in more if q.group != bpl.HISTORY_GROUP])
            # issue 95: what changed before it started, the last sub-group of "More details"
            add('see', bpl.HISTORY_GROUP, hist)
            for k, title in bpl.FAULT_KIND_GROUPS.items():
                add('see', title, [q for q in obs if bpl.fault_kinds_of(q)[0] == k])
        else:
            add('see', bpl.FAULT_KIND_GROUPS[kind],
                [Q[i] for i in bpl.FAULT_KIND_ORDER[kind]])
            add('see', bpl.HISTORY_GROUP, hist)
    pass_qs = [Q[i] for i in ('entry_gauge', 'exit_gauge', 'strip_width', 'exit_speed')
               if _shown(Q[i], pre_values)]
    add('rolling', 'The product', [Q['product']])
    if way == 'setup':
        R = bpl.RECIPE_QUESTION_BY_ID
        route = [R['recipe_mode']]
        if values.get('recipe_mode') == 'propose':          # O31
            route += [R['recipe_stock'], R['recipe_product_gauge'], R['recipe_transfer']]
        add('rolling', 'The route', route + [Q['route']])
        if values.get('recipe_mode') == 'propose':
            fold = [g for g in bpl.RECIPE_FOLDS if g[0] == 'recipe_choose'][0]
            add('rolling', fold[1], [R[i] for i in fold[3]])
        add('rolling', bpl.SETUP_WORDS['pass_heading'], pass_qs)
        add('rolling', 'Alloy and temper', [Q['alloy'], Q['temper']])
        g = bpl.SETUP_ADDON_GROUPS[0]
        add('rolling', g[1], [Q[i] for i in g[3]])
    else:
        add('rolling', 'The pass where the bands show', pass_qs)
        add('rolling', 'Alloy and temper', [Q['alloy'], Q['temper']])
        add('rolling', 'The route', [Q['route']])
    rest_groups('rolling', [q for q in bpl.QUESTIONS if q.step == 'rolling' and not q.ask_first
                            and q.id not in bpl.ADDON_BY_QUESTION
                            and q.id not in ('product', 'alloy', 'temper', 'route')
                            and _shown(q, pre_values)])
    add('mill', 'The key mill values', [q for q in bpl.QUESTIONS if q.step == 'mill'
                                        and q.ask_first and q.kind != 'nozzles'
                                        and _shown(q, pre_values)])
    add('mill', 'Spray header', [Q['nozzle_levels']])
    rest_groups('mill', [q for q in bpl.QUESTIONS if q.step == 'mill' and not q.ask_first
                         and q.id not in bpl.ADDON_BY_QUESTION and _shown(q, pre_values)])
    if way == 'setup':
        for g in bpl.SETUP_MILL_FOLDS:
            if g[0] in groups:
                add('mill', g[1], [Q[i] for i in g[3]])
        for g in bpl.RECIPE_FOLDS:
            if g[0] == 'recipe_values' and g[0] in groups:
                add('mill', g[1], [bpl.RECIPE_QUESTION_BY_ID[i] for i in g[3]])
    moved = set(bpl.SETUP_ADDON_GROUPS[0][3]) if way == 'setup' else set()
    for g in bpl.ADDON_GROUPS:
        if g[0] in groups:
            add('mill', g[1], [Q[i] for i in g[3] if i not in moved and _shown(Q[i], pre_values)])
    return out


# ============================================================================= make
def _product_name(pid):
    for p in bprod.products():
        if p.id == pid:
            return p.name
    return None


def _default(q, pre_values, preset_label, literature, way=None):
    """(default text, where it comes from) by the question's ``unknown`` rule (7b.1)."""
    v = pre_values.get(q.id)
    lab = _unit(q)
    if q.unknown == 'preset':
        text = _with_unit(value_text(q, v), lab if q.kind == 'number' else '') if v is not None \
            else 'none'
        src = f'typical value of the starting point: {preset_label}'
        lit = literature.get(q.id) if literature else None
        if lit is not None and lit[0] != v:
            src += (f'; literature value for {lit[1]}: '
                    f'{_with_unit(value_text(q, lit[0]), lab if q.kind == "number" else "")}, to '
                    'confirm ("Fill in typical values for this product" in the app takes it)')
        return text, src
    if v not in (None, []):
        return (_with_unit(value_text(q, v), lab if q.kind == 'number' else ''),
                f'value of the starting point: {preset_label}')
    if q.unknown == 'empty':
        return 'none', 'none: an empty list'
    if q.id in NEEDED_WITH:
        # issue 73: a value a choice makes necessary is not "not known" when left empty
        dep, vals = NEEDED_WITH[q.id]
        dq = QALL[dep]
        if set(vals) == {v for v, _ in dq.choices}:          # any answer of the choice
            return 'none', f'none: needed when you answer "{_wording(dq, way)}"'
        labs = [_choice_label(dq.choices, v) or str(v) for v in vals]
        if set(labs) <= {'Yes', 'No'}:
            # a bare "Yes" does not say which question: the choice's question is named
            return 'none', (f'none: needed when you answer "{labs[0]}" to '
                            f'"{_wording(dq, way)}"')
        return 'none', 'none: needed when you choose ' + ' or '.join(f'"{x}"' for x in labs)
    return 'none', 'none: if left empty, the tool treats it as not known'


def _bp_route(way_in, preset, answers, pre_answers):
    """The route passes after the first of the case the answers make (``band_plain.
    bp_route``), else of the starting point's case."""
    a = answers if isinstance(answers, dict) and isinstance(answers.get('values'), dict) \
        else pre_answers
    try:
        case = bpl.case_from_answers(dict(a, way_in=way_in), preset)
    except (ValueError, TypeError, KeyError):
        case = preset['case']
    return bpl.bp_route(case)


def _may_apply(rule, product):
    """Whether a question asked for some products only can be asked for this one (None: any). The
    temper may still be filled in on the sheet, so an annealed product's rows say their
    condition."""
    battery = product in bpl.amill.BATTERY
    return (product is None or rule == 'battery_or_annealed'
            or battery == (rule == 'battery_foil'))


def make(way_in, preset, product=None, groups=(), answers=None, tool_version='', made=None):
    """The data sheet for a way in, a starting point (an entry of ``band_plain.presets()`` or
    ``file_preset``) and a product, with the add-on groups to include. ``answers`` (the form's,
    optional) gives the kind of band, the gauge (foil questions) and the route choice."""
    if way_in not in WAY_TITLES:
        raise ValueError('Choose what you want to solve on the front screen.')
    known = {g for g, _ in group_choices(way_in)}
    groups = [g for g in (groups or ()) if g in known]
    pre_answers = bpl.answers_from_case(preset['case'])
    pre_values = pre_answers['values']
    values = dict(pre_values)
    if isinstance(answers, dict) and isinstance(answers.get('values'), dict):
        values.update({k: v for k, v in answers['values'].items() if v is not None})
    product = product if product in bprod.product_ids() else None
    literature = {}
    if product:
        try:
            pd = bpl.product_defaults(product)
            g = pd['values'].get('exit_gauge')
            what = (f'{_product_name(product)} at {num_text(g)} µm' if g is not None
                    else _product_name(product))
            literature = {k: (v, what) for k, v in pd['values'].items()
                          if v is not None and k != 'product'}
        except (ValueError, TypeError, KeyError):
            literature = {}
    rows = []
    for step, group, qs in _plan(way_in, values, pre_values, groups):
        for q in qs:
            if q.show_rule and not _may_apply(q.show_rule, product or values.get('product')):
                continue                 # issue 95 rank 9
            d, src = _default(q, pre_values, preset['label'], literature, way_in)
            row = {'id': q.id, 'step': STEP_TITLES[step], 'sheet': SHEET_NAMES[step],
                   'group': group, 'kind': q.kind,
                   'wording': _kind_text(q, values, 'wording') or _wording(q, way_in),
                   'help': _kind_text(q, values, 'help') or _help(q, way_in),
                   'unit': _unit(q), 'range': _range_text(q),
                   'choices': [lab for _, lab in q.choices] if q.kind in ('choice', 'ticks')
                   else (['yes', 'no'] if q.kind == 'yesno' else []),
                   'only_if': _condition(q, way_in, values), 'default': d,
                   'default_source': src, 'value': None, 'origin': None,
                   'origin_asked': q.origin_tracked}
            if q.kind == 'list':
                start = pre_values.get(q.id)
                row['fields'] = [{'name': f.name, 'label': q.field_label(f, _kind(values)),
                                  'kind': f.kind,
                                  'unit': bpl.unit_label(f.unit) if f.unit else '',
                                  'range': _field_range(f),
                                  'choices': [lab for _, lab in f.choices] if f.kind == 'choice'
                                  else (['yes', 'no'] if f.kind == 'yesno' else []),
                                  'optional': f.optional or f.kind in ('text', 'yesno', 'numbers'),
                                  'hint': f.hint} for f in q.fields]
                row['items'] = (len(start) if isinstance(start, list) else 0) + EXTRA_ITEMS
                row['values'] = [{} for _ in range(row['items'])]
                if q.id == 'bp_waits':
                    # SPEC30 package 11: one entry per route pass after the first, its pass
                    # written in (the form's rows); no other entry
                    route = _bp_route(way_in, preset, answers, pre_answers)
                    row['items'] = len(route)
                    row['values'] = [{'pass': r['label']} for r in route]
            rows.append(row)
    pname = _product_name(product) if product else None
    return {'sheet': FORMAT, 'tool_version': tool_version or '',
            'made': made or date.today().isoformat(), 'way_in': way_in,
            'way_title': WAY_TITLES[way_in],
            'preset': {'id': preset.get('id'), 'label': preset['label']},
            'product': {'id': product, 'name': pname} if product else None,
            'case_name': None, 'groups': groups, 'rows': rows}


# ============================================================================= JSON
def to_json(sheet):
    """The sheet as one JSON object (``physicroll.band_sheet.v1``): a row per value; a list is
    one row (its origin) plus one row per field of each entry (``route.2.exit_thickness_m``)."""
    rows = []
    for r in sheet['rows']:
        base = {k: r[k] for k in ('id', 'step', 'group', 'kind', 'wording', 'help', 'unit',
                                  'range', 'choices', 'only_if', 'default', 'default_source')}
        if r['kind'] == 'list':
            base['value'] = None
            base['origin'] = r.get('origin') if r['origin_asked'] else None
            rows.append(base)
            for i, item in enumerate(r['values'], 1):
                for f in r['fields']:
                    rows.append({'id': f'{r["id"]}.{i}.{f["name"]}', 'step': r['step'],
                                 'group': r['group'], 'kind': f['kind'],
                                 'wording': f'{r["wording"]}: entry {i}, {f["label"]}',
                                 'help': f['hint'], 'unit': f['unit'], 'range': f['range'],
                                 'choices': f['choices'], 'only_if': '',
                                 'default': '', 'default_source': '',
                                 'value': item.get(f['name']), 'origin': None})
            continue
        v = r.get('value')
        if r['kind'] in ('choice', 'ticks') and v is not None:
            v = value_text(QALL[r['id']], v)
        base['value'] = v
        base['origin'] = r.get('origin') if r['origin_asked'] else None
        rows.append(base)
    out = {'sheet': FORMAT, 'tool_version': sheet['tool_version'], 'made': sheet['made'],
           'way_in': sheet['way_in'], 'preset': sheet['preset'], 'product': sheet['product'],
           'case_name': sheet.get('case_name'),
           'how_to': list(HOW_TO), 'rows': rows}
    return (json.dumps(out, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


# ============================================================================= the workbook
NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NS_R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS_PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'application/vnd.openxmlformats-officedocument.'
# cell styles (indices of cellXfs in styles.xml)
S_PLAIN, S_HEAD, S_SHADE, S_VALUE, S_GROUP, S_ID, S_TITLE, S_TEXT = range(8)
STEP_COLS = (('id', 'id', 24), ('wording', 'Question', 40), ('value', 'Your value', 20),
             ('unit', 'Unit', 12), ('origin', 'Measured or estimated', 15),
             ('default', 'Default if left empty', 24), ('range', 'Allowed values', 28),
             ('help', 'What it means', 70), ('default_source', 'Where the default comes from',
                                              40))
HEADER_VALUE, HEADER_ORIGIN, HEADER_UNIT, HEADER_ID = ('Your value', 'Measured or estimated',
                                                       'Unit', 'id')
STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
          f'<styleSheet xmlns="{NS}">'
          '<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font>'
          '<font><b/><sz val="11"/><name val="Calibri"/></font>'
          '<font><sz val="9"/><color rgb="FF5F6B76"/><name val="Calibri"/></font>'
          '<font><b/><sz val="14"/><name val="Calibri"/></font></fonts>'
          '<fills count="4"><fill><patternFill patternType="none"/></fill>'
          '<fill><patternFill patternType="gray125"/></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FFEEF0F2"/>'
          '<bgColor indexed="64"/></patternFill></fill>'
          '<fill><patternFill patternType="solid"><fgColor rgb="FFD6E0EA"/>'
          '<bgColor indexed="64"/></patternFill></fill></fills>'
          '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
          '<border><left style="thin"><color rgb="FFB4BEC8"/></left><right style="thin">'
          '<color rgb="FFB4BEC8"/></right><top style="thin"><color rgb="FFB4BEC8"/></top>'
          '<bottom style="thin"><color rgb="FFB4BEC8"/></bottom><diagonal/></border></borders>'
          '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
          '</cellStyleXfs><cellXfs count="8">'
          '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
          '<xf numFmtId="0" fontId="1" fillId="3" borderId="1" xfId="0" applyFont="1" '
          'applyFill="1" applyBorder="1" applyAlignment="1"><alignment wrapText="1" '
          'vertical="top"/></xf>'
          '<xf numFmtId="0" fontId="0" fillId="2" borderId="1" xfId="0" applyFill="1" '
          'applyBorder="1" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>'
          # the value cells: white, unlocked, formatted as text (a typed "1-2" stays text)
          '<xf numFmtId="49" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" '
          'applyBorder="1" applyAlignment="1" applyProtection="1"><alignment wrapText="1" '
          'vertical="top"/><protection locked="0"/></xf>'
          '<xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" '
          'applyFill="1"/>'
          '<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" '
          'applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>'
          '<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
          '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
          '<alignment wrapText="1" vertical="top"/></xf>'
          '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/>'
          '</cellStyles></styleSheet>')


def _col(n):
    """1 -> A, 27 -> AA."""
    s = ''
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


_BAD_XML = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]')


def _x(text):
    return html.escape(_BAD_XML.sub(' ', str(text)), quote=True)


class _Sheet:
    """One worksheet being written: rows of (style, text) cells."""

    def __init__(self, name, widths, freeze=False):
        self.name, self.widths, self.freeze = name, widths, freeze
        self.rows = []                      # [(height or None, [(text or None, style)])]
        self.valid = []                     # (sqref, formula1)
        self.merges = []

    def add(self, cells, height=None):
        self.rows.append((height, cells))
        return len(self.rows)

    def xml(self):
        out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n',
               f'<worksheet xmlns="{NS}" xmlns:r="{NS_R}">',
               '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>', '<sheetViews>']
        if self.freeze:
            out.append('<sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
                       'activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" '
                       'activeCell="C2" sqref="C2"/></sheetView>')
        else:
            out.append('<sheetView workbookViewId="0"/>')
        out.append('</sheetViews><sheetFormatPr defaultRowHeight="15"/><cols>')
        for i, w in enumerate(self.widths, 1):
            out.append(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>')
        out.append('</cols><sheetData>')
        for r, (height, cells) in enumerate(self.rows, 1):
            ht = f' ht="{height}" customHeight="1"' if height else ''
            out.append(f'<row r="{r}"{ht}>')
            for c, (text, style) in enumerate(cells, 1):
                if text is None and style == S_PLAIN:
                    continue
                ref = f'{_col(c)}{r}'
                if text is None or text == '':
                    out.append(f'<c r="{ref}" s="{style}"/>')
                else:
                    out.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t '
                               f'xml:space="preserve">{_x(text)}</t></is></c>')
            out.append('</row>')
        out.append('</sheetData>')
        out.append('<sheetProtection sheet="1" objects="1" scenarios="1" formatColumns="0" '
                   'formatRows="0"/>')
        if self.merges:
            out.append(f'<mergeCells count="{len(self.merges)}">' + ''.join(
                f'<mergeCell ref="{m}"/>' for m in self.merges) + '</mergeCells>')
        if self.valid:
            out.append(f'<dataValidations count="{len(self.valid)}">')
            for sqref, formula in self.valid:
                out.append('<dataValidation type="list" errorStyle="warning" allowBlank="1" '
                           f'showInputMessage="1" showErrorMessage="1" sqref="{sqref}">'
                           f'<formula1>{_x(formula)}</formula1></dataValidation>')
            out.append('</dataValidations>')
        out.append('<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" '
                   'footer="0.3"/><pageSetup paperSize="9" orientation="landscape" '
                   'fitToWidth="1" fitToHeight="0"/></worksheet>')
        return ''.join(out)


def _height(texts_widths):
    """A row height that shows wrapped text whole (Excel does not fit it by itself)."""
    lines = 1
    for text, width in texts_widths:
        if not text:
            continue
        per = max(8, int(width * 1.15))
        n = sum(max(1, math.ceil(len(part) / per)) for part in str(text).split('\n'))
        lines = max(lines, n)
    return None if lines == 1 else min(409, 15 * lines)


class _Lists:
    """Drop-down choice lists too long (or with commas) for an inline list: written on the
    "About" sheet and referenced."""

    def __init__(self):
        self.cols = []                      # [(title, [labels])]

    def formula(self, title, labels):
        inline = ','.join(labels)
        if len(inline) <= 250 and not any(',' in x or '"' in x for x in labels):
            return f'"{inline}"'
        for i, (t, labs) in enumerate(self.cols):
            if labs == labels:
                break
        else:
            self.cols.append((title, labels))
            i = len(self.cols) - 1
        c = _col(ABOUT_LIST_COL + i)
        return f"'About'!${c}${ABOUT_LIST_ROW}:${c}${ABOUT_LIST_ROW + len(labels) - 1}"


ABOUT_LIST_COL = 2                    # the choice lists on "About": from column B,
ABOUT_LIST_ROW = 20                   # below the head (its rows are fixed: see _about)"


def to_xlsx(sheet):
    """The sheet as an Excel workbook: "About" (head, how to fill it in, the name of the case),
    one sheet per step, "Lists" (one block per list). Shaded columns are locked, "Your value"
    and "Measured or estimated" are white and unlocked; each sheet is protected without a
    password (O27). No formula, no macro, no external link, no conditional formatting."""
    lists = _Lists()
    widths = [w for _, _, w in STEP_COLS]
    col_of = {k: i for i, (k, _, _) in enumerate(STEP_COLS)}
    steps, order = {}, []
    lists_sheet = _Sheet('Lists', [16] + [18] * 12)
    lists_sheet.add([('Each block is one list of the form: fill one row per entry and leave the '
                      'rows you do not need empty. Keep the unit shown in the column head.',
                      S_TEXT)])
    lists_sheet.merges.append('A1:H1')
    for r in sheet['rows']:
        st = steps.get(r['sheet'])
        if st is None:
            st = steps[r['sheet']] = _Sheet(r['sheet'], widths, freeze=True)
            order.append(r['sheet'])
            st.add([(lab, S_HEAD) for _, lab, _ in STEP_COLS], 30)
            st.group = None
        if st.group != r['group']:
            st.group = r['group']
            st.add([(None, S_GROUP), (r['group'], S_GROUP)] + [(None, S_GROUP)] *
                   (len(STEP_COLS) - 2), 20)
        word = r['wording'] + (f'\n({r["only_if"]})' if r['only_if'] else '')
        rng = r['range'] + ((': ' + '; '.join(r['choices']) if len(r['choices']) <= 8 else
                             ' (the drop-down lists them)') if r['kind'] == 'choice' else
                            (': ' + '; '.join(r['choices']) if r['kind'] == 'ticks' else ''))
        cells = {'id': (r['id'], S_ID), 'wording': (word, S_SHADE), 'unit': (r['unit'], S_SHADE),
                 'default': (r['default'], S_SHADE), 'range': (rng, S_SHADE),
                 'help': (r['help'], S_SHADE),
                 'default_source': (r['default_source'], S_SHADE)}
        if r['kind'] == 'list':
            cells['value'] = (NOT_FILLED, S_SHADE)
        else:
            cells['value'] = (value_text(QALL[r['id']], r.get('value'))
                              if r.get('value') is not None else None, S_VALUE)
        cells['origin'] = ((r.get('origin') or None, S_VALUE) if r['origin_asked']
                           else (None, S_SHADE))
        row = [cells[k] for k, _, _ in STEP_COLS]
        n = st.add(row, _height([(row[i][0], widths[i]) for i in range(len(row))]))
        vref = f'{_col(col_of["value"] + 1)}{n}'
        if r['kind'] in ('choice', 'yesno') and r['choices']:
            st.valid.append((vref, lists.formula(r['wording'], r['choices'])))
        if r['origin_asked']:
            st.valid.append((f'{_col(col_of["origin"] + 1)}{n}', '"measured,estimated"'))
        if r['kind'] == 'list':
            _list_block(lists_sheet, r, lists)
    about = _about(sheet, lists)
    sheets = [about] + [steps[n] for n in order] + ([lists_sheet] if len(lists_sheet.rows) > 1
                                                    else [])
    return _zip(sheets)


def _list_block(ls, r, lists):
    nf = len(r['fields'])
    n = ls.add([(None, S_PLAIN)])
    n = ls.add([(None, S_GROUP), (f'{r["wording"]} ({r["sheet"]}, {r["group"]})', S_GROUP)] +
               [(None, S_GROUP)] * (nf - 1), 20)
    wide = _col(1 + max(nf, 6))
    ls.merges.append(f'B{n}:{wide}{n}')
    hints = ' '.join(f'{f["label"]}: {f["hint"].rstrip(".")}.' for f in r['fields']
                     if f['hint'])
    text = r['help'] + (f'\nWhat each column means. {hints}' if hints else '')
    n = ls.add([(None, S_PLAIN), (text, S_TEXT)], _height([(text, 18 * max(nf, 6))]))
    ls.merges.append(f'B{n}:{wide}{n}')
    ls.add([('entry', S_HEAD)] + [(f['label'] + (f' ({f["unit"]})' if f['unit'] else '') +
                                   ('' if f['optional'] else ', needed'), S_HEAD)
                                  for f in r['fields']],
           _height([(f['label'] + ' (' + f['unit'] + '), needed', 18) for f in r['fields']]))
    ls.add([(f'{r["id"]}.fields', S_ID)] + [(f['name'], S_ID) for f in r['fields']])
    for i in range(1, r['items'] + 1):
        item = r['values'][i - 1] if i - 1 < len(r['values']) else {}
        q = QALL[r['id']]
        fq = {f.name: f for f in q.fields}
        n = ls.add([(f'{r["id"]}.{i}', S_ID)] + [
            (value_text(fq[f['name']], item.get(f['name'])) if item.get(f['name']) is not None
             else None, S_VALUE) for f in r['fields']])
        for k, f in enumerate(r['fields']):
            if f['choices']:
                ls.valid.append((f'{_col(2 + k)}{n}', lists.formula(f['label'], f['choices'])))


def _about(sheet, lists):
    ab = _Sheet('About', [16, 34, 52, 26] + [34] * max(0, len(lists.cols) - 3))
    ab.add([(None, S_PLAIN), (f'Data sheet for {APP_NAME}', S_TITLE)], 24)
    ab.add([(None, S_PLAIN), ('How to fill this in', S_GROUP), (None, S_GROUP)])
    for i, line in enumerate(HOW_TO, 1):
        ab.add([(None, S_PLAIN), (f'{i}. {line}', S_TEXT)])
        ab.merges.append(f'B{len(ab.rows)}:D{len(ab.rows)}')
    ab.add([(None, S_PLAIN)])
    ab.add([(HEADER_ID, S_HEAD), ('What', S_HEAD), (HEADER_VALUE, S_HEAD), ('code', S_HEAD)])
    prod = sheet['product'] or {}
    for key, what, value, code in (
            ('sheet_format', 'Sheet format', FORMAT, ''),
            ('sheet_tool', 'Made by', sheet['tool_version'], ''),
            ('sheet_made', 'Made on', sheet['made'], ''),
            ('sheet_way_in', 'Way in', sheet['way_title'], sheet['way_in']),
            ('sheet_start', 'Starting point', sheet['preset']['label'],
             sheet['preset']['id'] or ''),
            ('sheet_product', 'Product', prod.get('name') or 'not chosen', prod.get('id') or '')):
        ab.add([(key, S_ID), (what, S_SHADE), (value, S_SHADE), (code, S_ID)])
    ab.add([(CASE_NAME_ID, S_ID), ('Name of this case (optional, for example coil 4711)',
                                   S_SHADE), (sheet.get('case_name') or None, S_VALUE),
            (None, S_SHADE)])
    if lists.cols:
        ab.add([(None, S_PLAIN)])
        ab.add([(None, S_PLAIN), ('Choices of the drop-downs (the sheets use these lists: do not '
                                  'change them)', S_GROUP)])
        ab.merges.append(f'B{len(ab.rows)}:D{len(ab.rows)}')
        ab.add([(None, S_PLAIN)] + [(f'{t}', S_HEAD) for t, _ in lists.cols])
        assert len(ab.rows) + 1 == ABOUT_LIST_ROW, len(ab.rows)
        for k in range(max(len(labs) for _, labs in lists.cols)):
            ab.add([(None, S_PLAIN)] + [(labs[k] if k < len(labs) else None,
                                         S_SHADE if k < len(labs) else S_PLAIN)
                                        for _, labs in lists.cols])
    return ab


def _zip(sheets):
    buf = io.BytesIO()
    over = ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{CT}'
                   'spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets) + 1))
    parts = {
        '[Content_Types].xml':
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
            'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/xl/workbook.xml" ContentType="{CT}spreadsheetml.sheet.main+'
            f'xml"/><Override PartName="/xl/styles.xml" ContentType="{CT}spreadsheetml.styles+'
            f'xml"/>{over}</Types>',
        '_rels/.rels':
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<Relationships xmlns="{NS_PKG}"><Relationship Id="rId1" Type="{NS_R}/'
            'officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml':
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<workbook xmlns="{NS}" xmlns:r="{NS_R}"><bookViews><workbookView activeTab="0"/>'
            '</bookViews><sheets>' + ''.join(
                f'<sheet name="{_x(s.name)}" sheetId="{i}" r:id="rId{i}"/>'
                for i, s in enumerate(sheets, 1)) + '</sheets></workbook>',
        'xl/_rels/workbook.xml.rels':
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<Relationships xmlns="{NS_PKG}">' + ''.join(
                f'<Relationship Id="rId{i}" Type="{NS_R}/worksheet" '
                f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) +
            f'<Relationship Id="rId{len(sheets) + 1}" Type="{NS_R}/styles" '
            'Target="styles.xml"/></Relationships>',
        'xl/styles.xml': STYLES}
    for i, s in enumerate(sheets, 1):
        parts[f'xl/worksheets/sheet{i}.xml'] = s.xml()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))   # the same bytes every time
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, text.encode('utf-8'))
    return buf.getvalue()


# ============================================================================= the printable page
PAGE_CSS = """
:root{--ink:#1b2631;--soft:#5f6b76;--line:#9aa5b1;--box:#ffffff;--paper:#ffffff;--head:#e6edf3}
@media (prefers-color-scheme:dark){:root{--ink:#e6ebe8;--soft:#a7b2bc;--line:#5b6771;
--box:#11181f;--paper:#1b252e;--head:#26323d}}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 system-ui,-apple-system,
"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:52rem;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:.2rem 0 .4rem}h2{font-size:1.15rem;margin:1.4rem 0 .4rem;
padding:.3rem .5rem;background:var(--head);border-radius:4px}
h3{font-size:1rem;margin:1rem 0 .3rem}
.head{border:1px solid var(--line);border-radius:6px;padding:.6rem .8rem;margin:.4rem 0 1rem}
.head p{margin:.2rem 0}.soft{color:var(--soft)}.small{font-size:.85rem}
ol.how{margin:.3rem 0 .3rem 1.2rem;padding:0}
.row{border:1px solid var(--line);border-radius:6px;padding:.5rem .7rem;margin:.45rem 0;
break-inside:avoid}
.row .w{font-weight:600}.row .only{font-style:italic}
.row .help{margin:.15rem 0 .3rem}
.fill{display:flex;flex-wrap:wrap;gap:.4rem .9rem;align-items:center}
.box{display:inline-block;min-width:11rem;height:1.8rem;border:1.5px solid var(--ink);
border-radius:3px;background:var(--box)}
.box.wide{min-width:18rem}.box.name{min-width:20rem}
.tick{display:inline-block}.choices{margin-top:.2rem}
.tick::before{content:"";display:inline-block;width:.95rem;
height:.95rem;border:1.5px solid var(--ink);border-radius:2px;margin-right:.3rem;
vertical-align:-.15rem}
.def{margin-top:.25rem}
.id{font-family:ui-monospace,Consolas,monospace;font-size:.75rem;color:var(--soft)}
table{border-collapse:collapse;width:100%;margin:.3rem 0;font-size:.85rem}
th,td{border:1px solid var(--line);padding:.25rem .35rem;text-align:left;vertical-align:top}
td{height:1.9rem}
.scroll{overflow-x:auto}
@media (max-width:600px){main{padding:12px}.box,.box.wide,.box.name{min-width:0;width:100%}}
@page{size:A4;margin:14mm 12mm}
@media print{body{font-size:10pt;background:#fff;color:#000}main{max-width:none;padding:0}
h2{background:#eee}.row{margin:.3rem 0}.noprint{display:none}}
"""


def to_html(sheet):
    """The printable page: one standalone HTML file (no script, inline style), the rows as
    boxes to write in and tick boxes for the choices, laid out for A4 and readable on a phone.
    It is not read back."""
    e = html.escape
    prod = (sheet['product'] or {}).get('name') or 'not chosen'
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>{APP_NAME} data sheet: {e(sheet["way_title"])}</title><style>{PAGE_CSS}</style>'
           '</head><body><main>',
           f'<h1>Data sheet for {APP_NAME}</h1>',
           '<div class="head"><p><strong>How to fill this in</strong></p><ol class="how">' +
           ''.join(f'<li>{e(x)}</li>' for x in HOW_TO[:4]) +
           '<li>Back at the computer, type the values into the app or into the Excel sheet of '
           'the same choices (this page is not read back).</li></ol>'
           f'<p class="small">For: <strong>{e(sheet["way_title"])}</strong> · starting point: '
           f'<strong>{e(sheet["preset"]["label"])}</strong> · product: '
           f'<strong>{e(prod)}</strong></p>'
           f'<p class="small soft">Made by {e(sheet["tool_version"] or "physicroll")} on '
           f'{e(sheet["made"])} · sheet format {FORMAT}</p>'
           '<p class="fill"><span>Name of this case:</span> <span class="box name"></span></p>'
           '</div>']
    step = group = None
    for r in sheet['rows']:
        if r['step'] != step:
            step, group = r['step'], None
            out.append(f'<h2>{e(r["step"])}</h2>')
        if r['group'] != group:
            group = r['group']
            out.append(f'<h3>{e(group)}</h3>')
        out.append('<div class="row">')
        out.append(f'<div><span class="w">{e(r["wording"])}</span> '
                   f'<span class="id">{e(r["id"])}</span></div>')
        if r['only_if']:
            out.append(f'<div class="small only">({e(r["only_if"])})</div>')
        out.append(f'<div class="help small">{e(r["help"])}</div>')
        if r['kind'] == 'list':
            out.append(_html_list(r))
        else:
            out.append('<div class="fill">')
            many = r['kind'] == 'choice' and len(r['choices']) > 8
            if r['kind'] in ('choice', 'yesno', 'ticks') and not many:
                out.append(''.join(f'<span class="tick">{e(c)}</span>' for c in r['choices']))
            else:
                wide = ' wide' if many or r['kind'] in ('numbers', 'positions', 'nozzles',
                                                        'text') else ''
                out.append(f'<span class="box{wide}"></span>'
                           + (f' <span>{e(r["unit"])}</span>' if r['unit'] else ''))
            if r['origin_asked']:
                out.append('<span class="tick">measured</span>'
                           '<span class="tick">estimated</span>')
            out.append('</div>')
            if many:
                out.append('<div class="small choices">Write one of: '
                           + '; '.join(e(c) for c in r['choices']) + '</div>')
        if r['kind'] not in ('choice', 'yesno', 'list', 'ticks'):
            out.append(f'<div class="small soft">Allowed: {e(r["range"])}</div>')
        elif r['kind'] == 'ticks':
            out.append('<div class="small soft">Tick all that apply.</div>')
        out.append(f'<div class="small def">If left empty: <strong>{e(r["default"])}</strong>'
                   f' <span class="soft">({e(r["default_source"])})</span></div></div>')
    out.append('</main></body></html>\n')
    return ''.join(out).encode('utf-8')


def _html_list(r):
    e = html.escape
    head = ''.join(f'<th>{e(f["label"])}' + (f' ({e(f["unit"])})' if f['unit'] else '') +
                   '</th>' for f in r['fields'])
    body = ''.join('<tr><td>' + str(i) + '</td>' + '<td></td>' * len(r['fields']) + '</tr>'
                   for i in range(1, r['items'] + 1))
    extra = ('<div class="fill small"><span class="tick">measured</span><span class="tick">'
             'estimated</span></div>' if r['origin_asked'] else '')
    return (f'<div class="scroll"><table><thead><tr><th>#</th>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>{extra}')


# ============================================================================= reading
def _check_xml(name, data):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise SheetError(FILE_DAMAGED_TEXT)
    low = text.lower()
    if '<!doctype' in low or '<!entity' in low:
        raise SheetError('This workbook holds a document type declaration, which a data sheet '
                         'never has. Get a new data sheet.')
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        raise SheetError(FILE_DAMAGED_TEXT)


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def _ref_col(ref):
    m = re.match(r'([A-Z]+)(\d*)$', ref or '')
    if not m:
        return None, None
    n = 0
    for ch in m.group(1):
        n = n * 26 + ord(ch) - 64
    return n, int(m.group(2)) if m.group(2) else None


DATE_FORMATS = set(range(14, 23)) | set(range(27, 37)) | set(range(45, 48)) | set(range(50, 59))


def _date_styles(root):
    """Indices of cell styles whose number format shows a date or a time."""
    if root is None:
        return set()
    custom = {}
    for el in root.iter():
        if _local(el.tag) == 'numFmt':
            code = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', '', el.get('formatCode', ''))
            custom[el.get('numFmtId')] = bool(re.search(r'[dmyhs]', code, re.I))
    out = set()
    xfs = [el for el in root.iter() if _local(el.tag) == 'cellXfs']
    for i, xf in enumerate([x for x in xfs[0] if _local(x.tag) == 'xf'] if xfs else []):
        nid = xf.get('numFmtId', '0')
        if (nid.isdigit() and int(nid) in DATE_FORMATS) or custom.get(nid):
            out.add(i)
    return out


def _text_of(el):
    """The text of a shared string or an inline string (rich-text runs joined)."""
    parts = []
    for sub in el:
        name = _local(sub.tag)
        if name == 't':
            parts.append(sub.text or '')
        elif name == 'r':
            parts.extend(t.text or '' for t in sub if _local(t.tag) == 't')
    return ''.join(parts)


def _open_zip(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        infos = z.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
        raise SheetError(NOT_A_SHEET_TEXT)
    if len(infos) > ZIP_MAX_PARTS:
        raise SheetError(f'This workbook has more than {ZIP_MAX_PARTS} parts; a data sheet has '
                         'far fewer. Get a new data sheet.')
    total = 0
    for i in infos:
        if i.flag_bits & 0x1:
            raise SheetError(PASSWORD_TEXT)
        if i.file_size > ZIP_MAX_PART:
            raise SheetError(PART_TOO_LARGE_TEXT)
        if i.file_size > ZIP_MAX_RATIO * max(i.compress_size, 1):
            raise SheetError('A part of this workbook expands more than a hundredfold, which no '
                             'data sheet does. Get a new data sheet.')
        total += i.file_size
    if total > ZIP_MAX_TOTAL:
        raise SheetError('This workbook unpacks to more than 20 MB; a data sheet is far '
                         'smaller. Get a new data sheet.')
    return z


def _part(z, name):
    """One part, read within its declared size (zipfile stops at it) and the part limit."""
    try:
        with z.open(name) as f:
            data = f.read(ZIP_MAX_PART + 1)
    except (KeyError, zipfile.BadZipFile, OSError, ValueError, NotImplementedError,
            EOFError):
        raise SheetError(NOT_A_SHEET_TEXT)
    except RuntimeError:                 # an encrypted part
        raise SheetError(PASSWORD_TEXT)
    if len(data) > ZIP_MAX_PART:
        raise SheetError(PART_TOO_LARGE_TEXT)
    return data


def _target(base, target):
    if target.startswith('/'):
        return target.lstrip('/')
    return posixpath.normpath(posixpath.join(base, target))


def read_xlsx(data):
    """What a workbook holds, by id: {'form': 'xlsx', 'rows': [{id, value, origin, unit,
    problem}]}. Only the id, "Your value", "Measured or estimated" and "Unit" columns of a sheet
    with those headings, the list blocks (by their field-id rows) and the head are read."""
    if len(data) > MAX_FILE_BYTES:
        raise SheetError(TOO_LARGE_TEXT)
    z = _open_zip(data)
    names = set(z.namelist())
    if '[Content_Types].xml' not in names or 'xl/workbook.xml' not in names:
        raise SheetError(NOT_A_SHEET_TEXT)
    ct = _check_xml('[Content_Types].xml', _part(z, '[Content_Types].xml'))
    # macros are never read or run; their presence is only noted (MACRO_NOTE)
    macros = any('vbaproject' in n.lower() or n.lower().endswith('.bin') for n in names) or any(
        'macroenabled' in (el.get('ContentType') or '').lower()
        or 'vba' in (el.get('ContentType') or '').lower() for el in ct.iter())
    wb = _check_xml('xl/workbook.xml', _part(z, 'xl/workbook.xml'))
    rels = {}
    if 'xl/_rels/workbook.xml.rels' in names:
        rr = _check_xml('workbook.xml.rels', _part(z, 'xl/_rels/workbook.xml.rels'))
        for el in rr.iter():
            if _local(el.tag) == 'Relationship':
                if el.get('TargetMode') == 'External':
                    continue
                rels[el.get('Id')] = (el.get('Type', '').rsplit('/', 1)[-1],
                                      _target('xl', el.get('Target', '')))
    shared, dates = [], set()
    for kind, target in rels.values():
        if kind == 'sharedStrings' and target in names:
            root = _check_xml(target, _part(z, target))
            shared = [_text_of(si) for si in root if _local(si.tag) == 'si']
        elif kind == 'styles' and target in names:
            dates = _date_styles(_check_xml(target, _part(z, target)))
    rows, nrows = [], 0
    for el in wb.iter():
        if _local(el.tag) != 'sheet':
            continue
        rid = el.get(f'{{{NS_R}}}id')
        kind, target = rels.get(rid, (None, None))
        if kind != 'worksheet' or target not in names or not target.startswith('xl/'):
            continue
        root = _check_xml(target, _part(z, target))
        table = []
        for row in root.iter(f'{{{NS}}}row'):
            nrows += 1
            if nrows > MAX_ROWS:
                raise SheetError(f'This workbook has more than {MAX_ROWS:,} rows; a data sheet '
                                 'has far fewer. Get a new data sheet.'.replace(',', ' '))
            cells, col = {}, 0
            for c in row:
                if _local(c.tag) != 'c':
                    continue
                n, _ = _ref_col(c.get('r'))
                col = n if n else col + 1
                if col > MAX_COLS:
                    continue
                cells[col] = _cell(c, shared, dates)
            table.append(cells)
        rows.extend(_rows_of(table))
    out = {'form': 'xlsx', 'rows': rows}
    if macros:
        out['note'] = MACRO_NOTE
    return out


def _cell(c, shared, dates):
    """(text, problem) of one cell; a formula is never read, its cached value ignored."""
    t = c.get('t', 'n')
    kids = {_local(k.tag): k for k in c}
    if 'f' in kids:
        return '', 'formula'
    v = kids.get('v')
    vt = (v.text or '') if v is not None else ''
    if t == 's':
        try:
            text = shared[int(vt)]
        except (ValueError, IndexError):
            return '', 'error'
    elif t == 'inlineStr':
        text = _text_of(kids['is']) if 'is' in kids else ''
    elif t == 'str':
        text = vt
    elif t == 'b':
        text = 'yes' if vt.strip() == '1' else 'no' if vt.strip() == '0' else vt
    elif t == 'e':
        return vt, 'error'
    else:                                        # n (or no type): a number
        if not vt.strip():
            return '', None
        try:
            x = float(vt)
        except ValueError:
            return vt, 'error'
        s = c.get('s')
        if s is not None and s.isdigit() and int(s) in dates:
            return num_text(x), 'date'
        text = num_text(x) if math.isfinite(x) else vt
    text = text.strip()
    if len(text) > MAX_CELL:
        return '', 'too_long'
    return text, None


def _rows_of(table):
    """The rows of one sheet by id: under a heading row (id, Your value, ...) and the list
    blocks (a field-id row ``<list>.fields``, then entries ``<list>.<n>``)."""
    out, cols, fields = [], None, {}
    for cells in table:
        texts = {k: v[0] for k, v in cells.items()}
        inv = {}
        for k, v in sorted(texts.items(), reverse=True):
            inv[v] = k
        if HEADER_ID in inv and HEADER_VALUE in inv:
            cols = {'id': inv[HEADER_ID], 'value': inv[HEADER_VALUE],
                    'origin': inv.get(HEADER_ORIGIN), 'unit': inv.get(HEADER_UNIT),
                    'code': inv.get('code')}
            continue
        first = texts.get(1, '') or ''
        m = re.fullmatch(r'([a-z][a-z0-9_]*)\.fields', first)
        if m and QALL.get(m.group(1)) is not None and QALL[m.group(1)].kind == 'list':
            fields[m.group(1)] = {k: v for k, v in texts.items() if k != 1 and v}
            continue
        m = re.fullmatch(r'([a-z][a-z0-9_]*)\.(\d{1,4})', first)
        if m and m.group(1) in fields:
            for col, name in fields[m.group(1)].items():
                text, problem = cells.get(col, ('', None))
                if text or problem:
                    out.append({'id': f'{first}.{name}', 'value': text, 'origin': '',
                                'unit': None, 'problem': problem})
            continue
        if cols is None:
            continue
        rid = texts.get(cols['id'], '') or ''
        if not rid:
            continue
        val, prob = cells.get(cols['value'], ('', None))
        out.append({'id': rid, 'value': '' if val == NOT_FILLED else val,
                    'origin': cells.get(cols['origin'], ('', None))[0] if cols['origin'] else '',
                    'unit': cells.get(cols['unit'], ('', None))[0] if cols['unit'] else None,
                    'code': cells.get(cols['code'], ('', None))[0] if cols['code'] else None,
                    'problem': prob})
    return out


def _depth(text):
    """The deepest nesting of a JSON text (strings skipped), without parsing it."""
    depth = most = 0
    in_str = esc = False
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in '[{':
            depth += 1
            most = max(most, depth)
            if most > JSON_MAX_DEPTH:
                return most
        elif ch in ']}':
            depth -= 1
    return most


def _json_text(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'yes' if v else 'no'
    if isinstance(v, (int, float)):
        return num_text(v) if math.isfinite(v) else str(v)
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, list) and all(isinstance(x, (int, float, str)) and not isinstance(x, bool)
                                   for x in v):
        return '; '.join(num_text(x) if not isinstance(x, str) else x for x in v)
    raise SheetError(FILE_DAMAGED_TEXT)


def read_json(data):
    """What a JSON data sheet holds: {'form': 'json', 'head': {...}, 'rows': [...]}."""
    if len(data) > MAX_FILE_BYTES:
        raise SheetError(TOO_LARGE_TEXT)
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise SheetError(NOT_A_SHEET_TEXT)
    if _depth(text) > JSON_MAX_DEPTH:
        raise SheetError(f'This JSON file is nested deeper than {JSON_MAX_DEPTH} levels, which '
                         'no data sheet is. Get a new data sheet.')
    try:
        obj = json.loads(text)
    except (ValueError, RecursionError):
        raise SheetError(NOT_A_SHEET_TEXT)
    if not isinstance(obj, dict) or not isinstance(obj.get('rows'), list):
        raise SheetError(NOT_A_SHEET_TEXT)
    if obj.get('sheet') != FORMAT:
        raise SheetError(OTHER_FORMAT_TEXT if isinstance(obj.get('sheet'), str)
                         and obj['sheet'].startswith('physicroll.band_sheet')
                         else NOT_A_SHEET_TEXT)
    if len(obj['rows']) > MAX_ROWS:
        raise SheetError(f'This file has more than {MAX_ROWS} rows; a data sheet has far fewer. '
                         'Get a new data sheet.')
    rows = [{'id': 'sheet_format', 'value': FORMAT, 'origin': '', 'unit': None,
             'problem': None}]
    for key, field in (('tool_version', 'sheet_tool'), ('made', 'sheet_made'),
                       ('way_in', 'sheet_way_in'), ('case_name', CASE_NAME_ID)):
        v = obj.get(key)
        if isinstance(v, str):
            rows.append({'id': field, 'value': v.strip()[:MAX_CELL], 'origin': '', 'unit': None,
                         'problem': None})
    for key, field in (('preset', 'sheet_start'), ('product', 'sheet_product')):
        v = obj.get(key)
        if isinstance(v, dict) and isinstance(v.get('id'), str):
            rows.append({'id': field, 'value': str(v.get('label') or v.get('name') or ''),
                         'code': v['id'], 'origin': '', 'unit': None, 'problem': None})
    for r in obj['rows']:
        if not isinstance(r, dict) or not isinstance(r.get('id'), str) or len(r['id']) > 120:
            continue
        value, problem = _json_text(r.get('value')), None
        if len(value) > MAX_CELL:
            value, problem = '', 'too_long'
        origin = r.get('origin')
        rows.append({'id': r['id'], 'value': value, 'problem': problem,
                     'origin': origin.strip()[:40] if isinstance(origin, str) else '',
                     'unit': r['unit'] if isinstance(r.get('unit'), str) else None})
    return {'form': 'json', 'rows': rows}


def read(data):
    """A workbook (a zip) or a JSON file, told apart by its first bytes, never by a name."""
    if data[:2] == b'PK':
        return read_xlsx(data)
    return read_json(data)


# ============================================================================= judging values
_NUM = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')
_LEAD = re.compile(r'^\s*([+\-−]?(?:\d[\d ,.  ]*|[.,]\d+)(?:[eE][+\-]?\d+)?)\s*(.*?)\s*$')
UNIT_ALIASES = {'um': 'µm', 'μm': 'µm', 'micron': 'µm', 'microns': 'µm', 'degc': '°c',
                'deg c': '°c', 'c': '°c', '° c': '°c', 'mpas': 'mpa·s', 'mpa s': 'mpa·s',
                'mpa.s': 'mpa·s', 'm2': 'm²', 'm3': 'm³', 'rpm': 'r/min', 'kn/mm': 'kn/mm'}
OTHER_UNITS = {'cm', 'in', 'inch', 'ft', 'pa', 'n', 'kn', 'mn', 't', 'kg', 'g', 'm/s', 'mm/s',
               'm/min', 'k', '%', 's', 'ms', 'min', 'h', 'hz', 'kw', 'w', 'mw', 'bar', 'psi',
               'nm', 'µm', 'mm', 'm', 'mpa', 'gpa', 'kpa', '°c', '°f', 'f', 'l/min', 'r/min'}


def _norm_unit(text):
    t = re.sub(r'\s+', ' ', text.strip().lower().replace('μ', 'µ'))
    return UNIT_ALIASES.get(t, t)


KNOWN_UNITS = OTHER_UNITS | {_norm_unit(v[0]) for v in bpl.UNITS.values() if v[0]}


class _Bad(ValueError):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status, self.reason = status, reason


def _number(text, unit_label, whole=False):
    """A number typed in a cell, in the row's unit. Raises _Bad with the reason."""
    m = _LEAD.match(text.replace('−', '-'))
    if not m:
        raise _Bad('not_understood', WRITE_NUMBER)
    num, unit = m.group(1).strip(), m.group(2)
    if unit:
        if _norm_unit(unit) == _norm_unit(unit_label or '\0'):
            pass
        elif _norm_unit(unit) in KNOWN_UNITS:
            raise _Bad('unit', f'you wrote {unit.strip()}, but this row is in {unit_label}. Write '
                       f'the value in {unit_label}.' if unit_label else
                       f'you wrote {unit.strip()}, but this row has no unit. Write the number only.')
        else:
            raise _Bad('not_understood', WRITE_NUMBER)
    num = num.replace(' ', ' ').replace(' ', ' ')
    if ' ' in num:
        if not re.fullmatch(r'[+-]?\d{1,3}( \d{3})+(\.\d+)?', num):
            raise _Bad('not_understood', 'a number with spaces in it. Write it without spaces.')
        num = num.replace(' ', '')
    if ',' in num:
        if '.' in num or num.count(',') > 1:
            raise _Bad('not_understood', f'"{text}" is not clear. Write one decimal point and no '
                       'commas.')
        whole_part, _, frac = num.partition(',')
        if len(frac) == 3 and whole_part.lstrip('+-') not in ('', '0'):
            raise _Bad('not_understood', f'"{text}" could be {whole_part}.{frac} or '
                       f'{whole_part}{frac}. Write a decimal point and no commas.')
        num = whole_part + '.' + frac
    if not _NUM.fullmatch(num):
        raise _Bad('not_understood', WRITE_NUMBER)
    x = float(num)
    if not math.isfinite(x):
        raise _Bad('not_understood', WRITE_NUMBER)
    if whole:
        if not x.is_integer():
            raise _Bad('not_understood', 'not a whole number. Write a whole number.')
        return int(x)
    return int(x) if x.is_integer() and re.fullmatch(r'[+-]?\d+', num) else x


def _numbers(text, unit_label, whole=False):
    parts = [p.strip() for p in text.split(';')]
    if parts and parts[-1] == '':
        parts = parts[:-1]
    if any(p == '' for p in parts):
        raise _Bad('not_understood', 'an empty place between two ";". Fill it in, or take one ";" out.')
    if len(parts) == 1 and ',' in parts[0] and ' ' in parts[0].strip():
        raise _Bad('not_understood', 'the values run together. Separate them with ";".')
    return [_number(p, unit_label, whole) for p in parts]


def _choice(choices, text):
    key = re.sub(r'\s+', ' ', text.strip()).lower()
    for v, lab in choices:
        if key == re.sub(r'\s+', ' ', lab).lower():
            return v
    for v, lab in choices:
        if key == (v.lower() if isinstance(v, str) else json.dumps(v)) or \
                (isinstance(v, (int, float)) and key == num_text(v)):
            return v
    raise _Bad('not_understood', 'not one of the choices. Choose one from the drop-down.')


NAMED_PASSES = ('ac_passes',)     # a choice that a case file may give as a list of pass names
YES = ('yes', 'y', '1', 'true', 'ja', 'oui')
NO = ('no', 'n', '0', 'false', 'nein', 'non')


def _yesno(text):
    t = text.strip().lower()
    if t in YES:
        return True
    if t in NO:
        return False
    raise _Bad('not_understood', 'neither yes nor no. Write yes or no.')


def _range_reason(q, value, si):
    """The value, then the values to enter, as the sheet's own "Allowed values" says them."""
    low = q.lo_si is not None and si < q.lo_si
    text = _range_text(q).replace(' (a whole number)', '')
    return (f'{_with_unit(_readable(value), _unit(q))} is too {"low" if low else "high"}. Enter '
            f'{text}.')


def parse_value(q, text):
    """One cell's text -> the display value of a question (raises _Bad)."""
    if q.kind == 'number':
        v = _number(text, _unit(q), q.unit in bpl.INTEGER_UNITS)
        si = bpl.to_si(v, q.unit) if q.unit != 'pos_mm' else v
        if q.unit != 'pos_mm' and ((q.lo_si is not None and si < q.lo_si) or
                                   (q.hi_si is not None and si > q.hi_si)):
            raise _Bad('out_of_range', _range_reason(q, v, si))
        return v
    if q.kind in ('numbers', 'positions', 'nozzles'):
        return _numbers(text, _unit(q), q.unit in bpl.INTEGER_UNITS)
    if q.kind == 'yesno':
        return _yesno(text)
    if q.kind == 'choice':
        try:
            return _choice(q.choices, text)
        except _Bad:
            if q.id in NAMED_PASSES:
                names = [x.strip() for x in text.split(';') if x.strip()]
                if names:
                    return names
            raise
    if q.kind == 'text':
        return text.strip()
    if q.kind == 'ticks':                       # issue 95: labels (or ids) separated by ";"
        parts = [p for p in (x.strip() for x in text.split(';')) if p]
        got = [_choice(q.choices, p) for p in parts]
        if bhist.NOTHING in got and len(set(got)) > 1:
            raise _Bad('not_understood', bhist.NOTHING_ALONE)
        return [v for v, _ in q.choices if v in got] or None
    raise _Bad('not_understood', 'not a value of this question. Leave it empty.')


def _plausible(q, value, way):
    """Issue 100: the form's own refusal of a value no mill rolls, in the same words."""
    try:
        bpl.check_plausible(q, value, way)
    except bpl.AnswerError as exc:
        raise _Bad('out_of_range', str(exc))


def parse_field(f, text):
    if f.kind == 'number':
        return _number(text, bpl.unit_label(f.unit) if f.unit else '', f.unit in bpl.INTEGER_UNITS)
    if f.kind == 'numbers':
        return _numbers(text, bpl.unit_label(f.unit) if f.unit else '', f.unit in
                        bpl.INTEGER_UNITS)
    if f.kind == 'yesno':
        return _yesno(text)
    if f.kind == 'choice':
        return _choice(f.choices, text)
    return text.strip()


def _origin(text):
    t = (text or '').strip().lower()
    if t in ('', 'estimated', 'estimate', 'e', 'est'):
        return 'estimated', t != ''
    if t in ('measured', 'measure', 'm', 'meas'):
        return 'measured', True
    raise _Bad('not_understood', '"Measured or estimated" holds something else. Write one of '
               'the two, or leave it empty.')


PROBLEM_WORDS = {'formula': 'a formula: type the value instead',
                 'date': 'the spreadsheet turned this into a date. Format the cell as text and '
                         'type the value again.',
                 'error': 'the cell shows a spreadsheet error. Type the value again.',
                 'too_long': f'longer than {MAX_CELL} characters. Write a shorter answer.'}


def _head(read_rows):
    head = {}
    for r in read_rows:
        if r['id'] in HEAD_IDS + (CASE_NAME_ID,) and r['id'] not in head:
            head[r['id']] = r
    return head


def judge(read_out, answers, preset, way_in=None, check=None):
    """The review of a read sheet against the form's answers and starting point (7b.3): every
    value read ends in one status with its reason; empty values are counted. ``check(answers)``
    (optional) returns (question id, text) of the first answer the app's check refuses, or None:
    a value it refuses is moved to "needs a look", so applying never sends a refused check."""
    rows = read_out['rows']
    head = _head(rows)
    fmt = (head.get('sheet_format') or {}).get('value')
    if not fmt:
        raise SheetError(NOT_A_SHEET_TEXT)
    if fmt != FORMAT:
        raise SheetError(OTHER_FORMAT_TEXT)
    answers = answers if isinstance(answers, dict) else {}
    way = way_in or answers.get('way_in') or 'causes'
    cur_values = dict(answers.get('values') or {})
    pre = bpl.answers_from_case(preset['case'])
    pre_values = pre['values']
    form_values = dict(pre_values)
    form_values.update({k: v for k, v in cur_values.items()})
    asked = set(asked_ids(way))
    accepted, look, unused, empty = {}, [], [], 0
    lists = {}                       # list id -> {'items': {n: {field: text}}, 'origin': ...}
    seen = set()
    case_name = None

    def word(q):
        return _wording(q, way)

    def add(target, rid, q, text, status, reason):
        target.append({'id': rid, 'question': word(q) if q is not None else rid,
                       'value_text': text, 'status': status, 'status_words': STATUS_WORDS[status],
                       'reason': reason, 'goto': q.id if q is not None and q.id in asked
                       else None})

    for r in rows:
        rid = RENAMED_IDS.get(r['id'], r['id'])
        text = r.get('value') or ''
        if rid in HEAD_IDS:
            continue
        if rid == CASE_NAME_ID:
            if text:
                case_name = text[:NAME_MAX]
            continue
        m = re.fullmatch(r'([a-z][a-z0-9_]*)\.(\d{1,4})\.([a-z][a-z0-9_]*)', rid)
        if m:
            lq = QALL.get(m.group(1))
            if lq is None or lq.kind != 'list' or m.group(3) not in {f.name for f in lq.fields}:
                if text or r.get('problem'):
                    add(unused, rid, None, text, 'unknown_id', UNKNOWN_ID_TEXT)
                continue
            if text or r.get('problem'):
                lists.setdefault(lq.id, {'items': {}, 'origin': '', 'problems': []})
                if r.get('problem'):
                    lists[lq.id]['problems'].append((rid, text, PROBLEM_WORDS[r['problem']]))
                else:
                    lists[lq.id]['items'].setdefault(int(m.group(2)), {})[m.group(3)] = text
            else:
                empty += 1
            continue
        q = QALL.get(rid)
        if q is None:
            if text or r.get('problem') or (r.get('origin') or '').strip():
                add(unused, rid, None, text, 'unknown_id', UNKNOWN_ID_TEXT)
            continue
        if q.kind == 'list':
            if (r.get('origin') or '').strip():
                lists.setdefault(q.id, {'items': {}, 'origin': '', 'problems': []})
                lists[q.id]['origin'] = r['origin']
            continue
        if r.get('problem'):
            add(look, rid, q, text, 'not_understood', PROBLEM_WORDS[r['problem']])
            continue
        if not text:
            empty += 1
            continue
        if rid in seen:
            twice = 'this row appears twice in the sheet; neither value is used. Keep one of them.'
            if rid in accepted:
                first = accepted.pop(rid)
                add(look, rid, q, first['text'], 'not_understood', twice)
            add(look, rid, q, text, 'not_understood', twice)
            continue
        seen.add(rid)
        if rid not in asked:
            add(unused, rid, q, text, 'not_for_way', 'this value belongs to the other way in ('
                + WAY_TITLES['setup' if way == 'causes' else 'causes'] + ')')
            continue
        try:
            if r.get('unit') not in (None, '') and _norm_unit(r['unit']) != _norm_unit(_unit(q)):
                raise _Bad('unit', f'the sheet has {r["unit"]} for this row. Write the value in '
                           f'{_unit(q)} in the app.' if _unit(q) else
                           f'the sheet has {r["unit"]} for this row. Write the value in the '
                           'app, without a unit.')
            v = parse_value(q, text)
            _plausible(q, v, way)
            origin, said = _origin(r.get('origin')) if q.origin_tracked else (None, False)
        except _Bad as exc:
            add(look, rid, q, text, exc.status, exc.reason)
            continue
        accepted[rid] = {'value': v, 'origin': origin, 'text': text, 'q': q}
    # issue 95 (rank 8): a list's column is named in the words of the kind of fault
    kind = _kind({'fault_kind': accepted['fault_kind']['value'] if 'fault_kind' in accepted
                  else form_values.get('fault_kind')})
    for lid, lst in lists.items():
        q = QALL[lid]
        shown_text = f'{len(lst["items"])} entr{"y" if len(lst["items"]) == 1 else "ies"}'
        if not lst['items'] and not lst['problems']:
            continue
        if lid not in asked:
            add(unused, lid, q, shown_text, 'not_for_way', 'this list belongs to the other way '
                'in')
            continue
        try:
            if lst['problems']:
                rid, _, why = lst['problems'][0]
                raise _Bad('not_understood', f'{_item_words(q, rid, kind)}: {why}')
            value = _list_value(q, lst['items'], form_values.get(lid), kind)
            _plausible(q, value, way)
            origin, _ = _origin(lst['origin']) if q.origin_tracked else (None, False)
        except _Bad as exc:
            add(look, lid, q, shown_text, exc.status, exc.reason)
            continue
        if lid == 'bp_waits' and not any(x.get('wait_before_s') is not None for x in value):
            continue                 # SPEC30 package 11: the passes written in, no wait: empty
        accepted[lid] = {'value': value, 'origin': origin, 'text': shown_text, 'q': q}
    # hidden by the other answers (show_if, the kind of band, the starting point)
    merged = dict(form_values)
    merged.update({k: a['value'] for k, a in accepted.items()})
    origins = dict(answers.get('origins') or {})
    origins.update({k: a['origin'] for k, a in accepted.items()})
    for rid in list(accepted):
        q = accepted[rid]['q']
        reason = None
        if q.show_if and merged.get(q.show_if[0]) not in q.show_if[1]:
            reason = 'asked ' + _condition(q, way, merged).split('; ')[0]
        elif any(k == _kind(merged) and merged.get(dep) not in vs for k, dep, vs in q.kind_show):
            reason = ('asked ' + _condition(q, way, merged).split('; ')[0]                # issue 101
                      if _condition(q, way, merged) else 'not asked about these spots')
        elif q.show_rule and not bpl.show_rule_holds(q.show_rule, merged, origins):
            reason = 'asked ' + bpl.SHOW_RULES[q.show_rule]
        elif q.step == 'see' and not _obs_ok(q, merged):
            reason = 'asked ' + FAMILY_WORDS[q.family] + ', and your answers say otherwise'
        elif not _shown(q, pre_values):
            reason = ('your starting point has no place for it. Choose the typical foil mill or '
                      'sheet mill')
        if reason:
            a = accepted.pop(rid)
            add(unused, rid, q, a['text'], 'hidden', reason + '; kept aside, not applied')
    if check is not None and accepted:
        _check_loop(check, answers, accepted, case_name, way, look, add)
    acc = [{'id': rid, 'question': word(a['q']), 'value_text': _shown_value(a),
            'value': a['value'], 'origin': a['origin'],
            'origin_words': a['origin'] or '', 'status': 'accepted',
            'status_words': STATUS_WORDS['accepted'], 'goto': rid if rid in asked else None}
           for rid, a in accepted.items()]
    made_for = _made_for(head, preset, way)
    return {'ok': True, 'form': read_out['form'],
            'sheet': {'format': fmt,
                      'tool_version': (head.get('sheet_tool') or {}).get('value') or '',
                      'made': (head.get('sheet_made') or {}).get('value') or '',
                      'way_in': (head.get('sheet_way_in') or {}).get('value') or '',
                      'preset': (head.get('sheet_start') or {}).get('value') or '',
                      'product': (head.get('sheet_product') or {}).get('value') or ''},
            'made_for': made_for, 'case_name': case_name, 'note': read_out.get('note') or '',
            'counts': {'read': len(acc) + len(look) + len(unused), 'accepted': len(acc),
                       'look': len(look), 'unused': len(unused), 'empty': empty},
            'accepted': acc, 'look': look, 'unused': unused}


CHECKS_MAX = 40


def _check_loop(check, answers, accepted, case_name, way, look, add):
    """Move every accepted value the app's check refuses to "needs a look", so that "Apply"
    never sends a check the app refuses. A refusal that names a value of the sheet moves it; one
    that names another answer moves the value of the sheet, on the same step, without which the
    check passes (the entry gauge that makes the form's exit gauge too thick); a refusal the form
    had before the sheet is left to the form."""
    n = 0
    while accepted and n < CHECKS_MAX:
        bad = check(_applied(answers, accepted, case_name, way))
        n += 1
        if not bad:
            return
        culprit = bad[0] if bad[0] in accepted else None
        if culprit is None:
            if n == 1 and check(_applied(answers, {}, None, way)):
                return                      # the form is refused without the sheet as well
            step = QALL[bad[0]].step if bad[0] in QALL else None
            for rid in [r for r in accepted if QALL[r].step == step] + \
                    [r for r in accepted if QALL[r].step != step]:
                if n >= CHECKS_MAX:
                    return
                trial = {k: v for k, v in accepted.items() if k != rid}
                n += 1
                again = check(_applied(answers, trial, case_name, way))
                if not again or again[1] != bad[1]:
                    culprit = rid
                    break
            if culprit is None:
                return
        a = accepted.pop(culprit)
        add(look, culprit, a['q'], a['text'], 'out_of_range' if RANGE_WORDS.search(bad[1])
            else 'not_understood', bad[1])


# the words by which a refusal of the check says that a value is out of range (not one it cannot
# read): the forms of ``band_plain._range_words`` and of the checks that compare two answers
RANGE_WORDS = re.compile(r'\b(too (?:low|high|close|many)|outside|not below|not between|smaller than|'
                         r'larger than|(?:thicker|thinner|wider|faster|slower|more|less) than|'
                         r'add up to)\b')


def _shown_value(a):
    q = a['q']
    if q.kind == 'list':
        return a['text']
    t = value_text(q, a['value'])
    return _with_unit(t, _unit(q)) if q.kind == 'number' else t


def _item_words(q, rid, kind=bfault.BANDS):
    _, n, name = rid.rsplit('.', 2)
    f = next((f for f in q.fields if f.name == name), None)
    return f'entry {n}, {q.field_label(f, kind) if f else name}'


ESTIMATE_KEYS = ('mean_flow_stress_estimated',)
FORCE_KEYS = ('measured_provenance', 'measured_forward_slip_fraction',
              'measured_torque_per_work_roll_n_m')


def _list_value(q, items, current, kind=bfault.BANDS):
    """The entries of a list in their order (an entry left empty is left out); a field the
    entry needs and does not have needs a look. Keys of the form's entry beside its fields (a
    route row's provenance) are kept while the values they describe stay the same."""
    out = []
    cur = current if isinstance(current, list) else []
    for k, n in enumerate(sorted(items)):
        texts = items[n]
        if not any(texts.values()):
            continue
        before = cur[len(out)] if len(out) < len(cur) and isinstance(cur[len(out)], dict) else {}
        entry = {}
        for f in q.fields:
            t, label = texts.get(f.name, ''), q.field_label(f, kind)
            if t:
                try:
                    entry[f.name] = parse_field(f, t)
                except _Bad as exc:
                    raise _Bad(exc.status, f'entry {n}, {label}: {exc.reason}')
            elif f.kind == 'number' and not f.optional:
                raise _Bad('not_understood', f'entry {n}, {label}: empty. Fill it in, or '
                           'leave the whole entry empty.')
            elif f.kind == 'choice' and not f.optional:
                raise _Bad('not_understood', f'entry {n}, {label}: empty. Choose one from '
                           'the drop-down.')
            else:
                entry[f.name] = [] if f.kind == 'numbers' else None
        for key, val in before.items():
            if key in entry:
                continue
            if key in ESTIMATE_KEYS and entry.get('mean_flow_stress_pa') != \
                    before.get('mean_flow_stress_pa'):
                continue
            if key in FORCE_KEYS and entry.get('measured_roll_force_n') != \
                    before.get('measured_roll_force_n'):
                continue
            entry[key] = val
        out.append(entry)
    return out


def _applied(answers, accepted, case_name, way):
    """The form's answers with the accepted values over them, as "Apply" makes them."""
    out = json.loads(json.dumps(answers)) if answers else {}
    out.setdefault('values', {})
    out.setdefault('origins', {})
    out['way_in'] = way
    # the mill modulus of the whole stand and the housing stiffness: one on the sheet takes the
    # place of the other in the form (both on the sheet are checked against each other)
    twins = (bpl.STRETCH_ID, bpl.HOUSING_ID)
    for one, other in (twins, twins[::-1]):
        if one in accepted and other not in accepted:
            out['values'].pop(other, None)
            out['origins'].pop(other, None)
    for rid, a in accepted.items():
        out['values'][rid] = a['value']
        if a['q'].origin_tracked:
            out['origins'][rid] = a['origin'] or 'estimated'
        elif out['origins'].get(rid) == 'product':
            del out['origins'][rid]
    if case_name:
        out['name'] = case_name
    return out


def apply(answers, review, way_in):
    """The answers after "Apply" (the page does the same with the accepted list)."""
    acc = {a['id']: {'value': a['value'], 'origin': a['origin'], 'q': QALL[a['id']]}
           for a in review['accepted']}
    return _applied(answers, acc, review.get('case_name'), way_in)


def _made_for(head, preset, way):
    """The line "This sheet was made for <starting point>; you are on <current>" (or None)."""
    sp = head.get('sheet_start') or {}
    sw = head.get('sheet_way_in') or {}
    label = sp.get('value') or ''
    code = sp.get('code')
    way_said = (sw.get('code') or sw.get('value') or '').strip()
    sheet_way = next((w for w, t in WAY_TITLES.items() if way_said in (w, t)), None)
    other_start = (code and code != preset.get('id')) or (not code and label and
                                                          label != preset.get('label'))
    other_way = sheet_way is not None and sheet_way != way
    if not other_start and not other_way:
        return None
    if other_way:
        return (f'This sheet was made for "{WAY_TITLES[sheet_way]}" ({label}); you are on '
                f'"{WAY_TITLES[way]}" ({preset.get("label")}).')
    return f'This sheet was made for {label}; you are on {preset.get("label")}.'
