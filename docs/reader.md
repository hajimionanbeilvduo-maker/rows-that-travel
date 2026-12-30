# Reader contract

The specific question is whether the named dispatch sheet can supply a **new review copy** for one depot. A person independently approves the roster and reviews the destination before anything is shared. The original workbook always stays local.

## Required data

- Use an ordinary, trusted, unencrypted `.xlsx` file with Transitional SpreadsheetML, UTF-8 XML and a visible worksheet. The program reads stored values. It never starts Excel, calculates a formula or fetches an external resource.
- The first row must contain the exact headers `Shipment`, `Depot` and `Units`. Header order is free. Additional labelled fields are never copied. All required columns must be visible. Rows with zero height are treated as hidden. Merged ranges on the named sheet stop the run.
- An ID contains 1–8 uppercase ASCII letters, a hyphen and 1–12 digits. For example, `P-0012` is text. Every ID must be unique on that sheet, even across depots. Depot labels are 2–16 uppercase ASCII letters. Units are numeric literals from 1 through 999999, without decimal points or exponents. Numbers displayed using date or other custom formats are still their stored numbers. Confirm the units and schema at intake.
- Use direct text or shared strings. Unsupported types, rich text, special OOXML escapes or formulas in required values cause a hold. The program never infers missing IDs, trims text or substitutes cached formula results. A nonempty row missing a field stops the run.
- The separate [approval file](../approval.json) specifies schema version 1, the worksheet, one depot and an ordered, nonempty list of unique ID and quantity pairs. The roster must come from an independent source. Do not generate it from the workbook being checked.

## Rules and outputs

Compare every stored record for the depot with the approval. A missing, unexpected or changed item puts the extract on hold. A hidden target row also triggers review, even if approved. A row for another depot never enters the review CSV. Other sheets, comments, styles and metadata stay in the source workbook.

The output contains exactly three ASCII columns in approval order, CRLF line endings and a final CRLF. The strict data alphabet prevents a spreadsheet from treating a text field as a formula. The structured result lists counts and reason codes, omitting original cell values. Exit 0 means a review candidate is available. Exit 2 means stop. A path supplied with `--write` must end in `.csv` and must not already exist. Inspect any file operation failure before continuing.

## Limits

The reader handles up to 10,000 nonblank data rows, 256 columns and 100,000 serialized cells. Inputs are capped at 8 MiB, with at most 256 ZIP members and 20 MiB of total declared expanded data. The policy input is capped at 1 MiB.

Only the named worksheet is examined for business records. The reader counts other and hidden sheets, worksheet filter presence and linked table references. It does not evaluate filter expressions, inspect every drawing, infer which action hid a row, reproduce all formatting or enumerate every kind of data an Excel file may contain. A calculated view may differ from the saved flags. This program is designed for known internal data, with no guarantee for adversarial packages. It is unsuitable as a general file-sanitizing service.

Microsoft documents [filtering a range](https://support.microsoft.com/en-us/excel/get-started/filter-data-in-a-range-or-table-in-excel), [the row hidden flag](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.row.hidden), [the workbook's parts](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/structure-of-a-spreadsheetml-document) and [reviewing hidden workbook content](https://support.microsoft.com/en-us/office/collab-files/remove-hidden-data-and-personal-information-by-inspecting-documents-presentations-or-workbooks). The sample approval rules belong to this example.
