# Changelog

All notable changes to this repository. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `scripts/apply-mcp.py` and `task install:colab-mcp`: registers
  `mcp.servers.colab-mcp` (`uvx git+https://github.com/googlecolab/colab-mcp`)
  in `~/.config/opencode/opencode.jsonc` while preserving JSONC comment blocks,
  covered in `task check` and `task lint`.

### Changed

- `instructions/model-guard.jsonc`: allow the self-hosted `colab-qwen4` provider
  (Qwen4 on the Colab G4; the Named Tunnel URL plus the vLLM key read from
  `~/Secrets/personal/qwen4-colab/vllm-api-key` via `{file:...}`, so clients
  spawned outside the shell can initialize it) alongside `opencode-go` and
  `google-ai-plan`; default `model` and hidden agents stay on
  `opencode-go/deepseek-v4.1-flash`.
- Delegated `install:rtk` binary and `~/.config/rtk/` setup to the sibling
  `../rtk` repository (`v1.3.0`, `rtk:posthook`, trusted `filters.toml`), keeping
  only OpenCode plugin registration here.

## [0.4.0] - 2026-12-14

### Added

- `docs/backlog/done/` item (`g4p9k2`) recording `google-ai-plan` enablement in
  model guard and cache-watch.

### Changed

- `instructions/model-guard.jsonc`: allow `google-ai-plan` (Google AI Ultra
  OAuth) alongside `opencode-go` in the `provider.use` policy while keeping the
  default `model` and hidden `title`, `summary`, and `compaction` agents pinned
  to `opencode-go/deepseek-v4.1-flash`.
- `instructions/cache-watch.json`: add `google-ai-plan` with a `300`s (5m)
  prompt-cache TTL matching `google`.

## [0.3.0] - 2026-12-13

### Added

- `instructions/compaction.jsonc` and `scripts/apply-compaction.py` (sharing
  `scripts/jsonc_block.py` with `scripts/apply-model-guard.py`) writing the
  `COMPACTION` block (`auto: true`, `keep.tokens: 15000`, `buffer: 20000`) into
  `~/.config/opencode/opencode.jsonc`; wired into `task install:compaction`,
  `task check`, and `task uninstall`.
- `docs/backlog/done/` items recording the model-lock/cache-watch plugins and
  preflight compaction block.

## [0.2.1] - 2026-12-13

### Changed

- Extracted shared OpenCode plugin helpers and constants into
  `lib/plugin-common.ts` (installed to `~/.config/opencode/lib/plugin-common.ts`),
  eliminating duplicated boilerplate between `plugins/model-lock.ts` and
  `plugins/cache-watch.ts`, and unified `instructions/cache-watch.json` with
  `uses_plan`/`ttl_seconds` rules.

## [0.2.0] - 2026-12-13

### Added

- `instructions/cache-watch.json` and `plugins/cache-watch.ts` (installed by
  `task install:cache-watch` and `task install:plugins`) with provider/plan cache
  TTL constants (`opencode-go` 30m, `google` 5m, `anthropic` 5m Pro / 1h Max;
  overridable via `OPENCODE_PLAN` or `OPENCODE_CACHE_TTL_SECONDS`) blocking once
  per expired idle episode.

## [0.1.0] - 2026-12-13

### Added

- Mid-session model-lock rule in `instructions/token-discipline.md` and
  `plugins/model-lock.ts` (installed to `~/.config/opencode/plugins/model-lock.ts`
  by `task install:plugins`) locking each session to its initial
  `providerID/modelID` and variant.
- `task install` for OpenCode: the `TOKEN_DISCIPLINE` block in `~/.config/opencode/AGENTS.md`
  (subagent briefs ask for caveman-style reports), RTK v1.1.0 with its OpenCode plugin
  (`--hook-only`), CodeGraph 1.6.3 registered under `mcp.servers`, and the context-mode
  plugin. `task check` / `task verify` report each piece.
- `task check:repos` counts the git repos under `PROJECTS_ROOT` (default
  `~/Dev/active/projects`) that have a CodeGraph index and lists the ones that do not;
  `task check` reports it and counts a gap. `task index:repos` indexes the missing repos and
  adds `.codegraph/` to their `.gitignore`. CodeGraph does nothing in an unindexed repo, so
  without this a repo silently falls back to grep.
- `task install:models` writes the `MODEL_GUARD` block into `~/.config/opencode/opencode.jsonc`:
  a `provider.use` policy denies every provider except `opencode-go`,
  `providers.opencode-go.models.*.disabled` hides Claude and every model priced above $2/M
  output tokens (models.dev), and the root model plus the hidden `title`, `summary` and
  `compaction` agents are pinned to `opencode-go/deepseek-v4.1-flash`. Claude Haiku is blocked
  by name rather than by price: the rest of the catalog is subsidised, Haiku is billed at full
  list price and drains the account at any token count. `task check` reports the block as a
  gap when it is missing or stale.
- `task install:ignore` (`scripts/apply-read-ignore.py` + `instructions/read-ignore.json`)
  writes a `READ_IGNORE` marker block inside `permissions` in
  `~/.config/opencode/opencode.jsonc` denying reads of Python, Go, and TypeScript
  noise (dependencies, caches, build outputs, and lockfiles) while preserving
  foreign entries and comments. `task check` reports it, `task uninstall` removes
  it.
- `scripts/apply-model-guard.py` applies, checks and removes that JSONC block by marker; it
  backs up the config first and refuses to shadow a `model`, `policies`, `providers` or
  `agents` key defined outside the block.
- `docs/` tree following the `docs-architect` skill, pinned in the project manifest:
  `docs/README.md`, the item-layout backlog under `docs/backlog/` (`project.md`,
  `pending/`, `templates/`), and the `k3n7xq` item recording why Claude Haiku is blocked
  by name rather than by the $2/M threshold.

### Changed

- CodeGraph 1.6.2 → 1.6.3 (`CODEGRAPH_VERSION`; bumped together with the `claude` repo).
