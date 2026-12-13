---
title: Configure preflight compaction block in opencode.jsonc
priority: p1
section: guardrails
topics:
    - compaction
    - config
---
Added `instructions/compaction.jsonc` (`auto: true`, `keep.tokens: 15000`,
`buffer: 20000`) and extracted `scripts/jsonc_block.py` (with brace-depth
top-level key scanning so nested keys like `agents.compaction` do not collide),
shared by `scripts/apply-compaction.py` and `scripts/apply-model-guard.py`.

Evidence: `task install:compaction check` reports `compaction ok`, and
`opencode debug config` includes `compaction` in the user config layer.
