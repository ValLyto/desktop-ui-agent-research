# T1 Attach-Only Attempt 1

## Run

- **Run folder:** [20261115T222958Z-t1-attach](../../results/calc-pilot/20261115T222958Z-t1-attach/)
- **Command:** `python scripts\calc_attach_pilot.py --mode t1`
- **Shell-observed UTC start:** `2026-11-15T22:29:57.9881180Z`
- **Script-reported UTC start:** `2026-11-15T22:29:58.889500+00:00`
- **Script-reported UTC end:** `2026-11-15T22:30:17.981251+00:00`
- **Shell-observed UTC end:** `2026-11-15T22:30:18.0326744Z`
- **Run ID:** `20261115T222958Z-t1-attach`
- **LibreOffice version:** `26.8.2.2`
- **Status:** `INVALID`
- **Failure classification:** `HARNESS FAILURE`
- **No retry or post-failure code edits were made.**

## Prechecks and target

The precheck record is [precheck.json](../../results/calc-pilot/20261115T222958Z-t1-attach/precheck.json). All recorded gates passed:

| Precheck | Result |
|---|---|
| `one_process_tree` | `true` |
| `visible_target` | `true` |
| `maximized` | `true` |
| `no_modal_or_secondary_window` | `true` |
| `no_document_open` | `true` |

- **Target HWND/PID:** `1903046` / `32444`
- **Target title/class:** `LibreOffice` / `SALFRAME`
- **Foreground acquisition:** `acquired: true` on attempt `1`; foreground HWND `1903046`, PID `32444`. The target was already foreground.
- **Initial precheck:** no secondary/modal windows and no document-title indicators were recorded.
- The Start Center appearance is explicitly recorded as `"recorded from screenshot only; not programmatically verified"`; no appearance claim is made from the screenshot.

These values are recorded in [summary.json](../../results/calc-pilot/20261115T222958Z-t1-attach/summary.json), [precheck.json](../../results/calc-pilot/20261115T222958Z-t1-attach/precheck.json), and [actions.jsonl](../../results/calc-pilot/20261115T222958Z-t1-attach/actions.jsonl).

## UI actions and failure

The action log records these UI inputs in order:

1. `a006` — `CTRL+O`; the `Open` dialog was observed.
2. `a008` — `ALT+N`.
3. `a009` — typed `C:\Users\<user>\Desktop\HP\proto\desktop-ui-agent-research\results\calc-pilot\20261115T222958Z-t1-attach\working\orders_t1.xlsx`.
4. `a010` — `ENTER` to submit the workbook path; the workbook opened.
5. `a012` — `CTRL+HOME`.
6. `a013`–`a015` — `RIGHT` three times.
7. `a016` — `DOWN`.
8. `a017` — the action record identifies cell `D2` and value `7`; the code sent ASCII text `"7"`.
9. `a018` — `ENTER` to commit the cell edit.
10. `a019` — `CTRL+S`.

After save, `a020` observed a secondary window with HWND `1379148`, PID `32444`, title `""`, class `SALSUBFRAME`. UI Automation returned exactly:

```json
{"title": "", "body_text": "", "buttons": []}
```

The harness captured [format-dialog-before-choice.png](../../results/calc-pilot/20261115T222958Z-t1-attach/screenshots/format-dialog-before-choice.png), then stopped with the exact error:

`PilotFailure: UI Automation did not provide the dialog title, body text, and button list.`

No key or button action was sent to this dialog. `CTRL+W` was not sent because the run stopped before independent verification.

## Verification, manual input, and retained evidence

- **Independent workbook check:** not run; no output was recorded. The script stopped before the evaluator stage, and no `evidence/verification.json` exists.
- **Working copy:** [orders_t1.xlsx](../../results/calc-pilot/20261115T222958Z-t1-attach/working/orders_t1.xlsx) exists. Its cell contents were not independently checked in this attempt.
- **Evidence:** [summary.json](../../results/calc-pilot/20261115T222958Z-t1-attach/summary.json), [precheck.json](../../results/calc-pilot/20261115T222958Z-t1-attach/precheck.json), and [actions.jsonl](../../results/calc-pilot/20261115T222958Z-t1-attach/actions.jsonl).
- **Screenshots:** [screenshots/](../../results/calc-pilot/20261115T222958Z-t1-attach/screenshots/) contains `pre-run.png`, the before/after screenshots for actions `a005` through `a019`, and `format-dialog-before-choice.png`.
- **Manual intervention:** the harness records `"manual operator input not instrumented"` and qualifies that it does not prove that operator input did not occur. The operator confirmed they would not touch the mouse or keyboard during the attempt; the harness cannot independently verify that statement.
- **Application state at stop:** the run stopped before choosing a format-dialog button or closing the document. No application reset was performed.

## Final result

**INVALID** — the save-format window was observed, but UI Automation returned an empty title, body, and button list. The harness stopped before any dialog input and before independent verification; no retry was made.
