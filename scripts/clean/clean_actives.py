import json
import re
import html
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "raw" / "mewgenics_active_abilities.json"
OUTPUT_FILE = BASE_DIR / "data" / "clean" / "mewgenics_clean_actives.json"


def clean_text(text):
    if not text:
        return ""

    text = html.unescape(text)

    # Convert line breaks to spaces.
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)

    # Remove remaining HTML tags.
    text = re.sub(r"<[^>]*>", "", text)

    # Remove flavor-text templates but keep their contents.
    text = re.sub(
        r"\{\{\s*flav\s*\|\s*(.*?)\}\}",
        r"\1",
        text,
        flags=re.IGNORECASE
    )

    # Convert Icon templates to their readable icon names.
    text = re.sub(
        r"\{\{\s*Icon\s*\|\s*([^|}]+).*?\}\}",
        r"\1",
        text,
        flags=re.IGNORECASE
    )

    # Convert wiki links: [[Page|Label]] -> Label.
    text = re.sub(r"\[\[[^\]]*\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)

    # Remove simple remaining templates.
    text = re.sub(r"\{\{\s*[^|{}]+\s*\}\}", "", text)

    # Remove leftover template braces and formatting.
    text = text.replace("{{", "").replace("}}", "")
    text = re.sub(r"'{2,}", "", text)

    # Normalize whitespace.
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_ability(row):
    ability = row.get("title", row)

    cleaned = {}

    for key, value in ability.items():
        if isinstance(value, str):
            cleaned[key] = clean_text(value)
        else:
            cleaned[key] = value

    return cleaned


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    cleaned_abilities = [clean_ability(row) for row in data]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            cleaned_abilities,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"Original records: {len(data)}")
    print(f"Cleaned records: {len(cleaned_abilities)}")
    print(f"Saved to: {OUTPUT_FILE.name}")

    for ability in cleaned_abilities[:5]:
        print(f"\n{ability.get('Name', 'Unknown')}")
        print("Description:", ability.get("Description", ""))
        print("Upgrade:", ability.get("UpgradeDescription", ""))


if __name__ == "__main__":
    main()