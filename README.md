# 🛡️ PhishGuard — AI-Based Phishing Detection System

> A full-stack application that detects phishing URLs, emails, and messages using a trained ML model, stores results in a CRM database, and provides dashboards for users and admins.

---

## 📁 Project Structure

```
phishing-detection/
├── backend/                        # Flask REST API
│   ├── app/
│   │   ├── __init__.py             # App factory (wires extensions + blueprints)
│   │   ├── config.py               # Dev / Test / Prod configuration classes
│   │   ├── models.py               # SQLAlchemy ORM: User, Scan, Alert
│   │   ├── auth/
│   │   │   └── routes.py           # /register /login /refresh /me
│   │   ├── ml/
│   │   │   ├── routes.py           # POST /scan
│   │   │   ├── predictor.py        # Loads model.pkl, runs inference
│   │   │   └── feature_extractor.py# URL + text feature engineering
│   │   ├── crm/
│   │   │   └── routes.py           # /history /my-stats /admin/*
│   │   └── utils/
│   │       ├── validators.py       # Input validation helpers
│   │       └── alerts.py           # SMTP email alert sender
│   ├── tests/
│   │   └── test_api.py             # Pytest integration tests
│   ├── run.py                      # Application entry point
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── Dockerfile
│   └── .env.example
│
├── ml_model/                       # Machine learning pipeline
│   ├── train.py                    # Full training script (RF / LR / GB)
│   ├── requirements.txt
│   ├── README.md
│   └── data/                       # Place your CSV dataset here
│
├── frontend/                       # React + Vite + Tailwind CSS
│   ├── src/
│   │   ├── api/
│   │   │   ├── client.js           # Axios instance with JWT interceptors
│   │   │   └── services.js         # Auth / Scan / Admin API functions
│   │   ├── hooks/
│   │   │   └── useAuth.jsx         # Auth context + hook
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── RegisterPage.jsx
│   │   │   ├── DashboardPage.jsx   # Scan form + result + stats
│   │   │   ├── HistoryPage.jsx     # Paginated scan history
│   │   │   └── AdminPage.jsx       # Admin: charts, users, scans
│   │   ├── components/shared/
│   │   │   └── Layout.jsx          # Sidebar navigation
│   │   ├── App.jsx                 # Router + guards
│   │   ├── main.jsx
│   │   └── index.css               # Tailwind + custom component classes
│   ├── index.html
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── package.json
│   ├── Dockerfile
│   ├── nginx.conf
│   └── .env.example
│
├── database/
│   └── schema.sql                  # MySQL DDL: users, scans, alerts
│
├── docker-compose.yml              # One-command full stack
└── README.md                       # ← You are here
```

---

## 🚀 Quick Start (Recommended — Docker)

**Prerequisites:** Docker Desktop installed and running.

```bash
# 1. Clone / unzip the project
cd phishing-detection

# 2. Train the ML model first (synthetic data — no dataset needed)
cd ml_model
pip install -r requirements.txt
python train.py --demo      # creates ml_model/model.pkl
cd ..

# 3. Start everything with Docker Compose
docker-compose up --build

# 4. Open in browser
#    Frontend  → http://localhost:5173
#    Backend   → http://localhost:5000/api
```

Default admin credentials (seeded by schema.sql):
- **Email:** `admin@phishguard.local`
- **Password:** `Admin@1234`

> ⚠️ Change the admin password immediately after first login in production.

---

## 🛠️ Manual Setup (Step-by-Step)

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.11+ |
| Node.js | 20+ |
| MySQL | 8.0+ |
| pip | latest |

---

### Step 1 — Database

```sql
-- Create the database and tables
mysql -u root -p < database/schema.sql
```

Or manually:
```sql
CREATE DATABASE phishguard_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

### Step 2 — Train the ML Model

```bash
cd ml_model
pip install -r requirements.txt

# Option A: Demo (synthetic data — works immediately)
python train.py --demo

# Option B: Real dataset (download from Kaggle — see ml_model/README.md)
python train.py --dataset data/phishing_dataset.csv --model rf
```

This creates `ml_model/model.pkl`. The backend will load it automatically.

---

### Step 3 — Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL, SECRET_KEY, JWT_SECRET_KEY at minimum

# Run the development server
python run.py
# → Backend running at http://localhost:5000
```

---

### Step 4 — Frontend

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env
# VITE_API_BASE_URL=/api   ← leave as-is for dev (Vite proxies /api → localhost:5000)

# Run development server
npm run dev
# → Frontend running at http://localhost:5173
```

---

## 🔌 API Documentation

All endpoints are prefixed with `/api`.

### Authentication

#### `POST /api/auth/register`
Create a new user account.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "Strong@123",
  "full_name": "Jane Doe"        // optional
}
```

**Response `201`:**
```json
{
  "message": "Account created successfully",
  "user": { "id": 1, "email": "user@example.com", "role": "user" }
}
```

---

#### `POST /api/auth/login`
Authenticate and receive JWT tokens.

**Request body:**
```json
{ "email": "user@example.com", "password": "Strong@123" }
```

