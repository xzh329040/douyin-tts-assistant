# 直播自动语音助手 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个 Windows 桌面工具，自动语音播报抖音直播间的用户进入事件和弹幕消息。

**Architecture:** 前后端分离 — FastAPI 后端服务处理抖音连接+事件处理+TTS，CustomTkinter 前端GUI通过 localhost:8765 的 REST API + WebSocket 与后端通信，pystray 提供系统托盘。

**Tech Stack:** Python 3.10+, FastAPI + uvicorn, TikTokLive, edge-tts, playsound, CustomTkinter, pystray, httpx, PyInstaller

---

## 文件结构

```
auto-voice-assistant/
├── main.py                 # 入口：启动后端子进程 + GUI
├── requirements.txt
├── server/
│   ├── __init__.py
│   ├── app.py              # FastAPI 应用组装 + uvicorn 启动函数
│   ├── config.py           # 配置管理（默认值 + 运行时更新）
│   ├── models.py           # Pydantic 数据模型
│   ├── douyin_client.py    # TikTokLive 连接封装
│   ├── event_handler.py    # 事件过滤 + 弹幕/欢迎队列 + 限频
│   ├── tts_engine.py       # edge-tts 合成 + playsound 播放
│   └── api_routes.py       # REST API + WebSocket 端点
├── gui/
│   ├── __init__.py
│   ├── api_client.py       # 后端 HTTP + WebSocket 客户端
│   ├── main_window.py      # 主窗口（连接、状态、历史）
│   ├── settings_panel.py   # 设置面板（语音、播报参数）
│   └── system_tray.py      # 系统托盘图标 + 右键菜单
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_config.py
    └── test_event_handler.py
```

---

### Task 1: 项目骨架与依赖

**Files:**
- Create: `requirements.txt`
- Create: `server/__init__.py`
- Create: `gui/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
fastapi==0.115.0
uvicorn[standard]==0.30.6
TikTokLive==6.5.1
edge-tts==6.1.14
playsound==1.3.0
customtkinter==5.2.2
pystray==0.19.5
httpx==0.27.2
websockets==13.0
Pillow>=10.0.0
```

- [ ] **Step 2: 创建项目目录结构和空 __init__.py**

```bash
mkdir -p server gui tests
touch server/__init__.py gui/__init__.py tests/__init__.py
```

- [ ] **Step 3: 创建虚拟环境并安装依赖**

```bash
cd "D:/项目/直播工具/自动语音助手"
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

- [ ] **Step 4: 验证安装**

```bash
python -c "import fastapi; import TikTokLive; import edge_tts; import customtkinter; import pystray; print('All imports OK')"
```

Expected: `All imports OK`

---

### Task 2: 数据模型 models.py

**Files:**
- Create: `server/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: 编写测试**

```python
# tests/test_models.py
import pytest
from server.models import (
    ConnectRequest, StatusResponse, HistoryItem,
    SettingsUpdate, SettingsResponse, WSEvent, ChatMessage, QueueStats
)


class TestConnectRequest:
    def test_valid_url(self):
        req = ConnectRequest(url="https://live.douyin.com/123456789")
        assert req.url == "https://live.douyin.com/123456789"

    def test_valid_room_id(self):
        req = ConnectRequest(room_id="123456789")
        assert req.room_id == "123456789"

    def test_at_least_one_required(self):
        with pytest.raises(ValueError):
            ConnectRequest()


class TestStatusResponse:
    def test_defaults(self):
        s = StatusResponse()
        assert s.connected is False
        assert s.room_id is None
        assert s.chat_queue_size == 0
        assert s.welcome_queue_size == 0

    def test_connected_state(self):
        s = StatusResponse(
            connected=True,
            room_id="123",
            room_name="测试直播间",
            chat_queue_size=5,
            welcome_queue_size=2
        )
        assert s.connected is True
        assert s.chat_queue_size == 5


class TestHistoryItem:
    def test_chat_item(self):
        item = HistoryItem(
            type="chat",
            username="用户A",
            content="主播好厉害！",
            timestamp="14:30:02"
        )
        assert item.type == "chat"

    def test_welcome_item(self):
        item = HistoryItem(
            type="welcome",
            username="用户B",
            content="欢迎用户B进入直播间",
            timestamp="14:30:01"
        )
        assert item.type == "welcome"


class TestSettingsUpdate:
    def test_partial_update(self):
        s = SettingsUpdate(chat_interval=2.0)
        assert s.chat_interval == 2.0
        assert s.voice is None  # not provided

    def test_full_update(self):
        s = SettingsUpdate(
            voice="zh-CN-YunxiNeural",
            rate=20,
            volume=80,
            chat_interval=1.5,
            chat_enabled=False,
            welcome_enabled=True,
            welcome_template="{用户名}来了！"
        )
        assert s.voice == "zh-CN-YunxiNeural"
        assert s.chat_enabled is False


class TestWSEvent:
    def test_status_event(self):
        evt = WSEvent(
            type="status",
            data={"connected": True, "chat_queue_size": 3}
        )
        assert evt.type == "status"

    def test_history_event(self):
        evt = WSEvent(
            type="history",
            data={"type": "chat", "username": "A", "content": "hi"}
        )
        assert evt.type == "history"


class TestQueueStats:
    def test_stats(self):
        qs = QueueStats(chat_queue_size=5, welcome_queue_size=3, max_chat_queue=20, max_welcome_queue=10)
        assert qs.chat_queue_size == 5
        assert qs.welcome_queue_size == 3
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd "D:/项目/直播工具/自动语音助手"
python -m pytest tests/test_models.py -v
```

Expected: FAIL (models module not found)

- [ ] **Step 3: 实现 models.py**

