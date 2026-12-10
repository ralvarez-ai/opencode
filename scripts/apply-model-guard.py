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

import re
import shutil
import sys
import time
from pathlib import Path

START = "// MODEL_GUARD_START"
END = "// MODEL_GUARD_END"
OWNED = ("model", "policies", "providers", "agents")
COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)


def resolve(arg: str) -> Path:
    path = Path(arg).expanduser()
    if not path.is_dir():
        return path
    for name in ("opencode.jsonc", "opencode.json"):
        if (path / name).exists():
            return path / name
    return path / "opencode.jsonc"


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
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    target, source = resolve(sys.argv[1]), Path(sys.argv[2])
    mode = sys.argv[3] if len(sys.argv) > 3 else "--apply"

    current = target.read_text() if target.exists() else ""
    pattern = block_pattern()
    stripped = pattern.sub("", current)
    expected = render(source.read_text(), is_empty_object(stripped) or not stripped.strip())

    if mode == "--check":
        found = pattern.search(current)
        return 0 if found and found.group(0).strip() == expected.strip() else 1

    if mode == "--remove":
        updated = stripped
    elif mode == "--apply":
        for key in OWNED:
            if re.search(rf'"{key}"\s*:', stripped):
                print(f"refusing: {target} already defines \"{key}\" outside the guard block;\n"
                      f"merge {source} by hand or drop that key", file=sys.stderr)
                return 1
        if pattern.search(current):
            updated = pattern.sub(lambda _: expected, current, count=1)
        else:
            brace = current.find("{")
            if brace < 0:
                print(f"refusing: no JSON object in {target}", file=sys.stderr)
                return 1
            updated = current[:brace + 1] + "\n" + expected + current[brace + 1:].lstrip("\n")
    else:
        print(f"unknown mode {mode}", file=sys.stderr)
        return 2

    if updated == current:
        print(f"  = MODEL_GUARD block unchanged in {target}")
        return 0
    if target.exists():
        shutil.copy2(target, target.with_name(f"{target.name}.bak.{time.strftime('%Y%m%d-%H%M%S')}"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated)
    print(f"  ✓ MODEL_GUARD block {'removed from' if mode == '--remove' else 'written to'} {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
