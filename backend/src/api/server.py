"""
server.py — FastAPI Backend (Free Stack)
Production REST API for the compliance audit pipeline.

Endpoints:
  POST /audit        — Submit YouTube URL for compliance audit
  POST /audit/manual — Submit transcript directly (skip Whisper download)
  GET  /health       — Health check
  GET  /stats        — ChromaDB stats

Run:
    uv run uvicorn backend.src.api.server:app --reload --port 8000
Then open: http://localhost:8000/docs
"""

import logging
import uuid
from typing import List, Optional

from dotenv import load_dotenv
load_dotenv(override=True)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from backend.src.graph.workflow import app as compliance_graph
from backend.src.services.vectorstore import get_or_create_collection

logging.basicConfig(
    level  = logging.INFO,
    format = "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("api_server")


# ════════════════════════════════════════════════════════════════════════════
# PYDANTIC SCHEMAS
# ════════════════════════════════════════════════════════════════════════════

class AuditRequest(BaseModel):
    """Submit a YouTube URL for full automated audit (yt-dlp + Whisper + Groq)."""
    video_url: str

    @field_validator("video_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("video_url cannot be empty. Please provide a YouTube URL.")
        if not v.startswith("http"):
            raise ValueError(f"Invalid URL: '{v}'. Must start with http:// or https://")
        if "youtube.com" not in v and "youtu.be" not in v:
            raise ValueError(f"URL does not appear to be a YouTube link: '{v}'")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {"video_url": "https://www.youtube.com/watch?v=LEC_TMc7xj4"}
        }
    }


class ManualAuditRequest(BaseModel):
    """
    Submit a transcript directly — skips yt-dlp download and Whisper transcription.
    Use this when you already have the transcript text.
    """
    video_url:  str
    transcript: str
    ocr_text:   Optional[List[str]] = []

    @field_validator("transcript")
    @classmethod
    def validate_transcript(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("transcript cannot be empty for manual audit.")
        if len(v) < 20:
            raise ValueError("transcript is too short to audit. Please provide the full transcript.")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "video_url":  "https://www.youtube.com/watch?v=LEC_TMc7xj4",
                "transcript": "Hi I'm Dr Nara here to interview John Cena the new face of Neutrogena...",
                "ocr_text":   ["Neutrogena Ultra Sheer", "SPF 100+"],
            }
        }
    }


class ComplianceIssueOut(BaseModel):
    category:    str
    severity:    str
    description: str
    timestamp:   Optional[str] = None


class AuditResponse(BaseModel):
    session_id:         str
    video_id:           str
    status:             str
    final_report:       str
    compliance_results: List[ComplianceIssueOut]
    violations_count:   int


# ════════════════════════════════════════════════════════════════════════════
# FASTAPI APP
# ════════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title       = "Brand Guardian AI — Free Stack Compliance API",
    description = (
        "Audits YouTube video ads against FTC Disclosure guidelines + "
        "YouTube Ad Specs using Whisper (local) + ChromaDB (local) + Groq LLaMA3 (free API)."
    ),
    version = "2.0.0",
)


def _build_response(session_id: str, video_id: str, final_state: dict) -> AuditResponse:
    """Helper to build AuditResponse from LangGraph final state."""
    raw_results = final_state.get("compliance_results", [])

    results = []
    for issue in raw_results:
        try:
            results.append(ComplianceIssueOut(**issue))
        except Exception as e:
            logger.warning(f"[_build_response] Skipping malformed issue: {issue} | Error: {e}")

    return AuditResponse(
        session_id         = session_id,
        video_id           = final_state.get("video_id", video_id),
        status             = final_state.get("final_status", "UNKNOWN"),
        final_report       = final_state.get("final_report", "No report generated."),
        compliance_results = results,
        violations_count   = len(results),
    )


# ── POST /audit — Full automated pipeline
@app.post("/audit", response_model=AuditResponse)
async def audit_video(request: AuditRequest):
    """
    Full automated audit pipeline:
      1. Download audio via yt-dlp
      2. Transcribe with Whisper (local)
      3. Retrieve rules from ChromaDB (local)
      4. Audit with Groq LLaMA3 (free API)
      5. Return compliance report

    ⚠️ First run downloads Whisper model (~74MB). Subsequent runs are fast.
    Typical time: 2-5 minutes for a 30-second ad.
    """
    session_id = str(uuid.uuid4())
    video_id   = f"vid_{session_id[:8]}"
    logger.info(f"[/audit] Session: {session_id} | URL: {request.video_url}")

    initial_inputs = {
        "video_url":          request.video_url,
        "video_id":           video_id,
        "compliance_results": [],
        "errors":             [],
    }

    try:
        final_state = compliance_graph.invoke(initial_inputs)
        return _build_response(session_id, video_id, final_state)
    except Exception as e:
        logger.error(f"[/audit] Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── POST /audit/manual — Skip download, provide transcript directly
@app.post("/audit/manual", response_model=AuditResponse)
async def audit_manual(request: ManualAuditRequest):
    """
    Manual audit — provide transcript directly (no download needed).
    Use this if you already have the transcript from YouTube's own tool.

    Skips yt-dlp + Whisper. Goes straight to ChromaDB + Groq.
    Much faster (~10-30 seconds).
    """
    session_id = str(uuid.uuid4())
    video_id   = f"vid_{session_id[:8]}"
    logger.info(f"[/audit/manual] Session: {session_id}")

    # Inject transcript directly into state — bypasses transcriber_node
    initial_inputs = {
        "video_url":          request.video_url,
        "video_id":           video_id,
        "transcript":         request.transcript,
        "ocr_text":           request.ocr_text or [],
        "video_metadata":     {"platform": "YouTube", "source": "manual"},
        "compliance_results": [],
        "errors":             [],
    }

    from backend.src.graph.nodes import audit_content_node
    try:
        result = audit_content_node(initial_inputs)
        result["video_id"] = video_id
        return _build_response(session_id, video_id, result)
    except Exception as e:
        logger.error(f"[/audit/manual] Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /health
@app.get("/health")
async def health_check():
    return {
        "status":  "healthy",
        "service": "Brand Guardian AI (Free Stack)",
        "stack":   "yt-dlp + Whisper + ChromaDB + Groq LLaMA3",
    }


# ── GET /stats
@app.get("/stats")
async def stats():
    """Returns ChromaDB knowledge base stats."""
    try:
        collection = get_or_create_collection()
        count      = collection.count()
        return {
            "chromadb_chunks": count,
            "status": "ready" if count > 0 else "empty — run index_documents.py first",
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/")
async def root():
    return {
        "message": "Brand Guardian AI — Free Stack",
        "docs":    "/docs",
        "audit":   "POST /audit",
        "manual":  "POST /audit/manual",
    }
