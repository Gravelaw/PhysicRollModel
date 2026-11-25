"""Traceback of the width-section failure on a sheet pass of the mill-data route (S1 as case
pass, healthy base case): width: KeyError: 'reason'."""
import copy, traceback
import p4common as pc
from physicroll import band_diagnosis as bd, band_width as bw, band_process as bp
c = pc.base_case('S1', (), quick=True)
orig = bp.failed
def failed(where, exc):
    if isinstance(exc, KeyError):
        traceback.print_exception(type(exc), exc, exc.__traceback__)
    return orig(where, exc)
bw.failed = failed
bd.bp.failed = failed
bd.diagnose(copy.deepcopy(c))
