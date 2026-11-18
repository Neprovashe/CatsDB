import json
import re
import html
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "raw" / "mewgenics_mutations.json"
OUTPUT_FILE = BASE_DIR / "data" / "clean" / "mewgenics_clean_mutations.json"


def clean_wikitext(text):
    if not text:
        return ""

    text = html.unescape(text)

    # Remove complete HTML tags.
    text = re.sub(r"<[^>]*>", " ", text)

    # Extract the useful label from complete wiki file links.
    text = re.sub(
        r"\[\[(?:File|Image):.*?\]\]",
        lambda m: re.search(
            r"\|alt=([^|\]]*)", m.group(0), re.IGNORECASE
        ).group(1)
        if re.search(r"\|alt=([^|\]]*)", m.group(0), re.IGNORECASE)
        else "",
        text,
        flags=re.IGNORECASE
    )

    # Handle incomplete or broken image-link markup.
    text = re.sub(r"\[\[(?:File|Image):", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\blink=[^|,\]]*\|", "", text)
    text = re.sub(r"\b\d+x\d+px\b", "", text)
    text = re.sub(r"\b(?:middle|left|right|center|thumb|frameless)\b", "", text)
    text = re.sub(r"\b(?:alt|class|width|height|link)\s*=", "", text)

    # Convert regular wiki links: [[Page|Label]] -> Label.
    text = re.sub(r"\[\[.*?\|([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)

    # Remove leftover wiki formatting.
    text = re.sub(r"'{2,}", "", text)

    # Clean leftover punctuation and whitespace.
    text = text.replace("|", " ")
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip(" ,|")


def clean_mutation(row):
    mutation = row.get("title", row)
    cleaned = {}

    for key, value in mutation.items():
        if isinstance(value, str) and key in {
            "Buffs", "Debuffs", "Effects", "Description", "Title"
        }:
            cleaned[key] = clean_wikitext(value)
        else:
            cleaned[key] = value

    return cleaned


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    cleaned_mutations = [clean_mutation(row) for row in data]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(cleaned_mutations, file, ensure_ascii=False, indent=2)

    print(f"Original records: {len(data)}")
    print(f"Cleaned records: {len(cleaned_mutations)}")
    print(f"Saved to: {OUTPUT_FILE.name}")

    for mutation in cleaned_mutations:
        if "Thorns" in str(mutation.get("Effects", "")):
            print("\nExample:")
            print(json.dumps(mutation, ensure_ascii=False, indent=2))
            break


if __name__ == "__main__":
    main()