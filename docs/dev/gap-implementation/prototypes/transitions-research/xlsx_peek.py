"""List sheets and first rows of an .xlsx using only zipfile and xml (no macros run).
Usage: python3 -I scripts/xlsx_peek.py path.xlsx [max_rows]"""
import sys, zipfile, re
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
path = sys.argv[1]
nmax = int(sys.argv[2]) if len(sys.argv) > 2 else 8
z = zipfile.ZipFile(path)
names = z.namelist()
print("members:", names)
shared = []
if "xl/sharedStrings.xml" in names:
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    for si in root.findall("m:si", NS):
        shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
for n in sorted(names):
    if not re.match(r"xl/worksheets/sheet\d+\.xml", n):
        continue
    root = ET.fromstring(z.read(n))
    rows = root.findall(".//m:sheetData/m:row", NS)
    print("==", n, "rows:", len(rows))
    for r in rows[:nmax]:
        out = []
        for c in r.findall("m:c", NS):
            v = c.find("m:v", NS)
            val = v.text if v is not None else ""
            if c.get("t") == "s" and val != "":
                val = shared[int(val)]
            out.append(val[:18])
        print("   ", out[:14])
