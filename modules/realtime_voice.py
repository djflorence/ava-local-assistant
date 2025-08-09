from typing import Optional, Tuple
import io
import numpy as np
import webrtcvad
from streamlit_webrtc import AudioProcessorBase
import wave


def _to_mono16k_pcm(frame) -> Tuple[bytes, int]:
    """Convert av.AudioFrame to mono 16 kHz 16-bit PCM bytes.

    Prefer PyAV's high-quality resampler; fall back to numpy resample.
    """
    import av
    assert isinstance(frame, av.AudioFrame)

    # Try high-quality resample through PyAV
    try:
        resampler = getattr(_to_mono16k_pcm, "_resampler", None)
        if resampler is None:
            from av.audio.resampler import AudioResampler
            resampler = AudioResampler(format="s16", layout="mono", rate=16000)
            _to_mono16k_pcm._resampler = resampler
        out = resampler.resample(frame)
        if not isinstance(out, list):
            out = [out]
        pcm = b"".join(f.planes[0].to_bytes() for f in out if f and f.planes)
        if pcm:
            return pcm, 16000
    except Exception:
        # fall back to numpy path
        pass

    # Fallback: convert with numpy and do linear resample to 16k
    arr = frame.to_ndarray()
    if arr.ndim == 2:
        channels_first = (arr.shape[0] <= 8 and arr.shape[0] <= arr.shape[1])
        arr = arr.mean(axis=0) if channels_first else arr.mean(axis=1)
    if arr.dtype == np.int16:
        f = arr.astype(np.float32) / 32768.0
    elif np.issubdtype(arr.dtype, np.floating):
        f = arr.astype(np.float32)
        if np.max(np.abs(f)) > 2.0:
            f = f / 32768.0
    else:
        f = arr.astype(np.float32)
        if np.max(np.abs(f)) > 2.0:
            f = f / 32768.0
    src_rate = getattr(frame, "sample_rate", None) or 48000
    target_rate = 16000
    if len(f) > 1 and src_rate != target_rate:
        out_len = int(round(len(f) * (target_rate / float(src_rate))))
        if out_len > 1:
            xp = np.linspace(0, len(f) - 1, num=len(f), dtype=np.float32)
            xnew = np.linspace(0, len(f) - 1, num=out_len, dtype=np.float32)
            f = np.interp(xnew, xp, f).astype(np.float32)
    f = np.clip(f, -1.0, 1.0)
    return (f * 32767.0).astype(np.int16).tobytes(), target_rate


def pcm16_to_wav_bytes(pcm16: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw PCM16 mono samples into a WAV container and return bytes."""
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16)
    return buf.getvalue()


class HandsFreeVadProcessor(AudioProcessorBase):
    """Audio processor with VAD segmentation and ducking support.

    Exposes:
      - segment_ready: bool
      - segment_bytes: Optional[bytes]
      - clear_segment()
      - set_ducking(True/False) to pause capture during TTS playback
    """
    def __init__(self) -> None:
        self.vad = webrtcvad.Vad(2)  # moderate sensitivity
        self.ducking = False
        self._buffer = bytearray()
        self._speaking = False
        self._silence_windows = 0
        self._voice_windows = 0
        self.segment_ready = False
        self.segment_bytes: Optional[bytes] = None
        # Tunables
        self.window_ms = 30
        self.min_voice_ms = 300      # require at least 0.3s speech
        self.end_silence_ms = 400    # require 0.4s silence to cut
        self.max_segment_ms = 10000  # hard cap 10s
        # Telemetry
        self.level = 0.0             # 0..1 simple RMS level estimator
        self.state = "idle"          # idle|voice|silence
        self.last_segment_time = 0.0  # epoch seconds when segment was produced
        self.frames_seen = 0
        self.last_error: Optional[str] = None
        self.keep_listening = True

    def set_ducking(self, on: bool) -> None:
        self.ducking = bool(on)

    def set_params(
        self,
        vad_mode: int | None = None,
        window_ms: int | None = None,
        min_voice_ms: int | None = None,
        end_silence_ms: int | None = None,
    ) -> None:
        """Dynamically tune VAD and segmentation thresholds.

        vad_mode: 0 (lenient) .. 3 (aggressive)
        window_ms: 10|20|30
        min_voice_ms: minimum voiced duration to trigger a segment
        end_silence_ms: trailing silence required to cut the segment
        """
        try:
            if vad_mode is not None:
                vad_mode = max(0, min(3, int(vad_mode)))
                self.vad = webrtcvad.Vad(vad_mode)
            if window_ms is not None:
                if int(window_ms) in (10, 20, 30):
                    self.window_ms = int(window_ms)
            if min_voice_ms is not None:
                self.min_voice_ms = max(60, int(min_voice_ms))
            if end_silence_ms is not None:
                self.end_silence_ms = max(120, int(end_silence_ms))
        except Exception as _:
            self.last_error = "param_set_failed"

    def clear_segment(self) -> None:
        self.segment_ready = False
        self.segment_bytes = None

    def recv(self, frame):
        if self.ducking:
            # drop frames while TTS is playing
            return frame
        self.keep_listening = True
        try:
            pcm16, sr = _to_mono16k_pcm(frame)
            self.frames_seen += 1
            window = self.window_ms
            bytes_per_sample = 2  # int16
            samples_per_window = int(sr * window / 1000)
            bytes_per_window = samples_per_window * bytes_per_sample
            min_voice_windows = max(1, int(self.min_voice_ms / window))
            end_silence_windows = max(1, int(self.end_silence_ms / window))
            max_segment_windows = max(1, int(self.max_segment_ms / window))

            for i in range(0, len(pcm16) - bytes_per_window + 1, bytes_per_window):
                chunk = pcm16[i:i+bytes_per_window]
                # level estimation
                try:
                    arr = np.frombuffer(chunk, dtype=np.int16).astype(np.float32)
                    if arr.size:
                        rms = float(np.sqrt(np.mean(np.square(arr)))) / 32768.0
                        self.level = max(0.0, min(1.0, rms * 2.5))  # mildly boosted
                except Exception:
                    pass

                is_speech = self.vad.is_speech(chunk, sr)
                if is_speech:
                    self._buffer.extend(chunk)
                    self._voice_windows += 1
                    self._silence_windows = 0
                    self._speaking = True
                    self.state = "voice"
                else:
                    if self._speaking:
                        self._silence_windows += 1
                        # If we have enough trailing silence and enough voice, cut segment
                        if self._silence_windows >= end_silence_windows and self._voice_windows >= min_voice_windows:
                            self.segment_bytes = bytes(self._buffer)
                            self.segment_ready = True
                            import time as _t
                            self.last_segment_time = _t.time()
                            self._buffer.clear()
                            self._speaking = False
                            self._silence_windows = 0
                            self._voice_windows = 0
                        # Hard cap segment length in case of continuous speech
                        elif self._voice_windows >= max_segment_windows:
                            self.segment_bytes = bytes(self._buffer)
                            self.segment_ready = True
                            import time as _t
                            self.last_segment_time = _t.time()
                            self._buffer.clear()
                            self._speaking = False
                            self._silence_windows = 0
                            self._voice_windows = 0
                    else:
                        # idle silence; ensure buffers are reset
                        self._silence_windows = 0
                        self._voice_windows = 0
                        self.state = "silence"
        except Exception as e:
            # swallow to avoid crashing the processor, but expose a hint for UI
            try:
                self.last_error = str(e)
            except Exception:
                self.last_error = "unknown"
        return frame

    # Back-compat for streamlit-webrtc older hooks
    def recv_audio(self, frame):
        return self.recv(frame)


