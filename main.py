import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def run_script(script):
    print(f"\n{'=' * 40}")
    print(f"Running {script}...")
    print("=" * 40)

    subprocess.run(
        [sys.executable, str(BASE_DIR / script)],
        cwd=BASE_DIR,
        check=True
    )


def run_if_missing(json_file, script):
    path = BASE_DIR / json_file

    if path.exists():
        print(f"Skipping {script}: {json_file} already exists")
    else:
        run_script(script)

        if not path.exists():
            raise FileNotFoundError(
                f"{script} finished but {json_file} was not created"
            )



file = "cat_tracker.db"
path = BASE_DIR / file


if path.exists():
    print("DB exists")
else:
    run_script("create_db.py")
    print("db_created")


file = "mutations_clean.json"
path = BASE_DIR / file


if path.exists():
    print(...)
else:
    file = "mewgenics_mutations.json"
    path = BASE_DIR / file
    if not path.exists():
        run_script("getmutations.py")

