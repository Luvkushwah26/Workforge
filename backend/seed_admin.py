"""
Creates the first admin account so you can log in to a brand new install.

Usage:
    python seed_admin.py

Run this once, after installing dependencies and before starting the server
for the first time. Safe to re-run - it does nothing if an admin already
exists.
"""
import getpass

from app.auth.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.user import User, UserRole

Base.metadata.create_all(bind=engine)


def main():
    db = SessionLocal()
    try:
        if db.query(User).filter(User.role == UserRole.admin).first():
            print("An admin user already exists. Nothing to do.")
            return

        print("Create the first WorkForge admin account:")
        name = input("Full name: ").strip()
        username = input("Username: ").strip()
        email = input("Email: ").strip()
        password = getpass.getpass("Password (min 8 characters): ")

        if len(password) < 8:
            print("Password must be at least 8 characters. Aborting.")
            return

        admin = User(
            name=name,
            username=username,
            email=email,
            role=UserRole.admin,
            hashed_password=hash_password(password),
        )
        db.add(admin)
        db.commit()
        print(f"Admin account '{username}' created. You can now log in.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
