<div align="center">

# NetWatch

**Local network monitor & control for your own home WiFi.**

See every device on your LAN, watch the hostnames they talk to (passively), and
cut off / throttle / block any of them — from a clean dark dashboard.

`FastAPI + Scapy engine` · `Next.js dashboard` · `WebSocket live updates`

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
├── docs/          # Plan, architecture, persisted design system
├── scripts/       # Dev helpers
└── infra/         # Optional docker-compose for later (Postgres/Redis)
```

## Quick start

### Prerequisites
- **Python 3.11+**, **Node 20+**
- **[Npcap](https://npcap.com/)** — for live capture (discovery, sniffing, cutoff). *Optional for UI work.*
- **[WinDivert](https://reqrypt.org/windivert.html)** (bundled with the `pydivert` pip dep) — for throttle & per-domain blocking. Cutoff works without it.
- Run the engine terminal **as Administrator** for live capture/control

### 1 — Engine (`engine/`)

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

### 2 — Dashboard (`dashboard/`)

```bash
cd dashboard
npm install
npm run dev                       # http://localhost:3000
```

If the engine isn't running, the dashboard shows **demo data** so you can
explore the UI immediately.

## Safety switches

| Setting | Default | Meaning |
|---|---|---|
| `NETWATCH_ENABLE_CONTROL` | `false` | Must be `true` to allow cutoff/throttle/block. |
| `NETWATCH_INTERFACE` | auto | Which NIC to bind (blank = default route). |
| `NETWATCH_SUBNET` | auto | CIDR to sweep (blank = derive from interface). |

## Development

```bash
# engine tests (run without Npcap/admin)
cd engine && .venv\Scripts\activate && pytest

# dashboard build / lint
cd dashboard && npm run build
```

## License

[MIT](LICENSE) © Samyak Subedi
