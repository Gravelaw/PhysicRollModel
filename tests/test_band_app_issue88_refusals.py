"""Issue 88, family 11: the refusals, the data sheet's own texts, the waiting screen and the lines
of "Previous runs", held to their budgets.

A refusal says what is wrong, then what to do: at most two sentences, each of at most 30 words, no
internal key or code word. One about an opened case file states the file's own number and SI
unit. The list of refusals is made from the code, in three ways:

- every ``raise`` of an app error (``AnswerError``, ``RequestError``, ``SheetError``, ``_Bad``) in
  the app's modules is read from the source; its text must be a literal, a named text or a call of
  one of the ``MAKERS``, so a new message written in another way fails here until it is listed;
- every ``raise ValueError`` text of the engine is put through ``plain_error``, the one door
  between the engine and the page;
- wrong values are typed into every question, and put into every place of a worked example's case
  file, and what the app then says is measured.

What it does not catch: a text a ``MAKERS`` function makes only for a combination of answers that
the typed values never reach. The drawn page is checked in ``tests_browser/test_refusals.py``.
Software verification of the interface only."""
import ast
import copy
import functools
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_sheet as sheet
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
MODULES = {'band_app': band_app, 'band_plain': bpl, 'band_sheet': sheet}
ERRORS = {'AnswerError': 0, 'RequestError': 1, 'SheetError': 0, '_Bad': 1}
# the functions and expressions that make a refusal's text; each is measured with typed values
MAKERS = {'_not_a', '_range_words', '_outside_words', '_wrong_words', '_implausible_words',
          '_also_answer', '_pair_words', '_block_spacing_words', '_need', 'way_words', '_join_names',
          '_plain_name', '_short', 'str', 'join', 'repr', '_range_reason', '_num'}
SENTENCE, SENTENCES, STAGE, RUN_LINE = 30, 2, 8, 18
# three short sentences: the last one says where a developer finds the traceback
THREE = {'INTERNAL_ERROR_TEXT', 'SUMMARY_ERROR_TEXT'}
BAD = re.compile(r'\b(?:verdict|rejected|null|json object|dict|bool)\b'
                 r'|\b(?-i:None|True|False)\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]+_[A-Z_]+\b|\w\.\w+_\w|\[\d*\]|—|→', re.I)


def count(text):
    return len(text.split())


def sentences(text):
    """A quoted question ending in "?" does not end the sentence."""
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z"])', text) if s]


def faults(text, most=SENTENCES):
    """What is wrong with one refusal, in words; [] for a good one."""
    out = []
    parts = sentences(text)
    if len(parts) > most:
        out.append(f'{len(parts)} sentences')
    out += [f'{count(s)} words' for s in parts if count(s) > SENTENCE]
    m = BAD.search(text)
    if m:
        out.append(f'the code word {m.group(0)!r}')
    # what an opened case file must hold is the advice itself, not the old "X must be ..."
    if re.search(r'\bmust\b(?! (?:hold|keep|also hold)\b)', text):
        out.append('"must": say what is wrong, then what to do')
    if not re.search(r'[.?!7]$', text):          # "7": a value the source fills in
        out.append('no full stop')
    return out


# ------------------------------------------------------------------------- texts in the source
def templates(node, module, local):
    """The texts an expression can be, "7" standing for each value; a call of a maker or a name
    without a text gives none. Raises ``LookupError`` for an expression this reader does not
    know."""
    if isinstance(node, ast.Constant):
        return [node.value] if isinstance(node.value, str) else []
    if isinstance(node, ast.JoinedStr):
        return [''.join(p.value if isinstance(p, ast.Constant) else '7' for p in node.values)]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = templates(node.left, module, local), templates(node.right, module, local)
        return [x + y for x in a or ['7'] for y in b or ['7']]
    if isinstance(node, ast.IfExp):
        return templates(node.body, module, local) + templates(node.orelse, module, local)
    if isinstance(node, ast.Name):
        v = getattr(module, node.id, None)
        if isinstance(v, str):
            return [v]
        if node.id in local:
            return []
        raise LookupError(node.id)
    if isinstance(node, ast.Attribute):
        for m in MODULES.values():
            if isinstance(getattr(m, node.attr, None), str):
                return [getattr(m, node.attr)]
        from physicroll import band_history
        v = getattr(band_history, node.attr, None)
        if isinstance(v, str):
            return [v]
        if isinstance(node.value, ast.Name) and node.value.id in local:
            return []
        raise LookupError(ast.unparse(node))
    if isinstance(node, ast.Subscript) or isinstance(node, ast.Starred):
        return []
    if isinstance(node, ast.Call):
        name = getattr(node.func, 'id', getattr(node.func, 'attr', ''))
        if name in ('format', 'replace'):
            got = templates(node.func.value, module, local)
            return [re.sub(r'\{\w*\}', '7', t) for t in got]
        if name in MAKERS:
            return []
    raise LookupError(ast.unparse(node))


