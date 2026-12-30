---
name: roster-match
description: Check a dispatch roster against stored records, including hidden rows, before preparing a depot extract.
---

# Match the independent dispatch roster

Require an independent approval with one visible sheet name, an uppercase depot and a nonempty ordered list of unique text shipment IDs and integer units. Never create the approval by copying the workbook under test.

Read all stored data rows of that sheet. Keep each ID verbatim. Shipment, Depot and Units must be present, unambiguous, visible columns. Reject missing values, repeated IDs, merged cells, formulas in required fields, and unsupported types. A cached value of 5 beside a formula is still a formula. Header spelling is exact. Extra columns stay out of the extract.

Take every row for the requested depot. Compare the full set of shipment IDs and the units per ID with the approval. Any missing ID, extra ID, changed quantity or hidden row for that depot requires HOLD. An excluded depot can be present in the source. Never drop a hidden row to make the approval fit.

The fictional roster approves P-0012 with 8 and P-0041 with 5 for EAST. The manual example adds P-0137 with 31, so stop. The replaced example changes the second identifier. The split-quantity example keeps a total of 13 by changing 8 and 5 to 7 and 6. Stop in both cases. Reconcile the source and the approval independently before retrying.
