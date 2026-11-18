# CatsDB — Mewgenics Cat Tracker

A Flask + SQLite web app for tracking cats in [Mewgenics](https://mewgenics.wiki.gg):
mutations, passives, active skills, disorders, stats, relationships, inbreeding
coefficients and breeding outcomes. Each registered user gets their own database.

## Features
- Accounts (register / login / logout), one SQLite database per user
- Cat pages with stats, mutations, passives, skills and disorders (with game icons)
- Family relationships and inbreeding percentage per cat
- Breeding page to compare two parents
- Game-data browser (all skills, passives, disorders, mutations)

## Run
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000
```
Set `FLASK_SECRET_KEY` to a random value outside of local development.
`cat_tracker.db` (game data, no cats) is the template; `users.db` and `user_dbs/`
are created on first run and are not committed.

## Data pipeline
Game data is collected from the Mewgenics wiki and loaded into SQLite:

1. **Scrape** – `scripts/scrape/get_*.py` download raw data to `data/raw/`;
   `download_icons.py` fetches wiki icons.
2. **Clean** – `scripts/clean/clean_*.py` normalize names and descriptions into
   `data/clean/`.
3. **Import** – `create_db.py` builds the schema, then `scripts/import/import_*.py`
   and `body_parts.py` fill the tables. `import_icons.py` copies icons from
   locally extracted game sprites into `static/icons/` and writes `icons.json`.
4. **Run** – `app.py` copies the template DB (game data, cats stripped) for each registered user.
   `scripts/import/import_cats_to_user.py <username>` copies cats stored in the
   template DB into one user's database.

`python main.py` runs the whole data pipeline: it creates the DB if missing, and for
each data type uses the cleaned JSON if present, otherwise cleans or scrapes first.
Delete `cat_tracker.db` and run it to rebuild from the committed JSON.

## Project structure
```
CatsDB/
├── app.py                 # Flask application
├── create_db.py           # database schema
├── main.py                # runs the data pipeline
├── cat_tracker.db         # template DB with game data
├── requirements.txt
├── data/
│   ├── raw/               # scraped JSON
│   └── clean/             # cleaned JSON
├── scripts/
│   ├── scrape/            # get_*.py, download_icons.py
│   ├── clean/             # clean_*.py
│   └── import/            # import_*.py, body_parts.py
└── static/icons/          # abilities, passives, disorders + icons.json
```
