#!/usr/bin/env python3
"""Keep the MODEL_GUARD block inside the global OpenCode configuration.

    apply-model-guard.py TARGET SOURCE            write or replace the block
    apply-model-guard.py TARGET SOURCE --check    exit 1 if the block is missing or stale
    apply-model-guard.py TARGET SOURCE --remove   delete the block

TARGET is the OpenCode config directory (`~/.config/opencode`) or an
opencode.json(c) file. The block sits between // MODEL_GUARD_START and
// MODEL_GUARD_END, so the rest of the JSONC file (schema, plugins, MCP
servers, permissions) is left alone. The block owns the `model`, `policies`,
`providers` and `agents` keys; the script refuses to apply when one of them is
already defined outside the block instead of shadowing it.
"""

from enum import Enum
import re
import shutil
import sys
import time
from pathlib import Path

START = "// MODEL_GUARD_START"
END = "// MODEL_GUARD_END"
OWNED = ("model", "policies", "providers", "agents")
CONFIG_NAMES = ("opencode.jsonc", "opencode.json")
DEFAULT_CONFIG_NAME = CONFIG_NAMES[0]
BACKUP_STAMP_FORMAT = "%Y%m%d-%H%M%S"
COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
MIN_ARGS = 3
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


class Mode(str, Enum):
    APPLY = "--apply"
    CHECK = "--check"
    REMOVE = "--remove"


def resolve(arg: str) -> Path:
    path = Path(arg).expanduser()
    if not path.is_dir():
        return path
    for name in CONFIG_NAMES:
        if (path / name).exists():
            return path / name
    return path / DEFAULT_CONFIG_NAME


def block_pattern() -> re.Pattern:
    return re.compile(r"[ \t]*" + re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)


def is_empty_object(text: str) -> bool:
    return re.fullmatch(r"\s*\{\s*\}\s*", COMMENTS.sub("", text)) is not None


def render(source: str, empty: bool) -> str:
    body = source.strip()
    if empty:
        body = re.sub(r",\s*$", "", body)
    lines = [f"  {line}" if line.strip() else line
             for line in f"{START}\n{body}\n{END}".split("\n")]
    return "\n".join(lines) + "\n"


def main() -> int:
    if len(sys.argv) < MIN_ARGS:
        print(__doc__, file=sys.stderr)
        return EXIT_USAGE
    target, source = resolve(sys.argv[1]), Path(sys.argv[2])
    raw_mode = sys.argv[3] if len(sys.argv) > MIN_ARGS else Mode.APPLY.value
    try:
        mode = Mode(raw_mode)
    except ValueError:
        print(f"unknown mode {raw_mode}", file=sys.stderr)
        return EXIT_USAGE

    current = target.read_text() if target.exists() else ""
    pattern = block_pattern()
    stripped = pattern.sub("", current)
    expected = render(source.read_text(), is_empty_object(stripped) or not stripped.strip())

    if mode is Mode.CHECK:
        found = pattern.search(current)
        return EXIT_OK if found and found.group(0).strip() == expected.strip() else EXIT_ERROR

    if mode is Mode.REMOVE:
        updated = stripped
    else:
        for key in OWNED:
            if re.search(rf'"{key}"\s*:', stripped):
                print(f"refusing: {target} already defines \"{key}\" outside the guard block;\n"
                      f"merge {source} by hand or drop that key", file=sys.stderr)
                return EXIT_ERROR
        if pattern.search(current):
            updated = pattern.sub(lambda _: expected, current, count=1)
        else:
            brace = current.find("{")
            if brace < 0:
                print(f"refusing: no JSON object in {target}", file=sys.stderr)
                return EXIT_ERROR
            updated = current[:brace + 1] + "\n" + expected + current[brace + 1:].lstrip("\n")

    if updated == current:
        print(f"  = MODEL_GUARD block unchanged in {target}")
        return EXIT_OK
    if target.exists():
        stamp = time.strftime(BACKUP_STAMP_FORMAT)
        shutil.copy2(target, target.with_name(f"{target.name}.bak.{stamp}"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated)
    action = "removed from" if mode is Mode.REMOVE else "written to"
    print(f"  ✓ MODEL_GUARD block {action} {target}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
