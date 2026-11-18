from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import json
import sqlite3

DB = ROOT / "cat_tracker.db"
JSON_FILE = ROOT / "data" / "clean" / "mewgenics_clean_passives.json"

conn = sqlite3.connect(DB)
cursor = conn.cursor()

with open(JSON_FILE, "r", encoding="utf-8") as f:
    passives = json.load(f)

for passive in passives:
    cursor.execute("""
        INSERT OR IGNORE INTO Passives (
            ID,
            Name,
            Class,
            Description,
            UpgradeDescription,
            Tags,
            StatusEffects,
            UpgradeStatusEffects
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        passive["ID"],
        passive["Name"],
        passive["Class"],
        passive["Description"],
        passive["UpgradeDescription"],
        passive["Tags"],
        passive["StatusEffects"],
        passive["UpgradeStatusEffects"]
    ))

conn.commit()
conn.close()

print(f"Imported {len(passives)} passives")