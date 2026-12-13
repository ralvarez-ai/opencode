#!/usr/bin/env python3
"""Reusable marker-block manager for top-level keys inside opencode.json(c)."""

from __future__ import annotations

from enum import Enum
import re
import shutil
import sys
import time
from pathlib import Path

CONFIG_NAMES = ("opencode.jsonc", "opencode.json")
DEFAULT_CONFIG_NAME = CONFIG_NAMES[0]
BACKUP_STAMP_FORMAT = "%Y%m%d-%H%M%S"
COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


class Mode(str, Enum):
    APPLY = "--apply"
    CHECK = "--check"
    REMOVE = "--remove"


def resolve_config(arg: str) -> Path:
    path = Path(arg).expanduser()
    if not path.is_dir():
        return path
    for name in CONFIG_NAMES:
        if (path / name).exists():
            return path / name
    return path / DEFAULT_CONFIG_NAME


def block_pattern(marker: str) -> re.Pattern[str]:
    start = f"// {marker}_START"
    end = f"// {marker}_END"
    return re.compile(r"[ \t]*" + re.escape(start) + r".*?" + re.escape(end) + r"\n?", re.S)


def top_level_keys(text: str) -> set[str]:
    """Return top-level JSON object keys (brace depth 1) while skipping strings and comments."""
    keys: set[str] = set()
    i, n, depth = 0, len(text), 0
    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            i = n if nl < 0 else nl + 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif ch == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                elif text[j] == '"':
                    break
                else:
                    j += 1
            literal = text[i + 1 : j]
            k = j + 1
            while k < n and text[k] in " \t\r\n":
                k += 1
            if depth == 1 and k < n and text[k] == ":":
                keys.add(literal)
            i = j + 1
        else:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
            i += 1
    return keys


def is_empty_object(text: str) -> bool:
    return re.fullmatch(r"\s*\{\s*\}\s*", COMMENTS.sub("", text)) is not None


def render_block(source: str, marker: str, empty: bool) -> str:
    body = source.strip()
    if empty:
        body = re.sub(r",\s*$", "", body)
    lines = [
        f"  {line}" if line.strip() else line
        for line in f"// {marker}_START\n{body}\n// {marker}_END".split("\n")
    ]
    return "\n".join(lines) + "\n"


def run_jsonc_block(
    argv: list[str],
    *,
    marker: str,
    owned: tuple[str, ...],
    doc: str,
) -> int:
    min_args = 3
    if len(argv) < min_args:
        print(doc, file=sys.stderr)
        return EXIT_USAGE
    target, source = resolve_config(argv[1]), Path(argv[2])
    raw_mode = argv[3] if len(argv) > min_args else Mode.APPLY.value
    try:
        mode = Mode(raw_mode)
    except ValueError:
        print(f"unknown mode {raw_mode}", file=sys.stderr)
        return EXIT_USAGE

    current = target.read_text() if target.exists() else ""
    pattern = block_pattern(marker)
    stripped = pattern.sub("", current)
    expected = render_block(source.read_text(), marker, is_empty_object(stripped) or not stripped.strip())

    if mode is Mode.CHECK:
        found = pattern.search(current)
        return EXIT_OK if found and found.group(0).strip() == expected.strip() else EXIT_ERROR

    if mode is Mode.REMOVE:
        updated = stripped
    else:
        existing = top_level_keys(stripped)
        for key in owned:
            if key in existing:
                print(
                    f'refusing: {target} already defines "{key}" outside the {marker} block;\n'
                    f"merge {source} by hand or drop that key",
                    file=sys.stderr,
                )
                return EXIT_ERROR
        if pattern.search(current):
            updated = pattern.sub(lambda _: expected, current, count=1)
        else:
            brace = current.find("{")
            if brace < 0:
                print(f"refusing: no JSON object in {target}", file=sys.stderr)
                return EXIT_ERROR
            updated = current[: brace + 1] + "\n" + expected + current[brace + 1 :].lstrip("\n")

    if updated == current:
        print(f"  = {marker} block unchanged in {target}")
        return EXIT_OK
    if target.exists():
        stamp = time.strftime(BACKUP_STAMP_FORMAT)
        shutil.copy2(target, target.with_name(f"{target.name}.bak.{stamp}"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated)
    action = "removed from" if mode is Mode.REMOVE else "written to"
    print(f"  ✓ {marker} block {action} {target}")
    return EXIT_OK
