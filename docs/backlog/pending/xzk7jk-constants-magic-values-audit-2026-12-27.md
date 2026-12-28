---
title: Constants & magic values (audit 2026-12-27)
priority: p2
section: tech-debt
topics:
    - audit-2026-12-27
---
Audit 2026-12-27 — Constants & magic values.

- `scripts/apply-mcp.py:172` — `indent_block(..., 4)` plus hardcoded 4/2-space indents in f-strings at :176,:180 — extract INDENT_BLOCK/INDENT_ROOT constants.
- `scripts/apply-mcp.py:154` — `"remote"`/`"local"` type strings repeated at :154,:156,:166-168,:233 — use `Literal["remote","local"]` or a small enum.
- `scripts/apply-mcp.py:240` — bare `indent=2` (also :172) while sibling repos define `JSON_INDENT` — add JSON_INDENT constant.
- `plugins/cache-watch.ts:48` — plan names `"pro"`/`"api"` are raw literals while `DEFAULT_PLAN` is a constant — add PLAN_PRO/PLAN_API constants in `lib/plugin-common.ts`.

Source: repo-audit-2026-12-27/cluster reports
