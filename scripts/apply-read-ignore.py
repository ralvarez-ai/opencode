#!/usr/bin/env python3
"""Keep the READ_IGNORE block inside OpenCode's permissions array.

    apply-read-ignore.py TARGET SOURCE            write or replace the block
    apply-read-ignore.py TARGET SOURCE --check    exit 1 if the block is missing or stale
    apply-read-ignore.py TARGET SOURCE --remove   delete the block

TARGET is the OpenCode config directory (`~/.config/opencode`) or an
opencode.json(c) file. SOURCE is a JSON array of OpenCode permission objects.
Entries sit between // READ_IGNORE_START and // READ_IGNORE_END inside the
top-level "permissions" array so foreign entries and comments are preserved.
"""

import json
import re
import shutil
import sys
import time
from pathlib import Path

START = "// READ_IGNORE_START"
END = "// READ_IGNORE_END"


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


def render(entries: list[dict]) -> str:
    lines = [f"    {START}"]
    for i, entry in enumerate(entries):
        suffix = "," if i < len(entries) - 1 else ""
        lines.append(f"    {json.dumps(entry)}{suffix}")
    lines.append(f"    {END}")
    return "\n".join(lines) + "\n"


def find_permissions_close(text: str) -> int:
    """Return index of the closing ']' for the top-level 'permissions' array, or -1."""
    m = re.search(r'"permissions"\s*:\s*\[', text)
    if not m:
        return -1
    depth = 1
    in_str = False
    esc = False
    i = m.end()
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == "/" and i + 1 < n and text[i + 1] == "/":
                nl = text.find("\n", i + 2)
                if nl < 0:
                    return -1
                i = nl + 1
                continue
            if ch == "/" and i + 1 < n and text[i + 1] == "*":
                end = text.find("*/", i + 2)
                if end < 0:
                    return -1
                i = end + 2
                continue
            if ch == '"':
                in_str = True
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1


def ensure_trailing_comma(prefix: str) -> str:
    """Add a comma after the last non-whitespace, non-comment token if needed."""
    lines = prefix.rstrip().splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        code = lines[idx].split("//", 1)[0].rstrip()
        if not code:
            continue
        if code.endswith("[") or code.endswith(","):
            return prefix
        # Insert comma at end of code portion of this line.
        comment_pos = lines[idx].find("//")
        if comment_pos >= 0:
            lines[idx] = code + "," + lines[idx][len(code):]
        else:
            lines[idx] = code + ","
        return "\n".join(lines) + "\n"
    return prefix


def remove_block(text: str, pattern: re.Pattern) -> str:
    m = pattern.search(text)
    if not m:
        return text
    before = text[:m.start()]
    after = text[m.end():]
    # Drop a trailing comma left dangling right before ']'.
    if after.lstrip().startswith("]"):
        lines = before.rstrip().splitlines()
        for idx in range(len(lines) - 1, -1, -1):
            code = lines[idx].split("//", 1)[0].rstrip()
            if not code:
                continue
            if code.endswith(","):
                stripped_code = code[:-1]
                comment_pos = lines[idx].find("//")
                if comment_pos >= 0:
                    lines[idx] = stripped_code + lines[idx][len(code):]
                else:
                    lines[idx] = stripped_code
                before = "\n".join(lines) + "\n"
            break
    return before + after


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    target, source = resolve(sys.argv[1]), Path(sys.argv[2])
    mode = sys.argv[3] if len(sys.argv) > 3 else "--apply"

    entries = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        print(f"refusing: {source} must be a JSON array", file=sys.stderr)
        return 1

    current = target.read_text(encoding="utf-8") if target.exists() else ""
    pattern = block_pattern()
    expected = render(entries)

    if mode == "--check":
        found = pattern.search(current)
        return 0 if found and found.group(0).strip() == expected.strip() else 1

    if mode == "--remove":
        updated = remove_block(current, pattern)
    elif mode == "--apply":
        if pattern.search(current):
            updated = pattern.sub(lambda _: expected, current, count=1)
        else:
            close_idx = find_permissions_close(current)
            if close_idx >= 0:
                line_start = current.rfind("\n", 0, close_idx) + 1
                prefix = ensure_trailing_comma(current[:line_start])
                updated = prefix + expected + current[line_start:]
            else:
                close_brace = current.rfind("}")
                if close_brace < 0:
                    print(f"refusing: no JSON object in {target}", file=sys.stderr)
                    return 1
                before = ensure_trailing_comma(current[:close_brace])
                block = '  "permissions": [\n' + expected + "  ]\n"
                updated = before + block + current[close_brace:]
    else:
        print(f"unknown mode {mode}", file=sys.stderr)
        return 2

    if updated == current:
        print(f"  = READ_IGNORE block unchanged in {target}")
        return 0
    if target.exists():
        shutil.copy2(target, target.with_name(f"{target.name}.bak.{time.strftime('%Y%m%d-%H%M%S')}"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(updated, encoding="utf-8")
    print(f"  ✓ READ_IGNORE block {'removed from' if mode == '--remove' else 'written to'} {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
