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
        assert cfg.volume == 100  # unchanged

    def test_update_ignores_unknown_keys(self):
        cfg = AppConfig()
        cfg.update({"unknown_key": "value"})
        # Should not raise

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
