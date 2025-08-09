from __future__ import annotations
from typing import Protocol, List, Dict, Any

class LLMProvider(Protocol):
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str: ...

class STTProvider(Protocol):
    def transcribe(self, file_bytes: bytes, filename: str = "audio.wav") -> str: ...

class TTSProvider(Protocol):
    def synth(self, text: str) -> bytes: ...

# OpenAI-backed adapters would live here later; current app still uses direct SDK calls to avoid churn.


