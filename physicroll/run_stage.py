"""Which part of a run the engine is in (issue 97: the waiting view of the app).

The engine says so by calling ``reached(stage)`` where a part begins; the app listens on the
thread that runs it (``listening``). Without a listener, as on the command line, in the tests and
in the child processes of a run, a call does nothing. Nothing here is read by a computation: no
result depends on it. The stages of each kind of run, in order, are ``band_app.STAGE_IDS`` and
``band_plain.SETUP_STAGE_IDS`` with their neighbours.
"""
from contextlib import contextmanager
import threading

_here = threading.local()


@contextmanager
def listening(listener):
    """Call ``listener(stage)`` for every part reached on this thread inside the block."""
    before = getattr(_here, 'listener', None)
    _here.listener = listener
    try:
        yield
    finally:
        _here.listener = before


def reached(stage):
    """The part ``stage`` of the run begins (does nothing without a listener)."""
    listener = getattr(_here, 'listener', None)
    if listener is not None:
        listener(stage)
