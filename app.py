"""
FakeDetector Backend - Flask API with SQLite Database
Provides endpoints for: detection, history, feedback, news, stats
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
import json
import re
from datetime import datetime

app = Flask(__name__)
CORS(app)  # Allow frontend (any origin) to call the API

DB_PATH = os.path.join(os.path.dirname(__file__), "fakedetector.db")

# ─────────────────────────────────────────────
#  DATABASE SETUP
# ─────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist, seed news table."""
    conn = get_db()
    c = conn.cursor()

    # Detections / history table
    c.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            content     TEXT    NOT NULL,
            result      TEXT    NOT NULL,  -- 'FAKE' | 'REAL'
            confidence  INTEGER NOT NULL,  -- 0-100
            explanation TEXT,
            flags       TEXT,              -- JSON array of flag strings
            created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # Feedback / contact table
    c.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL,
            message    TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # News articles table
    c.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            summary     TEXT,
            image_url   TEXT,
            label       TEXT NOT NULL,  -- 'FAKE' | 'REAL'
            category    TEXT,
            created_at  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # Seed news only if empty
    c.execute("SELECT COUNT(*) FROM news")
    if c.fetchone()[0] == 0:
        seed_news = [
            ("Government hiding major economic data",
             "A viral claim says major financial data is hidden from the public. "
             "AI analysis identifies misleading info and patterns typical of fake news.",
             "https://media.assettype.com/thequint/2026-02-12/a67kayod/hero2.jpg",
             "FAKE", "Politics"),
            ("WHO releases new health advisory",
             "World Health Organization publishes official seasonal flu report. "
             "Verified and factual news with high confidence.",
             "https://www.shutterstock.com/image-photo/newspaper-headline-public-health-advisory-260nw-2553223869.jpg",
             "REAL", "Health"),
            ("AI adoption grows in Indian startups",
             "Startups report increased productivity using AI tools. "
             "Verified content with confidence level 92%.",
             "https://www.indianchemicalnews.com/public/thumbs/news/2023/11/19703/AI.jpeg",
             "REAL", "Technology"),
            ("Celebrity claims miracle weight loss",
             "A fake news article claims a celebrity lost 20 kg in a week using a miracle diet. "
             "AI flags it as misleading.",
             "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQsRV8GJDBeAAR6hpQjDUQbHtdv5VMjpPybpw&s",
             "FAKE", "Health"),
            ("NASA discovers new exoplanet",
             "NASA confirms discovery of a new habitable exoplanet. "
             "Verified by the scientific community.",
             "https://osr.org/wp-content/uploads/2016/05/NASA-KeplerSpaceTelescope-ArtistConcept-20141027.jpg",
             "REAL", "Science"),
            ("Secret government UFO program exposed",
             "Claim about UFO programs being hidden from public. Flagged as fake by AI.",
             "https://cdn1.edgedatg.com/aws/v2/natgeotv/UFOsInvestigatingtheUnknown/showimages/711cebb9785e8f63172d5bd05fd1c836/1200x627-Q80_711cebb9785e8f63172d5bd05fd1c836.jpg",
             "FAKE", "Politics"),
            ("Stock market hits record high",
             "Stock market reaches record highs. Verified financial news.",
             "https://www.samco.in/knowledge-center/wp-content/uploads/2025/11/Nifty_sensex_marketup-4.jpg",
             "REAL", "Finance"),
            ("Miracle herbal cure for COVID-19",
             "A fake health claim about herbal cure for COVID-19. AI identifies misleading info.",
             "https://factly.in/wp-content/uploads//2021/07/Madagascar-President-Exposes-WHO-False_image2.png",
             "FAKE", "Health"),
            ("Breakthrough in quantum computing",
             "Researchers achieve major quantum computing breakthrough. Verified and factual.",
             "https://media.licdn.com/dms/image/v2/D4E12AQFgCxQrL1Mt0A/article-cover_image-shrink_720_1280/0/1676353795154",
             "REAL", "Technology"),
        ]
        c.executemany(
            "INSERT INTO news (title,summary,image_url,label,category) VALUES (?,?,?,?,?)",
            seed_news
        )

    conn.commit()
    conn.close()
    print("✅ Database initialised:", DB_PATH)


# ─────────────────────────────────────────────
#  DETECTION LOGIC  (keyword-based + scoring)
# ─────────────────────────────────────────────

