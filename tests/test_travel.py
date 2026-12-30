"""Offline regression suite plus an exhaustive, independent small-domain check."""
from __future__ import annotations
from collections import Counter
import contextlib
import io
from itertools import product, permutations
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from samples import A, B, CASES, E, H, W, fixture, xlsx, zip_xml
from travel import inspect, main

APPROVAL = (ROOT / 'approval.json').read_bytes()
EXPECTED = b"Shipment,Depot,Units\r\nP-0012,EAST,8\r\nP-0041,EAST,5\r\n"
ALLOW = {"filtered", "cropped", "archive", "notes", "stale", "unapplied"}
REASONS = {"manual":"roster-mismatch", "formula":"formula", "replaced":"roster-mismatch",
           "hidden-approved":"hidden-target", "duplicate":"duplicate-shipment",
           "split-quantity":"quantity-mismatch"}


def change_xml(data, old, new, name="xl/worksheets/sheet1.xml"):
    with ZipFile(io.BytesIO(data)) as z:
        parts = {k: z.read(k).decode("utf-8").split("?>", 1)[1] for k in z.namelist()}
    assert old in parts[name]
    parts[name] = parts[name].replace(old, new, 1)
    return zip_xml(parts)


class Travel(unittest.TestCase):
    def hold(self, data, reason=None, approval=APPROVAL):
        report, payload = inspect(data, approval)
        self.assertIsNone(payload)
        self.assertEqual(report['original'], 'DO_NOT_FORWARD')
        self.assertEqual(report['candidate'], 'HOLD')
        self.assertNotIn('csv_sha256', report)
        if reason:
            self.assertEqual(report["reason"], reason)

    def test_named_cases(self):
        self.assertEqual(set(CASES), ALLOW | REASONS.keys())
        for name in CASES:
            with self.subTest(name=name):
                data = fixture(name)
                if name in ALLOW:
                    r, val = inspect(data, APPROVAL)
                    self.assertEqual(r['original'], 'DO_NOT_FORWARD')
                    self.assertEqual(r['candidate'], 'REVIEW_CSV')
                    self.assertEqual(r['output_units'], 13)
                    self.assertEqual(val, EXPECTED)
                else:
                    self.hold(data, REASONS[name])

    def test_same_totals_different_disposition(self):
        f, m = [inspect(fixture(k), APPROVAL)[0] for k in ("filtered", "manual")]
        for key, val in dict(stored=3, hidden=1, unhidden=2, stored_units=44, unhidden_units=13).items():
            self.assertEqual((f[key], m[key]), (val, val))
        self.assertNotEqual(f["candidate"], m["candidate"])
        self.assertEqual((f["sheet_filter"], m["sheet_filter"]), (True, False))
        self.assertEqual(m["unexpected"], 1)
        self.assertEqual(inspect(fixture("split-quantity"), APPROVAL)[0]["changed"], 2)

    def test_metadata_is_scoped(self):
        archive, notes, stale = [inspect(fixture(k), APPROVAL)[0] for k in ("archive","notes","stale")]
        self.assertEqual((archive["stored"], archive["other_sheets"], archive["hidden_sheets"]), (2,1,1))
        self.assertEqual((notes["extra_columns"], notes["hidden_columns_with_headers"]), (1,1))
        self.assertEqual((stale["sheet_filter"], stale["unhidden"]), (True,3))
        self.assertNotIn('Dock N4', json.dumps(notes))

    def test_relationships_order_and_string_encodings(self):
        for order in permutations(range(3)):
            rows = [tuple(item[n] for n in order) for item in (H,B,W,A)]
            for linked in (True,False):
                data = xlsx(rows, other_first=True, absolute=linked,
                            dropped_dimension=True, shared=linked)
                self.assertEqual(inspect(data, APPROVAL)[1], EXPECTED)

    def test_reject_bad_shapes(self):
        for next_row in [(12,"EAST",8),("P-0012"," EAST",8),("P-0012","EAST","8"),
                         ("P-0012","EAST",-1),("P-0012","EAST",1.5),
                         ("P-0012","EAST",0),("P-0012","EAST",None),
                         ("p-0012","EAST",8),("P-0012\n","EAST",8),
                         ("=100+12","EAST",8),("P-0012","=EAST",8),
                         ("P-0012","EAST",("2*4",8)),A + ("unlabelled",)]:
            with self.subTest(row=next_row):
                self.hold(xlsx([H, next_row, B]))
        self.hold(xlsx([H,A,B],hidden_col=2),"hidden-required-column")
        self.hold(xlsx([H,A,B],hidden=(1,)),"hidden-header")
        self.hold(xlsx([H,A,B],hidden_sheet=True, other_first=True),"hidden-source")
        self.hold(xlsx([H,A,B],sheet_name="Other"),"sheet-not-found")
        self.hold(xlsx([H + ("shipment",),A,B]),"ambiguous-header")
        self.hold(xlsx([H]),"no-records")
        self.hold(xlsx([H,A,B,("P-0012","WEST",8)]),"duplicate-shipment")

    def test_roster_required_and_unambiguous(self):
        for raw in [b'',b'{}',b'{"version":1,"version":2}',b'null',b'[1,2]']:
            self.hold(fixture("cropped"), approval=raw)
        for patch in ({"depot":"east"}, {"items":[]}, {"items":[["P-0012",8],["P-0012",8]]},
                      {"version":True}, {"version":"1"}, {"unknown":1}, {"items":[["P-0012",True]]}):
            p = {**json.loads(APPROVAL),**patch}
            self.hold(fixture("cropped"),approval=json.dumps(p).encode())

    def test_explicit_approval_drives_order(self):
        p = {"version":1,"sheet":"Feed","depot":"NORTH","items":[["R-04",6],["R-01",15]]}
        data = xlsx([H,("R-01","NORTH",15),W,("R-04","NORTH",6)],sheet_name='Feed')
        r, b = inspect(data,json.dumps(p).encode())
        self.assertEqual(r["output_units"],21)
        self.assertEqual(b,b"Shipment,Depot,Units\r\nR-04,NORTH,6\r\nR-01,NORTH,15\r\n")

    def test_structural_changes(self):
        f = fixture('cropped')
        self.hold(b'not an xlsx', 'invalid-package')
        self.hold(f[:256], 'invalid-package')
        self.hold(change_xml(f,'r="B2"','r="A2"'), 'repeated-cell')
        self.hold(change_xml(f,'r="B2"','r="B3"'), 'bad-cell-reference')
        self.hold(change_xml(f, '<row r="3"', '<row r="3" hidden="maybe"'), "unsupported-flag")
        self.hold(change_xml(f, '<row r="3"', '<row r="3" ht="0.000"'), "hidden-target")
        self.hold(change_xml(f, 'width="18"', 'width="0.000"'), "hidden-required-column")
        self.hold(change_xml(f, '<row r="3"', '<row r="3" ht="NaN"'), "unsupported-size")
        self.hold(change_xml(f, '<sheetData>', '<mergeCells count="1"/><sheetData>'), 'merged-cells')
        self.hold(change_xml(f, '<sheetFormatPr ', '<sheetFormatPr zeroHeight="1" '), 'default-hidden')
        self.hold(change_xml(f, '<worksheet ', '<!DOCTYPE worksheet><worksheet '), 'unsupported-xml')

    def test_command_never_overwrites(self):
        def run(path, approval, target):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = main([str(path),'--approval',str(approval),'--write',str(target)])
            return status,json.loads(out.getvalue())
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            here = Path(temp)
            path, target = here/'orders.xlsx', here/'out.csv'
            roster = ROOT/'approval.json'
            path.write_bytes(fixture("manual"))
            self.assertEqual(run(path,roster,target)[0],2)
            self.assertFalse(target.exists())
            path.write_bytes(fixture("notes"))
            before = path.read_bytes()
            self.assertEqual(run(path,roster,target)[0],0)
            self.assertEqual(target.read_bytes(), EXPECTED)
            target.write_bytes(b'keep this')
            self.assertEqual(run(path,roster,target)[0],2)
            self.assertEqual(target.read_bytes(),b'keep this')
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(run(path,roster,here/'copy.xlsx')[0],2)

    def test_exhaustive_small_domain(self):
        # A second oracle sees the generated logical tuples before ZIP serialization.
        # It neither reads the approval file nor uses travel.py's selection functions.
        cases = allowed = 0
        states = list(product((A, B, W, E), (False, True)))
        for n in range(5):
            for workload in product(states, repeat=n):
                rows = [r for r, _ in workload]
                hidden = [i for i, (_, h) in enumerate(workload,2) if h]
                unique = len({r[0] for r in rows}) == n
                target = Counter(r for r in rows if r[1] == "EAST")
                kept = unique and target == Counter([A,B]) and all(not h or r == W for r,h in workload)
                data = xlsx([H, *rows], hidden=hidden, shared=bool(cases%2))
                report, payload = inspect(data, APPROVAL)
                self.assertEqual(payload, EXPECTED if kept else None, repr(workload))
                self.assertEqual(report['original'],'DO_NOT_FORWARD')
                self.assertEqual(report['candidate'],'REVIEW_CSV' if kept else 'HOLD')
                cases += 1
                allowed += int(kept)
        self.assertEqual((cases,allowed),(4681,14))


if __name__ == "__main__":
    unittest.main(verbosity=2)

