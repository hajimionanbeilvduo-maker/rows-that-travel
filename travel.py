"""Check a dispatch workbook against an independent release roster. Offline and read-only by default."""
from __future__ import annotations
import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys

from sheet_state import Hold, MAX_SOURCE, need, read_grid

HEADERS = ("Shipment", "Depot", "Units")
CODE = re.compile(r"[A-Z]{1,8}-[0-9]{1,12}")
DEPOT = re.compile(r"[A-Z]{2,16}")


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        need(k not in out, "duplicate-policy-field")
        out[k] = v
    return out


def policy(raw):
    try:
        p = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except (ValueError, UnicodeError, RecursionError) as e:
        raise Hold("invalid-policy") from e
    need(type(p) is dict and set(p) == {"version", "depot", "sheet", "items"} and
         type(p["version"]) is int and p["version"] == 1, "invalid-policy")
    need(type(p["sheet"]) is str and 1 <= len(p["sheet"]) <= 31, "invalid-sheet")
    need(type(p["depot"]) is str and DEPOT.fullmatch(p["depot"]), "invalid-depot")
    items = p["items"]
    need(type(items) is list and 0 < len(items) <= 10000, "invalid-roster")
    known = set()
    for item in items:
        need(type(item) is list and len(item) == 2, "invalid-item")
        ref, qty = item
        need(type(ref) is str and CODE.fullmatch(ref) and
             type(qty) is int and 0 < qty <= 999999, "invalid-item")
        need(ref not in known, "duplicate-roster-id")
        known.add(ref)
    return p


def positions(g):
    need(g.rows and g.rows[0][0] == 1, "missing-header")
    _, hidden, labels = g.rows[0]
    need(not hidden, "hidden-header")
    columns = {}
    for col, (typ, s) in labels.items():
        need(typ == "text" and s and s == s.strip(), "unsupported-header")
        need(s.casefold() not in columns, "ambiguous-header")
        columns[s.casefold()] = (col, s)
    result = []
    for h in HEADERS:
        hit = columns.get(h.casefold())
        need(hit and hit[1] == h, "missing-header")
        need(hit[0] not in g.hidden_columns, "hidden-required-column")
        result.append(hit[0])
    return result


def read_record(row, columns):
    triplet = [row.get(key, ("blank", "")) for key in columns]
    need(not any(t == "formula" for t, _ in triplet), "formula")
    (tid, code), (td, depot), (tu, qty) = triplet
    need(tid == "text" and CODE.fullmatch(code), "unsupported-id")
    need(td == "text" and DEPOT.fullmatch(depot), "unsupported-depot")
    need(tu == "number" and re.fullmatch("[1-9][0-9]{0,5}", qty), "unsupported-quantity")
    return code, depot, int(qty)


def csv_bytes(depot, rows):
    sink = StringIO(newline="")
    writer = csv.writer(sink, lineterminator="\r\n")
    writer.writerow(HEADERS)
    for code, qty in rows:
        writer.writerow((code, depot, qty))
    return sink.getvalue().encode('ascii')


def inspect(data, raw_policy):
    """Return aggregate evidence and, only on a full match, a new, narrow CSV in memory."""
    summary = {"original": "DO_NOT_FORWARD", "candidate": "HOLD"}
    try:
        p = policy(raw_policy)
        g = read_grid(data, p["sheet"])
        cols = positions(g)
        rows = g.rows[1:]
        summary.update(
            stored=len(rows), hidden=sum(int(h) for _, h, _ in rows),
            unhidden=sum(int(not h) for _, h, _ in rows),
            sheet_filter=g.sheet_filter, linked_tables=g.table_count,
            other_sheets=g.other_sheets, hidden_sheets=g.hidden_sheets,
            extra_columns=len(g.rows[0][2]) - len(cols),
            hidden_columns_with_headers=len(g.hidden_columns.intersection(g.rows[0][2])),
        )
        need(rows, "no-records")
        seen, selected, hidden_selected = set(), {}, 0
        stored_units = unhidden_units = 0
        for n, hidden, row in rows:
            summary["review_row"] = n
            need(row.keys() <= g.rows[0][2].keys(), "unlabelled-data")
            code, depot, qty = read_record(row, cols)
            need(code not in seen, "duplicate-shipment")
            seen.add(code)
            stored_units += qty
            if not hidden:
                unhidden_units += qty
            if depot == p["depot"]:
                selected[code] = qty
                hidden_selected += int(hidden)
        del summary["review_row"]
        requested = dict(p["items"])
        summary.update(stored_units=stored_units, unhidden_units=unhidden_units,
                       target_rows=len(selected), hidden_target=hidden_selected,
                       unexpected=len(selected.keys() - requested.keys()),
                       missing=len(requested.keys() - selected.keys()),
                       changed=sum(selected[k] != requested[k] for k in selected.keys() & requested.keys()))
        need(selected.keys() == requested.keys(), "roster-mismatch")
        need(selected == requested, "quantity-mismatch")
        need(not hidden_selected, "hidden-target")
        # Emit only projected, type-checked values, in the approved order.
        payload = csv_bytes(p["depot"], [(k, selected[k]) for k in requested])
        summary.update(candidate="REVIEW_CSV", reason="exact-match",
                       csv_sha256=sha256(payload).hexdigest(), output_rows=len(selected),
                       output_units=sum(selected.values()))
        return summary, payload
    except Hold as exc:
        summary["reason"] = str(exc)
        return summary, None


def read_limited(path, limit):
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    need(len(raw) <= limit, "input-size-limit")
    return raw


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--approval", type=Path, required=True, help="independent roster JSON")
    parser.add_argument("--write", type=Path, help="new CSV path for a candidate; existing files refused")
    args = parser.parse_args(argv)
    try:
        need(args.workbook.suffix.lower() == ".xlsx", "xlsx-only")
        need(args.write is None or args.write.suffix.lower() == ".csv", "csv-only")
        result, payload = inspect(read_limited(args.workbook, MAX_SOURCE),
                                  read_limited(args.approval, 1024 * 1024))
        if payload is not None and args.write is not None:
            with args.write.open("xb") as output:
                output.write(payload)
            result["written"] = True
    except (OSError, Hold) as exc:
        result = {"original": "DO_NOT_FORWARD", "candidate": "HOLD",
                  "reason": str(exc) if isinstance(exc, Hold) else "file-io-failed"}
        payload = None
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if payload is not None else 2


if __name__ == "__main__":
    sys.exit(main())

