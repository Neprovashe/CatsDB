from flask import Flask, request, redirect, url_for, render_template_string, abort, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import re
import shutil
import sqlite3
import os
import json
from functools import lru_cache
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-local-dev-key")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DB_PATH is the template: it holds the shared game data (skills, passives, mutations...).
# Every user gets their own copy of it (without cats) in USER_DB_DIR.
DB_PATH = os.environ.get("CAT_TRACKER_DB", os.path.join(BASE_DIR, "cat_tracker.db"))
USERS_DB_PATH = os.environ.get("CAT_TRACKER_USERS_DB", os.path.join(BASE_DIR, "users.db"))
USER_DB_DIR = os.path.join(BASE_DIR, "user_dbs")
CAT_TABLES = ["CatMutations", "CatPassives", "CatDisorders", "CatSkills",
              "CatStats", "CatGenStats", "CatsRelationships", "Cats"]
STAT_NAMES = ["Str", "Dex", "Con", "Int", "Spd", "Cha", "Lck"]

ICONS_JSON = os.path.join(BASE_DIR, "static", "icons", "icons.json")

ICON_MAP = {}

if os.path.exists(ICONS_JSON):
    with open(ICONS_JSON, "r", encoding="utf-8") as file:
        icons = json.load(file)

    for icon in icons:
        key = (icon["category"], icon["name"])
        ICON_MAP.setdefault(key, icon["file"])


def normalize_icon_name(name):
    return "".join(char.casefold() for char in (name or "") if char.isalnum())


NORMALIZED_ICON_MAP = {
    (category, normalize_icon_name(name)): filename
    for (category, name), filename in ICON_MAP.items()
}


def icon_for(name, category, game_id=None):
    # Сначала ищем по внутреннему ID игры
    if game_id:
        icon = ICON_MAP.get((category, game_id))
        if icon:
            return icon

    # Если ID нет, ищем по нормализованному отображаемому имени
    return NORMALIZED_ICON_MAP.get(
        (category, normalize_icon_name(name))
    )

