import sqlite3

DB_PATH = "leads.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,          -- 'remote_it' or 'flash_fixes'
            title TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            source TEXT,
            notified INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cols = {row[1] for row in cur.execute("PRAGMA table_info(leads)")}
    if "notified" not in cols:
        cur.execute("ALTER TABLE leads ADD COLUMN notified INTEGER NOT NULL DEFAULT 0")
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()