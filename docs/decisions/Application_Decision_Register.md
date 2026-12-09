# Application Decision Register

**Project:** UWS BSc (Hons) Honours Project  
**Current status:** No experimental application selected  
**Last consolidated:** 7 November 2026

This register records decisions chronologically and links to their evidence. A decision is bounded by the stated project scope and test configuration. It must not be generalised beyond its evidence.

## Decision history

### 5 November 2026 — Calc not selected; candidates identified

- **Decision:** LibreOffice Calc was not selected for the current phase; Calc-specific feasibility work was paused. DB Browser for SQLite was identified as the primary candidate for assessment and DBeaver Community as the secondary candidate. Neither had passed the feasibility gate at that time.
- **Rationale:** the Calc evidence did not establish reliable semantic control access, repeatable interaction, an independent outcome oracle, or a controlled task/reset procedure in the tested environment. One successful CSV-import/save verification did not resolve those gaps.
- **Evidence:** [Application Decision and Selection Gate v0.1](Application_Decision_and_Selection_Gate_v0.1.md), Calc environment reconnaissance (raw file not included in this repository), Calc feasibility assessment (raw file not included in this repository), Calc decision rationale (raw file not included in this repository), and CSV import probe audit (raw file not included in this repository).
- **Status:** Calc decision remains in effect for the current project phase. The candidate ordering was superseded by later DB Browser evidence; it does not select DB Browser.

### Date not recorded — Adopt Variant A as a restricted initial-state design

- **Decision:** begin each measured run with the synthetic database already open; exclude database opening and native file-dialog interaction from measured tasks; provide D0, D1, and D2 the same initial state.
- **Rationale:** avoid confounding the intended execution-control comparison with an unrelated file-dialog accessibility problem.
- **Evidence:** the approved setup is stated in the Probe 02 evidence and the project handover context; Probe 02 evidence (raw file not included in this repository) documents execution from that state.
- **Consequences:** Variant A is a scope restriction, not application approval. The database, active view, fixture identity, and reset must be documented and reproducible.
- **Status:** Working experimental design restriction; application suitability still requires the gate.

### 6 November 2026 — UIA-only native file-dialog interaction failed in the tested setup

- **Decision/result:** UIA-only filename entry and Open confirmation failed for the tested DB Browser native file dialog.
- **Evidence:** Probe 01 evidence (raw file not included in this repository) records bounded FindFirst/Control View stalls, a successful shallow Raw View inspection, filename/Open controls exposed as Panes without the required ValuePattern/InvokePattern, and unchanged fixture hashes.
- **Limitations:** this is specific to the tested DB Browser 3.13.1 configuration, dialog, and UIA methods. It does not establish that all Windows file dialogs or all automation methods are inaccessible. The dialog was not revisited during Probe 02.
- **Status:** Completed finding; dialog interaction is excluded from Variant A measured tasks.

### 6 November 2026 — Probe 02 restricted Variant A feasibility result

- **Initial condition:** the working copy `results/feasibility/db-browser/probe-01/fixture.sqlite` was already open, with Database Structure active and Customers/Orders present.
- **Results:** Browse Data observability/interaction PARTIAL; Execute SQL observability PARTIAL; Execute SQL interaction FAIL; independent verification PARTIAL; return to known state PASS; fixture integrity PASS.
- **Evidence:** Probe 02 evidence (raw file not included in this repository), including UIA control properties, actions and read-back, independent `sqlite3` output, reset result, and before/after verifier hashes.
- **Limitations:** Customers and its filter were observable; Orders could not be selected using tested UIA patterns. The SQL editor exposed ValuePattern and TextPattern but remained empty after multiline and single-line ValuePattern.SetValue attempts. No UI SQL was executed, so independent results could not be compared to a DB Browser result grid.
- **Status:** Completed for this tested configuration and proposed task set. This is feasibility evidence, not an experiment comparing D0/D1/D2.

### 6 November 2026 — DB Browser not selected under restricted Variant A

- **Decision:** DB Browser does not pass the restricted feasibility gate and is rejected as the experimental application for the proposed Variant A task set in the tested configuration.
- **Rationale:** required table switching and SQL editor interaction were not demonstrated through the approved UIA-only methods. A usable filter and successful independent SQLite verification do not compensate for those required task interactions.
- **Evidence:** Probe 02 results and limitations above; [feasibility report](../feasibility/Application_Feasibility_Report.md).
- **Status:** Decision for this project/task configuration, not a universal judgement on DB Browser or desktop automation. The decision date was not separately recorded; 6 November is the evidence date.

### Current status — DBeaver untested; no replacement selected

