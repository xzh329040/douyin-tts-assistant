# gui/api_client.py
import json
import threading
import time
from typing import Optional, Callable
import httpx
import websockets.sync.client as ws_client


class APIClient:
    """HTTP + WebSocket client for communicating with the backend server."""

    def __init__(self, base_url: str = "http://127.0.0.1:8765"):
        self.base_url = base_url
        self.ws_url = base_url.replace("http://", "ws://") + "/ws"
        self._ws: Optional[ws_client.ClientConnection] = None
        self._ws_thread: Optional[threading.Thread] = None
        self._running = False
        self.on_event: Optional[Callable[[dict], None]] = None

    # ---- HTTP Methods ----

    def connect_room(self, url: str = None, room_id: str = None) -> dict:
        body = {}
        if url:
            body["url"] = url
        if room_id:
            body["room_id"] = room_id
        r = httpx.post(f"{self.base_url}/api/connect", json=body, timeout=10)
        return r.json()

    def disconnect_room(self) -> dict:
        r = httpx.post(f"{self.base_url}/api/disconnect", timeout=5)
        return r.json()

    def get_status(self) -> dict:
        r = httpx.get(f"{self.base_url}/api/status", timeout=5)
        return r.json()

    def get_history(self) -> dict:
        r = httpx.get(f"{self.base_url}/api/history", timeout=5)
        return r.json()

    def get_settings(self) -> dict:
        r = httpx.get(f"{self.base_url}/api/settings", timeout=5)
        return r.json()

    def update_settings(self, changes: dict) -> dict:
        r = httpx.put(f"{self.base_url}/api/settings", json=changes, timeout=5)
        return r.json()

    # ---- Debug Methods ----

    def debug_chat(self, username: str = "测试用户", content: str = "测试弹幕") -> dict:
        r = httpx.post(f"{self.base_url}/api/debug/chat",
                       json={"username": username, "content": content}, timeout=5)
        return r.json()

    def debug_join(self, username: str = "新用户") -> dict:
        r = httpx.post(f"{self.base_url}/api/debug/join",
                       json={"username": username}, timeout=5)
        return r.json()

    def debug_tts(self, text: str = "测试语音播报") -> dict:
        r = httpx.post(f"{self.base_url}/api/debug/tts",
                       json={"text": text}, timeout=5)
        return r.json()

    # ---- WebSocket Methods ----

    def start_ws(self) -> None:
        self._running = True
        self._ws_thread = threading.Thread(target=self._ws_loop, daemon=True)
        self._ws_thread.start()

    def stop_ws(self) -> None:
        self._running = False
        if self._ws:
            try:
                self._ws.close()
            except Exception:
                pass
        if self._ws_thread:
            self._ws_thread.join(timeout=3)

    def _ws_loop(self) -> None:
        while self._running:
            try:
                with ws_client.connect(self.ws_url) as ws:
                    self._ws = ws
                    while self._running:
                        try:
                            msg = ws.recv(timeout=1.0)
                            data = json.loads(msg)
                            if self.on_event:
                                self.on_event(data)
                        except TimeoutError:
                            continue
            except Exception as e:
                if self._running:
                    print(f"[WS] Reconnecting in 3s... ({e})")
                    time.sleep(3)
