"""Простое предупреждение о распространённых форматах секретов."""
import re

PATTERN = re.compile(
    r'\b\d{8,12}:[A-Za-z0-9_-]{30,}\b|'
    r'(?i:\b(?:password|api_key|bot_token|secret)\s*[:=]\s*["\'][^"\']{8,}["\'])'
)

def contains_secret(text):
    return bool(PATTERN.search(text))
