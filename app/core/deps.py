from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.vendor import Vendor

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = db.query(User).filter(User.id == int(user_id)).first()
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found or inactive")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def require_vendor(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.vendor:
        raise HTTPException(status_code=403, detail="Vendor access required")
    return user


def require_onboarded_vendor(user: User = Depends(require_vendor), db: Session = Depends(get_db)) -> Vendor:
    """Vendor must have completed onboarding (profile + banking) before accessing this route."""
    vendor = db.query(Vendor).filter(Vendor.user_id == user.id).first()
    if not vendor or not vendor.is_onboarded:
        raise HTTPException(
            status_code=403,
            detail="Complete your profile and banking setup before submitting invoices",
        )
    return vendor
