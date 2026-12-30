import sqlite3
from db import DB_PATH, init_db
from notify import flush_notifications

init_db()
conn = sqlite3.connect(DB_PATH)
conn.execute(
    "INSERT OR IGNORE INTO leads (category, title, url, source) VALUES (?, ?, ?, ?)",
    ("remote_it", "Test Remote IT Role", "https://example.com/remote-it", "test"),
)
conn.execute(
    "INSERT OR IGNORE INTO leads (category, title, url, source) VALUES (?, ?, ?, ?)",
    ("flash_fixes", "Test Local Repair Lead", "https://example.com/flash-fixes", "test"),
)
conn.commit()
conn.close()

flush_notifications()