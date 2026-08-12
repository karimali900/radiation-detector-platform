from influxdb_client import InfluxDBClient, Point, WriteOptions
from influxdb_client.client.write_api import SYNCHRONOUS
from contextlib import asynccontextmanager
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)

_influx_client: InfluxDBClient | None = None
_write_api = None
_query_api = None


def get_influx_client() -> InfluxDBClient:
    global _influx_client
    if _influx_client is None:
        settings = get_settings()
        _influx_client = InfluxDBClient(
            url=settings.INFLUX_URL,
            token=settings.INFLUX_TOKEN,
            org=settings.INFLUX_ORG,
            timeout=30_000,
        )
        logger.info(f"Connected to InfluxDB at {settings.INFLUX_URL}")
    return _influx_client


def get_write_api():
    global _write_api
    if _write_api is None:
        client = get_influx_client()
        _write_api = client.write_api(write_options=SYNCHRONOUS)
    return _write_api


def get_query_api():
    global _query_api
    if _query_api is None:
        client = get_influx_client()
        _query_api = client.query_api()
    return _query_api


def close_influx():
    global _influx_client, _write_api, _query_api
    if _influx_client:
        _influx_client.close()
        _influx_client = None
        _write_api = None
        _query_api = None
        logger.info("InfluxDB connection closed")


@asynccontextmanager
async def lifespan(app):
    # Startup
    get_influx_client()  # Initialize connection
    # Seed a default admin so the app is usable out of the box
    try:
        from app.auth import get_user_by_email, create_user
        from app.config import get_settings
        s = get_settings()
        if get_user_by_email(s.DEFAULT_ADMIN_EMAIL) is None:
            create_user(s.DEFAULT_ADMIN_EMAIL, s.DEFAULT_ADMIN_PASSWORD, s.DEFAULT_ADMIN_NAME)
            logger.info(f"Seeded default admin {s.DEFAULT_ADMIN_EMAIL}")
    except Exception as e:
        logger.warning(f"Failed to seed default admin: {e}")
    yield
    # Shutdown
    close_influx()