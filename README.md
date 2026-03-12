# ⚖️ Brand Guardian AI

> **Automated FTC Disclosure & YouTube Ad Spec Compliance Auditing Engine**  
> End-to-end agentic AI pipeline — paste a YouTube URL, get a structured PASS/FAIL verdict.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square&logo=python)
![LangGraph](https://img.shields.io/badge/LangGraph-0.0.26-orange?style=flat-square)
![Groq](https://img.shields.io/badge/Groq-LLaMA3%2070B-purple?style=flat-square)
![ChromaDB](https://img.shields.io/badge/ChromaDB-0.4.22-green?style=flat-square)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32.0-red?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)
![Cost](https://img.shields.io/badge/Cost-%240%2Fmonth-brightgreen?style=flat-square)

---

## What It Does

Brand Guardian AI audits YouTube video transcripts against **61 compliance rules**:

- **21 FTC Endorsement Disclosure Guidelines** — detects missing or vague sponsorship disclosures
- **40 YouTube Ad Specifications** — checks video format, length, headline limits, and more

Input a YouTube URL → system downloads audio → transcribes with Whisper → retrieves relevant rules via RAG → audits with Groq LLaMA3 → returns structured JSON verdict.

---

## Demo

| Mode | Input | Time |
|---|---|---|
| **Auto Pipeline** | YouTube URL | 2–5 minutes (Whisper on CPU) |
| **Manual Transcript** | Paste transcript text | 10–20 seconds |

---

## Architecture

```
YouTube URL
     │
     ▼
┌─────────────────────────────────────────────────────────┐
│                  LangGraph State Machine                  │
│                                                           │
│  ┌──────────────────┐      ┌──────────────────────────┐  │
│  │  transcriber_node │ ───▶ │   audit_content_node     │  │
│  │                   │      │                          │  │
│  │  yt-dlp download  │      │  ChromaDB RAG retrieval  │  │
│  │  Whisper STT      │      │  Groq LLaMA3 audit       │  │
│  └──────────────────┘      └──────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
     │
     ▼
FastAPI /audit endpoint
     │
     ▼
Streamlit Dashboard → PASS / FAIL + Violation Breakdown
```

---

## Tech Stack

| Technology | Role | Why |
|---|---|---|
| **yt-dlp** | Audio downloader | Downloads YouTube audio as MP3 |
| **OpenAI Whisper** | Speech-to-Text | Local CPU transcription, free |
| **ChromaDB** | Vector database | Stores PDF rule embeddings |
| **sentence-transformers** | Embedding model | all-MiniLM-L6-v2, 384 dimensions |
| **LangGraph** | Agentic orchestration | State machine pipeline |
| **Groq LLaMA3** | LLM inference | llama-3.3-70b-versatile, temp=0 |
| **LangSmith** | Observability | Per-node traces and token tracking |
| **FastAPI** | REST backend | `/audit` and `/audit/manual` endpoints |
| **Streamlit** | Frontend UI | Corporate enterprise dashboard |

**Total cost: $0/month** — Whisper runs locally, ChromaDB is embedded, Groq free tier.

---

## Project Structure

```
compliance_qa_pipeline/
├── app.py                              ← Streamlit frontend
├── index_documents.py                  ← Run ONCE to index PDFs into ChromaDB
├── requirements.txt
├── .env.example                        ← Copy to .env and fill in keys
├── docs/
│   ├── ftc-disclosure-guidelines.pdf
│   └── youtube-ad-specs.pdf
├── chroma_db/                          ← Auto-created after indexing
└── backend/src/
    ├── api/
    │   └── server.py                   ← FastAPI REST endpoints
    ├── graph/
    │   ├── nodes.py                    ← LangGraph node functions (AI brain)
    │   ├── workflow.py                 ← Graph definition and compilation
    │   └── state.py                    ← TypedDict state schema
    └── services/
        ├── vectorstore.py              ← ChromaDB query service
        └── video_processor.py          ← yt-dlp + Whisper processor
```

---

## Getting Started

### Prerequisites

- Python 3.11 or 3.12
- ffmpeg installed on your system
- Groq API key (free at [console.groq.com](https://console.groq.com))
- LangSmith API key (free at [smith.langchain.com](https://smith.langchain.com))

### Install ffmpeg

```powershell
winget install ffmpeg
```

### Setup

**1. Clone the repo**
```bash
git clone https://github.com/YOUR_USERNAME/brand-guardian-ai.git
cd brand-guardian-ai
```

**2. Create virtual environment**
```bash
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate       # Mac/Linux
```

**3. Install dependencies**
```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

**4. Configure environment**
```bash
cp .env.example .env
```
Edit `.env` and fill in your API keys:
```env
GROQ_API_KEY=your_groq_key_here
LANGCHAIN_API_KEY=your_langsmith_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=brand-guardian
GROQ_MODEL=llama-3.3-70b-versatile
WHISPER_MODEL=base
CHROMA_PATH=./chroma_db
CHROMA_COLLECTION=compliance_rules
EMBEDDING_MODEL=all-MiniLM-L6-v2
DOCS_DIR=./docs
```

**5. Add your PDF documents**

Place these files in the `docs/` folder:
- `ftc-disclosure-guidelines.pdf`
- `youtube-ad-specs.pdf`

**6. Index documents (run once)**
```bash
python index_documents.py
```

---

## Running the App

Open **two terminals** in your project folder:

**Terminal 1 — FastAPI backend:**
```bash
.venv\Scripts\Activate.ps1
uvicorn backend.src.api.server:app --reload --port 8000
```

**Terminal 2 — Streamlit frontend:**
```bash
.venv\Scripts\Activate.ps1
streamlit run app.py
```

Open your browser at **http://localhost:8501**

---

## How to Use

### Auto Pipeline (Full)
1. Paste a YouTube URL into the input field
2. Click **Run Full Audit**
3. Wait 2–5 minutes while the system downloads, transcribes, and audits
4. Review PASS/FAIL verdict, compliance score, and violation breakdown

### Manual Transcript (Fast)
1. Open any YouTube video → click `...` → **Show transcript** → copy all text
2. Switch to **Manual Transcript** tab
3. Paste the transcript
4. Click **Run Manual Audit**
5. Get results in ~15 seconds

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/audit` | Full pipeline — YouTube URL input |
| `POST` | `/audit/manual` | Fast mode — transcript text input |
| `GET` | `/health` | Health check |
| `GET` | `/stats` | ChromaDB chunk count |
| `GET` | `/docs` | Swagger UI |

### Example Request
```bash
curl -X POST http://localhost:8000/audit/manual \
  -H "Content-Type: application/json" \
  -d '{
    "video_url": "https://youtube.com/watch?v=example",
    "transcript": "Hey guys welcome back! Neutrogena sent me their new SPF 100 sunscreen...",
    "ocr_text": ["#ad", "SPF 100+"]
  }'
```

### Example Response
```json
{
  "session_id": "a1b2c3d4-...",
  "status": "FAIL",
  "violations_count": 2,
  "final_report": "The video fails FTC compliance. While '#ad' appears on screen, there is no verbal disclosure at the start of the video as required.",
  "compliance_results": [
    {
      "category": "FTC Disclosure — Verbal",
      "severity": "CRITICAL",
      "description": "No spoken disclosure at the beginning of the video. Creator must verbally state 'ad', 'sponsored', or 'advertisement'.",
      "timestamp": null
    },
    {
      "category": "FTC Disclosure — Placement",
      "severity": "HIGH",
      "description": "On-screen disclosure '#ad' appears too briefly and only at the end of the video.",
      "timestamp": null
    }
  ]
}
```

---

## RAG Pipeline

```
PDF Documents (FTC + YouTube specs)
         │
         ▼
   pypdf extraction
         │
         ▼
   Text chunking
         │
         ▼
   sentence-transformers embedding
   (all-MiniLM-L6-v2 → 384 dimensions)
         │
         ▼
   ChromaDB storage (cosine similarity index)
         │
         ▼
   At audit time: transcript → embed → top-3 retrieval
         │
         ▼
   Injected into Groq prompt as context
```

---

## Compliance Rules

### FTC Disclosure (21 rules)
- Must disclose any financial, employment, or personal relationship with a brand
- Financial includes money, free products, discounts, trips, or any perks
- Video content requires **both** verbal and visual on-screen disclosure
- Acceptable: `advertisement`, `ad`, `sponsored`, `#ad`, `#sponsored`
- Forbidden: `sp`, `spon`, `collab`, standalone `thanks`, standalone `ambassador`
- Disclosure must be placed **with** the endorsement — not buried in description

### YouTube Ad Specs (40 rules)
- Skippable in-stream: minimum 11 seconds, skippable after 5s
- Non-skippable: 15–30 seconds maximum
- Bumper ads: maximum 6 seconds
- Recommended resolution: 1080p (1920×1080)
- Headline: max 15 characters (max 10 with CTA button)

---

## Observability

All audit runs are traced in LangSmith:
- Per-node execution timing
- Input/output at each node
- Exact prompt sent to Groq
- Token count (input + output)
- Model latency in milliseconds

View traces at [smith.langchain.com](https://smith.langchain.com) → your `brand-guardian` project.

---

## License

MIT License — free to use, modify, and distribute.

---

## Author

Built by **Marya** for the AI-First Engineer Sprint application.  
A fully agentic, production-grade compliance pipeline built at $0/month.
