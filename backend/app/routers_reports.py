from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from datetime import datetime, timedelta
from typing import Optional, List
import io, csv

from app.models import UserResponse
from app.auth import get_current_user
from app.regions import bbox_for, region_contains
from app.config import get_settings
from app.database import get_query_api
from app.radiation import (
    classify_dose_rate, dose_accumulate, background_dose_rate_limits,
)

router = APIRouter(prefix="/reports", tags=["reports"])
settings = get_settings()


@router.get("/summary")
async def summary_report(
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    device_id: Optional[str] = Query(None),
    user: UserResponse = Depends(get_current_user),
):
    """Aggregate summary over a period: avg/max/min dose rate, total dose,
    time-in-band, reading count."""
    start = start or (datetime.utcnow() - timedelta(hours=24))
    end = end or datetime.utcnow()

    query_api = get_query_api()
    flux = f'''
    from(bucket: "{settings.INFLUX_BUCKET}")
      |> range(start: {start.isoformat()}Z, stop: {end.isoformat()}Z)
      |> filter(fn: (r) => r["_measurement"] == "radiation")
    '''
    if device_id:
        flux += f' |> filter(fn: (r) => r["device_id"] == "{device_id}")'
    flux += ' |> filter(fn: (r) => r["_field"] == "usv_per_hour")'

    result = query_api.query(flux, org=settings.INFLUX_ORG)
    values = []
    for table in result:
        for rec in table.records:
            values.append(float(rec.get_value()))

    if not values:
        return {"status": "no_data", "period": {"start": start, "end": end}}

    n = len(values)
    avg = sum(values) / n
    mx = max(values)
    mn = min(values)
    span_hours = max((end - start).total_seconds(), 1) / 3600.0
    total_dose_usv = sum(v * (span_hours / n) for v in values)

    # Time in band (approx by fraction of samples)
    band_counts = {"normal_background": 0, "elevated": 0, "high": 0, "extreme": 0}
    for v in values:
        sev = classify_dose_rate(v)
        band_counts[sev if sev in band_counts else "normal_background"] += 1

    return {
        "status": "ok",
        "device_id": device_id,
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "reading_count": n,
        "avg_dose_rate_usv_h": round(avg, 4),
        "max_dose_rate_usv_h": round(mx, 4),
        "min_dose_rate_usv_h": round(mn, 4),
        "total_dose_usv": round(total_dose_usv, 4),
        "time_in_band_percent": {
            k: round(v / n * 100, 2) for k, v in band_counts.items()
        },
        "severity_band": classify_dose_rate(avg),
    }


@router.get("/export.csv")
async def export_csv(
    device_id: Optional[str] = Query(None),
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    limit: int = Query(10000, ge=1, le=50000),
    area: Optional[str] = Query(None, description="Named survey area, e.g. 'egypt'"),
    min_lat: Optional[float] = Query(None, ge=-90, le=90),
    max_lat: Optional[float] = Query(None, ge=-90, le=90),
    min_lon: Optional[float] = Query(None, ge=-180, le=180),
    max_lon: Optional[float] = Query(None, ge=-180, le=180),
    user: UserResponse = Depends(get_current_user),
):
    """Export readings as CSV for offline analysis / regulatory records."""
    start = start or (datetime.utcnow() - timedelta(hours=24))
    end = end or datetime.utcnow()

    # Resolve area to an explicit bounding box
    bbox = bbox_for(area) if area else None
    if bbox is not None:
        min_lat, max_lat, min_lon, max_lon = bbox
    has_geo = bbox is not None or any(
        v is not None for v in (min_lat, max_lat, min_lon, max_lon)
    )

    query_api = get_query_api()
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
      |> sort(columns: ["_time"], desc: false)
      |> limit(n: {limit})
    '''

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["timestamp", "device_id", "cpm", "corrected_cpm", "usv_per_hour", "severity", "latitude", "longitude"])

    result = query_api.query(flux, org=settings.INFLUX_ORG)
    for table in result:
        for rec in table.records:
            vals = rec.values
            lat = vals.get("latitude")
            lon = vals.get("longitude")
            if area and (lat is None or lon is None or not region_contains(lat, lon, area)):
                continue
            writer.writerow([
                rec.get_time().isoformat(),
                vals.get("device_id", ""),
                vals.get("cpm", ""),
                vals.get("corrected_cpm", ""),
                vals.get("usv_per_hour", ""),
                vals.get("severity", ""),
                vals.get("latitude", ""),
                vals.get("longitude", ""),
            ])

    data = buf.getvalue().encode()
    headers = {"Content-Disposition": "attachment; filename=radiation_readings.csv"}
    return StreamingResponse(io.BytesIO(data), media_type="text/csv", headers=headers)