FAKE_KEYWORDS = {
    # Sensational language
    "breaking": 2, "viral": 2, "shocking": 2, "exposed": 2,
    "secret": 1, "miracle": 2, "conspiracy": 2, "hidden": 1,
    "leaked": 2, "banned": 1, "censored": 2, "they don't want you to know": 3,
    "mainstream media won't tell": 3, "wake up": 2, "bombshell": 2,
    # Emotional manipulation
    "unbelievable": 1, "outrageous": 1, "disgusting": 1,
    "terrifying": 1, "must share": 2, "share before deleted": 3,
    # Medical fake patterns
    "cure": 1, "doctors hate": 3, "big pharma": 2, "detox": 1,
    # Political sensationalism
    "deep state": 3, "fake president": 3, "election fraud": 2,
    "globalist": 2, "new world order": 3,
}

CREDIBILITY_BOOSTERS = {
    "according to": -1, "researchers say": -1, "study shows": -1,
    "official statement": -1, "press release": -1, "confirmed by": -1,
    "published in": -1, "peer reviewed": -2, "cdc": -1, "who says": -1,
    "nasa": -1, "reuters": -1, "associated press": -1,
}


def analyze_text(text: str) -> dict:
    """
    Analyzes text and returns verdict, confidence, explanation, and flags.
    """
    lower = text.lower()
    score = 0
    flags = []

    for kw, weight in FAKE_KEYWORDS.items():
        if kw in lower:
            score += weight
            flags.append(f"Sensational keyword: '{kw}'")

    for kw, weight in CREDIBILITY_BOOSTERS.items():
        if kw in lower:
            score += weight  # weight is negative → reduces score

    # Word count check – very short texts are less reliable
    word_count = len(text.split())
    if word_count < 20:
        score += 1
        flags.append("Very short content – harder to verify")

    # Excessive punctuation / CAPS
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    if caps_ratio > 0.3:
        score += 2
        flags.append("Excessive capitalisation detected")

    exclamations = text.count("!")
    if exclamations >= 3:
        score += 1
        flags.append(f"{exclamations} exclamation marks – emotional writing")

    # Determine verdict
    score = max(score, 0)
    if score >= 4:
        result = "FAKE"
        confidence = min(70 + score * 3, 97)
        explanation = (
            "This content contains multiple patterns commonly found in fake or "
            "misleading news: sensational language, emotional manipulation, and "
            "unverified claims."
        )
    elif score >= 2:
        result = "FAKE"
        confidence = min(55 + score * 5, 80)
        explanation = (
            "Some suspicious patterns were detected. The content may be misleading "
            "or lack credible sourcing."
        )
    elif score == 1:
        result = "REAL"
        confidence = 68
        explanation = (
            "Minor concern flagged but overall the content appears factual. "
            "Cross-check with authoritative sources."
        )
    else:
        result = "REAL"
        confidence = min(85 - score * 2, 95)
        explanation = (
            "No significant fake-news patterns detected. Content appears to be "
            "factual and credible."
        )

    return {
        "result": result,
        "confidence": int(confidence),
        "explanation": explanation,
        "flags": flags[:5],   # cap at 5 flags
        "score": score,
    }


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return jsonify({"message": "FakeDetector API is running 🚀", "version": "1.0"})


# ---------- DETECTION ----------

