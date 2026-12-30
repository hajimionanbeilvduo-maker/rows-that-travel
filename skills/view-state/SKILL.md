---
name: view-state
description: Check what travels with a filtered Excel workbook before releasing a file.
---

# Which rows travel?

Use this rule when someone asks for a filtered dispatch list. The original workbook stays with its owner. Changing a view does not remove its stored rows, extra columns, other sheets or other workbook parts.

Read the named worksheet through its relationship. Count nonblank data rows after the header, then count rows marked hidden in the saved file. A worksheet filter definition records configuration. It cannot tell you on its own which rows carry a hidden flag or why. Treat a saved flag as a storage observation. An application can reapply a filter or calculate a formula on open.

For the supplied examples, filtered and manual each have two unhidden shipments totalling 13 units, and three stored shipments totalling 44 units. In filtered the third row is WEST. In manual it is an extra EAST shipment. Both files retain the third row. In archive, the approved sheet holds two records and a second, hidden sheet holds a WEST record. In notes, another column survives. The visible sum alone cannot select the right action.

Report the worksheet scope, stored and unhidden counts, and any other sheets. A warning about a column or another sheet does not reveal its values. For a requested extract, consult roster-match and narrow-output. Do not forward the workbook even when its named sheet looks clean.
