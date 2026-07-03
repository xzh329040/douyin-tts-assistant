# server/event_handler.py
import queue
import threading
import time
from dataclasses import dataclass
from typing import Optional, Callable
from server.config import AppConfig
from server.models import QueueStats


@dataclass
class ChatMessage:
    username: str
    content: str


@dataclass
class WelcomeEvent:
    username: str


class EventHandler:
    def __init__(self, config: AppConfig):
        self.config = config
        self.chat_queue: queue.Queue = queue.Queue()
        self.welcome_queue: queue.Queue = queue.Queue()
        self._last_chat_content: str = ""
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._on_speak: Optional[Callable[[str, str, str], None]] = None
        self._history: list[dict] = []

    def set_on_speak(self, callback: Callable[[str, str, str], None]) -> None:
        self._on_speak = callback

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
        # Clear queues so stale data doesn't linger
        self._drain_queue(self.chat_queue)
        self._drain_queue(self.welcome_queue)
        self._history.clear()

    @staticmethod
    def _drain_queue(q: queue.Queue) -> None:
        while True:
            try:
                q.get_nowait()
            except queue.Empty:
                break

    def enqueue_chat(self, msg: ChatMessage) -> bool:
        if not self.config.chat_enabled:
            return False
        if self._should_filter_chat(msg.content):
            return False
        while self.chat_queue.qsize() >= self.config.chat_queue_max:
            try:
                self.chat_queue.get_nowait()
            except queue.Empty:
                break
        self.chat_queue.put(msg)
        return True

    def enqueue_welcome(self, evt: WelcomeEvent) -> bool:
        if not self.config.welcome_enabled:
            return False
        while self.welcome_queue.qsize() >= self.config.welcome_queue_max:
            try:
                self.welcome_queue.get_nowait()
            except queue.Empty:
                break
        self.welcome_queue.put(evt)
        return True

    def get_stats(self) -> QueueStats:
        return QueueStats(
            chat_queue_size=self.chat_queue.qsize(),
            welcome_queue_size=self.welcome_queue.qsize(),
            max_chat_queue=self.config.chat_queue_max,
            max_welcome_queue=self.config.welcome_queue_max,
        )

    def get_history(self, n: int = 50) -> list[dict]:
        items = list(self._history)
        return items[-n:] if len(items) > n else items

    def _should_filter_chat(self, content: str) -> bool:
        content = content.strip()
        if not content:
            return True
        if content.isdigit():
            return True
        if content == self._last_chat_content:
            return True
        self._last_chat_content = content
        has_meaningful = any(
            '一' <= c <= '鿿' or c.isalpha()
            for c in content
        )
        if not has_meaningful and len(content) <= 3:
            return True
        return False

    def _process_loop(self) -> None:
        last_speak_time = 0.0
        toggle = False  # Alternate between welcome and chat to avoid starvation
        while self._running:
            now = time.time()
            if now - last_speak_time < self.config.chat_interval:
                time.sleep(0.1)
                continue

            processed = False

            if not toggle:
                # Try welcome
                try:
                    evt: WelcomeEvent = self.welcome_queue.get_nowait()
                    text = self.config.format_welcome(evt.username)
                    self._do_speak(text)
                    self._add_history("welcome", evt.username, text)
                    last_speak_time = time.time()
                    processed = True
                except queue.Empty:
                    pass

            if not processed:
                # Try chat
                try:
                    msg: ChatMessage = self.chat_queue.get_nowait()
                    text = f"{msg.username}说{msg.content}"
                    self._do_speak(text)
                    self._add_history("chat", msg.username, msg.content)
                    last_speak_time = time.time()
                    processed = True
                except queue.Empty:
                    pass

            if not processed and toggle:
                # Try welcome on the second pass
                try:
                    evt: WelcomeEvent = self.welcome_queue.get_nowait()
                    text = self.config.format_welcome(evt.username)
                    self._do_speak(text)
                    self._add_history("welcome", evt.username, text)
                    last_speak_time = time.time()
                    processed = True
                except queue.Empty:
                    pass

            if not processed:
                time.sleep(0.1)

            toggle = not toggle

    def _do_speak(self, text: str) -> None:
        if self._on_speak:
            self._on_speak("chat", "", text)

    def _add_history(self, htype: str, username: str, content: str) -> None:
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        self._history.append({
            "type": htype,
            "username": username,
            "content": content,
            "timestamp": ts,
        })
