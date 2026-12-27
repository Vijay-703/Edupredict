"""Password hashing (scrypt), JWT tokens and role checks."""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

# Without SECRET_KEY, a random key is used and logins end when the server restarts.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
oauth2 = OAuth2PasswordBearer(tokenUrl="auth/login")


def _digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_password(password):
    salt = os.urandom(16)
    return f"{salt.hex()}${_digest(password, salt).hex()}"


def verify_password(password, stored):
    salt, digest = stored.split("$")
    return hmac.compare_digest(_digest(password, bytes.fromhex(salt)).hex(), digest)


def create_token(user):
    expires = datetime.now(timezone.utc) + timedelta(minutes=60)
    return jwt.encode({"sub": str(user.id), "exp": expires}, SECRET_KEY, algorithm="HS256")


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)):
    error = HTTPException(401, "Please log in again", headers={"WWW-Authenticate": "Bearer"})
    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        raise error
    user = db.get(User, int(data["sub"]))
    if not user:
        raise error
    return user


def admin_only(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Admin access required")
    return user
