# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Accounts of MyNotesPlus from the command line (the first administrator is made here; also for a forgotten password).

    python manage_users.py create-admin NAME            first administrator (asks for the password)
    python manage_users.py create NAME [--role admin]   another account (a "user" by default)
    python manage_users.py list                         who exists
    python manage_users.py reset-password NAME          a new temporary password, the person must change it
    python manage_users.py disable NAME | enable NAME   switch an account off / on
    python manage_users.py delete NAME [--yes]          delete the account WITH all its notes and pictures

Roles: admin (manages accounts) and user. Everybody has their own private notes.

Options:  --name "Full Name"   how the name is shown        --generate   make a temporary password for me
          --final              the password is final: the person does not have to change it at the first login
          --hosted             use the data folder of the hosting (~/mynotesplus-data)

The first administrator takes over the folders and notes that were made before there were accounts.
Passwords are stored as hashes and are never shown again; a temporary password must be changed at the first login.
"""
import argparse
import getpass
import os
import shutil
import sys

if "--hosted" in sys.argv:      # the same folder wsgi.py uses; must be set before the settings are read
    os.environ.setdefault("MYNOTES_DATA_DIR", os.path.expanduser("~/mynotesplus-data"))

from mynotes.config import Config  # noqa: E402
from mynotes.database import Database  # noqa: E402
from mynotes.picture_store import PictureStore  # noqa: E402
from mynotes.user_repository import DuplicateUser, UserRepository  # noqa: E402
from mynotes.workspace import Workspaces  # noqa: E402


def read_password(users, username, generate):
    """(password, must_change). Temporary passwords must be changed at the first login."""
    if generate:
        return users.generate_password(), True
    from_env = os.environ.get("MYNOTES_NEW_PASSWORD")          # for scripts
    if from_env is not None:
        return from_env, False
    first = getpass.getpass(f"Password for {username} ({users.MIN_PASSWORD}+ characters, nothing is shown): ")
    if first != getpass.getpass("Again: "):
        raise SystemExit("The two passwords are different. Nothing changed.")
    return first, False


def show_credentials(username, password, temporary):
    print(f"\n  Name:      {username}\n  Password:  {password}")
    if temporary:
        print("  (temporary: the person must choose their own password at the first login. Shown only once.)")
    print()


def main():
    parser = argparse.ArgumentParser(description="MyNotesPlus accounts", add_help=True)
    parser.add_argument("command", choices=["create-admin", "create", "list", "reset-password", "disable", "enable", "delete"])
    parser.add_argument("username", nargs="?")
    parser.add_argument("--role", choices=UserRepository.ROLES, default="user")
    parser.add_argument("--name", default="")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--hosted", action="store_true")
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args()

    db = Database(Config.DB_FILE)
    users = UserRepository(db)

    if args.command == "list":
        stats = users.stats()
        print(f"{'id':>3}  {'name':<20} {'role':<7} {'status':<9} {'folders':>7} {'notes':>6}  last login")
        for user in users.all():
            counts = stats.get(user["id"], {})
            status = "OFF" if user["disabled"] else ("new" if user["must_change"] else "ok")
            print(f"{user['id']:>3}  {user['username']:<20} {user['role']:<7} {status:<9} {counts.get('folders', 0):>7} {counts.get('notes', 0):>6}  {user['last_login'] or '-'}")
        if not users.count():
            print("(no accounts yet: the app is open to everybody. Run create-admin.)")
        return 0

    if not args.username:
        parser.error("this command needs a NAME")

    if args.command in ("create-admin", "create"):
        role = "admin" if args.command == "create-admin" else args.role
        first_account = users.count() == 0
        password, temporary = read_password(users, args.username, args.generate)
        if args.command == "create" and not args.final:
            temporary = True                                    # somebody else chose / was given it: they must change it
        try:
            user_id = users.add(args.username, args.name, role, password, must_change=temporary)
        except (DuplicateUser, ValueError) as problem:
            print(problem)
            return 1
        print(f"Account created: {args.username} ({role})")
        if first_account:                                       # notes made before accounts existed belong to the first one
            if os.path.exists(Config.DB_FILE):
                shutil.copy2(Config.DB_FILE, Config.DB_FILE + ".before-accounts")
            moved = users.adopt_orphans(user_id)
            print(f"The {moved} existing folders (and their notes) now belong to {args.username}. "
                  f"A copy of the old database is in {Config.DB_FILE}.before-accounts")
        if args.generate or args.command == "create":
            show_credentials(args.username, password, temporary)
        return 0

    user = users.by_name(args.username)
    if user is None:
        print(f'No account named "{args.username}".')
        return 1

    if args.command == "reset-password":
        password, _ = read_password(users, user["username"], args.generate)
        try:
            users.set_password(user["id"], password, must_change=not args.final)
        except ValueError as problem:
            print(problem)
            return 1
        print("Password changed; every login of that person has ended." + ("" if args.final else " They must choose a new one at the next login."))
        if args.generate:
            show_credentials(user["username"], password, True)
        return 0

    if args.command in ("disable", "enable"):
        if args.command == "disable" and users.would_leave_no_admin(user["id"]):
            print("There must be at least one active administrator.")
            return 1
        users.update(user["id"], disabled=(args.command == "disable"))
        print(f"{user['username']}: {'switched off' if args.command == 'disable' else 'switched on'}")
        return 0

    if args.command == "delete":
        if users.would_leave_no_admin(user["id"]):
            print("There must be at least one active administrator.")
            return 1
        stats = users.stats().get(user["id"], {})
        if not args.yes:
            answer = input(f"Delete {user['username']} with {stats.get('folders', 0)} folders and {stats.get('notes', 0)} notes? "
                           "This cannot be undone. Type the name to confirm: ")
            if answer.strip() != user["username"]:
                print("Nothing deleted.")
                return 1
        workspaces = Workspaces(db, PictureStore(Config.UPLOAD_DIR), Config)
        files = workspaces.erase_user(users, user["id"])
        print(f"Deleted {user['username']} ({files} picture files removed).")
        return 0


if __name__ == "__main__":
    sys.exit(main())
