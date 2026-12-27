from __future__ import annotations

import json
from typing import Any

from ..types import ChatHistory, ChatInfo, Gem, ModelOutput
from ..types.image import GeneratedImage, WebImage


def _image_dict(img) -> dict[str, Any]:
    if isinstance(img, WebImage):
        return {"type": "web", "url": img.url, "title": img.title}
    if isinstance(img, GeneratedImage):
        return {"type": "generated", "url": img.url, "title": img.title}
    return {"type": "unknown", "repr": repr(img)}


def model_output_to_dict(output: ModelOutput | None) -> dict[str, Any]:
    if output is None:
        return {"text": "", "metadata": [], "images": []}
    return {
        "text": output.text,
        "thoughts": output.thoughts,
        "metadata": output.metadata,
        "chat_id": output.metadata[0] if output.metadata else None,
        "images": [_image_dict(i) for i in (output.images or [])],
    }


def chat_history_to_dict(history: ChatHistory | None) -> dict[str, Any]:
    if not history or not history.turns:
        return {"turns": []}
    return {
        "turns": [
            {"role": turn.role, "text": turn.text}
            for turn in history.turns
        ]
    }


def chat_info_list(chats: list[ChatInfo] | None) -> list[dict[str, Any]]:
    if not chats:
        return []
    return [
        {
            "chat_id": c.cid,
            "title": c.title,
            "timestamp": c.timestamp,
        }
        for c in chats
    ]


def gem_to_dict(gem: Gem) -> dict[str, Any]:
    return {
        "id": gem.id,
        "name": gem.name,
        "description": gem.description,
        "prompt": gem.prompt,
        "predefined": gem.predefined,
    }


def research_result_to_dict(result) -> dict[str, Any]:
    return {
        "done": result.done,
        "text": result.text,
        "plan": {
            "chat_id": result.plan.cid,
            "title": result.plan.title,
            "research_id": result.plan.research_id,
        },
        "final_output": model_output_to_dict(result.final_output),
    }


def dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
