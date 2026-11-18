import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def run_script(script):
    script_path = BASE_DIR / script

    if not script_path.exists():
        raise FileNotFoundError(f"Script not found: {script}")

    print(f"\n{'=' * 40}")
    print(f"Running {script}...")
    print("=" * 40)

    subprocess.run(
        [sys.executable, str(script_path)],
        cwd=BASE_DIR,
        check=True
    )


def process_data(name, original_file, cleaned_file, get_script, clean_script, import_script):
    original_path = BASE_DIR / original_file
    cleaned_path = BASE_DIR / cleaned_file

    print(f"\n\n{'#' * 50}")
    print(f"Processing {name}")
    print("#" * 50)

    # If cleaned data exists, use it directly.
    if cleaned_path.exists():
        print(f"Cleaned file exists: {cleaned_file}")

    else:
        # If original data does not exist, download it first.
        if not original_path.exists():
            print(f"Original file missing: {original_file}")
            run_script(get_script)

            if not original_path.exists():
                raise FileNotFoundError(
                    f"{get_script} did not create {original_file}"
                )

        # Clean the original data.
        run_script(clean_script)

        if not cleaned_path.exists():
            raise FileNotFoundError(
                f"{clean_script} did not create {cleaned_file}"
            )

    # Import cleaned data into the database.
    run_script(import_script)


def main():
    db_path = BASE_DIR / "cat_tracker.db"

    # Create the database if it does not exist.
    if db_path.exists():
        print("Database exists.")
    else:
        print("Database missing. Creating it...")
        run_script("create_db.py")

        if not db_path.exists():
            raise FileNotFoundError("create_db.py did not create cat_tracker.db")

    # Process all data types.
    process_data(
        name="Mutations",
        original_file="data/raw/mewgenics_mutations.json",
        cleaned_file="data/clean/mewgenics_clean_mutations.json",
        get_script="scripts/scrape/get_mutations.py",
        clean_script="scripts/clean/clean_mutations.py",
        import_script="scripts/import/import_mutations.py"
    )

    process_data(
        name="Active abilities",
        original_file="data/raw/mewgenics_active_abilities.json",
        cleaned_file="data/clean/mewgenics_clean_actives.json",
        get_script="scripts/scrape/get_actives.py",
        clean_script="scripts/clean/clean_actives.py",
        import_script="scripts/import/import_actives.py"
    )

    process_data(
        name="Passive abilities",
        original_file="data/raw/mewgenics_passive_abilities.json",
        cleaned_file="data/clean/mewgenics_clean_passives.json",
        get_script="scripts/scrape/get_passives.py",
        clean_script="scripts/clean/clean_passives.py",
        import_script="scripts/import/import_passives.py"
    )

    process_data(
        name="Disorders",
        original_file="data/raw/mewgenics_disorders.json",
        cleaned_file="data/clean/mewgenics_clean_disorders.json",
        get_script="scripts/scrape/get_disorders.py",
        clean_script="scripts/clean/clean_disorders.py",
        import_script="scripts/import/import_disorders.py"
    )

    # Populate BodyParts after mutations are imported.
    run_script("scripts/import/body_parts.py")

    print(f"\n{'=' * 40}")
    print("All data processed successfully!")
    print("=" * 40)


if __name__ == "__main__":
    main()