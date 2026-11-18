from pathlib import Path
import requests
import json
import time

url = "https://mewgenics.wiki.gg/api.php"

session = requests.Session()
session.headers.update({
    "User-Agent": "MewgenicsMutationsParser/1.0"
})

def get_request(params):
    while True:
        try:
            response = session.get(url, params=params, timeout=30)

            if response.status_code == 429:
                print("Rate limit! Waiting 10 seconds...")
                time.sleep(10)
                continue

            response.raise_for_status()
            data = response.json()

            if "error" in data:
                raise RuntimeError(data["error"])

            return data

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ) as e:
            print(f"Connection error: {e}")
            time.sleep(5)


# =========================================================
# Get all mutations in batches
# =========================================================

all_mutations = []
offset = 0
batch_size = 500
seen_ids = set()

while True:
    params = {
        "action": "cargoquery",
        "format": "json",
        "tables": "Mutations",
        "fields": "Identifier,Title,Description,Tag,Buffs,Debuffs,Effects,Type,BodyPart",
        "limit": batch_size,
        "offset": offset
    }

    data = get_request(params)
    rows = data.get("cargoquery", [])

    print(f"Offset {offset}: received {len(rows)} records")

    if not rows:
        break

    for row in rows:
        mutation = row["title"]
        identifier = mutation.get("Identifier", "")

        if identifier and identifier in seen_ids:
            continue

        if identifier:
            seen_ids.add(identifier)

        all_mutations.append(row)

    if len(rows) < batch_size:
        break

    offset += batch_size
    time.sleep(1)


# =========================================================
# Check which body parts were retrieved
# =========================================================

body_parts = {}

for row in all_mutations:
    mutation = row["title"]
    part = mutation.get("BodyPart", "Unknown")
    body_parts[part] = body_parts.get(part, 0) + 1

print("\nMutations by BodyPart:")

for part, count in sorted(body_parts.items()):
    print(f"{part}: {count}")


# =========================================================
# Save JSON
# =========================================================

with open(Path(__file__).resolve().parents[2] / "data" / "raw" / "mewgenics_mutations.json", "w", encoding="utf-8") as f:
    json.dump(all_mutations, f, ensure_ascii=False, indent=2)

print(f"\nTotal unique mutations: {len(all_mutations)}")
print("Saved to mewgenics_mutations.json")