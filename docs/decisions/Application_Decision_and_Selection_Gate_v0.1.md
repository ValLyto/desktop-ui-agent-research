# Application Decision and Selection Gate

**Project:** UWS BSc (Hons) Computing Honours Project  
**Research direction:** Reliability and Exploratory Behaviour in LLM-Based Desktop UI Agents  
**Version:** 0.1  
**Decision date:** 5 November 2026  
**Status:** Historical decision record; superseded by the [Application Decision Register](Application_Decision_Register.md)

> **Current status — 7 November 2026:** This record preserves the 5 November decision and its evidence. Subsequent DB Browser probes found that DB Browser does not pass the restricted Variant A feasibility gate. DBeaver Community remains untested and unapproved; no application is selected. See the [decision register](Application_Decision_Register.md) and [feasibility report](../feasibility/Application_Feasibility_Report.md). The historical contents below are retained and are not current instructions to repeat candidate ordering or probes.

## 1. Purpose and research context

This record establishes the current application-selection position and the evidence gate that must be met before substantial platform implementation. It records a new project decision dated 5 November 2026; it is not a reconstruction of an earlier decision document.

The research will compare proposed execution-control conditions: D0, scripted deterministic execution; D1, LLM-generated planning followed by deterministic execution; and D2, iterative LLM-driven action selection from UI observations. These remain research conditions, not implemented strategies. The experimental platform has not been implemented.

## 2. Decision

1. LibreOffice Calc is **not selected** as the experimental application for the current project phase.
2. Calc-specific feasibility investigation is **paused**. Existing Calc reports, scripts, screenshots, CSV files, XLSX files, and verification records are retained as historical feasibility evidence.
3. No replacement application has been selected.
4. DB Browser for SQLite is the **primary candidate for future feasibility assessment**.
5. DBeaver Community is the **secondary candidate for future feasibility assessment**.
6. Neither candidate has been assessed against or passed the feasibility gate in this record.

This decision concerns the project’s current scope and evidence. It is not a claim that Calc, DB Browser, or DBeaver is universally suitable or unsuitable for desktop automation.

## 3. Evidence supporting the Calc decision

The retained environment reconnaissance reports that LibreOffice 26.8.0.3 launched in a controlled probe and that a visible process-owned window was found. The queried native UI Automation root was an unnamed Pane with zero direct children and zero descendants (environment reconnaissance (raw file not included in this repository); Calc reconnaissance (raw file not included in this repository)).

The accessibility investigation records repeated empty UIA results for the queried Calc panes. An MSAA/IAccessible enumeration stalled before returning usable elements; Java Access Bridge availability was not established in the inspected locations. These observations did not demonstrate a dependable semantic control-access route (accessibility investigation (raw file not included in this repository)).

The interaction and verification account records inconsistent foreground/focus behaviour and no confirmed, repeatable keyboard interaction cycle in those probes. Attempts to connect the LibreOffice-bundled UNO client to a listener were refused, so no independent UNO-based workbook-state check was demonstrated (interaction and verification (raw file not included in this repository)).

Separately, one retained CSV-import probe produced a saved XLSX whose first-sheet cell matrix exactly matched the CSV fixture. This establishes that this particular import/save/verification scenario succeeded once; it does not demonstrate repeatability or a general task evaluator (probe audit (raw file not included in this repository); [verification record](../../results/calc-csv-import/20261104T140837Z-7530cdbc/verification.json)).

Taken together, the evidence was insufficient to justify Calc as the platform for the planned controlled comparison. The decision is to pause Calc work rather than continue application-specific investigation before the central experiment is operational (Calc feasibility assessment (raw file not included in this repository); decision rationale (raw file not included in this repository)).

## 4. Evidence limitations

The evidence is bounded to the tested environment, application version, windows, and probe paths. Empty UIA results do not prove all Calc interfaces or configurations are inaccessible. A stalled MSAA attempt does not establish that MSAA is unsupported. Java/JAB checks covered selected locations and do not establish universal absence. Failed UNO listener connections do not prove UNO cannot be configured.

The CSV import/save success is a single run and covers an exact first-sheet cell-matrix comparison only. It does not establish repeatability, all workbook properties, or suitability for the proposed task set. Some Task 02/03 accessibility and interaction accounts are retrospective and have no retained raw command logs. The recorded evidence must not be used to claim that Calc is impossible to automate.

## 5. Application-selection feasibility gate

A candidate must be assessed using at least one representative, non-destructive task and documented evidence for each criterion below. A launch-only smoke test is not a pass. Any unmet mandatory criterion leaves the candidate unselected pending a justified decision.

1. **UI accessibility and inspectable controls:** establish that the chosen observation route can identify task-relevant controls or visible state, and report missing or ambiguous targets rather than silently guessing.
2. **Reliable interaction and action feedback:** demonstrate that permitted actions reach the intended application and that action outcomes or errors can be observed.
3. **Independent observation of application state:** identify a state-observation method separate from the strategy’s own narrative, with its limitations documented.
4. **Independent task-outcome verification:** define task postconditions in advance and show that an independent checker distinguishes known successful and unsuccessful outcomes without relying on the agent’s completion claim.
5. **Repeatable initial state and reset:** document and repeat the preparation/reset procedure sufficiently to establish comparable starts; record any manual intervention.
6. **Research suitability and task complexity:** justify that tasks support the execution-control comparison and allow meaningful interaction-behaviour measures without conflating application, agent, and automation failures.
7. **Honours Project time feasibility:** bound the effort needed for setup, interaction, observation, evaluation, task design, and repeated trials so that application infrastructure does not displace the research comparison.

For each candidate, retain the task definition, environment/version details, procedure, raw observations, outputs, failures, reset evidence, and a criterion-by-criterion result. Do not treat a candidate as passed because one isolated operation succeeds.

## 6. Proposed next steps before implementation

1. Review relevant desktop-agent benchmarks and literature, then define candidate tasks and explicit postconditions.
2. Assess DB Browser for SQLite first against the gate using one bounded, non-destructive task; do not begin general automation development.
3. If the primary candidate fails a mandatory criterion or is unsuitable for the research task, assess DBeaver Community as the secondary candidate using the same evidence standard.
4. Record limitations and failures; select an application only after reviewing the complete gate evidence. If neither candidate passes, revisit candidate selection rather than lowering the gate implicitly.
5. After application selection, specify the minimum shared observation/action contract and independent evaluator before implementing D0. Add D1 and D2 only after the baseline and evaluation path are validated.

No database application has been launched or tested by this decision record. No application-specific implementation is authorised by it.

## 7. Status of previous platform specifications

`Experimental_Platform_Specification_v0.2.md` is superseded with respect to experimental application selection, LibreOffice/Calc assumptions, and Calc-specific initial-state requirements. Its general methodological material—strategy separation, shared interaction infrastructure, independent evaluation, logging, controlled initial conditions, and explicit failure classification—remains useful reference material and is not discarded by this status change.

`experimental-platform-specification.md` (v0.1) is an earlier historical specification and is also superseded as a statement of current application selection. Preserve its contents as historical context; do not silently rewrite its original assumptions.

The README and this decision record state the current application-selection position. D0, D1, D2, and the full experimental platform remain proposed and unimplemented.
