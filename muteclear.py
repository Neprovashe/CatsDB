import json
import re
from bs4 import BeautifulSoup


def clean_text(text):
    if not text:
        return ""

    # Убираем HTML
    text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)

    # Убираем MediaWiki изображения целиком
    text = re.sub(r"\[\[File:[^\]]*\]\]", "", text, flags=re.IGNORECASE)

    # [[Page|Text]] -> Text
    text = re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", text)

    # [[Page]] -> Page
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)

    # Убираем оставшиеся параметры вида link=..., alt=...
    text = re.sub(r"\b(?:link|alt|class|middle|x\d+|size)\s*=[^| ]*\|?", "", text)

    # Лишние пробелы
    text = re.sub(r"\s+", " ", text)

    return text.strip()


with open("mewgenics_mutations.json", "r", encoding="utf-8") as f:
    data = json.load(f)


for row in data:
    mutation = row["title"]

    for field in ["Description", "Buffs", "Debuffs", "Effects"]:
        mutation[field] = clean_text(mutation.get(field, ""))


with open("mutations_clean.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)


print(f"Готово! Обработано мутаций: {len(data)}")