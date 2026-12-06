"""Resolve code locations: (file, regex) -> executable lines that match, outside docstrings and
comments, with the innermost enclosing function. Used by classify.py to turn the hand-written
mapping specs into line numbers; every match is printed by `python3.12 codemap.py show ID` so the
mapping can be read and confirmed."""
import ast
import functools
import io
import re
import tokenize

PKG = '/home/user/PhysicRollModel/physicroll/'


@functools.lru_cache(None)
def _file(f):
    src = open(PKG + f, encoding='utf-8').read()
    lines = src.split('\n')
    tree = ast.parse(src)
    funcs = []
    strings = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            funcs.append((n.lineno, n.end_lineno, n.name, isinstance(n, ast.ClassDef)))
        body = getattr(n, 'body', None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and \
                isinstance(getattr(body[0], 'value', None), ast.Constant) and \
                isinstance(body[0].value.value, str):
            strings.update(range(body[0].lineno, body[0].end_lineno + 1))
    # string-only expression statements anywhere (block comments written as strings)
    for n in ast.walk(tree):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and \
                isinstance(n.value.value, str):
            strings.update(range(n.lineno, n.end_lineno + 1))
    return lines, funcs, strings


def enclosing(f, line):
    _, funcs, _ = _file(f)
    best = None
    for a, b, name, is_cls in funcs:
        if a <= line <= b and not is_cls:
            if best is None or a >= best[0]:
                best = (a, b, name)
    if best is None:
        return ('<module>', line, line)
    # qualify methods with their class
    cls = [n for a, b, n, c in funcs if c and a <= best[0] <= b]
    name = (cls[-1] + '.' if cls else '') + best[2]
    return (name, best[0], best[1])


def find(f, pattern, within=None):
    """Executable lines of file f matching regex; `within` = function name restricts."""
    lines, _, strings = _file(f)
    rx = re.compile(pattern)
    out = []
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if not s or s.startswith('#') or i in strings:
            continue
        code = l.split('  #')[0]
        if rx.search(code):
            fn = enclosing(f, i)
            if within and fn[0].split('.')[-1] != within and fn[0] != within:
                continue
            out.append((i, fn))
    return out


def snippet(f, line, ctx=0):
    lines, _, _ = _file(f)
    return '\n'.join(f'{f}:{j}: {lines[j-1]}' for j in range(max(1, line - ctx),
                                                           min(len(lines), line + ctx) + 1))


@functools.lru_cache(None)
def _stmts(f):
    src = open(PKG + f, encoding='utf-8').read()
    tree = ast.parse(src)
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.stmt):
            out.append((n.lineno, n.end_lineno, n))
    return out


def statement(f, line):
    """The innermost statement containing ``line`` (for a compound statement whose header holds
    the line, the compound statement itself): returns the ast node."""
    best = None
    for a, b, n in _stmts(f):
        if a <= line <= b:
            body_start = None
            if hasattr(n, 'body') and isinstance(n.body, list) and n.body and \
                    not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body_start = n.body[0].lineno
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if body_start is not None and line >= body_start:
                continue            # the line is in the body: a child statement holds it
            if best is None or (b - a) <= (best.end_lineno - best.lineno):
                best = n
    return best