def source_texts():
    """[(where, text)] of every raise in the app's modules, and the places not understood."""
    out, unknown = [], []
    for name, module in MODULES.items():
        tree = ast.parse((ROOT / 'physicroll' / f'{name}.py').read_text(encoding='utf-8'))
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            local = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)
                     and isinstance(n.ctx, ast.Store)} | {a.arg for a in fn.args.args} \
                | {h.name for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler) and h.name}
            for n in ast.walk(fn):
                if not (isinstance(n, ast.Call) and getattr(n.func, 'id', None) in ERRORS):
                    continue
                at = ERRORS[n.func.id]
                where = f'{name}.{fn.name}:{n.lineno}'
                if len(n.args) <= at:
                    if not any(isinstance(a, ast.Starred) for a in n.args):
                        unknown.append((where, ast.unparse(n)))
                    continue
                try:
                    out += [(where, n.func.id, t) for t in templates(n.args[at], module, local)]
                except LookupError as exc:
                    unknown.append((where, str(exc)))
    return out, unknown


def engine_texts():
    """Every text of a ``raise ValueError(...)`` of the package, "7" for each value; a value at
    the head is a path of the case ("pass.width_m"), as the engine writes it."""
    out = set()
    for path in sorted((ROOT / 'physicroll').glob('*.py')):
        for n in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and n.exc.args and \
                    getattr(n.exc.func, 'id', '') == 'ValueError':
                a = n.exc.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    out.add(a.value)
                elif isinstance(a, ast.JoinedStr):
                    t = ''.join(p.value if isinstance(p, ast.Constant) else '7' for p in a.values)
                    out.add(t)
                    if t.startswith('7'):
                        out |= {'pass.width_m' + t[1:], 'width_model.unknown_part' + t[1:]}
    return sorted(out)


# ------------------------------------------------------------------------------- typed values
def presets():
    return {p['id']: p for p in bpl.presets(fixtures.worked_examples())}


WRONG = (-1, 0, 1e-7, 1e9, 'text', [], [5, 1])
IN_A_ROW = (-1, 1e9, None, 'x')


def typed_refusals():
    """{text: where} of wrong values typed into every question, over both ways in."""
    out, ps = {}, presets()

    def take(answers, preset, where):
        try:
            band_app.RunStore.build_case(answers, preset)
        except band_app.RequestError as exc:
            out.setdefault(exc.text, where)
    for pid, way in (('foil_mill', 'setup'), ('example_mill_data', 'causes')):
        base = bpl.answers_from_case(ps[pid]['case'])
        base['way_in'] = way
        if way == 'setup' and not base['values'].get('product'):
            base['values']['product'] = sorted(bprod.product_ids())[0]
        for q in bpl.QUESTIONS + (bpl.RECIPE_QUESTIONS if way == 'setup' else ()):
            values = (list(WRONG) if q.kind not in ('choice', 'yesno') else
                      [c[0] for c in q.choices] + ['zzz'] if q.kind == 'choice' else
                      [True, False, 'zzz'])
            if q.kind == 'list':
                row = (base['values'].get(q.id) or [{
                    f.name: (1 if f.kind == 'number' else [1, 2] if f.kind == 'numbers' else
                             f.choices[0][0] if f.kind == 'choice' else None)
                    for f in q.fields}])[0]
                values = [[dict(row, **{f.name: b})] for f in q.fields
                          for b in (IN_A_ROW if f.kind in ('number', 'numbers') else (None, 'x'))
                          ] + [[{}]]
            for b in values:
                a = copy.deepcopy(base)
                a['values'][q.id] = b
                if q.show_if and a['values'].get(q.show_if[0]) not in q.show_if[1]:
                    a['values'][q.show_if[0]] = q.show_if[1][0]
                take(a, ps[pid], f'{way} {q.id} = {str(b)[:60]}')
    return out


