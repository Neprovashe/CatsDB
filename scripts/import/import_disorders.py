from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import sqlite3
import json

db_path = ROOT / "cat_tracker.db"
json_path = ROOT / "data" / "clean" / "mewgenics_clean_disorders.json"

# Read JSON
with open(json_path, "r", encoding="utf-8") as f:
    disorders = json.load(f)

# Connect to database
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create table if it doesn't exist
cursor.execute("""
CREATE TABLE IF NOT EXISTS Disorders (
    DisorderID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT,
    Description TEXT
)
""")

# Import disorders
cursor.executemany("""
    INSERT INTO Disorders (Name, Description)
    VALUES (?, ?)
""", [
    (
        disorder.get("Name", ""),
        disorder.get("Description", "")
    )
    for disorder in disorders
])

conn.commit()

# Verify import
cursor.execute("SELECT COUNT(*) FROM Disorders")
count = cursor.fetchone()[0]

print(f"Disorders in JSON: {len(disorders)}")
print(f"Disorders in database: {count}")

conn.close()