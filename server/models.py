# server/models.py
from pydantic import BaseModel, model_validator
from typing import Optional, Any
import re


class ConnectRequest(BaseModel):
    url: Optional[str] = None
    room_id: Optional[str] = None

    @model_validator(mode='after')
    def check_at_least_one(self):
        if not self.url and not self.room_id:
            raise ValueError('Must provide either url or room_id')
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
    type: str
    username: str
    content: str
    timestamp: str


class HistoryResponse(BaseModel):
    items: list[HistoryItem] = []


class SettingsUpdate(BaseModel):
    voice: Optional[str] = None
    rate: Optional[int] = None
    volume: Optional[int] = None
    chat_interval: Optional[float] = None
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


class DebugChatRequest(BaseModel):
    username: str = "测试用户"
    content: str = "这是一条测试弹幕"


class DebugJoinRequest(BaseModel):
    username: str = "新用户"


class DebugTTSRequest(BaseModel):
    text: str = "这是一条测试语音播报"


class WSEvent(BaseModel):
    type: str
    data: dict[str, Any] = {}
