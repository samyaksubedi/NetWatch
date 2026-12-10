# AGENTS.md — NetWatch

Machine-oriented setup and working guide for coding agents (Claude Code, etc.).
Humans: see [`README.md`](README.md). For hands-on testing: [`docs/TESTING.md`](docs/TESTING.md).

> ⚠️ **Ethics gate.** NetWatch monitors and controls devices on a LAN. Only
> ever run its control features against a network the operator **owns and is
> authorized to administer**. Never target third-party networks or devices.
> Control is disabled by default and must be explicitly armed (see below).

---

## 1. What this project is

NetWatch = two processes:

- **`engine/`** — Python 3.11 + FastAPI + Scapy. Discovers LAN devices, passively
  reads hostnames (DNS + TLS SNI), and (when armed) cuts off / throttles / blocks
  devices. Needs **Npcap** + **admin** for live capture; **WinDivert** (via
  `pydivert`) for throttle/block. Native Windows — do **not** containerize it.
- **`dashboard/`** — Next.js 16 + React 19 + Tailwind v4. Talks to the engine
  over REST + WebSocket. Falls back to demo data when the engine is unreachable,
  so UI work needs no privileges.

Full design: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Roadmap:
[`docs/PLAN.md`](docs/PLAN.md).

## 2. Prerequisites

