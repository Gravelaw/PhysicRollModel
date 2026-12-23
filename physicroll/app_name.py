"""The app's name and the lines that go with it (issue 99), in one place.

The app was called "Band Screening" up to version 0.3.0rc1; the runs a person made with it are
still found (``band_desktop.data_folder``). Module names, schema names, the API paths, the
stored formats and the program file's name keep their earlier names.
"""
APP_NAME = 'PhysicRoll'
APP_SUBTITLE = 'Screening for aluminium cold and foil rolling'
# the standing line of the page's header: true for a shortlist of causes, for causes from
# published rules and for a set-up check (each result carries its own statement as well)
APP_LINE = ('Screening from models and published rules, not compared with plant data: '
            'for checking, not a finding')
# the one sentence the front page opens with: what the tool is and is not
APP_SENTENCE = (
    'It shortlists what could cause a fault on the strip or coil, and shows how close a set-up '
    'comes to its limits; it does not name the cause or approve the set-up.')
OLD_APP_NAME = 'Band Screening'         # up to 0.3.0rc1: the data folder on Windows
POSIX_DATA_NAME = 'physicroll'
OLD_POSIX_DATA_NAME = 'band-screening'
# who wrote it and where it comes from (NOTICE, CITATION.cff, docs/authorship.md)
AUTHOR = 'Akshay Jain / Gravelaw'
ORIGIN = 'https://github.com/Gravelaw/PhysicRollModel'
# a unique string that a code search finds in copies of this code. It is public, not a secret, and
# proves nothing by itself: docs/authorship.md says how the author proves authorship
ORIGIN_MARK = 'physicroll-origin-75fc738e75d3d48e175cb74942b4a0c0'
