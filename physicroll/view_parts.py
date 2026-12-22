"""One part of a result page or report that cannot be drawn does not take the rest with it.

``part(title, make, instead)`` returns ``make()``. Inside ``guarded(log)`` an error of a part is
logged with its traceback, the part's title is kept, and ``instead`` stands in its place, so the
other parts are drawn. Outside ``guarded`` (the command line, the tests) the error is raised as
before: a fault is never hidden from whoever develops the tool."""
from contextlib import contextmanager
from threading import local

_HERE = local()                       # per thread: a run's guard never reaches another request

FAILED_TEXT = 'This part could not be drawn: {title}. The reason is in the app\'s log.'


@contextmanager
def guarded(log):
    """Errors of the parts formed inside: ``log()`` is called in the error's context. Gives the
    list of the titles that failed, in order, each once."""
    before = getattr(_HERE, 'state', None)
    failed = []
    _HERE.state = (log, failed)
    try:
        yield failed
    finally:
        _HERE.state = before


def part(title, make, instead=None):
    state = getattr(_HERE, 'state', None)
    if state is None:
        return make()
    try:
        return make()
    except Exception:                 # logged: the part says so, the others are drawn
        log, failed = state
        log()
        if title not in failed:
            failed.append(title)
        return instead


def failed_text(title):
    return FAILED_TEXT.format(title=title)