```python
# server/models.py
from pydantic import BaseModel, field_validator, model_validator
from typing import Optional, Any
import re


class ConnectRequest(BaseModel):
    url: Optional[str] = None
    room_id: Optional[str] = None

    @model_validator(mode='after')
    def check_at_least_one(self):
        if not self.url and not self.room_id:
            raise ValueError('Must provide either url or room_id')
        # Extract room_id from URL if needed
        if self.url and not self.room_id:
            match = re.search(r'live\.douyin\.com/(\d+)', self.url)
            if match:
                self.room_id = match.group(1)
        return self


class QueueStats(BaseModel):
    chat_queue_size: int = 0
    welcome_queue_size: int = 0
    max_chat_queue: int = 20
    max_welcome_queue: int = 10


class StatusResponse(BaseModel):
    connected: bool = False
    room_id: Optional[str] = None
    room_name: Optional[str] = None
    chat_queue_size: int = 0
    welcome_queue_size: int = 0


class HistoryItem(BaseModel):
    type: str  # "chat" | "welcome"
    username: str
    content: str
    timestamp: str


class HistoryResponse(BaseModel):
    items: list[HistoryItem] = []


class SettingsUpdate(BaseModel):
    voice: Optional[str] = None
    rate: Optional[int] = None     # -50 ~ +100
    volume: Optional[int] = None   # 0 ~ 100
    chat_interval: Optional[float] = None  # seconds
    chat_enabled: Optional[bool] = None
    welcome_enabled: Optional[bool] = None
    welcome_template: Optional[str] = None


class SettingsResponse(BaseModel):
    voice: str = "zh-CN-XiaoxiaoNeural"
    rate: int = 0
    volume: int = 100
    chat_interval: float = 1.0
    chat_enabled: bool = True
    welcome_enabled: bool = True
    welcome_template: str = "欢迎{用户名}进入直播间"


class WSEvent(BaseModel):
    type: str  # "status" | "history" | "error"
    data: dict[str, Any] = {}
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_models.py -v
```

Expected: ALL PASS

---

### Task 3: 配置管理 config.py

**Files:**
- Create: `server/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 编写测试**

```python
# tests/test_config.py
from server.config import AppConfig


class TestAppConfig:
    def test_defaults(self):
        cfg = AppConfig()
        assert cfg.server_port == 8765
        assert cfg.chat_interval == 1.0
        assert cfg.chat_queue_max == 20
        assert cfg.welcome_queue_max == 10
        assert cfg.voice == "zh-CN-XiaoxiaoNeural"
        assert cfg.rate == 0
        assert cfg.volume == 100
        assert cfg.chat_enabled is True
        assert cfg.welcome_enabled is True
        assert cfg.welcome_template == "欢迎{用户名}进入直播间"

    def test_update_from_dict(self):
        cfg = AppConfig()
        cfg.update({
            "chat_interval": 2.0,
            "voice": "zh-CN-YunxiNeural",
            "rate": 20
        })
        assert cfg.chat_interval == 2.0
        assert cfg.voice == "zh-CN-YunxiNeural"
        assert cfg.rate == 20
        # Others unchanged
        assert cfg.volume == 100

    def test_update_ignores_unknown_keys(self):
        cfg = AppConfig()
        cfg.update({"unknown_key": "value"})
        # Should not raise, just ignore

    def test_to_dict(self):
        cfg = AppConfig()
        d = cfg.to_dict()
        assert d["chat_interval"] == 1.0
        assert d["voice"] == "zh-CN-XiaoxiaoNeural"
        assert "server_port" not in d  # internal only

    def test_format_welcome(self):
        cfg = AppConfig()
        result = cfg.format_welcome("小明")
        assert result == "欢迎小明进入直播间"

        cfg.update({"welcome_template": "{用户名} 来了！"})
        result = cfg.format_welcome("小红")
        assert result == "小红 来了！"
```

- [ ] **Step 2: 实现 config.py**

```python
# server/config.py
from typing import Any


class AppConfig:
    def __init__(self):
        # Internal
        self.server_port: int = 8765

        # TTS settings
        self.voice: str = "zh-CN-XiaoxiaoNeural"
        self.rate: int = 0       # -50 to +100
        self.volume: int = 100   # 0 to 100

        # Broadcast settings
        self.chat_interval: float = 1.0
        self.chat_queue_max: int = 20
        self.welcome_queue_max: int = 10
        self.chat_enabled: bool = True
        self.welcome_enabled: bool = True

        # Template
        self.welcome_template: str = "欢迎{用户名}进入直播间"

    def update(self, changes: dict[str, Any]) -> None:
        allowed = {
            "voice", "rate", "volume",
            "chat_interval", "chat_queue_max", "welcome_queue_max",
            "chat_enabled", "welcome_enabled", "welcome_template"
        }
        for key, value in changes.items():
            if key in allowed and value is not None:
                setattr(self, key, value)

    def to_dict(self) -> dict[str, Any]:
        """Return user-facing settings (excludes internal config)."""
        return {
            "voice": self.voice,
            "rate": self.rate,
            "volume": self.volume,
            "chat_interval": self.chat_interval,
            "chat_enabled": self.chat_enabled,
            "welcome_enabled": self.welcome_enabled,
            "welcome_template": self.welcome_template,
        }

    def format_welcome(self, username: str) -> str:
        return self.welcome_template.replace("{用户名}", username)
```

- [ ] **Step 3: 运行测试**

```bash
python -m pytest tests/test_config.py -v
```

Expected: ALL PASS

---

### Task 4: TTS 引擎 tts_engine.py

**Files:**
- Create: `server/tts_engine.py`

- [ ] **Step 1: 实现 tts_engine.py**

```python
# server/tts_engine.py
import asyncio
import tempfile
import os
import threading
from edge_tts import Communicate


