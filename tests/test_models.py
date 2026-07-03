import pytest
from server.models import (
    ConnectRequest, StatusResponse, HistoryItem,
    SettingsUpdate, SettingsResponse, WSEvent, QueueStats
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
        assert s.voice is None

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
