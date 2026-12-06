"""Make the data-sheet fixtures of SPEC28 package 7b (``tests/test_band_sheet.py`` reads them).

    python tests/fixtures/sheets/make_fixtures.py

Two kinds of file, named for what they are:

- ``synthetic_excel_like.xlsx`` and the four ``synthetic_*`` refusals are written by THIS SCRIPT,
  not by a spreadsheet program. The first reproduces what Microsoft Excel does when it saves a
  workbook: every text in ``xl/sharedStrings.xml`` (one with rich-text runs), cell types ``s``,
  ``str``, ``n``, ``b`` and an ``inlineStr`` left over, rewritten styles, ``<c>`` elements
  without ``r`` attributes, a number in scientific notation, a date-formatted number and a
  formula with its cached value; and what a person does: a column inserted, rows moved, blank
  rows and a notes row. No workbook saved by Microsoft Excel is committed yet (the owner
  supplies one; SPEC28 7b.6).
- ``libreoffice_saved_setup.xlsx``: a workbook written by ``band_sheet.to_xlsx`` with values
  filled in by this script, then opened and saved by LibreOffice Calc (``soffice --headless
  --convert-to xlsx``), when ``soffice`` is on this computer. The version used is written in
  ``libreoffice_saved_setup.txt``. Without ``soffice`` that file is left as it is.

The values filled in, and what each must read back as, are in ``EXPECTED`` of
``tests/test_band_sheet.py``.
"""
import io
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from physicroll import band_app, band_plain as bpl, band_sheet as bs   # noqa: E402

NS = bs.NS
DATE = '2026-12-06'


def _zip(parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data if isinstance(data, bytes) else data.encode('utf-8'))
    return buf.getvalue()


def causes_sheet():
    pre = {p['id']: p for p in bpl.presets(band_app.load_worked_examples())}['foil_mill']
    return bs.make('causes', pre, None, [], {'values': {}}, tool_version='physicroll fixture',
                   made=DATE)


def _table(xml):
    """{row number: {column: text}} of one sheet written by ``to_xlsx`` (inline strings)."""
    root = ET.fromstring(xml)
    out = {}
    for row in root.iter(f'{{{NS}}}row'):
        r = int(row.get('r'))
        for c in row:
            n, _ = bs._ref_col(c.get('r'))
            t = ''.join(x.text or '' for x in c.iter(f'{{{NS}}}t'))
            out.setdefault(r, {})[n] = t
    return out