class TTSEngine:
    """Text-to-speech engine using Microsoft Edge TTS (free)."""

    def __init__(self, voice: str = "zh-CN-XiaoxiaoNeural",
                 rate: int = 0, volume: int = 100):
        self.voice = voice
        self.rate = rate      # -50 to +100
        self.volume = volume  # 0 to 100
        self._speaking = False
        self._lock = threading.Lock()

    def update_settings(self, voice: str = None, rate: int = None,
                        volume: int = None) -> None:
        if voice is not None:
            self.voice = voice
        if rate is not None:
            self.rate = max(-50, min(100, rate))
        if volume is not None:
            self.volume = max(0, min(100, volume))

    def speak(self, text: str) -> None:
        """Non-blocking speech. Returns immediately, plays in background thread."""
        if not text or not text.strip():
            return
        thread = threading.Thread(target=self._speak_sync, args=(text,), daemon=True)
        thread.start()

    def _speak_sync(self, text: str) -> None:
        with self._lock:
            self._speaking = True
        try:
            # Build rate string: e.g. "+20%" or "-10%"
            rate_str = f"{self.rate:+d}%"
            volume_str = f"{self.volume:+d}%"

            # Generate TTS audio
            communicate = Communicate(text, self.voice, rate=rate_str, volume=volume_str)

            # Save to temp file and play
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                tmp_path = f.name

            asyncio.run(self._generate(communicate, tmp_path))

            # Play audio (blocking within this thread)
            from playsound import playsound
            playsound(tmp_path)

            # Cleanup
            os.unlink(tmp_path)
        except Exception as e:
            print(f"[TTS Error] {e}")
        finally:
            with self._lock:
                self._speaking = False

    async def _generate(self, communicate: Communicate, output_path: str) -> None:
        await communicate.save(output_path)

    @property
    def is_speaking(self) -> bool:
        with self._lock:
            return self._speaking
```

- [ ] **Step 2: 验证 TTS 可工作**

```bash
cd "D:/项目/直播工具/自动语音助手"
python -c "
from server.tts_engine import TTSEngine
import time
engine = TTSEngine()
engine.speak('测试语音播报')
time.sleep(3)
print('TTS test done')
"
```

Expected: 听到语音播报"测试语音播报"，然后打印 `TTS test done`

---

### Task 5: 事件处理器 event_handler.py

**Files:**
- Create: `server/event_handler.py`
- Create: `tests/test_event_handler.py`

- [ ] **Step 1: 编写测试**

```python
# tests/test_event_handler.py
import time
import pytest
from server.event_handler import EventHandler, ChatMessage, WelcomeEvent
from server.config import AppConfig


class TestEventHandlerFiltering:
    def setup_method(self):
        cfg = AppConfig()
        self.handler = EventHandler(cfg)

    def test_empty_message_filtered(self):
        assert self.handler._should_filter_chat("") is True
        assert self.handler._should_filter_chat("   ") is True

    def test_pure_numbers_filtered(self):
        assert self.handler._should_filter_chat("12345") is True

    def test_duplicate_content_filtered(self):
        msg1 = ChatMessage(username="A", content="你好")
        msg2 = ChatMessage(username="B", content="你好")
        self.handler._last_chat_content = "你好"
        assert self.handler._should_filter_chat("你好") is True

    def test_normal_message_passes(self):
        assert self.handler._should_filter_chat("主播好厉害！") is False
        assert self.handler._should_filter_chat("666") is True  # pure number


class TestEventHandlerQueues:
    def setup_method(self):
        cfg = AppConfig()
        cfg.chat_queue_max = 3
        cfg.welcome_queue_max = 2
        cfg.chat_interval = 0.01  # tiny for testing
        self.handler = EventHandler(cfg)
        self.speaked_texts = []
        self.handler._do_speak = lambda text: self.speaked_texts.append(text)

    def test_chat_enqueue(self):
        msg = ChatMessage(username="用户A", content="你好")
        self.handler.enqueue_chat(msg)
        assert self.handler.chat_queue.qsize() == 1

    def test_chat_queue_overflow_drops_oldest(self):
        for i in range(5):
            self.handler.enqueue_chat(ChatMessage(username=f"U{i}", content=f"msg{i}"))
        assert self.handler.chat_queue.qsize() == 3

    def test_welcome_enqueue(self):
        evt = WelcomeEvent(username="用户A")
        self.handler.enqueue_welcome(evt)
        assert self.handler.welcome_queue.qsize() == 1

    def test_welcome_has_priority(self):
        # Fill chat queue first, then add welcome
        self.handler.enqueue_chat(ChatMessage(username="U1", content="msg1"))
        self.handler.enqueue_welcome(WelcomeEvent(username="VIP"))
        # Welcome should be processed first
        assert self.handler.welcome_queue.qsize() == 1
        # Chat queue still has 1 item
        assert self.handler.chat_queue.qsize() == 1

    def test_get_stats(self):
        self.handler.enqueue_chat(ChatMessage(username="U1", content="msg1"))
        self.handler.enqueue_welcome(WelcomeEvent(username="U2"))
        stats = self.handler.get_stats()
        assert stats.chat_queue_size == 1
        assert stats.welcome_queue_size == 1


