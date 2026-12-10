# CLAUDE.md

This project's agent guide lives in **[AGENTS.md](AGENTS.md)** — read it first.
It covers setup (`scripts/setup.ps1`), the quality gates that define "done"
(`scripts/verify.ps1`), the project map, conventions, and the safety rules.

Quick reference:
- Setup: `.\scripts\setup.ps1`
- Verify everything: `.\scripts\verify.ps1` (ruff + pytest + eslint + build)
- Run: `.\scripts\dev.ps1`
- Hands-on testing on a real LAN: [docs/TESTING.md](docs/TESTING.md)

Safety: control actions are disabled unless `NETWATCH_ENABLE_CONTROL=true`, and
only for a network the operator owns. Keep all raw-NIC code in `engine/app/net/`.
