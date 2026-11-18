from pathlib import Path
import requests
import json
import re
import time

url = "https://mewgenics.wiki.gg/api.php"

# Одна сессия для всех запросов
session = requests.Session()

session.headers.update({
    "User-Agent": "MewgenicsPassiveAbilitiesParser/1.0"
})


def get_request(params):
    """Отправляет запрос с повторными попытками."""
    
    while True:
        try:
            response = session.get(
                url,
                params=params,
                timeout=30
            )

            if response.status_code == 429:
                print("  Rate limit! Ждём 10 секунд...")
                time.sleep(10)
                continue

            response.raise_for_status()
            return response

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ) as e:
            print(f"  Ошибка соединения: {e}")
            print("  Повтор через 5 секунд...")
            time.sleep(5)


# =========================================================
# Получаем список пассивных способностей
# =========================================================

params = {
    "action": "cargoquery",
    "format": "json",
    "tables": "PassiveAbilities",
    "fields": "_pageName,ID,Class,Description,StatusEffects,UnlockMethod",
    "limit": 500
}

all_rows = []

while True:

    response = get_request(params)

    data = response.json()

    rows = data.get("cargoquery", [])
    all_rows.extend(rows)

    print(f"Получено из Cargo: {len(all_rows)}")

    if "continue" not in data:
        break

    params.update(data["continue"])

    # Небольшая пауза между запросами
    time.sleep(1)


# =========================================================
# Получаем UpgradeDescription из страниц
# =========================================================

all_abilities = []

for i, row in enumerate(all_rows, 1):

    page_name = row["title"]["_pageName"]

    print(f"[{i}/{len(all_rows)}] {page_name}")

    params = {
        "action": "parse",
        "page": page_name,
        "prop": "wikitext",
        "format": "json"
    }

    response = get_request(params)

    data = response.json()

    if "parse" not in data:
        print("  Ошибка: страница не найдена")
        time.sleep(1)
        continue

    wikitext = data["parse"]["wikitext"]["*"]
    name = data["parse"]["title"]

    # Ищем Infobox/Passive Ability
    match = re.search(
        r"\{\{Infobox/Passive Ability(.*?)(?:\n\}\})",
        wikitext,
        re.DOTALL
    )

    if not match:
        print("  Infobox не найден")
        time.sleep(1)
        continue

    infobox = match.group(1)

    def get_field(field):
        pattern = rf"\|\s*{re.escape(field)}\s*=\s*(.*)"
        result = re.search(pattern, infobox)

        if result:
            return result.group(1).strip()

        return ""

    ability = {
        "Name": name,
        "ID": get_field("ID"),
        "Class": get_field("Class"),
        "Description": get_field("Description"),
        "UpgradeDescription": get_field("UpgradeDescription"),
        "Tags": get_field("Tags"),
        "StatusEffects": get_field("StatusEffects"),
        "UpgradeStatusEffects": get_field("UpgradeStatusEffects")
    }

    all_abilities.append(ability)

    # Пауза между запросами
    time.sleep(1)


# =========================================================
# Сохраняем JSON
# =========================================================

with open(
    Path(__file__).resolve().parents[2] / "data" / "raw" / "mewgenics_passive_abilities.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        all_abilities,
        f,
        ensure_ascii=False,
        indent=2
    )

print(f"\nГотово! Всего способностей: {len(all_abilities)}")