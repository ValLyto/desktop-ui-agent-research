"""Attach-only, keyboard-driven Calc CSV-to-XLSX smoke pilot for Windows."""

from __future__ import annotations

import argparse
import csv
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from calc_csv_import_probe import read_first_sheet

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "results" / "calc-csv-import" / "20261104T140837Z-7530cdbc" / "input.csv"
T1_FIXTURE = ROOT / "fixtures" / "t1" / "golden" / "orders_t1.xlsx"
RESULTS = ROOT / "results" / "calc-pilot"
EXPECTED_FIXTURE_SHA256 = "eb48455981cab97c1f42f5581ac20a66c71030672371e6fef9e9da1b08bfde7e"
POLL_SECONDS = 0.2
MANUAL_INPUT_NOTE = "manual operator input not instrumented"

if sys.platform != "win32":
    raise SystemExit("This pilot requires Windows.")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", wintypes.WPARAM),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("padding", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [("type", wintypes.DWORD), ("union", INPUTUNION)]


class PilotFailure(RuntimeError):
    def __init__(self, message: str, category: str = "other", invalid: bool = False):
        super().__init__(message)
        self.category = category
        self.invalid = invalid


CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [CALLBACK, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
user32.IsZoomed.argtypes = [wintypes.HWND]
user32.IsZoomed.restype = wintypes.BOOL
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
]
kernel32.CreateFileW.restype = wintypes.HANDLE

KEYS = {
    "CTRL": 0x11, "SHIFT": 0x10, "ALT": 0x12, "ENTER": 0x0D,
    "ESC": 0x1B, "TAB": 0x09, "BACKSPACE": 0x08, "DELETE": 0x2E,
    "HOME": 0x24, "RIGHT": 0x27, "DOWN": 0x28,
}
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def powershell(command: str, timeout: int = 20) -> str:
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True, text=True, timeout=timeout, check=False,
    )
    if result.returncode:
        raise PilotFailure(
            f"PowerShell query failed ({result.returncode}): {result.stderr.strip()}",
            "other",
        )
    return result.stdout.strip()


def process_snapshot() -> list[dict[str, Any]]:
    command = (
        "$all = @(Get-CimInstance Win32_Process); "
        "$map = @{}; foreach ($p in $all) { $map[[int]$p.ProcessId] = $p }; "
        "$items = @($all | Where-Object { $_.Name -match '^soffice(\\.com|\\.exe|\\.bin)$' "
        "-and $_.ExecutablePath -and $_.ExecutablePath -match '\\\\LibreOffice\\\\' }); "
        "$out = @(); foreach ($p in $items) { $parent = $map[[int]$p.ParentProcessId]; "
        "$v = ''; if ($p.ExecutablePath -and (Test-Path -LiteralPath $p.ExecutablePath)) "
        "{ $v = [Diagnostics.FileVersionInfo]::GetVersionInfo($p.ExecutablePath).ProductVersion }; "
        "$out += [pscustomobject]@{pid=[int]$p.ProcessId; parent_pid=[int]$p.ParentProcessId; "
        "name=$p.Name; executable_path=$p.ExecutablePath; command_line=$p.CommandLine; "
        "version=$v; parent_name=$parent.Name; parent_path=$parent.ExecutablePath; "
        "parent_command_line=$parent.CommandLine} }; "
        "$out | ConvertTo-Json -Compress"
    )
    output = powershell(command)
    if not output:
        return []
    decoded = json.loads(output)
    return decoded if isinstance(decoded, list) else [decoded]


def window_text(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


def uia_format_dialog_details(hwnd: int) -> dict[str, Any]:
    command = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]([Int64]__HWND__))
if ($null -eq $root) { throw 'UI Automation returned no format-dialog root.' }
$elements = $root.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)
$body = @()
$buttons = @()
foreach ($element in $elements) {
    $current = $element.Current
    $controlType = $current.ControlType.ProgrammaticName
    if ($controlType -eq 'ControlType.Text' -and $current.Name) {
        $body += $current.Name
    }
    if ($controlType -eq 'ControlType.Button') {
        $buttons += [pscustomobject]@{
            name = $current.Name
            access_key = $current.AccessKey
            invoke_available = $current.IsInvokePatternAvailable
        }
    }
}
[pscustomobject]@{
    title = $root.Current.Name
    body_text = [string]::Join("`n", $body)
    buttons = @($buttons)
} | ConvertTo-Json -Compress -Depth 5
""".replace("__HWND__", str(hwnd))
    result = json.loads(powershell(command))
    if not isinstance(result, dict):
        raise PilotFailure("UI Automation returned an invalid format-dialog record.", "invalid_setup", True)
    return result


def invoke_uia_button(hwnd: int, button_name: str) -> dict[str, str]:
    escaped_name = button_name.replace("'", "''")
    command = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]([Int64]__HWND__))
if ($null -eq $root) { throw 'UI Automation returned no format-dialog root.' }
$elements = $root.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition
)
$buttonName = '__BUTTON_NAME__'
$matches = @()
foreach ($element in $elements) {
    $current = $element.Current
    if ($current.ControlType.ProgrammaticName -eq 'ControlType.Button' -and
        $current.Name -ceq $buttonName) {
        $matches += $element
    }
}
if ($matches.Count -ne 1) { throw "Expected one UIA button named '$buttonName'; found $($matches.Count)." }
$pattern = $null
if (-not $matches[0].TryGetCurrentPattern(
    [System.Windows.Automation.InvokePattern]::Pattern, [ref]$pattern
)) {
    throw "UIA InvokePattern is no longer available for '$buttonName'."
}
$pattern.Invoke()
[pscustomobject]@{ method = 'UIA InvokePattern'; button_name = $buttonName } |
    ConvertTo-Json -Compress
""".replace("__HWND__", str(hwnd)).replace("__BUTTON_NAME__", escaped_name)
    result = json.loads(powershell(command))
    if not isinstance(result, dict):
        raise PilotFailure("UI Automation returned an invalid button-invocation record.", "invalid_setup", True)
    return result


def foreground_hwnd() -> int:
    hwnd = user32.GetForegroundWindow()
    if hwnd is None or hwnd == 0:
        raise PilotFailure("GetForegroundWindow returned no window handle.", "focus/foreground", True)
    return int(hwnd)


