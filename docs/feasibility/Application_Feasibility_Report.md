# Application Feasibility Report

**Project:** UWS BSc (Hons) Honours Project  
**Status:** No application selected; DB Browser fails the restricted Variant A gate; DBeaver untested  
**Evidence consolidated:** through 7 November 2026

This report consolidates documented candidate evidence. It does not introduce new application diagnostics or select an application.

## Selection criteria

A candidate must support:

1. UI accessibility and observability of task-relevant controls and state.
2. Repeatable interaction and observable action feedback.
3. Independent observation of application state.
4. Independent task-outcome verification.
5. Reproducible initial conditions and reset.
6. Sufficient task complexity for comparing execution-control strategies.
7. Feasibility within the Honours Project time constraints.

A candidate is not accepted on launch or isolated-operation success alone. Each result below is limited to the reported environment, version, method, and tasks.

## LibreOffice Calc

Calc was not selected for the current phase. The recorded Windows reconnaissance found that LibreOffice 26.8.0.3 launched and a visible process-owned window could be identified, but the inspected native UIA root was an unnamed Pane with no children or descendants. Later accessibility, focus, MSAA, Java/JAB, and UNO checks did not establish a reliable end-to-end route for the proposed experiment.

One CSV import/save probe produced an XLSX whose first-sheet cell matrix matched the source CSV in that run. It did not establish repeatability, broad UI control, a general independent evaluator, reset reliability, or suitability for the eventual research task set.

**Assessment:** evidence supports pausing Calc in the tested environment and project phase; it does not prove that Calc is universally inaccessible or impossible to automate. See environment reconnaissance (raw file not included in this repository), the Calc feasibility assessment (raw file not included in this repository), decision rationale (raw file not included in this repository), and CSV import audit (raw file not included in this repository). Task 02/03 details in the existing Calc documents are retrospective accounts where stated; no original contemporaneous raw logs were preserved.

## DB Browser for SQLite Portable 3.13.1

### Variant A scope

The measured task setup assumes the synthetic database is already open. Opening a database and interacting with the native Windows file dialog are excluded from measured tasks. D0, D1, and D2 must start from equivalent documented state. Variant A was adopted to isolate execution-control behaviour from the separate file-dialog UIA limitation; it did not approve DB Browser.

### Probe 01 — file dialog

The initial UIA action exposed the native dialog, while Control View traversal stalled. A later bounded diagnostic found that targeted FindFirst searches also timed out; shallow Raw View exposed filename/Open-like controls as Panes without the required writable ValuePattern or invokable InvokePattern. The working copy was not opened through this route, and fixture hashes remained unchanged.

**Result:** UIA-only interaction with the tested file dialog **FAIL**. This is not a universal statement about all dialogs, providers, or automation methods. File-dialog work is outside Variant A task scope and was not repeated during Probe 02.

Evidence: Probe 01 evidence (raw file not included in this repository).

### Probe 02 — open-database UI tasks

Probe 02 was executed with the working copy already open, Database Structure active, and both tables present. It used UIA-supported interactions without keyboard fallback, OCR, coordinates, alternate automation frameworks, or a database-opening dialog.

| Criterion | Result | Evidence |
|---|---|---|
| Browse Data observability | **PARTIAL** | Customers headings/rows, selector options, filter, and resulting filter state were readable. Orders was not displayed. |
| Browse Data interaction | **PARTIAL** | Browse Data tab and filter apply/reset worked. Selector ValuePattern.SetValue, Orders SelectionItem.Select, and Orders Invoke did not change the selected table. |
| Execute SQL observability | **PARTIAL** | Execute SQL tab, SQL editor, Execute SQL button, and result grid were identified with UIA properties/patterns. No result rows were produced. |
| Execute SQL interaction | **FAIL** | The SQL editor remained empty after multiline and single-line ValuePattern.SetValue. No query was executed. |
| Independent verification | **PARTIAL** | Standard-library `sqlite3` results matched Customers and the North filter, and independently matched both documented query expectations. There was no UI SQL result to compare. |
| Return to known state | **PASS** | Database Structure was restored and read back; the working copy remained open; Customers and Orders appeared in the schema tree. |
| Fixture integrity | **PASS** | The verifier passed before and after; hash remained `437cf20ee4eec27deda63ef2aac92f27aa24810c708b16bcea84cf4f54191d5c`; foreign-key errors were empty. |

**Conclusion:** DB Browser does **not** pass the restricted Variant A gate for the proposed task set. Its observable Customers table and usable global filter do not meet the need to switch tables and execute/read a meaningful SQL task through the tested UIA interaction route.

Evidence: Probe 02 evidence (raw file not included in this repository). Probe 02 is feasibility evidence only; D0/D1/D2 were not implemented or compared.

## Interpret the failure narrowly

The result has several distinct boundaries:

- **Application accessibility surface:** the relevant controls were exposed with names, types, AutomationIds, and patterns, but exposure did not guarantee usable actions.
- **Tested UIA methods:** table selection and editor text entry failed via the specific patterns attempted. The evidence does not establish that all UIA clients, versions, or interaction approaches would fail.
- **Chosen task set:** the restricted gate required table switching and read-only SQL execution with observable output. DB Browser did not support those required actions through the tested route.
- **Experimental design:** the failure could motivate a different task set, but changing it would require explicit justification against the approved project scope; it must not be silently weakened to make the application pass.

These are automation feasibility limitations for the tested setup, not evidence of an application defect or user-experience defect.

## Current selection and next-candidate requirements

No application has passed the gate. DB Browser is not selected for Variant A. DBeaver Community has not been tested or approved. Any future DBeaver assessment should use the same fixed gate, a small non-destructive task set with independent postconditions, documented initial-state/reset controls, and a strict time limit. If a mandatory criterion fails, record the result and make a timely decision rather than beginning open-ended tool or application investigations.

The [decision register](../decisions/Application_Decision_Register.md) is the authoritative chronological summary. The earlier DB Browser probe plan (raw file not included in this repository) and platform specifications (raw file not included in this repository) remain historical references, not current instructions to repeat file-dialog work.
