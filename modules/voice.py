import json
import io
import os
from pathlib import Path
import logging
from tempfile import NamedTemporaryFile
from typing import Any, Dict, Optional

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
VOICE_SETTINGS_PATH = DATA_DIR / "voice.json"


DEFAULT_SETTINGS: Dict[str, Any] = {
    "stt_provider": "openai",  # "openai" | "local" (reserved)
    "stt_model": "whisper-1",
    "llm_model": "gpt-4o",  # or "gpt-4o-mini"
    "tts_provider": "openai",
    # Supports: "gpt-4o-mini-tts" (default) and "tts-1-hd" for highest quality
    "tts_model": "gpt-4o-mini-tts",
    "voice": "juniper",  # preferred; fallback handled by synth call
    "audio_format": "mp3",  # mp3 | wav | opus
    "auto_play": True,
    "save_audio": False,
    "realtime_enabled": False,
    "chunked_tts": True,
    "chunk_size": 220,
}


# A maintained list of known OpenAI TTS voices. This can be expanded over time.
KNOWN_OPENAI_VOICES = [
    # Commonly available
    "alloy", "juniper", "verse", "coral", "shimmer", "onyx", "amber", "sage", "nova", "oak",
]

def list_voices() -> list[str]:
    return list(KNOWN_OPENAI_VOICES)


