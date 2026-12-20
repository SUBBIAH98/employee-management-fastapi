from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.user import User

password_hasher = PasswordHash.recommended()
bearer_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(raw_secret: str) -> str:
    return password_hasher.hash(raw_secret)


def check_password(raw_secret: str, stored_digest: str) -> bool:
    return password_hasher.verify(raw_secret, stored_digest)


def issue_bearer_jwt(account_id: int) -> str:
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    claims = {
        "sub": str(account_id),
        "exp": expires_at,
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def get_current_user(
    raw_token: str = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    settings = get_settings()
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        claims = jwt.decode(
            raw_token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        account_id = int(claims["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise credentials_error from exc

    account = db.get(User, account_id)
    if account is None or not account.is_active:
        raise credentials_error
    return account
