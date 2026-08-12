# Radiation Detector Platform

Real-time harmful-radiation monitoring platform: devices stream CPM readings over HTTP, the backend stores them in InfluxDB, converts to dose rate (µSv/h) with dead-time correction, evaluates alert rules, and pushes updates to a live dashboard over WebSocket.

## Architecture

```
[Geiger/detector devices] --HTTP POST /api/v1/readings--> [FastAPI backend] --write--> [InfluxDB]
                                                              |
                                                              |--broadcast (WS /api/v1/readings/live)--> [React dashboard]
                                                              |--alert engine--> [events + WS alerts]
```

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

Default login: `admin` / `admin123` (register via `/api/v1/auth/register` first).

## Quick start (local dev)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
export INFLUX_URL=http://localhost:8086 INFLUX_TOKEN=... INFLUX_ORG=radiation-org INFLUX_BUCKET=readings
uvicorn main:app --reload --port 8000
```

Run InfluxDB locally if not using compose: `docker run -d --name influx -p 8086:8086 -e INFLUXDB_DB=readings -e INFLUXDB_ADMIN_USER=admin -e INFLUXDB_ADMIN_PASSWORD=admin influxdb:1.8`

Frontend dev (Vite proxies /api to :8000):

```bash
cd frontend
npm install
npm run dev
```

## Device payload

Devices authenticate with their device ID as username and the same ID as password (Basic auth), or unauthenticated via the open ingest endpoint.

```json
{
  "device_id": "geiger-001",
  "cpm": 45,
  "energy_kev": 662,
  "lat": 30.0444,
  "lon": 31.2357,
  "battery_pct": 92
}
```

```bash
curl -s -X POST http://localhost:8000/api/v1/readings \
  -H "Content-Type: application/json" \
  -d '{"device_id":"geiger-001","cpm":45}'
```

Optional batch endpoint: POST `/api/v1/readings/batch` with `{"device_id": "...", "readings": [{...}]}`.

## WebSocket live feed

```js
const ws = new WebSocket("ws://localhost:8000/api/v1/readings/live");
ws.onmessage = (e) => console.log(JSON.parse(e.data));
// {type:"reading", data:{device_id, cpm, usv_per_hour, timestamp, ...}}
// {type:"alert", data:{...}}
```

## API overview

| Method | Path | Purpose |
|---|---|---|
| POST | /api/v1/auth/register | Register user |
| POST | /api/v1/auth/login | Login (OAuth2 form), returns JWT |
| GET | /api/v1/devices | List devices |
| POST | /api/v1/devices/register | Register a detector |
| POST | /api/v1/readings | Ingest a reading |
| POST | /api/v1/readings/batch | Ingest many readings |
| GET | /api/v1/readings?limit=&start=&device_id= | Query readings |
| WS | /api/v1/readings/live | Live stream |
| GET/POST | /api/v1/alerts/rules | List/create alert rules |
| GET | /api/v1/alerts/events | List alert events |
| POST | /api/v1/alerts/events/{id}/ack | Acknowledge event |
| GET | /api/v1/reports/summary | Period summary (avg CPM, total dose) |
| GET | /api/v1/reports/export.csv | CSV export |

## Radiation math

- CPM → µSv/h using the detector conversion factor (`DEFAULT_CPM_TO_USV_FACTOR = 0.0057` for SBM-20/J305 GM tubes calibrated vs Cs-137; per-device factor override supported, see `TUBE_CONVERSION_FACTORS` in `backend/app/radiation.py` for SBM-19/LND-712/M4011 values).
- Dead-time correction applied for high count rates (`DEAD_TIME_US = 190` per SBM-20 datasheet; LND-712 is 90 µs).
- Total dose accumulated server-side per device.
- Severity bands aligned to IAEA operational intervention levels: <0.5 safe (background), 0.5–1 elevated (OIL3 = 1 µSv/h), 1–100 high (OIL2 = 100 µSv/h safety perimeter), ≥100 extreme.
- Isotope identification via `identify_isotopes()` — matches measured energies (keV) against the IAEA XGAMMA / PDG reference library.

## Calibration references (reliable sources)

| Topic | Source |
|---|---|
| SBM-20 CPM→µSv/h conversion derivation | iot-devices.com.ua — "How to calculate the conversion factor for Geiger tube SBM20" (technical note + datasheets) |
| GM tube conversion-factor tables | blinkyslab.co.uk — "Geiger Muller Tube Conversion Factors"; DIYGeiger (sites.google.com/site/diygeigercounter) |
| Background dose rates | UNSCEAR radiation FAQ; IAEA Bulletin 31-2 (world average ~2.4 mSv/yr; external gamma 0.06–0.2 µSv/h) |
| Protective action levels | IAEA EPR-NPP-OILs-2017 "Operational Intervention Levels for Reactor Emergencies" (OIL1=1000, OIL2=100, OIL3=1 µSv/h); IAEA TECDOC-1162 (safety perimeter 100 µSv/h); US EPA 2017 PAG Manual |
| Gamma-ray energies | IAEA XGAMMA decay-data standards (nds.iaea.org); PDG "Commonly Used Radioactive Sources"; INL Gamma-Ray Spectrum Catalogue (inl.gov/gamma-ray) |

> Note: a GM counter alone is an indicator, not a certified dosimeter. A true calibration requires a certified check source (Cs-137 or Co-60) at a known distance; expected accuracy of uncalibrated tube factors is ±10–20%.