def load_settings() -> Dict[str, Any]:
    if VOICE_SETTINGS_PATH.exists():
        try:
            with open(VOICE_SETTINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # merge defaults to ensure new keys appear
            merged = {**DEFAULT_SETTINGS, **(data or {})}
            return merged
        except Exception:
            pass
    # write defaults on first run
    save_settings(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with open(VOICE_SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def guess_audio_mime(audio_bytes: bytes) -> str:
    """Best-effort MIME detection for small audio buffers returned by TTS.

    - WAV: starts with 'RIFF'
    - MP3: ID3 tag or MPEG frame sync 0xFF 0xF[2-4]
    - OGG: starts with 'OggS'
    Fallback to audio/mpeg.
    """
    if not audio_bytes:
        return "audio/mpeg"
    head4 = audio_bytes[:4]
    head3 = audio_bytes[:3]
    head2 = audio_bytes[:2]
    if head4 == b"RIFF":
        return "audio/wav"
    if head3 == b"ID3" or head2 in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if head4 == b"OggS":
        return "audio/ogg"
    return "audio/mpeg"


def chunk_text(text: str, max_chunk_size: int = 220) -> list[str]:
    if not text:
        return []
    if len(text) <= max_chunk_size:
        return [text]

    import re as _re

    # First pass: sentences
    sentences = _re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) + (1 if current else 0) > max_chunk_size and current:
            chunks.append(current.strip())
            current = sentence
        else:
            current += ((" " if current else "") + sentence)
    if current:
        chunks.append(current.strip())

    # Second pass: clauses for oversize chunks
    final_chunks: list[str] = []
    for ch in chunks:
        if len(ch) <= max_chunk_size:
            final_chunks.append(ch)
            continue
        clauses = _re.split(r"(?<=[,;])\s+", ch)
        cur = ""
        for clause in clauses:
            if len(cur) + len(clause) + (1 if cur else 0) > max_chunk_size and cur:
                final_chunks.append(cur.strip())
                cur = clause
            else:
                cur += ((" " if cur else "") + clause)
        if cur:
            if len(cur) <= max_chunk_size:
                final_chunks.append(cur.strip())
            else:
                # Word-level split
                words = cur.split()
                wcur = ""
                for w in words:
                    if len(wcur) + len(w) + (1 if wcur else 0) > max_chunk_size and wcur:
                        final_chunks.append(wcur.strip())
                        wcur = w
                    else:
                        wcur += ((" " if wcur else "") + w)
                if wcur:
                    final_chunks.append(wcur.strip())
    return final_chunks


def synthesize_tts_chunks(client: Any, text: str, settings: Optional[Dict[str, Any]] = None) -> list[bytes]:
    """Synthesize a list of audio chunks from text using OpenAI TTS.

    Returns a list of raw audio byte buffers in the model's encoded format.
    """
    cfg = settings or load_settings()
    max_len = int(cfg.get("chunk_size", 220) or 220)
    parts = chunk_text(text, max_len)
    outputs: list[bytes] = []
    for part in parts:
        audio = synthesize_tts(client, part, cfg)
        outputs.append(audio)
    return outputs


def synthesize_tts_chunks_parallel(client: Any, text: str, settings: Optional[Dict[str, Any]] = None, max_workers: int = 3) -> list[bytes]:
    """Generate TTS audio for text chunks in parallel, preserving order.

    Returns a list of audio byte buffers in the same order as the text.
    """
    cfg = settings or load_settings()
    parts = chunk_text(text, int(cfg.get("chunk_size", 220) or 220))
    if not parts:
        return []

    from concurrent.futures import ThreadPoolExecutor, as_completed
    results: Dict[int, bytes] = {}

    def _task(idx: int, segment: str) -> tuple[int, bytes]:
        audio = synthesize_tts(client, segment, cfg)
        return idx, audio

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = [ex.submit(_task, i, seg) for i, seg in enumerate(parts)]
        for fut in as_completed(futures):
            idx, audio = fut.result()
            results[idx] = audio

    return [results[i] for i in range(len(parts))]


def synthesize_tts(client: Any, text: str, settings: Optional[Dict[str, Any]] = None) -> bytes:
    if not text or not text.strip():
        raise ValueError("No text provided for TTS")
    if client is None:
        raise RuntimeError("OpenAI client is not initialized")

    cfg = settings or load_settings()
    provider = cfg.get("tts_provider", "openai")
    if provider != "openai":
        raise NotImplementedError("Only OpenAI TTS is implemented in this phase")

    model = cfg.get("tts_model", "gpt-4o-mini-tts")
    voice_name = cfg.get("voice", "juniper")
    fmt = cfg.get("audio_format", "mp3")

    log = logging.getLogger("ava")
    try:
        # OpenAI TTS (python >=1.0 client)
        result = client.audio.speech.create(model=model, voice=voice_name, input=text)
        # Prefer read() because some SDK versions stream
        audio_bytes: Optional[bytes] = None
        if hasattr(result, "read"):
            try:
                audio_bytes = result.read()  # type: ignore
            except Exception:
                audio_bytes = None
        if audio_bytes is None and hasattr(result, "content") and isinstance(result.content, (bytes, bytearray)):
            audio_bytes = bytes(result.content)
        if audio_bytes is None and hasattr(result, "to_bytes"):
            try:
                audio_bytes = result.to_bytes()  # type: ignore
            except Exception:
                audio_bytes = None
        # Fallback: streaming response to temp file
        if not audio_bytes:
            try:
                with client.audio.speech.with_streaming_response.create(model=model, voice=voice_name, input=text) as resp:
                    with NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                        resp.stream_to_file(tmp.name)
                        audio_bytes = Path(tmp.name).read_bytes()
            except Exception:
                audio_bytes = None
        if not audio_bytes:
            # Second fallback: safe voice alloy
            try:
                safe_voice = "alloy"
                result2 = client.audio.speech.create(model=model, voice=safe_voice, input=text)
                if hasattr(result2, "content") and isinstance(result2.content, (bytes, bytearray)):
                    audio_bytes = bytes(result2.content)
                elif hasattr(result2, "read"):
                    audio_bytes = result2.read()  # type: ignore
                elif hasattr(result2, "to_bytes"):
                    audio_bytes = result2.to_bytes()  # type: ignore
            except Exception:
                audio_bytes = None
        if not audio_bytes:
            log.error("TTS returned empty audio (model=%s voice=%s)", model, voice_name)
            raise RuntimeError("TTS returned no audio bytes")

        # Optional save
        if bool(cfg.get("save_audio", False)):
            out_dir = DATA_DIR / "audio"
            out_dir.mkdir(parents=True, exist_ok=True)
            ext = "mp3" if fmt not in {"wav", "opus"} else fmt
            out_path = out_dir / f"tts_{int(__import__('time').time())}.{ext}"
            try:
                with open(out_path, "wb") as f:
                    f.write(audio_bytes)
            except Exception:
                pass
        try:
            try:
                log.info(f"TTS bytes={len(audio_bytes or b'')} model={model} voice={voice_name}")
            except Exception:
                pass
        except Exception:
            pass
        return audio_bytes
    except Exception as e:
        # Fallback chain:
        # 1) If high-quality model rejects the requested voice, retry mini-tts with same voice
        if model.startswith("tts-1") and voice_name and voice_name != "alloy":
            try:
                alt_model = "gpt-4o-mini-tts"
                res3 = client.audio.speech.create(model=alt_model, voice=voice_name, input=text)
                if hasattr(res3, "content") and isinstance(res3.content, (bytes, bytearray)):
                    return bytes(res3.content)
                if hasattr(res3, "read"):
                    return res3.read()  # type: ignore
                if hasattr(res3, "to_bytes"):
                    return res3.to_bytes()  # type: ignore
            except Exception:
                pass
        # 2) Safe default alloy on current model
        if voice_name != "alloy":
            try:
                result = client.audio.speech.create(model=model, voice="alloy", input=text)
                if hasattr(result, "content") and isinstance(result.content, (bytes, bytearray)):
                    return bytes(result.content)
                if hasattr(result, "read"):
                    return result.read()  # type: ignore
                if hasattr(result, "to_bytes"):
                    return result.to_bytes()  # type: ignore
            except Exception:
                pass
        raise


def transcribe_audio(client: Any, file_bytes: bytes, filename: str = "audio.wav", settings: Optional[Dict[str, Any]] = None) -> str:
    """Transcribe an audio file using OpenAI Whisper.

    Writes to a temporary file on disk for maximum compatibility with the SDK.
    """
    if not file_bytes:
        raise ValueError("Empty audio input for transcription")
    if client is None:
        raise RuntimeError("OpenAI client is not initialized")

    cfg = settings or load_settings()
    provider = cfg.get("stt_provider", "openai")
    if provider != "openai":
        raise NotImplementedError("Only OpenAI Whisper STT is implemented in this phase")

    # Ensure extension to help server infer type
    ext = ".mp3" if filename.lower().endswith((".mp3", ".mpeg", ".mpga")) or cfg.get("audio_format") == "mp3" else \
          ".wav" if filename.lower().endswith(".wav") or cfg.get("audio_format") == "wav" else \
          ".m4a" if filename.lower().endswith(".m4a") else \
          ".ogg"
    tmp_path = DATA_DIR / ("tmp_upload_audio" + ext)
    tmp_path.parent.mkdir(exist_ok=True)
    with open(tmp_path, "wb") as f:
        f.write(file_bytes)

    try:
        with open(tmp_path, "rb") as f:
            tr = client.audio.transcriptions.create(
                model=cfg.get("stt_model", "whisper-1"),
                file=f,
            )
        # new SDK returns object with .text
        text = getattr(tr, "text", None)
        if not text:
            # some responses use attribute name 'text' only
            raise RuntimeError("No text returned from Whisper transcription")
        return text
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


def download_voice_previews(client: Any, model: str = "tts-1-hd", sample_text: str = "This is AVA speaking.") -> Dict[str, str]:
    """Generate short preview clips for all known voices and save under data/audio/voices/<model>.

    Returns a mapping of voice -> saved file path.
    """
    out_dir = DATA_DIR / "audio" / "voices" / model
    out_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, str] = {}
    for voice in list_voices():
        try:
            audio = synthesize_tts(client, sample_text, {**load_settings(), "tts_model": model, "voice": voice})
            ext = "mp3"
            out_path = out_dir / f"{voice}.{ext}"
            with open(out_path, "wb") as f:
                f.write(audio)
            results[voice] = str(out_path)
        except Exception:
            # Skip voices that error out
            continue
    return results


