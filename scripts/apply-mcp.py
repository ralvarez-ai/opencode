#!/usr/bin/env python3
"""Manage one MCP server entry inside OpenCode's opencode.json(c) under mcp.servers.

    apply-mcp.py TARGET NAME -- COMMAND [ARGS...]
    apply-mcp.py TARGET NAME --url URL
    apply-mcp.py TARGET NAME --check (-- COMMAND [ARGS...] | --url URL)
    apply-mcp.py TARGET NAME --remove

TARGET is the OpenCode config directory (`~/.config/opencode`) or an
opencode.json(c) file. Preserves all JSONC comments (such as // *_START marker
blocks) and foreign keys outside `mcp.servers`, and backs up before writing.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path
from typing import NotRequired, TypedDict


class McpServerEntry(TypedDict):
    """One entry under mcp.servers: remote (url) or local (command)."""

    type: str
    url: NotRequired[str]
    command: NotRequired[list[str]]
    disabled: NotRequired[bool]
    codemode: NotRequired[bool]


CONFIG_NAMES = ("opencode.jsonc", "opencode.json")
DEFAULT_CONFIG_NAME = CONFIG_NAMES[0]
MCP_KEY = "mcp"
SERVERS_KEY = "servers"
BACKUP_STAMP_FORMAT = "%Y%m%d-%H%M%S"
ENCODING = "utf-8"
EXIT_OK = 0
EXIT_DIFF = 1


def resolve_config(arg: str) -> Path:
    path = Path(arg).expanduser()
    if not path.is_dir():
        return path
    for name in CONFIG_NAMES:
        if (path / name).exists():
            return path / name
    return path / DEFAULT_CONFIG_NAME


def strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments outside strings plus trailing commas."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                elif text[j] == '"':
                    break
                else:
                    j += 1
            out.append(text[i : j + 1])
            i = j + 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i + 2)
            i = n if nl < 0 else nl
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        else:
            out.append(ch)
            i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def load_jsonc(path: Path) -> dict:
    if not path.exists():
        return {}
    raw = path.read_text(encoding=ENCODING).strip()
    return json.loads(strip_jsonc(raw)) if raw else {}


def find_object_span(text: str, key: str, start: int = 0, end: int | None = None) -> tuple[int, int] | None:
    """Find the { ... } span (inclusive start, exclusive end) for a named object key."""
    region = text[:end] if end is not None else text
    i, n = start, len(region)
    while i < n:
        ch = region[i]
        if ch == "/" and i + 1 < n and region[i + 1] == "/":
            nl = region.find("\n", i + 2)
            i = n if nl < 0 else nl + 1
        elif ch == "/" and i + 1 < n and region[i + 1] == "*":
            close = region.find("*/", i + 2)
            i = n if close < 0 else close + 2
        elif ch == '"':
            j = i + 1
            while j < n:
                if region[j] == "\\":
                    j += 2
                elif region[j] == '"':
                    break
                else:
                    j += 1
            literal = region[i + 1 : j]
            k = j + 1
            while k < n and region[k] in " \t\r\n":
                k += 1
            if literal == key and k < n and region[k] == ":":
                k += 1
                while k < n and region[k] in " \t\r\n":
                    k += 1
                if k < n and region[k] == "{":
                    brace_start = k
                    depth = 1
                    pos = k + 1
                    while pos < n and depth > 0:
                        c = region[pos]
                        if c == '"':
                            pos += 1
                            while pos < n:
                                if region[pos] == "\\":
                                    pos += 2
                                elif region[pos] == '"':
                                    break
                                else:
                                    pos += 1
                        elif c == "/" and pos + 1 < n and region[pos + 1] == "/":
                            nl = region.find("\n", pos + 2)
                            pos = n if nl < 0 else nl
                        elif c == "/" and pos + 1 < n and region[pos + 1] == "*":
                            close = region.find("*/", pos + 2)
                            pos = n if close < 0 else close + 1
                        elif c == "{":
                            depth += 1
                        elif c == "}":
                            depth -= 1
                            if depth == 0:
                                return brace_start, pos + 1
                        pos += 1
            i = j + 1
        else:
            i += 1
    return None


def indent_block(rendered: str, spaces: int) -> str:
    pad = " " * spaces
    lines = rendered.splitlines()
    if len(lines) <= 1:
        return rendered
    return "\n".join([lines[0]] + [pad + line if line else line for line in lines[1:]])


def build_expected(args: argparse.Namespace) -> McpServerEntry:
    if args.url:
        return {"type": "remote", "url": args.url}
    return {
        "type": "local",
        "command": list(args.cmd),
        "disabled": False,
        "codemode": False,
    }


def matches(current: object, expected: McpServerEntry) -> bool:
    if not isinstance(current, dict):
        return False
    if expected["type"] == "remote":
        return current.get("type") == "remote" and current.get("url") == expected["url"]
    return current.get("type") == "local" and current.get("command") == expected["command"]


def update_raw_jsonc(raw: str, servers: dict) -> str:
    servers_rendered = indent_block(json.dumps(servers, indent=2, ensure_ascii=False), 4)
    mcp_span = find_object_span(raw, MCP_KEY)
    if mcp_span is not None:
        servers_span = find_object_span(raw, SERVERS_KEY, mcp_span[0] + 1, mcp_span[1] - 1)
        if servers_span is not None:
            return raw[: servers_span[0]] + servers_rendered + raw[servers_span[1] :]
        close_idx = mcp_span[1] - 1
        before = raw[:close_idx].rstrip()
        comma = "" if before.endswith("{") or before.endswith(",") else ","
        insert = f'\n    "servers": {servers_rendered}\n  '
        return before + comma + insert + raw[close_idx:]

    root_close = raw.rfind("}")
    if root_close < 0:
        raise ValueError("could not find root JSON object")
    before = raw[:root_close].rstrip()
    comma = "" if before.endswith("{") or before.endswith(",") else ","
    insert = f'\n  "mcp": {{\n    "servers": {servers_rendered}\n  }}\n'
    return before + comma + insert + raw[root_close:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="OpenCode config dir or opencode.json(c) path")
    parser.add_argument("name", help="MCP server key under mcp.servers")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="exit 1 if missing or stale")
    group.add_argument("--remove", action="store_true", help="remove the server entry")
    parser.add_argument("--url", help="URL for a remote MCP server")
    parser.add_argument("cmd", nargs="*", help="command and args (after --)")
    args = parser.parse_args()

    if not args.remove:
        if args.url and args.cmd:
            parser.error("pass either --url or COMMAND, not both")
        if args.url is None and not args.cmd:
            parser.error("COMMAND or --url is required unless --remove is specified")

    target = resolve_config(args.target)
    data = load_jsonc(target)
    mcp = data.get(MCP_KEY) if isinstance(data.get(MCP_KEY), dict) else {}
    servers = dict(mcp.get(SERVERS_KEY)) if isinstance(mcp.get(SERVERS_KEY), dict) else {}
    expected = None if args.remove else build_expected(args)

    if args.check:
        assert expected is not None
        return EXIT_OK if matches(servers.get(args.name), expected) else EXIT_DIFF

    if args.remove:
        if args.name not in servers:
            print(f"  = {args.name} MCP absent from {target}")
            return EXIT_OK
        servers.pop(args.name, None)
    else:
        assert expected is not None
        current = servers.get(args.name)
        if matches(current, expected):
            print(f"  = {args.name} MCP unchanged in {target}")
            return EXIT_OK
        entry = dict(current) if isinstance(current, dict) else {}
        entry.update(expected)
        if expected["type"] == "remote":
            entry.pop("command", None)
        else:
            entry.pop("url", None)
        servers[args.name] = entry

    if not target.exists() or not target.read_text(encoding=ENCODING).strip():
        rendered = json.dumps({MCP_KEY: {SERVERS_KEY: servers}}, indent=2, ensure_ascii=False) + "\n"
    else:
        raw = target.read_text(encoding=ENCODING)
        rendered = update_raw_jsonc(raw, servers)

    if target.exists() and target.stat().st_size > 0:
        stamp = time.strftime(BACKUP_STAMP_FORMAT)
        shutil.copy2(target, target.with_name(f"{target.name}.bak.{stamp}"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding=ENCODING)
    print(f"  ✓ {args.name} MCP {'removed from' if args.remove else 'written to'} {target}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