| Tool | Version | Needed for |
|------|---------|-----------|
| Python | ≥ 3.11 | engine |
| Node | ≥ 20 | dashboard |
| npm | ≥ 10 | dashboard |
| [Npcap](https://npcap.com/) | latest | live capture (discovery/sniff/cutoff) — optional for UI work |
| [WinDivert](https://reqrypt.org/windivert.html) (bundled with `pydivert`) | — | throttle + per-domain block |
| Administrator shell | — | any live capture/control |

Detect what's present before assuming: `python --version`, `node --version`.

## 3. Setup (idempotent)

```powershell
# App-installer style: auto-installs Python 3.11 + Node LTS (winget) and Npcap
# (npcap.com), then runs setup + creates shortcuts. WinDivert ships with pydivert.
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1

# Or just the project deps (prereqs already present):
.\scripts\setup.ps1      # engine venv + deps, dashboard node_modules, env files
```

Equivalent manual steps if PowerShell is unavailable:

```bash
# engine
cd engine
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
cp .env.example .env
cd ..
# dashboard
cd dashboard
npm install
cp .env.example .env.local
```

## 4. Verify (quality gates — use as the definition of "done")

```powershell
.\scripts\verify.ps1      # runs all four gates, exits non-zero on any failure
```

Or individually:

```bash
# engine (from engine/, venv active or via .venv/Scripts/python.exe)
python -m ruff check app tests      # lint — must print "All checks passed!"
python -m pytest -q                 # tests — must be all green (no Npcap needed)

# dashboard (from dashboard/)
npm run lint                        # eslint — must print nothing (0 problems)
npm run build                       # next build — must compile + typecheck
```

**Do not consider a change complete until `verify.ps1` passes.** The engine
tests run without Npcap/admin (capture degrades gracefully); the privileged
Scapy/WinDivert paths are not unit-tested — validate those by hand per
[`docs/TESTING.md`](docs/TESTING.md).

The same four gates run in CI on every push/PR to `main`
(`.github/workflows/ci.yml`, Ubuntu). Keep them green.

## 5. Run

```powershell
.\scripts\dev.ps1                 # engine + dashboard in visible windows, no elevation (UI work)
# OR, headless one-click as Administrator:
.\scripts\Install-Shortcut.ps1    # once: creates "NetWatch" + "Stop NetWatch" desktop shortcuts
# then double-click "NetWatch" (Start-NetWatch.bat / launch.ps1): self-elevates via UAC,
# runs engine + dashboard HIDDEN (no windows), opens the browser. Single-instance,
# auto free-port. Stop with "Stop NetWatch" (Stop-NetWatch.ps1).
# Logs + PID file: %LOCALAPPDATA%\NetWatch\
```

The dashboard polls `/system/health` and shows a clear banner when the engine
is unreachable (demo mode, auto-reconnecting) or running without capture
privileges (relaunch as admin) — it recovers on its own once the engine is up.

The launchers pick free ports: if 8000/3000 are taken they move to the next
free port and wire the dashboard's `NEXT_PUBLIC_ENGINE_URL` and the engine's
`NETWATCH_DASHBOARD_ORIGIN` (CORS) to match, so a port clash never breaks them.

Manual:

```bash
# engine — run the terminal AS ADMINISTRATOR for live capture/control
cd engine && .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
# dashboard
cd dashboard && npm run dev      # http://localhost:3000
```

- API docs: `http://127.0.0.1:8000/docs` · health: `GET /system/health` · live feed: `ws://127.0.0.1:8000/ws`
- Without admin/Npcap the engine still boots; `/system/health` reports
  `capture_available: false` and the dashboard shows a demo-data banner.

## 6. Arming control (off by default)

Control actions (cutoff/throttle/block) return **403** until explicitly enabled:

```
# engine/.env
NETWATCH_ENABLE_CONTROL=true
```

Then: cutoff needs Npcap + admin; throttle/block also need WinDivert. If WinDivert
is missing, throttle/block return **501** and only cutoff works. The `self`
device and the gateway are always protected (**409**).

## 7. Project map

```
engine/app/
  main.py        app factory + lifespan (wires layers; restores ARP on shutdown)
  config.py      ONE typed settings object — all env vars (prefix NETWATCH_) live here
  api/           FastAPI routers + /ws + deps        (thin: HTTP <-> services)
  schemas/       pydantic DTOs = the wire contract the dashboard mirrors
  services/      discovery, control, sniffer, blocking (domain logic + SAFETY GATE)
  net/           arp, spoofer, sniff, forward, oui, hostname, interfaces (ONLY raw-NIC code)
  db/            async SQLAlchemy models + repositories (SQLite v1)
  core/          event bus + logging
dashboard/src/
  app/           Next App Router entry + globals.css (Tailwind v4 @theme design tokens)
  features/      composed screens (DashboardView)
  components/    ui/ primitives, device/, layout/
  hooks/         useLiveEvents (WebSocket + backoff)
  lib/           api client, utils, device-ui, mock data
  types/         TS mirror of engine schemas (keep in sync!)
```

## 8. Conventions (follow these when editing)

- **Config:** add new settings to `engine/app/config.py` only; never read env
  elsewhere. Mirror them into `engine/.env.example`.
- **Raw NIC:** all Scapy / WinDivert code stays in `engine/app/net/`. Services
  depend on these adapters, never import Scapy directly.
- **Safety first:** any new control/mutating action must go through
  `ControlService` and respect `settings.enable_control`; keep `self`/`gateway`
  protected.
- **Wire contract:** if you change a `schemas/` DTO, update the matching type in
  `dashboard/src/types/` in the same change.
- **Passive only:** never add HTTPS decryption, cert forgery, or payload
  inspection. Hostnames are reported exactly as captured — no app classification.
- **Lint:** engine = ruff (see `pyproject.toml`); dashboard = eslint. Both must
  pass. Use `StrEnum` for string enums; keep imports sorted.
- **Design system:** dashboard visuals follow
  `docs/design-system/netwatch/MASTER.md` (glassmorphism dark, status colours,
  Fira Code/Sans, Lucide icons — no emoji as icons).
- **Git:** work on a branch; never commit `.env`, `.venv/`, `node_modules/`,
  `.next/`, or `*.db`.

## 9. Gotchas

- `dashboard/AGENTS.md` is auto-generated by `next dev` — leave it; it's separate
  from this file.
- SQLAlchemy async needs `greenlet` (already pinned in `requirements.txt`).
- PowerShell 5.1 reads scripts as ANSI — keep `.ps1` files **ASCII only** (no
  em-dashes/smart quotes) or they fail to parse.
- The engine writes `engine/data/netwatch.db` on first run (gitignored).
