---
title: Missing models/types (audit 2026-12-27)
priority: p2
section: tech-debt
topics:
    - audit-2026-12-27
---
Audit 2026-12-27 — Missing models/types.

- `scripts/apply-mcp.py:152` — `build_expected` returns a raw dict (`type`/`url`/`command`/`disabled`/`codemode`) indexed by string keys in `matches`/`update_raw_jsonc` — define a `McpServerEntry` dataclass/TypedDict.
- `scripts/apply-read-ignore.py:58` — `render(entries: list[dict])` passes untyped permission dicts from JSON file to renderer — TypedDict at the boundary.

Source: repo-audit-2026-12-27/cluster reports
