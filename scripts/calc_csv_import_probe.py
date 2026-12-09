"""Run a bounded, screenshot-guided CSV import probe in LibreOffice Calc."""

from __future__ import annotations

import argparse
import csv
import ctypes
import json
import posixpath
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXECUTABLE = Path(r"C:\Program Files\LibreOffice\program\soffice.com")
RESULTS_ROOT = PROJECT_ROOT / "results" / "calc-csv-import"
STATE_FILENAME = ".probe-state.json"
CSV_ROWS = [
    ["Record", "Region", "Description", "Units"],
    ["R-1001", "North", "Cable, USB-C", "4"],
    ["R-1002", "West", 'Tea "Earl Grey"', "2"],
    ["R-1003", "South", "Printer paper", "3"],
]

user32 = ctypes.WinDLL("user32", use_last_error=True) if sys.platform == "win32" else None


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


ULONG_PTR = wintypes.WPARAM


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [("type", wintypes.DWORD), ("union", INPUTUNION)]


if user32 is not None:
    user32.EnumWindows.argtypes = [
        ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM),
        wintypes.LPARAM,
    ]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND,
        ctypes.POINTER(wintypes.DWORD),
    ]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
    user32.SetCursorPos.restype = wintypes.BOOL
    user32.SendInput.argtypes = [
        wintypes.UINT,
        ctypes.POINTER(INPUT),
        ctypes.c_int,
    ]
    user32.SendInput.restype = wintypes.UINT

class ProbeError(RuntimeError):
    """Raised when a bounded probe stage cannot safely continue."""


def _require_windows() -> None:
    if sys.platform != "win32":
        raise ProbeError("This probe requires Windows.")


def _state_path(run_dir: Path) -> Path:
    return run_dir / STATE_FILENAME


def _load_state(run_dir: Path) -> dict[str, Any]:
    path = _state_path(run_dir)
    if not path.is_file():
        raise ProbeError(f"Probe state is missing: {path}")
    with path.open(encoding="utf-8") as state_file:
        state = json.load(state_file)
    if Path(state["run_dir"]).resolve() != run_dir.resolve():
        raise ProbeError("The probe state does not belong to this run directory.")
    state["run_dir"] = Path(state["run_dir"])
    return state


def _save_state(run_dir: Path, state: dict[str, Any]) -> None:
    _state_path(run_dir).write_text(
        json.dumps(state, indent=2),
        encoding="utf-8",
    )


def _run_powershell(script: str, *, timeout: int = 20) -> str:
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        raise ProbeError("Windows PowerShell was not found.")
    completed = subprocess.run(
        [
            powershell,
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            script,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ProbeError(f"PowerShell command failed: {detail}")
    return completed.stdout.strip()


def _owned_processes(profile_token: str) -> list[dict[str, Any]]:
    token = profile_token.replace("'", "''")
    command = (
        "$items = @(Get-CimInstance Win32_Process | Where-Object { "
        "$_.Name -in @('soffice.com','soffice.exe','soffice.bin') -and "
        "$_.CommandLine -and $_.CommandLine.Contains('"
        + token
        + "') } | Select-Object ProcessId,ParentProcessId,Name); "
        "$items | ConvertTo-Json -Compress"
    )
    output = _run_powershell(command)
    if not output:
        return []
    decoded = json.loads(output)
    return decoded if isinstance(decoded, list) else [decoded]


def _profile_referencing_processes(profile_token: str) -> list[dict[str, Any]]:
    token = profile_token.replace("'", "''")
    command = (
        "$items = @(Get-CimInstance Win32_Process | Where-Object { "
        "$_.Name -in @('soffice.com','soffice.exe','soffice.bin','updater.exe') -and "
        "$_.CommandLine -and $_.CommandLine.Contains('"
        + token
        + "') } | Select-Object ProcessId,Name); "
        "$items | ConvertTo-Json -Compress"
    )
    output = _run_powershell(command)
    if not output:
        return []
    decoded = json.loads(output)
    return decoded if isinstance(decoded, list) else [decoded]


def _window_candidates(process_ids: set[int]) -> list[dict[str, int]]:
    _require_windows()
    if not process_ids:
        return []

    candidates: list[dict[str, int]] = []
    callback_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL,
        wintypes.HWND,
        wintypes.LPARAM,
    )

    @callback_type
    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        if process_id.value not in process_ids:
            return True
        rect = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        width = rect.right - rect.left
        height = rect.bottom - rect.top
        if width <= 0 or height <= 0:
            return True
        candidates.append(
            {
                "hwnd": int(hwnd),
                "pid": int(process_id.value),
                "left": int(rect.left),
                "top": int(rect.top),
                "width": int(width),
                "height": int(height),
                "area": int(width * height),
            }
        )
        return True

    user32.EnumWindows(callback, 0)
    return candidates


def _owned_pids(state: dict[str, Any]) -> set[int]:
    processes = _owned_processes(state["profile_token"])
    return {int(process["ProcessId"]) for process in processes}


def _select_window(state: dict[str, Any]) -> dict[str, int]:
    candidates = _window_candidates(_owned_pids(state))
    if not candidates:
        raise ProbeError("No visible window owned by the probe's Calc process was found.")

    foreground = int(user32.GetForegroundWindow())
    for candidate in candidates:
        if candidate["hwnd"] == foreground:
            return candidate
    return max(candidates, key=lambda candidate: candidate["area"])


def _foreground_pid() -> int:
    hwnd = user32.GetForegroundWindow()
    process_id = wintypes.DWORD()
    if not hwnd or not user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id)):
        return 0
    return int(process_id.value)


