"""
Run once to create the first admin account.
Usage: python seed_admin.py
"""
from app.db.session import SessionLocal
from app.models.user import User, UserRole
from app.core.security import hash_password

ADMIN_EMAIL = "admin@vendorpay.com"
ADMIN_PASSWORD = "changeme123"

db = SessionLocal()

if db.query(User).filter(User.email == ADMIN_EMAIL).first():
    print(f"Admin {ADMIN_EMAIL} already exists.")
else:
    db.add(User(
        email=ADMIN_EMAIL,
        hashed_password=hash_password(ADMIN_PASSWORD),
        role=UserRole.admin,
    ))
    db.commit()
    print(f"Admin created: {ADMIN_EMAIL}")

db.close()
