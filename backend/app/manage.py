"""Account and network checks, run from backend/:

    python -m app.manage set-password shipper   asks for the new password
    python -m app.manage check-network          fails while the API is unsafe to open to other devices
"""
import argparse
import getpass
import sys

from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.core.security import hash_password, verify_password
from app.db.init_db import init_db
from app.db.models import User
from app.db.session import SessionLocal

SEEDED = {"admin": "admin123", "shipper": "shipper123"}
MIN_LENGTH = 8


def set_password(db: Session, username: str, password: str) -> None:
    if len(password) < MIN_LENGTH or password in SEEDED.values():
        raise ValueError(f"Use at least {MIN_LENGTH} characters and not a default password")
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise ValueError(f"No account named {username}")
    user.hashed_password = hash_password(password)
    db.commit()


def network_problems(db: Session) -> list[str]:
    """What anyone on the network could use to get in, because it is public in the repository."""
    problems = [f"account '{name}' still has its default password: python -m app.manage set-password {name}"
                for name, password in SEEDED.items()
                if (user := db.query(User).filter(User.username == name).first())
                and verify_password(password, user.hashed_password)]
    if settings.SECRET_KEY == Settings.model_fields["SECRET_KEY"].default:
        problems.append("SECRET_KEY still has its default value")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("set-password").add_argument("username")
    commands.add_parser("check-network")
    args = parser.parse_args()
    init_db()
    with SessionLocal() as db:
        if args.command == "check-network":
            problems = network_problems(db)
            for problem in problems:
                print(f"Not opening the API to the network: {problem}", file=sys.stderr)
            return 1 if problems else 0
        password = getpass.getpass(f"New password for {args.username}: ")
        if password != getpass.getpass("Repeat it: "):
            print("The passwords differ; nothing was changed", file=sys.stderr)
            return 1
        try:
            set_password(db, args.username, password)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        print("Password changed")
        return 0


if __name__ == "__main__":
    sys.exit(main())
