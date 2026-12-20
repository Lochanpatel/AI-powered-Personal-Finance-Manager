import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session
from email_validator import EmailNotValidError, validate_email

from app.core.config import settings
from app.models.entities import Category, RefreshToken, User, UserProfile

ALGORITHM = "HS256"
_password_hash = PasswordHash.recommended()


class AuthenticationError(ValueError):
    pass


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError("Password must be at least 10 characters long")
    if len(password) > 128:
        raise ValueError("Password must be no more than 128 characters long")
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hash.verify(password, password_hash)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _access_token(user_id: uuid.UUID) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires, "type": "access"}, settings.jwt_secret, algorithm=ALGORITHM)


def issue_tokens(db: Session, user: User) -> tuple[str, str]:
    refresh = secrets.token_urlsafe(48)
    db.add(RefreshToken(user_id=user.id, token_hash=_digest(refresh), expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)))
    return _access_token(user.id), refresh


def register_user(db: Session, email: str, password: str, full_name: str | None = None) -> User:
    try:
        normalized_email = validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError as error:
        raise ValueError("Enter a valid email address") from error
    if db.scalar(select(User).where(User.email == normalized_email)):
        raise ValueError("An account with this email already exists")
    user = User(email=normalized_email, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id, full_name=full_name, currency="INR"))
    categories = {
        "income": ["Salary", "Freelancing", "Business", "Investments", "Rental Income", "Other"],
        "expense": ["Food", "Shopping", "Transportation", "Rent", "Utilities", "Entertainment", "Healthcare", "Education", "Travel", "Subscriptions", "Other"],
    }
    db.add_all(Category(user_id=user.id, name=name, kind=kind) for kind, names in categories.items() for name in names)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid email or password")
    return user


def rotate_refresh_token(db: Session, token: str) -> tuple[User, str, str]:
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == _digest(token), RefreshToken.revoked_at.is_(None)))
    now = datetime.now(timezone.utc)
    if not record or record.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise AuthenticationError("Refresh token is invalid or expired")
    user = db.get(User, record.user_id)
    if not user or not user.is_active:
        raise AuthenticationError("Refresh token is invalid or expired")
    record.revoked_at = now
    access, refresh = issue_tokens(db, user)
    db.commit()
    return user, access, refresh


def revoke_refresh_token(db: Session, token: str) -> None:
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == _digest(token), RefreshToken.revoked_at.is_(None)))
    if record:
        record.revoked_at = datetime.now(timezone.utc)
        db.commit()


def user_from_access_token(db: Session, token: str) -> User | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            return None
        user_id = uuid.UUID(payload["sub"])
    except (JWTError, ValueError, KeyError, TypeError):
        return None
    user = db.get(User, user_id)
    return user if user and user.is_active else None
