from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import json
import re
import html


def clean_text(text):
    if not text:
        return ""

    # Decode HTML entities
    text = html.unescape(text)

    # Replace line breaks with spaces
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)

    # Remove other HTML tags
    text = re.sub(r"<[^>]+>", "", text)

    # Handle common MediaWiki templates
    # {{stat|spd|nolabel=y}} -> spd
    text = re.sub(
        r"\{\{stat\|([^|}]+)(?:\|[^}]*)?\}\}",
        r"\1",
        text
    )

    # {{color|red|text}} -> text
    text = re.sub(
        r"\{\{color\|[^|}]+\|([^}]+)\}\}",
        r"\1",
        text
    )

    # {{tooltip|text|...}} -> text
    text = re.sub(
        r"\{\{tooltip\|([^|}]+)(?:\|[^}]*)?\}\}",
        r"\1",
        text
    )

    # Remove remaining simple templates
    text = re.sub(r"\{\{([^{}]*)\}\}", r"\1", text)

    # Remove wiki bold and italic markup
    text = text.replace("'''", "").replace("''", "")

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


# Load JSON
with open(ROOT / "data" / "raw" / "mewgenics_disorders.json", "r", encoding="utf-8") as f:
    disorders = json.load(f)

# Clean fields
for disorder in disorders:
    disorder["Name"] = clean_text(disorder.get("Name", ""))
    disorder["Description"] = clean_text(
        disorder.get("Description", "")
    )

# Save cleaned JSON separately
with open(ROOT / "data" / "clean" / "mewgenics_clean_disorders.json", "w", encoding="utf-8") as f:
    json.dump(disorders, f, ensure_ascii=False, indent=2)

print(f"Cleaned {len(disorders)} disorders")
print("Saved to mewgenics_clean_disorders.json")