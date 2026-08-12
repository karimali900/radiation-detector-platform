"""InfluxDB repository: write and query readings.

Flux queries return rows that we shape into ReadingResponse dicts.
"""
from app.database import get_write_api, get_query_api
from app.config import get_settings
from app.models import ReadingCreate
from datetime import datetime, timedelta
from typing import List, Optional
import uuid

settings = get_settings()
BUCKET = settings.INFLUX_BUCKET
ORG = settings.INFLUX_ORG


def _point_from_reading(r: ReadingCreate) -> dict:
    from influxdb_client import Point
    p = (
        Point("radiation_reading")
        .tag("device_id", r.device_id)
        .tag("device_type", r.device_type.value)
        .field("cpm", float(r.cpm))
        .field("usv_per_hour", float(r.usv_per_hour))
        .time(r.timestamp)
    )
    if r.latitude is not None and r.longitude is not None:
        p.tag("has_gps", "true").field("latitude", r.latitude).field("longitude", r.longitude)
    if r.battery_level is not None:
        p.field("battery_level", r.battery_level)
    if r.temperature is not None:
        p.field("temperature", r.temperature)
    return p


def write_readings(readings: List[ReadingCreate]) -> int:
    write_api = get_write_api()
    points = [_point_from_reading(r) for r in readings]
    write_api.write(bucket=BUCKET, org=ORG, record=points)
    return len(points)


def write_alert_event(alert: dict):
    from influxdb_client import Point
    write_api = get_write_api()
    p = (
        Point("alert_event")
        .tag("rule_id", alert["rule_id"])
        .tag("device_id", alert["device_id"])
        .field("value", float(alert["value"]))
        .field("threshold", float(alert["threshold"]))
        .time(alert["timestamp"])
    )
    write_api.write(bucket=BUCKET, org=ORG, record=p)


def _row_to_dict(row) -> dict:
    r = row.values
    return {
        "device_id": r.get("device_id"),
        "device_type": r.get("device_type"),
        "cpm": r.get("cpm"),
        "usv_per_hour": r.get("usv_per_hour"),
        "latitude": r.get("latitude"),
        "longitude": r.get("longitude"),
        "battery_level": r.get("battery_level"),
        "timestamp": row.get_time(),
    }


def query_latest(device_id: str = None, limit: int = 1) -> List[dict]:
    q = get_query_api()
    device_filter = f'|> filter(fn: (r) => r.device_id == "{device_id}")' if device_id else ""
    query = f'''
    from(bucket: "{BUCKET}")
      |> range(start: -7d)
      |> filter(fn: (r) => r._measurement == "radiation_reading")
      {device_filter}
      |> filter(fn: (r) => r._field == "usv_per_hour")
      |> sort(columns: ["_time"], desc: true)
      |> limit(n: {limit})
    '''
    tables = q.query(query=query, org=ORG)
    return [_row_to_dict(row) for t in tables for row in t.records]


def query_range(device_id: str, start: datetime, stop: datetime,
                aggregate_window: str = "1m") -> List[dict]:
    q = get_query_api()
    flux = f'''
    from(bucket: "{BUCKET}")
      |> range(start: {start.isoformat()}Z, stop: {stop.isoformat()}Z)
      |> filter(fn: (r) => r._measurement == "radiation_reading")
      |> filter(fn: (r) => r.device_id == "{device_id}")
      |> filter(fn: (r) => r._field == "usv_per_hour")
      |> aggregateWindow(every: {aggregate_window}, fn: mean, createEmpty: false)
    '''
    tables = q.query(query=flux, org=ORG)
    rows = []
    for t in tables:
        for row in t.records:
            rows.append({
                "device_id": device_id,
                "timestamp": row.get_time(),
                "usv_per_hour": round(row.get_value() or 0.0, 4),
            })
    return rows


def query_gps_track(device_id: str, start: datetime, stop: datetime, every: str = "1m") -> List[dict]:
    q = get_query_api()
    flux = f'''
    from(bucket: "{BUCKET}")
      |> range(start: {start.isoformat()}Z, stop: {stop.isoformat()}Z)
      |> filter(fn: (r) => r._measurement == "radiation_reading")
      |> filter(fn: (r) => r.device_id == "{device_id}")
      |> filter(fn: (r) => r._field == "latitude" or r._field == "longitude" or r._field == "usv_per_hour")
      |> aggregateWindow(every: {every}, fn: mean, createEmpty: false)
      |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
    '''
    tables = q.query(query=flux, org=ORG)
    track = []
    for t in tables:
        for row in t.records:
            v = row.values
            if v.get("latitude") is not None and v.get("longitude") is not None:
                track.append({
                    "timestamp": row.get_time(),
                    "latitude": v["latitude"],
                    "longitude": v["longitude"],
                    "usv_per_hour": round(v.get("usv_per_hour") or 0.0, 4),
                })
    return track


def query_device_stats(device_id: str, start: datetime) -> dict:
    q = get_query_api()
    flux = f'''
    from(bucket: "{BUCKET}")
      |> range(start: {start.isoformat()}Z)
      |> filter(fn: (r) => r._measurement == "radiation_reading")
      |> filter(fn: (r) => r.device_id == "{device_id}")
      |> filter(fn: (r) => r._field == "usv_per_hour" or r._field == "cpm")
      |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)
    '''
    tables = q.query(query=flux, org=ORG)
    max_usv = 0.0
    avg_usv = 0.0
    n = 0
    for t in tables:
        for row in t.records:
            v = row.get_value() or 0.0
            if row.values.get("_field") == "usv_per_hour":
                max_usv = max(max_usv, v)
                avg_usv += v
                n += 1
    return {
        "device_id": device_id,
        "max_usv_per_hour": round(max_usv, 4),
        "avg_usv_per_hour": round(avg_usv / n, 4) if n else 0.0,
    }