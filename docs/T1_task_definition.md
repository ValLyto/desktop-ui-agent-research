# Task T1: Update One Order Quantity

## Initial state

LibreOffice is already open at the empty, maximized Start Center, with no document or modal dialog open. The harness attaches to that existing application; it must never launch, restart, or close LibreOffice. The immutable golden workbook is `fixtures/t1/golden/orders_t1.xlsx`, with one sheet named `orders`.

## Actions

1. Create a unique run folder and copy the golden workbook to `working/orders_t1.xlsx`; do not modify the golden file.
2. From the Start Center, send `CTRL+O`, focus the filename field with `ALT+N`, type the working path, and press `ENTER`. Wait for the expected workbook to open; stop if an unexpected dialog appears.
3. Use the keyboard to select `D2` (the `Units` value for `R-1001`), replace `4` with integer `7`, and commit the cell edit.
4. Save with `CTRL+S`. If the Excel-format confirmation appears, log a screenshot before pressing `ENTER` on the default Excel-format choice. Stop if a different or unexpected dialog appears.
5. Independently verify the saved workbook, then close only the document with `CTRL+W`. Confirm LibreOffice remains open at the empty Start Center. Preserve the golden file and run evidence.

## Expected result and independent check

The output has one sheet, `orders`, and this cell matrix:

| Record | Region | Description | Units |
|---|---|---|---:|
| R-1001 | North | Cable | 7 |
| R-1002 | West | Tea | 2 |
| R-1003 | South | Paper | 3 |

The independent checker uses `openpyxl` to read both the golden and working `.xlsx` files. It requires the output sheet name to be exactly `orders`, requires `D2 == 7` with Python type `int`, and compares every other cell to the golden workbook. The golden file must remain unchanged.

## Reset and failure classification

Reset means closing the document with `CTRL+W` and confirming the same LibreOffice instance is back at the empty Start Center; it never means closing the application. Retain the unique run folder and evidence.

- **HARNESS FAILURE (INVALID RUN):** attachment, precheck, input, expected-dialog handling, logging, or independent-check execution fails before a valid task result can be established.
- **TASK FAILURE:** the workflow and independent check complete, but `D2` is not integer `7`, another cell/sheet differs from the golden workbook, or the golden file changed.
- **FALSE SUCCESS:** the pilot reports success when the independent check did not pass or required reset/evidence is missing.
