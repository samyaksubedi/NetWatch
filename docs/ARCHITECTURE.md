# NetWatch — Architecture

NetWatch is split into two independently runnable processes so that raw-NIC
concerns stay isolated from the UI.

```
┌──────────────────────────────┐        REST (commands)        ┌───────────────────────────────┐
│   Dashboard  (dashboard/)     │  ───────────────────────────▶ │   Engine  (engine/)             │
│   Next.js · React · Tailwind  │  ◀───────────────────────────  │   FastAPI · Scapy · Npcap       │
│   localhost:3000              │        WebSocket (live feed)   │   localhost:8000 · admin        │
└──────────────────────────────┘                                └───────────────┬───────────────┘
                                                                                 │ raw NIC
                                                                                 ▼
                                                                   ARP scan / spoof / sniff / filter
                                                                                 │
                                                                                 ▼
                                                                          Home WiFi LAN
```

## Why two processes

The engine needs **raw NIC access** (Npcap) and **administrator rights**, and it
must run natively on Windows — containers can't cleanly give raw layer-2 access
on Windows. The dashboard is a normal web app with none of those needs. Keeping
them separate means the UI can be developed, built, and even deployed without
touching privileged capture code (it falls back to demo data when the engine is
unreachable).

## Engine — layered design (`engine/app/`)

Dependencies point **inward**: API → services → (net | db). Nothing low-level
knows about HTTP, and nothing above `net/` imports Scapy.

| Layer | Package | Responsibility |
|-------|---------|----------------|
| **API** | `api/` | FastAPI routers (`routes/`), WebSocket (`ws.py`), DI (`deps.py`). Thin — translates HTTP ⇄ services. |
| **Schemas** | `schemas/` | Pydantic DTOs — the wire contract the dashboard's `types/` mirrors. |
| **Services** | `services/` | Domain orchestration: `discovery`, `control`, `sniffer`, `blocking`. The safety gate lives here. |
| **Net** | `net/` | The **only** place that touches Scapy/raw NIC: `arp`, `sniff`, `forward`, `oui`, `interfaces`. Swappable/mockable. |
| **DB** | `db/` | SQLAlchemy async models + repositories. Storage details stay here. |
| **Core** | `core/` | Cross-cutting infra: the async `EventBus` and logging. |
| **Config** | `config.py` | One typed, env-driven `settings` object. Nothing else reads the environment. |

### Data flow (live updates)

```
discovery/sniffer  ──publish──▶  core.events.EventBus  ──subscribe──▶  api.ws  ──▶  dashboard
```

The event bus is an in-process async fan-out. Producers never know about
WebSocket clients, so the bus can later be swapped for Redis pub/sub (see
*Scaling* below) without changing producers or consumers.

### Safety model

- Control actions (cutoff / throttle / block) are **refused** unless
  `NETWATCH_ENABLE_CONTROL=true`. Discovery and passive sniffing are always safe
  (read-only).
- Capture is **passive only**: DNS query names + TLS SNI. No decryption, no cert
  forgery, no payload inspection. Hostnames are shown exactly as captured.
- The `self` device and the `gateway` are protected from control actions.

## Dashboard — feature-first structure (`dashboard/src/`)

| Folder | Responsibility |
|--------|----------------|
| `app/` | Next.js App Router entry, root layout (fonts), global design tokens (`globals.css`). |
| `features/dashboard/` | The composed dashboard screen (state orchestration). |
| `components/ui/` | Design-system primitives (GlassCard, Badge, Sparkline, StatusDot). |
| `components/device/` | Device card, detail panel, activity feed, icons. |
| `components/layout/` | Header / status chrome. |
| `hooks/` | `useLiveEvents` (WebSocket with backoff). |
| `lib/` | Typed `api` client, `utils`, `device-ui` helpers, demo `mock` data. |
| `types/` | TypeScript mirror of the engine schemas (single source of UI truth). |

The design system (glassmorphism dark, slate + status colours, Fira Code/Sans)
is documented in [`design-system/netwatch/MASTER.md`](./design-system/netwatch/MASTER.md)
and encoded as Tailwind v4 `@theme` tokens in `globals.css`.

## Storage

SQLite for v1 (`engine/data/netwatch.db`), via async SQLAlchemy. Tables:
`devices`, `blocked_domains`, `activity`. A device is keyed by a hash of its MAC
so it's stable across DHCP lease changes.

## Scaling path (deliberately deferred)

1. **Now:** in-process EventBus + SQLite. Single engine, single dashboard.
2. **Next:** swap EventBus for Redis pub/sub (interface already isolates it) to
   allow multiple dashboards / a separate worker.
3. **Later:** move device/activity history to Postgres (repositories isolate the
   query layer) with a retention policy on `activity`. Dockerize Postgres+Redis;
   the engine stays native for NIC access, the dashboard can containerize.

See [`PLAN.md`](./PLAN.md) for the step-by-step feature roadmap.
