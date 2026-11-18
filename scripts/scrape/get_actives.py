import requests
import json
import re
import time

url = "https://mewgenics.wiki.gg/api.php"

session = requests.Session()

session.headers.update({
    "User-Agent": "MewgenicsActiveAbilitiesParser/1.0"
})


def get_request(params):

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
# 1. Получаем ВСЕ Active Abilities
# =========================================================

print("Получаем список Active Abilities...")

all_rows = []

offset = 0
batch_size = 500

while True:

    params = {
        "action": "cargoquery",
        "format": "json",
        "tables": "ActiveAbilities",
        "fields": "_pageName,ID,Class,Description,StatusEffects,UnlockMethod",
        "limit": batch_size,
        "offset": offset
    }

    response = get_request(params)
    data = response.json()

    rows = data.get("cargoquery", [])

    print(
        f"Получено: {len(rows)} "
        f"(offset {offset})"
    )

    if not rows:
        break

    all_rows.extend(rows)

    # Если получили меньше 500,
    # значит это последняя партия
    if len(rows) < batch_size:
        break

    offset += batch_size

    time.sleep(1)


print()
print(f"Всего найдено Active Abilities: {len(all_rows)}")


# =========================================================
# 2. Получаем данные страниц
# =========================================================

all_abilities = []

total = len(all_rows)

for i, row in enumerate(all_rows, 1):

    page_name = row["title"]["_pageName"]

    print(f"[{i}/{total}] {page_name}")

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
        time.sleep(0.3)
        continue

    wikitext = data["parse"]["wikitext"]["*"]
    name = data["parse"]["title"]


    # =====================================================
    # Ищем Infobox/Active Ability
    # =====================================================

    match = re.search(
        r"\{\{Infobox/Active Ability(.*?)(?:\n\}\})",
        wikitext,
        re.DOTALL
    )

    if not match:

        print("  Infobox не найден")
        time.sleep(0.3)
        continue

    infobox = match.group(1)


    # =====================================================
    # Получение поля
    # =====================================================

    def get_field(field):

        pattern = rf"\|\s*{re.escape(field)}\s*=\s*(.*)"

        result = re.search(
            pattern,
            infobox
        )

        if result:
            return result.group(1).strip()

        return ""


    # =====================================================
    # Создаём запись
    # =====================================================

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

    time.sleep(0.3)


# =========================================================
# 3. Сохраняем JSON
# =========================================================

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
output_file = ROOT / "data" / "raw" / "mewgenics_active_abilities.json"

with open(
    output_file,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        all_abilities,
        f,
        ensure_ascii=False,
        indent=2
    )


# =========================================================
# 4. Итог
# =========================================================

print()
print("=" * 50)
print("Готово!")
print(f"Найдено в Cargo: {len(all_rows)}")
print(f"Успешно обработано: {len(all_abilities)}")
print(f"Файл: {output_file}")
print("=" * 50)