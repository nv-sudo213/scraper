
import sqlite3

DB_NAME = "representatives.db"

# === Create tables if not exists ===
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS geography (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        zip TEXT,
        city TEXT,
        state TEXT,
        district TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS representatives (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        title TEXT,
        party TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS rep_geography_map (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        geography_id INTEGER,
        representative_id INTEGER,
        FOREIGN KEY (geography_id) REFERENCES geography(id),
        FOREIGN KEY (representative_id) REFERENCES representatives(id)
    )
    """)

    conn.commit()
    conn.close()

# === Insert into Geography ===
def insert_geography(zip_code, state, district=None, city=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO geography (zip, city, state, district) VALUES (?, ?, ?, ?)",
        (zip_code, city, state, district),
    )
    conn.commit()
    geo_id = cur.lastrowid
    conn.close()
    return geo_id

# === Insert into Representatives ===
def insert_representative(name, title, party=None):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO representatives (name, title, party) VALUES (?, ?, ?)",
        (name, title, party),
    )
    conn.commit()
    rep_id = cur.lastrowid
    conn.close()
    return rep_id

# === Map Rep to Geography ===
def link_rep_to_geo(geo_id, rep_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO rep_geography_map (geography_id, representative_id) VALUES (?, ?)",
        (geo_id, rep_id),
    )
    conn.commit()
    conn.close()

# === Query representatives by ZIP ===
def get_reps_by_zip(zip_code):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        SELECT r.name, r.title, r.party
        FROM representatives r
        JOIN rep_geography_map m ON r.id = m.representative_id
        JOIN geography g ON g.id = m.geography_id
        WHERE g.zip = ?
    """, (zip_code,))
    rows = cur.fetchall()
    conn.close()

    reps = [{"name": row[0], "title": row[1], "party": row[2]} for row in rows]
    return {"zip": zip_code, "representatives": reps}

# === Reset DB (for testing/demo) ===
def reset_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS rep_geography_map")
    cur.execute("DROP TABLE IF EXISTS representatives")
    cur.execute("DROP TABLE IF EXISTS geography")
    conn.commit()
    conn.close()

# === Run standalone (for testing) ===
if __name__ == "__main__":
    reset_db()
    init_db()
    print("✅ Database initialized and reset.")
