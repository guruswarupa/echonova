"""Resolve phone button values and speech transcripts without global mode state."""
import re

ALIASES = {
    "objects": {"objects", "object", "explore", "start exploring", "detect objects", "object detection", "start object detection"},
    "ocr": {"ocr", "read", "read text", "read this", "read page", "text reading"},
    "currency": {"currency", "money", "identify money", "identify currency", "check note", "read note", "detect currency"},
    "stop": {"stop", "pause", "stop detection", "stop exploring"},
}


def resolve_command(text):
    normalized = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    normalized = " ".join(normalized.split())
    for action, aliases in ALIASES.items():
        if normalized in aliases:
            return action
    return None
