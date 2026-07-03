# server/config.py
from typing import Any


class AppConfig:
    def __init__(self):
        # Internal
        self.server_port: int = 8765

        # TTS settings
        self.voice: str = "zh-CN-XiaoxiaoNeural"
        self.rate: int = 0
        self.volume: int = 100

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
