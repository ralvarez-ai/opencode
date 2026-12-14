# opencode

Setup for OpenCode on this machine: the token tools and the global instructions,
applied idempotently by `task install`. The Claude Code counterpart is the sibling
`claude` repository; both install the same tool versions.

## What it applies

| Piece | Source | Destination |
|---|---|---|
| Instructions block | `instructions/token-discipline.md` | `~/.config/opencode/AGENTS.md` (marked block `TOKEN_DISCIPLINE`) |
| Model guard | `instructions/model-guard.jsonc` | `~/.config/opencode/opencode.jsonc` (marked block `MODEL_GUARD`) |
| Compaction | `instructions/compaction.jsonc` | `~/.config/opencode/opencode.jsonc` (marked block `COMPACTION`) |
| Model lock plugin | `plugins/model-lock.ts` | `~/.config/opencode/plugins/model-lock.ts` |
| Cache watch config | `instructions/cache-watch.json` | `~/.config/opencode/cache-watch.json` |
| Cache watch plugin | `plugins/cache-watch.ts` | `~/.config/opencode/plugins/cache-watch.ts` |
| RTK | `task install:rtk` | delegates core binary + `~/.config/rtk/` to `../rtk` and installs `~/.config/opencode/plugins/rtk.ts` |
| CodeGraph | `task install:codegraph` | npm global + `mcp.servers.codegraph` in `opencode.jsonc`; `task index:repos` indexes every repo |
| context-mode | `task install:context-mode` | `plugins` in `opencode.jsonc` |
| Colab MCP | `task install:colab-mcp` | `mcp.servers.colab-mcp` (`uvx git+https://github.com/googlecolab/colab-mcp`) in `opencode.jsonc` |

```bash
task              # list the tasks
task check        # what is applied and what is missing (read-only)
task install      # apply everything
task index:repos  # CodeGraph-index every active repo under PROJECTS_ROOT
task uninstall    # remove the instructions block
```

## Notes

- **RTK** runs with `--hook-only`, so no `RTK.md` joins the always-loaded instructions.
  `rtk init --opencode` also (re)applies the Claude Code hook; RTK has no OpenCode-only mode.
  Savings: `rtk gain`.
- **CodeGraph** only acts in repos that have an index: run `codegraph init` in a repo and
  add `.codegraph/` to its `.gitignore`. `task index:repos` does both for every git repo
  under `PROJECTS_ROOT` (default `~/Dev/active/projects`) and skips the ones already
  indexed; `task check` reports the fleet-wide coverage, so a repo that was never indexed
  shows up instead of silently falling back to grep. Telemetry is on by default:
  `codegraph telemetry off` disables it.
- **context-mode** loads its `ctx_*` tools and routing hooks. Measure what it injects
  before trusting it on long sessions (the `claude` repo has the audit).
- **Colab MCP** (`task install:colab-mcp`) registers `mcp.servers.colab-mcp`
  (`uvx git+https://github.com/googlecolab/colab-mcp`) inside `opencode.jsonc`
  via `scripts/apply-mcp.py`, preserving all `// *_START` JSONC comment blocks
  for browser `.ipynb` workflows; use `colab` CLI (`colab run` / `colab exec`)
  for headless GPU jobs.
- **Model guard** keeps spend on `opencode-go` and the included `google-ai-plan` (Google AI
  Ultra OAuth): a `provider.use` policy denies every other provider (this is V2's
  replacement for `enabled_providers`/`disabled_providers`),
  `providers.opencode-go.models.*.disabled` hides Claude and every model above $2/M output
  tokens, and the root `model` plus the hidden `title`, `summary` and `compaction` agents are
  pinned to `opencode-go/deepseek-v4.1-flash`. Claude is the exception to that threshold:
  opencode-go subsidises the rest of the catalog, Haiku is billed at full list price, so it
  drains the account at any token count. Edit `instructions/model-guard.jsonc` to change
  the list, then `task install:models`. The block owns `model`, `policies`, `providers` and
  `agents`; the script refuses to apply if one of them already exists outside the block.
- **Model lock plugin** (`plugins/model-lock.ts`): locks each session ID to its
  initial `providerID/modelID` (and thinking `variant`) on the first prompt so
  mid-session switches are blocked instead of busting the prompt prefix cache.
- **Compaction** (`instructions/compaction.jsonc`): enables automatic preflight
  compaction (`auto: true`, `keep.tokens: 15000`, `buffer: 20000`) in
  `opencode.jsonc` using the `compaction` agent pinned by `MODEL_GUARD`.
- **Cache watch plugin** (`plugins/cache-watch.ts` + `instructions/cache-watch.json`):
  predicts prompt-cache expiry per provider/plan TTL (`opencode-go` 30m,
  `google` / `google-ai-plan` 5m, `anthropic` 5m Pro / 1h Max; overridable via
  `OPENCODE_PLAN` or `OPENCODE_CACHE_TTL_SECONDS`) and blocks once per expired
  idle episode so you can `/clear` or resend deliberately.
- **`opencode mcp list`** in 2.1.x does not show servers under `mcp.servers`; check with
  `opencode debug config`, or ask the agent to list its tools.
- The built-in `explore` subagent is left as it is: an override replaces its prompt.
  The instructions block asks the main agent to request terse reports instead.

## Removing the tools

`rtk init -g --opencode --uninstall`, `opencode plugin remove context-mode`, and delete
`mcp.servers.codegraph` from `opencode.jsonc`. `task uninstall` removes the `AGENTS.md`
block and the model guard block.