**Response `200`:**
```json
{
  "access_token":  "eyJ...",
  "refresh_token": "eyJ...",
  "user": { "id": 1, "email": "user@example.com", "role": "user" }
}
```

---

#### `POST /api/auth/refresh`
Get a new access token using a refresh token.

**Header:** `Authorization: Bearer <refresh_token>`

**Response `200`:**
```json
{ "access_token": "eyJ..." }
```

---

#### `GET /api/auth/me`
Get the current user's profile.

**Header:** `Authorization: Bearer <access_token>`

---

### Scanning

#### `POST /api/scan` 🔒
Analyse a URL, email, or message for phishing.

**Header:** `Authorization: Bearer <access_token>`

**Request body:**
```json
{
  "input_data": "http://paypal-verify.tk/login?redirect=true",
  "input_type": "url"     // "url" | "email" | "message"
}
```

**Response `200`:**
```json
{
  "scan_id":    42,
  "result":     "phishing",
  "confidence": 0.9231,
  "features": {
    "url_length": 47,
    "has_ip_address": 0,
    "uses_https": 0,
    "has_suspicious_tld": 1,
    "suspicious_keyword_count": 2,
    "...": "..."
  },
  "alert": {
    "id": 15,
    "severity": "critical",
    "alert_status": "open"
  }
}
```

---

### History

#### `GET /api/history` 🔒
Get the current user's scan history (paginated).

**Query params:** `page`, `per_page`, `result` (safe|phishing), `type` (url|email|message)

**Response `200`:**
```json
{
  "scans": [ { "id": 42, "result": "phishing", "confidence": 0.92, "..." : "..." } ],
  "total": 150,
  "page": 1,
  "total_pages": 8
}
```

---

#### `GET /api/my-stats` 🔒
Aggregated counts for the user's dashboard.

---

#### `DELETE /api/history/<id>` 🔒
Delete a scan record (owner only).

---

### Admin Endpoints 🔒👑

All admin endpoints require `role: admin` in the JWT.

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/admin/stats` | Global stats + chart data |
| GET | `/api/admin/scans` | All scans (paginated) |
| GET | `/api/admin/users` | All users |
| PUT | `/api/admin/users/<id>/toggle` | Activate / deactivate user |
| PUT | `/api/admin/alerts/<id>` | Update alert status |

---

## 🔐 Environment Variables

### Backend `.env`

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Flask secret key (min 32 chars) |
| `JWT_SECRET_KEY` | ✅ | JWT signing key (min 32 chars) |
| `DATABASE_URL` | ✅ | MySQL connection string |
| `MODEL_PATH` | ✅ | Path to `model.pkl` |
| `FLASK_ENV` | — | `development` / `production` |
| `CORS_ORIGINS` | — | Allowed frontend origin |
| `ALERTS_ENABLED` | — | `true` to enable email alerts |
| `MAIL_SERVER` | — | SMTP server (e.g. smtp.gmail.com) |
| `MAIL_USERNAME` | — | SMTP username |
| `MAIL_PASSWORD` | — | SMTP app password |

### Frontend `.env`

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE_URL` | Backend URL (default `/api`) |

---

## 🧪 Running Tests

```bash
cd backend
pip install pytest
pytest -v
```

---

## 📊 Features Summary

| Feature | Details |
|---------|---------|
| **ML Detection** | Random Forest + hand-crafted URL/text features + TF-IDF char n-grams |
| **Input types** | URLs, email bodies, raw messages |
| **Confidence scores** | 0–100% with visual bar |
| **Feature breakdown** | Expandable panel showing all extracted signals |
| **CRM history** | Every scan stored with filter + pagination |
| **Alert system** | Auto-severity (low/medium/high/critical) + optional email |
| **Admin dashboard** | Charts (Recharts), user management, alert review |
| **Auth** | JWT access + refresh tokens, bcrypt password hashing |
| **RBAC** | User / Admin roles with protected routes |
| **Rate limiting** | Flask-Limiter on sensitive endpoints |
| **Dark UI** | Tailwind CSS with custom design system + animations |

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS, Recharts, Axios |
| Backend | Flask 3, Flask-JWT-Extended, Flask-SQLAlchemy, Flask-Bcrypt |
| ML | scikit-learn, pandas, numpy, joblib |
| Database | MySQL 8 with PyMySQL |
| Auth | JWT (HS256), bcrypt (12 rounds) |
| DevOps | Docker, Docker Compose, Gunicorn, Nginx |

---

## 🎓 Academic Notes

This project is designed as a **final-year university capstone** demonstrating:

1. **Machine Learning** — Feature engineering, classification pipeline, model evaluation (precision/recall/AUC)
2. **Full-Stack Development** — RESTful API design, React SPA, responsive UI
3. **Security** — JWT authentication, role-based access control, input validation
4. **Database Design** — Normalised schema with relationships and indexes
5. **Software Engineering** — Modular architecture, environment config, unit tests, Docker deployment

---

## 📝 License

MIT — free to use for academic and commercial purposes.
