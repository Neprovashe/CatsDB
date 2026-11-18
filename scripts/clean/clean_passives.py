import json
import re

from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data" / "raw" / "mewgenics_passive_abilities.json"
OUTPUT = ROOT / "data" / "clean" / "mewgenics_clean_passives.json"


def clean_text(text):
    if not text:
        return ""

    # HTML
    text = text.replace("<br>", " ")
    text = re.sub(r"<[^>]+>", "", text)

    # {{St|Confusion|noicon=y}}
    text = re.sub(
        r"\{\{St\|([^|}]+)(?:\|[^}]*)?\}\}",
        r"\1",
        text
    )

    # {{Stat|SPD|+1|nolabel=y}}
    # Keep the value: +1 SPD
    text = re.sub(
        r"\{\{Stat\|([^|}]+)\|([^|}]+)(?:\|[^}]*)?\}\}",
        r"\2 \1",
        text
    )

    # {{icon|LCK|nolabel=y|#=+1}}
    # Get the useful text from #= if present
    text = re.sub(
        r"\{\{icon\|([^|}]+)(?:\|([^}]*)?)?\}\}",
        lambda m: (
            re.search(r"#=([^|}]+)", m.group(2) or "").group(1)
            if re.search(r"#=([^|}]+)", m.group(2) or "")
            else m.group(1)
        ),
        text
    )

    # Any remaining {{...}} → try to keep the first argument
    text = re.sub(
        r"\{\{([^|}]+)(?:\|[^}]*)?\}\}",
        r"\1",
        text
    )

    # Fix accidental }} at the end of IDs
    text = text.rstrip("}")

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


with open(INPUT, "r", encoding="utf-8") as f:
    data = json.load(f)


cleaned = []

for passive in data:
    passive = passive.copy()

    for field in [
        "Name",
        "ID",
        "Class",
        "Description",
        "UpgradeDescription",
        "Tags",
        "StatusEffects",
        "UpgradeStatusEffects"
    ]:
        passive[field] = clean_text(passive.get(field, ""))

    cleaned.append(passive)


with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(cleaned, f, ensure_ascii=False, indent=2)

print(f"Cleaned {len(cleaned)} passives")
print(f"Saved to {OUTPUT}")