"""Where a value of a case comes from, as the app noted it (issue 100).

The app writes one note into a case it builds: which mill, pass and material values the person
gave (measured or estimated); every other one is the starting point's. This module reads that note
back for the engine's own sentences, so that none calls a typical value "entered". A case without
the note (a file written by hand) names no origin: its values are its own entries."""

NOTE_PREFIX = 'Band app: '
ORIGIN_NOTE = NOTE_PREFIX + 'value origins'
START_NOTE = NOTE_PREFIX + 'starting point '
GIVEN = ('measured', 'estimated')


def noted(notes):
    """{case key: 'measured' | 'estimated'} of the note (empty without it)."""
    out = {}
    for n in notes or []:
        if isinstance(n, str) and n.startswith(ORIGIN_NOTE):
            body = n[len(ORIGIN_NOTE):].strip(' ().')
            for part in body.split('; '):
                o, _, ks = part.partition(': ')
                if o in GIVEN and ks != 'none':
                    for k in ks.split(', '):
                        out[k.strip()] = o
    return out


def not_given(case, keys):
    """Those of the case keys whose value the person did not give in the app: they are the
    starting point's. Empty for a case the app did not build, or built from a case file."""
    notes = [n for n in case.get('notes') or [] if isinstance(n, str)]
    if not any(n.startswith(ORIGIN_NOTE) for n in notes) or whose(case) is None:
        return []
    given = noted(notes)
    return [k for k in keys if k not in given]


def whose(case):
    """"the typical mill's" ... : the owner of a value the person did not give; None for an opened
    case file, whose values are the person's."""
    start = next((n[len(START_NOTE):].split(';')[0].strip() for n in case.get('notes') or []
                  if isinstance(n, str) and n.startswith(START_NOTE)), '')
    if start == 'case_file':
        return None
    return ('the typical mill\'s' if start in ('foil_mill', 'sheet_mill') else
            'the worked example\'s' if start.startswith('example_') else 'the starting point\'s')


def short(case, items, what=''):
    """The same for a first line, after a semicolon: "from the typical mill's values, not yours"
    where the person gave none of ``items``, "partly from ..." where they gave some, '' where
    they gave all. ``what``: the words for them, where the line also names a value of theirs."""
    missing = [bool(not_given(case, keys)) for _, keys in items]
    if not any(missing):
        return ''
    return (f'{what} ' if what else '') + (f'from {whose(case)} values, not yours' if all(missing)
                                           else f'partly from {whose(case)} values')


def sentence(case, items):
    """" The coil size and the winding tension are from the typical mill's values, not yours." of
    ``items`` ((words, case keys), ...); '' when the person gave every one of them."""
    names = [w for w, keys in items if not_given(case, keys)]
    if not names:
        return ''
    text = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
    verb = 'are' if len(names) > 1 or names[0].endswith('s') else 'is'
    return f' {text[:1].upper()}{text[1:]} {verb} from {whose(case)} values, not yours.'
