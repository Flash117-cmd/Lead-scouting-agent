import sqlite3
import urllib.parse
import requests
from db import DB_PATH, init_db
from notify import flush_notifications

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"

IT_STRONG_KEYWORDS = (
    "it support",
    "helpdesk",
    "help desk",
    "service desk",
    "desktop support",
    "sysadmin",
    "system administrator",
    "systems administrator",
    "network technician",
    "network administrator",
    "it technician",
    "pc repair",
    "computer repair",
    "laptop repair",
    "hardware technician",
    "field technician",
    "junior it",
    "ict",
    "cybersecurity",
    "security analyst",
)

IT_SUPPORTING_KEYWORDS = (
    "windows 10",
    "windows 11",
    "active directory",
    "intune",
    "troubleshooting",
    "diagnostics",
    "ticketing",
    "remote support",
    "wix",
    "wordpress",
    "web support",
    "devops",
)

EXCLUDE_KEYWORDS = (
    "marketing manager",
    "copywriter",
    "seo specialist",
    "account executive",
    "sales rep",
    "office assistant",
    "data entry",
    "recruiter",
)

LOCAL_AREAS = (
    "boksburg",
    "benoni",
    "kempton park",
    "germiston",
    "east rand",
    "ekurhuleni",
    "gauteng",
)

LOCAL_QUERIES = [
    "IT technician Boksburg",
    "computer repair Boksburg",
    "helpdesk support Boksburg",
    "desktop support East Rand",
    "IT support Benoni OR Germiston OR Kempton Park",
]


def is_it_match(text: str) -> bool:
    t = text.lower()
    if any(bad in t for bad in EXCLUDE_KEYWORDS) and not any(strong in t for strong in IT_STRONG_KEYWORDS):
        return False
    strong_hits = sum(1 for k in IT_STRONG_KEYWORDS if k in t)
    support_hits = sum(1 for k in IT_SUPPORTING_KEYWORDS if k in t)
    return strong_hits >= 1 or support_hits >= 2


def fetch_remote_it_leads(limit: int = 10) -> list[tuple[str, str, str, str]]:
    jobs = []
    for params in (
        {"category": "software-dev"},
        {"search": "IT support"},
        {"search": "helpdesk"},
        {"search": "sysadmin"},
    ):
        try:
            resp = requests.get(REMOTIVE_URL, params=params, timeout=20)
            if resp.ok:
                jobs.extend(resp.json().get("jobs", []))
            else:
                print(f"[warn] remotive {params} -> HTTP {resp.status_code}")
        except requests.RequestException as e:
            print(f"[warn] remotive {params} failed: {e}")

    seen_urls = set()
    leads = []

    for job in jobs:
        url = (job.get("url") or "").strip()
        title = (job.get("title") or "").strip()
        company = (job.get("company_name") or "").strip()
        location = (job.get("candidate_required_location") or "").strip()
        if not url or not title or url in seen_urls:
            continue

        haystack = f"{title} {company} {location}"
        if not is_it_match(haystack):
            continue

        seen_urls.add(url)
        loc_tag = f" [{location}]" if location else ""
        formatted_title = f"{title} — {company}{loc_tag}" if company else f"{title}{loc_tag}"
        leads.append(("remote_it", formatted_title, url, "remotive"))

        if len(leads) >= limit:
            break

    return leads


def fetch_boksburg_it_leads(limit_per_query: int = 5) -> list[tuple[str, str, str, str]]:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    seen_urls = set()
    leads = []

    for q in LOCAL_QUERIES:
        search_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(q)}"
        try:
            resp = requests.get(search_url, headers=headers, timeout=20)
            print(f"[local-debug] '{q}' -> HTTP {resp.status_code}, bytes={len(resp.text)}")
            if not resp.ok:
                continue
        except requests.RequestException as e:
            print(f"[local-debug] '{q}' failed: {e}")
            continue

        html = resp.text
        marker = 'class="result__a"'
        idx = 0
        added = 0

        while added < limit_per_query:
            pos = html.find(marker, idx)
            if pos == -1:
                break
            href_pos = html.find('href="', pos)
            if href_pos == -1:
                break
            href_start = href_pos + 6
            href_end = html.find('"', href_start)
            url = html[href_start:href_end].strip()

            title_start = html.find(">", href_end) + 1
            title_end = html.find("</a>", title_start)
            title = html[title_start:title_end].replace("<b>", "").replace("</b>", "").strip()
            idx = title_end

            if not url or not title or url in seen_urls:
                continue

            haystack = f"{title} {url}".lower()
            if not any(area in haystack for area in LOCAL_AREAS):
                continue

            seen_urls.add(url)
            leads.append(("flash_fixes", f"[East Rand] {title}", url, "web_search"))
            added += 1

    return leads


def save_leads(leads: list[tuple[str, str, str, str]]) -> int:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    inserted = 0

    for row in leads:
        cur.execute(
            """
            INSERT OR IGNORE INTO leads (category, title, url, source)
            VALUES (?, ?, ?, ?)
            """,
            row,
        )
        inserted += cur.rowcount

    conn.commit()
    conn.close()
    return inserted


def main() -> None:
    remote_leads = fetch_remote_it_leads(limit=10)
    local_leads = fetch_boksburg_it_leads(limit_per_query=4)
    all_leads = remote_leads + local_leads

    inserted = save_leads(all_leads)
    print(
        f"[fetch] remote_it={len(remote_leads)}, local_east_rand={len(local_leads)}, "
        f"inserted_new={inserted}"
    )
    flush_notifications()


if __name__ == "__main__":
    main()
