---
title: Keep Claude Haiku blocked even though its list price looks low
priority: p2
section: guardrails
topics:
    - models
    - cost
---
Claude Haiku is the one model blocked by name rather than by the $2/M output
threshold in `instructions/model-guard.jsonc`, and this item records why.

Its list price ($0.10 in / $0.50 out per million tokens) is the lowest in the
catalog and lower than the subsidised models it sits beside, which makes the
block look like an oversight. It is not: `opencode-go` subsidises the rest of
its catalog, while Claude Haiku is billed at full list price, so it is the model
that actually draws down the account at low token counts. Price per token is the
wrong metric here; who pays it is the right one.

The guard also pins the hidden `title`, `summary` and `compaction` agents to
`opencode-go/deepseek-v4.1-flash`, because those run on every session and are
how Haiku was being reached in the first place.

Evidence: `opencode models` lists no Claude entry after `task install:models`,
and `opencode debug config` shows the `provider.use` deny/allow pair.

Closes when: the plan makes Haiku subsidised, or a catalog or plan change is
re-checked and the block is either kept with a new date or dropped. A plan-only
change that leaves Haiku at full price keeps this item pending.
