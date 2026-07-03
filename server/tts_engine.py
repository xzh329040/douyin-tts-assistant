# server/tts_engine.py
import asyncio
import tempfile
import os
import time
import threading
from edge_tts import Communicate
import pyglet


class TTSEngine:
    """Text-to-speech engine using Microsoft Edge TTS (free).
    Audio playback uses pyglet for silent background playback (no popup window)."""

    def __init__(self, voice: str = "zh-CN-XiaoxiaoNeural",
                 rate: int = 0, volume: int = 100):
        self.voice = voice
        self.rate = rate       # -50 to +100
        self.volume = volume   # 0 to 100
        self._speaking = False
        self._lock = threading.Lock()
        self.last_error: str | None = None

    def update_settings(self, voice: str = None, rate: int = None,
                        volume: int = None) -> None:
        if voice is not None:
            self.voice = voice
        if rate is not None:
            self.rate = max(-50, min(100, rate))
        if volume is not None:
            self.volume = max(0, min(100, volume))
        print(f"[TTS] 设置已更新: voice={self.voice}, rate={self.rate:+d}%, volume={self.volume}%")

    def speak(self, text: str) -> None:
        """Non-blocking speech. Returns immediately, plays in background thread."""
        if not text or not text.strip():
            return
        thread = threading.Thread(target=self._speak_sync, args=(text,), daemon=True)
        thread.start()

    def _speak_sync(self, text: str) -> None:
        with self._lock:
            self._speaking = True
        tmp_path = None
        try:
            rate_str = f"{self.rate:+d}%"
            # Edge-TTS only accepts "+N%" or "-N%" relative format
            # (validated via regex ^[+-]\d+%$). We generate audio at
            # default volume and control actual loudness via pyglet.
            communicate = Communicate(text, self.voice, rate=rate_str, volume="+0%")

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                tmp_path = f.name

            asyncio.run(self._generate(communicate, tmp_path))

            # Play audio silently in background using pyglet (no popup window)
            player = pyglet.media.Player()
            # Map 0-100 slider to 0.0-1.0 for precise volume control
            player.volume = max(0.0, min(1.0, self.volume / 100.0))
            source = pyglet.media.load(tmp_path)
            player.queue(source)
            player.play()

            # Wait for playback to complete (pyglet event loop ticks)
            timeout = max(5.0, len(text) / 3.0)  # generous timeout
            start = time.time()
            while player.playing and (time.time() - start) < timeout:
                pyglet.clock.tick()
                time.sleep(0.05)

            player.delete()

        except Exception as e:
            msg = str(e)
            self.last_error = msg
            print(f"[TTS Error] {msg}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
            with self._lock:
                self._speaking = False

    async def _generate(self, communicate: Communicate, output_path: str) -> None:
        await communicate.save(output_path)

    @property
    def is_speaking(self) -> bool:
        with self._lock:
            return self._speaking