def file_refusals():
    """[(text, question, place, the value put there, the file)] of a worked example's case file
    with one place of it made wrong."""
    out = []
    store = band_app.RunStore.__new__(band_app.RunStore)
    store.presets = {}
    ps = presets()

    def places(o, path=()):
        for k, v in (o.items() if isinstance(o, dict) else
                     list(enumerate(o))[:1] if isinstance(o, list) else ()):
            yield path + (k,)
            yield from places(v, path + (k,))
    for pid in ('example_machine_today', 'example_battery_foil'):
        case = ps[pid]['case']
        for path in places(case):
            for b in (None, -1, 1234.5678901, 1e9, 1e-30, 'text', {}):
                d = copy.deepcopy(case)
                o = d
                for k in path[:-1]:
                    o = o[k]
                o[path[-1]] = b
                try:
                    store.preset({'preset': 'case_file', 'case_file': d})
                except band_app.RequestError as exc:
                    out.append((exc.text, exc.question, path, b, d))
    return out


@functools.lru_cache(None)
def files():
    return file_refusals()


def numbers(o):
    """Every number a case holds."""
    if isinstance(o, (dict, list)):
        return {x for v in (o.values() if isinstance(o, dict) else o) for x in numbers(v)}
    return {float(o)} if isinstance(o, (int, float)) and not isinstance(o, bool) else set()


class Refusals(unittest.TestCase):
    maxDiff = None

    def check(self, items, floor, most=SENTENCES):
        """Every (where, text) keeps the budget; ``floor`` guards against an empty list."""
        items = list(items)
        self.assertGreaterEqual(len(items), floor)
        wrong = [(where, faults(text, most), text) for where, text in items if faults(text, most)]
        self.assertEqual(wrong, [], f'{len(wrong)} of {len(items)}')

    def test_every_raise_of_the_app(self):
        texts, unknown = source_texts()
        self.assertEqual(unknown, [], 'a refusal written in a way this list does not read: use a '
                         'literal or a named text, or add its maker to MAKERS')
        # what the sheet says of one cell stands after the cell's name: a part, not a sentence
        self.check([(w, t) for w, e, t in texts if e != '_Bad'], 100)
        self.check([(w, t if t.endswith(('.', '?')) else t + '.') for w, e, t in texts
                    if e == '_Bad'], 15)

    def test_every_engine_text_through_the_door(self):
        self.check([(t, bpl.plain_error(ValueError(t))['text']) for t in engine_texts()], 900)

    def test_wrong_values_typed_into_every_question(self):
        self.check([(w, t) for t, w in typed_refusals().items()], 500)

    def test_wrong_places_of_a_case_file(self):
        texts = {}
        for text, _, path, b, _ in files():
            self.assertTrue(text.startswith(band_app.FILE_REFUSED), text)
            texts.setdefault(re.sub(r'(file holds -?[\d.]+)e[-+]\d+', r'\1', text),
                             f'{".".join(map(str, path))} = {b}')
        self.check([(w, t) for t, w in texts.items()], 500)

    def test_a_case_file_is_told_its_own_number_and_unit(self):
        """A file holds SI values: the number said is the number in the file, exactly, and what
        the file must hold is in SI; nothing is "entered" in a unit of the form."""
        form = {bpl.unit_label(u) for u in bpl.UNITS} - {bpl.file_unit(u) for u in bpl.UNITS}
        self.assertLessEqual({'m/min', 'MPa', 'µm', 'mm', 'kN', '°C', '%', 'l/min'}, form)
        named = 0
        for text, qid, path, b, case in files():
            with self.subTest(path=path, value=b, text=text):
                self.assertNotRegex(text, r'\b[Ee]nter\b')
                must = text.partition('The file must hold ')[2].split('"')[0]
                # the magnesium content is held in weight per cent in the file too
                must = must.replace(bpl.file_unit('wt_pct'), '')
                units = {w.strip('().,;') for w in must.split()}
                self.assertEqual(units & form, set())
                m = re.search(r'the file holds (-?\d[\d.]*(?:e[-+]\d+)?)', text)
                if m is None:
                    continue
                said = float(m.group(1))
                self.assertIn(said, numbers(case))
                q = bpl.QUESTION_BY_ID.get(qid)
                key = re.sub(r'\.\d+', '', '.'.join(map(str, path)))
                if q is not None and q.key == key and isinstance(b, (int, float)):
                    named += 1
                    self.assertEqual(said, b)
        self.assertGreater(named, 300)

    def test_every_unit_of_the_form_has_its_unit_in_a_file(self):
        for u, (_, mul, div, off) in bpl.UNITS.items():
            with self.subTest(unit=u):
                self.assertTrue(u in bpl.FILE_UNITS or (mul == div and not off), u)

    def test_the_value_and_the_limit_are_in_the_entered_unit(self):
        q = bpl.QUESTION_BY_ID
        for text, qid, si, want in (
                ('speed_m_s must be in (0, 100]', None, None, None),
                ('width_model.spray_header.nozzle_pitch_m must be > 0', 'nozzle_pitch', None,
                 'Distance between nozzles')):
            got = bpl.plain_error(ValueError(text))
            self.assertEqual(got['question'], qid)
            if want:
                self.assertTrue(got['text'].startswith(want), got['text'])
                self.assertIn(bpl.unit_label(q[qid].unit), got['text'])

    def test_the_engine_s_own_words_are_kept_when_no_rule_says_them(self):
        out = bpl.plain_error(ValueError('width_model.unknown_part must be a square'))
        self.assertEqual(out['engine'], 'width_model.unknown_part must be a square')
        self.assertNotIn('unknown_part', out['text'])