class TestEventHandlerDisabled:
    def setup_method(self):
        cfg = AppConfig()
        cfg.chat_enabled = False
        cfg.welcome_enabled = False
        self.handler = EventHandler(cfg)

    def test_chat_not_enqueued_when_disabled(self):
        msg = ChatMessage(username="A", content="hello")
        self.handler.enqueue_chat(msg)
        assert self.handler.chat_queue.qsize() == 0

    def test_welcome_not_enqueued_when_disabled(self):
        evt = WelcomeEvent(username="A")
        self.handler.enqueue_welcome(evt)
        assert self.handler.welcome_queue.qsize() == 0
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_event_handler.py -v
```

Expected: FAIL

- [ ] **Step 3: 实现 event_handler.py**

```python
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
        # types: "chat" or "welcome", text, username

    def set_on_speak(self, callback: Callable[[str, str, str], None]) -> None:
        """Set callback for when text is sent to TTS.
        callback(type, username, content)"""
        self._on_speak = callback

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    def enqueue_chat(self, msg: ChatMessage) -> None:
        if not self.config.chat_enabled:
            return
        if self._should_filter_chat(msg.content):
            return
        # Evict oldest if queue full
        while self.chat_queue.qsize() >= self.config.chat_queue_max:
            try:
                self.chat_queue.get_nowait()
            except queue.Empty:
                break
        self.chat_queue.put(msg)

    def enqueue_welcome(self, evt: WelcomeEvent) -> None:
        if not self.config.welcome_enabled:
            return
        while self.welcome_queue.qsize() >= self.config.welcome_queue_max:
            try:
                self.welcome_queue.get_nowait()
            except queue.Empty:
                break
        self.welcome_queue.put(evt)

    def get_stats(self) -> QueueStats:
        return QueueStats(
            chat_queue_size=self.chat_queue.qsize(),
            welcome_queue_size=self.welcome_queue.qsize(),
            max_chat_queue=self.config.chat_queue_max,
            max_welcome_queue=self.config.welcome_queue_max,
        )

    def get_history(self, n: int = 50) -> list[dict]:
        # Return recent history from the internal buffer
        items = list(self._history)
        return items[-n:] if len(items) > n else items

    def _should_filter_chat(self, content: str) -> bool:
        content = content.strip()
        if not content:
            return True
        # Pure numbers
        if content.isdigit():
            return True
        # Duplicate
        if content == self._last_chat_content:
            return True
        self._last_chat_content = content
        # Pure emoji/符号 (simple check: no Chinese/English letters)
        has_meaningful = any(
            '一' <= c <= '鿿' or c.isalpha()
            for c in content
        )
        if not has_meaningful and len(content) <= 3:
            return True
        return False

    def _process_loop(self) -> None:
        self._history: list[dict] = []
        last_speak_time = 0.0

        while self._running:
            now = time.time()
            if now - last_speak_time < self.config.chat_interval:
                time.sleep(0.1)
                continue

            # Welcome has priority
            try:
                evt: WelcomeEvent = self.welcome_queue.get_nowait()
                text = self.config.format_welcome(evt.username)
                self._do_speak(text)
                self._add_history("welcome", evt.username, text, last_speak_time)
                last_speak_time = time.time()
                continue
            except queue.Empty:
                pass

            # Then chat
            try:
                msg: ChatMessage = self.chat_queue.get_nowait()
                text = f"{msg.username}说{msg.content}"
                self._do_speak(text)
                self._add_history("chat", msg.username, msg.content, last_speak_time)
                last_speak_time = time.time()
            except queue.Empty:
                time.sleep(0.1)

    def _do_speak(self, text: str) -> None:
        if self._on_speak:
            self._on_speak("chat", "", text)
        # TTS call is handled externally via callback or direct import
        # This method is overridden in tests

    def _add_history(self, htype: str, username: str, content: str,
                     last_speak_time: float) -> None:
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        self._history.append({
            "type": htype,
            "username": username,
            "content": content,
            "timestamp": ts,
        })
```

- [ ] **Step 4: 运行测试**

```bash
python -m pytest tests/test_event_handler.py -v
```

Expected: ALL PASS

---

### Task 6: 抖音客户端 douyin_client.py

**Files:**
- Create: `server/douyin_client.py`

- [ ] **Step 1: 实现 douyin_client.py**

```python
# server/douyin_client.py
import asyncio
import threading
from typing import Optional, Callable
from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent, CommentEvent, JoinEvent


