from datetime import datetime, timedelta, timezone
import secrets
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBasic, HTTPBasicCredentials, HTTPBearer
from passlib.context import CryptContext

from .config import get_settings
from .database import fetch_all_users, get_user_by_username
from .schemas import UserInDB

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
basic_security = HTTPBasic(auto_error=True)
bearer_security = HTTPBearer(auto_error=False)

ROLE_PERMISSIONS = {
    'admin': {'create', 'read', 'update', 'delete'},
    'user': {'read', 'update'},
    'guest': {'read'},
}

USER_ROLES = {
    'admin': 'admin',
    'guest': 'guest',
}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


DUMMY_HASH = hash_password('not-the-right-password')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def _find_user_secure(username: str):
    users = fetch_all_users()
    for user in users:
        if secrets.compare_digest(user['username'], username):
            return user
    return None


def authenticate_user(username: str, password: str) -> UserInDB | None:
    user_row = _find_user_secure(username)
    if not user_row:
        pwd_context.verify(password, DUMMY_HASH)
        return None
    if not verify_password(password, user_row['password']):
        return None
    return UserInDB(username=user_row['username'], hashed_password=user_row['password'])


def basic_auth_user(credentials: HTTPBasicCredentials = Depends(basic_security)) -> UserInDB:
    user = authenticate_user(credentials.username, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Invalid basic auth credentials',
            headers={'WWW-Authenticate': 'Basic'},
        )
    return user



def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes))
    to_encode.update({'exp': expire, 'iat': now})
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)



def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail='Token expired') from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail='Invalid token') from exc



def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_security),
) -> dict[str, str]:
    if credentials is None:
        raise HTTPException(status_code=401, detail='Missing bearer token')
    payload = decode_access_token(credentials.credentials)
    username = payload.get('sub')
    role = payload.get('role', USER_ROLES.get(username, 'guest'))
    if not username:
        raise HTTPException(status_code=401, detail='Invalid token payload')
    user_row = get_user_by_username(username)
    if not user_row:
        raise HTTPException(status_code=401, detail='User not found')
    return {'username': username, 'role': role}



def require_roles(*allowed_roles: str):
    def dependency(current_user: dict[str, str] = Depends(get_current_user)) -> dict[str, str]:
        if current_user['role'] not in allowed_roles:
            raise HTTPException(status_code=403, detail='Insufficient permissions')
        return current_user

    return dependency
