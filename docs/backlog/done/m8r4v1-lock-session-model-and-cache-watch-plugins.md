---
title: Lock session model and watch cache expiry via OpenCode plugins
priority: p1
section: guardrails
topics:
    - cache
    - models
    - plugins
---
Added `lib/plugin-common.ts` (installed outside `plugins/` at
`~/.config/opencode/lib/plugin-common.ts`), `plugins/model-lock.ts` (locking
each `sessionID` to its initial `providerID/modelID` and `variant`), and
`plugins/cache-watch.ts` + `instructions/cache-watch.json` (`opencode-go` 30m,
`google` 5m, `anthropic` 5m Pro / 1h Max).

Evidence: Node `--experimental-strip-types` smoke tests pass on both plugins,
`task check` reports `ok`, and `opencode debug config` loads cleanly; released
as `v0.2.1`.
