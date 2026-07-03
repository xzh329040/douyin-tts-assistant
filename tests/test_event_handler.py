# tests/test_event_handler.py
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
