---
title: Duplication -> reusable functions (audit 2026-12-27)
priority: p2
section: tech-debt
topics:
    - audit-2026-12-27
---
Audit 2026-12-27 — Duplication -> reusable functions.

- `scripts/apply-mcp.py:45` + `scripts/apply-mcp.py:81` + `scripts/jsonc_block.py:44` + `scripts/apply-read-ignore.py:67` — four hand-rolled JSONC char scanners (string-skip + `//`/`/* */` skip) in one repo — extract one shared scanner module.
- `scripts/apply-mcp.py:246` / `scripts/apply-read-ignore.py:204` / `scripts/jsonc_block.py:149` / `scripts/apply-block.py:65` — identical `time.strftime(BACKUP_STAMP_FORMAT)` + `shutil.copy2(...bak.<stamp>)` — extract `backup_file()` (model exists at antigravity/scripts/apply-hooks.py:57).
- `scripts/apply-mcp.py:35` / `scripts/jsonc_block.py:28` / `scripts/apply-read-ignore.py:44` — three copies of the CONFIG_NAMES dir-walk resolver — share one `resolve_config`.
- `scripts/apply-block.py:28` / `scripts/apply-read-ignore.py:38` / `scripts/jsonc_block.py:22` — identical Mode(APPLY/CHECK/REMOVE) enum + argv mode parsing + "unknown mode" handling — share one CLI-mode helper.
- `plugins/cache-watch.ts:119,127,133` — `writeFileSync(stateFile, ...)` three times; `plugins/model-lock.ts:23-33` repeats the read-state/catch/mkdir/write pattern of `cache-watch.ts:110-121` — add readState/writeState helpers to `lib/plugin-common.ts`.

Source: repo-audit-2026-12-27/cluster reports
