# server/api_routes.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from server.models import (
    ConnectRequest, StatusResponse, HistoryItem, HistoryResponse,
    SettingsUpdate, SettingsResponse, WSEvent,
    DebugChatRequest, DebugJoinRequest, DebugTTSRequest,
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

    def on_speak(htype: str, username: str, text: str) -> None:
        if ctx.tts:
            ctx.tts.speak(text)

    ctx.handler.set_on_speak(on_speak)
    ctx.handler.start()  # Always running — idempotent, safe to call again in _connect_douyin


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
        # Status is polled by GUI every second, no need for WS push here
        print(f"[API] 直播间已连接: {rid} ({rname})")

    def on_disconnected() -> None:
        print(f"[API] 直播间已断开")

    def on_error(err: str) -> None:
        print(f"[API] 直播间错误: {err}")

    ctx.douyin.on_chat = on_chat
    ctx.douyin.on_join = on_join
    ctx.douyin.on_connected = on_connected
    ctx.douyin.on_disconnected = on_disconnected
    ctx.douyin.on_error = on_error
    ctx.douyin.connect(room_id)

    if ctx.handler:
        ctx.handler.start()


@router.post("/api/debug/chat")
async def api_debug_chat(req: DebugChatRequest):
    """Simulate a chat message for debugging without a real live room."""
    if not ctx.handler:
        return {"ok": False, "error": "消息处理器未初始化"}
    queued = ctx.handler.enqueue_chat(ChatMessage(username=req.username, content=req.content))
    if not queued:
        return {"ok": False, "error": "消息被过滤（弹幕播报未启用或内容被过滤）"}
    return {"ok": True, "username": req.username, "content": req.content}


@router.post("/api/debug/join")
async def api_debug_join(req: DebugJoinRequest):
    """Simulate a user join event for debugging."""
    if not ctx.handler:
        return {"ok": False, "error": "消息处理器未初始化"}
    queued = ctx.handler.enqueue_welcome(WelcomeEvent(username=req.username))
    if not queued:
        return {"ok": False, "error": "消息被过滤（欢迎播报未启用）"}
    return {"ok": True, "username": req.username}


@router.post("/api/debug/tts")
async def api_debug_tts(req: DebugTTSRequest):
    """Test TTS directly."""
    if not ctx.tts:
        return {"ok": False, "error": "TTS引擎未初始化"}
    last_err = ctx.tts.last_error
    ctx.tts.speak(req.text)
    return {"ok": True, "text": req.text, "tts_status": "ok" if not last_err else f"上次错误: {last_err}"}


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
    import asyncio
    # Run blocking disconnect operations in a thread to avoid
    # stalling the uvicorn event loop (douyin.disconnect joins
    # its WebSocket thread, handler.stop joins its process thread).
    def _do_disconnect():
        if ctx.douyin:
            ctx.douyin.disconnect()
        if ctx.handler:
            ctx.handler.stop()
    await asyncio.to_thread(_do_disconnect)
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
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in ctx._ws_clients:
            ctx._ws_clients.remove(websocket)
