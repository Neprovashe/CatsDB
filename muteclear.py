import json
import re
from bs4 import BeautifulSoup

INPUT = "mewgenics_mutations.json"
OUTPUT = "mewgenics_mutations_clean.json"


def clean_text(text):
    if not text:
        return ""

    # Convert MediaWiki HTML to text
    text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)

    # Remove MediaWiki links: [[Something|Displayed text]]
    text = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", text)

    # Remove simple MediaWiki links: [[Something]]
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)

    # Remove remaining HTML entities
    text = text.replace("\xa0", " ")

    # Clean whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


with open(INPUT, "r", encoding="utf-8") as f:
    data = json.load(f)

for item in data:
    mutation = item["title"]

    for field in [
        "Identifier",
        "Title",
        "Description",
        "Tag",
        "Buffs",
        "Debuffs",
        "Effects",
        "Type",
        "BodyPart"
    ]:
        mutation[field] = clean_text(mutation.get(field, ""))

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Cleaned {len(data)} mutations")
print(f"Saved to {OUTPUT}")