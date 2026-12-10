# Hands-on testing guide

How to try NetWatch yourself, end to end, on **your own** home network. Work
top to bottom: each stage builds on the last, and the early ones need no admin
rights so you can get comfortable before arming anything.

> ⚠️ Only test against devices on a network you own and control. The best test
> target is a **spare phone or laptop you can pick up and watch** — not someone
> else's device. Cutting off or throttling a device really does interrupt its
> internet.

---

## Stage 0 — UI only, no privileges (5 min)

Confirms the dashboard and your toolchain work before touching the network.

```powershell
.\scripts\setup.ps1
cd dashboard
npm run dev
```

1. Open `http://localhost:3000`.
2. You should see a blue **"Engine not reachable — showing demo data"** banner,
   a grid of sample devices, status chips, and sparklines.
3. Click a device → the detail panel opens with controls, a blocklist, and a
   live-activity list. Try the rename (pencil), the throttle slider, the quick
   block buttons. In demo mode a toast says *"Demo mode — start the engine…"*.

✅ **Pass:** the dashboard renders, is interactive, and clearly labels demo data.

---

## Stage 1 — Engine up, device discovery (10 min)

Now go live. **Install [Npcap](https://npcap.com/)** first (default options are
fine; "WinPcap compatible mode" is OK).

1. Open a terminal **as Administrator** (right-click → Run as administrator).
2. Start the engine:
   ```powershell
   cd engine
   .\.venv\Scripts\Activate.ps1
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
3. Check capability:
   ```powershell
   curl http://127.0.0.1:8000/system/health
   ```
   Expect `"capture_available": true` and an `"interface"` block with your IP,
   subnet and gateway. If `capture_available` is `false`, see Troubleshooting.
4. With the dashboard still running (`npm run dev`), reload
   `http://localhost:3000`. The demo banner disappears and the header shows
   **Live**.
5. Your **real devices** populate within a scan interval (~15 s). Press
   **Rescan** to force one.

✅ **Pass:** your own laptop shows as **This device**, your router as **Router**,
and other devices appear with vendor labels / hostnames and real IP+MAC.

**What to sanity-check**
- Your phone's IP matches what the phone reports (Settings → Wi-Fi → your network).
- Vendor labels look plausible (Apple, Samsung, etc.).
- `GET http://127.0.0.1:8000/devices` returns the same list as the UI.

---

## Stage 2 — Passive activity feed (10 min)

Still read-only. Watch the hostnames a device talks to.

1. Pick your spare test device and select it in the dashboard.
2. On that device, open a site (e.g. visit `youtube.com` in a browser).
3. Within a second or two, the device's **Live activity** list shows hostnames
   like `www.youtube.com`, `googlevideo.com`, `i.ytimg.com`, tagged **DNS** or
   **SNI**.

✅ **Pass:** hostnames appear live as the device browses, shown exactly as seen.

**Notes & expected limits** (not bugs):
- You see *hostnames*, never page content — nothing is decrypted.
- A device using a VPN or encrypted DNS (DoH) will show little or nothing.
- You can't tell "app vs browser" apart — a domain looks the same either way.
- Attribution to the right device is best-effort via its ARP'd MAC.

---

## Stage 3 — Arm control, then CUT OFF (10 min)

This is the first action that changes the target's connectivity.

1. Stop the engine (Ctrl-C). Edit `engine/.env`:
   ```
   NETWATCH_ENABLE_CONTROL=true
   ```
2. Restart the engine (still as Administrator). `GET /system/health` now shows
   `"control_enabled": true`, and the header badge reads **Control armed** (red).
3. On your **spare test device**, start something visible — e.g. a YouTube video
   or a `ping -t 8.8.8.8`.
4. In the dashboard, select that device → click **Cut off**.
5. Within a couple of seconds the test device loses internet (video stalls, ping
   times out). Its card turns red / **Cut off**.
6. Click **Restore** (same button). The device's internet returns within a few
   seconds.

✅ **Pass:** cutoff interrupts exactly the targeted device, other devices keep
working, and restore heals it.

