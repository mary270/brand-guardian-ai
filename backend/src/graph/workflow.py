"""
workflow.py — LangGraph Workflow Definition
"""

import logging
from langgraph.graph import StateGraph, END

from backend.src.graph.state import VideoAuditState
from backend.src.graph.nodes import transcriber_node, audit_content_node

logger = logging.getLogger("workflow")


def should_continue(state: VideoAuditState) -> str:
    """Route: if transcription failed, go to END. Otherwise audit."""
    if not state.get("transcript"):
        logger.warning("[WORKFLOW] No transcript — skipping audit node")
        return "end"
    return "audit"


# Build graph
builder = StateGraph(VideoAuditState)

builder.add_node("transcriber", transcriber_node)
builder.add_node("auditor",     audit_content_node)

builder.set_entry_point("transcriber")

builder.add_conditional_edges(
    "transcriber",
    should_continue,
    {"audit": "auditor", "end": END},
)

builder.add_edge("auditor", END)

app = builder.compile()

logger.info("✅ LangGraph workflow compiled successfully")