- **Decision:** DBeaver Community remains unevaluated and is not approved. No application currently passes the gate.
- **Required before selection:** establish a small fixed task set and postconditions; test accessibility/observability, repeatable interaction, independent outcome verification, reset/initial-state equivalence, research suitability, and time feasibility.
- **Status:** Open. Do not begin unbounded application or automation-stack exploration.

## Feasibility gate

A candidate must provide evidence for all mandatory criteria; launch-only success is insufficient.

1. UI accessibility and observability of task-relevant controls/state.
2. Repeatable interaction with relevant controls and observable action outcomes.
3. Independent observation of application state.
4. Independent task-outcome verification.
5. A repeatable known initial state and reset procedure.
6. Sufficient task complexity for a meaningful execution-control comparison.
7. Feasibility within Honours Project time constraints.

See the full historical criteria and rationale in the [5 November decision record](Application_Decision_and_Selection_Gate_v0.1.md) and consolidated findings in the [application feasibility report](../feasibility/Application_Feasibility_Report.md).

### 11 November 2026 — Calc Pilot 03: not feasible in this configuration

- **Decision:** Apply the preregistered rule without exception. The scored N=5 batch had 0/5 independent verification passes and 0/5 clean resets; Calc is **NOT FEASIBLE IN THIS CONFIGURATION** for the executed pilot setup.
- **Rationale and scope:** all five runs timed out before the CSV-open task. The pilot’s profile-token/process-window association was incorrect, and run-profile cleanup failed. This is a blocking automation-harness result, not evidence that Calc is universally inaccessible or impossible to automate.
- **Evidence:** [Calc Pilot 03 evidence](../feasibility/Calc_Pilot_03_Evidence.md), including per-run logs, screenshots, fixture hashes, and post-run process audit under `results/calc-pilot/20261111T002527Z-66fb6e64/`.
- **Specification clarification:** the “UIA-only” restriction was an internal engineering checklist choice, not a requirement of the approved Project Specification. Keyboard input and screenshots are permitted; a shared observation/action layer across D0, D1, and D2 is required only “where practical.”
- **Limitations:** no pilot run reached CSV import, XLSX save, or independent XLSX verification. A correction to the script’s profile path was made after the sole permitted rerun and was not retested. The earlier single successful CSV→XLSX run remains non-repeatability evidence only.
- **Status:** no application is selected; this entry does not alter the approved Project Specification or the earlier candidate decisions.

### 11 November 2026 — Calc Pilot 03 Start Center protocol: smoke blocked

- **Protocol clarification:** the revised pilot uses a student-prepared, already-running LibreOffice Start Center with the `C:\cp\golden-copy` profile as its fixed initial state. The pilot script does not launch LibreOffice. This is the intended initial state for subsequent strategies and is prepared manually once per batch.
- **Result:** Smoke Run 1 did not reach pre-run checks. The low-level keyboard hook failed to initialize with `SetWindowsHookExW(13) failed: 126`; no pilot input was sent. The revised protocol therefore has no scored result, and this entry does not replace or soften the earlier result for its distinct configuration.
- **Evidence and status:** see the revised-protocol addendum in [Calc Pilot 03 evidence](../feasibility/Calc_Pilot_03_Evidence.md) and smoke diagnostic (raw file not included in this repository). A likely harness cause was patched but remains unverified. No smoke retry or N=5 batch has been performed.
- **Specification clarification:** the UIA-only restriction remains an internal engineering choice, not a Project Specification requirement; keyboard input and screenshots are permitted.

### 11 November 2026 — Calc Pilot 03 evidence correction and attach-only plan

- **Evidence correction:** batches `20261111T002417Z`, `20261111T002527Z`, and smoke `20261111T012445Z` are INVALID/INCONCLUSIVE as evidence of Calc task feasibility because harness defects prevented task completion or even pre-run checks. They must not be cited as negative findings about Calc. Their retained result files remain unchanged.
- **Operator report:** the student manually closed the welcome tour during the `002527Z` runs; those runs were not free of operator intervention. The student also states that an operator-prepared, attach-only model matches the earlier design. These statements are recorded as operator reports, not independently instrumented observations.
- **Implementation decision:** create a new attach-only runner, [calc_attach_pilot.py](../../scripts/calc_attach_pilot.py), without modifying earlier Calc scripts or retained result files. Smoke execution is pending the student's explicit confirmation that the Start Center is ready. No N=5 batch is authorized by this entry.
- **Status:** no new feasibility verdict. The earlier configuration-specific verdict remains historical, but the listed invalid/inconclusive batches do not support a negative conclusion about Calc task feasibility.
