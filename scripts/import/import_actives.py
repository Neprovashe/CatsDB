from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import sqlite3
import json

# Database and JSON paths
db_path = ROOT / "cat_tracker.db"
json_path = ROOT / "data" / "clean" / "mewgenics_clean_actives.json"

# Read JSON
with open(json_path, "r", encoding="utf-8") as f:
    abilities = json.load(f)

# Connect to database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create table if it doesn't exist
cursor.execute("""
CREATE TABLE IF NOT EXISTS Skills (
    SkillID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL,
    ID TEXT UNIQUE,
    Class TEXT,
    Description TEXT,
    UpgradeDescription TEXT,
    Tags TEXT,
    StatusEffects TEXT,
    UpgradeStatusEffects TEXT
)
""")

# Import abilities
query = """
INSERT INTO Skills (
    Name,
    ID,
    Class,
    Description,
    UpgradeDescription,
    Tags,
    StatusEffects,
    UpgradeStatusEffects
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(ID) DO UPDATE SET
    Name = excluded.Name,
    Class = excluded.Class,
    Description = excluded.Description,
    UpgradeDescription = excluded.UpgradeDescription,
    Tags = excluded.Tags,
    StatusEffects = excluded.StatusEffects,
    UpgradeStatusEffects = excluded.UpgradeStatusEffects
"""

for ability in abilities:
    cursor.execute(query, (
        ability.get("Name", ""),
        ability.get("ID", ""),
        ability.get("Class", ""),
        ability.get("Description", ""),
        ability.get("UpgradeDescription", ""),
        ability.get("Tags", ""),
        ability.get("StatusEffects", ""),
        ability.get("UpgradeStatusEffects", "")
    ))

conn.commit()

# Verify import
cursor.execute("SELECT COUNT(*) FROM Skills")
count = cursor.fetchone()[0]

print(f"JSON abilities: {len(abilities)}")
print(f"Abilities in Skills table: {count}")

conn.close()