"""Render a fully local reader for the public, fictional proof bundle."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from evidence import cases, sha
from samples import fixture
from sheet_state import read_grid

def read(p):
    return json.loads((root / p).read_bytes())


def rendered(lang="en"):
    results = read("proof/results.json")
    payload = {}
    for name, case in cases().items():
        report = results[name]
        assert report["record"] == case["record"]
        src = "proof/receipts/" + name + ".receipt.json"
        receipt = read(src)["receipt"]
        cite = report["cite"]["bundleSha256"]
        assert cite == "sha256-" + sha((root / src).read_bytes())
        assert report["verified"]["ok"] and receipt["query"].endswith(case["key"])
        sheet = read_grid(fixture(name), "Dispatch")
        rows = []
        for n, hidden, row in sheet.rows[1:]:
            vals = [row[i][1] if row[i][0] != "formula" else "5*" for i in sorted(row)]
            rows.append([n, hidden, *vals])
        payload[name] = dict(rows=rows, topic=report["topic"], key=case["key"],
                             receipt=receipt["receiptId"], query=receipt["query"],
                             cite=cite.removeprefix("sha256-"), record=case["record"])
    data = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    template = (root / 'scripts' / 'demo-template.html').read_text(encoding="utf-8")
    return template.replace('@@LANG',lang).replace('@@DATA',data).replace(
        '@@PIN',read("proof/pin.json")["sha256"])


if __name__ == "__main__":
    (root / "demo.html").write_text(rendered(), encoding="utf8", newline="\n")