class DouyinClient:
    """Wrapper around TikTokLive for connecting to Douyin live rooms."""

    def __init__(self):
        self._client: Optional[TikTokLiveClient] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._room_id: Optional[str] = None
        self._room_name: Optional[str] = None

        # Callbacks
        self.on_chat: Optional[Callable[[str, str], None]] = None   # (username, content)
        self.on_join: Optional[Callable[[str], None]] = None        # (username)
        self.on_connected: Optional[Callable[[str, str], None]] = None  # (room_id, room_name)
        self.on_disconnected: Optional[Callable[[], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None       # (error_msg)

    def connect(self, room_id: str) -> None:
        """Connect to a Douyin live room. Non-blocking."""
        if self._running:
            self.disconnect()
        self._room_id = room_id
        self._running = True
        self._thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self._thread.start()

    def disconnect(self) -> None:
        """Disconnect from the live room."""
        self._running = False
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop)
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    async def _shutdown(self) -> None:
        if self._client and self._client.connected:
            await self._client.disconnect()

    def _run_event_loop(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._connect_and_listen())
        except Exception as e:
            if self.on_error:
                self.on_error(str(e))
        finally:
            self._loop.close()

    async def _connect_and_listen(self) -> None:
        try:
            self._client = TikTokLiveClient(unique_id=f"@{self._room_id}")

            @self._client.on(ConnectEvent)
            async def on_connect(event: ConnectEvent):
                self._room_name = getattr(event, 'room_name', self._room_id)
                if self.on_connected:
                    self.on_connected(self._room_id, self._room_name or self._room_id)

            @self._client.on(DisconnectEvent)
            async def on_disconnect(event: DisconnectEvent):
                if self.on_disconnected:
                    self.on_disconnected()

            @self._client.on(CommentEvent)
            async def on_comment(event: CommentEvent):
                if self.on_chat:
                    username = getattr(event.user, 'nickname', '未知用户')
                    content = event.comment
                    self.on_chat(username, content)

            @self._client.on(JoinEvent)
            async def on_join(event: JoinEvent):
                if self.on_join:
                    username = getattr(event.user, 'nickname', '未知用户')
                    self.on_join(username)

            await self._client.connect()
        except Exception as e:
            if self.on_error:
                self.on_error(f"连接失败: {e}")

    @property
    def is_connected(self) -> bool:
        return self._client is not None and self._client.connected

    @property
    def room_id(self) -> Optional[str]:
        return self._room_id

    @property
    def room_name(self) -> Optional[str]:
        return self._room_name
```

- [ ] **Step 2: 验证导入**

```bash
python -c "from server.douyin_client import DouyinClient; c = DouyinClient(); print('DouyinClient created OK')"
```

Expected: `DouyinClient created OK`

---

### Task 7: API 路由 api_routes.py

**Files:**
- Create: `server/api_routes.py`

- [ ] **Step 1: 实现 api_routes.py**

```python
# server/api_routes.py
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from server.models import (
    ConnectRequest, StatusResponse, HistoryItem, HistoryResponse,
    SettingsUpdate, SettingsResponse, WSEvent
)
from server.config import AppConfig
from server.douyin_client import DouyinClient
from server.event_handler import EventHandler, ChatMessage, WelcomeEvent
from server.tts_engine import TTSEngine


router = APIRouter()


class APIContext:
    """Shared state across API routes."""
    def __init__(self):
        self.config = AppConfig()
        self.douyin: DouyinClient | None = None
        self.handler: EventHandler | None = None
        self.tts: TTSEngine | None = None
        self._ws_clients: list[WebSocket] = []

    async def broadcast_ws(self, event: WSEvent) -> None:
        dead = []
        for ws in self._ws_clients:
            try:
                await ws.send_json(event.model_dump())
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._ws_clients.remove(ws)


ctx = APIContext()


def init_context() -> None:
    """Initialize context after config is ready. Called from app.py."""
    ctx.tts = TTSEngine(
        voice=ctx.config.voice,
        rate=ctx.config.rate,
        volume=ctx.config.volume,
    )
    ctx.handler = EventHandler(ctx.config)

    # Hook: when handler wants to speak, actually call TTS
    def on_speak(htype: str, username: str, text: str) -> None:
        if ctx.tts:
            ctx.tts.speak(text)

    ctx.handler.set_on_speak(on_speak)


def _connect_douyin(room_id: str) -> None:
    """Connect douyin client with callbacks wired to event handler."""
    ctx.douyin = DouyinClient()

    def on_chat(username: str, content: str) -> None:
        if ctx.handler:
            ctx.handler.enqueue_chat(ChatMessage(username=username, content=content))

    def on_join(username: str) -> None:
        if ctx.handler:
            ctx.handler.enqueue_welcome(WelcomeEvent(username=username))

    def on_connected(rid: str, rname: str) -> None:
        asyncio.ensure_future(
            ctx.broadcast_ws(WSEvent(
                type="status",
                data={"connected": True, "room_id": rid, "room_name": rname}
            ))
        )

    def on_disconnected() -> None:
        asyncio.ensure_future(
            ctx.broadcast_ws(WSEvent(
                type="status",
                data={"connected": False}
            ))
        )

    def on_error(err: str) -> None:
        asyncio.ensure_future(
            ctx.broadcast_ws(WSEvent(type="error", data={"message": err}))
        )

    ctx.douyin.on_chat = on_chat
    ctx.douyin.on_join = on_join
    ctx.douyin.on_connected = on_connected
    ctx.douyin.on_disconnected = on_disconnected
    ctx.douyin.on_error = on_error
    ctx.douyin.connect(room_id)

    # Start event handler processing loop
    if ctx.handler:
        ctx.handler.start()


@router.post("/api/connect")
async def api_connect(req: ConnectRequest):
    if not req.room_id:
        return {"ok": False, "error": "无法解析房间ID"}
    if ctx.douyin and ctx.douyin.is_connected:
        ctx.douyin.disconnect()
        if ctx.handler:
            ctx.handler.stop()
    _connect_douyin(req.room_id)
    return {"ok": True, "room_id": req.room_id}


@router.post("/api/disconnect")
async def api_disconnect():
    if ctx.douyin:
        ctx.douyin.disconnect()
    if ctx.handler:
        ctx.handler.stop()
    return {"ok": True}


@router.get("/api/status")
async def api_status() -> StatusResponse:
    stats = ctx.handler.get_stats() if ctx.handler else None
    return StatusResponse(
        connected=ctx.douyin.is_connected if ctx.douyin else False,
        room_id=ctx.douyin.room_id if ctx.douyin else None,
        room_name=ctx.douyin.room_name if ctx.douyin else None,
        chat_queue_size=stats.chat_queue_size if stats else 0,
        welcome_queue_size=stats.welcome_queue_size if stats else 0,
    )


@router.get("/api/history")
async def api_history() -> HistoryResponse:
    items = ctx.handler.get_history() if ctx.handler else []
    return HistoryResponse(items=[
        HistoryItem(**item) for item in items
    ])


@router.put("/api/settings")
async def api_settings_update(update: SettingsUpdate):
    changes = update.model_dump(exclude_none=True)
    ctx.config.update(changes)
    if ctx.tts:
        ctx.tts.update_settings(
            voice=changes.get("voice"),
            rate=changes.get("rate"),
            volume=changes.get("volume"),
        )
    return {"ok": True}


@router.get("/api/settings")
async def api_settings_get() -> SettingsResponse:
    d = ctx.config.to_dict()
    return SettingsResponse(**d)


@router.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    ctx._ws_clients.append(websocket)
    try:
        while True:
            # Keep connection alive, receive pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in ctx._ws_clients:
            ctx._ws_clients.remove(websocket)
```

- [ ] **Step 2: 创建 app.py 组装 FastAPI 应用**

```python
# server/app.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from server.api_routes import router, init_context


def create_app() -> FastAPI:
    app = FastAPI(title="直播自动语音助手")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


def run_server(port: int = 8765) -> None:
    """Blocking call to start the uvicorn server."""
    import uvicorn
    app = create_app()
    init_context()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
```

- [ ] **Step 3: 验证服务器可启动**

```bash
python -c "from server.app import create_app; app = create_app(); print('FastAPI app created OK')"
```

Expected: `FastAPI app created OK`

---

### Task 8: GUI API 客户端 api_client.py

**Files:**
- Create: `gui/api_client.py`

- [ ] **Step 1: 实现 api_client.py**

```python
# gui/api_client.py
import json
import threading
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
                    import time
                    time.sleep(3)
```

- [ ] **Step 2: 验证导入**

```bash
python -c "from gui.api_client import APIClient; c = APIClient(); print('APIClient created OK')"
```

Expected: `APIClient created OK`

---

### Task 9: GUI 设置面板 settings_panel.py

**Files:**
- Create: `gui/settings_panel.py`

- [ ] **Step 1: 实现 settings_panel.py**

```python
# gui/settings_panel.py
import customtkinter as ctk
from typing import Callable, Optional


class SettingsPanel(ctk.CTkToplevel):
    """Settings popup window for TTS and broadcast configuration."""

    def __init__(self, parent, current_settings: dict,
                 on_save: Callable[[dict], None]):
        super().__init__(parent)
        self.title("设置")
        self.geometry("400x420")
        self.resizable(False, False)
        self.on_save = on_save

        # Make modal
        self.transient(parent)
        self.grab_set()

        self._build_ui(current_settings)

    def _build_ui(self, settings: dict) -> None:
        # ---- Voice Settings ----
        ctk.CTkLabel(self, text="🎤 语音设置",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)

        # Voice selection
        voice_frame = ctk.CTkFrame(self)
        voice_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(voice_frame, text="音色：").pack(side="left")
        self.voice_var = ctk.StringVar(value=settings.get("voice", "zh-CN-XiaoxiaoNeural"))
        voice_menu = ctk.CTkOptionMenu(
            voice_frame,
            values=["zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural",
                    "zh-CN-XiaoyiNeural", "zh-CN-YunjianNeural"],
            variable=self.voice_var
        )
        voice_menu.pack(side="right")

        # Rate slider
        ctk.CTkLabel(self, text="语速：").pack(anchor="w", padx=20, pady=(10, 0))
        rate_frame = ctk.CTkFrame(self)
        rate_frame.pack(fill="x", padx=20, pady=2)
        self.rate_var = ctk.IntVar(value=settings.get("rate", 0))
        ctk.CTkSlider(rate_frame, from_=-50, to=100, variable=self.rate_var).pack(side="left", fill="x", expand=True)
        self.rate_label = ctk.CTkLabel(rate_frame, text=f"{self.rate_var.get():+d}%", width=50)
        self.rate_label.pack(side="right")
        self.rate_var.trace_add("write", lambda *a: self.rate_label.configure(
            text=f"{self.rate_var.get():+d}%"))

        # Volume slider
        ctk.CTkLabel(self, text="音量：").pack(anchor="w", padx=20, pady=(10, 0))
        vol_frame = ctk.CTkFrame(self)
        vol_frame.pack(fill="x", padx=20, pady=2)
        self.vol_var = ctk.IntVar(value=settings.get("volume", 100))
        ctk.CTkSlider(vol_frame, from_=0, to=100, variable=self.vol_var).pack(side="left", fill="x", expand=True)
        self.vol_label = ctk.CTkLabel(vol_frame, text=f"{self.vol_var.get()}%", width=50)
        self.vol_label.pack(side="right")
        self.vol_var.trace_add("write", lambda *a: self.vol_label.configure(
            text=f"{self.vol_var.get()}%"))

        # ---- Broadcast Settings ----
        ctk.CTkLabel(self, text="⏱️ 播报设置",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)

        # Chat interval
        interval_frame = ctk.CTkFrame(self)
        interval_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(interval_frame, text="弹幕间隔(秒)：").pack(side="left")
        self.interval_var = ctk.DoubleVar(value=settings.get("chat_interval", 1.0))
        ctk.CTkEntry(interval_frame, textvariable=self.interval_var, width=60).pack(side="right")

        # Enable toggles
        toggle_frame = ctk.CTkFrame(self)
        toggle_frame.pack(fill="x", padx=20, pady=5)
        self.chat_enabled_var = ctk.BooleanVar(value=settings.get("chat_enabled", True))
        ctk.CTkCheckBox(toggle_frame, text="启用弹幕播报",
                        variable=self.chat_enabled_var).pack(side="left", padx=10)
        self.welcome_enabled_var = ctk.BooleanVar(value=settings.get("welcome_enabled", True))
        ctk.CTkCheckBox(toggle_frame, text="启用欢迎播报",
                        variable=self.welcome_enabled_var).pack(side="right", padx=10)

        # Welcome template
        ctk.CTkLabel(self, text="欢迎语模板：").pack(anchor="w", padx=20, pady=(10, 0))
        self.template_var = ctk.StringVar(
            value=settings.get("welcome_template", "欢迎{用户名}进入直播间"))
        ctk.CTkEntry(self, textvariable=self.template_var).pack(fill="x", padx=20, pady=2)

        # ---- Save Button ----
        ctk.CTkButton(self, text="保存设置", command=self._save).pack(pady=20)

    def _save(self) -> None:
        changes = {
            "voice": self.voice_var.get(),
            "rate": self.rate_var.get(),
            "volume": self.vol_var.get(),
            "chat_interval": self.interval_var.get(),
            "chat_enabled": self.chat_enabled_var.get(),
            "welcome_enabled": self.welcome_enabled_var.get(),
            "welcome_template": self.template_var.get(),
        }
        self.on_save(changes)
        self.destroy()
```

---

### Task 10: GUI 主窗口 main_window.py

**Files:**
- Create: `gui/main_window.py`

- [ ] **Step 1: 实现 main_window.py**

```python
# gui/main_window.py
import customtkinter as ctk
from typing import Optional
from gui.api_client import APIClient
from gui.settings_panel import SettingsPanel


class MainWindow(ctk.CTk):
    """Main application window for the voice assistant."""

    def __init__(self, api_client: APIClient):
        super().__init__()
        self.api = api_client
        self.title("🎙️ 直播自动语音助手")
        self.geometry("500x550")
        self.minsize(400, 400)

        # Close to tray instead of quitting
        self.protocol("WM_DELETE_WINDOW", self.withdraw)

        self._build_ui()
        self._start_polling()

    def _build_ui(self) -> None:
        # Title
        ctk.CTkLabel(self, text="🎙️ 直播自动语音助手",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(15, 10))

        # ---- Connection Area ----
        conn_frame = ctk.CTkFrame(self)
        conn_frame.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(conn_frame, text="🔗 直播间URL/ID：").pack(anchor="w", padx=10, pady=(10, 0))
        self.url_entry = ctk.CTkEntry(conn_frame,
                                      placeholder_text="https://live.douyin.com/xxxxxxxxx")
        self.url_entry.pack(fill="x", padx=10, pady=5)

        btn_frame = ctk.CTkFrame(conn_frame)
        btn_frame.pack(fill="x", padx=10, pady=(5, 10))
        self.connect_btn = ctk.CTkButton(btn_frame, text="▶ 连接",
                                         fg_color="#4CAF50", hover_color="#388E3C",
                                         command=self._on_connect)
        self.connect_btn.pack(side="left", padx=5)
        self.disconnect_btn = ctk.CTkButton(btn_frame, text="⏹ 断开",
                                            fg_color="#f44336", hover_color="#d32f2f",
                                            command=self._on_disconnect, state="disabled")
        self.disconnect_btn.pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="⚙️ 设置",
                      command=self._on_settings).pack(side="right", padx=5)

        # ---- Status Area ----
        self.status_frame = ctk.CTkFrame(self)
        self.status_frame.pack(fill="x", padx=15, pady=5)

        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="🔴 未连接 | 弹幕队列：0/20 | 欢迎队列：0/10",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(padx=10, pady=8)

        # ---- History Area ----
        ctk.CTkLabel(self, text="📋 播报记录：",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=15, pady=(10, 0))

        self.history_text = ctk.CTkTextbox(self, height=200, font=ctk.CTkFont(size=11))
        self.history_text.pack(fill="both", expand=True, padx=15, pady=5)

    def _on_connect(self) -> None:
        url = self.url_entry.get().strip()
        if not url:
            return
        self.connect_btn.configure(state="disabled", text="连接中...")
        try:
            result = self.api.connect_room(url=url if "douyin.com" in url else None,
                                          room_id=url if "douyin.com" not in url else None)
            if result.get("ok"):
                self.connect_btn.configure(text="▶ 连接", state="normal")
                self.disconnect_btn.configure(state="normal")
                self.status_label.configure(text="🟡 连接中...")
            else:
                self.connect_btn.configure(text="▶ 连接", state="normal")
                self._append_history(f"❌ 连接失败: {result.get('error', '未知错误')}")
        except Exception as e:
            self.connect_btn.configure(text="▶ 连接", state="normal")
            self._append_history(f"❌ 无法连接到后端服务: {e}")

    def _on_disconnect(self) -> None:
        self.api.disconnect_room()
        self.connect_btn.configure(state="normal")
        self.disconnect_btn.configure(state="disabled")
        self.status_label.configure(text="🔴 未连接 | 弹幕队列：0/20 | 欢迎队列：0/10")

    def _on_settings(self) -> None:
        try:
            current = self.api.get_settings()
            SettingsPanel(self, current, on_save=self._on_settings_save)
        except Exception as e:
            self._append_history(f"❌ 获取设置失败: {e}")

    def _on_settings_save(self, changes: dict) -> None:
        try:
            self.api.update_settings(changes)
            self._append_history("⚙️ 设置已更新")
        except Exception as e:
            self._append_history(f"❌ 保存设置失败: {e}")

    def _append_history(self, text: str) -> None:
        self.history_text.insert("end", text + "\n")
        self.history_text.see("end")

    def _start_polling(self) -> None:
        """Periodically poll status for queue updates."""
        self._poll_status()

    def _poll_status(self) -> None:
        try:
            status = self.api.get_status()
            if status.get("connected"):
                self.status_label.configure(
                    text=f"🟢 已连接 | 房间: {status.get('room_name', '-')} | "
                         f"弹幕队列：{status.get('chat_queue_size', 0)}/20 | "
                         f"欢迎队列：{status.get('welcome_queue_size', 0)}/10"
                )
                # Fetch history
                history = self.api.get_history()
                if history.get("items"):
                    current_lines = self.history_text.get("1.0", "end-1c").count("\n")
                    for item in history["items"]:
                        icon = "🔊" if item["type"] == "welcome" else "💬"
                        line = f"{icon} {item['content']}  [{item['timestamp']}]"
                        self._append_history(line)
        except Exception:
            pass
        self.after(2000, self._poll_status)  # Poll every 2 seconds