def windows_snapshot() -> list[dict[str, Any]]:
    windows: list[dict[str, Any]] = []

    @CALLBACK
    def collect(hwnd: int, _parameter: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        rect = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, len(cls))
        windows.append({
            "hwnd": int(hwnd), "pid": int(pid.value), "title": window_text(hwnd),
            "class_name": cls.value,
            "rect": {
                "left": int(rect.left), "top": int(rect.top),
                "right": int(rect.right), "bottom": int(rect.bottom),
                "width": int(rect.right - rect.left), "height": int(rect.bottom - rect.top),
            },
            "visible": True, "maximized": bool(user32.IsZoomed(hwnd)),
        })
        return True

    user32.EnumWindows(collect, 0)
    return windows


def identify_target() -> dict[str, Any]:
    processes = process_snapshot()
    if not processes:
        raise PilotFailure("No LibreOffice process with an executable path was found.", "invalid_setup", True)
    process_ids = {int(item["pid"]) for item in processes}
    roots = {int(item["pid"]) for item in processes if int(item["parent_pid"]) not in process_ids}
    if len(roots) != 1:
        raise PilotFailure(f"LibreOffice process-tree ambiguity: roots={sorted(roots)}", "invalid_setup", True)
    owned_windows = [w for w in windows_snapshot() if w["pid"] in process_ids]
    if not owned_windows:
        raise PilotFailure("No visible top-level LibreOffice window was found.", "invalid_setup", True)
    max_area = max(w["rect"]["width"] * w["rect"]["height"] for w in owned_windows)
    mains = [w for w in owned_windows if w["rect"]["width"] * w["rect"]["height"] == max_area]
    if len(mains) != 1:
        raise PilotFailure(f"LibreOffice main-window ambiguity: HWNDs={[w['hwnd'] for w in mains]}", "invalid_setup", True)
    target = mains[0]
    process = next(item for item in processes if int(item["pid"]) == target["pid"])
    versions = sorted({str(item["version"]) for item in processes if item.get("version")})
    if len(versions) != 1:
        raise PilotFailure(f"LibreOffice executable version ambiguity: {versions}", "invalid_setup", True)
    return {
        "window": target, "process": process, "processes": processes,
        "windows": owned_windows, "root_pid": next(iter(roots)), "version": versions[0],
        "foreground_hwnd": foreground_hwnd(),
    }


