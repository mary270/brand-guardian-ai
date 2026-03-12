"""
nodes.py — LangGraph Node Definitions
"""

import json
import logging
import os
import re
from typing import Any, Dict, List, Tuple

from groq import Groq

from backend.src.graph.state import VideoAuditState
from backend.src.services.video_processor import VideoProcessorService
from backend.src.services.vectorstore import query_rules

logger = logging.getLogger("brand_guardian")

# ════════════════════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# ════════════════════════════════════════════════════════════════════════════

COMPLIANCE_SYSTEM_PROMPT = """You are a senior brand compliance auditor specializing in FTC guidelines and YouTube ad policies.

=== FTC DISCLOSURE RULES ===
WHEN TO DISCLOSE:
- Must disclose ANY financial, employment, personal, or family relationship with a brand
- Financial = anything of value: money, free products, discounts, perks, trips
- Disclose even if brand did NOT ask you to mention the product
- Tags, likes, pins count as endorsements and must be disclosed

HOW TO DISCLOSE:
- Disclosure must be placed WITH the endorsement — hard to miss
- INVALID placements: About Me page, end of video, buried in hashtags, hidden behind "click more"
- VIDEO endorsements MUST have BOTH verbal (spoken) AND visual (on-screen text) disclosure
- ACCEPTABLE terms: "advertisement", "ad", "sponsored", "#ad", "#sponsored"
- FORBIDDEN vague terms: "sp", "spon", "collab", standalone "thanks", standalone "ambassador"

HONESTY RULES:
- Cannot claim experience with a product not personally tried
- Cannot make scientific/health claims without proof
- Cannot make performance claims without substantiation

=== YOUTUBE AD SPECIFICATIONS 2025 ===
- Skippable in-stream: minimum 11 seconds, skippable after 5s
- Non-skippable: 15-30 seconds maximum
- Bumper ads: maximum 6 seconds
- Recommended resolution: 1080p (1920x1080)
- Headline: max 15 characters (max 10 with CTA)
- Safe zones must be respected for logos and CTAs

=== CRITICAL OUTPUT INSTRUCTIONS ===
Your response must be ONLY a valid JSON object.
NO markdown fences. NO text before or after. NO explanations.
First character: {
Last character: }"""


# ════════════════════════════════════════════════════════════════════════════
# JSON EXTRACTOR
# ════════════════════════════════════════════════════════════════════════════

def _extract_json(raw: str) -> dict:
    """Multi-strategy JSON extractor."""
    if not raw or not raw.strip():
        raise ValueError("Empty response from LLM")

    text = raw.strip()

    # Strategy 1: strip markdown fences
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Strategy 2: direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 3: brace-depth matching
    start = text.find("{")
    if start != -1:
        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except json.JSONDecodeError:
                        break

    # Strategy 4: rfind fallback
    start = text.find("{")
    end   = text.rfind("}") + 1
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

    # Strategy 5: repair truncated JSON
    start = text.find("{")
    if start != -1:
        candidate    = text[start:]
        open_arrays  = candidate.count("[") - candidate.count("]")
        open_objects = candidate.count("{") - candidate.count("}")
        repaired     = re.sub(r'[,:\s]+$', '', candidate)
        repaired    += "]" * max(0, open_arrays)
        repaired    += "}" * max(0, open_objects)
        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract JSON. Response starts with: {raw[:300]}")


# ════════════════════════════════════════════════════════════════════════════
# RAG CLEANER
# ════════════════════════════════════════════════════════════════════════════

def _clean_rag_rules(raw_rules: str) -> str:
    """
    Strips PDF boilerplate from ChromaDB retrieved text.
    Keeps only clean rule sentences, hard-capped at 800 chars
    to prevent context overflow that causes LLM to regurgitate rules.
    """
    junk_patterns = [
        "@", "http", "Ltd", "Limited", "Plaza", "Ward,", "District",
        "City,", "Kong,", "Vietnam", "Hong Kong", "Street,", "Road Central",
        "Unit ", "Floor", "Tel:", "Fax:", "sales@", ".com", ".ai",
        "[Source:", "precating", "widescreen", "thumb", "reverts",
        "16:9 format", "once played",
    ]
    cleaned = []
    for line in raw_rules.splitlines():
        stripped = line.strip()
        if not stripped or len(stripped) < 25:
            continue
        if any(p in stripped for p in junk_patterns):
            continue
        # skip lines that look like PDF metadata / headers
        if stripped.isupper() and len(stripped) < 60:
            continue
        cleaned.append(stripped)

    result = "\n".join(cleaned)
    # Hard cap at 800 chars — enough context without overwhelming the LLM
    return result[:800]


