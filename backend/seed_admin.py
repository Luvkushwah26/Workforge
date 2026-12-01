"""
Creates the first admin account so you can log in to a brand new install.

Usage (interactive, for local dev):
    python seed_admin.py

Usage (non-interactive, for hosts without an interactive shell, e.g. a
one-off Render job): set these environment variables, then run the script:
    ADMIN_NAME, ADMIN_USERNAME, ADMIN_EMAIL, ADMIN_PASSWORD

Safe to re-run either way - it does nothing if an admin already exists.
"""
import getpass
import os

from app.auth.security import hash_password
from app.database import SessionLocal, engine
from app.utils.migrations import require_schema_current
from app.models.user import User, UserRole

def main():
    require_schema_current(engine)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.role == UserRole.admin).first():
            print("An admin user already exists. Nothing to do.")
            return

        env_values = {
            "name": os.getenv("ADMIN_NAME"),
            "username": os.getenv("ADMIN_USERNAME"),
            "email": os.getenv("ADMIN_EMAIL"),
            "password": os.getenv("ADMIN_PASSWORD"),
        }

        if all(env_values.values()):
            print("Creating admin account from ADMIN_* environment variables.")
            name, username, email, password = (
                env_values["name"],
                env_values["username"],
                env_values["email"],
                env_values["password"],
            )
        else:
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
