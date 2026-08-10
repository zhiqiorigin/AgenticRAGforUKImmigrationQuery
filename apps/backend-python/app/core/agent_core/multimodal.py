from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage

from app.core.agent_core.contracts import AgentImageAttachment


def human_message(
    text: str,
    attachments: list[AgentImageAttachment],
) -> HumanMessage:
    if not attachments:
        return HumanMessage(content=text)
    content: list[dict[str, Any]] = [{"type": "text", "text": text}]
    content.extend(
        {
            "type": "image_url",
            "image_url": attachment.data_url,
        }
        for attachment in attachments
    )
    return HumanMessage(content=content)
