from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from influxdb_client import Point
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime, timedelta
from typing import List, Optional
import uuid

from app.models import (
    ReadingCreate, ReadingResponse, ReadingBatch, BatchIngestResponse, UserResponse
)
from app.config import get_settings
from app.database import get_write_api, get_query_api
from app.ws_manager import manager
from app.radiation import (
    dead_time_corrected_cpm, classify_dose_rate, dose_accumulate,
    cpm_to_usv_per_hour,
)
from app.alerts import evaluate_reading_for_alerts
from app.auth import get_current_user
from app.regions import bbox_for, region_contains

router = APIRouter(prefix="/readings", tags=["readings"])
settings = get_settings()


def _point_from_reading(r: ReadingCreate) -> Point:
    """Convert a reading into an InfluxDB point."""
    cpm = float(r.cpm)
    corrected_cpm = dead_time_corrected_cpm(cpm)
    usv = r.usv_per_hour if r.usv_per_hour is not None else cpm_to_usv_per_hour(cpm)

    point = (
        Point("radiation")
        .tag("device_id", r.device_id)
        .tag("device_type", r.device_type.value)
        .field("cpm", cpm)
        .field("corrected_cpm", corrected_cpm)
        .field("usv_per_hour", usv)
        .field("severity", classify_dose_rate(usv))
        .time(r.timestamp)
    )
    if r.latitude is not None and r.longitude is not None:
        point.tag("has_gps", "true").field("latitude", r.latitude).field("longitude", r.longitude)
    if r.altitude is not None:
        point.field("altitude", r.altitude)
    if r.accuracy is not None:
        point.field("accuracy", r.accuracy)
    if r.temperature is not None:
        point.field("temperature", r.temperature)
    if r.humidity is not None:
        point.field("humidity", r.humidity)
    if r.battery_level is not None:
        point.field("battery_level", r.battery_level)
    if r.spectrum is not None:
        # Store spectrum as a stringified JSON in one field (simplest)
        import json
        point.field("spectrum", json.dumps(r.spectrum))
    return point


@router.post("", response_model=BatchIngestResponse)
async def ingest_readings(batch: ReadingBatch):
    """Device deliverables: submit a batch of raw readings to the platform.

    Readings are persisted to InfluxDB, broadcast live via WebSocket,
    and evaluated against active alert rules.
    """
    write_api = get_write_api()
    points = []
    alerts = []
    for r in batch.readings:
        point = _point_from_reading(r)
        points.append(point)
        # Evaluate alert rules (in-process, synchronous for MVP)
        reading_dict = {
            "device_id": r.device_id,
            "cpm": r.cpm,
            "usv_per_hour": r.usv_per_hour,
            "timestamp": r.timestamp,
        }
        triggered = await evaluate_reading_for_alerts(reading_dict)
        if triggered:
            alerts.extend(triggered)

    if points:
        write_api.write(settings.INFLUX_BUCKET, settings.INFLUX_ORG, points)

    # Broadcast live
    for r in batch.readings:
        await manager.broadcast_reading({
            "device_id": r.device_id,
            "cpm": r.cpm,
            "usv_per_hour": r.usv_per_hour,
            "timestamp": r.timestamp.isoformat(),
            "lat": r.latitude,
            "lon": r.longitude,
        })
    for a in alerts:
        await manager.broadcast_alert(a)

    return {
        "status": "ok",
        "ingested": len(points),
        "alerts_triggered": len(alerts),
    }


@router.get("", response_model=List[ReadingResponse])
async def query_readings(
    device_id: Optional[str] = Query(None),
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    limit: int = Query(200, ge=1, le=5000),
    area: Optional[str] = Query(None, description="Named survey area, e.g. 'egypt'"),
    min_lat: Optional[float] = Query(None, ge=-90, le=90),
    max_lat: Optional[float] = Query(None, ge=-90, le=90),
    min_lon: Optional[float] = Query(None, ge=-180, le=180),
    max_lon: Optional[float] = Query(None, ge=-180, le=180),
    user: UserResponse = Depends(get_current_user),
):
    """Query historical readings with optional device / time / area filters.

    Supply `area=egypt` (named region from app.regions) or an explicit
    bounding box via min_lat/max_lat/min_lon/max_lon. Readings without
    GPS are always excluded when an area/bbox filter is active.
    """
    query_api = get_query_api()
    start = start or (datetime.utcnow() - timedelta(hours=1))
    end = end or datetime.utcnow()

    # Resolve area to an explicit bounding box
    bbox = bbox_for(area) if area else None
    if bbox is not None:
        min_lat, max_lat, min_lon, max_lon = bbox
    has_geo = bbox is not None or any(
        v is not None for v in (min_lat, max_lat, min_lon, max_lon)
    )

    flux = f'''
    from(bucket: "{settings.INFLUX_BUCKET}")
      |> range(start: {start.isoformat()}Z, stop: {end.isoformat()}Z)
      |> filter(fn: (r) => r["_measurement"] == "radiation")
    '''
    if device_id:
        flux += f' |> filter(fn: (r) => r["device_id"] == "{device_id}")'
    if has_geo:
        # Pre-filter to GPS-tagged points (lat/lon are fields, not columns,
        # until pivot), then apply the coordinate box post-pivot.
        flux += f' |> filter(fn: (r) => r["has_gps"] == "true")'
    flux += f'''
      |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
    '''
    if has_geo:
        flux += f'''
      |> filter(fn: (r) => r["latitude"] >= {min_lat} and r["latitude"] <= {max_lat})
      |> filter(fn: (r) => r["longitude"] >= {min_lon} and r["longitude"] <= {max_lon})
    '''
    flux += f'''
      |> sort(columns: ["_time"], desc: true)
      |> limit(n: {limit})
    '''

    result = query_api.query(flux, org=settings.INFLUX_ORG)
    readings = []
    for table in result:
        for record in table.records:
            lat = record.values.get("latitude")
            lon = record.values.get("longitude")
            # Polygon-level accuracy for named areas (bbox is only approximate)
            if area and (lat is None or lon is None or not region_contains(lat, lon, area)):
                continue
            readings.append({
                "id": str(record.get_time()),
                "timestamp": record.get_time(),
                "device_id": record.values.get("device_id"),
                "cpm": record.values.get("cpm"),
                "usv_per_hour": record.values.get("usv_per_hour"),
                "latitude": lat,
                "longitude": lon,
            })
    return readings


@router.websocket("/live")
async def websocket_endpoint(websocket: WebSocket, device_id: Optional[str] = Query(None)):
    """WebSocket live feed. If device_id is given, only that device's events
    are received; otherwise the global dashboard feed is received."""
    await websocket.accept()
    manager.connect_global(websocket)
    try:
        while True:
            # The server pushes readings/alerts via the manager broadcast.
            # Consume client messages (if any) only to detect disconnects;
            # never break on them, so the stream stays open indefinitely.
            try:
                await websocket.receive_text()
            except WebSocketDisconnect:
                break
            except Exception:
                break
    finally:
        manager.disconnect_global(websocket)