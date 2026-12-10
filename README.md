<div align="center">

# NetWatch

**Local network monitor & control for your own home WiFi.**

See every device on your LAN, watch the hostnames they talk to (passively), and
cut off / throttle / block any of them — from a clean dark dashboard.

`FastAPI + Scapy engine` · `Next.js dashboard` · `WebSocket live updates`

[![CI](https://github.com/samyaksubedi/NetWatch/actions/workflows/ci.yml/badge.svg)](https://github.com/samyaksubedi/NetWatch/actions/workflows/ci.yml)

</div>

---

> ⚠️ **Use on your own network only.** NetWatch is for devices on a network you
> own and are authorized to administer. It reads only metadata already
> unencrypted on the wire (ARP, DNS, TLS SNI) — it never decrypts HTTPS, forges
> certificates, or inspects content. Control actions are **disabled by default**.

## What it does

- **Discover** — ARP-sweep the subnet; list every device with IP, MAC, vendor, hostname (reverse-DNS / NetBIOS) and role (self / router / device).
- **Watch** — passively log the hostnames each device queries (DNS + TLS SNI), shown *exactly as captured*.
- **Control** — full cutoff (ARP spoof), bandwidth throttle (token-bucket over WinDivert), and per-device domain blocking (YouTube, Instagram, custom…).
- **Live** — everything streams to the dashboard over WebSocket.

All six Plan steps are implemented end-to-end. Control is **off by default**;
arm it with `NETWATCH_ENABLE_CONTROL=true` on a network you own.

See [`docs/PLAN.md`](docs/PLAN.md) for the full feature roadmap and
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for how it's built.

## Repository layout

```
Monitor-Your-Network/
├── engine/        # Python FastAPI + Scapy packet engine (native Windows, admin)
├── dashboard/     # Next.js + Tailwind dashboard (localhost:3000)
├── docs/          # PLAN, ARCHITECTURE, TESTING, persisted design system
├── scripts/       # install · setup · verify · launch · Stop-NetWatch · Install-Shortcut · dev
├── Start-NetWatch.bat   # double-click: launch headless as admin
├── Stop-NetWatch.bat    # double-click: stop it
├── infra/         # Optional docker-compose for later (Postgres/Redis)
├── AGENTS.md      # agent/contributor setup + conventions
└── CLAUDE.md      # pointer to AGENTS.md for Claude Code
```

## Quick start

### Prerequisites
- **Python 3.11+**, **Node 20+**
- **[Npcap](https://npcap.com/)** — for live capture (discovery, sniffing, cutoff). *Optional for UI work.*
- **[WinDivert](https://reqrypt.org/windivert.html)** (bundled with the `pydivert` pip dep) — for throttle & per-domain blocking. Cutoff works without it.
- Run the engine terminal **as Administrator** for live capture/control

### Install everything (one command)

Like an app installer — auto-installs what's missing (Python 3.11, Node LTS via
winget; Npcap from npcap.com), sets the project up, and creates the shortcuts:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1 -Launch
```

It prompts for Administrator (driver install), clicks through the Npcap
installer, then launches NetWatch. *WinDivert (for throttle/block) needs no
separate download — it ships inside the `pydivert` pip package.*

### Or step-by-step (devs)

```powershell
.\scripts\setup.ps1              # engine venv + deps, dashboard npm deps, .env files
.\scripts\verify.ps1             # ruff + pytest + eslint + build (all gates)
.\scripts\Install-Shortcut.ps1   # Desktop + Start-menu shortcuts
```

### One-click launch (headless)

After setup, just **double-click the `NetWatch` desktop shortcut** (or
`Start-NetWatch.bat`). It prompts for Administrator, then runs the engine and
dashboard **hidden in the background** (no terminal windows) and opens your
browser. It's single-instance and picks free ports automatically if 8000/3000
are taken.

- **Stop:** double-click **`Stop NetWatch`** (or `Stop-NetWatch.bat`).
- **Pin it:** press Start, type `NetWatch`, right-click → *Pin to taskbar / Pin to Start*. (Windows doesn't allow apps to pin to the taskbar for you, so this one right-click is manual; the shortcut is already in your Start menu.)
- **Logs:** `%LOCALAPPDATA%\NetWatch\logs\` (engine.log, dashboard.log).
- UI-only, with visible windows and no elevation: `.\scripts\dev.ps1`.

### Manual — Engine (`engine/`)

```bash
cd engine
python -m venv .venv
.venv\Scripts\activate            # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env            # then edit as needed
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API docs live at `http://127.0.0.1:8000/docs`. Without Npcap/admin the engine
still boots — capture is reported as unavailable and control stays disabled.

### Manual — Dashboard (`dashboard/`)

```bash
cd dashboard
npm install
npm run dev                       # http://localhost:3000
```

If the engine isn't running, the dashboard shows **demo data** so you can
explore the UI immediately.

## Try it yourself (hands-on)

Walk through discovery → activity feed → cutoff → throttle → block on your own
network, stage by stage (early stages need no admin):
**→ [`docs/TESTING.md`](docs/TESTING.md).**

## For agents / contributors

Setting this up with a coding agent (or onboarding yourself)? Read
**[`AGENTS.md`](AGENTS.md)** — it has idempotent setup, the quality gates that
define "done", the project map, and the conventions to follow.

## Safety switches

| Setting | Default | Meaning |
|---|---|---|
| `NETWATCH_ENABLE_CONTROL` | `false` | Must be `true` to allow cutoff/throttle/block. |
| `NETWATCH_INTERFACE` | auto | Which NIC to bind (blank = default route). |
| `NETWATCH_SUBNET` | auto | CIDR to sweep (blank = derive from interface). |

Full list of settings: [`engine/.env.example`](engine/.env.example).

## Development

```powershell
.\scripts\verify.ps1     # run every quality gate at once
```

Or individually:

```bash
# engine — lint + tests (run without Npcap/admin)
cd engine && .venv\Scripts\activate && ruff check app tests && pytest

# dashboard — lint + build
cd dashboard && npm run lint && npm run build
```

## License

[MIT](LICENSE) © Samyak Subedi
