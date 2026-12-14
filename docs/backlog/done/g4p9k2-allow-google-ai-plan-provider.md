---
title: Allow google-ai-plan provider in model guard and cache-watch
priority: p1
section: guardrails
topics:
    - models
    - cache
    - providers
---
Added `{ "action": "provider.use", "resource": "google-ai-plan", "effect": "allow" }`
to `instructions/model-guard.jsonc` so Google AI Ultra OAuth models are exposed
alongside `opencode-go`, while keeping the default `model` and hidden `title`,
`summary`, and `compaction` agents pinned to `opencode-go/deepseek-v4.1-flash`.
Added `"google-ai-plan": { "ttl_seconds": 300 }` to `instructions/cache-watch.json`
so `plugins/cache-watch.ts` tracks the 5m prompt-cache TTL instead of falling back
to the 30m default.

Evidence: `task lint`, `task install:models install:cache-watch` (idempotent on
second run), `task check` reports `ok` for `model guard` and `cache-watch.json`,
`opencode api provider.list` returns `opencode-go` and `google-ai-plan`, and
`resolveCacheTtlSeconds("google-ai-plan", "gemini-4-hydrogen", "./instructions")`
returns `300`.
