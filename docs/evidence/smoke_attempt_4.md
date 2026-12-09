# Attach-only Smoke Attempt 4

## Run

- **Run folder:** 20261115T161712Z-attach-smoke (raw file not included in this repository)
- **Command:** `python scripts\calc_attach_pilot.py`
- **Shell-observed UTC start:** `2026-11-15T16:17:12.1423250Z`
- **Shell-observed UTC end:** **not recorded**; the command output did not include its post-run end marker. The last action-log timestamp is `2026-11-15T16:17:53.990929+00:00`.
- **Script-reported mode:** `single smoke`
- **Script-reported LibreOffice version:** `26.8.2.2`
- **Key-lookup fix commit used:** `afcd388`
- **Script-reported status:** `SMOKE FAILED`
- **No retry or post-failure code changes were made.**

## Prechecks

The precheck record is precheck.json (raw file not included in this repository). Every recorded gate passed:

| Precheck | Result |
|---|---|
| `one_process_tree` | `true` |
| `visible_target` | `true` |
| `maximized` | `true` |
| `no_modal_or_secondary_window` | `true` |
| `no_document_open` | `true` |

`start_center_appearance` is explicitly recorded as `"recorded from screenshot only; not programmatically verified"`; no Start Center claim is made from the screenshot alone.

## Target and foreground acquisition

- **HWND:** `657866`
- **PID:** `22952`
- **Window title/class:** `LibreOffice` / `SALFRAME`
- **Foreground acquisition:** `acquired: true` on attempt `1`; foreground HWND `657866`, PID `22952`.
- `set_foreground_called`, `attach_thread_input_attempted`, and `attached_set_foreground_result` were all `false`; the target was already foreground.

These values are recorded in summary.json (raw file not included in this repository) and actions.jsonl (raw file not included in this repository).

## UI actions and failure

The action log records these UI inputs in order:

1. `a006` — `CTRL+O` was sent successfully; the `Open` dialog was observed.
2. `a008` — `ALT+N` was sent successfully.
3. `a009` — the script typed `C:\Users\<user>\Desktop\HP\proto\desktop-ui-agent-research\results\calc-pilot\20261115T161712Z-attach-smoke\working\input.csv`; the action completed without a logged error.
4. `a010` — `ENTER` was sent successfully to submit the CSV open; the Text Import dialog was observed.
5. `a012` — `ENTER` was sent successfully to accept Text Import.
6. `a014` — `CTRL+SHIFT+S` was sent to open Save As.
7. `a016` — `ALT+T` was sent to focus the file-type field.
8. `a017` — the script typed `Excel 2010–365 Spreadsheet`.
9. `a018` — `ENTER` was sent; the next recorded window title was `Confirm Save As`.
10. `a019` — `ALT+N` was sent; the next recorded window title was `Save As`.
11. `a020` — the script typed `C:\Users\<user>\Desktop\HP\proto\desktop-ui-agent-research\results\calc-pilot\20261115T161712Z-attach-smoke\working\result.xlsx`.
12. `a021` — `ENTER` was sent to submit Save As.

No mouse action is recorded. Action `a022` waited for a title containing `Confirm File Format` or `Non-standard file format`; it ended with the exact error `PilotFailure: Timed out waiting for XLSX format confirmation.` Its recorded window title afterward was `input.ods — LibreOffice Calc`. No later UI action was sent; in particular, the format-confirmation action, independent verification, application reset, and task reset were not reached.

## Verification, manual input, and retained evidence

- **Independent XLSX check:** not run; output **not recorded**. No `evidence/verification.json` exists in the run folder, and the script stopped before the evaluator stage.
- **Output files:** `working/input.csv` and `working/input.ods` are present. `working/result.xlsx` and `evidence/result.xlsx` are absent. No XLSX result was retained.
- **Fixture integrity:** the summary records SHA-256 `eb48455981cab97c1f42f5581ac20a66c71030672371e6fef9e9da1b08bfde7e` before and after, with `fixture_unchanged: true`.
- **Manual intervention:** the harness records `manual operator input not instrumented` and qualifies that this does not prove that operator input did not occur. The operator had stated they would not touch the mouse or keyboard during the attempt; the harness cannot independently verify that statement.
- **Run evidence:** summary.json (raw file not included in this repository), precheck.json (raw file not included in this repository), and actions.jsonl (raw file not included in this repository).
- **Screenshots:** pre-run.png (raw file not included in this repository), a005-before.png (raw file not included in this repository), a005-after.png (raw file not included in this repository), a006-before.png (raw file not included in this repository), a006-after.png (raw file not included in this repository), a007-before.png (raw file not included in this repository), a007-after.png (raw file not included in this repository), a008-before.png (raw file not included in this repository), a008-after.png (raw file not included in this repository), a009-before.png (raw file not included in this repository), a009-after.png (raw file not included in this repository), a010-before.png (raw file not included in this repository), a010-after.png (raw file not included in this repository), a011-before.png (raw file not included in this repository), a011-after.png (raw file not included in this repository), a012-before.png (raw file not included in this repository), a012-after.png (raw file not included in this repository), a013-before.png (raw file not included in this repository), a013-after.png (raw file not included in this repository), a014-before.png (raw file not included in this repository), a014-after.png (raw file not included in this repository), a015-before.png (raw file not included in this repository), a015-after.png (raw file not included in this repository), a016-before.png (raw file not included in this repository), a016-after.png (raw file not included in this repository), a017-before.png (raw file not included in this repository), a017-after.png (raw file not included in this repository), a018-before.png (raw file not included in this repository), a018-after.png (raw file not included in this repository), a019-before.png (raw file not included in this repository), a019-after.png (raw file not included in this repository), a020-before.png (raw file not included in this repository), a020-after.png (raw file not included in this repository), a021-before.png (raw file not included in this repository), a021-after.png (raw file not included in this repository), and a022-before.png (raw file not included in this repository).
- `a022-after.png`: **not recorded**; the action log names it as the screenshot path, but the file is absent from the run-folder inventory.
- `working\input.csv` and `working\input.ods` remain because failure occurred before task reset. No existing results or evidence files were modified.

## Final result

**FAIL** — timed out waiting for XLSX format confirmation; no `result.xlsx` or independent XLSX verification output was produced.
