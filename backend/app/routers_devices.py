from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from datetime import datetime
import uuid

from app.models import (
    DeviceRegistration, DeviceResponse, UserResponse
)
from app.auth import get_current_user, register_device_to_user, get_device_owner, user_owns_device

router = APIRouter(prefix="/devices", tags=["devices"])

# In-memory device store (replace with DB in production)
_devices_db = {}


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def register_device(
    reg: DeviceRegistration,
    user: UserResponse = Depends(get_current_user),
):
    if reg.device_id in _devices_db:
        existing = _devices_db[reg.device_id]
        if user_owns_device(user, reg.device_id):
            return DeviceResponse(**existing)
        raise HTTPException(409, "Device already registered to another owner")
    if user_owns_device(user, reg.device_id):
        raise HTTPException(409, "Device already registered")

    device = {
        "id": str(uuid.uuid4()),
        "device_id": reg.device_id,
        "name": reg.name or f"Detector {reg.device_id}",
        "device_type": reg.device_type.value,
        "calibration_factor": reg.calibration_factor,
        "owner_id": user.id,
        "created_at": datetime.utcnow(),
        "last_seen": None,
        "total_readings": 0,
    }
    _devices_db[reg.device_id] = device
    register_device_to_user(reg.device_id, user.id)
    return DeviceResponse(**device)


@router.get("", response_model=List[DeviceResponse])
async def list_devices(user: UserResponse = Depends(get_current_user)):
    return [DeviceResponse(**d) for d in _devices_db.values() if user_owns_device(user, d["device_id"])]


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: str, user: UserResponse = Depends(get_current_user)):
    device = _devices_db.get(device_id)
    if not device:
        raise HTTPException(404, "Device not found")
    if not user_owns_device(user, device_id):
        raise HTTPException(403, "Not your device")
    return DeviceResponse(**device)


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(
    device_id: str,
    updates: dict,
    user: UserResponse = Depends(get_current_user),
):
    device = _devices_db.get(device_id)
    if not device:
        raise HTTPException(404, "Device not found")
    if not user_owns_device(user, device_id):
        raise HTTPException(403, "Not your device")
    for k, v in updates.items():
        if k in ("name", "calibration_factor", "device_type"):
            device[k] = v
    return DeviceResponse(**device)


@router.post("/{device_id}/touch")
async def touch_device(device_id: str):
    """Called by the device itself on heartbeat — does not require auth
    (many real detectors cannot hold tokens). Production deployments should
    gate this with a shared-secret or device token."""
    device = _devices_db.get(device_id)
    if device is None:
        device = {
            "id": str(uuid.uuid4()),
            "device_id": device_id,
            "name": f"Detector {device_id}",
            "device_type": "unknown",
            "calibration_factor": None,
            "owner_id": None,
            "created_at": datetime.utcnow(),
            "last_seen": datetime.utcnow(),
            "total_readings": 0,
        }
        _devices_db[device_id] = device
    device["last_seen"] = datetime.utcnow()
    device["total_readings"] += 1
    return {"status": "ok", "last_seen": device["last_seen"]}