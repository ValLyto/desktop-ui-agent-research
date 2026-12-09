# T1 Attach-Only Attempt 2

## Run

- **Run folder:** [20261115T224131Z-t1-attach](../../results/calc-pilot/20261115T224131Z-t1-attach/)
- **Command:** `python scripts\calc_attach_pilot.py --mode t1`
- **Shell-observed UTC start:** `2026-11-15T22:41:31.3580175Z`
- **Script-reported UTC start:** `2026-11-15T22:41:31.819219+00:00`
- **Script-reported UTC end:** `2026-11-15T22:41:58.675897+00:00`
- **Shell-observed UTC end:** `2026-11-15T22:41:58.7517289Z`
- **LibreOffice version:** `26.8.2.2`
- **Status:** `PASS`

## Prechecks and target

The [precheck.json](../../results/calc-pilot/20261115T224131Z-t1-attach/precheck.json) recorded every gate as passed:

| Precheck | Result |
|---|---|
| `one_process_tree` | `true` |
| `visible_target` | `true` |
| `maximized` | `true` |
| `no_modal_or_secondary_window` | `true` |
| `no_document_open` | `true` |

Target HWND/PID were `2034130` / `44428`. Foreground acquisition succeeded on attempt `1`; the target was already foreground.

## Save-format dialog and independent check

The save-format dialog did **not** appear during the 3-second observation window. The summary records `"appeared": false` and `"input_sent": false`; no dialog key was sent.

The independent `openpyxl` check in [verification.json](../../results/calc-pilot/20261115T224131Z-t1-attach/evidence/verification.json) returned:

- `passed`: `true`
- `sheet_names`: `["orders"]`
- `d2`: `7`
- `d2_type`: `"int"`
- `other_cells_match_golden`: `true`

Thus D2 is integer `7`, and all other cells match the golden workbook. The same-instance application reset also passed.

Attempt 1 had a manual button click by the operator; timing not recorded; attempt 1 stays INVALID.

## Evidence and result

- [summary.json](../../results/calc-pilot/20261115T224131Z-t1-attach/summary.json)
- [actions.jsonl](../../results/calc-pilot/20261115T224131Z-t1-attach/actions.jsonl)
- [precheck.json](../../results/calc-pilot/20261115T224131Z-t1-attach/precheck.json)
- [verification.json](../../results/calc-pilot/20261115T224131Z-t1-attach/evidence/verification.json)
- Manual input is recorded as `"manual operator input not instrumented"`; the operator stated they would not touch the mouse or keyboard during this attempt.

**PASS** — the independent check confirmed integer `D2 == 7` and all other cells matched the golden workbook.
