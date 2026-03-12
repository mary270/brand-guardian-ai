"""
state.py — LangGraph State Definition
"""

from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict


class VideoAuditState(TypedDict, total=False):
    # Input
    video_url:    str
    video_id:     str

    # After transcription
    transcript:     str
    ocr_text:       List[str]
    video_metadata: Dict[str, Any]

    # After audit
    compliance_results: List[Dict[str, Any]]
    final_status:       str
    final_report:       str

    # Errors
    errors: List[str]
