from fastapi import APIRouter, HTTPException, Depends
from app.models import ReadingBatch, ReadingResponse, ReadingCreate
from app.config import get_settings
from app import repository
from app.alerts import evaluate_reading
from app.websocket import manager
from app.auth import get_current_user
from app.models import UserResponse
import asyncio

router = APIRouter(prefix="/readings", tags=["readings"])
settings = get_settings()


@router.post("", response_model=dict, status_code=202)
async def ingest_batch(batch: ReadingBatch, _: UserResponse = Depends(get_current_user)):
    """Ingest a batch of readings from a dosimeter device."""
    if len(batch.readings) > 1000:
        raise HTTPException(400, "Max 1000 readings per batch")

    # Convert CPM->µSv where missing (already handled in model, ensure non-null)
    for r in batch.readings:
        if r.usv_per_hour is None:
            r.usv_per_hour = r.cpm * settings.DEFAULT_CPM_TO_USV_FACTOR

    written = repository.write_readings(batch.readings)

    for r in batch.readings:
        evaluate_reading(r)
        await manager.broadcast({
            "type": "reading",
            "device_id": r.device_id,
            "data": {
                "cpm": r.cpm,
                "usv_per_hour": r.usv_per_hour,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "battery_level": r.battery_level,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            },
        })

    return {"status": "accepted", "written": written, "device_id": batch.readings[0].device_id}


@router.get("/latest", response_model=dict)
async def latest(device_id: str = None, limit: int = 5):
    rows = repository.query_latest(device_id=device_id, limit=limit)
    return {"device_id": device_id, "readings": rows}


@router.get("/history")
async def history(device_id: str, start: str, stop: str = None, window: str = "1m"):
    """Time-range query. start/stop as ISO8601."""
    from datetime import datetime, timezone
    try:
        s = datetime.fromisoformat(start.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(400, "Invalid start time, use ISO8601")
    e = datetime.fromisoformat(stop.replace("Z", "+00:00")) if stop else datetime.now(timezone.utc)
    rows = repository.query_range(device_id, s, e, window)
    return {"device_id": device_id, "window": window, "points": rows}


@router.get("/track")
async def gps_track(device_id: str, start: str, stop: str = None, every: str = "1m"):
    from datetime import datetime, timezone
    s = datetime.fromisoformat(start.replace("Z", "+00:00"))
    e = datetime.fromisoformat(stop.replace("Z", "+00:00")) if stop else datetime.now(timezone.utc)
    return {"device_id": device_id, "track": repository.query_gps_track(device_id, s, e, every)}


@router.get("/stats")
async def stats(device_id: str, start: str = None):
    from datetime import datetime, timedelta, timezone
    if start:
        s = datetime.fromisoformat(start.replace("Z", "+00:00"))
    else:
        s = datetime.now(timezone.utc) - timedelta(days=1)
    return repository.query_device_stats(device_id, s)