def excel_like():
    """The causes sheet of the typical foil mill, filled in and saved "as Excel would"."""
    src = zipfile.ZipFile(io.BytesIO(bs.to_xlsx(causes_sheet())))
    names = [n for n in src.namelist() if n.startswith('xl/worksheets/')]
    shared, index = [], {}

    def sst(text):
        if text not in index:
            index[text] = len(shared)
            shared.append(text)
        return index[text]

    sheets = {}
    for name in names:
        tab = _table(src.read(name))
        rows = [tab[k] for k in sorted(tab)]
        header = next((i for i, r in enumerate(rows) if r.get(1) == 'id' and
                       'Your value' in r.values()), None)
        cells_xml = []
        if header is not None:
            vcol = [k for k, v in rows[header].items() if v == 'Your value'][0]
            ocol = next((k for k, v in rows[header].items() if v == 'Measured or estimated'),
                        None)
            by_id = {r.get(1): i for i, r in enumerate(rows)}
        out_rows = []
        for i, r in enumerate(rows):
            # a person inserted a column after "Question" (column 2): every later cell moves
            shifted = {}
            for k, v in r.items():
                shifted[k + 1 if k > 2 else k] = v
            if i == header:
                shifted[3] = 'My notes'
            out_rows.append(shifted)
        special = {}
        if header is not None:
            def put(qid, kind, value, origin=None):
                if qid in by_id:
                    special[(by_id[qid], vcol + 1)] = (kind, value)
                    if origin and ocol:
                        special[(by_id[qid], ocol + 1)] = ('s', origin)
            put('orientation', 'rich', ('Stripes along the strip ', '(lengthwise bands at fixed '
                                        'places across the width)'))
            put('exit_speed', 'n', '7.8E2', 'measured')
            put('strip_width', 'inline', '1 250')
            put('exit_gauge', 'date', '45000')
            put('entry_gauge', 'formula', ('40+10', '50'))
            put('positions_repeat', 'b', '1')
            put('continuity', 's', 'continuous')
            put('wr_diameter', 'str', '270')
            put('band_positions', 's', '400; 900')
            put('friction', 's', '0,03')
            put('mill_modulus', 'n', '4.5E0', 'Measured')
            put(bs.CASE_NAME_ID, 's', 'coil 4711')
        rows_xml = []
        order = list(range(len(out_rows)))
        if header is not None and len(order) > header + 6:
            # rows moved: the last two value rows go to just below the header, a blank row and
            # a notes row (text in "Question" only) are inserted
            tail = order[-2:]
            order = order[:header + 1] + tail + [-1, -2] + order[header + 1:-2]
        for i in order:
            if i == -1:
                rows_xml.append('<row/>')
                continue
            if i == -2:
                rows_xml.append(f'<row><c/><c t="s"><v>{sst("Checked with the shift lead")}</v>'
                                '</c></row>')
                continue
            cells = []
            r = out_rows[i]
            for col in range(1, max(list(r) + [1]) + 2):
                sp = special.get((i, col))
                text = r.get(col)
                if sp is not None:
                    kind, value = sp
                    if kind == 'rich':
                        idx = len(shared)
                        shared.append(('rich', value))
                        cells.append(f'<c s="3" t="s"><v>{idx}</v></c>')
                    elif kind == 'n':
                        cells.append(f'<c s="3"><v>{value}</v></c>')
                    elif kind == 'date':
                        cells.append(f'<c s="8"><v>{value}</v></c>')
                    elif kind == 'formula':
                        cells.append(f'<c s="3"><f>{value[0]}</f><v>{value[1]}</v></c>')
                    elif kind == 'b':
                        cells.append(f'<c s="3" t="b"><v>{value}</v></c>')
                    elif kind == 'str':
                        cells.append(f'<c s="3" t="str"><v>{value}</v></c>')
                    elif kind == 'inline':
                        cells.append(f'<c s="3" t="inlineStr"><is><t>{value}</t></is></c>')
                    else:
                        cells.append(f'<c s="3" t="s"><v>{sst(value)}</v></c>')
                elif text:
                    cells.append(f'<c s="2" t="s"><v>{sst(text)}</v></c>')
                else:
                    cells.append('<c s="2"/>')
            rows_xml.append('<row>' + ''.join(cells) + '</row>')
        sheets[name] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                        f'<worksheet xmlns="{NS}" xmlns:r="{bs.NS_R}"><sheetData>'
                        + ''.join(rows_xml) + '</sheetData></worksheet>')
    sst_xml = ''.join(
        (f'<si><r><rPr><b/></rPr><t xml:space="preserve">{bs._x(x[1][0])}</t></r>'
         f'<r><t>{bs._x(x[1][1])}</t></r></si>') if isinstance(x, tuple) else
        f'<si><t xml:space="preserve">{bs._x(x)}</t></si>' for x in shared)
    parts = {n: src.read(n) for n in src.namelist() if n not in names}
    for n, x in sheets.items():
        parts[n] = x
    parts['xl/sharedStrings.xml'] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                                     f'<sst xmlns="{NS}" count="{len(shared)}" '
                                     f'uniqueCount="{len(shared)}">{sst_xml}</sst>')
    # rewritten styles: Excel's own order, with style 8 a date format
    parts['xl/styles.xml'] = re.sub(
        r'<cellXfs count="8">(.*)</cellXfs>',
        lambda m: '<cellXfs count="9">' + m.group(1) + '<xf numFmtId="14" fontId="0" '
        'fillId="0" borderId="1" xfId="0" applyNumberFormat="1"/></cellXfs>',
        parts['xl/styles.xml'].decode('utf-8'), flags=re.S)
    parts['xl/_rels/workbook.xml.rels'] = parts['xl/_rels/workbook.xml.rels'].decode(
        'utf-8').replace('</Relationships>', f'<Relationship Id="rIdSS" Type="{bs.NS_R}/'
                         'sharedStrings" Target="sharedStrings.xml"/></Relationships>')
    parts['[Content_Types].xml'] = parts['[Content_Types].xml'].decode('utf-8').replace(
        '</Types>', '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.'
        'openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
    return _zip(parts)


def refusals():
    """Four workbooks the reader refuses whole."""
    good = zipfile.ZipFile(io.BytesIO(bs.to_xlsx(causes_sheet())))
    base = {n: good.read(n) for n in good.namelist()}
    macro = dict(base)
    macro['xl/vbaProject.bin'] = b'\xd0\xcf\x11\xe0 not a real macro project'
    doctype = dict(base)
    doctype['xl/workbook.xml'] = doctype['xl/workbook.xml'].decode('utf-8').replace(
        '<workbook ', '<!DOCTYPE workbook [<!ENTITY a "aaaaaaaaaa">]>\n<workbook ', 1)
    bomb = dict(base)
    bomb['xl/worksheets/sheet9.xml'] = b'<a>' + b' ' * (4 * 1024 * 1024) + b'</a>'
    return {'synthetic_macro.xlsm': _zip(macro), 'synthetic_doctype.xlsx': _zip(doctype),
            'synthetic_zip_bomb.xlsx': _zip(bomb)}


def setup_sheet_filled():
    """The battery-foil set-up example's sheet with values typed in (before LibreOffice)."""
    pre = {p['id']: p for p in bpl.presets(band_app.load_worked_examples())}[
        'example_setup_check']
    answers = bpl.answers_from_case(pre['case'])
    answers['way_in'] = 'setup'
    sheet = bs.make('setup', pre, answers['values'].get('product'), ['coil_run'], answers,
                    tool_version='physicroll fixture', made=DATE)
    fill = {'exit_speed': ('700', 'measured'), 'friction': ('0,03', None),
            'alloy': ('1070', None), 'recipe_mode': ('Use my passes', None),
            'entry_tension': ('35 MPa', 'measured'), 'ac_thread_speed': ('60', None)}
    for r in sheet['rows']:
        if r['id'] in fill:
            r['value'], r['origin'] = fill[r['id']]
        if r['id'] == 'pitch_observations' or r['id'] != 'route':
            continue
        r['values'][0] = {'label': 'S1', 'entry_thickness_m': '260', 'exit_thickness_m': '130',
                          'mean_flow_stress_pa': '150', 'friction_coefficient': '0.03',
                          'entry_tension_pa': '20', 'exit_tension_pa': '30',
                          'exit_speed_m_s': '300'}
        r['values'][2] = {'label': 'F2', 'entry_thickness_m': '130', 'exit_thickness_m': '60',
                          'mean_flow_stress_pa': '170', 'friction_coefficient': '0.03',
                          'entry_tension_pa': '30', 'exit_tension_pa': '40',
                          'exit_speed_m_s': '500'}
    sheet['case_name'] = 'coil 4711'
    return bs.to_xlsx(sheet)


def libreoffice(data):
    exe = shutil.which('soffice') or shutil.which('libreoffice')
    if exe is None:
        print('soffice not found: libreoffice_saved_setup.xlsx left as it is')
        return
    work = Path(tempfile.mkdtemp(prefix='sheet-lo-'))
    try:
        (work / 'in').mkdir()
        (work / 'in' / 'filled.xlsx').write_bytes(data)
        subprocess.run([exe, '--headless', '--calc', '--convert-to', 'xlsx', '--outdir',
                        str(work / 'out'), str(work / 'in' / 'filled.xlsx')], check=True,
                       timeout=180, capture_output=True)
        (HERE / 'libreoffice_saved_setup.xlsx').write_bytes((work / 'out' / 'filled.xlsx')
                                                            .read_bytes())
        version = subprocess.run([exe, '--version'], capture_output=True, text=True,
                                 timeout=60).stdout.strip()
        (HERE / 'libreoffice_saved_setup.txt').write_text(
            'libreoffice_saved_setup.xlsx: written by band_sheet.to_xlsx with values filled in '
            'by make_fixtures.py, then opened and saved by\n' + version +
            ' (soffice --headless --calc --convert-to xlsx).\n', encoding='utf-8')
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    (HERE / 'synthetic_excel_like.xlsx').write_bytes(excel_like())
    for name, data in refusals().items():
        (HERE / name).write_bytes(data)
    libreoffice(setup_sheet_filled())
    for p in sorted(HERE.glob('*.xls*')):
        print(p.name, p.stat().st_size)


if __name__ == '__main__':
    main()
