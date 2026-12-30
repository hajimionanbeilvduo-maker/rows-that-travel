"""Read a narrow subset of Transitional OOXML from trusted, ordinary .xlsx files.

No Excel process, formula evaluation, link resolution outside the ZIP or disk extraction.
This is a teaching reader, not a general-purpose XML or workbook sanitizer.
"""
from __future__ import annotations
from dataclasses import dataclass
from io import BytesIO
import math
import posixpath
import re
from zlib import error as CompressionError
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
D = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
R = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_SOURCE = 8 * 1024 * 1024
MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 10_001
MAX_COLUMNS = 256
MAX_CELLS = 100_000
ESCAPE = re.compile(r'_[xX][0-9a-fA-F]{4}_')


class Hold(Exception):
    """A reason code, without workbook contents."""


def need(ok, code):
    if not ok:
        raise Hold(code)


def flag(value):
    need(value in (None, '0', '1', 'false', 'true'), "unsupported-flag")
    return value in ('1', 'true')


def zero(s):
    if s is None:
        return False
    need(len(s) <= 32, "unsupported-size")
    value = float(s)
    need(math.isfinite(value) and value >= 0, "unsupported-size")
    return value == 0


def number(s, upper, lower=1):
    need(isinstance(s, str) and re.fullmatch('[0-9]{1,9}', s), 'bad-index')
    value = int(s)
    need(lower <= value <= upper, "index-out-of-range")
    return value


def read_xml(z, path, tag):
    raw = z.read(path)
    # One encoding, no DTD or entities supplied by the document.
    text = raw.decode("utf-8-sig")
    need("<!DOCTYPE" not in text and "<!ENTITY" not in text and "\x00" not in text,
         "unsupported-xml")
    root = ET.fromstring(text)
    need(root.tag == tag, "unsupported-xml")
    return root


def relatives(z, path, base):
    result = {}
    for e in read_xml(z, path, R + 'Relationships'):
        need(e.tag == R + 'Relationship', "unexpected-relationship")
        key, target = e.attrib['Id'], e.attrib['Target']
        need(key and key not in result, "ambiguous-relationship")
        need(e.get("TargetMode", "Internal") == "Internal", "outside-relationship")
        need('\\' not in target and not target.startswith('//') and ':' not in target,
             "unsupported-target")
        name = posixpath.normpath(posixpath.join(base, target)).lstrip('/')
        need(not name.startswith('../') and name in z.NameToInfo, "missing-part")
        result[key] = (e.attrib['Type'], name)
    return result


def plain(item):
    if item is None:
        return ("blank", "")
    nodes = list(item)
    if len(nodes) != 1 or nodes[0].tag != S + 't' or len(nodes[0]):
        return ("unsupported", "")
    text = nodes[0].text or ""
    if ESCAPE.search(text):
        return ("unsupported", "")
    return ("text", text) if text else ("blank", "")


def cell(c, shared):
    if c.find(S + 'f') is not None:
        return ("formula", "")
    typ = c.get('t', 'n')
    if any(k.tag not in (S + 'v', S + 'is', S + 'extLst') for k in c):
        return ("unsupported", "")
    if len(c.findall(S + 'v')) + len(c.findall(S + 'is')) > 1:
        return ("unsupported", "")
    if typ == 'inlineStr':
        return plain(c.find(S + 'is')) if c.find(S + 'v') is None else ("unsupported", "")
    if c.find(S + 'is') is not None:
        return ("unsupported", "")
    value = c.findtext(S + 'v')
    if typ == 's':
        return shared[number(value, len(shared) - 1, 0)]
    if typ == 'n':
        return ("number", value) if value else ("blank", "")
    return ("unsupported", "")


def column(ref, row):
    match = re.fullmatch(r'([A-Z]{1,3})([1-9][0-9]{0,6})', ref)
    need(match and int(match[2]) == row, "bad-cell-reference")
    n = 0
    for ch in match[1]:
        n = n * 26 + ord(ch) - 64
    need(n <= MAX_COLUMNS, "column-limit")
    return n


