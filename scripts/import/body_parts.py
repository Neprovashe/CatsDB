from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import sqlite3

conn = sqlite3.connect(ROOT / "cat_tracker.db")
cursor = conn.cursor()
BoPa = [
    ("Body", 0),
    ("Ear", 1),
    ("Eye", 1),
    ("Eyebrow", 1),
    ("Head", 0),
    ("Leg", 1),
    ("Hand", 1),
    ("Mouth", 0),
    ("Tail", 0),
    ("Fur", 0)
]

cursor.executemany("""
    INSERT OR IGNORE INTO BodyParts (BodyPart, Paired)
    VALUES (?, ?)
""", BoPa)

conn.commit()
conn.close()
