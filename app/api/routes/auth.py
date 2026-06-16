from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User, UserRole
from app.models.vendor import Vendor
from app.models.refresh_token import RefreshToken
from app.core.security import hash_password, verify_password, create_access_token, generate_refresh_token
from app.core.deps import get_current_user, require_admin
from app.schemas.auth import RegisterRequest, AdminCreateRequest, LoginResponse, PasswordChange, RefreshRequest

router = APIRouter()


@router.post("/register", status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Public endpoint — always creates a vendor account."""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        role=UserRole.vendor,
    )
    db.add(user)
    db.flush()
    db.add(Vendor(user_id=user.id))
    db.commit()
    return {"message": "Vendor account created successfully"}


@router.post("/admin/create", status_code=201)
def create_admin(
    data: AdminCreateRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Protected — only an existing admin can create another admin."""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        role=UserRole.admin,
    )
    db.add(user)
    db.commit()
    return {"message": f"Admin account created for {data.email}"}


@router.post("/login", response_model=LoginResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    access_token = create_access_token({"sub": str(user.id), "role": user.role})
    refresh_token, expires_at = generate_refresh_token()

    db.add(RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=expires_at,
    ))
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=LoginResponse)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access + refresh token pair."""
    stored = db.query(RefreshToken).filter(RefreshToken.token == data.refresh_token).first()

    if not stored or stored.is_revoked:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if stored.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh token expired, please log in again")

    # revoke the old token and issue a new pair (token rotation)
    stored.is_revoked = True

    new_access_token = create_access_token({"sub": str(stored.user_id), "role": stored.user.role})
    new_refresh_token, new_expires_at = generate_refresh_token()

    db.add(RefreshToken(
        user_id=stored.user_id,
        token=new_refresh_token,
        expires_at=new_expires_at,
    ))
    db.commit()

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@router.post("/logout")
def logout(
    data: RefreshRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the refresh token — client should discard the access token."""
    stored = db.query(RefreshToken).filter(
        RefreshToken.token == data.refresh_token,
        RefreshToken.user_id == current_user.id,
    ).first()

    if stored:
        stored.is_revoked = True
        db.commit()

    return {"message": "Logged out successfully"}


@router.post("/change-password")
def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(data.new_password)

    # revoke all refresh tokens on password change
    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id,
        RefreshToken.is_revoked == False,
    ).update({"is_revoked": True})

    db.commit()
    return {"message": "Password updated successfully"}
