import sqlite3

conn = sqlite3.connect("cat_tracker.db")
cursor = conn.cursor()

cursor.execute("PRAGMA foreign_keys = ON")

cursor.executescript("""
CREATE TABLE IF NOT EXISTS Cats (
    CatID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT,
    Parent1ID INTEGER REFERENCES Cats(CatID),
    Parent2ID INTEGER REFERENCES Cats(CatID),
    Age INTEGER,
    RoomID INTEGER,
    Alive BOOLEAN
);

CREATE TABLE IF NOT EXISTS CatsRelationships (
    CatID INTEGER PRIMARY KEY REFERENCES Cats(CatID),
    LovedCatID INTEGER REFERENCES Cats(CatID),
    HatedCatID INTEGER REFERENCES Cats(CatID),
    Gender TEXT,
    Sexuality TEXT,
    Agression TEXT,
    Libido TEXT
);

CREATE TABLE IF NOT EXISTS CatGenStats (
    CatID INTEGER PRIMARY KEY REFERENCES Cats(CatID),
    Str INTEGER,
    Dex INTEGER,
    Con INTEGER,
    Int INTEGER,
    Spd INTEGER,
    Cha INTEGER,
    Lck INTEGER
);

CREATE TABLE IF NOT EXISTS CatStats (
    CatID INTEGER PRIMARY KEY REFERENCES Cats(CatID),
    Str INTEGER,
    Dex INTEGER,
    Con INTEGER,
    Int INTEGER,
    Spd INTEGER,
    Cha INTEGER,
    Lck INTEGER
);

DROP TABLE IF EXISTS Skills;

CREATE TABLE IF NOT EXISTS Skills (
    SkillID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL,
    ID TEXT UNIQUE,
    Class TEXT,
    Description TEXT,
    UpgradeDescription TEXT,
    Tags TEXT,
    StatusEffects TEXT,
    UpgradeStatusEffects TEXT
);

CREATE TABLE IF NOT EXISTS CatSkills (
    CatID INTEGER REFERENCES Cats(CatID),
    Slot INTEGER,
    SkillID INTEGER REFERENCES Skills(SkillID),

    PRIMARY KEY (CatID, Slot)
);

CREATE TABLE IF NOT EXISTS Disorders (
    DisorderID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT,
    Description TEXT
);

CREATE TABLE IF NOT EXISTS CatDisorders (
    CatID INTEGER REFERENCES Cats(CatID),
    Slot INTEGER,
    DisorderID INTEGER REFERENCES Disorders(DisorderID),

    PRIMARY KEY (CatID, Slot)
);

CREATE TABLE IF NOT EXISTS Passives (
    PassiveID INTEGER PRIMARY KEY AUTOINCREMENT,
    ID TEXT UNIQUE NOT NULL,
    Name TEXT,
    Class TEXT,
    Description TEXT,
    UpgradeDescription TEXT,
    Tags TEXT,
    StatusEffects TEXT,
    UpgradeStatusEffects TEXT
);

CREATE TABLE IF NOT EXISTS CatPassives (
    CatID INTEGER REFERENCES Cats(CatID),
    Slot INTEGER,
    PassiveID INTEGER NOT NULL REFERENCES Passives(PassiveID),

    PRIMARY KEY (CatID, Slot)
);
CREATE TABLE IF NOT EXISTS Mutations (
    MutationID INTEGER PRIMARY KEY AUTOINCREMENT,
    Identifier TEXT UNIQUE NOT NULL,
    Name TEXT NOT NULL,
    Description TEXT,
    Tag TEXT,
    Buffs TEXT,
    Debuffs TEXT,
    Effects TEXT,
    Type TEXT NOT NULL,
    BodyPart TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS BodyParts (
    BodyPart TEXT PRIMARY KEY,
    Paired BOOLEAN
);

CREATE TABLE IF NOT EXISTS CatMutations (
    CatID INTEGER REFERENCES Cats(CatID),
    BodyPart TEXT REFERENCES BodyParts(BodyPart),
    Side TEXT,
    MutationID INTEGER NOT NULL REFERENCES Mutations(MutationID),

    PRIMARY KEY (CatID, BodyPart, Side)
);
""")

conn.commit()
conn.close()

print("Database created successfully!")