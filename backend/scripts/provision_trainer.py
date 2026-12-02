"""Create a trainer profile and provision its private login credentials.

Run only from a trusted admin workstation after the database migrations:
    python scripts/provision_trainer.py --name "Alex Smith" --qualification CERT-123
"""
import argparse
import asyncio
import getpass
import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from pydantic import EmailStr, TypeAdapter  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.models.trainer import Trainer  # noqa: E402


async def main() -> None:
    parser = argparse.ArgumentParser(description="Provision a trainer login account")
    parser.add_argument("--name", required=True, help="Trainer's full name")
    parser.add_argument("--qualification", required=True, help="Certificate or qualification reference")
    parser.add_argument("--training-focus", default=None, help="Optional training focus")
    args = parser.parse_args()
    if not args.name.strip() or not args.qualification.strip():
        parser.error("Name and qualification reference must not be blank.")

    email = input("Trainer email: ").strip().lower()
    try:
        email = str(TypeAdapter(EmailStr).validate_python(email))
    except Exception:
        parser.error("Enter a valid email address.")

    password = getpass.getpass("Temporary password (8+ characters, include letters and digits): ")
    if len(password) < 8 or len(password) > 64 or not re.search(r"[^\W\d_]", password) or not re.search(r"\d", password):
        parser.error("Password must be 8-64 characters and contain a letter and a digit.")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        parser.error("Passwords do not match.")

    async with AsyncSessionLocal() as db:
        trainer = (await db.execute(
            select(Trainer).where(Trainer.qualification_reference == args.qualification.strip())
        )).scalar_one_or_none()
        if trainer and (trainer.email or trainer.password_hash):
            parser.error("This trainer already has login credentials; refusing to overwrite them.")
        if trainer is None:
            trainer = Trainer(
                full_name=args.name.strip(),
                training_focus=args.training_focus.strip() if args.training_focus else None,
                qualification_reference=args.qualification.strip(),
            )
            db.add(trainer)
        trainer.email = email
        trainer.password_hash = hash_password(password)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            parser.error("That email or qualification reference is already in use.")
        print(f"Trainer account provisioned for {trainer.full_name} (ID {trainer.trainer_id}).")


if __name__ == "__main__":
    asyncio.run(main())
