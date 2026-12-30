import os
import sqlite3
import time
import requests
from dotenv import load_dotenv
from db import DB_PATH, init_db

load_dotenv()

WEBHOOKS = {
    "remote_it": os.getenv("DISCORD_REMOTE_IT_WEBHOOK", ""),
    "flash_fixes": os.getenv("DISCORD_FLASH_FIXES_WEBHOOK", ""),
}

def post_to_discord(webhook_url: str, content: str) -> bool:
    resp = requests.post(webhook_url, json={"content": content}, timeout=15)
    if resp.status_code == 429:
        retry_after = float(resp.json().get("retry_after", 2))
        time.sleep(retry_after)
        resp = requests.post(webhook_url, json={"content": content}, timeout=15)
    return resp.status_code in (200, 204)

def flush_notifications(limit_per_category: int = 10) -> None:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    for category, webhook_url in WEBHOOKS.items():
        if not webhook_url:
            print(f"[skip] Missing webhook for {category}")
            continue

        rows = cur.execute(
            """
            SELECT id, title, url, source
            FROM leads
            WHERE category = ? AND notified = 0
            ORDER BY id ASC
            LIMIT ?
            """,
            (category, limit_per_category),
        ).fetchall()

        for row in rows:
            source_tag = f" ({row['source']})" if row["source"] else ""
            msg = f"**{row['title']}**{source_tag}\n{row['url']}"
            if post_to_discord(webhook_url, msg):
                cur.execute("UPDATE leads SET notified = 1 WHERE id = ?", (row["id"],))
                conn.commit()
                print(f"[sent:{category}] {row['title']}")
                time.sleep(0.5)
            else:
                print(f"[err:{category}] Failed to send id={row['id']}")

    conn.close()

if __name__ == "__main__":
    flush_notifications()