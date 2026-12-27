"""Usage: python -m app.make_admin you@example.com"""
import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User

with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == sys.argv[1].strip().lower()))
    if not user:
        sys.exit("No user with that email. Register first.")
    user.role = "admin"
    db.commit()
    print(user.email, "is now an admin")
