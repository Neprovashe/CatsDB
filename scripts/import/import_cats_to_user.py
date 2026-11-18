"""Copy the cats stored in the template cat_tracker.db into one user's database.

Usage: python scripts/import/import_cats_to_user.py <username>
The user must already be registered. Refuses if the user already has cats.
"""
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import app as tracker


def main(username):
    with tracker.get_users_db() as conn:
        row = conn.execute("SELECT UserID FROM Users WHERE Username=?", (username,)).fetchone()
    if row is None:
        sys.exit(f"No such user: {username}. Register in the app first.")

    path = tracker.user_db_path(row["UserID"])
    if not os.path.exists(path):
        tracker.create_user_db(row["UserID"])

    conn = sqlite3.connect(path)
    try:
        if conn.execute("SELECT COUNT(*) FROM Cats").fetchone()[0]:
            sys.exit(f"{username} already has cats; refusing to import.")
        conn.execute("ATTACH DATABASE ? AS src", (tracker.DB_PATH,))
        conn.execute("PRAGMA foreign_keys = OFF")
        # Parents before children is irrelevant with FK checks off; copy all rows as-is.
        for table in reversed(tracker.CAT_TABLES):  # Cats first
            conn.execute(f"INSERT INTO main.{table} SELECT * FROM src.{table}")
        conn.commit()
        n = conn.execute("SELECT COUNT(*) FROM Cats").fetchone()[0]
        bad = conn.execute("PRAGMA foreign_key_check").fetchall()
        conn.execute("DETACH DATABASE src")
    finally:
        conn.close()
    print(f"Imported {n} cats into {username}'s database.")
    if bad:
        print(f"Warning: {len(bad)} foreign key problems (already present in the template data?).")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
