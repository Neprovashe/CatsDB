import csv
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
SOURCE = Path.home() / "ability_test"
MAPPING = Path.home() / "icon_mapping"
DEST = BASE / "static" / "icons"

# Названия состояний и заболеваний, которые нужно вынести отдельно.
DISORDER_NAMES = {
    "Rabies", "Boils", "Distemper", "Depression", "OCD",
    "BrokenLimb", "WrenchedNeck", "Declawed", "HeadTrauma",
    "DeepCut", "PuncturedEye", "BrainDamage", "SeveredThumb",
    "PTSD", "IBS", "Dyskinesia", "Anemia", "Traumatophobia",
    "StockholmSyndrome", "Infestation", "Leprosy", "Dysentery",
    "ScalyScabs", "Scleroderma", "FattyLiver", "SchrodingerDisorder",
    "FrozenKnee", "Pox", "CommonCold", "Psychosis", "Necrosis",
    "Toxoplasmosis", "Ebola", "Narcolepsy", "Paranoia",
    "EatingDisorder", "Gastritis", "Hypomania", "Hypersomnia",
    "KidneyStones", "Cancer", "Incontinence", "Triskaidekaphobia",
    "SleepParalysis", "Diabetes", "Bipolar", "CrohnsDisease",
    "FelineAids", "Covid", "Flu", "BirdFlu", "Elephantiasis",
    "Schizophrenia", "Lycanthropy", "Insomnia", "AcidReflux",
    "SpontaneousCombustion", "GlassBones", "DownsSyndrome",
    "Tachysensia", "SavantSyndrome", "WilliamsSyndrome",
    "SpinaBifida", "ADHD", "TamperedGenes", "IntestinalProlapse"
}

def read_mapping(filename):
    path = MAPPING / filename
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

def import_category(mapping_file, source_folder, category):
    rows = read_mapping(mapping_file)
    imported = []

    for row in rows:
        name = row["Name"]
        png_number = row["PNG number"]

        if name.startswith("frame_"):
            continue

        if category == "passives" and name in DISORDER_NAMES:
            target_category = "disorders"
        else:
            target_category = category

        source = SOURCE / source_folder / f"{png_number}.png"
        target_dir = DEST / target_category
        target_dir.mkdir(parents=True, exist_ok=True)

        # Добавляем номер PNG, чтобы не потерять одинаковые названия.
        filename = f"{name}_{png_number}.png"
        target = target_dir / filename

        if not source.exists():
            print(f"Не найден файл: {source}")
            continue

        shutil.copy2(source, target)

        imported.append({
            "name": name,
            "category": target_category,
            "file": f"{target_category}/{filename}",
            "frame": int(row["Frame"]),
            "png_number": int(png_number)
        })

    return imported

abilities = import_category(
    "ability_icons.csv",
    "DefineSprite_1346_AbilityIcon",
    "abilities"
)

passives = import_category(
    "passive_icons.csv",
    "DefineSprite_515_PassiveIcon",
    "passives"
)

all_icons = abilities + passives

json_path = DEST / "icons.json"
with json_path.open("w", encoding="utf-8") as f:
    json.dump(all_icons, f, ensure_ascii=False, indent=2)

print("\nИмпорт завершён!")
print("Способности:", len(abilities))
print("Пассивки:", sum(x["category"] == "passives" for x in passives))
print("Заболевания:", sum(x["category"] == "disorders" for x in passives))
print("Всего:", len(all_icons))
print("JSON:", json_path)