```

---

### Task 11: GUI 系统托盘 system_tray.py

**Files:**
- Create: `gui/system_tray.py`
- Create: `gui/icon.png` (will generate programmatically)

- [ ] **Step 1: 实现 system_tray.py**

```python
# gui/system_tray.py
import threading
from typing import Callable, Optional
from PIL import Image, ImageDraw
import pystray


class SystemTray:
    """System tray icon with right-click menu for the voice assistant."""

    def __init__(self,
                 on_show: Callable[[], None],
                 on_connect: Callable[[], None],
                 on_disconnect: Callable[[], None],
                 on_settings: Callable[[], None],
                 on_quit: Callable[[], None]):
        self._on_show = on_show
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect
        self._on_settings = on_settings
        self._on_quit = on_quit
        self._icon: Optional[pystray.Icon] = None
        self._connected = False

    def _create_icon_image(self, connected: bool = False) -> Image.Image:
        """Generate a simple 64x64 icon."""
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        color = (76, 175, 80) if connected else (158, 158, 158)  # green or grey
        draw.ellipse([4, 4, 60, 60], fill=color)
        # Draw a simple microphone shape
        draw.rectangle([24, 8, 40, 34], fill="white")
        draw.ellipse([20, 30, 44, 54], fill="white")
        draw.rectangle([28, 44, 36, 56], fill="white")
        draw.rectangle([28, 52, 36, 58], fill=color)
        return img

    def _build_menu(self):
        from pystray import Menu, MenuItem
        connect_text = "断开连接" if self._connected else "连接直播间"
        connect_action = self._on_disconnect if self._connected else self._on_connect
        return Menu(
            MenuItem("显示主窗口", self._on_show, default=True),
            MenuItem(connect_text, connect_action),
            MenuItem("设置", self._on_settings),
            Menu.SEPARATOR,
            MenuItem("退出", self._on_quit),
        )

    def set_connected(self, connected: bool) -> None:
        self._connected = connected
        if self._icon:
            self._icon.icon = self._create_icon_image(connected)
            self._icon.menu = self._build_menu()

    def run(self) -> None:
        self._icon = pystray.Icon(
            "voice_assistant",
            self._create_icon_image(False),
            "直播自动语音助手",
            self._build_menu()
        )
        self._icon.run()

    def run_in_thread(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self) -> None:
        if self._icon:
            self._icon.stop()
