---
name: narrow-output
description: Decide what a new three-column dispatch CSV may contain after the independent roster check.
---

# Build a review copy

Keep the original workbook local. A passing dispatch check permits a new CSV for review only. It never sends the workbook or the extract. On HOLD write nothing.

Use exactly Shipment, Depot and Units, in that order. Emit matching stored records in approval order. Allow only an uppercase ASCII prefix of one to eight letters, a hyphen and one to twelve digits for each ID. Depot codes contain two to sixteen uppercase ASCII letters. Units are positive integer literals up to 999999. Preserve the zeros within P-0012. Reject any other form instead of coercing it. Write comma-separated ASCII with CRLF line endings and a final line ending.

For the supplied approval an acceptable result contains a header and two data lines. They are P-0012,EAST,8 followed by P-0041,EAST,5. Any WEST rows, notes, formulas, extra columns or other sheets stay out of the new file. Compare the bytes and row count with an independent expected result.

The filtered, cropped, archive and notes examples may yield identical new CSV files despite different source workbooks. A reviewer still checks the intended recipient and authority to share. The original workbook is never cleared by this check.
