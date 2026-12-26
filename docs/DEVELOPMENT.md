# Development Setup

## Tools Required

Install all of these before continuing:

```bash
# Windows (winget)
winget install astral-sh.uv
winget install Git.Git
winget install Oven-sh.Bun
winget install Casey.Just

# Verify
uv --version
git --version
bun --version
just --version
```

## Setup

```bash
git clone https://github.com/sandraschi/searchstudio-mcp
cd searchstudio-mcp
uv sync --extra dev
cd webapp && bun install
```

## Common Tasks

```bash
just serve     # backend on :11226
just test      # pytest (mocked, offline)
just lint      # ruff + biome
just fmt       # autofix both
just type-check # pyright src + tsc
just ci        # full local gate (mirrors CI)
just mcpb-pack # Claude Desktop bundle
just tauri-build   # Windows installer with the bundled backend (needs Rust, Node, PowerShell 7)
just cua-nsis-test # installs, clicks through and uninstalls it (needs a desktop session)
```

`run_server.py` is the entry point of the bundled backend. Its port (11350) stands in
`webapp/src-tauri/src/backend.rs` and `scripts/cua-nsis-config.json`; the build stops if they
differ. Build problems and their fixes are recorded in [BUILD_LOG.md](../BUILD_LOG.md).

## Code Standards

- Fleet standards: `mcp-central-docs/standards/` (tool design, webapp SOTA, packaging).
- ASCII-only prose (no em dashes). 5 files max per commit.
- Providers: one module each, `(hits, receipt)` contract, keyword-callable `(query, limit=...)`.
- Tests mock the network; live verification is manual and documented in commit messages.

## Declared doubles

- `tests/`: httpx/monkeypatched fixtures only, named per test. No live network in CI.
- Tavily stub without key is product behavior (declared in receipts), not a test double.
