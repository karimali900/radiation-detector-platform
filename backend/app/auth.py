from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.config import get_settings
from app.models import TokenData, UserResponse
import uuid

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")


# In-memory user store (replace with DB in production)
_users_db = {}
_users_by_id = {}
_device_owners = {}  # device_id -> user_id


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_user(email: str, password: str, name: str = None) -> UserResponse:
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": email,
        "name": name,
        "hashed_password": hash_password(password),
        "is_active": True,
        "created_at": datetime.utcnow(),
        "devices": [],
    }
    _users_db[email] = user
    _users_by_id[user_id] = user
    return UserResponse(**{k: v for k, v in user.items() if k != "hashed_password"})


def get_user_by_email(email: str) -> dict | None:
    return _users_db.get(email)


def authenticate_user(email: str, password: str) -> dict | None:
    user = get_user_by_email(email)
    if not user or not verify_password(password, user["hashed_password"]):
        return None
    return user


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> TokenData | None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        sub: str = payload.get("sub")
        scopes = payload.get("scopes", [])
        if sub is None:
            return None
        return TokenData(sub=sub, scopes=scopes)
    except JWTError:
        return None


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserResponse:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token_data = decode_token(token)
    if token_data is None:
        raise credentials_exception
    user = get_user_by_email(token_data.sub)
    if user is None:
        raise credentials_exception
    return UserResponse(**{k: v for k, v in user.items() if k != "hashed_password"})


def register_device_to_user(device_id: str, user_id: str):
    _device_owners[device_id] = user_id
    user = _users_by_id.get(user_id)
    if user is not None and device_id not in user["devices"]:
        user["devices"].append(device_id)


def get_device_owner(device_id: str) -> str | None:
    return _device_owners.get(device_id)


def user_owns_device(user: UserResponse, device_id: str) -> bool:
    return device_id in user.devices