@dataclass
class Grid:
    rows: list
    hidden_columns: set
    other_sheets: int
    hidden_sheets: int
    sheet_filter: bool
    table_count: int


def grid(root, shared, sheets):
    fmt = root.find(S + "sheetFormatPr")
    need(fmt is None or not (flag(fmt.get("zeroHeight")) or zero(fmt.get("defaultRowHeight"))
         or zero(fmt.get("defaultColWidth"))), "default-hidden")
    need(root.find(S + "mergeCells") is None, "merged-cells")
    need(len(root.findall(S + "sheetData")) == 1, "missing-sheet-data")
    need(all(e.tag.startswith(S) for e in root), "alternate-content")
    hidden = set()
    for col in root.findall(f"{S}cols/{S}col"):
        lo, hi = number(col.get("min"), 16384), number(col.get("max"), 16384)
        need(lo <= hi, "bad-column-span")
        if flag(col.get("hidden")) or zero(col.get("width")):
            hidden.update(range(lo, min(MAX_COLUMNS, hi) + 1))
    rows, last, total = [], 0, 0
    for row in root.find(S + "sheetData"):
        need(row.tag == S + "row", "unexpected-row")
        n = number(row.get("r"), 1_048_576)
        need(n > last, "unordered-rows")
        last = n
        cells, used = {}, set()
        for c in row:
            need(c.tag == S + "c", "unexpected-cell")
            key = column(c.attrib["r"], n)
            need(key not in used, "repeated-cell")
            used.add(key)
            total += 1
            need(total <= MAX_CELLS, "cell-limit")
            value = cell(c, shared)
            if value[0] != "blank":
                cells[key] = value
        if cells:
            is_hidden = flag(row.get("hidden")) or zero(row.get('ht'))
            rows.append((n, is_hidden, cells))
            need(len(rows) <= MAX_ROWS, "row-limit")
    return Grid(rows, hidden, len(sheets) - 1,
                sum(s.get('state', 'visible') != 'visible' for s in sheets),
                root.find(S + 'autoFilter') is not None,
                len(root.findall(f"{S}tableParts/{S}tablePart")))


def read_grid(data, name):
    need(len(data) <= MAX_SOURCE, "input-size-limit")
    try:
        with ZipFile(BytesIO(data)) as z:
            parts = z.infolist()
            need(len(parts) <= 256 and sum(p.file_size for p in parts) <= MAX_BYTES,
                 "package-size-limit")
            need(len({p.filename.casefold() for p in parts}) == len(parts), "duplicate-part")
            need(not any(p.flag_bits & 1 or p.filename.lower().endswith("vbaproject.bin")
                         for p in parts), "unsupported-container")
            roots = relatives(z, "_rels/.rels", "")
            entry = [path for kind, path in roots.values() if kind == D + '/officeDocument']
            need(entry == ['xl/workbook.xml'], "unsupported-workbook")
            book = read_xml(z, entry[0], S + 'workbook')
            links = relatives(z, 'xl/_rels/workbook.xml.rels', 'xl')
            sheets = book.findall(f'{S}sheets/{S}sheet')
            names = [t.attrib['name'].casefold() for t in sheets]
            need(len(names) == len(set(names)), "ambiguous-sheet")
            tabs = [t for t in sheets if t.attrib["name"] == name]
            need(len(tabs) == 1, "sheet-not-found")
            need(tabs[0].get("state", "visible") == "visible", "hidden-source")
            kind, path = links[tabs[0].attrib["{" + D + "}id"]]
            need(kind == D + "/worksheet", "unsupported-sheet")
            strings = [n for k, n in links.values() if k == D + "/sharedStrings"]
            need(len(strings) <= 1, "multiple-shared-tables")
            shared = []
            if strings:
                items = read_xml(z, strings[0], S + 'sst')
                shared = [plain(i) for i in items.findall(S + 'si')]
            return grid(read_xml(z, path, S + 'worksheet'), shared, sheets)
    except (BadZipFile, KeyError, UnicodeError, ET.ParseError, OSError, ValueError,
            IndexError, RuntimeError, EOFError, NotImplementedError, OverflowError, CompressionError) as exc:
        raise Hold("invalid-package") from exc

