# NetWatch Engine

The packet engine: FastAPI API + Scapy capture/control. Runs natively on
Windows with Npcap and administrator rights.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt       # or requirements-dev.txt for tooling
copy .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Interactive API docs: `http://127.0.0.1:8000/docs`
- WebSocket live feed: `ws://127.0.0.1:8000/ws`

## Layout

```
app/
├── main.py          # app factory + lifespan (wires everything)
├── config.py        # typed settings (env-driven)
├── api/             # routers, websocket, deps
├── schemas/         # pydantic DTOs (wire contract)
├── services/        # discovery, control, sniffer, blocking (domain logic + safety gate)
├── net/             # Scapy adapters — the only raw-NIC code (arp, sniff, forward, oui)
├── db/              # async SQLAlchemy models + repositories
└── core/            # event bus, logging
tests/               # smoke tests (pass without Npcap/admin)
```

See [`../docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md) for the full design.

## Notes

- **Control is disabled by default** (`NETWATCH_ENABLE_CONTROL=false`). Discovery
  and sniffing are read-only and always safe.
- Capture degrades gracefully: without Npcap the engine boots and reports
  `capture_available: false` on `/system/health`.
