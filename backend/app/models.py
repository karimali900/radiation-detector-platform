from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DeviceType(str, Enum):
    GEIGER_MULLER = "geiger_muller"
    SCINTILLATOR = "scintillator"
    SEMICONDUCTOR = "semiconductor"
    SI_PIN = "si_pin"
    CZT = "czt"
    UNKNOWN = "unknown"


class ReadingBase(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=64)
    device_type: DeviceType = DeviceType.UNKNOWN
    timestamp: datetime
    cpm: int = Field(..., ge=0)
    usv_per_hour: Optional[float] = Field(None, ge=0)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    altitude: Optional[float] = None
    accuracy: Optional[float] = None
    spectrum: Optional[List[int]] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    firmware_version: Optional[str] = None


class ReadingCreate(ReadingBase):
    @model_validator(mode="after")
    def compute_usv_if_missing(self):
        if self.usv_per_hour is None and self.cpm is not None:
            # Default conversion, will be refined by calibration
            from app.config import get_settings
            self.usv_per_hour = self.cpm * get_settings().DEFAULT_CPM_TO_USV_FACTOR
        return self


class ReadingResponse(ReadingBase):
    id: str
    dose_accumulated: Optional[float] = None


class ReadingBatch(BaseModel):
    readings: List[ReadingCreate] = Field(..., min_length=1, max_length=1000)


class BatchIngestResponse(BaseModel):
    status: str
    ingested: int
    alerts_triggered: int = 0


class DeviceRegistration(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=64)
    name: Optional[str] = None
    device_type: DeviceType = DeviceType.UNKNOWN
    calibration_factor: Optional[float] = Field(None, gt=0)
    owner_id: Optional[str] = None


class DeviceResponse(DeviceRegistration):
    id: str
    created_at: datetime
    last_seen: Optional[datetime] = None
    total_readings: int = 0


class AlertRuleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    device_id: Optional[str] = None  # None = global rule
    metric: str = Field(..., pattern="^(cpm|usv_per_hour|dose_rate)$")
    condition: str = Field(..., pattern="^(gt|gte|lt|lte|eq)$")
    threshold: float
    duration_seconds: int = Field(0, ge=0)  # Sustained duration
    enabled: bool = True
    notify_email: bool = False
    notify_push: bool = False
    notify_webhook: Optional[str] = None


class AlertRuleCreate(AlertRuleBase):
    pass


class AlertRuleResponse(AlertRuleBase):
    id: str
    created_at: datetime
    triggered_count: int = 0
    last_triggered: Optional[datetime] = None


class AlertEvent(BaseModel):
    id: str
    rule_id: str
    device_id: str
    metric: str
    value: float
    threshold: float
    timestamp: datetime
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    sub: str
    scopes: List[str] = []


class UserBase(BaseModel):
    email: str
    name: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserResponse(UserBase):
    id: str
    created_at: datetime
    devices: List[str] = []


class HealthResponse(BaseModel):
    status: str
    influxdb: str
    version: str