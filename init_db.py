"""
init_db.py — Run this once to create and seed the SQLite database.
Usage:  python init_db.py
"""

import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "fakedetector.db")


def init():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # ── Tables ────────────────────────────────────────────────────────────────

    c.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            content     TEXT    NOT NULL,
            result      TEXT    NOT NULL,
            confidence  INTEGER NOT NULL,
            explanation TEXT,
            flags       TEXT,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL,
            message    TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            summary     TEXT,
            image_url   TEXT,
            label       TEXT NOT NULL,
            category    TEXT,
            created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # ── Seed demo detection history ──────────────────────────────────────────

    c.execute("SELECT COUNT(*) FROM detections")
    if c.fetchone()[0] == 0:
        demo_detections = [
            ("Breaking! Government hiding major economic facts about inflation",
             "FAKE", 88,
             "Sensational language and unverified claims detected.",
             json.dumps(["Sensational keyword: 'breaking'", "Sensational keyword: 'hidden'"])),
            ("WHO releases official seasonal flu health report for 2025",
             "REAL", 94,
             "Content appears factual with credible sourcing.",
             json.dumps([])),
            ("Shocking truth revealed about secret currency ban plans",
             "FAKE", 81,
             "Multiple sensational keywords and emotional manipulation found.",
             json.dumps(["Sensational keyword: 'shocking'", "Sensational keyword: 'secret'"])),
            ("NASA confirms new exoplanet in habitable zone of nearby star",
             "REAL", 92,
             "Credible scientific source referenced. No fake patterns found.",
             json.dumps([])),
            ("VIRAL: Miracle herb cures diabetes overnight – doctors HATE this!",
             "FAKE", 97,
             "Extreme sensationalism, fake medical claims, emotional manipulation.",
             json.dumps(["Sensational keyword: 'viral'", "Sensational keyword: 'miracle'",
                         "Sensational keyword: 'doctors hate'", "Excessive capitalisation detected"])),
        ]
        c.executemany(
            """INSERT INTO detections (content, result, confidence, explanation, flags)
               VALUES (?, ?, ?, ?, ?)""",
            demo_detections,
        )
        print(f"  ✓ Inserted {len(demo_detections)} demo detection records")

    # ── Seed news ─────────────────────────────────────────────────────────────

    c.execute("SELECT COUNT(*) FROM news")
    if c.fetchone()[0] == 0:
        news_items = [
            ("Government hiding major economic data",
             "A viral claim says major financial data is hidden from the public. AI flags as fake.",
             "https://media.assettype.com/thequint/2026-02-12/a67kayod/hero2.jpg",
             "FAKE", "Politics"),
            ("WHO releases new health advisory",
             "World Health Organization publishes official seasonal flu report. Verified.",
             "https://www.shutterstock.com/image-photo/newspaper-headline-public-health-advisory-260nw-2553223869.jpg",
             "REAL", "Health"),
            ("AI adoption grows in Indian startups",
             "Startups report increased productivity using AI tools. Verified, 92% confidence.",
             "https://www.indianchemicalnews.com/public/thumbs/news/2023/11/19703/AI.jpeg",
             "REAL", "Technology"),
            ("Celebrity claims miracle weight loss",
             "Fake article claims celebrity lost 20 kg in a week via miracle diet.",
             "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQsRV8GJDBeAAR6hpQjDUQbHtdv5VMjpPybpw&s",
             "FAKE", "Health"),
            ("NASA discovers new exoplanet",
             "NASA confirms discovery of a new habitable exoplanet. Verified by science community.",
             "https://osr.org/wp-content/uploads/2016/05/NASA-KeplerSpaceTelescope-ArtistConcept-20141027.jpg",
             "REAL", "Science"),
            ("Secret government UFO program exposed",
             "Unverified claim about hidden UFO programs. Flagged as fake.",
             "https://cdn1.edgedatg.com/aws/v2/natgeotv/UFOsInvestigatingtheUnknown/showimages/711cebb9785e8f63172d5bd05fd1c836/1200x627-Q80_711cebb9785e8f63172d5bd05fd1c836.jpg",
             "FAKE", "Politics"),
            ("Stock market hits record high",
             "Markets reach record highs. Verified financial news.",
             "https://www.samco.in/knowledge-center/wp-content/uploads/2025/11/Nifty_sensex_marketup-4.jpg",
             "REAL", "Finance"),
            ("Miracle herbal cure for COVID-19",
             "Fake health claim about herbal COVID cure. Misleading info detected.",
             "https://factly.in/wp-content/uploads//2021/07/Madagascar-President-Exposes-WHO-False_image2.png",
             "FAKE", "Health"),
            ("Breakthrough in quantum computing",
             "Researchers achieve major quantum computing milestone. Verified.",
             "https://media.licdn.com/dms/image/v2/D4E12AQFgCxQrL1Mt0A/article-cover_image-shrink_720_1280/0/1676353795154",
             "REAL", "Technology"),
        ]
        c.executemany(
            "INSERT INTO news (title, summary, image_url, label, category) VALUES (?,?,?,?,?)",
            news_items,
        )
        print(f"  ✓ Inserted {len(news_items)} news articles")

    # ── Seed demo feedback ────────────────────────────────────────────────────

    c.execute("SELECT COUNT(*) FROM feedback")
    if c.fetchone()[0] == 0:
        demo_feedback = [
            ("Ravi Sharma", "ravi@example.com",
             "Great tool! Helped me identify fake news quickly."),
            ("Priya Singh", "priya@example.com",
             "Very useful. Wish it had URL scanning too."),
            ("Amit Kumar", "amit@example.com",
             "Accurate results on the articles I tested."),
        ]
        c.executemany(
            "INSERT INTO feedback (name, email, message) VALUES (?, ?, ?)",
            demo_feedback,
        )
        print(f"  ✓ Inserted {len(demo_feedback)} demo feedback messages")

    conn.commit()
    conn.close()
    print(f"\n✅ Database ready at: {DB_PATH}")
    print("\nTables created:")
    print("  • detections  – stores every analysis run")
    print("  • feedback    – stores user contact/feedback messages")
    print("  • news        – stores curated news articles with labels")


if __name__ == "__main__":
    print("Initialising FakeDetector database...\n")
    init()
