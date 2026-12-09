# Calc Pilot 03 — Evidence and Verdict

**Date:** 11 November 2026  
**Scope:** Five automated launches of LibreOffice Calc using fresh run directories and profiles, with the fixed retained CSV fixture. This is a feasibility pilot, not a D0/D1/D2 comparison.

## Verdict

**NOT FEASIBLE IN THIS CONFIGURATION.** The scored N=5 batch produced **0/5 independent verification passes** and **0/5 clean resets**. Every run timed out before the CSV-open task; none produced an XLSX. This meets the preregistered “fewer than 3 of 5” and “reset fails in 2 or more runs” branches. The blocking evidence is a defect in this pilot’s run-to-process association and cleanup, not evidence that Calc itself cannot be automated.

The verdict is deliberately bounded to the script version executed, Windows session, installed Calc version observed at batch start, and this fixture. No end-to-end run completed, so CSV dialog handling, XLSX saving, and independent verification were not tested in this batch.

## Environment

- Windows 11 Pro, version 10.0.22631, build 22631.
- Python 3.14.6; LibreOffice **26.8.1.1** was reported at batch start.
- A later post-batch check reported LibreOffice **26.8.2.2**. The cause and time of this version change are unknown; no LibreOffice or OS setting was intentionally changed for this task.
- Display queries reported 1920×1080 physical and 1536×864 logical dimensions, implying approximately 125% scaling. The pilot process’s `GetDpiForSystem` reported 96 DPI/100%, so the scaling evidence is inconsistent and the 125% value is an inference from the two dimensions.
- Fixed fixture: `results/calc-csv-import/20261104T140837Z-7530cdbc/input.csv`; SHA-256 before and after the batch: `EB48455981CAB97C1F42F5581AC20A66C71030672371E6FEF9E9DA1B08BFDE7E`. All five per-run copies had the same hash.

## Method and observed outcome

The scored batch is 20261111T002527Z-66fb6e64 (raw file not included in this repository). Each run made a new directory, copied the fixed CSV, created a distinct LibreOffice profile, and launched `soffice.com`. The script polled visible window state with a 35-second startup timeout. It did not issue any user input during a run because it never confirmed a run-owned window. Every attempted action has a pre-action and completion record plus full-screen screenshots in that run’s `actions.jsonl`.

The first debug batch, 20261111T002417Z-4a1a0891 (raw file not included in this repository), is **not part of the scored N=5**: all five attempts stopped on a harness serialization error (`WindowsPath` was not JSON-serializable) before launching Calc. That error was fixed before the single permitted fresh N=5 rerun below.

| Run | Verification | Manual intervention | Duration | Logged actions* | Failure category | Reset | Evidence |
|---|---|---|---:|---:|---|---|---|
| 1 | No XLSX; not reached | none | 41.815 s | 10 | timeout; process cleanup | Fail | actions.jsonl (raw file not included in this repository) |
| 2 | No XLSX; not reached | none | 42.369 s | 8 | timeout; process cleanup | Fail | actions.jsonl (raw file not included in this repository) |
| 3 | No XLSX; not reached | none | 40.922 s | 8 | timeout; process cleanup | Fail | actions.jsonl (raw file not included in this repository) |
| 4 | No XLSX; not reached | none | 42.111 s | 8 | timeout; process cleanup | Fail | actions.jsonl (raw file not included in this repository) |
| 5 | No XLSX; not reached | none | 42.539 s | 8 | timeout; process cleanup | Fail | actions.jsonl (raw file not included in this repository) |

\* Action totals include the later post-run cleanup/audit entries; the original run attempt logged five actions each. There is no `verification.json` for these runs because no workbook was saved. The independent XML verifier itself was exercised against the retained earlier XLSX and returned a matrix match; that is not a pilot-run pass.

## Failure and cleanup record

The executed script created each profile at `run-NN/isolated-profile` but searched process command lines for a separate `calc-pilot-<uuid>` token that was **not present** in that profile path. Consequently, it could not associate visible Calc windows with their run and timed out before Ctrl+O. This same mismatch also prevented reliable in-run cleanup. In the post-run audit, four pairs of run-owned LibreOffice processes (runs 2–5) were identified by their exact run-specific profile URLs and closed; run 1 had no matching process at audit time. A subsequent process query found no remaining process whose command line referenced this batch. The unrelated pre-existing LibreOffice PIDs were not targeted.

All five profile directories remain. Profile removal attempts failed in LibreOffice’s nested extension-registry temporary directories (WinError 145 and, on later attempts, missing-path errors while traversing those temporary trees). Thus each run failed the reset rule even though the fixture and copied CSV hashes matched. The evidence and error details are retained in summary.json (raw file not included in this repository), post_run_audit.json (raw file not included in this repository), and the appended per-run logs.

Run 1’s first two appended post-run cleanup actions reused action IDs `a001` and `a002`; their timestamped start/completion entries and screenshots remain, but those IDs are not unique within that run’s JSONL.

After observing the token/path mismatch, the delivered calc_pilot_run.py (raw file not included in this repository) was corrected to put the token in the profile path and now includes a targeted graceful-close/force-close cleanup path. **That correction was not rerun**: the one permitted N=5 rerun had already been consumed, and no end-to-end pilot run had succeeded. The delivered script’s corrected behavior is therefore unvalidated.