def get_users_db():
    conn = sqlite3.connect(USERS_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS Users ("
        "UserID INTEGER PRIMARY KEY AUTOINCREMENT, "
        "Username TEXT NOT NULL UNIQUE COLLATE NOCASE, "
        "PasswordHash TEXT NOT NULL)"
    )
    return conn


def user_db_path(user_id):
    return os.path.join(USER_DB_DIR, f"user_{int(user_id)}.db")


def create_user_db(user_id):
    """Copy the template db (game data) and strip all cats from the copy."""
    os.makedirs(USER_DB_DIR, exist_ok=True)
    path = user_db_path(user_id)
    shutil.copyfile(DB_PATH, path)
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        for table in CAT_TABLES:
            if table_exists(conn, table):
                conn.execute(f"DELETE FROM {table}")
        if table_exists(conn, "sqlite_sequence"):
            conn.execute("DELETE FROM sqlite_sequence WHERE name='Cats'")
        conn.commit()
        conn.execute("VACUUM")
    finally:
        conn.close()


def get_db():
    user_id = session.get("user_id")
    if user_id is None:
        abort(401)
    path = user_db_path(user_id)
    if not os.path.exists(path):
        create_user_db(user_id)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def table_exists(conn, name):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def ensure_db():
    """Check the existing schema without deleting or recreating user data."""
    required = [
        "Cats", "CatsRelationships", "CatGenStats", "CatStats", "Skills",
        "CatSkills", "Disorders", "CatDisorders", "Passives", "CatPassives",
        "Mutations", "BodyParts", "CatMutations"
    ]
    with sqlite3.connect(DB_PATH) as conn:
        missing = [name for name in required if not table_exists(conn, name)]
    if missing:
        raise RuntimeError(
            "Database is missing tables: " + ", ".join(missing) +
            ". Run your existing create_db.py first."
        )


BASE_STYLE = """
:root { color-scheme: light dark; font-family: system-ui, sans-serif; }
* { box-sizing: border-box; }
body { margin: 0; background: #111318; color: #eef0f6; }
a { color: #b9c7ff; text-decoration: none; }
a:hover { text-decoration: underline; }
header { background: #1b1e27; border-bottom: 1px solid #343847; padding: 18px 24px; }
header .nav { max-width: 1100px; margin: auto; display: flex; gap: 18px; align-items: center; flex-wrap: wrap; }
header strong { font-size: 1.15rem; margin-right: auto; }
main { max-width: 1100px; margin: 28px auto; padding: 0 18px 40px; }
.panel { background: #1b1e27; border: 1px solid #343847; border-radius: 14px; padding: 20px; margin-bottom: 18px; }
h1, h2, h3 { margin-top: 0; }
.muted { color: #a6acbd; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; }
label { display: block; margin-bottom: 5px; color: #c7ccda; font-size: .9rem; }
input, select, textarea { width: 100%; padding: 10px 11px; border-radius: 8px; border: 1px solid #454b5d; background: #11141b; color: #f4f5fa; }
textarea { min-height: 76px; resize: vertical; }
button, .button { display: inline-block; padding: 9px 13px; border: 0; border-radius: 8px; background: #788bff; color: #101322; font-weight: 650; cursor: pointer; }
button:hover, .button:hover { filter: brightness(1.08); text-decoration: none; }
.danger { background: #ff8585; }
.secondary { background: #353b4b; color: #f2f3f8; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
table { border-collapse: collapse; width: 100%; }
th, td { padding: 10px 8px; text-align: left; border-bottom: 1px solid #343847; vertical-align: top; }
th { color: #bfc6dc; font-size: .88rem; }
.badge { display: inline-block; background: #30364a; border-radius: 99px; padding: 3px 8px; margin: 2px; font-size: .85rem; }
.notice { background: #283b32; border: 1px solid #3c7656; padding: 10px 12px; border-radius: 8px; margin-bottom: 12px; }
.error { background: #46292e; border: 1px solid #8d4b57; padding: 10px 12px; border-radius: 8px; margin-bottom: 12px; }
.inline { display: inline; }
.small { font-size: .88rem; }
.foldable-toggle { width: 100%; text-align: left; background: transparent; color: #eef0f6; border: 1px solid #343847; border-radius: 12px; padding: 12px 14px; font-size: 1rem; font-weight: 700; display: flex; justify-content: space-between; align-items: center; cursor: pointer; }
.foldable-content { display: none; margin-top: 12px; }
.foldable-content.open { display: block; }
.foldable-toggle .chevron { transition: transform 0.2s ease; }
.foldable-toggle[aria-expanded="true"] .chevron { transform: rotate(180deg); }

.game-icon {
    width: 64px;
    height: 64px;
    min-width: 64px;
    object-fit: contain;
    vertical-align: middle;
    margin-right: 10px;
}

.ability-heading {
    display: flex;
    align-items: center;
    gap: 10px;
}

.passive-icon,
.disorder-icon {
    margin-left: -50px;
    width: 200px;
    height: 96px;
    min-width: 96px;
    object-fit: contain;
}

.catalog-icon {
    width: 40px;
    height: 40px;
    min-width: 40px;
}

.catalog-name {
    display: flex;
    align-items: center;
    gap: 10px;
}

.catalog-name .game-icon {
    margin-right: 0;
}

.catalog-icon-wide {
    width: 200px;
    height: 96px;
    min-width: 200px;
}

.ability-heading strong {
    line-height: 1.4;
}

.ability-heading {
    display: flex;
    align-items: center;
    gap: 8px;
}
@media (max-width: 650px) { th:nth-child(3), td:nth-child(3) { display: none; } }
"""

LAYOUT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} · Mewgenics Cat Tracker</title><style>{{ style }}</style></head>
<body><header><div class="nav"><strong>🐈 Mewgenics Cat Tracker</strong><a href="{{ url_for('index') }}">Cats</a><a href="{{ url_for('new_cat') }}">Add cat</a><a href="{{ url_for('catalog') }}">Game data</a> <a href="{{ url_for('breeding') }}">Breeding Calculator</a>{% if session.get('username') %}<span style="margin-left:auto">👤 {{ session['username'] }} · <a href="{{ url_for('logout') }}">Log out</a></span>{% endif %}</div></header>
<main>{% with messages = get_flashed_messages() %}{% if messages %}{% for message in messages %}<div class="notice">{{ message }}</div>{% endfor %}{% endif %}{% endwith %}{{ body|safe }}</main></body></html>"""


def page(title, body, **context):
    inner = render_template_string(body, **context)
    return render_template_string(LAYOUT, title=title, body=inner, style=BASE_STYLE)


def cat_or_404(conn, cat_id):
    row = conn.execute("SELECT * FROM Cats WHERE CatID=?", (cat_id,)).fetchone()
    if row is None:
        abort(404, description="Cat not found")
    return row


def int_or_none(value):
    if value is None or str(value).strip() == "":
        return None
    return int(value)


def readable(value):
    return value if value not in (None, "") else "—"


def room_id_value(value):
    room_id = int_or_none(value)
    if room_id is not None and room_id > 5:
        raise ValueError("Room ID must be between 0 and 5.")
    return room_id


def parse_stat_form(form):
    values = []
    for name in STAT_NAMES:
        raw = form.get(name, "").strip()
        values.append(int(raw) if raw else None)
    return values


def upsert_stats(conn, table, cat_id, values):
    columns = ", ".join(STAT_NAMES)
    placeholders = ", ".join("?" for _ in STAT_NAMES)
    updates = ", ".join(f"{name}=excluded.{name}" for name in STAT_NAMES)
    conn.execute(
        f"INSERT INTO {table} (CatID, {columns}) VALUES (?, {placeholders}) "
        f"ON CONFLICT(CatID) DO UPDATE SET {updates}",
        [cat_id, *values],
    )


def lookup_options(conn, table, id_col, label_col, extra=""):
    return conn.execute(
        f"SELECT {id_col} AS id, {label_col} AS label FROM {table} {extra} ORDER BY {label_col} COLLATE NOCASE"
    ).fetchall()


def get_inbreeding_data(conn):
    rows = conn.execute(
        "SELECT CatID, Parent1ID, Parent2ID FROM Cats"
    ).fetchall()

    pedigree = {
        row["CatID"]: (row["Parent1ID"], row["Parent2ID"])
        for row in rows
    }

    active = set()

    @lru_cache(maxsize=None)
    def kinship_cached(a, b):
        key = (a, b)

        # Prevent infinite recursion if the pedigree contains a cycle.
        if key in active:
            return 0.0

        active.add(key)

        try:
            if a == b:
                p1, p2 = pedigree.get(a, (None, None))

                if p1 is None or p2 is None:
                    f = 0.0
                else:
                    f = kinship(p1, p2)

                return (1.0 + f) / 2.0

            p1, p2 = pedigree.get(a, (None, None))

            if p1 is not None or p2 is not None:
                return (
                    0.5 * kinship(p1, b)
                    + 0.5 * kinship(p2, b)
                )

            p1, p2 = pedigree.get(b, (None, None))

            if p1 is not None or p2 is not None:
                return (
                    0.5 * kinship(a, p1)
                    + 0.5 * kinship(a, p2)
                )

            return 0.0

        finally:
            active.remove(key)

    def kinship(a, b):
        if a is None or b is None:
            return 0.0

        return kinship_cached(min(a, b), max(a, b))

    coefficients = {}

    for cat_id, (p1, p2) in pedigree.items():
        if p1 is None or p2 is None:
            coefficients[cat_id] = 0.0
        else:
            coefficients[cat_id] = kinship(p1, p2) * 100

    return coefficients, kinship


# ---------- Accounts ----------
PUBLIC_ENDPOINTS = {"login", "register", "static"}


@app.before_request
def require_login():
    if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
        return
    if "user_id" not in session:
        return redirect(url_for("login", next=request.path))


def safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else url_for("index")


AUTH_FORM = """
<section class="panel" style="max-width:380px;margin:40px auto">
<h1>{{ heading }}</h1>
<form method="post">
<label>Username<input name="username" value="{{ username }}" required maxlength="32" autofocus></label>
<label>Password<input name="password" type="password" required {% if register %}minlength="6"{% endif %}></label>
{% if register %}<label>Repeat password<input name="password2" type="password" required></label>{% endif %}
<button class="button" type="submit">{{ heading }}</button>
</form>
<p>{% if register %}Already have an account? <a href="{{ url_for('login') }}">Log in</a>
{% else %}No account? <a href="{{ url_for('register') }}">Register</a>{% endif %}</p>
</section>
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    username = request.form.get("username", "").strip()
    if request.method == "POST":
        with get_users_db() as conn:
            row = conn.execute("SELECT * FROM Users WHERE Username=?", (username,)).fetchone()
        if row and check_password_hash(row["PasswordHash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = row["UserID"]
            session["username"] = row["Username"]
            return redirect(safe_next(request.args.get("next")))
        flash("Wrong username or password.")
    return page("Log in", AUTH_FORM, heading="Log in", register=False, username=username)


@app.route("/register", methods=["GET", "POST"])
def register():
    username = request.form.get("username", "").strip()
    if request.method == "POST":
        password = request.form.get("password", "")
        error = None
        if not re.fullmatch(r"[\w.-]{3,32}", username):
            error = "Username must be 3-32 characters: letters, digits, _ . -"
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif password != request.form.get("password2", ""):
            error = "Passwords do not match."
        if not error:
            try:
                with get_users_db() as conn:
                    cur = conn.execute(
                        "INSERT INTO Users (Username, PasswordHash) VALUES (?, ?)",
                        (username, generate_password_hash(password)),
                    )
                    user_id = cur.lastrowid
            except sqlite3.IntegrityError:
                error = "That username is taken."
        if error:
            flash(error)
        else:
            create_user_db(user_id)
            session.clear()
            session["user_id"] = user_id
            session["username"] = username
            return redirect(url_for("index"))
    return page("Register", AUTH_FORM, heading="Register", register=True, username=username)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    search = request.args.get("q", "").strip()
    alive = request.args.get("alive", "")
    sql = """SELECT c.CatID, c.Name, c.Age, c.RoomID, c.Alive,
                     p1.Name AS Parent1Name, p2.Name AS Parent2Name
              FROM Cats c
              LEFT JOIN Cats p1 ON p1.CatID=c.Parent1ID
              LEFT JOIN Cats p2 ON p2.CatID=c.Parent2ID
              WHERE 1=1"""
    params = []
    if search:
        sql += " AND c.Name LIKE ?"
        params.append(f"%{search}%")
    if alive in ("0", "1"):
        sql += " AND c.Alive = ?"
        params.append(int(alive))
    sql += " ORDER BY c.CatID DESC"
    with get_db() as conn:
        cats = conn.execute(sql, params).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM Cats").fetchone()[0]
        living = conn.execute("SELECT COUNT(*) FROM Cats WHERE Alive=1").fetchone()[0]
    body = """<section class="panel"><h1>Your cats</h1>
      <p class="muted">{{ total }} cats · {{ living }} marked alive</p>
      <form method="get" class="grid"><div><label for="q">Search by name</label><input id="q" name="q" value="{{ search }}" placeholder="Find a cat..."></div>
      <div><label for="alive">Status</label><select id="alive" name="alive"><option value="">All cats</option><option value="1" {% if alive=='1' %}selected{% endif %}>Alive</option><option value="0" {% if alive=='0' %}selected{% endif %}>Not alive</option></select></div>
      <div style="align-self:end"><button>Filter</button> <a class="button secondary" href="{{ url_for('index') }}">Reset</a></div></form></section>
      <section class="panel"><div class="actions" style="justify-content:space-between"><h2>Cat list</h2><div class="actions"><form method="post" action="{{ url_for('advance_day') }}" style="margin:0"><button class="secondary" type="submit">+1 day</button></form><form method="post" action="{{ url_for('deadvance_day') }}" style="margin:0"><button class="secondary" type="submit">-1 day</button></form><a class="button" href="{{ url_for('new_cat') }}">+ Add cat</a></div></div>
      {% if cats %}<table><thead><tr><th>ID</th><th>Name</th><th>Age / Room</th><th>Parents</th><th>Status</th><th></th></tr></thead><tbody>
      {% for cat in cats %}<tr><td>{{ cat.CatID }}</td><td><a href="{{ url_for('cat_detail', cat_id=cat.CatID) }}"><strong>{{ cat.Name or 'Unnamed cat' }}</strong></a></td>
      <td>{{ cat.Age if cat.Age is not none else '—' }} / {{ cat.RoomID if cat.RoomID is not none else '—' }}</td>
      <td>{{ cat.Parent1Name or '—' }}{% if cat.Parent2Name %}<br>{{ cat.Parent2Name }}{% endif %}</td><td>{{ 'Alive' if cat.Alive else 'Not alive' }}</td>
      <td><a href="{{ url_for('edit_cat', cat_id=cat.CatID) }}">Edit</a></td></tr>{% endfor %}</tbody></table>
      {% else %}<p class="muted">No cats yet. Add your first cat above.</p>{% endif %}</section>"""
    return page("Cats", body, cats=cats, total=total, living=living, search=search, alive=alive)


CAT_FORM = """<section class="panel"><h1>{{ heading }}</h1><form method="post">
<div class="grid"><div><label>Name *</label><input name="Name" required maxlength="100" value="{{ cat.Name or '' }}"></div>
<div><label>Age</label><input type="number" min="0" name="Age" value="{{ cat.Age if cat.Age is not none else '' }}"></div>
<div><label>Room ID</label><input type="number" min="0" max="5" name="RoomID" value="{{ cat.RoomID if cat.RoomID is not none else '' }}"></div>
<div><label>Status</label><select name="Alive"><option value="1" {% if cat.Alive is not defined or cat.Alive %}selected{% endif %}>Alive</option><option value="0" {% if cat.Alive is defined and not cat.Alive %}selected{% endif %}>Not alive</option></select></div>
<div><label>Parent 1</label><select name="Parent1ID"><option value="">None</option>{% for p in parents %}<option value="{{ p.CatID }}" {% if cat.Parent1ID==p.CatID %}selected{% endif %}>{{ p.Name }}</option>{% endfor %}</select></div>
<div><label>Parent 2</label><select name="Parent2ID"><option value="">None</option>{% for p in parents %}<option value="{{ p.CatID }}" {% if cat.Parent2ID==p.CatID %}selected{% endif %}>{{ p.Name }}</option>{% endfor %}</select></div>
<p class="actions"><button type="submit">Save cat</button><a class="button secondary" href="{{ url_for('index') }}">Cancel</a></p></form></section>"""


@app.route("/cats/new", methods=["GET", "POST"])
def new_cat():
    with get_db() as conn:
        if request.method == "POST":
            name = request.form.get("Name", "").strip()
            if not name:
                flash("A cat name is required.")
                return redirect(url_for("new_cat"))
            p1 = int_or_none(request.form.get("Parent1ID"))
            p2 = int_or_none(request.form.get("Parent2ID"))
            if p1 is not None and p1 == p2:
                flash("Choose two different parents, or leave one blank.")
                return redirect(url_for("new_cat"))
            try:
                room_id = room_id_value(request.form.get("RoomID"))
            except ValueError:
                flash("Room ID must be between 0 and 5.")
                return redirect(url_for("new_cat"))
            cur = conn.execute(
                "INSERT INTO Cats (Name, Parent1ID, Parent2ID, Age, RoomID, Alive) VALUES (?, ?, ?, ?, ?, ?)",
                (name, p1, p2, int_or_none(request.form.get("Age")), room_id, int(request.form.get("Alive", "1"))),
            )
            cat_id = cur.lastrowid
            conn.execute("INSERT INTO CatsRelationships (CatID) VALUES (?)", (cat_id,))
            conn.execute("INSERT INTO CatStats (CatID) VALUES (?)", (cat_id,))
            conn.execute("INSERT INTO CatGenStats (CatID) VALUES (?)", (cat_id,))
            flash("Cat created. You can now add stats and abilities.")
            return redirect(url_for("cat_detail", cat_id=cat_id))
        parents = conn.execute("SELECT CatID, Name FROM Cats ORDER BY Name COLLATE NOCASE").fetchall()
    cat = {"Name": "", "Age": None, "RoomID": None, "Alive": 1, "Parent1ID": None, "Parent2ID": None}
    return page("Add cat", CAT_FORM, heading="Add a cat", cat=cat, parents=parents)


@app.route("/cats/<int:cat_id>/edit", methods=["GET", "POST"])
def edit_cat(cat_id):
    with get_db() as conn:
        cat = cat_or_404(conn, cat_id)
        if request.method == "POST":
            name = request.form.get("Name", "").strip()
            if not name:
                flash("A cat name is required.")
                return redirect(url_for("edit_cat", cat_id=cat_id))
            p1 = int_or_none(request.form.get("Parent1ID"))
            p2 = int_or_none(request.form.get("Parent2ID"))
            if cat_id in (p1, p2):
                flash("A cat cannot be its own parent.")
                return redirect(url_for("edit_cat", cat_id=cat_id))
            if p1 is not None and p1 == p2:
                flash("Choose two different parents, or leave one blank.")
                return redirect(url_for("edit_cat", cat_id=cat_id))
            try:
                room_id = room_id_value(request.form.get("RoomID"))
            except ValueError:
                flash("Room ID must be between 0 and 5.")
                return redirect(url_for("edit_cat", cat_id=cat_id))
            conn.execute(
                "UPDATE Cats SET Name=?, Parent1ID=?, Parent2ID=?, Age=?, RoomID=?, Alive=? WHERE CatID=?",
                (name, p1, p2, int_or_none(request.form.get("Age")), room_id, int(request.form.get("Alive", "1")), cat_id),
            )
            flash("Cat updated.")
            return redirect(url_for("cat_detail", cat_id=cat_id))
        parents = conn.execute("SELECT CatID, Name FROM Cats WHERE CatID != ? ORDER BY Name COLLATE NOCASE", (cat_id,)).fetchall()
    return page("Edit cat", CAT_FORM, heading=f"Edit cat #{cat_id}", cat=cat, parents=parents)


@app.post("/cats/<int:cat_id>/delete")
def delete_cat(cat_id):
    with get_db() as conn:
        cat_or_404(conn, cat_id)
        children = conn.execute("SELECT COUNT(*) FROM Cats WHERE Parent1ID=? OR Parent2ID=?", (cat_id, cat_id)).fetchone()[0]
        if children:
            flash(f"Cannot delete this cat because {children} cat(s) reference it as a parent. Edit their parent fields first.")
            return redirect(url_for("cat_detail", cat_id=cat_id))
        for table in ("CatSkills", "CatPassives", "CatDisorders", "CatMutations", "CatStats", "CatGenStats", "CatsRelationships"):
            conn.execute(f"DELETE FROM {table} WHERE CatID=?", (cat_id,))
        conn.execute("DELETE FROM Cats WHERE CatID=?", (cat_id,))
    flash("Cat deleted.")
    return redirect(url_for("index"))


@app.post("/cats/advance-day")
def advance_day():
    with get_db() as conn:
        conn.execute("UPDATE Cats SET Age = COALESCE(Age, 0) + 1")
    flash("All cats aged by 1 day.")
    return redirect(url_for("index"))


@app.post("/cats/deadvance-day")
def deadvance_day():
    with get_db() as conn:
        conn.execute("UPDATE Cats SET Age = CASE WHEN COALESCE(Age, 0) > 0 THEN Age - 1 ELSE 0 END")
    flash("All cats were de-aged by 1 day.")
    return redirect(url_for("index"))


@app.route("/cats/<int:cat_id>")
def cat_detail(cat_id):
    with get_db() as conn:
        inbreeding_coefficients, _ = get_inbreeding_data(conn)
        cat = cat_or_404(conn, cat_id)
        parents = conn.execute("SELECT c.CatID, c.Name FROM Cats c WHERE c.CatID IN (?, ?) ORDER BY c.CatID", (cat["Parent1ID"] or -1, cat["Parent2ID"] or -1)).fetchall()
        children = conn.execute("SELECT CatID, Name FROM Cats WHERE Parent1ID=? OR Parent2ID=? ORDER BY Name", (cat_id, cat_id)).fetchall()
        stats = conn.execute("SELECT * FROM CatStats WHERE CatID=?", (cat_id,)).fetchone()
        genetics = conn.execute("SELECT * FROM CatGenStats WHERE CatID=?", (cat_id,)).fetchone()
        rel = conn.execute("SELECT * FROM CatsRelationships WHERE CatID=?", (cat_id,)).fetchone()
        loved = conn.execute("SELECT Name FROM Cats WHERE CatID=?", (rel["LovedCatID"] if rel else None,)).fetchone()
        hated = conn.execute("SELECT Name FROM Cats WHERE CatID=?", (rel["HatedCatID"] if rel else None,)).fetchone()
        skills = conn.execute("SELECT cs.Slot, s.ID, s.Name, s.Class, s.Description FROM CatSkills cs JOIN Skills s USING(SkillID) WHERE cs.CatID=? ORDER BY cs.Slot", (cat_id,)).fetchall()
        passives = conn.execute("SELECT cp.Slot, p.ID, p.Name, p.Class, p.Description FROM CatPassives cp JOIN Passives p USING(PassiveID) WHERE cp.CatID=? ORDER BY cp.Slot", (cat_id,)).fetchall()
        disorders = conn.execute("SELECT cd.Slot, d.Name, d.Description FROM CatDisorders cd JOIN Disorders d USING(DisorderID) WHERE cd.CatID=? ORDER BY cd.Slot", (cat_id,)).fetchall()
        mutations = conn.execute("SELECT cm.BodyPart, cm.Side, m.Name, m.Type, m.Description FROM CatMutations cm JOIN Mutations m USING(MutationID) WHERE cm.CatID=? ORDER BY cm.BodyPart, cm.Side", (cat_id,)).fetchall()
    body = """<section class="panel"><div class="actions" style="justify-content:space-between"><div><p class="muted">Cat #{{ cat.CatID }}</p><h1>{{ cat.Name or 'Unnamed cat' }}</h1></div><div class="actions"><a class="button" href="{{ url_for('edit_cat', cat_id=cat.CatID) }}">Edit</a><a class="button secondary" href="{{ url_for('edit_relationships', cat_id=cat.CatID) }}">Relationships</a></div></div>
      <p>
    <span class="badge">{{ 'Alive' if cat.Alive else 'Not alive' }}</span>
    <span class="badge">Age: {{ cat.Age if cat.Age is not none else '—' }}</span>
    <span class="badge">Room: {{ cat.RoomID if cat.RoomID is not none else '—' }}</span>
    <span class="badge">
        Inbreeding: {{ "%.2f"|format(inbreeding_coefficients[cat.CatID]) }}%
    </span>
</p>
      <p><strong>Parents:</strong> {% for p in parents %}<a href="{{ url_for('cat_detail', cat_id=p.CatID) }}">{{ p.Name }} (#{{ p.CatID }})</a>{% if not loop.last %}, {% endif %}{% else %}—{% endfor %}</p>
      <p><strong>Children:</strong> {% for c in children %}<a href="{{ url_for('cat_detail', cat_id=c.CatID) }}">{{ c.Name }} (#{{ c.CatID }})</a>{% if not loop.last %}, {% endif %}{% else %}—{% endfor %}</p>
      <div class="actions"><a class="button" href="{{ url_for('edit_stats', cat_id=cat.CatID) }}">Edit stats</a><a class="button" href="{{ url_for('assignments', cat_id=cat.CatID) }}">Manage abilities & mutations</a></div></section>
      <section class="panel"><h2>Current stats</h2><table><thead><tr>{% for name in stat_names %}<th>{{ name }}</th>{% endfor %}</tr></thead><tbody><tr>{% for name in stat_names %}<td>{{ stats[name] if stats and stats[name] is not none else '—' }}</td>{% endfor %}</tr></tbody></table>
      <h3 style="margin-top:22px">Genetic stats</h3><table><thead><tr>{% for name in stat_names %}<th>{{ name }}</th>{% endfor %}</tr></thead><tbody><tr>{% for name in stat_names %}<td>{{ genetics[name] if genetics and genetics[name] is not none else '—' }}</td>{% endfor %}</tr></tbody></table></section>
      <section class="panel"><h2>Relationships</h2><p><strong>Loved:</strong> {{ loved.Name if loved else '—' }} · <strong>Hated:</strong> {{ hated.Name if hated else '—' }}</p><p><strong>Gender:</strong> {{ rel.Gender or '—' }} · <strong>Sexuality:</strong> {{ rel.Sexuality or '—' }} · <strong>Aggression:</strong> {{ rel.Agression or '—' }} · <strong>Libido:</strong> {{ rel.Libido or '—' }}</p></section>
      <section class="panel"><h2>Skills</h2>{% for x in skills %}
<div class="panel" style="padding:10px 12px; margin:8px 0;">
    <div class="ability-heading">
        {% set icon = icon_for(x.Name, 'abilities', x.ID) %}
        {% if icon %}
        <img class="game-icon"
             src="{{ url_for('static', filename='icons/' ~ icon) }}"
             alt="">
        {% endif %}

        <strong>
            Slot {{ x.Slot }}: {{ x.Name }}
            {% if x.Class %} · {{ x.Class }}{% endif %}
        </strong>
    </div>

    {% if x.Description %}
    <div class="small" style="margin-top:6px; color:#d8def2;">
        {{ x.Description }}
    </div>
    {% endif %}
</div>
{% else %}
<p class="muted">None assigned.</p>
{% endfor %}
      <h2 style="margin-top:20px">Passives</h2>{% for x in passives %}
<div class="panel" style="padding:10px 12px; margin:8px 0;">
    <div class="ability-heading">
        {% set icon = icon_for(x.Name, 'passives', x.ID) %}
        {% if icon %}
        <img class="game-icon passive-icon"
             src="{{ url_for('static', filename='icons/' ~ icon) }}"
             alt="">
        {% endif %}

        <strong>
            Slot {{ x.Slot }}: {{ x.Name }}
            {% if x.Class %} · {{ x.Class }}{% endif %}
        </strong>
    </div>

    {% if x.Description %}
    <div class="small" style="margin-top:6px; color:#d8def2;">
        {{ x.Description }}
    </div>
    {% endif %}
</div>
{% else %}
<p class="muted">None assigned.</p>
{% endfor %}
      <h2 style="margin-top:20px">Disorders</h2>{% for x in disorders %}
<div class="panel" style="padding:10px 12px; margin:8px 0;">
    <div class="ability-heading">
        {% set icon = icon_for(x.Name, 'disorders') %}
        {% if icon %}
        <img class="game-icon passive-icon"
             src="{{ url_for('static', filename='icons/' ~ icon) }}"
             alt="">
        {% endif %}

        <strong>Slot {{ x.Slot }}: {{ x.Name }}</strong>
    </div>

    {% if x.Description %}
    <div class="small" style="margin-top:6px; color:#d8def2;">
        {{ x.Description }}
    </div>
    {% endif %}
</div>
{% else %}
<p class="muted">None assigned.</p>
{% endfor %}
      <h2 style="margin-top:20px">Mutations</h2>{% for x in mutations %}<div class="panel" style="padding:10px 12px; margin:8px 0;"><strong>{{ x.BodyPart }}{% if x.Side %} ({{ x.Side }}){% endif %}: {{ x.Name }}</strong>{% if x.Type %}<div class="small" style="margin-top:4px; color:#b9c7ff;">{{ x.Type }}</div>{% endif %}{% if x.Description %}<div class="small" style="margin-top:6px; color:#d8def2;">{{ x.Description }}</div>{% endif %}</div>{% else %}<p class="muted">None assigned.</p>{% endfor %}</section>
      <section class="panel"><h2>Delete cat</h2><p class="muted">Deletion is blocked if other cats list this cat as a parent.</p><form method="post" action="{{ url_for('delete_cat', cat_id=cat.CatID) }}" onsubmit="return confirm('Delete this cat and its attached records?')"><button class="danger">Delete cat</button></form></section>"""
    return page(
    cat["Name"] or "Cat",
    body,
    cat=cat,
    parents=parents,
    children=children,
    stats=stats,
    genetics=genetics,
    rel=rel,
    loved=loved,
    hated=hated,
    skills=skills,
    passives=passives,
    disorders=disorders,
    mutations=mutations,
    stat_names=STAT_NAMES,
    icon_for=icon_for,
    inbreeding_coefficients=inbreeding_coefficients
)

@app.route("/cats/<int:cat_id>/stats", methods=["GET", "POST"])
def edit_stats(cat_id):
    with get_db() as conn:
        cat = cat_or_404(conn, cat_id)
        stats = conn.execute("SELECT * FROM CatStats WHERE CatID=?", (cat_id,)).fetchone()
        genetics = conn.execute("SELECT * FROM CatGenStats WHERE CatID=?", (cat_id,)).fetchone()
        if request.method == "POST":
            upsert_stats(conn, "CatStats", cat_id, parse_stat_form(request.form))
            gen_values = [int(request.form[f"gen_{name}"]) if request.form.get(f"gen_{name}", "").strip() else None for name in STAT_NAMES]
            upsert_stats(conn, "CatGenStats", cat_id, gen_values)
            flash("Stats saved.")
            return redirect(url_for("cat_detail", cat_id=cat_id))
    body = """<section class="panel"><h1>Stats · {{ cat.Name }}</h1><form method="post"><h2>Current stats</h2><div class="grid">{% for name in stat_names %}<div><label>{{ name }}</label><input type="number" name="{{ name }}" value="{{ stats[name] if stats and stats[name] is not none else '' }}"></div>{% endfor %}</div>
      <h2 style="margin-top:22px">Genetic stats</h2><div class="grid">{% for name in stat_names %}<div><label>{{ name }}</label><input type="number" name="gen_{{ name }}" value="{{ genetics[name] if genetics and genetics[name] is not none else '' }}"></div>{% endfor %}</div><p class="actions"><button>Save stats</button><a class="button secondary" href="{{ url_for('cat_detail', cat_id=cat.CatID) }}">Cancel</a></p></form></section>"""
    return page("Edit stats", body, cat=cat, stats=stats, genetics=genetics, stat_names=STAT_NAMES)


@app.route("/cats/<int:cat_id>/relationships", methods=["GET", "POST"])
def edit_relationships(cat_id):
    with get_db() as conn:
        cat = cat_or_404(conn, cat_id)
        rel = conn.execute("SELECT * FROM CatsRelationships WHERE CatID=?", (cat_id,)).fetchone()
        cats = conn.execute("SELECT CatID, Name FROM Cats WHERE CatID != ? ORDER BY Name COLLATE NOCASE", (cat_id,)).fetchall()
        if request.method == "POST":
            gender = request.form.get("Gender", "")
            sexuality = request.form.get("Sexuality", "")
            aggression = request.form.get("Agression", "")
            libido = request.form.get("Libido", "")

            if gender not in ("Male", "Female", "NonBinary", ""):
                flash("Invalid gender.")
                return redirect(url_for("edit_relationships", cat_id=cat_id))

            if sexuality not in ("straight", "bi", "gay", ""):
                flash("Invalid sexuality.")
                return redirect(url_for("edit_relationships", cat_id=cat_id))

            if aggression not in ("high", "mid", "low", ""):
                flash("Invalid aggression.")
                return redirect(url_for("edit_relationships", cat_id=cat_id))

            if libido not in ("high", "mid", "low", ""):
                flash("Invalid libido.")
                return redirect(url_for("edit_relationships", cat_id=cat_id))

            conn.execute("""
                INSERT INTO CatsRelationships
                (CatID, LovedCatID, HatedCatID, Gender, Sexuality, Agression, Libido)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(CatID) DO UPDATE SET
                LovedCatID=excluded.LovedCatID,
                HatedCatID=excluded.HatedCatID,
                Gender=excluded.Gender,
                Sexuality=excluded.Sexuality,
                Agression=excluded.Agression,
                Libido=excluded.Libido
            """, (
                cat_id,
                int_or_none(request.form.get("LovedCatID")),
                int_or_none(request.form.get("HatedCatID")),
                gender or None,
                sexuality or None,
                aggression or None,
                libido or None
            ))

            flash("Relationships saved.")
            return redirect(url_for("cat_detail", cat_id=cat_id))
    body = """<section class="panel"><h1>Relationships · {{ cat.Name }}</h1><form method="post"><div class="grid">
      <div><label>Loved cat</label><select name="LovedCatID"><option value="">None</option>{% for c in cats %}<option value="{{ c.CatID }}" {% if rel and rel.LovedCatID==c.CatID %}selected{% endif %}>{{ c.Name }}</option>{% endfor %}</select></div>
      <div><label>Hated cat</label><select name="HatedCatID"><option value="">None</option>{% for c in cats %}<option value="{{ c.CatID }}" {% if rel and rel.HatedCatID==c.CatID %}selected{% endif %}>{{ c.Name }}</option>{% endfor %}</select></div>
      <div>
    <label>Gender</label>
    <select name="Gender">
        <option value="">Unknown</option>
        <option value="Male" {% if rel and rel.Gender == 'Male' %}selected{% endif %}>Male</option>
        <option value="Female" {% if rel and rel.Gender == 'Female' %}selected{% endif %}>Female</option>
        <option value="NonBinary" {% if rel and rel.Gender == 'NonBinary' %}selected{% endif %}>NonBinary</option>
    </select>
</div>

<div>
    <label>Sexuality</label>
    <select name="Sexuality">
        <option value="">Unknown</option>
        <option value="straight" {% if rel and rel.Sexuality == 'straight' %}selected{% endif %}>Straight</option>
        <option value="bi" {% if rel and rel.Sexuality == 'bi' %}selected{% endif %}>Bi</option>
        <option value="gay" {% if rel and rel.Sexuality == 'gay' %}selected{% endif %}>Gay</option>
    </select>
</div>

<div>
    <label>Aggression</label>
    <select name="Agression">
        <option value="">Unknown</option>
        <option value="high" {% if rel and rel.Agression == 'high' %}selected{% endif %}>High</option>
        <option value="mid" {% if rel and rel.Agression == 'mid' %}selected{% endif %}>Mid</option>
        <option value="low" {% if rel and rel.Agression == 'low' %}selected{% endif %}>Low</option>
    </select>
</div>

<div>
    <label>Libido</label>
    <select name="Libido">
        <option value="">Unknown</option>
        <option value="high" {% if rel and rel.Libido == 'high' %}selected{% endif %}>High</option>
        <option value="mid" {% if rel and rel.Libido == 'mid' %}selected{% endif %}>Mid</option>
        <option value="low" {% if rel and rel.Libido == 'low' %}selected{% endif %}>Low</option>
    </select>
</div>
      </div><p class="actions"><button>Save relationships</button><a class="button secondary" href="{{ url_for('cat_detail', cat_id=cat.CatID) }}">Cancel</a></p></form></section>"""
    return page("Relationships", body, cat=cat, rel=rel, cats=cats)


@app.route("/cats/<int:cat_id>/assignments", methods=["GET", "POST"])
def assignments(cat_id):
    with get_db() as conn:
        cat = cat_or_404(conn, cat_id)

        if request.method == "POST":
            kind = request.form.get("kind")

            if kind == "mutation":
                body_part = request.form.get("body_part", "").strip()
                side = request.form.get("side", "").strip()
                try:
                    item_id = int(request.form["item_id"])
                except (KeyError, ValueError):
                    flash("Please choose a mutation.")
                    return redirect(url_for("assignments", cat_id=cat_id))

                mutation = conn.execute(
                    "SELECT BodyPart FROM Mutations WHERE MutationID=?", (item_id,)
                ).fetchone()
                part = conn.execute(
                    "SELECT Paired FROM BodyParts WHERE BodyPart=?", (body_part,)
                ).fetchone()

                if mutation is None or part is None or mutation["BodyPart"] != body_part:
                    flash("That mutation does not belong to the selected body part.")
                    return redirect(url_for("assignments", cat_id=cat_id))

                if not part["Paired"]:
                    side = ""
                elif side not in ("Left", "Right"):
                    flash("Please choose Left or Right for a paired body part.")
                    return redirect(url_for("assignments", cat_id=cat_id))

                conn.execute(
                    "INSERT INTO CatMutations (CatID, BodyPart, Side, MutationID) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(CatID, BodyPart, Side) DO UPDATE SET MutationID=excluded.MutationID",
                    (cat_id, body_part, side, item_id),
                )
                flash("Assignment saved.")
                return redirect(url_for("assignments", cat_id=cat_id))

            # skill / passive / disorder
            try:
                slot = int(request.form.get("slot", "1"))
                item_id = int(request.form["item_id"])
            except (KeyError, ValueError):
                flash("Invalid form data.")
                return redirect(url_for("assignments", cat_id=cat_id))

            if slot < 1 or slot > 4:
                flash("Slot must be between 1 and 4.")
                return redirect(url_for("assignments", cat_id=cat_id))

            if kind == "skill":
                conn.execute(
                    "INSERT INTO CatSkills (CatID, Slot, SkillID) VALUES (?, ?, ?) "
                    "ON CONFLICT(CatID, Slot) DO UPDATE SET SkillID=excluded.SkillID",
                    (cat_id, slot, item_id),
                )
            elif kind == "passive":
                conn.execute(
                    "INSERT INTO CatPassives (CatID, Slot, PassiveID) VALUES (?, ?, ?) "
                    "ON CONFLICT(CatID, Slot) DO UPDATE SET PassiveID=excluded.PassiveID",
                    (cat_id, slot, item_id),
                )
            elif kind == "disorder":
                conn.execute(
                    "INSERT INTO CatDisorders (CatID, Slot, DisorderID) VALUES (?, ?, ?) "
                    "ON CONFLICT(CatID, Slot) DO UPDATE SET DisorderID=excluded.DisorderID",
                    (cat_id, slot, item_id),
                )
            else:
                abort(400, description="Unknown assignment type")

            flash("Assignment saved.")
            return redirect(url_for("assignments", cat_id=cat_id))

        # ---------- GET ----------
        skills = conn.execute("SELECT SkillID AS id, Name AS label, Description FROM Skills ORDER BY Name COLLATE NOCASE").fetchall()
        passives = conn.execute("SELECT PassiveID AS id, Name AS label, Description FROM Passives ORDER BY Name COLLATE NOCASE").fetchall()
        disorders = conn.execute("SELECT DisorderID AS id, Name AS label, Description FROM Disorders ORDER BY Name COLLATE NOCASE").fetchall()
        mutations = conn.execute(
            "SELECT MutationID AS id, Name AS label, Description, BodyPart "
            "FROM Mutations ORDER BY Name COLLATE NOCASE"
        ).fetchall()
        body_parts = conn.execute("SELECT BodyPart, Paired FROM BodyParts ORDER BY BodyPart").fetchall()
        assigned_skills = conn.execute("SELECT cs.Slot, s.Name, s.Description FROM CatSkills cs JOIN Skills s USING(SkillID) WHERE cs.CatID=? ORDER BY cs.Slot", (cat_id,)).fetchall()
        assigned_passives = conn.execute("SELECT cp.Slot, p.Name, p.Description FROM CatPassives cp JOIN Passives p USING(PassiveID) WHERE cp.CatID=? ORDER BY cp.Slot", (cat_id,)).fetchall()
        assigned_disorders = conn.execute("SELECT cd.Slot, d.Name, d.Description FROM CatDisorders cd JOIN Disorders d USING(DisorderID) WHERE cd.CatID=? ORDER BY cd.Slot", (cat_id,)).fetchall()
        assigned_mutations = conn.execute("SELECT cm.BodyPart, cm.Side, m.Name, m.Description FROM CatMutations cm JOIN Mutations m USING(MutationID) WHERE cm.CatID=? ORDER BY cm.BodyPart, cm.Side", (cat_id,)).fetchall()

    body = """<section class="panel"><h1>Abilities & mutations · {{ cat.Name }}</h1><p class="muted">Choose an item and slot. Saving an occupied slot replaces its current item.</p><div class="grid">
      {% for kind, title, items in [('skill','Add skill',skills),('passive','Add passive',passives),('disorder','Add disorder',disorders)] %}<form class="panel" method="post"><h2>{{ title }}</h2><input type="hidden" name="kind" value="{{ kind }}"><label>Item</label><select name="item_id" required>{% for x in items %}<option value="{{ x.id }}">{{ x.label }}{% if x.Description %} — {{ x.Description }}{% endif %}</option>{% endfor %}</select><label>Slot (1–4)</label><input type="number" name="slot" min="1" max="4" value="1" required><p><button {% if not items %}disabled{% endif %}>Assign</button></p>{% if not items %}<p class="muted small">No imported data found for this category.</p>{% endif %}</form>{% endfor %}

      <form class="panel" method="post"><h2>Add mutation</h2><input type="hidden" name="kind" value="mutation">
        <label>Body part</label>
        <select name="body_part" id="mut-part" required>{% for x in body_parts %}<option value="{{ x.BodyPart }}" data-paired="{{ 1 if x.Paired else 0 }}">{{ x.BodyPart }}{% if x.Paired %} (paired){% endif %}</option>{% endfor %}</select>
        <label>Mutation</label>
        <select name="item_id" id="mut-item" required>{% for x in mutations %}<option value="{{ x.id }}" data-part="{{ x.BodyPart }}">{{ x.label }}{% if x.Description %} — {{ x.Description }}{% endif %}</option>{% endfor %}</select>
        <label>Side</label>
        <select name="side" id="mut-side"><option value="">Unspecified / unpaired</option><option value="Left">Left</option><option value="Right">Right</option></select>
        <p><button {% if not mutations or not body_parts %}disabled{% endif %}>Assign mutation</button></p>
      </form></div>

      <script>
      (function () {
        var part = document.getElementById('mut-part');
        var item = document.getElementById('mut-item');
        var side = document.getElementById('mut-side');
        if (!part || !item || !side) return;
        function refresh() {
          var first = null;
          Array.prototype.forEach.call(item.options, function (o) {
            var show = o.getAttribute('data-part') === part.value;
            o.hidden = !show;
            o.disabled = !show;
            if (show && !first) first = o;
          });
          var sel = item.options[item.selectedIndex];
          if (!sel || sel.disabled) item.value = first ? first.value : '';
          var paired = part.options[part.selectedIndex].getAttribute('data-paired') === '1';
          side.disabled = !paired;
          if (!paired) side.value = '';
        }
        part.addEventListener('change', refresh);
        refresh();
      })();
      </script>

      <h2>Assigned skills</h2>{% for x in assigned_skills %}<div class="panel" style="padding:10px 12px; margin:8px 0;"><strong>Slot {{ x.Slot }}: {{ x.Name }}</strong>{% if x.Description %}<div class="small" style="margin-top:6px; color:#d8def2;">{{ x.Description }}</div>{% endif %}</div>{% else %}<p class="muted">None.</p>{% endfor %}<h2>Assigned passives</h2>{% for x in assigned_passives %}<div class="panel" style="padding:10px 12px; margin:8px 0;"><strong>Slot {{ x.Slot }}: {{ x.Name }}</strong>{% if x.Description %}<div class="small" style="margin-top:6px; color:#d8def2;">{{ x.Description }}</div>{% endif %}</div>{% else %}<p class="muted">None.</p>{% endfor %}<h2>Assigned disorders</h2>{% for x in assigned_disorders %}<div class="panel" style="padding:10px 12px; margin:8px 0;"><strong>Slot {{ x.Slot }}: {{ x.Name }}</strong>{% if x.Description %}<div class="small" style="margin-top:6px; color:#d8def2;">{{ x.Description }}</div>{% endif %}</div>{% else %}<p class="muted">None.</p>{% endfor %}<h2>Assigned mutations</h2>{% for x in assigned_mutations %}<div class="panel" style="padding:10px 12px; margin:8px 0;"><strong>{{ x.BodyPart }}{% if x.Side %} ({{ x.Side }}){% endif %}: {{ x.Name }}</strong>{% if x.Description %}<div class="small" style="margin-top:6px; color:#d8def2;">{{ x.Description }}</div>{% endif %}</div>{% else %}<p class="muted">None.</p>{% endfor %}<p><a class="button secondary" href="{{ url_for('cat_detail', cat_id=cat.CatID) }}">Back to profile</a></p></section>"""
    return page("Assignments", body, cat=cat, skills=skills, passives=passives, disorders=disorders, mutations=mutations, body_parts=body_parts, assigned_skills=assigned_skills, assigned_passives=assigned_passives, assigned_disorders=assigned_disorders, assigned_mutations=assigned_mutations)

@app.route("/breeding", methods=["GET", "POST"])
def breeding():
    result = None
    parent1_id = None
    parent2_id = None
    parent1_name = None
    parent2_name = None

    with get_db() as conn:
        cats = conn.execute(
            "SELECT CatID, Name FROM Cats ORDER BY Name COLLATE NOCASE"
        ).fetchall()

        if request.method == "POST":
            parent1_id = int_or_none(request.form.get("parent1"))
            parent2_id = int_or_none(request.form.get("parent2"))

            if parent1_id is None or parent2_id is None:
                flash("Please select both parents.")

            elif parent1_id == parent2_id:
                flash("Choose two different cats.")

            else:
                parent1 = cat_or_404(conn, parent1_id)
                parent2 = cat_or_404(conn, parent2_id)

                parent1_name = parent1["Name"]
                parent2_name = parent2["Name"]

                _, kinship = get_inbreeding_data(conn)

                result = kinship(parent1_id, parent2_id) * 100

    body = """
    <section class="panel">
        <h1>Breeding Calculator</h1>

        <p class="muted">
            Select two cats to calculate the expected inbreeding
            coefficient of their offspring.
        </p>

        <form method="post">
            <div class="grid">

                <div>
                    <label>First parent</label>
                    <select name="parent1" required>
                        <option value="">Select a cat</option>
                        {% for cat in cats %}
                        <option value="{{ cat.CatID }}"
                            {% if parent1_id == cat.CatID %}selected{% endif %}>
                            {{ cat.Name }}
                        </option>
                        {% endfor %}
                    </select>
                </div>

                <div>
                    <label>Second parent</label>
                    <select name="parent2" required>
                        <option value="">Select a cat</option>
                        {% for cat in cats %}
                        <option value="{{ cat.CatID }}"
                            {% if parent2_id == cat.CatID %}selected{% endif %}>
                            {{ cat.Name }}
                        </option>
                        {% endfor %}
                    </select>
                </div>

            </div>

            <p>
                <button type="submit">Calculate coefficient</button>
            </p>
        </form>
    </section>

    {% if result is not none %}
    <section class="panel">
        <h2>Breeding result</h2>

        <p>
            <strong>{{ parent1_name }}</strong>
            ×
            <strong>{{ parent2_name }}</strong>
        </p>

        <div style="text-align:center; padding:20px;">
            <div class="muted">Expected offspring inbreeding coefficient</div>

            <div style="font-size:3rem; font-weight:750; margin:12px 0;">
                {{ "%.2f"|format(result) }}%
            </div>

            {% if result == 0 %}
                <span class="badge">No known inbreeding</span>
            {% elif result < 6.25 %}
                <span class="badge">Low coefficient</span>
            {% elif result < 12.5 %}
                <span class="badge">Moderate coefficient</span>
            {% else %}
                <span class="badge">High coefficient</span>
            {% endif %}
        </div>

        <p class="muted small">
            This is the expected coefficient for their offspring,
            based on the currently recorded pedigree.
        </p>
    </section>
    {% endif %}

    <section class="panel">
        <h2>Reference values</h2>

        <table>
            <tr><th>Relationship between parents</th><th>Coefficient</th></tr>
            <tr><td>Unrelated</td><td>0%</td></tr>
            <tr><td>First cousins</td><td>6.25%</td></tr>
            <tr><td>Half-siblings</td><td>12.50%</td></tr>
            <tr><td>Full siblings</td><td>25.00%</td></tr>
            <tr><td>Parent and offspring</td><td>25.00%</td></tr>
        </table>
    </section>

    <p>
        <a class="button secondary" href="{{ url_for('index') }}">
            Back to cats
        </a>
    </p>
    """

    return page(
        "Breeding Calculator",
        body,
        cats=cats,
        parent1_id=parent1_id,
        parent2_id=parent2_id,
        parent1_name=parent1_name,
        parent2_name=parent2_name,
        result=result
    )

@app.route("/game-data")
def catalog():
    search = request.args.get("q", "").strip().lower()
    with get_db() as conn:
        counts = {}
        for table in ("Skills", "Passives", "Disorders", "Mutations", "BodyParts"):
            counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        skills = conn.execute("SELECT Name, Class, ID, Description FROM Skills ORDER BY Name COLLATE NOCASE").fetchall()
        passives = conn.execute("SELECT Name, Class, ID, Description FROM Passives ORDER BY Name COLLATE NOCASE").fetchall()
        disorders = conn.execute("SELECT Name, Description FROM Disorders ORDER BY Name COLLATE NOCASE").fetchall()
        mutations = conn.execute("SELECT Name, Type, BodyPart, Description FROM Mutations ORDER BY Name COLLATE NOCASE").fetchall()

    def matches(row, columns):
        if not search:
            return True
        haystack = " ".join(str(value or "") for value in row[:len(columns)]).lower()
        return search in haystack

    skills = [row for row in skills if matches(row, ("Name", "Class", "ID", "Description"))]
    passives = [row for row in passives if matches(row, ("Name", "Class", "ID", "Description"))]
    disorders = [row for row in disorders if matches(row, ("Name", "Description"))]
    mutations = [row for row in mutations if matches(row, ("Name", "Type", "BodyPart", "Description"))]

    body = """<section class="panel"><h1>Imported game data</h1><p class="muted">This page reads from your existing wiki-import tables; it does not scrape the wiki again.</p>
      <form method="get" class="grid"><div><label for="q">Search imported data</label><input id="q" name="q" value="{{ q or '' }}" placeholder="Search by name, description, type, class..."></div><div style="align-self:end"><button>Search</button> <a class="button secondary" href="{{ url_for('catalog') }}">Reset</a></div></form>

      <div class="grid">{% for table, count in counts.items() %}<div class="panel"><p class="muted">{{ table }}</p><h2>{{ count }}</h2><span class="small">records</span></div>{% endfor %}</div></section>
      {% for title, rows, headers, icon_category in [('Skills', skills, ['Name','Class','ID','Description'], 'abilities'),('Passives', passives, ['Name','Class','ID','Description'], 'passives'),('Birth defects', disorders, ['Name','Description'], 'disorders'),('Mutations', mutations, ['Name','Type','Body part','Description'], None)] %}<section class="panel"><button type="button" class="foldable-toggle" aria-expanded="true"><span>{{ title }}</span><span class="chevron">▼</span></button><div class="foldable-content open"><h2 class="muted small" style="margin: 10px 0 12px;">{{ rows|length }} matches</h2>{% if rows %}<table><thead><tr>{% for h in headers %}<th>{{ h }}</th>{% endfor %}</tr></thead><tbody>{% for row in rows %}<tr>{% for value in row %}<td>{% if loop.first and icon_category %}<div class="catalog-name">{% set icon = icon_for(row[0], icon_category, row[2] if icon_category != 'disorders' else None) %}{% if icon %}<img class="game-icon catalog-icon{% if icon_category != 'abilities' %} catalog-icon-wide{% endif %}" src="{{ url_for('static', filename='icons/' ~ icon) }}" alt="">{% endif %}<span>{{ value or '—' }}</span></div>{% else %}{{ value or '—' }}{% endif %}</td>{% endfor %}</tr>{% endfor %}</tbody></table>{% else %}<p class="muted">No records match this search.</p>{% endif %}</div></section>{% endfor %}<script>
      document.querySelectorAll('.foldable-toggle').forEach(function (button) {
        button.addEventListener('click', function () {
          const content = button.nextElementSibling;
          const isOpen = content.classList.toggle('open');
          button.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        });
      });
    </script>"""
    return page("Game data", body, counts=counts, skills=skills, passives=passives, disorders=disorders, mutations=mutations, q=search, icon_for=icon_for)


@app.errorhandler(401)
def unauthorized(error):
    return redirect(url_for("login"))


@app.errorhandler(404)
def not_found(error):
    return page("Not found", "<section class='panel'><h1>Not found</h1><p>The requested cat or page does not exist.</p><a class='button' href='/'>Back to cats</a></section>"), 404


@app.errorhandler(500)
def server_error(error):
    return page("Error", "<section class='panel'><h1>Something went wrong</h1><p>Check the terminal running Flask for the error details.</p><a class='button' href='/'>Back to cats</a></section>"), 500


if __name__ == "__main__":
    ensure_db()
    print(f"Template database: {DB_PATH}")
    app.run(debug=True)