def _send_inputs(inputs: list[INPUT]) -> None:
    if not inputs:
        return
    input_array = (INPUT * len(inputs))(*inputs)
    sent = user32.SendInput(
        len(input_array),
        input_array,
        ctypes.sizeof(INPUT),
    )
    if sent != len(input_array):
        error = ctypes.get_last_error()
        raise ProbeError(
            f"Windows accepted {sent} of {len(input_array)} input events "
            f"(last error {error})."
        )


def _key_event(vk: int, *, key_up: bool = False, unicode: bool = False) -> INPUT:
    flags = (0x0002 if key_up else 0) | (0x0004 if unicode else 0)
    event = INPUT()
    event.type = 1
    event.ki = KEYBDINPUT(
        wVk=0 if unicode else vk,
        wScan=vk if unicode else 0,
        dwFlags=flags,
        time=0,
        dwExtraInfo=0,
    )
    return event


def _ensure_foreground(state: dict[str, Any]) -> dict[str, int]:
    window = _select_window(state)
    owned_pids = _owned_pids(state)
    if _foreground_pid() in owned_pids:
        return window

    user32.SetForegroundWindow(window["hwnd"])
    time.sleep(0.25)
    if _foreground_pid() not in owned_pids:
        # A current-window-relative title-bar click is a fallback, not a task target.
        title_x = window["left"] + max(20, window["width"] // 2)
        title_y = window["top"] + min(12, max(1, window["height"] // 10))
        if not user32.SetCursorPos(title_x, title_y):
            raise ProbeError("Could not position the pointer to activate Calc.")
        _send_inputs(
            [
                _mouse_event(0x0002),
                _mouse_event(0x0004),
            ]
        )
        time.sleep(0.25)

    if _foreground_pid() not in owned_pids:
        raise ProbeError("Calc could not be confirmed as the foreground process.")
    return _select_window(state)


def _mouse_event(flags: int) -> INPUT:
    event = INPUT()
    event.type = 0
    event.mi = MOUSEINPUT(
        dx=0,
        dy=0,
        mouseData=0,
        dwFlags=flags,
        time=0,
        dwExtraInfo=0,
    )
    return event


def _capture_window(state: dict[str, Any], screenshot_name: str) -> Path:
    window = _select_window(state)
    screenshot_path = Path(state["run_dir"]) / screenshot_name
    safe_path = str(screenshot_path.resolve()).replace("'", "''")
    left = window["left"]
    top = window["top"]
    width = window["width"]
    height = window["height"]
    command = (
        "Add-Type -AssemblyName System.Drawing; "
        f"$bitmap = [System.Drawing.Bitmap]::new({width}, {height}); "
        "$graphics = [System.Drawing.Graphics]::FromImage($bitmap); "
        f"$graphics.CopyFromScreen({left}, {top}, 0, 0, "
        f"[System.Drawing.Size]::new({width}, {height})); "
        f"$bitmap.Save('{safe_path}', "
        "[System.Drawing.Imaging.ImageFormat]::Png); "
        "$graphics.Dispose(); $bitmap.Dispose()"
    )
    _run_powershell(command, timeout=30)
    if not screenshot_path.is_file() or screenshot_path.stat().st_size == 0:
        raise ProbeError(f"Screenshot was not created: {screenshot_path}")
    print(
        json.dumps(
            {
                "screenshot": str(screenshot_path),
                "window_handle": window["hwnd"],
                "process_id": window["pid"],
                "window_size": [width, height],
            }
        )
    )
    return screenshot_path


def launch(executable: Path) -> Path:
    _require_windows()
    executable = executable.resolve()
    if not executable.is_file():
        raise ProbeError(f"LibreOffice executable not found: {executable}")
    RESULTS_ROOT.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    run_dir = RESULTS_ROOT / run_id
    run_dir.mkdir()
    profile_token = f"calc-csv-import-{uuid.uuid4().hex}"
    profile_path = Path(tempfile.gettempdir()) / profile_token
    profile_path.mkdir()
    csv_path = run_dir / "input.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        csv.writer(csv_file, lineterminator="\n").writerows(CSV_ROWS)

    state: dict[str, Any] = {
        "run_id": run_id,
        "run_dir": str(run_dir.resolve()),
        "profile_path": str(profile_path.resolve()),
        "profile_token": profile_token,
        "csv_path": str(csv_path.resolve()),
        "xlsx_path": str((run_dir / "result.xlsx").resolve()),
    }
    _save_state(run_dir, state)
    profile_uri = profile_path.resolve().as_uri()
    try:
        wrapper = subprocess.Popen(
            [
                str(executable),
                "--calc",
                "--norestore",
                "--nolockcheck",
                f"-env:UserInstallation={profile_uri}",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        state["wrapper_pid"] = wrapper.pid
        _save_state(run_dir, state)

        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            processes = _owned_processes(profile_token)
            process_ids = {int(item["ProcessId"]) for item in processes}
            candidates = _window_candidates(process_ids)
            ready_windows = [
                candidate
                for candidate in candidates
                if candidate["width"] >= 900 and candidate["height"] >= 500
            ]
            if ready_windows:
                _save_state(run_dir, state)
                time.sleep(2)
                _capture_window(state, "01-calc-ready.png")
                print(json.dumps({"run_dir": str(run_dir), "csv": str(csv_path)}))
                return run_dir
            time.sleep(0.5)
        raise ProbeError("Calc did not expose a visible process-owned window within 40 seconds.")
    except Exception as launch_error:
        try:
            cleanup(run_dir, remove_state=True)
        except Exception as cleanup_error:
            raise ProbeError(
                f"Launch failed ({launch_error}); cleanup also failed "
                f"({cleanup_error}). Check the run state at {run_dir}."
            ) from launch_error
        raise


def press(run_dir: Path, chord: str) -> None:
    state = _load_state(run_dir)
    _ensure_foreground(state)
    names = [name.strip().upper() for name in chord.split("+") if name.strip()]
    if not names:
        raise ProbeError("Provide a non-empty key chord.")
    modifiers = {"CTRL": 0x11, "SHIFT": 0x10, "ALT": 0x12}
    keys = {
        "ENTER": 0x0D,
        "ESC": 0x1B,
        "TAB": 0x09,
        "SPACE": 0x20,
        "BACKSPACE": 0x08,
        "DELETE": 0x2E,
        "HOME": 0x24,
        "END": 0x23,
        "UP": 0x26,
        "DOWN": 0x28,
        "LEFT": 0x25,
        "RIGHT": 0x27,
        "F4": 0x73,
    }
    modifier_codes: list[int] = []
    for name in names[:-1]:
        if name not in modifiers:
            raise ProbeError(f"Unsupported modifier in key chord: {name}")
        modifier_codes.append(modifiers[name])
    key_name = names[-1]
    key_code = keys.get(key_name)
    if key_code is None:
        if len(key_name) == 1 and key_name.isascii() and key_name.isalnum():
            key_code = ord(key_name.upper())
        else:
            raise ProbeError(f"Unsupported key in key chord: {key_name}")

    events: list[INPUT] = []
    for code in modifier_codes:
        events.append(_key_event(code))
    events.extend((_key_event(key_code), _key_event(key_code, key_up=True)))
    for code in reversed(modifier_codes):
        events.append(_key_event(code, key_up=True))
    _send_inputs(events)
    time.sleep(0.5)


def type_text(run_dir: Path, text: str) -> None:
    state = _load_state(run_dir)
    _ensure_foreground(state)
    if "\x00" in text:
        raise ProbeError("Text input cannot contain a NUL character.")
    events: list[INPUT] = []
    for character in text:
        codepoint = ord(character)
        if codepoint > 0xFFFF:
            raise ProbeError("Non-BMP characters are not supported by this probe.")
        events.append(_key_event(codepoint, unicode=True))
        events.append(_key_event(codepoint, key_up=True, unicode=True))
    _send_inputs(events)
    time.sleep(0.3)


def click(run_dir: Path, x: int, y: int) -> None:
    state = _load_state(run_dir)
    window = _ensure_foreground(state)
    if x < 0 or y < 0 or x >= window["width"] or y >= window["height"]:
        raise ProbeError(
            f"Click point ({x}, {y}) is outside current window size "
            f"{window['width']}x{window['height']}."
        )
    if not user32.SetCursorPos(window["left"] + x, window["top"] + y):
        raise ProbeError("Windows could not position the pointer at the selected point.")
    _send_inputs([_mouse_event(0x0002), _mouse_event(0x0004)])
    time.sleep(0.5)


def capture(run_dir: Path, name: str) -> None:
    state = _load_state(run_dir)
    if Path(name).name != name or not name.lower().endswith(".png"):
        raise ProbeError("Screenshot name must be a plain filename ending in .png.")
    _capture_window(state, name)


def _column_number(reference: str) -> int:
    value = 0
    for character in reference:
        if not character.isalpha():
            break
        value = value * 26 + ord(character.upper()) - ord("A") + 1
    if value == 0:
        raise ProbeError(f"Invalid XLSX cell reference: {reference}")
    return value


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t", "n")
    if cell_type == "inlineStr":
        return "".join(
            node.text or ""
            for node in cell.findall(".//{*}t")
        )
    value_node = cell.find("{*}v")
    value = value_node.text if value_node is not None and value_node.text else ""
    if cell_type == "s":
        try:
            return shared_strings[int(value)]
        except (ValueError, IndexError) as exc:
            raise ProbeError(f"Invalid shared-string index in XLSX: {value}") from exc
    return value


def read_first_sheet(xlsx_path: Path) -> list[list[str]]:
    spreadsheet_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    document_rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    with zipfile.ZipFile(xlsx_path) as workbook:
        workbook_xml = ET.fromstring(workbook.read("xl/workbook.xml"))
        first_sheet = workbook_xml.find(f".//{{{spreadsheet_ns}}}sheet")
        if first_sheet is None:
            raise ProbeError("The workbook contains no worksheet.")
        relationship_id = first_sheet.attrib.get(f"{{{document_rel_ns}}}id")
        if not relationship_id:
            raise ProbeError("The first worksheet has no relationship ID.")

        relationships = ET.fromstring(workbook.read("xl/_rels/workbook.xml.rels"))
        relationship_target = None
        for relationship in relationships.findall(f"{{{package_rel_ns}}}Relationship"):
            if relationship.attrib.get("Id") == relationship_id:
                relationship_target = relationship.attrib.get("Target")
                break
        if not relationship_target:
            raise ProbeError("The first worksheet relationship target is missing.")
        if relationship_target.startswith("/"):
            worksheet_path = relationship_target.lstrip("/")
        else:
            worksheet_path = posixpath.normpath(
                posixpath.join("xl", relationship_target)
            )
        worksheet_xml = ET.fromstring(workbook.read(worksheet_path))

        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            shared_xml = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
            for item in shared_xml.findall(f"{{{spreadsheet_ns}}}si"):
                shared_strings.append(
                    "".join(node.text or "" for node in item.findall(".//{*}t"))
                )

        cells: dict[tuple[int, int], str] = {}
        max_row = 0
        max_column = 0
        for cell in worksheet_xml.findall(f".//{{{spreadsheet_ns}}}sheetData/{{{spreadsheet_ns}}}row/{{{spreadsheet_ns}}}c"):
            reference = cell.attrib.get("r", "")
            column = _column_number(reference)
            row_part = "".join(character for character in reference if character.isdigit())
            if not row_part:
                raise ProbeError(f"Invalid XLSX cell reference: {reference}")
            row = int(row_part)
            cells[(row, column)] = _cell_value(cell, shared_strings)
            max_row = max(max_row, row)
            max_column = max(max_column, column)

    return [
        [cells.get((row, column), "") for column in range(1, max_column + 1)]
        for row in range(1, max_row + 1)
    ]


def verify(run_dir: Path) -> dict[str, Any]:
    state = _load_state(run_dir)
    csv_path = Path(state["csv_path"])
    xlsx_path = Path(state["xlsx_path"])
    with csv_path.open(encoding="utf-8", newline="") as csv_file:
        expected = list(csv.reader(csv_file))
    actual = read_first_sheet(xlsx_path)
    passed = expected == actual
    result = {
        "passed": passed,
        "input_csv": str(csv_path),
        "saved_xlsx": str(xlsx_path),
        "expected_rows": len(expected),
        "actual_rows": len(actual),
        "expected": expected,
        "actual": actual,
    }
    (run_dir / "verification.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not passed:
        raise ProbeError("The saved workbook did not exactly match the CSV contents.")
    return result


def cleanup(
    run_dir: Path,
    *,
    remove_state: bool = True,
) -> None:
    state_file = _state_path(run_dir)
    if not state_file.is_file():
        return
    state = _load_state(run_dir)
    processes = _owned_processes(state["profile_token"])
    process_ids = {int(process["ProcessId"]) for process in processes}
    profile_token = state["profile_token"].replace("'", "''")

    for process_id in sorted(process_ids):
        try:
            command = (
                f"$c = Get-CimInstance Win32_Process -Filter 'ProcessId={process_id}'; "
                "if ($c -and $c.Name -in @('soffice.com','soffice.exe','soffice.bin') "
                f"-and $c.CommandLine -and $c.CommandLine.Contains('{profile_token}')) {{ "
                f"$p = Get-Process -Id {process_id} -ErrorAction SilentlyContinue; "
                "if ($p) { [void]$p.CloseMainWindow(); "
                "[void]$p.WaitForExit(3000); $p.Refresh(); "
                "if (-not $p.HasExited) { "
                f"Stop-Process -Id {process_id} -Force -ErrorAction SilentlyContinue "
                "} } }"
            )
            process = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    command,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if process.returncode != 0:
                raise ProbeError(
                    f"Cleanup command failed for owned PID {process_id}: "
                    f"{process.stderr.strip()}"
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ProbeError(f"Cleanup attempt for PID {process_id} failed: {exc}") from exc

    deadline = time.monotonic() + 10
    remaining = _profile_referencing_processes(state["profile_token"])
    while remaining and time.monotonic() < deadline:
        time.sleep(0.5)
        remaining = _profile_referencing_processes(state["profile_token"])
    if remaining:
        remaining_ids = sorted(int(process["ProcessId"]) for process in remaining)
        raise ProbeError(
            "Processes still reference the isolated profile after cleanup: "
            + ", ".join(map(str, remaining_ids))
        )

    profile_path = Path(state["profile_path"])
    if profile_path.exists():
        shutil.rmtree(profile_path)
    if remove_state:
        state_file.unlink(missing_ok=True)
    print(json.dumps({"cleaned_profile": str(profile_path), "closed_pids": sorted(process_ids)}))


def _run_dir_argument(value: str) -> Path:
    path = Path(value).resolve()
    try:
        path.relative_to(RESULTS_ROOT.resolve())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Run directory must be under {RESULTS_ROOT}"
        ) from exc
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    start_parser = commands.add_parser("launch", help="Create the isolated run and launch Calc.")
    start_parser.add_argument("--executable", type=Path, default=DEFAULT_EXECUTABLE)

    key_parser = commands.add_parser("key", help="Send one key or chord to the owned Calc process.")
    key_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)
    key_parser.add_argument("--chord", required=True, help="For example CTRL+O or ENTER.")

    text_parser = commands.add_parser("text", help="Type Unicode text into the owned foreground window.")
    text_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)
    text_parser.add_argument("--text", required=True)

    click_parser = commands.add_parser("click", help="Click a screenshot-relative point in the owned window.")
    click_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)
    click_parser.add_argument("--x", type=int, required=True)
    click_parser.add_argument("--y", type=int, required=True)

    capture_parser = commands.add_parser("capture", help="Capture the current owned window as PNG.")
    capture_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)
    capture_parser.add_argument("--name", required=True)

    verify_parser = commands.add_parser("verify", help="Read and compare the saved XLSX contents.")
    verify_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)

    cleanup_parser = commands.add_parser("cleanup", help="Close owned Calc processes and remove the profile.")
    cleanup_parser.add_argument("--run-dir", type=_run_dir_argument, required=True)

    args = parser.parse_args()
    try:
        if args.command == "launch":
            launch(args.executable)
        elif args.command == "key":
            press(args.run_dir, args.chord)
        elif args.command == "text":
            type_text(args.run_dir, args.text)
        elif args.command == "click":
            click(args.run_dir, args.x, args.y)
        elif args.command == "capture":
            capture(args.run_dir, args.name)
        elif args.command == "verify":
            verify(args.run_dir)
        elif args.command == "cleanup":
            cleanup(args.run_dir)
    except (OSError, ProbeError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
