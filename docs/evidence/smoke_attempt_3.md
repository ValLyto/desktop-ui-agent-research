# Attach-only Smoke Attempt 3

## Run

- **Run folder:** 20261115T160354Z-attach-smoke (raw file not included in this repository)
- **Command:** `python scripts\calc_attach_pilot.py`
- **Shell-observed UTC start:** `2026-11-15T16:03:54.2266457Z`
- **Shell-observed UTC end:** `2026-11-15T16:04:00.7558381Z`
- **Script-reported mode:** `single smoke`
- **Script-reported LibreOffice version:** `26.8.2.2`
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

`start_center_appearance` is explicitly recorded as `"recorded from screenshot only; not programmatically verified"`; no Start Center claim is made based on the screenshot alone.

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
3. `a009` — the script typed `C:\Users\<user>\Desktop\HP\proto\desktop-ui-agent-research\results\calc-pilot\20261115T160354Z-attach-smoke\working\input.csv`; the action completed without a logged error.
4. `a010` — `ENTER` to submit the CSV open was attempted, but the action failed before calling `SendInput`. Exact error: `TypeError: ord() expected a character, but string of length 5 found`.

The source-level cause is visible in [calc_attach_pilot.py](../../scripts/calc_attach_pilot.py#L407): `chord()` evaluates `KEYS.get(names[-1], ord(names[-1]))`. Python evaluates the default argument eagerly, so `ord("ENTER")` raises even though `ENTER` is a key in `KEYS`. The action log records `a010` started and completed with the error; no subsequent UI action was sent. In particular, text-import acceptance, Save As, format confirmation, and document close were not reached. No mouse action is recorded.

## Verification, manual input, and retained evidence

- **Independent XLSX check:** not reached; no workbook was saved and no run-local verification output was produced. `verification_passed` is `false`, but this is not a failed matrix comparison—the evaluator did not run.
- **Fixture integrity:** the summary records SHA-256 `eb48455981cab97c1f42f5581ac20a66c71030672371e6fef9e9da1b08bfde7e` before and after, with `fixture_unchanged: true`.
- **Manual intervention:** the harness records `manual operator input not instrumented` and qualifies that this does not prove that operator input did not occur. The operator had stated they would not touch the mouse or keyboard during the attempt; the harness cannot independently verify that statement.
- **Run evidence:** summary.json (raw file not included in this repository), precheck.json (raw file not included in this repository), and actions.jsonl (raw file not included in this repository).
- **Screenshots:** pre-run.png (raw file not included in this repository), a005-before.png (raw file not included in this repository), a005-after.png (raw file not included in this repository), a006-before.png (raw file not included in this repository), a006-after.png (raw file not included in this repository), a007-before.png (raw file not included in this repository), a007-after.png (raw file not included in this repository), a008-before.png (raw file not included in this repository), a008-after.png (raw file not included in this repository), a009-before.png (raw file not included in this repository), a009-after.png (raw file not included in this repository), and a010-before.png (raw file not included in this repository).
- `working\input.csv` remains in the run folder. No existing results or evidence files were modified.

## Final result

**FAIL** — CSV submission stopped with `TypeError: ord() expected a character, but string of length 5 found`; the independent XLSX verification was not reached.