**Safety:** stopping the engine (Ctrl-C) always sends ARP-restore packets on the
way out, so a crash or exit never leaves a device stranded. If a device seems
stuck, just toggle Wi-Fi off/on on it to refresh its ARP cache.

---

## Stage 4 — Throttle (needs WinDivert) (10 min)

Throttle and per-domain block route the device's traffic through a software
forwarder, which needs **WinDivert**. It ships with the `pydivert` pip
dependency (installed by setup). If it's missing, these actions return **501**
and only cutoff works.

1. On the test device, start a speed test or a large download.
2. In the detail panel, drag the **Bandwidth** slider to ~30%.
3. The device's throughput should drop noticeably (download slows, speed-test
   number falls). The card shows **Throttled** with a progress bar at ~30%.
4. Slide back to 100% (or click Restore) → speed recovers.

✅ **Pass:** the device's speed visibly tracks the slider, in real time.

> The throttle is a byte token-bucket scaled from `NETWATCH_THROTTLE_MAX_BPS`
> (default 5 MB/s at 100%). Lower that in `engine/.env` if your baseline differs.

---

## Stage 5 — Per-device domain block (10 min)

1. With the test device selected, click the quick-block **+ youtube.com**
   (or type a domain and press +).
2. On the test device, try to load `youtube.com` → it fails / times out.
3. Load a *different* site (e.g. `wikipedia.org`) → it still works.
4. Other devices can still reach YouTube.
5. Remove the block (the × on the chip) → YouTube loads again on the test device
   shortly after (give DNS/CDN caches a moment).

✅ **Pass:** the blocked domain is unreachable only on the targeted device; other
domains and other devices are unaffected.

> CDNs rotate IPs, so a freshly-cached connection can linger briefly. Blocking
> resolves the domain to its current IPs; re-block or wait if a cached IP slips
> through.

---

## Quick API probes (optional)

```powershell
# health / capability
curl http://127.0.0.1:8000/system/health
# current devices
curl http://127.0.0.1:8000/devices
# a device's captured hostnames (use an id from /devices)
curl http://127.0.0.1:8000/devices/<id>/activity
# control returns 403 until NETWATCH_ENABLE_CONTROL=true
curl -X POST http://127.0.0.1:8000/devices/<id>/cutoff
```

Interactive API explorer: `http://127.0.0.1:8000/docs`.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `capture_available: false` | Npcap not installed, or engine not run as Administrator. Install Npcap, use an elevated terminal. |
| No devices beyond self/gateway | Wrong interface (VPN/virtual adapter chosen). Set `NETWATCH_INTERFACE` / `NETWATCH_SUBNET` in `.env`; list interfaces with `python -c "from scapy.all import conf; print(conf.ifaces)"`. |
| Throttle/block return 501 | WinDivert missing. Reinstall deps: `pip install -r requirements-dev.txt`; ensure `pydivert` imported. Cutoff still works without it. |
| Control returns 403 | `NETWATCH_ENABLE_CONTROL` is not `true`, or the engine wasn't restarted after editing `.env`. |
| Control returns 409 on a device | You targeted the `self` device or the gateway — both are protected. |
| Dashboard stuck on demo banner | Engine not running, or `NEXT_PUBLIC_ENGINE_URL` in `dashboard/.env.local` doesn't match the engine host/port. |
| A device didn't recover after a test | Toggle its Wi-Fi off/on to clear its ARP cache; the engine also restores on exit. |
| Port 8000 or 3000 already in use | The launcher (`Start-NetWatch.bat` / `dev.ps1`) detects this and picks the next free port automatically, wiring the dashboard's API URL and the engine's CORS origin to match — the window titles print the chosen URLs. If you start `uvicorn` manually and the port is taken, pass `--port <n>`. |

---

## Automated checks (no network needed)

```powershell
.\scripts\verify.ps1     # ruff + pytest (engine) + eslint + build (dashboard)
```

These cover the non-privileged logic (API wiring, the safety gate, throttle
token-bucket and block/cut policy verdicts, serialization). The live
Scapy/WinDivert behaviour is what Stages 1–5 above validate by hand.
