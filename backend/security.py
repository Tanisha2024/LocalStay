from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

import os

from datetime import datetime, timedelta, timezone

import jwt

from pwdlib import PasswordHash

from fastapi import Depends, HTTPException, status

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.orm import Session

from .database import SessionLocal

from .models import User


# ========================================
# 1. PASSWORD HASHING
# ========================================

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    return password_hasher.verify(
        plain_password,
        hashed_password
    )


# ========================================
# 2. JWT CONFIGURATION
# ========================================

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 480

bearer_scheme = HTTPBearer(auto_error=False)


def get_secret_key():

    secret_key = os.getenv("LOCALSTAY_SECRET_KEY")

    if not secret_key:

        raise RuntimeError(
            "LOCALSTAY_SECRET_KEY environment variable is missing."
        )

    return secret_key


# ========================================
# 3. CREATE ACCESS TOKEN
# ========================================

def create_access_token(user_id: int) -> str:

    current_time = datetime.now(timezone.utc)

    expiration_time = (
        current_time
        + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    payload = {
        "sub": str(user_id),
        "iat": current_time,
        "exp": expiration_time
    }

    token = jwt.encode(
        payload,
        get_secret_key(),
        algorithm=ALGORITHM
    )

    return token


# ========================================
# 4. DATABASE SESSION FOR AUTHENTICATION
# ========================================

def get_auth_db():

    db = SessionLocal()

    try:

        yield db

    finally:

        db.close()


# ========================================
# 5. GET CURRENT AUTHENTICATED USER
# ========================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_auth_db)
):

    # Check whether the request contains an access token.
    if credentials is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:

        # Verify the token signature and expiry.
        payload = jwt.decode(
            token,
            get_secret_key(),
            algorithms=[ALGORITHM]
        )

        user_id = int(payload.get("sub", ""))

    except (jwt.InvalidTokenError, TypeError, ValueError):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Find the user associated with the token.
    user = db.get(User, user_id)

    if user is None or not user.is_active:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive."
        )

    return user

# ========================================
# OPTIONAL AUTHENTICATED USER
# ========================================

def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_auth_db)
) -> User | None:

    # Allow bookings without login.
    if credentials is None:
        return None

    try:

        payload = jwt.decode(
            credentials.credentials,
            get_secret_key(),
            algorithms=[ALGORITHM]
        )

        user_id = int(payload.get("sub", ""))

    except (jwt.InvalidTokenError, TypeError, ValueError):

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token."
        )

    user = db.get(User, user_id)

    if user is None or not user.is_active:

        raise HTTPException(
            status_code=401,
            detail="User account not found or inactive."
        )

    return user


# ========================================
# 6. CHECK OWNER PERMISSIONS
# ========================================

def get_current_owner(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "owner":

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only property owners can access this resource."
        )

    return current_user
