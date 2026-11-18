import requests
import json
import re
import time

url = "https://mewgenics.wiki.gg/api.php"

session = requests.Session()
session.headers.update({
    "User-Agent": "MewgenicsDisordersParser/1.0"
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
            return response

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ) as e:
            print(f"Connection error: {e}")
            time.sleep(5)


# =========================================================
# 1. Download the disorder data module
# =========================================================

print("Downloading disorder data...")

response = get_request({
    "action": "parse",
    "page": "Module:Disorders/data",
    "prop": "wikitext",
    "format": "json"
})

data = response.json()

if "parse" not in data:
    raise RuntimeError(
        f"Could not retrieve module: {data.get('error', data)}"
    )

wikitext = data["parse"]["wikitext"]["*"]


# =========================================================
# 2. Extract disorder names and descriptions
# =========================================================

disorders = []

pattern = re.compile(
    r'\["((?:\\.|[^"\\])*)"\]\s*=\s*\{'
    r'.*?'
    r'\bDescription\s*=\s*"((?:\\.|[^"\\])*)"',
    re.DOTALL
)

for match in pattern.finditer(wikitext):
    name = match.group(1)
    description = match.group(2)

    # Decode escaped characters in Lua strings
    name = name.replace(r"\"", '"').replace(r"\\", "\\")
    description = (
        description
        .replace(r"\"", '"')
        .replace(r"\\", "\\")
    )

    disorders.append({
        "Name": name,
        "Description": description
    })


# Remove duplicate names, if any
unique_disorders = {}
for disorder in disorders:
    unique_disorders[disorder["Name"]] = disorder

disorders = list(unique_disorders.values())


# =========================================================
# 3. Save JSON
# =========================================================

from pathlib import Path
output_file = Path(__file__).resolve().parents[2] / "data" / "raw" / "mewgenics_disorders.json"

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(disorders, f, ensure_ascii=False, indent=2)


# =========================================================
# 4. Results
# =========================================================

print()
print("=" * 50)
print(f"Disorders extracted: {len(disorders)}")
print(f"Saved to: {output_file}")
print("=" * 50)

if len(disorders) != 126:
    print(
        "Warning: the wiki lists 126 disorders. "
        "Check whether the module format has changed."
    )
else:
    print("All 126 disorders extracted!")