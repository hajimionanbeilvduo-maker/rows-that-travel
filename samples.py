"""Deterministic, tiny OOXML test documents. No third-party workbooks or libraries."""
from __future__ import annotations
from io import BytesIO
import argparse
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_STORED, ZipFile, ZipInfo

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
DOC = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
PREFIX = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
MEDIA = 'application/vnd.openxmlformats-officedocument.spreadsheetml.'
CASES = ("filtered", "manual", "cropped", "archive", "notes", "stale", "formula",
         "replaced", "hidden-approved", "duplicate", "unapplied", "split-quantity")
H = ("Shipment", "Depot", "Units")
A, B = ("P-0012", "EAST", 8), ("P-0041", "EAST", 5)
W, E = ("P-0099", "WEST", 31), ("P-0137", "EAST", 31)


def sheet(rows, hidden=(), criterion=None, hidden_col=None, text_mode="inline",
          strings=None, dropped_dimension=False):
    """Create explicit storage states, including states a spreadsheet app may recalculate."""
    parts = [f'<worksheet xmlns="{MAIN}" xmlns:r="{DOC}">']
    if criterion:
        parts.append('<sheetPr filterMode="1"/>')
    if not dropped_dimension:
        last = chr(64 + max(map(len, rows)))
        parts.append(f'<dimension ref="A1:{last}{len(rows)}"/>')
    parts.append('<sheetViews><sheetView workbookViewId="0"/></sheetViews>')
    parts.append('<sheetFormatPr defaultRowHeight="15"/><cols>')
    for n in range(1, max(map(len, rows)) + 1):
        flag = ' hidden="1"' if n == hidden_col else ''
        parts.append(f'<col min="{n}" max="{n}" width="18" customWidth="1"{flag}/>')
    parts.append('</cols><sheetData>')
    for n, values in enumerate(rows, 1):
        flag = ' hidden="1"' if n in hidden else ''
        parts.append(f'<row r="{n}"{flag}>')
        for j, value in enumerate(values):
            ref = f'{chr(65 + j)}{n}'
            if value is None:
                continue
            if isinstance(value, tuple):
                expr, cached = value
                parts.append(f'<c r="{ref}"><f>{escape(expr)}</f><v>{cached}</v></c>')
            elif isinstance(value, str):
                if text_mode == "shared":
                    strings.setdefault(value, len(strings))
                    parts.append(f'<c r="{ref}" t="s"><v>{strings[value]}</v></c>')
                else:
                    s = escape(value)
                    parts.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{s}</t></is></c>')
            else:
                parts.append(f'<c r="{ref}"><v>{value}</v></c>')
        parts.append('</row>')
    parts.append('</sheetData>')
    if criterion:
        parts.append(f'<autoFilter ref="A1:C{len(rows)}"><filterColumn colId="1">'
                     f'<filters><filter val="{criterion}"/></filters></filterColumn></autoFilter>')
    parts.append('</worksheet>')
    return ''.join(parts)


def xlsx(rows, *, archive=False, shared=False, sheet_name="Dispatch", other_first=False,
         absolute=False, hidden_sheet=False, **kwargs):
    strings = {}
    main = sheet(rows, text_mode="shared" if shared else "inline", strings=strings, **kwargs)
    tabs = [(sheet_name, "hidden" if hidden_sheet else "visible", main)]
    if archive or other_first:
        tabs.append(("Prior", "hidden" if archive else "visible", sheet([H, W])))
    if other_first:
        tabs.reverse()
    files = {}
    types = [f'<Types xmlns="{TYPES}">',
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
             '<Default Extension="xml" ContentType="application/xml"/>',
             f'<Override PartName="/xl/workbook.xml" ContentType="{MEDIA}sheet.main+xml"/>']
    files['_rels/.rels'] = (f'<Relationships xmlns="{REL}"><Relationship Id="rId1" '
                            f'Type="{DOC}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    rels = [f'<Relationships xmlns="{REL}">']
    workbook = [f'<workbook xmlns="{MAIN}" xmlns:r="{DOC}"><bookViews><workbookView/></bookViews><sheets>']
    for i, (name, state, xml) in enumerate(tabs, 1):
        # Intentionally use a relationship id distinct from the sheet id.
        rel_id = f'rId{i + 5}'
        target = f'worksheets/sheet{i}.xml'
        path = f'xl/{target}'
        workbook.append(f'<sheet name="{name}" sheetId="{i}" state="{state}" r:id="{rel_id}"/>')
        types.append(f'<Override PartName="/{path}" ContentType="{MEDIA}worksheet+xml"/>')
        target = '/' + path if absolute else target
        rels.append(f'<Relationship Id="{rel_id}" Type="{DOC}/worksheet" Target="{target}"/>')
        files[path] = xml
    if shared:
        types.append(f'<Override PartName="/xl/sharedStrings.xml" ContentType="{MEDIA}sharedStrings+xml"/>')
        rels.append(f'<Relationship Id="strings" Type="{DOC}/sharedStrings" Target="sharedStrings.xml"/>')
        files['xl/sharedStrings.xml'] = f'<sst xmlns="{MAIN}">' + ''.join(
            f'<si><t xml:space="preserve">{escape(s)}</t></si>' for s in strings) + '</sst>'
    files['[Content_Types].xml'] = ''.join(types) + '</Types>'
    files['xl/workbook.xml'] = ''.join(workbook) + '</sheets></workbook>'
    files['xl/_rels/workbook.xml.rels'] = ''.join(rels) + '</Relationships>'
    return zip_xml(files)


def zip_xml(files):
    stream = BytesIO()
    with ZipFile(stream, 'w') as z:
        for name, value in sorted(files.items()):
            info = ZipInfo(name, (2024, 1, 1, 0, 0, 0))
            info.compress_type, info.create_system = ZIP_STORED, 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, (PREFIX + value).encode("utf-8"))
    return stream.getvalue()


def fixture(name):
    if name == "filtered":
        return xlsx([H, A, W, B], hidden=(3,), criterion="EAST", shared=True)
    if name == "manual":
        return xlsx([H, A, E, B], hidden=(3,))
    if name == "cropped":
        return xlsx([H, A, B])
    if name == "archive":
        return xlsx([H, A, B], archive=True, shared=True)
    if name == "notes":
        return xlsx([H + ("Internal",), A + ("Dock N4",), B + ("Call desk",)], hidden_col=4)
    if name == "stale":
        return xlsx([H, A, W, B], criterion="EAST")
    if name == "formula":
        return xlsx([H, A, ("P-0041", "EAST", ("2+3", 5))])
    if name == "replaced":
        return xlsx([H, A, ("P-0042", "EAST", 5)])
    if name == "hidden-approved":
        return xlsx([H, A, B], hidden=(3,))
    if name == "duplicate":
        return xlsx([H, A, B, A], hidden=(4,))
    if name == "unapplied":
        return xlsx([H, W, A, B])
    if name == "split-quantity":
        return xlsx([H, ("P-0012", "EAST", 7), ("P-0041", "EAST", 6)])
    raise ValueError("unknown case")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Materialize fictional workbooks into a new folder.")
    p.add_argument("folder", type=Path)
    target = p.parse_args().folder
    target.mkdir(parents=True, exist_ok=False)
    for case in CASES:
        with (target / (case + ".xlsx")).open("xb") as f:
            f.write(fixture(case))
    print(f"Wrote {len(CASES)} synthetic test files.")