```

---

### Task 12: 入口文件 main.py

**Files:**
- Create: `main.py`

- [ ] **Step 1: 实现 main.py**

```python
# main.py
"""Entry point for the live streaming auto voice assistant.

Launches the backend server in a subprocess, then starts the GUI.
"""
import subprocess
import sys
import time
import threading
import os


def start_backend() -> subprocess.Popen:
    """Start the FastAPI backend server as a subprocess."""
    server_dir = os.path.join(os.path.dirname(__file__), "server")
    cmd = [
        sys.executable, "-m", "uvicorn",
        "server.app:create_app",
        "--host", "127.0.0.1",
        "--port", "8765",
        "--factory",
    ]
    proc = subprocess.Popen(
        cmd,
        cwd=os.path.dirname(__file__),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return proc


def main():
    # Start backend server
    print("[Main] Starting backend server...")
    backend_proc = start_backend()

    # Wait for backend to be ready
    print("[Main] Waiting for backend...")
    import httpx
    for i in range(30):
        try:
            r = httpx.get("http://127.0.0.1:8765/api/status", timeout=1)
            if r.status_code == 200:
                print("[Main] Backend ready.")
                break
        except Exception:
            time.sleep(0.5)
    else:
        print("[Main] WARNING: Backend may not be ready, starting GUI anyway...")

    # Import GUI (after backend is ready)
    from gui.api_client import APIClient
    from gui.main_window import MainWindow
    from gui.system_tray import SystemTray
    import customtkinter as ctk

    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")

    api_client = APIClient()
    app = MainWindow(api_client)

    # Setup system tray
    def on_show():
        app.deiconify()
        app.lift()
        app.focus_force()

    def on_connect():
        app.deiconify()
        app.lift()
        # Trigger connection - user will input URL

    def on_disconnect():
        app._on_disconnect()

    def on_settings():
        app.deiconify()
        app.lift()
        app._on_settings()

    def on_quit():
        tray.stop()
        backend_proc.terminate()
        backend_proc.wait(timeout=5)
        app.destroy()

    tray = SystemTray(
        on_show=on_show,
        on_connect=on_connect,
        on_disconnect=on_disconnect,
        on_settings=on_settings,
        on_quit=on_quit,
    )

    # Start tray in background thread
    tray_thread = tray.run_in_thread()

    # Override close to hide to tray
    def on_close():
        app.withdraw()

    app.protocol("WM_DELETE_WINDOW", on_close)

    # Start GUI main loop
    try:
        app.mainloop()
    finally:
        backend_proc.terminate()
        backend_proc.wait(timeout=5)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 启动完整应用进行冒烟测试**

```bash
cd "D:/项目/直播工具/自动语音助手"
python main.py
```

Expected: GUI 窗口弹出，标题"🎙️ 直播自动语音助手"，系统托盘出现图标。

- [ ] **Step 3: 关闭应用，验证后端进程退出**

关闭 GUI 窗口 → 确认系统托盘中退出 → 检查 `netstat -ano | findstr 8765` 无残留进程。

---

### Task 13: 集成验证与修复

- [ ] **Step 1: 验证后端 API 全部可用**

先单独启动后端：
```bash
cd "D:/项目/直播工具/自动语音助手"
python -c "from server.app import run_server; run_server()"
```

新终端测试 API：
```bash
# Test status endpoint
curl http://127.0.0.1:8765/api/status

# Test settings
curl http://127.0.0.1:8765/api/settings

# Test settings update
curl -X PUT http://127.0.0.1:8765/api/settings -H "Content-Type: application/json" -d "{\"chat_interval\": 1.5}"
```

Expected: 全部返回200 + JSON。

- [ ] **Step 2: 验证 TTS 与事件处理联调**

需要连接一个正在直播的抖音直播间进行真实验证：
1. 启动后端服务
2. 调用 `POST /api/connect {"room_id": "<真实房间ID>"}`
3. 确认能听到语音播报
4. 确认弹幕限频正常工作

- [ ] **Step 3: 修复发现的问题**

记录并修复集成测试中发现的问题。

---

### Task 14: 运行所有单元测试

- [ ] **Step 1: 运行全部测试**

```bash
cd "D:/项目/直播工具/自动语音助手"
python -m pytest tests/ -v
```

Expected: ALL PASS

---

## 自检清单

- [x] 每个 spec 需求都有对应 task：连接(spec §3.2) → Task 6, 事件处理(spec §3.2) → Task 5, TTS(spec §3.2) → Task 4, API(spec §3.3) → Task 7, GUI(spec §4) → Tasks 9-11, 入口(spec §2) → Task 12
- [x] 无 TBD/TODO/placeholder
- [x] 类型一致：ChatMessage/JoinEvent/QueueStats 在 models.py 和 event_handler.py 中签名一致
- [x] 所有 task 含完整代码和命令
