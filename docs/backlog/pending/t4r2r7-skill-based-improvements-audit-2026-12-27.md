---
title: Skill-based improvements (audit 2026-12-27)
priority: p2
section: tech-debt
topics:
    - audit-2026-12-27
---
Audit 2026-12-27 — Skill-based improvements.

- `scripts/apply-mcp.py:217,226` — `assert expected is not None` as control flow (stripped under `python -O`) — replace with explicit guard/raise.
- `scripts/apply-mcp.py:81-142` — `find_object_span` ~60 lines, nesting depth 5+ (logic-cleaner: max 2) — extract string-skip and brace-scan helpers.
- `scripts/apply-read-ignore.py:111-127` + `:130-152` — `ensure_trailing_comma` and `remove_block` duplicate the backwards line-walk/`//`-split logic — extract one `last_code_line()` helper.
- `scripts/apply-block.py:58-59` — dense ternary chain `(current.rstrip... if pattern.search(...) else ...)` — split into plain if/else.
- `lib/plugin-common.ts:35` — `parsePromptEvent(event: any)` takes `any` at the plugin boundary — define a minimal PromptEvent type.

Source: repo-audit-2026-12-27/cluster reports
