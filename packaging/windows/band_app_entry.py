"""Entry script of the frozen band app (SPEC28 package 1), built by ``band-app.spec``.

``multiprocessing.freeze_support()`` must come first: the engine's process pool starts this same
program again for each worker, and without it a worker would start a second app instead of
computing (the pool then falls back to one process, SPEC28 D8 and O7).
"""
import multiprocessing
import sys

if __name__ == '__main__':
    multiprocessing.freeze_support()
    from physicroll import band_desktop
    sys.exit(band_desktop.main())
