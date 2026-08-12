from fastapi import FastAPI
from app.config import get_settings
from app.database import lifespan
from app.routers_readings import router as readings_router
from app.routers_devices import router as devices_router
from app.routers_alerts import router as alerts_router
from app.routers_auth import router as auth_router
from app.routers_reports import router as reports_router

settings = get_settings()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(auth_router, prefix=settings.API_V1_PREFIX, tags=["auth"])
app.include_router(readings_router, prefix=settings.API_V1_PREFIX, tags=["readings"])
app.include_router(devices_router, prefix=settings.API_V1_PREFIX, tags=["devices"])
app.include_router(alerts_router, prefix=settings.API_V1_PREFIX, tags=["alerts"])
app.include_router(reports_router, prefix=settings.API_V1_PREFIX, tags=["reports"])


@app.get("/", tags=["root"])
async def root():
    return {
        "name": settings.APP_NAME,
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["root"])
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)