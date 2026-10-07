import json
import sqlite3

conn = sqlite3.connect("cat_tracker.db")
cursor = conn.cursor()

with open("mutations_clean.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for row in data:
    mutation = row["title"]

    cursor.execute("""
        INSERT OR IGNORE INTO Mutations
        (Identifier, Name, Description, Tag, Buffs, Debuffs, Effects, Type, BodyPart)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        mutation["Identifier"],
        mutation["Title"],
        mutation["Description"],
        mutation["Tag"],
        mutation["Buffs"],
        mutation["Debuffs"],
        mutation["Effects"],
        mutation["Type"],
        mutation["BodyPart"]
    ))

conn.commit()
conn.close()

print(f"Inserted {len(data)} mutations")