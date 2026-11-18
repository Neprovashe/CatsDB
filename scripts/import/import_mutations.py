import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
JSON_FILE = BASE_DIR / "data" / "clean" / "mewgenics_clean_mutations.json"
DB_FILE = BASE_DIR / "cat_tracker.db"

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

with open(JSON_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

for row in data:
    # Support both original and cleaned JSON structures.
    mutation = row.get("title", row)

    identifier = mutation.get("Identifier")
    if not identifier:
        continue

    name = mutation.get("Title") or identifier

    cursor.execute("""
        INSERT INTO Mutations (
            Identifier,
            Name,
            Description,
            Tag,
            Buffs,
            Debuffs,
            Effects,
            Type,
            BodyPart
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(Identifier) DO UPDATE SET
            Name = excluded.Name,
            Description = excluded.Description,
            Tag = excluded.Tag,
            Buffs = excluded.Buffs,
            Debuffs = excluded.Debuffs,
            Effects = excluded.Effects,
            Type = excluded.Type,
            BodyPart = excluded.BodyPart
    """, (
        identifier,
        name,
        mutation.get("Description", ""),
        mutation.get("Tag", ""),
        mutation.get("Buffs", ""),
        mutation.get("Debuffs", ""),
        mutation.get("Effects", ""),
        mutation.get("Type") or "Mutation",
        mutation.get("BodyPart") or "Unknown"
    ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM Mutations")
print(f"Mutations in database: {cursor.fetchone()[0]}")

conn.close()