"""Construct public demonstration records from fictional cases only."""
import hashlib
import json
from pathlib import Path

from samples import CASES, fixture
from travel import inspect, policy

ROOT = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def cases():
    raw = (ROOT / "approval.json").read_bytes()
    plan = policy(raw)
    if plan != {"version": 1, "sheet": "Dispatch", "depot": "EAST",
                "items": [["P-0012", 8], ["P-0041", 5]]}:
        raise ValueError("The demo needs its fictional fixture roster.")
    out = {}
    for name in CASES:
        data = fixture(name)
        report, payload = inspect(data, raw)
        record = {"case": name, "workbook_sha256": sha(data),
                  "roster_sha256": sha(canonical(plan)), "result": report,
                  "extract_sha256": sha(payload) if payload is not None else None}
        out[name] = {"record": record, "key": sha(canonical(record))}
    return out


if __name__ == "__main__":
    print(canonical(cases()).decode("ascii"))