@app.route("/api/detect", methods=["POST"])
def detect():
    """
    POST /api/detect
    Body: { "text": "..." }
    Returns: { result, confidence, explanation, flags, id }
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"error": "No text provided"}), 400
    if len(text) > 10000:
        return jsonify({"error": "Text too long (max 10,000 chars)"}), 400

    analysis = analyze_text(text)

    # Persist to DB
    conn = get_db()
    c = conn.cursor()
    c.execute(
        """INSERT INTO detections (content, result, confidence, explanation, flags)
           VALUES (?, ?, ?, ?, ?)""",
        (
            text[:500],  # store first 500 chars
            analysis["result"],
            analysis["confidence"],
            analysis["explanation"],
            json.dumps(analysis["flags"]),
        ),
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "id": new_id,
        "result": analysis["result"],
        "confidence": analysis["confidence"],
        "explanation": analysis["explanation"],
        "flags": analysis["flags"],
    })


# ---------- HISTORY ----------

@app.route("/api/history", methods=["GET"])
def get_history():
    """
    GET /api/history?page=1&limit=20&search=keyword
    Returns paginated detection history.
    """
    page   = max(int(request.args.get("page",  1)), 1)
    limit  = min(int(request.args.get("limit", 20)), 100)
    search = request.args.get("search", "").strip()
    offset = (page - 1) * limit

    conn = get_db()
    c = conn.cursor()

    if search:
        like = f"%{search}%"
        c.execute(
            "SELECT COUNT(*) FROM detections WHERE content LIKE ? OR result LIKE ?",
            (like, like)
        )
        total = c.fetchone()[0]
        c.execute(
            """SELECT id, content, result, confidence, explanation, flags, created_at
               FROM detections WHERE content LIKE ? OR result LIKE ?
               ORDER BY id DESC LIMIT ? OFFSET ?""",
            (like, like, limit, offset)
        )
    else:
        c.execute("SELECT COUNT(*) FROM detections")
        total = c.fetchone()[0]
        c.execute(
            """SELECT id, content, result, confidence, explanation, flags, created_at
               FROM detections ORDER BY id DESC LIMIT ? OFFSET ?""",
            (limit, offset)
        )

    rows = c.fetchall()
    conn.close()

    items = []
    for r in rows:
        items.append({
            "id":          r["id"],
            "content":     r["content"],
            "result":      r["result"],
            "confidence":  r["confidence"],
            "explanation": r["explanation"],
            "flags":       json.loads(r["flags"] or "[]"),
            "created_at":  r["created_at"],
        })

    return jsonify({"total": total, "page": page, "limit": limit, "items": items})


@app.route("/api/history/<int:record_id>", methods=["DELETE"])
def delete_history_record(record_id):
    """DELETE /api/history/<id>  – delete one record."""
    conn = get_db()
    conn.execute("DELETE FROM detections WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": record_id})


@app.route("/api/history/clear", methods=["DELETE"])
def clear_history():
    """DELETE /api/history/clear  – wipe all records."""
    conn = get_db()
    conn.execute("DELETE FROM detections")
    conn.commit()
    conn.close()
    return jsonify({"message": "History cleared"})


# ---------- FEEDBACK ----------

@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    """
    POST /api/feedback
    Body: { "name": "...", "email": "...", "message": "..." }
    """
    data    = request.get_json(silent=True) or {}
    name    = data.get("name",    "").strip()
    email   = data.get("email",   "").strip()
    message = data.get("message", "").strip()

    if not name or not email or not message:
        return jsonify({"error": "All fields are required"}), 400

    # Basic email validation
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({"error": "Invalid email address"}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute(
        "INSERT INTO feedback (name, email, message) VALUES (?, ?, ?)",
        (name, email, message)
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Feedback submitted successfully! Thank you."})


@app.route("/api/feedback", methods=["GET"])
def get_feedback():
    """GET /api/feedback – list all feedback messages (admin use)."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM feedback ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------- NEWS ----------

@app.route("/api/news", methods=["GET"])
def get_news():
    """
    GET /api/news?label=FAKE&category=Health
    Returns news articles, optionally filtered.
    """
    label    = request.args.get("label",    "").upper()
    category = request.args.get("category", "").strip()

    query  = "SELECT * FROM news WHERE 1=1"
    params = []

    if label in ("FAKE", "REAL"):
        query += " AND label = ?"
        params.append(label)
    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY id DESC"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------- STATS ----------

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """
    GET /api/stats
    Returns aggregate statistics for the dashboard.
    """
    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM detections")
    total = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM detections WHERE result = 'FAKE'")
    fake_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM detections WHERE result = 'REAL'")
    real_count = c.fetchone()[0]

    c.execute("SELECT AVG(confidence) FROM detections")
    avg_conf = c.fetchone()[0] or 0

    c.execute("SELECT COUNT(*) FROM feedback")
    feedback_count = c.fetchone()[0]

    conn.close()

    return jsonify({
        "total_analyses":   total,
        "fake_detected":    fake_count,
        "real_detected":    real_count,
        "avg_confidence":   round(avg_conf, 1),
        "feedback_count":   feedback_count,
    })


# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("🚀 Starting FakeDetector backend on http://localhost:5000")
    app.run(debug=True, port=5000)

model = pickle.load(open("fake_news_model.pkl","rb"))

vectorizer = pickle.load(open("vectorizer.pkl","rb"))