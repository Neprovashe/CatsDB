import requests
import json

url = "https://mewgenics.wiki.gg/api.php"

params = {
    "action": "cargoquery",
    "format": "json",
    "tables": "Mutations",
    "fields": "Identifier,Title,Description,Tag,Buffs,Debuffs,Effects,Type,BodyPart",
    "limit": 500
}

all_mutations = []

while True:
    response = requests.get(url, params=params)
    response.raise_for_status()

    data = response.json()

    rows = data.get("cargoquery", [])
    all_mutations.extend(rows)

    print(f"Получено: {len(all_mutations)}")

    # Если больше страниц нет
    if "continue" not in data:
        break

    # Используем параметры продолжения от API
    params.update(data["continue"])

with open("mewgenics_mutations.json", "w", encoding="utf-8") as f:
    json.dump(all_mutations, f, ensure_ascii=False, indent=2)

print(f"\nГотово! Всего записей: {len(all_mutations)}")