# Replay notes

## Inspect one recorded result

After the dependency installation in the [README](../README.md), run the installed CLI directly from the root of this project.

```sh
node node_modules/@knolo/cli/bin/knolo.mjs verify proof/skills.v5
node node_modules/@knolo/cli/bin/knolo.mjs receipt verify proof/receipts/filtered.receipt.json --pack proof/skills.v5
node node_modules/@knolo/cli/bin/knolo.mjs receipt cite proof/receipts/filtered.receipt.json --pack proof/skills.v5
```

### Recorded verify output for filtered

```json
{
  "ok": true,
  "version": "knolo-receipt-bundle-v1",
  "type": "openclaw-knolo-query-v1",
  "receiptId": "qr_e9f2f07aaa80465c896a4c64",
  "byteSha256": "1dd83b0a529341bdbf82f52e3759f71a34f28113439780817cfb5e2ff0eb27d8",
  "stateRoot": "sha256-0675030f15afeeb12a83ce4186838c968044cb0c2312a58a82ca9060b7b0f1dc",
  "principal": "box:reader",
  "redactedCaller": false,
  "integrity": "record-and-replay",
  "decision": "allow"
}
```

### Recorded cite output for filtered

```json
{
  "version": "knolo-verified-answer-v1",
  "bundleSha256": "sha256-c80ca34ade630534f0818722742ea25903b73335f1514e145a7909559b9b6fa0",
  "pack": {
    "byteSha256": "1dd83b0a529341bdbf82f52e3759f71a34f28113439780817cfb5e2ff0eb27d8",
    "stateRoot": "sha256-0675030f15afeeb12a83ce4186838c968044cb0c2312a58a82ca9060b7b0f1dc"
  }
}
```

The verified-answer object identifies a bundle and a pack. The statement about the 31 WEST units requires checking the worksheet. The two operations use separate checks.

## Repeat the benchmark

```sh
python -B tests/test_travel.py
node scripts/check.mjs
node scripts/replay.mjs
node scripts/build.mjs rebuilt
```

The first command is also included in the second. The Python oracle independently enumerates every sequence of zero to four rows drawn from four shipments with a hidden or unhidden flag for each row. That gives 1 + 8 + 64 + 512 + 4096 = 4681 workbooks, 14 of which should yield the exact expected CSV. This finite domain is a regression test, with no estimate of success on arbitrary spreadsheets.

The signed-off examples are fictional. All twelve were opened in an isolated read-only Windows Excel 16.0 instance for an independent comparison of the saved row states. Both filtered and manual showed P-0012 with 8 and P-0041 with 5. Both retained 44 units. The check also covered the hidden notes column, hidden archive, and formula. Run the optional PowerShell check on a Windows desktop with Excel installed using `./tests/excel-check.ps1`. It writes only a new example directory for manual review.

## Receipt binding

1. The V5 image is built solely from the four named skill files. The Box and receiver environments use separate temporary homes. The publisher exports the public skills scope. The receiver mounts a copied image by its SHA-256 and checks the state root.
2. The Python example records the fixture label, file digest, digest of the normalized approval, result fields and extract digest when available. The fixture ZIP uses stored members, sorted paths and a fixed timestamp. All record keys and values are ASCII strings, small integers, booleans, arrays, objects or null.
3. The query ends in the SHA-256 hex digest of the record encoded as compact, recursively key-sorted JSON. Only fictional inputs are used. An additional receipt for the evidence rule covers the digest of the twelve-case collection.
4. The receiver checks the selected object against the complete body of the expected source rule. The official CLI exports, verifies and cites the receipt. The local comparator checks the exact query string, final query term, authorized hit, returned object, pack pin and receipt identity against a freshly calculated case.
5. The negative tests take intact, independently verified bundles and pair them with the wrong record for the same question. All 42 pairings must fail. Fourteen share the same extract bytes as their counterpart. A further test changes only one stored total in a record.

The published pack is fixed. Replaying a query creates new receipts and leaves the checked-in receipts intact. No credentials, GitHub account, hosted database or AI service are needed. The recorder is for the fictional cases only.

## Environment and sources

Checked using Node 24.22.1 on Windows and the released packages `@knolo/cli` 6.2.11, `@knolo/core` 6.2.4, `@knolo/box` 0.1.2 and `@knolo/mcp` 0.2.4. The local scripts call the package binaries without a shell. Receiver processes get only the package tree and a fresh scratch area for reads, plus the scratch area for writes.

The implementation follows Knolo's [pack mounting](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/pack-share-mount.md), [portable bundles](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md) and [verified answers](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/verified-answer.md). The local roster decisions, file examples and same-question substitution checks are specific to this project.
