# NetWatch — Local Network Monitor & Control Tool

## 1. Context

We want a NetCut-style tool for our own home WiFi, running from a Windows laptop, that can:

- See every device connected to the local network (self, gateway/router, others)
- See which **hostnames/domains** each device is currently talking to (passive DNS + SNI sniffing — no decryption, no HTTPS interception, no certs involved)
- Cut a device's internet off completely
- Throttle a device's bandwidth
- Block specific sites/services per device (YouTube, LinkedIn, custom domains, etc.)
- Control all of this from a clean web dashboard running on `localhost` (Next.js), not just a CLI

### Important constraints (by design, not bugs)
- We only ever read **metadata that is already unencrypted** on the wire: ARP tables, DNS queries, and the SNI field of the TLS handshake. We never decrypt HTTPS content, never forge certificates, never MITM the actual page content.
- We show **hostnames exactly as seen** (e.g. `googlevideo.com`, `www.youtube.com`) — no guessing "this is probably app X." If the hostname isn't resolvable to something human-readable, we show the raw domain/IP, not a guess.
- We **cannot** tell "app vs browser" apart — a domain looks the same either way. That's a real network-layer limit, not something to work around.
- If a target device uses a VPN or encrypted DNS (DoH) that we can't intercept, visibility and blocking drop out for that device — expected, not a bug to fix.
- This is for devices on our own network that we have the right to monitor/control. Not for use against devices we don't own or administer.

---

## 2. Architecture

Two separate processes:

1. **Engine (backend)** — Python, runs natively on Windows (not in Docker — needs raw NIC access via Npcap, which containers can't cleanly provide on Windows). Does all ARP scanning, spoofing, packet sniffing, and blocking logic. Exposes a local API.
2. **Dashboard (frontend)** — Next.js app on `localhost:3000`. Talks to the engine's API (REST for commands, WebSocket for live updates: new devices, live traffic feed, status changes).

```
[ Next.js dashboard : localhost:3000 ]
            |  REST + WebSocket
            v
[ FastAPI engine : localhost:8000 ]  <-- runs natively, admin rights, Npcap
            |
            v
   [ Scapy: ARP scan / spoof / sniff / filter ]
            |
            v
     [ Your home WiFi LAN ]
```

### Infra
- **Engine**: native Windows Python process (FastAPI + Scapy + Npcap). Not containerized.
- **State/storage**: SQLite file for v1 (device names, blocklists, traffic history). No Redis/Postgres needed yet.
- **Optional later**: Dockerize Postgres + Redis if we outgrow SQLite / want multi-process pub-sub. Frontend can also move into Docker once stable. Engine stays native regardless.

---

## 3. Step-by-step plan

### Step 1 — Device discovery
- ARP-sweep the local subnet to find all live IP/MAC pairs
- Identify our own device (match local interface IP) and the gateway (default route IP)
- MAC → vendor lookup (OUI database) for a friendly label (e.g. "Samsung", "Apple")
- Try NetBIOS/mDNS hostname resolution for a device name where possible
- Expose `GET /devices` returning the current list
- Background rescan loop (every N seconds) + push changes over WebSocket

**Done when:** dashboard can hit the API and list every device on the network with IP/MAC/vendor/name.

### Step 2 — Full cutoff
- ARP spoof: tell target "I'm the gateway," tell gateway "I'm the target"
- Drop all forwarded packets for that device (silent disconnect)
- `POST /devices/{id}/cutoff` (on) and `/restore` (off) — restore sends correct ARP info to heal the connection

**Done when:** toggling cutoff in the dashboard visibly disconnects a test device from the internet, and restore brings it back.

### Step 3 — Throttling
- While spoofed, forward packets through a rate-limited buffer instead of 1:1 passthrough (token-bucket style delay/drop percentage)
- `POST /devices/{id}/throttle` with a percentage (100 = normal, 0 = full cutoff)

**Done when:** a slider in the dashboard visibly slows down a test device's connection in real time.

### Step 4 — Passive visibility (hostnames only, no assumptions)
- Sniff port 53 (DNS) traffic for spoofed devices, log `device → queried hostname, timestamp`
- Parse the SNI field from TLS ClientHello packets as a fallback signal (covers cached DNS / DoH-partial cases)
- Store a rolling log per device; expose `GET /devices/{id}/activity`
- Push new hostnames to the dashboard live over WebSocket
- **No classification, no guessing what the hostname "is" — just show it exactly as captured.**

**Done when:** dashboard shows a live, scrolling feed of literal hostnames per device as they browse.

### Step 5 — Manual site blocking
- Resolve a given domain (e.g. `youtube.com`) to its current IP ranges
- Maintain a per-device blocklist of domains; when forwarding a spoofed device's packets, drop anything whose destination IP matches a blocked domain's resolved range
- `POST /devices/{id}/block` `{ domain }` and `DELETE` to unblock
- Dashboard: per-device list of blocked domains, add/remove, plus quick-toggle buttons for common ones (YouTube, LinkedIn, Instagram, TikTok) and a free-text field for any custom domain

**Done when:** blocking `youtube.com` for one device stops it from loading YouTube while everything else still works, and other devices are unaffected.

### Step 6 — Dashboard polish
- Device grid with live status (normal / throttled / cut), vendor icons, current activity chip
- Device detail panel: traffic log, block-list manager, throttle slider, cutoff switch
- Global controls: manual rescan, auto-scan interval setting
- Design pass: dark theme, smooth live updates, bandwidth sparkline graphs (recharts)

**Done when:** the whole thing looks and feels like a real product, not a debug UI.

---

## 4. Stack

| Layer | Choice |
|---|---|
| Packet engine | Python + Scapy + Npcap |
| Backend API | FastAPI (REST + WebSocket) |
| Frontend | Next.js (App Router) + Tailwind + shadcn/ui + recharts |
| Storage | SQLite (v1) |
| Optional future infra | Docker Compose for Postgres/Redis if/when we need them; frontend can also move into Docker later |

---

## 5. Open questions to confirm before building
- Confirm which network interface Scapy should bind to (laptop may have multiple — WiFi vs Ethernet vs virtual adapters)
- Confirm we're only ever testing against our own devices on our own home network
- Decide early whether SQLite is enough or we want Postgres from day one (affects Step 1 schema design)
