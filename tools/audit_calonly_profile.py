#!/usr/bin/env python3
"""Static audit for the Nolan ZVP_PROFILE_CAL_ONLY build profile.

The audit discovers the plugin sources selected by the cal-only CMake branch,
scans every possibly-active cal-only line, checks capture-probe macro wiring,
and validates the cal-only linker version script.  It is a source-level guard,
not a replacement for compilation, ELF/ABI verification, or camera testing.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path

CAL_ONLY_DEFINES = {
    "ZVP_PROFILE_CAL_ONLY": 1,
    "ZVP_UI_CAL_ONLY": 1,
    "ZVP_ENABLE_CAPTURE_PROBE": 0,
    "ZVP_FEATURE_LUT": 0,
    "ZVP_FEATURE_PALETTE": 0,
    "ZVP_FEATURE_SOUND": 0,
    "ZVP_FEATURE_ASPECT": 0,
    "ZVP_FEATURE_HIRES": 0,
    "ZVP_FEATURE_OPEN_GATE": 0,
    "ZVP_FEATURE_CRAW": 0,
    "ZVP_FEATURE_WIFI5G": 0,
    "ZVP_FEATURE_ZOOM_REMAP": 0,
    "ZVP_FEATURE_NATIVE_MENU_TOUCH": 0,
    "ZVP_FEATURE_CAPTURE_PROBE": 0,
}

FORBIDDEN_RUNTIME = {
    "zvp_wifi5g_": "Wi-Fi initialization/poll/recovery must be absent",
    "zvp_lut_": "Nolan LUT/ISP pipeline must be absent",
    "zvp_palette_": "Nolan palette must be absent",
    "zvp_sound_": "Nolan sound must be absent",
    "zvp_aspect_": "Nolan aspect overlay must be absent",
    "zvp_hires_": "Nolan hires pipeline must be absent",
    "zvp_opengate_": "Nolan Open Gate pipeline must be absent",
    "zvp_craw_": "Nolan cRAW pipeline must be absent",
    "zvp_menu_touch_": "native menu touch must be absent",
    "zvp_capture_probe_": "capture probe must be absent",
    "zvp_runtime_sync_zoom_backup": "zoom Backup synchronization must be absent",
    "Backup_read": "cal-only must not resolve/read Backup",
    "Backup_write": "cal-only must not resolve/write Backup",
    "backupRead": "cal-only must not resolve/read mangled Backup",
    "backupWrite": "cal-only must not resolve/write mangled Backup",
    "Bkup_Read": "cal-only must not resolve/read Bkup Backup",
    "Bkup_Write": "cal-only must not resolve/write Bkup Backup",
    "BackupManager": "BackupManager mangled symbols must be absent",
    "s_backup_read": "Backup read state must be absent",
    "s_backup_write": "Backup write state must be absent",
    "plat_backup_read": "Backup read adapter must be absent",
    "plat_backup_write": "Backup write adapter must be absent",
    "ZVP_BKID_": "Backup ID definitions must be absent",
    "k_movie_bk_desc": "movie Backup descriptor table must be absent",
    "movie_read_u8": "movie Backup read helper must be absent",
    "movie_write_entry": "movie Backup write helper must be absent",
    "zvp_bridge_sync_movie_rec_preset": "movie Backup synchronization must be absent",
    "zvp_bridge_restore_movie_rec_snapshot": "movie Backup restoration must be absent",
    "zvp_recovery_restore_backup_vals": "Wi-Fi Backup restoration must be absent",
    "zvp_recovery_restore_zoom_backup_vals": "zoom Backup restoration must be absent",
    "zvp_bridge_init_lut_ops": "LUT bridge initialization must be absent",
    "zvp_bridge_init_craw_ops": "cRAW bridge initialization must be absent",
    "zvp_bridge_init_hires_ops": "hires bridge initialization must be absent",
    "zvp_bridge_init_opengate_ops": "Open Gate bridge initialization must be absent",
    "zvp_bridge_init_menu_touch_ops": "native-menu touch bridge initialization must be absent",
    "zvp_ui_toggle_palette": "palette UI toggle must be absent",
    "zvp_ui_set_lut_fine_mode": "LUT fine-mode UI setter must be absent",
    "ZVP_COLOR_SHM": "LIRO color SHM must be absent",
    "LIRO": "LIRO/ISP hook must be absent",
}

# Exact Itanium ABI spellings observed in the Nolan bridge.  The generic
# backupRead/backupWrite/Bkup_* rules above also catch future signature changes;
# these probes make version-script wildcard auditing explicit and testable.
FORBIDDEN_BACKUP_SYMBOLS = (
    "Backup_read",
    "Backup_write",
    "backupRead",
    "backupWrite",
    "Bkup_Read",
    "Bkup_Write",
    "_ZN21CmnViewModelIfWrapper10backupReadEiPv",
    "_ZN21CmnViewModelIfWrapper11backupWriteEiPKv",
    "_ZN13BackupManager9Bkup_ReadEiPv",
    "_ZN13BackupManager10Bkup_WriteEiPKv",
)

FORBIDDEN_EXPORT_PROBES = (
    "zvp_wifi5g_init",
    "zvp_lut_init",
    "zvp_palette_init",
    "zvp_sound_init",
    "zvp_aspect_init",
    "zvp_hires_init",
    "zvp_opengate_init",
    "zvp_craw_init",
    "zvp_menu_touch_init",
    "zvp_capture_probe_init",
    "zvp_runtime_sync_zoom_backup",
    "zvp_runtime_sync_palette",
    "zvp_runtime_on_exposure_osal_msg",
    "zvp_bridge_init_lut_ops",
    "zvp_bridge_init_craw_ops",
    "zvp_bridge_init_hires_ops",
    "zvp_bridge_init_opengate_ops",
    "zvp_bridge_init_menu_touch_ops",
    "zvp_bridge_sync_movie_rec_preset",
    "zvp_bridge_restore_movie_rec_snapshot",
    "zvp_recovery_restore_backup_vals",
    "zvp_recovery_restore_zoom_backup_vals",
    "zvp_ui_toggle_palette",
    "zvp_ui_set_lut_fine_mode",
    "fopen",
    "fopen64",
    "_ZN11ObjAvbbcCmn10OsalSndMsgEjPKhj",
    "_ZN14GlobalAccessor16SetObjCategoryIDEj",
    "_ZN14GlobalAccessor13RegistSwBlockEjPv",
    "_ZN3MWF5ObjIf17IssueCommandAsyncEPvPNS_6ObjMsgE",
    "_ZN17OBJAVBBCBASECLASS5VdfCh12setYUVLayoutERKN3VDF28VDF_PRM_INPUT_SET_YUV_LAYOUTE",
    *FORBIDDEN_BACKUP_SYMBOLS,
)

REQUIRED_RUNTIME = {
    "zvp_is_target_im_exe_path": "target im.elf check",
    "zvp_gate_evaluate_boot": "SD gate",
    "zvp_boot_guard_enter": "boot guard entry",
    "zvp_boot_guard_mark_healthy": "boot guard healthy mark",
    "zvp_boot_guard_disable_preload": "boot guard fuse action",
    "zvp_color_cal_boot_activate": "calibration boot activation",
    "zvp_color_cal_tick": "calibration tick",
    "zvp_color_cal_shutdown_reset": "calibration shutdown reset",
    "ZVP_MODE_DMODE_PATH": "scoped dmode path",
    "ZVP_MODE_PRELOAD_PATH": "scoped preload path",
}

REQUIRED_EXPORTED_RUNTIME = (
    "zvp_gate_evaluate_boot",
    "zvp_gate_status_str",
    "zvp_recovery_init",
    "zvp_recovery_tick",
    "zvp_recovery_trigger",
    "zvp_boot_guard_disable_preload",
    "zvp_boot_guard_enter",
    "zvp_boot_guard_mark_healthy",
    "zvp_input_init",
    "zvp_color_cal_init",
    "zvp_color_cal_tick",
    "zvp_color_cal_shutdown_reset",
    "zvp_runtime_get",
    "zvp_ui_build",
)

FORBIDDEN_UI_BUILDERS = (
    "build_lut_page(",
    "build_custom_shutter_page(",
    "build_aspect_page(",
    "build_craw_page(",
    "build_hires_page(",
    "build_opengate_page(",
    "build_settings_page(",
    "build_mini_widget(",
    "build_palette_widgets(",
    "build_lut_top_layer(",
    "build_lut_fine_layer(",
    "build_hires_modal(",
)

# Explicit fallback whitelist mirrors CMakeLists.txt.  Dynamic CMake discovery
# is preferred; this keeps the audit useful if the CMake file is temporarily
# malformed while still making the covered set visible in the report.
CAL_ONLY_FALLBACK_SOURCES = (
    "src/zvp_gate.c",
    "src/zvp_recovery.c",
    "src/zvp_input_hook.c",
    "src/zvp_color_cal.c",
    "src/zvp_font_zh18.c",
    "src/zvp_font_zh20.c",
    "src/zvp_font_zh24.c",
    "src/zvp_font_en18.c",
    "src/zvp_font_en20.c",
    "src/zvp_font_en24.c",
    "src/zvp_font_vi18.c",
    "src/zvp_font_vi20.c",
    "src/zvp_font_vi24.c",
    "src/zvp_native_bridge.c",
    "src/zvp_lvgl_port.c",
    "src/zvp_ui.c",
    "src/zvp_entry.c",
)

FORBIDDEN_CAL_ONLY_SOURCE_NAMES = {
    "zvp_wifi5g.c",
    "zvp_lut.c",
    "zvp_palette.c",
    "zvp_sound.c",
    "zvp_aspect.c",
    "zvp_hires.c",
    "zvp_opengate.c",
    "zvp_craw.c",
    "zvp_menu_touch.c",
    "zvp_capture_probe.c",
    "zvp_fopen_hook.c",
    "zvp_mtf_trampoline.S",
    "zvp_hires_trampoline.S",
}


def _and3(left: bool | None, right: bool | None) -> bool | None:
    if left is False or right is False:
        return False
    if left is True and right is True:
        return True
    return None


def _or3(left: bool | None, right: bool | None) -> bool | None:
    if left is True or right is True:
        return True
    if left is False and right is False:
        return False
    return None


def eval_condition(expr: str) -> bool | None:
    """Evaluate the small preprocessor expression subset used by Nolan.

    Unknown identifiers remain unknown instead of being guessed.  Callers scan
    both sides of unknown conditionals, which avoids false negatives.
    """

    tokens = re.findall(r"defined|&&|\|\||!|\(|\)|[A-Za-z_]\w*|\d+[uUlL]*|\S", expr)
    pos = 0

    def parse_primary() -> bool | None:
        nonlocal pos
        if pos >= len(tokens):
            return None
        token = tokens[pos]
        if token == "!":
            pos += 1
            value = parse_primary()
            return None if value is None else not value
        if token == "(":
            pos += 1
            value = parse_or()
            if pos < len(tokens) and tokens[pos] == ")":
                pos += 1
            else:
                return None
            return value
        if token == "defined":
            pos += 1
            if pos < len(tokens) and tokens[pos] == "(":
                pos += 1
                if pos >= len(tokens):
                    return None
                name = tokens[pos]
                pos += 1
                if pos >= len(tokens) or tokens[pos] != ")":
                    return None
                pos += 1
            elif pos < len(tokens):
                name = tokens[pos]
                pos += 1
            else:
                return None
            return True if name in CAL_ONLY_DEFINES else None
        pos += 1
        if re.fullmatch(r"\d+[uUlL]*", token):
            return int(re.sub(r"[uUlL]+$", "", token), 10) != 0
        if re.fullmatch(r"[A-Za-z_]\w*", token):
            value = CAL_ONLY_DEFINES.get(token)
            return None if value is None else bool(value)
        return None

    def parse_and() -> bool | None:
        nonlocal pos
        value = parse_primary()
        while pos < len(tokens) and tokens[pos] == "&&":
            pos += 1
            value = _and3(value, parse_primary())
        return value

    def parse_or() -> bool | None:
        nonlocal pos
        value = parse_and()
        while pos < len(tokens) and tokens[pos] == "||":
            pos += 1
            value = _or3(value, parse_and())
        return value

    if not tokens:
        return None
    result = parse_or()
    if pos != len(tokens):
        return None
    return result


def strip_block_comments_preserve_lines(text: str) -> str:
    chars = list(text)
    i = 0
    in_string = False
    quote = ""
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if in_string:
            if ch == "\\" and nxt:
                i += 2
                continue
            if ch == quote:
                in_string = False
            i += 1
            continue
        if ch in {'"', "'"}:
            in_string = True
            quote = ch
            i += 1
            continue
        if ch == "/" and nxt == "*":
            chars[i] = " "
            chars[i + 1] = " "
            i += 2
            while i < len(text):
                if text[i] == "*" and i + 1 < len(text) and text[i + 1] == "/":
                    chars[i] = " "
                    chars[i + 1] = " "
                    i += 2
                    break
                if text[i] != "\n":
                    chars[i] = " "
                i += 1
            continue
        i += 1
    return "".join(chars)


def active_calonly_lines(text: str) -> list[tuple[int, str]]:
    """Return lines that may be active for the cal-only profile.

    Known cal-only conditionals are evaluated exactly.  Unknown conditionals
    retain both branches so a macro miss cannot hide forbidden code.
    """

    text = strip_block_comments_preserve_lines(text)
    output: list[tuple[int, str]] = []
    # frame: [parent_possible, condition, branch_possible, branch_taken]
    stack: list[list[bool | None]] = []
    active = True
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip()
        if_match = re.match(r"#\s*if\b\s*(.+)$", stripped)
        if if_match:
            parent = active
            cond = eval_condition(if_match.group(1))
            branch = parent if cond is None else parent and cond
            stack.append([parent, cond, branch, cond])
            active = branch
            continue
        ifdef_match = re.match(r"#\s*ifdef\s+([A-Za-z_]\w*)", stripped)
        if ifdef_match:
            parent = active
            name = ifdef_match.group(1)
            cond = True if name in CAL_ONLY_DEFINES else None
            branch = parent if cond is None else parent and cond
            stack.append([parent, cond, branch, cond])
            active = branch
            continue
        ifndef_match = re.match(r"#\s*ifndef\s+([A-Za-z_]\w*)", stripped)
        if ifndef_match:
            parent = active
            name = ifndef_match.group(1)
            cond = False if name in CAL_ONLY_DEFINES else None
            branch = parent if cond is None else parent and cond
            stack.append([parent, cond, branch, cond])
            active = branch
            continue
        if re.match(r"#\s*else\b", stripped):
            if stack:
                parent, _cond, _branch, taken = stack[-1]
                branch = parent and taken is not True
                stack[-1][2] = branch
                active = branch
            continue
        elif_match = re.match(r"#\s*elif\b\s*(.+)$", stripped)
        if elif_match:
            if stack:
                parent, _old_cond, _old_branch, taken = stack[-1]
                if taken is True:
                    cond = False
                else:
                    cond = eval_condition(elif_match.group(1))
                branch = parent if cond is None else parent and cond
                stack[-1][1] = cond
                stack[-1][2] = branch
                stack[-1][3] = cond if taken is not True else True
                active = branch
            continue
        if re.match(r"#\s*endif\b", stripped):
            if stack:
                stack.pop()
                active = stack[-1][2] if stack else True
            continue
        if active:
            output.append((lineno, raw))
    if stack:
        raise ValueError("unbalanced preprocessor conditionals")
    return output


def strip_comments(line: str) -> str:
    """Remove C/C++ comments for symbol audits while preserving string literals."""

    out = []
    i = 0
    in_string = False
    quote = ""
    while i < len(line):
        ch = line[i]
        nxt = line[i + 1] if i + 1 < len(line) else ""
        if in_string:
            out.append(ch)
            if ch == "\\" and nxt:
                out.append(nxt)
                i += 2
                continue
            if ch == quote:
                in_string = False
            i += 1
            continue
        if ch in {'"', "'"}:
            in_string = True
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            break
        if ch == "/" and nxt == "*":
            end = line.find("*/", i + 2)
            if end < 0:
                break
            i = end + 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def is_function_definition(line: str, symbol: str) -> bool:
    stripped = line.lstrip()
    return bool(re.match(r"^(?:static\s+)?(?:inline\s+)?[A-Za-z_][\w\s\*]*\b" + re.escape(symbol) + r"\s*\(", stripped))


def iter_forbidden_runtime_hits(line: str) -> list[tuple[str, str]]:
    hits: dict[str, str] = {}
    for needle, reason in FORBIDDEN_RUNTIME.items():
        if needle in {
            "Backup_read", "Backup_write", "backupRead", "backupWrite", "Bkup_Read", "Bkup_Write",
            "BackupManager", "s_backup_read", "s_backup_write",
            "plat_backup_read", "plat_backup_write", "ZVP_BKID_", "k_movie_bk_desc",
            "movie_read_u8", "movie_write_entry",
        }:
            hit = needle in line
        elif needle == "LIRO":
            hit = bool(re.search(r"\bLIRO\b", line))
        elif needle == "ZVP_COLOR_SHM":
            hit = needle in line
        else:
            hit = any(
                not match.group(0).endswith("_t")
                for match in re.finditer(r"\b" + re.escape(needle) + r"[A-Za-z0-9_]*\b", line)
            )
        if hit:
            hits[needle] = reason
    return sorted(hits.items())


def scan_file(path: Path, forbidden: dict[str, str], required: dict[str, str] | None = None):
    text = path.read_text(encoding="utf-8")
    lines = active_calonly_lines(text)
    active_text = "\n".join(strip_comments(line) for _, line in lines)
    findings = []
    for lineno, raw in lines:
        line = strip_comments(raw)
        for needle, reason in iter_forbidden_runtime_hits(line):
            # The cal-only profile intentionally defines this no-op stub.
            if needle == "zvp_runtime_sync_zoom_backup" and is_function_definition(line, needle):
                continue
            findings.append({
                "file": str(path),
                "line": lineno,
                "symbol": needle,
                "reason": reason,
                "text": raw.strip(),
            })
    missing = []
    if required:
        for needle, reason in required.items():
            if needle not in active_text:
                missing.append({"symbol": needle, "reason": reason})
    return findings, missing, len(lines)


def _strip_cmake_comments(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def _cmake_call_bodies(text: str, command: str) -> list[tuple[str, str]]:
    pattern = rf"\b{re.escape(command)}\s*\(\s*([A-Za-z_]\w*)\b(.*?)\)"
    return [(match.group(1), match.group(2)) for match in re.finditer(pattern, text, re.S | re.I)]


def _cmake_tokens(body: str) -> list[str]:
    try:
        return shlex.split(body, comments=False, posix=True)
    except ValueError:
        return body.split()


def discover_calonly_sources(root: Path) -> tuple[list[Path], dict]:
    """Resolve the source list used by the cal-only zve10plugin target."""

    cmake_path = root / "CMakeLists.txt"
    metadata: dict = {
        "method": "cmake_source_list",
        "cmake_file": str(cmake_path),
        "languages": [],
        "cal_only_logic_sources": [],
        "resolved_sources": [],
        "missing_sources": [],
        "errors": [],
    }
    if not cmake_path.is_file():
        metadata["method"] = "explicit_whitelist_fallback"
        metadata["errors"].append("CMakeLists.txt is missing; used explicit cal-only whitelist")
        paths = [root / item for item in CAL_ONLY_FALLBACK_SOURCES]
    else:
        text = _strip_cmake_comments(cmake_path.read_text(encoding="utf-8"))
        set_calls = _cmake_call_bodies(text, "set")
        variables = {name: _cmake_tokens(body) for name, body in set_calls}
        cal_branch_matches = re.findall(
            r"(?ims)^\s*if\s*\(\s*ZVP_PROFILE_CAL_ONLY\s*\)(.*?)(?=^\s*else\s*\(|^\s*endif\s*\()",
            text,
        )
        cal_branch_text = "\n".join(cal_branch_matches)
        cal_variables = {name: _cmake_tokens(body) for name, body in _cmake_call_bodies(cal_branch_text, "set")}
        cal_items = variables.get("ZVP_CAL_ONLY_LOGIC_SOURCES", [])
        metadata["cal_only_logic_sources"] = cal_items
        language_values = [
            item
            for name, body in set_calls
            if name == "ZVP_FONT_LANG"
            for item in _cmake_tokens(body)
            if item in {"zh", "en", "vi"}
        ]
        metadata["languages"] = sorted(set(language_values) or {"zh", "en", "vi"})
        library_calls = [body for name, body in _cmake_call_bodies(text, "add_library") if name.lower() == "zve10plugin"]
        if not cal_items or not library_calls:
            metadata["method"] = "explicit_whitelist_fallback"
            metadata["errors"].append("CMake cal-only source list could not be resolved; used explicit cal-only whitelist")
            paths = [root / item for item in CAL_ONLY_FALLBACK_SOURCES]
        else:
            library_items = _cmake_tokens(library_calls[0])
            if library_items and library_items[0].upper() in {"SHARED", "STATIC", "MODULE", "OBJECT"}:
                library_items = library_items[1:]

            def resolve(items: list[str], depth: int = 0) -> list[str]:
                if depth > 8:
                    metadata["errors"].append("CMake source variable expansion exceeded limit")
                    return []
                resolved: list[str] = []
                for item in items:
                    if item in {"ZVP_PLUGIN_LOGIC_SOURCES", "${ZVP_PLUGIN_LOGIC_SOURCES}"}:
                        resolved.extend(cal_items)
                    elif item in {"ZVP_PLUGIN_ASM_SOURCES", "${ZVP_PLUGIN_ASM_SOURCES}"}:
                        resolved.extend(resolve(cal_variables.get("ZVP_PLUGIN_ASM_SOURCES", []), depth + 1))
                    elif item in {"ZVP_PLUGIN_EXTRA_SOURCES", "${ZVP_PLUGIN_EXTRA_SOURCES}"}:
                        resolved.extend(resolve(cal_variables.get("ZVP_PLUGIN_EXTRA_SOURCES", []), depth + 1))
                    elif item in {"ZVP_FONT_SOURCES", "${ZVP_FONT_SOURCES}"}:
                        resolved.extend(resolve(variables.get("ZVP_FONT_SOURCES", []), depth + 1))
                    elif "${ZVP_FONT_LANG}" in item:
                        resolved.extend(item.replace("${ZVP_FONT_LANG}", lang) for lang in metadata["languages"])
                    elif item.startswith("${") and item.endswith("}"):
                        name = item[2:-1]
                        resolved.extend(resolve(variables.get(name, []), depth + 1))
                    else:
                        resolved.append(item)
                return resolved

            resolved_items = resolve(library_items)
            paths = []
            for item in resolved_items:
                candidate = (root / item).resolve()
                try:
                    candidate.relative_to(root.resolve())
                except ValueError:
                    metadata["errors"].append(f"cal-only source escapes root: {item}")
                    continue
                if candidate not in paths:
                    paths.append(candidate)

    metadata["resolved_sources"] = [path.relative_to(root).as_posix() for path in paths]
    metadata["missing_sources"] = [path.relative_to(root).as_posix() for path in paths if not path.is_file()]
    if metadata["missing_sources"]:
        metadata["errors"].append("missing cal-only sources: " + ", ".join(metadata["missing_sources"]))
    for path in paths:
        if path.name in FORBIDDEN_CAL_ONLY_SOURCE_NAMES:
            metadata["errors"].append(f"forbidden cal-only source is compiled: {path.relative_to(root).as_posix()}")
    return paths, metadata


def audit_cmake_profile(root: Path) -> dict:
    findings: list[dict] = []
    cmake_path = root / "CMakeLists.txt"
    if not cmake_path.is_file():
        return {"findings": [{"severity": "error", "code": "cmake.missing", "message": "CMakeLists.txt is missing"}], "data": {}}
    text = cmake_path.read_text(encoding="utf-8")
    clean = _strip_cmake_comments(text)
    if not re.search(r"option\s*\(\s*ZVP_PROFILE_CAL_ONLY\b", clean, re.I):
        findings.append({"severity": "error", "code": "cmake.profile_option", "message": "ZVP_PROFILE_CAL_ONLY CMake option is missing"})
    if not re.search(r"if\s*\(\s*ZVP_PROFILE_CAL_ONLY\s+AND\s+ZVP_ENABLE_CAPTURE_PROBE\s*\)", clean, re.I):
        findings.append({"severity": "error", "code": "cmake.capture_guard", "message": "missing fatal guard combining cal-only and ZVP_ENABLE_CAPTURE_PROBE"})

    matches = list(re.finditer(r"(?ims)^\s*if\s*\(\s*ZVP_PROFILE_CAL_ONLY\s*\)(.*?)(?=^\s*else\s*\(|^\s*endif\s*\()", clean))
    if not matches:
        findings.append({"severity": "error", "code": "cmake.profile_branch", "message": "cal-only CMake branch is missing"})
        return {"findings": findings, "data": {}}
    branch = "\n".join(match.group(1) for match in matches)
    for macro in ("ZVP_PROFILE_CAL_ONLY=1", "ZVP_UI_CAL_ONLY=1"):
        if macro not in branch:
            findings.append({"severity": "error", "code": "cmake.profile_define", "message": f"missing cal-only define: {macro}"})
    for feature in (
        "ZVP_FEATURE_LUT",
        "ZVP_FEATURE_PALETTE",
        "ZVP_FEATURE_SOUND",
        "ZVP_FEATURE_ASPECT",
        "ZVP_FEATURE_HIRES",
        "ZVP_FEATURE_OPEN_GATE",
        "ZVP_FEATURE_CRAW",
        "ZVP_FEATURE_WIFI5G",
        "ZVP_FEATURE_ZOOM_REMAP",
        "ZVP_FEATURE_NATIVE_MENU_TOUCH",
        "ZVP_FEATURE_CAPTURE_PROBE",
    ):
        if not re.search(rf"\b{re.escape(feature)}\s*=\s*0\b", branch):
            findings.append({"severity": "error", "code": "cmake.feature_flag", "message": f"cal-only branch does not disable {feature}"})
    enable_on = re.search(
        r"(?ims)^\s*if\s*\(\s*ZVP_ENABLE_CAPTURE_PROBE\s*\)(.*?)(?=^\s*elseif\s*\(|^\s*else\s*\(|^\s*endif\s*\()",
        clean,
    )
    enable_off = re.search(
        r"(?ims)^\s*elseif\s*\(\s*NOT\s+ZVP_PROFILE_CAL_ONLY\s*\)(.*?)(?=^\s*endif\s*\()",
        clean,
    )
    enable_zero_ok = bool(
        enable_on
        and enable_off
        and re.search(r"\bZVP_ENABLE_CAPTURE_PROBE\s*=\s*1\b", enable_on.group(1))
        and re.search(r"\bZVP_ENABLE_CAPTURE_PROBE\s*=\s*0\b", enable_off.group(1))
        and re.search(r"\bZVP_ENABLE_CAPTURE_PROBE\s*=\s*0\b", branch)
    )
    if not enable_zero_ok:
        findings.append({"severity": "error", "code": "cmake.capture_probe_enable", "message": "cal-only must force ZVP_ENABLE_CAPTURE_PROBE=0 while the full profile maps the option to 1/0"})
    if not re.search(r"\bZVP_FEATURE_CAPTURE_PROBE\s*=\s*0\b", branch):
        findings.append({"severity": "error", "code": "cmake.capture_probe_feature", "message": "cal-only branch must define ZVP_FEATURE_CAPTURE_PROBE=0"})
    if "zve10plugin_calonly.ver" not in branch:
        findings.append({"severity": "error", "code": "cmake.version_script", "message": "cal-only branch does not select zve10plugin_calonly.ver"})
    selection_branches = re.findall(
        r"^\s*if\s*\(\s*ZVP_PROFILE_CAL_ONLY\s*\)(.*?)^\s*else\s*\((.*?)^\s*endif\s*\(",
        clean,
        re.M | re.S | re.I,
    )
    full_selection = next((full for cal, full in selection_branches if "ZVP_PLUGIN_VERSION_SCRIPT" in cal), "")
    if not full_selection:
        findings.append({"severity": "error", "code": "cmake.full_profile_branch", "message": "full-profile source/version-script selection branch is missing"})
    else:
        if "src/zvp_fopen_hook.c" not in full_selection or "src/zvp_capture_probe.c" not in full_selection:
            findings.append({"severity": "error", "code": "cmake.full_profile_extra_sources", "message": "full profile must retain fopen/capture-probe extra sources"})
        if "zve10plugin.ver" not in full_selection:
            findings.append({"severity": "error", "code": "cmake.full_version_script", "message": "full profile must still select zve10plugin.ver"})
    if not re.search(r"if\s*\(\s*NOT\s+ZVP_PROFILE_CAL_ONLY\s*\)", clean, re.I):
        findings.append({"severity": "error", "code": "cmake.full_capture_mapping", "message": "full profile capture-feature mapping is missing"})
    elif not (re.search(r"\bZVP_FEATURE_CAPTURE_PROBE\s*=\s*1\b", clean) and re.search(r"\bZVP_FEATURE_CAPTURE_PROBE\s*=\s*0\b", clean)):
        findings.append({"severity": "error", "code": "cmake.full_capture_mapping", "message": "full profile must map ZVP_FEATURE_CAPTURE_PROBE to the capture option"})

    _sources, discovery = discover_calonly_sources(root)
    for error in discovery.get("errors", []):
        findings.append({"severity": "error", "code": "cmake.source_discovery", "message": error})
    if "src/zvp_capture_probe.c" in discovery.get("resolved_sources", []):
        findings.append({"severity": "error", "code": "cmake.capture_probe_source", "message": "cal-only target compiles src/zvp_capture_probe.c"})

    return {
        "findings": findings,
        "data": {
            "cal_only_defines": {
                "ZVP_ENABLE_CAPTURE_PROBE": 0 if enable_zero_ok else None,
                "ZVP_FEATURE_CAPTURE_PROBE": 0 if re.search(r"\bZVP_FEATURE_CAPTURE_PROBE\s*=\s*0\b", branch) else None,
            },
            "source_discovery": discovery,
        },
    }


def parse_version_script(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    global_match = re.search(r"\bglobal\s*:(.*?)(?=\blocal\s*:|\Z)", text, re.S | re.I)
    local_match = re.search(r"\blocal\s*:(.*?)(?:\};|\Z)", text, re.S | re.I)
    global_patterns = re.findall(r"([^\s;{}]+)\s*;", global_match.group(1)) if global_match else []
    local_patterns = re.findall(r"([^\s;{}]+)\s*;", local_match.group(1)) if local_match else []
    global_patterns = [item for item in global_patterns if item not in {"extern", '"C++"', '"C"'}]
    local_patterns = [item for item in local_patterns if item not in {"extern", '"C++"', '"C"'}]
    return {
        "path": str(path),
        "global_patterns": global_patterns,
        "local_patterns": local_patterns,
        "local_wildcard": "*" in local_patterns,
    }


def audit_version_script(root: Path) -> dict:
    path = root / "cmake" / "zve10plugin_calonly.ver"
    if not path.is_file():
        return {
            "findings": [{"severity": "error", "code": "version_script.missing", "message": f"version script missing: {path}"}],
            "data": {"path": str(path)},
        }
    parsed = parse_version_script(path)
    findings: list[dict] = []
    if not parsed["global_patterns"]:
        findings.append({"severity": "error", "code": "version_script.empty_global", "message": "version script has no global export patterns"})
    if not parsed["local_wildcard"]:
        findings.append({"severity": "error", "code": "version_script.local_wildcard", "message": "version script must contain local: *; to hide non-ABI symbols"})
    for pattern in parsed["global_patterns"]:
        matched = [probe for probe in FORBIDDEN_EXPORT_PROBES if fnmatch.fnmatchcase(probe, pattern)]
        if matched:
            findings.append({
                "severity": "error",
                "code": "version_script.forbidden_export",
                "message": f"global version-script pattern exports forbidden cal-only symbols: {pattern}",
                "evidence": matched,
            })
    missing_required = [
        symbol for symbol in REQUIRED_EXPORTED_RUNTIME
        if not any(fnmatch.fnmatchcase(symbol, pattern) for pattern in parsed["global_patterns"])
    ]
    for symbol in missing_required:
        findings.append({"severity": "error", "code": "version_script.required_export", "message": f"required runtime symbol is not exported: {symbol}"})
    parsed["forbidden_export_findings"] = [item for item in findings if item["code"] == "version_script.forbidden_export"]
    parsed["missing_required_exports"] = missing_required
    return {"findings": findings, "data": parsed}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    root = args.root.resolve()
    source_paths, discovery = discover_calonly_sources(root)
    runtime_findings = []
    ui_findings = []
    preload_findings = []
    missing_required = []
    stats = {}
    active_text_parts: list[str] = []

    for path in source_paths:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        try:
            file_findings, _file_missing, count = scan_file(path, FORBIDDEN_RUNTIME, None)
            lines = active_calonly_lines(path.read_text(encoding="utf-8"))
        except Exception as exc:
            discovery["errors"].append(f"failed to scan {rel}: {exc}")
            continue
        file_ui_findings = []
        file_preload_findings = []
        for lineno, raw in lines:
            line = strip_comments(raw)
            active_text_parts.append(line)
            for needle in FORBIDDEN_UI_BUILDERS:
                symbol = needle[:-1]
                if needle in line:
                    file_ui_findings.append({
                        "file": str(path),
                        "line": lineno,
                        "symbol": needle,
                        "reason": "cal-only UI must not build non-calibration pages",
                        "text": raw.strip(),
                    })
            if "/etc/ld.so.preload" in line:
                file_preload_findings.append({"file": str(path), "line": lineno, "text": raw.strip()})
        runtime_findings.extend(file_findings)
        ui_findings.extend(file_ui_findings)
        preload_findings.extend(file_preload_findings)
        stats[rel] = {
            "active_lines": count,
            "findings": len(file_findings),
            "ui_findings": len(file_ui_findings),
            "preload_findings": len(file_preload_findings),
            "missing_required": 0,
        }

    combined_active_text = "\n".join(active_text_parts)
    for needle, reason in REQUIRED_RUNTIME.items():
        if needle not in combined_active_text:
            missing_required.append({"symbol": needle, "reason": reason})

    cmake_audit = audit_cmake_profile(root)
    version_audit = audit_version_script(root)
    structural_findings = list(cmake_audit["findings"]) + list(version_audit["findings"])
    for error in discovery["errors"]:
        structural_findings.append({"severity": "error", "code": "source.discovery", "message": error})

    report = {
        "profile": "ZVP_PROFILE_CAL_ONLY",
        "root": str(root),
        "compiled_sources": discovery["resolved_sources"],
        "source_discovery": discovery,
        "export_policy": version_audit["data"],
        "linkage_verified": False,
        "elf_symbols_checked": False,
        "runtime_forbidden_findings": runtime_findings,
        "ui_forbidden_findings": ui_findings,
        "missing_required": missing_required,
        "global_preload_findings": preload_findings,
        "cmake_audit": cmake_audit,
        "version_script_audit": version_audit,
        "structural_findings": structural_findings,
        "stats": stats,
        "ok": not runtime_findings and not ui_findings and not missing_required and not preload_findings
              and not any(item.get("severity") == "error" for item in structural_findings),
        "note": "Static source/version-script audit only; compilation, ELF/ABI verification and camera validation remain mandatory.",
    }

    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    # Keep CLI output robust on Windows consoles whose legacy codec cannot
    # encode every glyph referenced by the bundled font sources.
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
