# Autonomous Lead & Opportunity Scouting Agent

A Python workflow agent built with `browser-use`, SQLite deduplication, and Discord webhooks to monitor job boards and client leads, filter out repeats, and surface only fresh opportunities for human review.

Built with a **business-first, quality-controlled** mindset: automate discovery and triage, keep state deterministic, and route final decisions to a person before any outreach happens.

## Problem & Who It Helps

- **Problem:** Checking multiple portals manually wastes hours every week and creates noise from reposted or already-seen listings.
- **Who it helps:** Small-business operators, agencies, and service founders (such as IT support or freelance teams) who need a clean daily signal without paying for rigid enterprise scrapers.
- **Design choice:** Uses SQLite as a lightweight source of truth so alerts stay idempotent across retries and scheduled runs.

## How the Workflow Runs

1. **Scout (`browser-use`):** Navigates target pages, extracts structured listing fields (role/lead, source, URL, summary), and handles dynamic UI states.
2. **Normalize & Fingerprint:** Canonicalizes URLs/identifiers and computes a deduplication key so minor formatting tweaks do not trigger duplicate alerts.
3. **Deduplicate (SQLite):** Checks prior runs in a local database (`seen_items` / run logs) and records timestamps + status.
4. **Notify (Discord Webhooks):** Posts concise, scannable cards for *new* items only, including failure/rate-limit notices when a run degrades.
5. **Human Gate:** Keeps outreach, applications, and pricing decisions manual until reviewed.

## Project Structure

```text
.
├── agent.py              # Orchestrates browser-use runs, dedupe checks, and webhook dispatch
├── db.py                 # SQLite schema, migrations, and idempotent upsert/query helpers
├── notifier.py           # Discord webhook payload formatter + retry/backoff handling
├── config.example.env    # Non-secret configuration template
├── requirements.txt
└── README.md
