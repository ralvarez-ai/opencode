---
title: Register Colab MCP server (remote headless and local colab-mcp) in OpenCode
priority: p2
section: tooling
topics:
    - colab
    - mcp
---
Register Google Colab MCP access in `ralvarez-ai/opencode` (`opencode.jsonc` / `Taskfile.yml` scripts):
- Hosted headless endpoint `https://colaboratory.googleapis.com/mcp` for agent-driven GPU/TPU runs without a browser.
- Optional local browser bridge `uvx git+https://github.com/googlecolab/colab-mcp` for live `.ipynb` work.

Done when: `task install`, `task check`, and `task verify` manage the Colab MCP entry idempotently without disturbing existing servers (`rsk`, `codegraph`, `context-mode`).