class NamedTexts(unittest.TestCase):
    def test_every_named_text_of_the_app_server(self):
        names = [n for n in vars(band_app) if n.endswith('_TEXT') and
                 isinstance(getattr(band_app, n), str)]
        self.assertGreater(len(names), 20)
        for n in names:
            with self.subTest(name=n):
                text = getattr(band_app, n)
                self.assertEqual([f for f in faults(text, 3 if n in THREE else 2)
                                  if 'full stop' not in f], [], text)


class SheetTexts(unittest.TestCase):
    def test_the_instructions_are_short_and_start_with_a_verb(self):
        self.assertLessEqual(len(sheet.HOW_TO), 6)
        for line in sheet.HOW_TO:
            with self.subTest(line=line):
                self.assertLessEqual(count(line), 20)
                self.assertIsNone(BAD.search(line))
                self.assertIn(line.split()[0], ('Fill', 'Leave', 'Keep', 'Write', 'Upload'))

    def test_what_a_cell_s_note_says(self):
        for key, text in sheet.PROBLEM_WORDS.items():
            with self.subTest(key=key):
                self.assertLessEqual(len(sentences(text)), 2)
                self.assertLessEqual(max(map(count, sentences(text))), 20)
                self.assertIsNone(BAD.search(text))


class Waiting(unittest.TestCase):
    def test_every_stage_is_at_most_eight_words(self):
        seen = set()
        for meta in ({'way_in': 'causes'}, {'way_in': 'setup'},
                     {'way_in': 'setup', 'kind': 'sensitivity', 'recipe': True,
                      'along_coil': True}):
            stages = band_app.run_stages(meta)
            self.assertTrue(stages)
            seen |= set(stages)
        for sid, name in seen:
            with self.subTest(stage=sid, name=name):
                self.assertLessEqual(count(name), STAGE)
                self.assertIsNone(BAD.search(name))
                # the picture of the mill starts with the same words
                first = re.split(r'[,(]', name)[0].strip()
                self.assertTrue(bpl.MILL_STAGES[sid][1].startswith(first), first)

    def test_how_long_it_takes(self):
        for args in ((), (95, 'last'), ((60, 300), 'plan'), ((60, 200), 'recipe'),
                     ((None, 200), 'recipe')):
            est = bpl.wait_estimate(*args)
            for text in (est['text'], est['late']):
                if text:
                    with self.subTest(args=args, text=text):
                        self.assertLessEqual(max(map(count, sentences(text))), 20)
                        self.assertIsNone(BAD.search(text))


class RunLines(unittest.TestCase):
    """The result words of a set-up run; the whole line is measured on the page over the eleven
    examples (``tests_browser/test_refusals.py``). It has 18 words, 7 of them "Set-up check, what
    moves it" with the time, so the result has 11. ``LONGER``: that no gauge control is in the
    number is said although a proposed pass, named by its two gauges, takes it over."""
    LONGER = {'recipe-demo': 15}      # and the two estimates of that pass disagree (SPEC29 A12)

    def test_the_result_of_every_set_up_example(self):
        for name, (_, way) in fixtures.DEMOS.items():
            if way != 'setup':
                continue
            view = bpl.setup_summary(fixtures.committed(name))['setup_view']
            text = bpl.run_result_words(view)
            with self.subTest(name=name, text=text):
                self.assertTrue(text)
                self.assertLessEqual(count(text), self.LONGER.get(name, RUN_LINE - 7))
                self.assertIsNone(BAD.search(text))
        self.assertEqual(len(self.LONGER), 1)
        self.assertEqual(bpl.run_result_words(None), '')


if __name__ == '__main__':
    unittest.main()
