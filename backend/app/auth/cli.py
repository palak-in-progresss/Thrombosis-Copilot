"""Safe initial-user provisioning CLI (no hardcoded defaults or public registration)."""

import argparse
from getpass import getpass
import os
import sys

from app.auth.service import UserProvisioningError, provision_user, purge_stale_sessions
from app.config import get_settings
from app.db.session import commit_session_fail_closed, get_database_manager


def main(argv: list[str] | None = None) -> int:
    """Provision or rotate credentials for an authorized demo operator."""
    parser = argparse.ArgumentParser(
        prog="python -m app.auth.cli",
        description="Provision an authorized Thrombosis Copilot demo account (Argon2id).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    prov = sub.add_parser("provision-user", help="Create or update an authorized operator user.")
    prov.add_argument("--username", required=True, help="Operator username (3-64 safe chars).")
    prov.add_argument(
        "--role",
        default="research_reviewer",
        choices=("research_reviewer", "admin"),
        help="Authorized non-clinical role (default: research_reviewer).",
    )
    prov.add_argument(
        "--password-env",
        default=None,
        help="Name of environment variable containing password (for non-interactive setup).",
    )
    prov.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read password cleanly from stdin instead of interactive prompt.",
    )
    prov.add_argument(
        "--update-password",
        action="store_true",
        help="Rotate password if the username already exists.",
    )

    clean = sub.add_parser(
        "cleanup-sessions",
        help="Safely delete bounded expired or revoked sessions beyond retention grace window.",
    )
    clean.add_argument(
        "--grace-seconds",
        type=int,
        default=3600,
        help="Retention grace window after expiry or revocation in seconds (default: 3600).",
    )
    clean.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Maximum stale session rows to remove in one run (default: 500).",
    )

    args = parser.parse_args(argv)
    if args.command == "cleanup-sessions":
        settings = get_settings()
        session_factory = get_database_manager().get_session_factory(settings=settings)
        session = session_factory()
        try:
            deleted = purge_stale_sessions(
                session,
                grace_seconds=args.grace_seconds,
                max_rows=args.limit,
            )
            commit_session_fail_closed(session)
            print(f"SUCCESS: Purged {deleted} stale session row(s).")
            return 0
        except Exception as exc:
            if session.in_transaction():
                session.rollback()
            print(f"ERROR: Session cleanup failed ({type(exc).__name__}).", file=sys.stderr)
            return 1
        finally:
            session.close()

    if args.command != "provision-user":
        return 2

    if args.password_env:
        password = os.getenv(args.password_env, "")
        if not password:
            print(
                f"ERROR: Environment variable '{args.password_env}' is unset or empty.",
                file=sys.stderr,
            )
            return 1
    elif args.password_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        first = getpass("Enter password (min 12 chars): ")
        confirm = getpass("Confirm password: ")
        if first != confirm:
            print("ERROR: Passwords did not match.", file=sys.stderr)
            return 1
        password = first

    settings = get_settings()
    session_factory = get_database_manager().get_session_factory(settings=settings)
    session = session_factory()
    try:
        user, outcome = provision_user(
            session,
            username=args.username,
            password=password,
            role=args.role,
            update_existing_password=bool(args.update_password),
        )
        commit_session_fail_closed(session)
        print(
            f"SUCCESS: User '{user.username}' ({outcome}, role='{user.role}', id={user.id})."
        )
        return 0
    except UserProvisioningError as exc:
        if session.in_transaction():
            session.rollback()
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        if session.in_transaction():
            session.rollback()
        print(f"ERROR: Provisioning failed ({type(exc).__name__}).", file=sys.stderr)
        return 1
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
