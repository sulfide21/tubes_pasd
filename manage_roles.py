"""
manage_roles.py — CLI utility for managing user roles.

Requires direct server/filesystem access to run. There is intentionally
no web endpoint for this — server access is the authorization mechanism.

Usage (activate venv first):
  python manage_roles.py list
  python manage_roles.py promote <email>
  python manage_roles.py demote  <email>

Examples:
  python manage_roles.py list
  python manage_roles.py promote someone@example.com
  python manage_roles.py demote  admin@example.com
"""

import sys
from app import app, db, User


def cmd_list():
    with app.app_context():
        admins = User.query.filter_by(role="admin").order_by(User.email).all()
        users  = User.query.filter_by(role="user").order_by(User.email).all()

        print(f"\n{'='*40}")
        print(f"  ADMINS ({len(admins)})")
        print(f"{'='*40}")
        for u in admins:
            print(f"  {u.email:<35}  {u.display_name}")

        print(f"\n{'='*40}")
        print(f"  USERS ({len(users)})")
        print(f"{'='*40}")
        for u in users:
            print(f"  {u.email:<35}  {u.display_name}")
        print()


def cmd_promote(email):
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if not user:
            print(f"[ERROR] No account found with email: {email}")
            sys.exit(1)
        if user.role == "admin":
            print(f"[INFO]  {email} is already an admin — no change made.")
            return
        confirm = input(f"Promote '{user.display_name}' ({email}) to admin? [y/N]: ").strip().lower()
        if confirm != "y":
            print("[CANCELLED]")
            return
        user.role = "admin"
        db.session.commit()
        print(f"[OK]    {email} is now an admin.")


def cmd_demote(email):
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if not user:
            print(f"[ERROR] No account found with email: {email}")
            sys.exit(1)
        if user.role == "user":
            print(f"[INFO]  {email} is already a regular user — no change made.")
            return

        remaining_admins = User.query.filter_by(role="admin").count()
        if remaining_admins <= 1:
            print("[ERROR] Cannot demote the last admin — there would be no admin left.")
            sys.exit(1)

        confirm = input(f"Demote '{user.display_name}' ({email}) to regular user? [y/N]: ").strip().lower()
        if confirm != "y":
            print("[CANCELLED]")
            return
        user.role = "user"
        db.session.commit()
        print(f"[OK]    {email} is now a regular user.")


USAGE = """
Usage:
  python manage_roles.py list
  python manage_roles.py promote <email>
  python manage_roles.py demote  <email>
"""

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    cmd = sys.argv[1].lower()

    if cmd == "list":
        cmd_list()

    elif cmd == "promote":
        if len(sys.argv) < 3:
            print("[ERROR] Email required.\n  python manage_roles.py promote <email>")
            sys.exit(1)
        cmd_promote(sys.argv[2])

    elif cmd == "demote":
        if len(sys.argv) < 3:
            print("[ERROR] Email required.\n  python manage_roles.py demote <email>")
            sys.exit(1)
        cmd_demote(sys.argv[2])

    else:
        print(f"[ERROR] Unknown command: '{cmd}'{USAGE}")
        sys.exit(1)
