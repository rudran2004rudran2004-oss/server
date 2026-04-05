# ⚛ Quantum Enhanced AI Payroll — Render Deployment Guide

## 🗂 Project Structure
```
quantum_payroll/
├── app.py               ← Main Flask application
├── models.py            ← SQLAlchemy ORM models
├── payroll_report.py    ← PDF report builder
├── seed_db.py           ← Demo data seeder
├── requirements.txt     ← Python dependencies
├── build.sh             ← Render build script
├── render.yaml          ← Render IaC config
├── templates/           ← Jinja2 HTML templates
│   ├── home.html
│   ├── sign_in_1.html
│   ├── emp_identiy.html
│   ├── ceo_salary.html
│   ├── payroll_clean.html
│   ├── chatbot.html
│   ├── qkd_test.html
│   ├── quantum_encryption.html
│   ├── risk_engine.html
│   ├── forensic.html
│   ├── settlement.html
│   ├── verify_document.html
│   ├── security_sign.html
│   └── partials/payslip.html
└── static/              ← CSS + JS files
```

---

## 🚀 Deploy to Render in Seconds

### Step 1 — Push to GitHub
```bash
cd quantum_payroll
git init
git add .
git commit -m "Initial commit — Quantum Payroll"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/quantum-payroll.git
git push -u origin main
```

### Step 2 — Create Render Services

**Option A: One-click with render.yaml** (recommended)
1. Go to https://dashboard.render.com
2. Click **New → Blueprint**
3. Connect your GitHub repo
4. Render reads `render.yaml` and auto-creates a web service + PostgreSQL DB

**Option B: Manual**
1. **New → PostgreSQL** → name: `quantum-payroll-db` → Free plan → Create
2. **New → Web Service** → connect repo → configure:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt && flask init-db`
   - **Start Command**: `gunicorn app:app --workers 2 --timeout 120`
   - **Environment Variables**:
     - `DATABASE_URL` → paste from your PostgreSQL **Internal Database URL**
     - `SECRET_KEY` → any random string (Render can auto-generate)

### Step 3 — Seed Demo Data
After first deploy, open the Render **Shell** tab and run:
```bash
python seed_db.py
```
This creates 50 demo employees with 12 months of salary data.

### Step 4 — Login
- URL: `https://quantum-payroll-xxxx.onrender.com`
- **Username**: `EMP00001`  **Password**: `EMP00001`

---

## 🔑 Import Your Existing Database (emp_pay.db)

If you have an existing SQLite `emp_pay.db`:

### Option A: Convert to PostgreSQL dump
```bash
pip install sqlite3-to-postgres  # or use pgloader
pgloader sqlite:///emp_pay.db postgresql://user:pass@host/dbname
```

### Option B: Run seed_db.py with your real data
Edit `seed_db.py` to load from your CSV files instead of generating random data.

### Option C: Upload CSV via the app
1. Login → Home page → Upload CSV button
2. The app reads the CSV and renders PDF reports

---

## 🌐 Routes Overview
| Route | Description | Auth Required |
|-------|-------------|---------------|
| `/` | Home / Landing page | No |
| `/sign_in` | Login page | No |
| `/emp_identity` | Employee profile card | Yes |
| `/payroll` `/salary` | Monthly payslip viewer | Yes |
| `/tax` | India payroll compliance guide | No |
| `/quantum_encryption` | Quantum algorithm comparison | Yes |
| `/risk_engine` | Real-time risk dashboard | Yes |
| `/settlement` | F&F settlement report | Yes |
| `/forensic` | Audit & forensics module | Yes |
| `/assistant` | AI chatbot (needs LM Studio) | No |
| `/qkd` | BB84 QKD simulator | Yes |
| `/verify_file` | Document signature verifier | No |
| `/encrypt` | PQC encryption demo | No |
| `/generate-pdf` | Download payroll PDF | No |

---

## 🔧 Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Set environment (optional — defaults to SQLite)
export SECRET_KEY=dev-secret-key

# Init DB and seed
flask init-db
python seed_db.py

# Run
python app.py
# → http://localhost:5000
```

---

## 📝 Notes
- **LM Studio AI chatbot**: The `/assistant` chatbot requires LM Studio running locally on port 5001. On Render, it returns a graceful fallback message.
- **PQC signing** (`liboqs`): The `oqs` library requires native compilation. On Render free tier, it's disabled with a graceful fallback. Enable by adding build dependencies.
- **PDF generation**: Uses `reportlab` (pure Python) — no `wkhtmltopdf` needed on Render.
- **Database**: SQLite for local dev, PostgreSQL for Render (auto-detected via `DATABASE_URL`).