# ════════════════════════════════════════════════════════════════════════════
# GROQ CALLER
# ════════════════════════════════════════════════════════════════════════════

def _call_groq(
    groq_client: Groq,
    model: str,
    transcript: str,
    ocr_text: List[str],
    extra_rules: str,
) -> Tuple[dict, str]:
    """
    Calls Groq LLaMA3 and returns (parsed_dict, raw_content).
    Raises ValueError if JSON cannot be extracted.
    """
    ocr_section = "\n".join(ocr_text) if ocr_text else "None detected."

    # Only include extra_rules block if it has real content
    rules_block = ""
    if extra_rules and extra_rules.strip():
        rules_block = f"\n\nADDITIONAL RULES FROM KNOWLEDGE BASE:\n{extra_rules}"

    user_message = f"""You are auditing a video transcript for compliance violations.

TRANSCRIPT:
{transcript}

ON-SCREEN TEXT:
{ocr_section}{rules_block}

TASK:
1. Read the transcript carefully
2. Identify every FTC disclosure violation and YouTube Ad Spec violation
3. For EACH violation you find, add one object to compliance_results
4. If the transcript mentions a brand, product, or says "thank you" to a sponsor without clear "#ad" or "sponsored" disclosure — that is a CRITICAL FTC violation
5. If there is NO verbal AND visual disclosure for a sponsorship — that is a CRITICAL FTC violation

OUTPUT FORMAT — return ONLY this JSON, nothing else:
{{
  "compliance_results": [
    {{
      "category": "FTC Disclosure",
      "severity": "CRITICAL",
      "description": "Describe the exact violation here referencing the transcript",
      "timestamp": null
    }}
  ],
  "status": "FAIL",
  "summary": "Write 2-3 sentences summarizing what violations were found and why."
}}

IMPORTANT RULES:
- If you found violations: populate compliance_results with each one, set status to "FAIL"
- If truly no violations: set compliance_results to [], set status to "PASS"
- NEVER return status "FAIL" with an empty compliance_results array
- NEVER return status "PASS" with a non-empty compliance_results array
- severity options: CRITICAL, HIGH, MEDIUM, LOW
- Output ONLY the JSON object. First char must be {{ last char must be }}"""

    chat_completion = groq_client.chat.completions.create(
        messages=[
            {"role": "system", "content": COMPLIANCE_SYSTEM_PROMPT},
            {"role": "user",   "content": user_message},
        ],
        model       = model,
        temperature = 0,
        max_tokens  = 2500,
    )

    raw_content   = chat_completion.choices[0].message.content or ""
    finish_reason = chat_completion.choices[0].finish_reason

    logger.info(f"[GROQ] finish_reason={finish_reason} | response[:400]:\n{raw_content[:400]}")

    if finish_reason == "length":
        logger.warning("[GROQ] ⚠️ Response truncated by max_tokens — attempting JSON repair")

    parsed = _extract_json(raw_content)
    return parsed, raw_content


# ════════════════════════════════════════════════════════════════════════════
# FALLBACK
# ════════════════════════════════════════════════════════════════════════════

def _safe_fallback(reason: str) -> Dict[str, Any]:
    return {
        "compliance_results": [],
        "final_status":       "FAIL",
        "final_report":       f"Audit failed: {reason}",
        "errors":             [reason],
    }


# ════════════════════════════════════════════════════════════════════════════
# NODE 1 — TRANSCRIBER
# ════════════════════════════════════════════════════════════════════════════

def transcriber_node(state: VideoAuditState) -> Dict[str, Any]:
    video_url = state["video_url"]
    video_id  = state["video_id"]
    logger.info(f"[NODE: transcriber] Processing: {video_url}")

    try:
        processor  = VideoProcessorService()
        video_data = processor.process(url=video_url, video_id=video_id)
        logger.info(f"[NODE: transcriber] ✅ Transcript length: {len(video_data.get('transcript', ''))} chars")
        return video_data

    except Exception as e:
        logger.error(f"[NODE: transcriber] Failed: {e}")
        return {
            "errors":         [str(e)],
            "final_status":   "FAIL",
            "transcript":     "",
            "ocr_text":       [],
            "video_metadata": {},
        }


