"""Confirmation gate helpers for CRC native Google Slides."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

PLACEHOLDERS = {
    "judul slide",
    "judul teks",
    "judul pointer",
    "title",
    "subtitle",
    "text",
    "image",
    "sebuah mentari yang paras eloknya tersohor",
}


def _normalize(value: Any) -> str:
    return " ".join(str(value or "").split()).strip().casefold()


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


class ConfirmationGateError(ValueError):
    """Raised when a manifest cannot be converted into an approval gate."""


def build_topic_manifest(brief: dict[str, Any], conversation_context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a normalized topic manifest from the brief and conversation context."""
    context = conversation_context or {}
    topics = brief.get("topics") or context.get("topics") or []
    required_media = brief.get("requiredMedia") or context.get("requiredMedia") or []
    theme_overrides = brief.get("themeOverrides") or context.get("themeOverrides") or []
    open_questions = brief.get("openQuestions") or context.get("openQuestions") or []

    normalized_topics = []
    for topic in topics:
        normalized_topics.append({
            "title": str(topic.get("title", "")).strip(),
            "layoutFamily": str(topic.get("layoutFamily", "text-content")).strip(),
            "themeFamily": str(topic.get("themeFamily", "native-core")).strip(),
            "mediaSummary": str(topic.get("mediaSummary", "")).strip(),
        })

    normalized_topics = [topic for topic in normalized_topics if topic["title"]]
    if not normalized_topics:
        raise ConfirmationGateError("Topic manifest must include at least one non-empty topic.")

    return {
        "deckName": str(brief.get("deckName") or context.get("deckName") or "Untitled Deck").strip(),
        "audience": str(brief.get("audience") or context.get("audience") or "").strip(),
        "goal": str(brief.get("goal") or context.get("goal") or "").strip(),
        "topics": normalized_topics,
        "requiredMedia": [
            {
                "slotRole": str(item.get("slotRole", "")).strip(),
                "intrinsicWidth": item.get("intrinsicWidth"),
                "intrinsicHeight": item.get("intrinsicHeight"),
                "fit": str(item.get("fit", "contain")).strip(),
            }
            for item in required_media
            if item.get("slotRole")
        ],
        "themeOverrides": [str(item).strip() for item in theme_overrides if str(item).strip()],
        "openQuestions": [str(item).strip() for item in open_questions if str(item).strip()],
    }


def render_confirmation_message(topic_manifest: dict[str, Any]) -> str:
    """Render a concise confirmation message from the topic manifest."""
    lines = [
        f"Deck: {topic_manifest.get('deckName', 'Untitled Deck')}",
        f"Audience: {topic_manifest.get('audience', '-')}",
        f"Goal: {topic_manifest.get('goal', '-')}",
        "",
        "Topics:",
    ]
    for index, topic in enumerate(topic_manifest.get("topics", []), start=1):
        lines.append(
            f"{index}. {topic.get('title', '')} — {topic.get('layoutFamily', 'text-content')} — "
            f"{topic.get('themeFamily', 'native-core')} — {topic.get('mediaSummary', 'no media')}"
        )

    open_questions = topic_manifest.get("openQuestions") or []
    if open_questions:
        lines.extend(["", "Open questions:"])
        lines.extend(f"- {question}" for question in open_questions)

    lines.extend([
        "",
        "Approve this plan to proceed with duplicate and populate.",
        "",
        "Visual confirmation required: please confirm the visual summary for each topic before population begins.",
    ])
    return "\n".join(lines)


def record_approval(topic_manifest: dict[str, Any], user_reply: str) -> dict[str, Any]:
    """Record a confirmation gate from user reply."""
    normalized_reply = _normalize(user_reply)
    positive_tokens = {"iya", "ya", "yes", "approve", "approved", "go ahead", "lanjut", "lanjutkan", "ok", "oke", "setuju", "confirmed", "confirm"}
    negative_tokens = {"no", "tidak", "cancel", "batal", "reject", "rejected"}

    tokens = [token for token in normalized_reply.split() if token]
    approval = any(token in positive_tokens for token in tokens)
    if not approval and any(token in negative_tokens for token in tokens):
        approval = False

    media_summary = []
    for topic in topic_manifest.get("topics", []):
        media_summary.append(topic.get("mediaSummary") or "no media")
    if topic_manifest.get("requiredMedia"):
        media_summary.append(f"{len(topic_manifest.get('requiredMedia', []))} required media assets")

    plan_version = _sha256(
        "|".join(
            [
                topic_manifest.get("deckName", ""),
                topic_manifest.get("audience", ""),
                topic_manifest.get("goal", ""),
                "|".join(topic.get("title", "") for topic in topic_manifest.get("topics", [])),
                datetime.now(timezone.utc).date().isoformat(),
            ]
        )
    )

    return {
        "planVersion": plan_version,
        "topicCount": len(topic_manifest.get("topics", [])),
        "slideCount": len(topic_manifest.get("topics", [])),
        "themeSummary": sorted({topic.get("themeFamily", "native-core") for topic in topic_manifest.get("topics", [])}),
        "mediaSummary": media_summary,
        "userApproval": approval,
        "notes": f"Recorded from user reply on {datetime.now(timezone.utc).isoformat()}",
        "sourceManifest": topic_manifest,
        "userReplySnapshot": normalized_reply,
    }


def validate_gate(gate: dict[str, Any] | None) -> dict[str, Any]:
    """Validate that a confirmation gate is present and approved."""
    if not isinstance(gate, dict):
        raise ConfirmationGateError("Missing confirmation gate. Approval is required before duplicate/populate.")

    if not gate.get("userApproval"):
        raise ConfirmationGateError("User approval is false. Populate is blocked until the plan is approved.")

    if not gate.get("topicCount"):
        raise ConfirmationGateError("Confirmation gate must include a positive topicCount.")

    return gate
