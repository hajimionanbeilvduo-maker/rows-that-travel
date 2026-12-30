# Rows That Travel

A depot asks for two shipments. Two Excel workbooks both show **13 units** and both store **44**. Should an agent prepare the same extract from each?

| Workbook | Third row in storage | Decision |
|---|---|---|
| Filtered by region | 31 units for WEST | Prepare a new two-line EAST CSV for review |
| Row hidden manually | 31 more units for EAST | Stop. The additional shipment lacks approval |

In both cases keep the original workbook local. Checking a view, a total or a valid search receipt in isolation misses the difference.

**Try it in a minute.** Open [demo.html](demo.html) locally. Switch between **Region filter** and **Manually hidden**. Toggle **Unhidden** and **Stored rows**, then try **a mismatch** under the receipt. The self-contained page uses fictional data and previously checked results. English and Chinese are built in.

![The WEST row in the saved file and the two approved EAST shipments](preview.png)

## Reproduce the two decisions

Python 3.10+ with the standard library is enough for this part. Use `python3` where appropriate.

```sh
python -B samples.py examples
python -B travel.py examples/filtered.xlsx --approval approval.json --write review.csv
python -B travel.py examples/manual.xlsx --approval approval.json
```

The final command deliberately exits 2 with `roster-mismatch`. The first extract contains `P-0012,EAST,8` and `P-0041,EAST,5`, in approval order. See the [reader contract](docs/reader.md) before trying a different input. Both the sample directory and the CSV must be new. Omitting `--write` keeps the result in memory. Nothing sends a file.

## Check the Knolo evidence

This standalone Lane 3 example for [Knolo #294](https://github.com/HiveForensics-AI/knolo-core/issues/294) includes four original rules, a [V5 image](proof/skills.v5), [policy](proof/policy.json), [13 portable receipts](proof/receipts/) and every [verify and cite result](proof/results.json).

| Pin | Value |
|---|---|
| SHA-256 | `1dd83b0a529341bdbf82f52e3759f71a34f28113439780817cfb5e2ff0eb27d8` |
| State root | `sha256-0675030f15afeeb12a83ce4186838c968044cb0c2312a58a82ca9060b7b0f1dc` |

Use Node.js 22.18+ and npm. Only dependency installation needs the registry. Set `PYTHON` to a Python executable if it is not named `python` on Windows or `python3` on other systems. Run from the project root.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run replay
```

- `npm test` compares 4,681 generated workbooks with a separate tuple-level oracle, verifies and cites all saved receipts using the official CLI, then checks the case bindings. Each of 42 same-question substitutions must be rejected, even the 14 whose extracted CSV bytes match. A changed unit count must fail too.
- `npm run replay` mounts a fresh local copy, calls `knolo_status`, `knolo_verify`, `knolo_search` and `knolo_get` over MCP stdio, exports new receipts, verifies and cites each one, and compares rule hits and case records with the originals. Receipt IDs, timestamps and bundle digests can change.
- `npm run pack:build` builds the public skills in a separate `rebuilt/` folder. It refuses to overwrite an existing folder. The original image stays pinned. See [replay details and actual CLI output](docs/verification.md).

## Why both checks matter

Each example's query ends with a digest of its exact workbook bytes, normalized roster and computed record. The official receipt covers the search. The local comparison binds that search to the case just recalculated. A valid receipt from another workbook can pass the official check and still be wrong for this file. Replaying the same erroneous program could reproduce an error, so an independent oracle checks the decision too.

Use [view-state](skills/view-state/SKILL.md) to reason about visibility, [roster-match](skills/roster-match/SKILL.md) to check the business rows, [narrow-output](skills/narrow-output/SKILL.md) to build a review copy and [receipt-scope](skills/receipt-scope/SKILL.md) to separate retrieval from approval. The reference integration in [scripts/bind.mjs](scripts/bind.mjs) works with intact, officially verified receipts.

The sample roster represents independent approval in a fictional workflow. This demo never authenticates a manager, grants release authority or certifies an entire workbook as safe to distribute. Keep real workbooks, policies, fingerprints and audit logs private.

## Attribution

Original example and synthetic data under [Apache-2.0](LICENSE). OpenAI Codex wrote and tested this submission under human direction. No customer workbook, personal record, private conversation, credential or hosted model call is needed to reproduce it. Knolo is a separate project. Its packages are installed from the pinned npm lockfile.
