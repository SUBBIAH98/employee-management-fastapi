from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import check_password, hash_password, issue_bearer_jwt
from app.database import get_db
from app.models.user import User
from app.schemas.auth import AccountPublic, AccountSignup, BearerReply

auth_router = APIRouter(prefix="/auth", tags=["Auth"])


@auth_router.post(
    "/register",
    response_model=AccountPublic,
    status_code=status.HTTP_201_CREATED,
)
def register_account(payload: AccountSignup, db: Session = Depends(get_db)):
    clean_email = payload.email.strip().lower()
    taken = db.scalar(select(User).where(User.email == clean_email))
    if taken is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )
    record = User(
        email=clean_email,
        hashed_password=hash_password(payload.password),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@auth_router.post("/login", response_model=BearerReply)
def login_account(
    creds: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    clean_email = creds.username.strip().lower()
    record = db.scalar(select(User).where(User.email == clean_email))
    if (
        record is None
        or not record.is_active
        or not check_password(creds.password, record.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = issue_bearer_jwt(record.id)
    return BearerReply(access_token=token)