# ════════════════════════════════════════════════════════════════════════════
# NODE 2 — COMPLIANCE AUDITOR
# ════════════════════════════════════════════════════════════════════════════

def audit_content_node(state: VideoAuditState) -> Dict[str, Any]:
    logger.info("[NODE: auditor] Starting compliance audit...")

    transcript = state.get("transcript", "").strip()
    if not transcript:
        logger.warning("[NODE: auditor] No transcript available.")
        return _safe_fallback("No transcript available — video processing may have failed.")

    ocr_text = state.get("ocr_text", [])

    # ── Step 1: Truncate transcript to leave room for output tokens ───────────
    MAX_TRANSCRIPT = 2500
    if len(transcript) > MAX_TRANSCRIPT:
        transcript = transcript[:MAX_TRANSCRIPT]
        logger.warning(f"[NODE: auditor] Transcript truncated to {MAX_TRANSCRIPT} chars")

    # ── Step 2: RAG retrieval with aggressive cleaning ────────────────────────
    extra_rules = ""
    try:
        query_text = (transcript[:1500] + " " + " ".join(ocr_text)).strip()
        raw_rules  = query_rules(query_text, n_results=3)
        extra_rules = _clean_rag_rules(raw_rules)
        logger.info(f"[NODE: auditor] RAG rules after cleaning: {len(extra_rules)} chars")

        # Safety check — if cleaned rules look like garbage, discard them
        if len(extra_rules) < 30:
            logger.warning("[NODE: auditor] RAG result too short after cleaning — discarding")
            extra_rules = ""

    except Exception as e:
        logger.error(f"[NODE: auditor] ChromaDB query failed: {e}")
        extra_rules = ""

    # ── Step 3: Call Groq ─────────────────────────────────────────────────────
    groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    model       = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    raw_content = ""

    def _build_result(audit_data: dict) -> dict:
        """
        Smart result builder — auto-corrects status based on actual violations.
        If LLM says FAIL but compliance_results is empty → force PASS.
        If LLM says PASS but compliance_results has items → force FAIL.
        """
        violations = audit_data.get("compliance_results", [])
        llm_status = audit_data.get("status", "FAIL").upper()

        if not violations:
            status = "PASS"   # No violations = always PASS regardless of LLM
        else:
            status = "FAIL"   # Has violations = always FAIL

        if llm_status != status:
            logger.warning(f"[NODE: auditor] Status corrected: LLM said {llm_status} → {status} (violations={len(violations)})")

        summary = audit_data.get("summary", "")
        if not summary or summary == "No summary provided.":
            if status == "PASS":
                summary = "The video transcript passes all FTC disclosure and YouTube Ad Spec compliance checks. No violations were detected."
            else:
                summary = f"The video transcript contains {len(violations)} compliance violation(s) requiring attention."

        return {
            "compliance_results": violations,
            "final_status":       status,
            "final_report":       summary,
        }

    # Attempt 1 — with RAG context
    try:
        logger.info(f"[NODE: auditor] Attempt 1 — WITH RAG ({len(extra_rules)} chars)")
        audit_data, raw_content = _call_groq(groq_client, model, transcript, ocr_text, extra_rules)
        result = _build_result(audit_data)
        logger.info(f"[NODE: auditor] ✅ SUCCESS | status={result['final_status']} | violations={len(result['compliance_results'])}")
        return result
    except Exception as e:
        logger.warning(f"[NODE: auditor] Attempt 1 failed: {e} — retrying without RAG")

    # Attempt 2 — no RAG, system prompt rules only
    try:
        logger.info("[NODE: auditor] Attempt 2 — NO RAG")
        audit_data, raw_content = _call_groq(groq_client, model, transcript, ocr_text, "")
        result = _build_result(audit_data)
        logger.info(f"[NODE: auditor] ✅ SUCCESS (attempt 2) | status={result['final_status']}")
        return result
    except Exception as e:
        logger.error(f"[NODE: auditor] Both attempts failed: {e}")
        logger.error(f"[NODE: auditor] Last raw response:\n{raw_content}")
        return _safe_fallback(f"LLM parsing failed after 2 attempts. Raw: {raw_content[:200]}")
