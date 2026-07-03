# server/douyin_client.py
"""Douyin (抖音) live room client using douyin-live-chat library.

Wraps DouyinLiveWebFetcher and extends it with member-join callback support
since the base library only prints join events to console.
"""
import threading
import gzip
from typing import Optional, Callable

from douyin_live_chat import DouyinLiveWebFetcher
from douyin_live_chat.core import PushFrame, Response, MemberMessage, ChatMessage


class _ExtendedFetcher(DouyinLiveWebFetcher):
    """Extended fetcher that adds member-join callback support.

    The base DouyinLiveWebFetcher only has chat_callback and prints
    member join events to console. This subclass adds a member_callback
    and properly dispatches WebcastMemberMessage events.
    """

    def __init__(self, live_id, chat_callback=None, member_callback=None):
        super().__init__(live_id, chat_callback)
        self.member_callback = member_callback
        self._on_connect_cb = None
        self._on_disconnect_cb = None
        self._on_error_cb = None

    def _wsOnOpen(self, ws):
        super()._wsOnOpen(ws)
        print(f"[DouyinClient] WebSocket 已连接, room_id={self.room_id}")
        if self._on_connect_cb:
            # Use the resolved room_id (from server) not the user-input live_id
            self._on_connect_cb(self.room_id, f"直播间{self.room_id}")

    def _wsOnClose(self, ws, close_status_code, close_msg):
        super()._wsOnClose(ws, close_status_code, close_msg)
        print(f"[DouyinClient] WebSocket 断开: code={close_status_code} msg={close_msg}")
        if self._on_disconnect_cb:
            self._on_disconnect_cb()

    def _wsOnError(self, ws, error):
        super()._wsOnError(ws, error)
        print(f"[DouyinClient] WebSocket 错误: {error}")
        if self._on_error_cb:
            self._on_error_cb(str(error))

    def _wsOnMessage(self, ws, message):
        """Override to add WebcastMemberMessage handling."""
        try:
            package = PushFrame().parse(message)
            response = Response().parse(gzip.decompress(package.payload))
        except Exception as e:
            print(f"[DouyinClient] 消息解析失败: {e}")
            return

        if response.need_ack:
            try:
                ack = PushFrame(
                    log_id=package.log_id,
                    payload_type='ack',
                    payload=response.internal_ext.encode('utf-8')
                ).SerializeToString()
                import websocket
                ws.send(ack, websocket.ABNF.OPCODE_BINARY)
            except Exception:
                pass

        seen_messages = set()

        for msg in response.messages_list:
            if not hasattr(msg, 'msg_id'):
                continue
            if msg.msg_id in seen_messages:
                continue
            seen_messages.add(msg.msg_id)

            method = msg.method

            if method == 'WebcastChatMessage':
                self._parseChatMsg(msg.payload)
            elif method == 'WebcastMemberMessage':
                self._parseMemberMsg(msg.payload)
            elif method == 'WebcastControlMessage':
                self._parseControlMsg(msg.payload)

    def _parseChatMsg(self, payload):
        """Override to add better logging and error handling."""
        try:
            message = ChatMessage().parse(payload)
            if not hasattr(message, 'user'):
                return
            if not hasattr(message.user, 'display_id'):
                # Fallback: try to extract what we can without display_id
                nick_name = getattr(message.user, 'nick_name', None) or getattr(message.user, 'nickname', '?')
                content = getattr(message, 'content', '')
                if self.chat_callback:
                    self.chat_callback({
                        'payload': payload.decode('utf-8', errors='replace') if isinstance(payload, bytes) else str(payload),
                        'user_id': '',
                        'content': str(content) if content else '',
                        'nick_name': str(nick_name),
                        'pay_grade': {'level': 0}
                    })
                return

            if self.chat_callback:
                callback_data = {
                    'payload': payload.decode('utf-8', errors='replace') if isinstance(payload, bytes) else str(payload),
                    'user_id': str(message.user.display_id) if hasattr(message.user, 'display_id') else '',
                    'content': str(message.content) if hasattr(message, 'content') else '',
                    'nick_name': str(message.user.nick_name) if hasattr(message.user, 'nick_name') else '',
                    'pay_grade': {
                        'level': int(message.user.pay_grade.level) if hasattr(message.user, 'pay_grade') else 0
                    }
                }
                self.chat_callback(callback_data)
        except Exception as e:
            print(f"[DouyinClient] ChatMsg解析异常: {e}")

    def _parseMemberMsg(self, payload):
        """Override to call member_callback instead of just printing."""
        try:
            message = MemberMessage().parse(payload)
            user_name = message.user.nick_name
            print(f"[DouyinClient] 用户进入: {user_name}")
            if self.member_callback:
                self.member_callback(user_name)
        except Exception as e:
            print(f"[DouyinClient] MemberMsg解析失败: {e}")


class DouyinClient:
    """Wrapper for connecting to Chinese Douyin (抖音) live rooms.

    Uses douyin-live-chat library under the hood with extended
    support for both chat messages and member join events.
    """

    def __init__(self):
        self._fetcher: Optional[_ExtendedFetcher] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._room_id: Optional[str] = None

        # Callbacks
        self.on_chat: Optional[Callable[[str, str], None]] = None
        self.on_join: Optional[Callable[[str], None]] = None
        self.on_connected: Optional[Callable[[str, str], None]] = None
        self.on_disconnected: Optional[Callable[[], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None

    def connect(self, live_id: str) -> None:
        """Connect to a Douyin live room. Non-blocking.

        Args:
            live_id: The numeric ID from the live URL.
                     E.g., '261378947940' from https://live.douyin.com/261378947940
        """
        if self._running:
            self.disconnect()
        self._room_id = live_id

        def chat_callback(data: dict) -> None:
            print(f"[DouyinClient] 收到弹幕: {data.get('nick_name', '?')}: {data.get('content', '')[:30]}")
            if self.on_chat:
                nick_name = data.get('nick_name', '未知用户')
                content = data.get('content', '')
                self.on_chat(nick_name, content)

        def member_callback(user_name: str) -> None:
            print(f"[DouyinClient] 成员回调: {user_name}")
            if self.on_join:
                self.on_join(user_name)

        self._fetcher = _ExtendedFetcher(
            live_id=live_id,
            chat_callback=chat_callback,
            member_callback=member_callback,
        )

        def on_connect(room_id, room_name):
            self._room_id = room_id
            if self.on_connected:
                self.on_connected(room_id, room_name)

        def on_disconnect():
            if self.on_disconnected:
                self.on_disconnected()

        def on_error(err):
            if self.on_error:
                self.on_error(err)

        self._fetcher._on_connect_cb = on_connect
        self._fetcher._on_disconnect_cb = on_disconnect
        self._fetcher._on_error_cb = on_error

        self._running = True
        self._thread = threading.Thread(target=self._fetcher.start, daemon=True)
        self._thread.start()

    def disconnect(self) -> None:
        """Disconnect from the live room."""
        self._running = False
        if self._fetcher:
            self._fetcher.stop()
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
        self._fetcher = None

    @property
    def is_connected(self) -> bool:
        return self._running and self._fetcher is not None

    @property
    def room_id(self) -> Optional[str]:
        return self._room_id

    @property
    def room_name(self) -> Optional[str]:
        return f"直播间{self._room_id}" if self._room_id else None