## Limitations and interpretation

- The successful CSV→XLSX verification predating this pilot remains a **single observation**. Its interaction history was not saved and it was supervised; it did not establish repeatability or timings.
- The prior screenshot-guided mouse probe selected E6 rather than intended C3. This pilot used no mouse clicks or hard-coded coordinates.
- Earlier Calc attempts had path/string, profile-cleanup, welcome-prompt, and CSV-association-dialog failures. This pilot did not reach those import/save stages, so it neither resolves nor reproduces them.
- `manual_intervention` is recorded as `none` because the pilot operator issued no human input. External physical input was not instrumented, so it cannot be excluded absolutely.
- The script version used for the scored batch did not satisfy its own process/window ownership gate. Treat all application-level conclusions beyond “Calc processes launched and screenshots showed startup/Calc windows” as untested.

## Rule application

The preregistered rule is applied without softening: **0/5 verification passes**, **five reset failures**, and no end-to-end success. The result is **NOT FEASIBLE IN THIS CONFIGURATION**. It is not a universal finding about Calc; the measured configuration failed at the automation harness’s startup/window ownership and reset boundary.

## Addendum — 11 November 2026: revised Start Center initial state

The pilot setup described above is superseded for the next trial protocol. The fixed initial state is now the already-running, maximized LibreOffice Start Center with no document open, title exactly `LibreOffice`, launched manually once per batch by the student using [launch_calc_start_center.bat](../../scripts/launch_calc_start_center.bat) and profile `C:\cp\golden-copy`. The pilot itself must not launch or kill LibreOffice. This aligns with the working platform specification’s Start Center initial-state requirement. The student’s manual preparation is the sole permitted human step; the reference image name supplied is `Screenshot_2026-11-04_200156.png`, but that image was not found in the repository search and was not independently inspected.

**Smoke Run 1 was attempted once and did not start.** Before any pre-run check or application action, the low-level keyboard hook failed to initialize with the exact error `SetWindowsHookExW(13) failed: 126`. No pilot input was sent; the manually prepared LibreOffice process was left running. Therefore the title, maximized state, first-run/dialog state, recent-document list, and other pre-run checks have **no Smoke Run 1 observations** and must not be inferred from earlier screen observations. The smoke result is **NOT EVALUATED (SMOKE BLOCKED)**, not a feasibility result.

Post-failure read-only facts: the expected profile directory exists; the process query found the expected `soffice.exe` and child `soffice.bin` using `file:///C:/cp/golden-copy`; the executable’s file metadata reports LibreOffice 26.8.2.2. The runner had captured 120 DPI with a process DPI-aware 1920×1080 display surface; 120 DPI corresponds to an estimated 125% scaling relative to 96 DPI. No window rectangle from this smoke was recorded because the pre-run checks never began.

The hook initialization error is consistent with the harness’s undeclared `GetModuleHandleW` return type; ctypes’ default integer return can truncate a Windows module handle. This cause is a hypothesis, not confirmed by a second hook-install attempt. A declaration fix, a file-metadata version query, a DPI-scaling calculation fix, and a distinct “smoke blocked” status were applied after the attempt. These code changes have **not** been rerun. No batch of five has been started, and no smoke retry was performed.

## Addendum — 11 November 2026: audit correction and attach-only runner

The 11 November batches `20261111T002417Z` and `20261111T002527Z`, and the Start Center smoke `20261111T012445Z`, are **INVALID/INCONCLUSIVE as evidence about Calc task feasibility** because they stopped on harness defects before completing a Calc task. The first batch failed serialization before launching Calc; the second could not match its profile token to the profile URL; the smoke stopped at low-level hook initialization before pre-run checks. Their logs remain retained as evidence of those harness outcomes, not as negative findings about Calc. This addendum does not erase the historical labels in the original result summaries.

**Operator report:** the student manually closed the welcome tour in the `002527Z` runs. Therefore those runs did include operator intervention; any earlier `manual_intervention: none` entries are not reliable evidence that the runs were unattended.

**Operator report:** the student states that the attach-only model—operator opens LibreOffice before the run and the harness attaches to the visible application—matches the earlier design. This is a statement about the intended architecture, not independent evidence that the Calc implementation has passed a smoke test.

The approved next implementation is [calc_attach_pilot.py](../../scripts/calc_attach_pilot.py). It is designed to attach without launching or closing LibreOffice, use keyboard-only `SendInput`, record screenshots/actions, verify the full first-sheet matrix, and make separate application, task-file, and evidence-folder reset records. Its first smoke is **pending student readiness confirmation**; no N=5 batch is authorized or recorded here. The runner explicitly records that manual operator input is not instrumented.

## Addendum — 11 November 2026: attach smoke attempt 1 foreground acquisition

**Attempt 1 was INVALID at the foreground precheck.** The runner identified the maximized LibreOffice window (HWND 920986, PID 33856, version 26.8.2.2), but VS Code was foreground (HWND 590078), so no task input was sent. The missing foreground-acquisition step was a harness gap. This is a harness finding, not a Calc finding. The fixture hash was unchanged. Attempt 2 is to use a bounded, logged foreground-acquisition step before the pre-run screenshot; it remains pending student readiness confirmation.
