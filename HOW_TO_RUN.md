# Brand Guardian AI — How to Run

## One-time Setup

### Step 1 — Open PowerShell in project folder
```powershell
cd "PATH_TO_YOUR_PROJECT_FOLDER"
```

### Step 2 — Create virtual environment
```powershell
py -3.12 -m venv .venv
```

### Step 3 — Activate venv
```powershell
.venv\Scripts\Activate.ps1
```

### Step 4 — Install dependencies
```powershell
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### Step 5 — Create .env file
Copy `.env.example` and rename it to `.env`
Fill in your actual API keys:
```
GROQ_API_KEY=your_groq_key_here
LANGCHAIN_API_KEY=your_langsmith_key_here
```

### Step 6 — Add your PDF docs
Put these files in the `docs/` folder:
- ftc-disclosure-guidelines.pdf
- youtube-ad-specs.pdf

### Step 7 — Index documents (run ONCE)
```powershell
python index_documents.py
```

---

## Every Time You Want to Run

Open **2 PowerShell terminals** in your project folder:

### Terminal 1 — Start FastAPI backend
```powershell
.venv\Scripts\Activate.ps1
uvicorn backend.src.api.server:app --reload --port 8000
```
Wait until you see: `Application startup complete.`

### Terminal 2 — Start Streamlit frontend
```powershell
.venv\Scripts\Activate.ps1
streamlit run app.py
```

Open browser at: **http://localhost:8501**

---

## How to Use

**Auto Pipeline (full):**
1. Paste a YouTube URL
2. Click Run Full Audit
3. Wait 2-5 minutes (downloads + transcribes + audits)

**Manual Transcript (fast — 10-20 seconds):**
1. Open any YouTube video
2. Click ... → Show transcript → Copy all text
3. Paste in the Manual Transcript tab
4. Click Run Manual Audit
