# FakeDetector — Backend Setup Guide

## Project Structure

```
FakeDetector-backend/
├── app.py            ← Flask backend (main API server)
├── init_db.py        ← One-time database initialiser & seeder
├── requirements.txt  ← Python dependencies
├── script.js         ← Updated frontend JS (replaces FakeDetector-2/script.js)
├── news.html         ← Updated news page with filter buttons
└── fakedetector.db   ← SQLite database (auto-created on first run)
```

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Initialise the database
```bash
python init_db.py
```
This creates `fakedetector.db` and seeds it with:
- 5 demo detection history records
- 9 curated news articles (FAKE / REAL)
- 3 demo feedback messages

### 3. Start the backend server
```bash
python app.py
```
Server runs at **http://localhost:5000**

### 4. Connect the frontend
- Copy `script.js` → replace `FakeDetector-2/script.js`
- Copy `news.html` → replace `FakeDetector-2/news.html`
- Open `FakeDetector-2/home.html` in your browser

---

## API Endpoints

| Method | Endpoint              | Description                        |
|--------|-----------------------|------------------------------------|
| GET    | /                     | Health check                       |
| POST   | /api/detect           | Analyse text for fake news         |
| GET    | /api/history          | Paginated detection history        |
| DELETE | /api/history/clear    | Delete all history                 |
| DELETE | /api/history/<id>     | Delete one record                  |
| POST   | /api/feedback         | Submit contact/feedback form       |
| GET    | /api/feedback         | List all feedback (admin)          |
| GET    | /api/news             | Get news articles (filterable)     |
| GET    | /api/stats            | Dashboard statistics               |

### POST /api/detect — Example
```bash
curl -X POST http://localhost:5000/api/detect \
  -H "Content-Type: application/json" \
  -d '{"text": "BREAKING! Secret miracle cure EXPOSED by doctors!"}'
```
Response:
```json
{
  "id": 6,
  "result": "FAKE",
  "confidence": 91,
  "explanation": "This content contains multiple patterns commonly found in fake news.",
  "flags": ["Sensational keyword: 'breaking'", "Sensational keyword: 'secret'", "Sensational keyword: 'miracle'", "Sensational keyword: 'exposed'"]
}
```

### GET /api/history — Query Parameters
- `page` (default: 1)
- `limit` (default: 20, max: 100)
- `search` (filter by content)

### GET /api/news — Query Parameters
- `label` — `FAKE` or `REAL`
- `category` — e.g. `Health`, `Technology`, `Politics`

---

## Database Schema

### detections
| Column      | Type    | Description                        |
|-------------|---------|------------------------------------|
| id          | INTEGER | Auto-increment primary key         |
| content     | TEXT    | First 500 chars of analysed text   |
| result      | TEXT    | 'FAKE' or 'REAL'                   |
| confidence  | INTEGER | 0–100                              |
| explanation | TEXT    | Human-readable verdict explanation |
| flags       | TEXT    | JSON array of detected flag strings|
| created_at  | TEXT    | Timestamp                          |

### feedback
| Column     | Type | Description       |
|------------|------|-------------------|
| id         | INT  | Primary key       |
| name       | TEXT | Sender full name  |
| email      | TEXT | Sender email      |
| message    | TEXT | Message body      |
| created_at | TEXT | Timestamp         |

### news
| Column    | Type | Description               |
|-----------|------|---------------------------|
| id        | INT  | Primary key               |
| title     | TEXT | Article headline          |
| summary   | TEXT | Short description         |
| image_url | TEXT | Thumbnail image URL       |
| label     | TEXT | 'FAKE' or 'REAL'          |
| category  | TEXT | Health / Tech / etc.      |
| created_at| TEXT | Timestamp                 |

---

## Detection Algorithm

The backend uses a weighted keyword scoring system:

1. **Fake keywords** (+1 to +3): sensational words like "breaking", "miracle", "secret", "doctors hate", etc.
2. **Credibility boosters** (−1 to −2): phrases like "according to", "peer reviewed", "confirmed by Reuters", etc.
3. **Text quality signals**: short texts, excessive capitalisation, multiple exclamation marks

Verdict thresholds:
- Score ≥ 4 → **FAKE** (70–97% confidence)
- Score 2–3 → **FAKE** (55–80% confidence)
- Score 1   → **REAL** (68% confidence, with caution note)
- Score 0   → **REAL** (85–95% confidence)