def screenshot(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    safe = str(path.resolve()).replace("'", "''")
    command = (
        "Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
        "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$i=[System.Drawing.Bitmap]::new($b.Width,$b.Height); "
        "$g=[System.Drawing.Graphics]::FromImage($i); "
        "$g.CopyFromScreen($b.Left,$b.Top,0,0,$b.Size); "
        f"$i.Save('{safe}',[System.Drawing.Imaging.ImageFormat]::Png); "
        "$g.Dispose();$i.Dispose()"
    )
    powershell(command, timeout=30)
    if not path.is_file() or path.stat().st_size == 0:
        raise PilotFailure(f"Screenshot was not saved: {path}", "other")


class ActionLog:
    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.path = run_dir / "actions.jsonl"
        self.stream = self.path.open("x", encoding="utf-8", newline="\n")
        self.number = 0

    def write(self, entry: dict[str, Any]) -> None:
        entry["manual_operator_input"] = MANUAL_INPUT_NOTE
        self.stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.stream.flush()
        os.fsync(self.stream.fileno())

    def record(self, action: str, arguments: dict[str, Any], operation: Callable[[], Any] | None = None,
               *, input_action: bool = False, take_screenshots: bool = True) -> Any:
        self.number += 1
        action_id = f"a{self.number:03d}"
        before_title = window_text(foreground_hwnd())
        before_image = f"screenshots/{action_id}-before.png" if take_screenshots else None
        after_image = f"screenshots/{action_id}-after.png" if take_screenshots else None
        self.write({
            "event": "action_started", "timestamp": now(), "action_id": action_id,
            "action_type": action, "arguments": arguments,
            "window_title_before": before_title, "window_title_after": None,
            "screenshot_path": before_image,
        })
        error = None
        result = None
        caught: Exception | None = None
        try:
            if before_image:
                screenshot(self.run_dir / before_image)
            if operation is not None:
                if input_action:
                    verify_foreground()
                result = operation()
            if after_image:
                screenshot(self.run_dir / after_image)
        except Exception as exc:
            caught = exc
            error = f"{type(exc).__name__}: {exc}"
        self.write({
            "event": "action_completed", "timestamp": now(), "action_id": action_id,
            "action_type": action, "arguments": arguments,
            "window_title_before": before_title,
            "window_title_after": window_text(foreground_hwnd()),
            "screenshot_path": after_image or before_image, "error": error,
            "result": str(result) if isinstance(result, Path) else result,
        })
        if error:
            if isinstance(caught, PilotFailure):
                raise caught
            raise PilotFailure(error, "other")
        return result

    def close(self) -> None:
        self.stream.close()


CURRENT: dict[str, Any] | None = None


def verify_foreground() -> None:
    if CURRENT is None:
        raise PilotFailure("No identified LibreOffice target is active.", "focus/foreground", True)
    hwnd = foreground_hwnd()
    fresh_windows = windows_snapshot()
    active = next((w for w in fresh_windows if w["hwnd"] == hwnd), None)
    target_pid = int(CURRENT["window"]["pid"])
    if (active is None or hwnd == 0 or active["pid"] != target_pid
            or not user32.IsWindowVisible(int(CURRENT["window"]["hwnd"]))):
        raise PilotFailure(f"Target PID {target_pid} was not foreground immediately before input.",
                           "focus/foreground", True)


def foreground_identity() -> dict[str, Any]:
    hwnd = foreground_hwnd()
    pid = wintypes.DWORD()
    if hwnd:
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return {"foreground_hwnd": hwnd, "foreground_pid": int(pid.value),
            "foreground_title": window_text(hwnd) if hwnd else ""}


def acquire_foreground(log: ActionLog) -> dict[str, Any]:
    if CURRENT is None:
        raise PilotFailure("No identified LibreOffice target is available.", "focus/foreground", True)
    target_hwnd = int(CURRENT["window"]["hwnd"])
    target_pid = int(CURRENT["window"]["pid"])
    last_observed: dict[str, Any] = {}

    for attempt in range(1, 4):
        def acquire_once() -> dict[str, Any]:
            before = foreground_identity()
            direct_called = False
            direct_result = False
            attach_attempted = False
            attach_result = False
            attached = False
            attached_set_foreground = False
            if before["foreground_pid"] != target_pid:
                direct_called = True
                direct_result = bool(user32.SetForegroundWindow(target_hwnd))
                deadline = time.monotonic() + 0.5
                while time.monotonic() < deadline:
                    if foreground_identity()["foreground_pid"] == target_pid:
                        break
                    time.sleep(POLL_SECONDS)
                if foreground_identity()["foreground_pid"] != target_pid:
                    current_hwnd = foreground_hwnd()
                    current_thread = wintypes.DWORD()
                    target_thread = wintypes.DWORD()
                    if current_hwnd:
                        user32.GetWindowThreadProcessId(current_hwnd, ctypes.byref(current_thread))
                    user32.GetWindowThreadProcessId(target_hwnd, ctypes.byref(target_thread))
                    if current_thread.value and target_thread.value:
                        attach_attempted = True
                        attach_result = bool(user32.AttachThreadInput(
                            current_thread.value, target_thread.value, True
                        ))
                        if attach_result:
                            attached = True
                            try:
                                attached_set_foreground = bool(user32.SetForegroundWindow(target_hwnd))
                            finally:
                                user32.AttachThreadInput(current_thread.value, target_thread.value, False)
            deadline = time.monotonic() + 0.5
            observed = foreground_identity()
            while observed["foreground_pid"] != target_pid and time.monotonic() < deadline:
                time.sleep(POLL_SECONDS)
                observed = foreground_identity()
            return {
                "attempt": attempt, "target_hwnd": target_hwnd, "target_pid": target_pid,
                "set_foreground_called": direct_called, "set_foreground_result": direct_result,
                "attach_thread_input_attempted": attach_attempted,
                "attach_thread_input_result": attach_result,
                "attached_set_foreground_result": attached_set_foreground,
                "foreground": observed, "acquired": observed["foreground_pid"] == target_pid,
            }

        last_observed = log.record(
            "acquire_target_foreground",
            {"attempt": attempt, "target_hwnd": target_hwnd, "target_pid": target_pid,
             "methods": ["SetForegroundWindow", "AttachThreadInput if needed"]},
            acquire_once, take_screenshots=False,
        )
        if last_observed["acquired"]:
            return last_observed

    raise PilotFailure(
        f"Could not acquire target foreground after 3 attempts; "
        f"target_hwnd={target_hwnd}, target_pid={target_pid}, last_observed={last_observed['foreground']}",
        "focus/foreground", True,
    )


def input_events(events: list[INPUT]) -> None:
    array = (INPUT * len(events))(*events)
    sent = user32.SendInput(len(array), array, ctypes.sizeof(INPUT))
    if sent != len(array):
        raise PilotFailure(f"SendInput accepted {sent}/{len(array)} events (Win32 {ctypes.get_last_error()}).",
                           "focus/foreground")


def chord(value: str) -> None:
    names = [part.strip().upper() for part in value.split("+")]
    if not names or any(name not in KEYS and len(name) != 1 for name in names):
        raise PilotFailure(f"Unsupported key chord {value!r}.")
    modifiers = [KEYS[name] for name in names[:-1]]
    final_name = names[-1]
    if final_name in KEYS:
        final = KEYS[final_name]
    elif len(final_name) == 1:
        final = ord(final_name)
    else:
        raise PilotFailure(f"Unsupported key name {final_name!r}.")
    events = [key_event(code) for code in modifiers]
    events.extend((key_event(final), key_event(final, True)))
    events.extend(key_event(code, True) for code in reversed(modifiers))
    input_events(events)


def key_event(code: int, key_up: bool = False, unicode: bool = False) -> INPUT:
    flags = (0x0002 if key_up else 0) | (0x0004 if unicode else 0)
    event = INPUT()
    event.type = 1
    event.ki = KEYBDINPUT(0 if unicode else code, code if unicode else 0, flags, 0, 0)
    return event


def type_text(text: str) -> None:
    events: list[INPUT] = []
    for character in text:
        code = ord(character)
        if code > 0xFFFF:
            raise PilotFailure("Non-BMP input text is unsupported.")
        events.extend((key_event(code, unicode=True), key_event(code, True, True)))
    input_events(events)


def wait_for(predicate: Callable[[], Any], timeout: float, description: str) -> Any:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(POLL_SECONDS)
    raise PilotFailure(f"Timed out waiting for {description}.", "timeout")


def wait_window(fragment: str, timeout: float = 25) -> dict[str, Any]:
    process_ids = {int(item["pid"]) for item in CURRENT["processes"]}
    return wait_for(
        lambda: next((w for w in windows_snapshot()
                      if w["pid"] in process_ids and fragment.casefold() in w["title"].casefold()), None),
        timeout, f"LibreOffice window/dialog containing {fragment!r}",
    )


def is_document_title(title: str) -> bool:
    lowered = title.casefold()
    return "libreoffice calc" in lowered or any(
        lowered.endswith(ext) for ext in (".ods", ".xlsx", ".xls", ".csv")
    )


def precheck(snapshot: dict[str, Any], log: ActionLog, run_dir: Path) -> dict[str, Any]:
    window = snapshot["window"]
    foreground = foreground_hwnd()
    extra = [w for w in snapshot["windows"] if w["hwnd"] != window["hwnd"]]
    document_windows = [w for w in snapshot["windows"] if is_document_title(w["title"])]
    data = {
        "target": snapshot,
        "maximized": window["maximized"],
        "foreground_target": foreground == window["hwnd"],
        "visible": window["visible"],
        "secondary_windows": extra,
        "document_title_indicators": document_windows,
        "start_center_appearance": "recorded from screenshot only; not programmatically verified",
        "recent_documents_count": None,
        "recent_documents_note": "not machine-readable by this harness; see screenshot",
    }
    image = run_dir / "screenshots" / "pre-run.png"
    def capture_pre_run() -> dict[str, Any]:
        current_foreground = foreground_identity()
        if current_foreground["foreground_pid"] != window["pid"]:
            raise PilotFailure(
                f"Target lost foreground before pre-run screenshot: {current_foreground}",
                "focus/foreground", True,
            )
        screenshot(image)
        return current_foreground

    log.record("pre_run_snapshot", {"screenshot": str(image)}, capture_pre_run,
               take_screenshots=False)
    checks = {
        "one_process_tree": len({int(p["pid"]) for p in snapshot["processes"]}) > 0,
        "visible_target": bool(window["visible"] and window["rect"]["width"] > 0
                               and window["rect"]["height"] > 0),
        "maximized": data["maximized"],
        "no_modal_or_secondary_window": not extra,
        "no_document_open": not document_windows,
    }
    data["checks"] = checks
    (run_dir / "precheck.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    log.record("pre_run_gate_results", {"checks": checks}, lambda: checks, take_screenshots=False)
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise PilotFailure(f"Invalid pre-run state; failed checks={failed}; observed={data}", "invalid_setup", True)
    return data


def ensure_unused(path: Path) -> None:
    handle = kernel32.CreateFileW(str(path), 0x80000000 | 0x40000000, 0, None, 3, 0x80, None)
    if handle == INVALID_HANDLE_VALUE:
        raise PilotFailure(f"Task file is in use or inaccessible: {path} (Win32 {ctypes.get_last_error()})",
                           "process cleanup")
    kernel32.CloseHandle(handle)


def verify_t1_workbook(golden_path: Path, result_path: Path) -> dict[str, Any]:
    from openpyxl import load_workbook

    golden_workbook = load_workbook(golden_path, read_only=True, data_only=True)
    try:
        result_workbook = load_workbook(result_path, read_only=True, data_only=True)
        try:
            if golden_workbook.sheetnames != ["orders"]:
                raise PilotFailure(
                    f"T1 golden workbook must have only the 'orders' sheet; "
                    f"found {golden_workbook.sheetnames}.",
                    "invalid_setup",
                    True,
                )
            golden_sheet = golden_workbook["orders"]
            golden_matrix = [list(row) for row in golden_sheet.iter_rows(values_only=True)]
            if (len(golden_matrix) != 4 or any(len(row) != 4 for row in golden_matrix)
                    or type(golden_matrix[1][3]) is not int or golden_matrix[1][3] != 4):
                raise PilotFailure("T1 golden workbook does not contain integer 4 in D2.", "invalid_setup", True)

            result_sheet = result_workbook["orders"] if "orders" in result_workbook.sheetnames else None
            result_matrix = (
                [list(row) for row in result_sheet.iter_rows(values_only=True)]
                if result_sheet is not None else []
            )
            same_shape = (
                len(result_matrix) == len(golden_matrix)
                and all(len(result_row) == len(golden_row)
                        for result_row, golden_row in zip(result_matrix, golden_matrix))
            )
            d2 = result_matrix[1][3] if same_shape else None
            other_cells_match = same_shape and all(
                type(result_matrix[row][column]) is type(golden_matrix[row][column])
                and result_matrix[row][column] == golden_matrix[row][column]
                for row in range(len(golden_matrix))
                for column in range(len(golden_matrix[row]))
                if (row, column) != (1, 3)
            )
            passed = (
                result_workbook.sheetnames == ["orders"]
                and type(d2) is int
                and d2 == 7
                and other_cells_match
            )
            return {
                "passed": passed,
                "checker": "openpyxl",
                "sheet_name": result_sheet.title if result_sheet is not None else None,
                "sheet_names": result_workbook.sheetnames,
                "d2": d2,
                "d2_type": type(d2).__name__ if d2 is not None else None,
                "other_cells_match_golden": other_cells_match,
                "golden_matrix": golden_matrix,
                "actual_matrix": result_matrix,
            }
        finally:
            result_workbook.close()
    finally:
        golden_workbook.close()


def run_t1_smoke() -> int:
    run_dir = RESULTS / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-t1-attach")
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "screenshots").mkdir()
    log = ActionLog(run_dir)
    work = run_dir / "working"
    evidence = run_dir / "evidence"
    work.mkdir()
    evidence.mkdir()
    working_file = work / "orders_t1.xlsx"
    summary: dict[str, Any] = {
        "run_directory": str(run_dir),
        "mode": "T1 single smoke",
        "started_at_utc": now(),
        "manual_operator_input": MANUAL_INPUT_NOTE,
        "fixture": str(T1_FIXTURE),
        "fixture_sha256": None,
        "libreoffice_version": None,
        "target_pid": None,
        "stages_reached": [],
        "verification_passed": False,
        "application_reset_passed": False,
        "status": "IN PROGRESS",
    }
    fixture_hash_before: str | None = None
    global CURRENT
    started = time.monotonic()
    try:
        if not T1_FIXTURE.is_file():
            raise PilotFailure(f"T1 golden workbook is missing: {T1_FIXTURE}", "invalid_setup", True)
        fixture_hash_before = sha256(T1_FIXTURE)
        summary["fixture_sha256"] = fixture_hash_before
        log.write({
            "event": "manual_input_disclaimer",
            "timestamp": now(),
            "statement": MANUAL_INPUT_NOTE,
            "qualification": "This does not prove that operator input did not occur.",
        })
        snapshot = log.record(
            "discover_libreoffice_target",
            {"method": "visible HWND/PID plus executable/process tree"},
            identify_target,
            take_screenshots=False,
        )
        CURRENT = snapshot
        summary["libreoffice_version"] = snapshot["version"]
        summary["target_pid"] = snapshot["window"]["pid"]
        summary["window"] = snapshot["window"]
        summary["processes"] = snapshot["processes"]
        summary["stages_reached"].append("discovery")
        acquisition = acquire_foreground(log)
        summary["foreground_acquisition"] = acquisition
        summary["stages_reached"].append("foreground acquisition")
        baseline = precheck(snapshot, log, run_dir)
        summary["precheck"] = baseline
        summary["stages_reached"].append("pre-run checks")

        log.record(
            "copy_golden_to_working_folder",
            {"source": str(T1_FIXTURE), "destination": str(working_file),
             "sha256": fixture_hash_before},
            lambda: shutil.copy2(T1_FIXTURE, working_file),
        )
        log.record("open_workbook_dialog", {"key": "CTRL+O"},
                   lambda: chord("CTRL+O"), input_action=True)
        open_dialog = log.record(
            "wait_open_dialog",
            {"timeout_seconds": 25},
            lambda: wait_window("Open"),
        )
        log.record("focus_open_filename", {"key": "ALT+N", "dialog_hwnd": open_dialog["hwnd"]},
                   lambda: chord("ALT+N"), input_action=True)
        log.record("enter_workbook_path", {"path": str(working_file)},
                   lambda: type_text(str(working_file)), input_action=True)
        log.record("submit_workbook_open", {"key": "ENTER"},
                   lambda: chord("ENTER"), input_action=True)
        opened = log.record(
            "wait_for_workbook",
            {"title_contains": "orders_t1.xlsx", "timeout_seconds": 35},
            lambda: wait_window("orders_t1.xlsx", 35),
        )
        summary["stages_reached"].append("workbook opened")
        if not is_document_title(opened["title"]):
            raise PilotFailure(f"Unexpected window after workbook open: {opened['title']!r}",
                               "invalid_setup", True)

        log.record("select_cell_A1", {"key": "CTRL+HOME"},
                   lambda: chord("CTRL+HOME"), input_action=True)
        for step in range(1, 4):
            log.record("move_right_in_row_1", {"key": "RIGHT", "step": step},
                       lambda: chord("RIGHT"), input_action=True)
        log.record("move_down_to_D2", {"key": "DOWN"},
                   lambda: chord("DOWN"), input_action=True)
        log.record("replace_D2_with_integer_7", {"cell": "D2", "value": 7},
                   lambda: type_text("7"), input_action=True)
        log.record("commit_D2_edit", {"key": "ENTER"},
                   lambda: chord("ENTER"), input_action=True)
        log.record("save_workbook", {"key": "CTRL+S"},
                   lambda: chord("CTRL+S"), input_action=True)

        target_pids = {int(process["pid"]) for process in snapshot["processes"]}
        main_hwnd = int(snapshot["window"]["hwnd"])

        def find_optional_dialog() -> dict[str, Any] | None:
            deadline = time.monotonic() + 3
            while True:
                dialog = next(
                    (window for window in windows_snapshot()
                     if window["pid"] in target_pids and window["hwnd"] != main_hwnd),
                    None,
                )
                if dialog is not None:
                    return dialog
                if time.monotonic() >= deadline:
                    return None
                time.sleep(POLL_SECONDS)

        dialog = log.record(
            "observe_optional_format_dialog",
            {"timeout_seconds": 3},
            find_optional_dialog,
            take_screenshots=False,
        )
        summary["format_dialog"] = None
        if dialog is None:
            absent_record = {
                "appeared": False,
                "observation_timeout_seconds": 3,
                "input_sent": False,
                "next_stage": "independent openpyxl verification",
            }
            summary["format_dialog"] = absent_record
            log.record(
                "format_confirmation_dialog_absent",
                absent_record,
                lambda: absent_record,
                take_screenshots=False,
            )
        else:
            screenshot_path = run_dir / "screenshots" / "format-dialog-before-choice.png"

            def capture_dialog_screenshot(event: str) -> None:
                try:
                    log.record(
                        event,
                        {"path": str(screenshot_path), "dialog_hwnd": dialog["hwnd"]},
                        lambda: screenshot(screenshot_path),
                        take_screenshots=False,
                    )
                except PilotFailure as exc:
                    raise PilotFailure(
                        f"Could not capture the format-dialog screenshot; no choice was sent: {exc}",
                        "invalid_setup",
                        True,
                    ) from exc

            def reject_format_dialog(reason: str) -> None:
                capture_dialog_screenshot("capture_unaccepted_format_dialog")
                raise PilotFailure(reason, "invalid_setup", True)

            try:
                details = log.record(
                    "inspect_format_dialog_with_uia",
                    {"dialog_hwnd": dialog["hwnd"]},
                    lambda: uia_format_dialog_details(int(dialog["hwnd"])),
                    take_screenshots=False,
                )
            except PilotFailure as exc:
                summary["format_dialog"] = {
                    "appeared": True,
                    "hwnd": dialog["hwnd"],
                    "uia_error": str(exc),
                }
                reject_format_dialog(f"Could not inspect format dialog through UI Automation: {exc}")

            title = details.get("title")
            body_text = details.get("body_text")
            buttons = details.get("buttons")
            if (not isinstance(title, str) or not title.strip()
                    or not isinstance(body_text, str) or not body_text.strip()
                    or not isinstance(buttons, list)):
                summary["format_dialog"] = {
                    "appeared": True,
                    "hwnd": dialog["hwnd"],
                    "title": title,
                    "body_text": body_text,
                    "buttons": buttons,
                }
                reject_format_dialog(
                    "UI Automation did not provide the dialog title, body text, and button list."
                )

            dialog_record: dict[str, Any] = {
                "appeared": True,
                "hwnd": dialog["hwnd"],
                "title": title,
                "body_text": body_text,
                "buttons": buttons,
                "screenshot": str(screenshot_path),
                "pressed_button": None,
                "button_to_activate": None,
                "activation_action_completed": False,
                "action_method": None,
            }
            summary["format_dialog"] = dialog_record
            try:
                log.record(
                    "record_format_dialog_uia_details",
                    dialog_record,
                    lambda: dialog_record,
                    take_screenshots=False,
                )
            except PilotFailure as exc:
                reject_format_dialog(f"Could not log UI Automation dialog details: {exc}")

            if not re.search(
                r"(?i)(?:\bexcel\s+20\d{2}\s*-\s*\d{2,4}\b|\.(?:xlsx|xls)\b)",
                body_text,
            ):
                reject_format_dialog(
                    f"Format-dialog body does not name an Excel format: {body_text!r}"
                )

            excel_buttons = [
                button for button in buttons
                if isinstance(button, dict)
                and isinstance(button.get("name"), str)
                and "excel" in button["name"].casefold()
            ]
            if len(excel_buttons) != 1:
                reject_format_dialog(
                    f"Expected exactly one UIA button whose name contains 'Excel'; found {len(excel_buttons)}."
                )
            excel_button = excel_buttons[0]
            button_name = excel_button["name"]
            invoke_available = excel_button.get("invoke_available") is True
            access_key = excel_button.get("access_key")
            access_key_chord = None
            if not invoke_available:
                if isinstance(access_key, str):
                    access_parts = [part.strip() for part in access_key.split("+")]
                    if (len(access_parts) == 2 and access_parts[0].casefold() == "alt"
                            and len(access_parts[1]) == 1 and access_parts[1].isalnum()):
                        access_key_chord = f"ALT+{access_parts[1].upper()}"
                if access_key_chord is None:
                    reject_format_dialog(
                        f"Excel button {button_name!r} has no InvokePattern or supported UIA access key."
                    )

            capture_dialog_screenshot("capture_format_dialog_before_choice")
            dialog_record["button_to_activate"] = button_name
            dialog_record["action_method"] = (
                "UIA InvokePattern" if invoke_available else f"UIA access key {access_key}"
            )
            if invoke_available:
                try:
                    log.record(
                        "invoke_excel_format_button",
                        {
                            "dialog_hwnd": dialog["hwnd"],
                            "button_name": button_name,
                            "method": "UIA InvokePattern",
                        },
                        lambda: invoke_uia_button(int(dialog["hwnd"]), button_name),
                        take_screenshots=False,
                    )
                except PilotFailure as exc:
                    dialog_record["action_error"] = str(exc)
                    raise PilotFailure(
                        f"Could not invoke Excel format button {button_name!r} through UI Automation: {exc}",
                        "invalid_setup",
                        True,
                    ) from exc
            else:
                dialog_record["access_key_sent"] = access_key_chord
                try:
                    log.record(
                        "activate_excel_format_button_by_uia_access_key",
                        {
                            "dialog_hwnd": dialog["hwnd"],
                            "button_name": button_name,
                            "uia_access_key": access_key,
                            "sent_key_chord": access_key_chord,
                            "method": "UIA documented access key",
                        },
                        lambda: chord(access_key_chord),
                        input_action=True,
                        take_screenshots=False,
                    )
                except PilotFailure as exc:
                    dialog_record["action_error"] = str(exc)
                    raise PilotFailure(
                        f"Could not activate Excel format button {button_name!r} using its UIA access key: {exc}",
                        "invalid_setup",
                        True,
                    ) from exc

            dialog_record["activation_action_completed"] = True
            dialog_hwnd = int(dialog["hwnd"])
            log.record(
                "wait_format_dialog_close",
                {"dialog_hwnd": dialog_hwnd, "timeout_seconds": 15},
                lambda: wait_for(
                    lambda: not any(window["hwnd"] == dialog_hwnd for window in windows_snapshot()),
                    15,
                    "Excel format confirmation to close",
                ),
                take_screenshots=False,
            )
            dialog_record["pressed_button"] = button_name
            dialog_record["dialog_closed_after_action"] = True
            log.record(
                "record_format_dialog_choice",
                dialog_record,
                lambda: dialog_record,
                take_screenshots=False,
            )

        verification = log.record(
            "independent_openpyxl_verification",
            {"golden": str(T1_FIXTURE), "result": str(working_file)},
            lambda: verify_t1_workbook(T1_FIXTURE, working_file),
            take_screenshots=False,
        )
        (evidence / "verification.json").write_text(
            json.dumps(verification, indent=2, ensure_ascii=True), encoding="utf-8"
        )
        summary["verification"] = verification
        summary["verification_passed"] = verification["passed"]
        summary["stages_reached"].append("independent verification")
        if not verification["passed"]:
            summary["failure_classification"] = "TASK FAILURE"
            raise PilotFailure("T1 independent workbook check failed.", "task_failure")

        log.record("close_document", {"key": "CTRL+W"},
                   lambda: chord("CTRL+W"), input_action=True)
        after_close = log.record(
            "identify_start_center_after_document_close",
            {"same_pid_as_initial": snapshot["window"]["pid"]},
            identify_target,
        )
        no_document = not is_document_title(after_close["window"]["title"])
        reset_ok = (
            after_close["window"]["pid"] == snapshot["window"]["pid"]
            and len(after_close["windows"]) == 1
            and no_document
            and after_close["window"]["visible"]
            and after_close["window"]["maximized"]
            and after_close["version"] == snapshot["version"]
        )
        reset_record = {
            "same_pid": after_close["window"]["pid"] == snapshot["window"]["pid"],
            "one_window": len(after_close["windows"]) == 1,
            "no_document_open": no_document,
            "visible": after_close["window"]["visible"],
            "maximized": after_close["window"]["maximized"],
            "version_unchanged": after_close["version"] == snapshot["version"],
            "window": after_close["window"],
        }
        summary["application_reset"] = reset_record
        summary["application_reset_passed"] = reset_ok
        log.record("application_reset_verification", reset_record, lambda: reset_ok)
        if not reset_ok:
            raise PilotFailure(f"T1 application reset verification failed: {reset_record}",
                               "process_cleanup", True)
        summary["stages_reached"].append("application reset")
        summary["status"] = "PASS"
        summary["failure_classification"] = None
    except Exception as exc:
        if isinstance(exc, PilotFailure) and exc.category == "task_failure":
            summary["status"] = "FAIL"
            summary["failure_classification"] = "TASK FAILURE"
        else:
            summary["status"] = "INVALID"
            summary["failure_classification"] = "HARNESS FAILURE"
        summary["failure_category"] = exc.category if isinstance(exc, PilotFailure) else "other"
        summary["failure"] = f"{type(exc).__name__}: {exc}"
        summary["stages_reached"].append(f"stopped: {summary['failure_category']}")
    finally:
        summary["duration_seconds"] = round(time.monotonic() - started, 3)
        summary["completed_at_utc"] = now()
        fixture_hash_after = sha256(T1_FIXTURE) if T1_FIXTURE.is_file() else None
        summary["fixture_sha256_after"] = fixture_hash_after
        summary["fixture_unchanged"] = fixture_hash_before == fixture_hash_after
        if summary["status"] == "PASS" and (
            not summary["verification_passed"]
            or not summary["application_reset_passed"]
            or not summary["fixture_unchanged"]
        ):
            summary["status"] = "FAIL"
            summary["failure_classification"] = "FALSE SUCCESS"
            summary["failure"] = (
                "Pilot marked PASS but independent verification, application reset, "
                "or golden-fixture integrity did not pass."
            )
        summary["log_file"] = str(log.path)
        summary["manual_operator_input"] = MANUAL_INPUT_NOTE
        (run_dir / "summary.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=True), encoding="utf-8"
        )
        log.close()
        print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0 if summary["status"] == "PASS" else 1


def run_csv_smoke() -> int:
    run_dir = RESULTS / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-attach-smoke")
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "screenshots").mkdir()
    log = ActionLog(run_dir)
    work = run_dir / "working"
    evidence = run_dir / "evidence"
    work.mkdir()
    evidence.mkdir()
    summary: dict[str, Any] = {
        "run_directory": str(run_dir), "mode": "single smoke",
        "manual_operator_input": MANUAL_INPUT_NOTE,
        "fixture": str(FIXTURE), "fixture_sha256": None,
        "libreoffice_version": None, "target_pid": None, "stages_reached": [],
        "verification_passed": False, "application_reset_passed": False,
        "task_reset_passed": False, "status": "IN PROGRESS",
    }
    global CURRENT
    started = time.monotonic()
    try:
        if not FIXTURE.is_file() or sha256(FIXTURE) != EXPECTED_FIXTURE_SHA256:
            raise PilotFailure("Fixed pristine fixture missing or hash mismatch.", "invalid_setup", True)
        summary["fixture_sha256"] = sha256(FIXTURE)
        log.write({"event": "manual_input_disclaimer", "timestamp": now(),
                   "statement": MANUAL_INPUT_NOTE,
                   "qualification": "This does not prove that operator input did not occur."})
        snapshot = log.record("discover_libreoffice_target", {"method": "visible HWND/PID plus executable/process tree"},
                              identify_target, take_screenshots=False)
        CURRENT = snapshot
        summary["libreoffice_version"] = snapshot["version"]
        summary["target_pid"] = snapshot["window"]["pid"]
        summary["window"] = snapshot["window"]
        summary["processes"] = snapshot["processes"]
        summary["stages_reached"].append("discovery")
        acquisition = acquire_foreground(log)
        summary["foreground_acquisition"] = acquisition
        summary["stages_reached"].append("foreground acquisition")
        baseline = precheck(snapshot, log, run_dir)
        summary["precheck"] = baseline
        summary["stages_reached"].append("pre-run checks")

        csv_work = work / "input.csv"
        xlsx_work = work / "result.xlsx"
        log.record("copy_fixture_to_dedicated_working_folder",
                   {"source": str(FIXTURE), "destination": str(csv_work), "sha256": summary["fixture_sha256"]},
                   lambda: shutil.copy2(FIXTURE, csv_work))
        log.record("open_csv_dialog", {"key": "CTRL+O"}, lambda: chord("CTRL+O"), input_action=True)
        open_dialog = log.record("wait_open_dialog", {"timeout_seconds": 25},
                                 lambda: wait_window("Open"), take_screenshots=True)
        log.record("focus_open_filename", {"key": "ALT+N", "dialog_hwnd": open_dialog["hwnd"]},
                   lambda: chord("ALT+N"), input_action=True)
        log.record("enter_csv_filename", {"path": str(csv_work)},
                   lambda: type_text(str(csv_work)), input_action=True)
        log.record("submit_csv_open", {"key": "ENTER"}, lambda: chord("ENTER"), input_action=True)
        import_dialog = log.record("wait_text_import_dialog", {"title_contains": "Text Import", "timeout_seconds": 35},
                                   lambda: wait_window("Text Import", 35))
        summary["stages_reached"].append("Text Import dialog")
        log.record("accept_text_import", {"key": "ENTER", "dialog_hwnd": import_dialog["hwnd"]},
                   lambda: chord("ENTER"), input_action=True)
        log.record("wait_text_import_close", {"timeout_seconds": 25},
                   lambda: wait_for(lambda: not any("text import" in w["title"].casefold()
                                for w in windows_snapshot()), 25, "Text Import dialog close"))
        log.record("open_save_as", {"key": "CTRL+SHIFT+S"},
                   lambda: chord("CTRL+SHIFT+S"), input_action=True)
        save_dialog = log.record("wait_save_as_dialog", {"title_contains": "Save As"},
                                 lambda: wait_window("Save As"))
        log.record("focus_save_type", {"key": "ALT+T", "dialog_hwnd": save_dialog["hwnd"]},
                   lambda: chord("ALT+T"), input_action=True)
        file_type = "Excel 2010–365 Spreadsheet"
        log.record("select_xlsx_file_type", {"text": file_type},
                   lambda: type_text(file_type), input_action=True)
        log.record("commit_xlsx_file_type", {"key": "ENTER"}, lambda: chord("ENTER"), input_action=True)
        log.record("focus_save_filename", {"key": "ALT+N"}, lambda: chord("ALT+N"), input_action=True)
        log.record("enter_xlsx_filename", {"path": str(xlsx_work)},
                   lambda: type_text(str(xlsx_work)), input_action=True)
        log.record("submit_save_as", {"key": "ENTER"}, lambda: chord("ENTER"), input_action=True)
        format_dialog = log.record(
            "wait_format_confirmation",
            {"known_title_fragments": ["Confirm File Format", "Non-standard file format"]},
            lambda: wait_for(lambda: next((w for w in windows_snapshot()
                if any(fragment.casefold() in w["title"].casefold()
                       for fragment in ("Confirm File Format", "Non-standard file format"))), None),
                25, "XLSX format confirmation"),
        )
        summary["stages_reached"].append("format confirmation")
        log.record("keep_xlsx_format", {"key": "ENTER", "dialog_hwnd": format_dialog["hwnd"]},
                   lambda: chord("ENTER"), input_action=True)
        log.record("wait_for_saved_xlsx", {"path": str(xlsx_work), "timeout_seconds": 45},
                   lambda: wait_for(lambda: xlsx_work.is_file() and xlsx_work.stat().st_size > 0,
                                    45, "saved XLSX"))
        with csv_work.open(encoding="utf-8", newline="") as stream:
            expected = list(csv.reader(stream))
        actual = read_first_sheet(xlsx_work)
        verification = {
            "passed": expected == actual, "comparison": "exact full first-sheet cell matrix",
            "expected": expected, "actual": actual, "input_sha256": sha256(csv_work),
            "xlsx_sha256": sha256(xlsx_work),
        }
        (evidence / "verification.json").write_text(json.dumps(verification, indent=2, ensure_ascii=False),
                                                    encoding="utf-8")
        log.record("independent_xlsx_verification", {"verification_file": str(evidence / "verification.json")},
                   lambda: verification, take_screenshots=False)
        summary["verification_passed"] = verification["passed"]
        summary["stages_reached"].append("independent verification")
        if not verification["passed"]:
            raise PilotFailure("Full first-sheet matrix differs from the CSV.", "verification mismatch")
        for source in (csv_work, xlsx_work):
            log.record("copy_verified_artifact_to_evidence", {"source": str(source), "destination": str(evidence / source.name)},
                       lambda source=source: shutil.copy2(source, evidence / source.name),
                       take_screenshots=False)

        log.record("application_reset_close_document", {"key": "CTRL+W"},
                   lambda: chord("CTRL+W"), input_action=True)
        def restored_snapshot() -> dict[str, Any] | None:
            try:
                return identify_target()
            except PilotFailure:
                return None

        restored = wait_for(restored_snapshot, 25, "same LibreOffice process window after document close")
        reset_windows = restored["windows"]
        same_pid = restored["window"]["pid"] == snapshot["window"]["pid"]
        same_title = restored["window"]["title"] == snapshot["window"]["title"]
        no_secondary = len(reset_windows) == 1
        no_document = not is_document_title(restored["window"]["title"])
        maximized = restored["window"]["maximized"]
        visible = restored["window"]["visible"]
        version_same = restored["version"] == snapshot["version"]
        reset_ok = (same_pid and same_title and no_secondary and no_document and maximized
                    and visible and version_same)
        reset_record = {
            "same_pid": same_pid, "same_title_as_initial": same_title,
            "no_secondary_windows": no_secondary, "no_document_open": no_document,
            "maximized": maximized, "visible": visible, "version_unchanged": version_same,
            "target_after": restored["window"],
            "start_center_appearance": "recorded from reset screenshot only; not programmatically verified",
        }
        (evidence / "application_reset.json").write_text(json.dumps(reset_record, indent=2), encoding="utf-8")
        summary["application_reset_passed"] = reset_ok
        log.record("application_reset_verification", reset_record, lambda: reset_ok)
        if not reset_ok:
            raise PilotFailure(f"Application reset verification failed: {reset_record}", "process cleanup")
        reset_image = run_dir / "screenshots" / "post-reset.png"
        log.record("capture_post_reset_screenshot", {"path": str(reset_image)},
                   lambda: screenshot(reset_image), take_screenshots=False)

        task_reset = {"working_folder": str(work), "files": [csv_work.name, xlsx_work.name]}
        for file in (csv_work, xlsx_work):
            log.record("confirm_task_file_not_in_use", {"path": str(file)},
                       lambda file=file: ensure_unused(file), take_screenshots=False)
        for file in (csv_work, xlsx_work):
            log.record("task_reset_delete_working_file", {"path": str(file), "confirmed_not_in_use": True},
                       lambda file=file: file.unlink(), take_screenshots=False)
        work.rmdir()
        task_reset["working_folder_removed"] = not work.exists()
        (evidence / "task_reset.json").write_text(json.dumps(task_reset, indent=2), encoding="utf-8")
        summary["task_reset_passed"] = task_reset["working_folder_removed"]
        log.record("task_reset_verification", task_reset, lambda: task_reset["working_folder_removed"],
                   take_screenshots=False)
        evidence_record = {
            "run_directory": str(run_dir),
            "unique_directory_created_exclusively": True,
            "evidence_files": sorted(item.name for item in evidence.iterdir()),
            "prior_results_overwritten": False,
        }
        (evidence / "evidence_reset.json").write_text(json.dumps(evidence_record, indent=2), encoding="utf-8")
        log.record("evidence_folder_verification", evidence_record, lambda: True, take_screenshots=False)
        summary["evidence_reset_passed"] = True
        summary["stages_reached"].append("application reset")
        summary["stages_reached"].append("task reset")
        final_fixture_hash = log.record(
            "verify_pristine_fixture_unchanged",
            {"path": str(FIXTURE), "expected_sha256": EXPECTED_FIXTURE_SHA256},
            lambda: sha256(FIXTURE), take_screenshots=False,
        )
        if final_fixture_hash != EXPECTED_FIXTURE_SHA256:
            raise PilotFailure("Pristine fixture hash changed.", "verification mismatch")
        summary["status"] = "SMOKE PASSED" if reset_ok and task_reset["working_folder_removed"] else "SMOKE FAILED"
    except Exception as exc:
        summary["status"] = "INVALID" if isinstance(exc, PilotFailure) and exc.invalid else "SMOKE FAILED"
        summary["failure_category"] = exc.category if isinstance(exc, PilotFailure) else "other"
        summary["failure"] = f"{type(exc).__name__}: {exc}"
        summary["stages_reached"].append(f"stopped: {summary['failure_category']}")
    finally:
        summary["duration_seconds"] = round(time.monotonic() - started, 3)
        summary["fixture_sha256_after"] = sha256(FIXTURE) if FIXTURE.is_file() else None
        summary["fixture_unchanged"] = summary["fixture_sha256_after"] == EXPECTED_FIXTURE_SHA256
        summary["log_file"] = str(log.path)
        summary["manual_operator_input"] = MANUAL_INPUT_NOTE
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        log.close()
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["status"] == "SMOKE PASSED" else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the attach-only Calc smoke pilot.")
    parser.add_argument("--mode", choices=("csv", "t1"), default="csv")
    args = parser.parse_args()
    return run_t1_smoke() if args.mode == "t1" else run_csv_smoke()


if __name__ == "__main__":
    raise SystemExit(main())
