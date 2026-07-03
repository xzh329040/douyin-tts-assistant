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
        color = (76, 175, 80) if connected else (158, 158, 158)
        draw.ellipse([4, 4, 60, 60], fill=color)
        # Simple microphone shape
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
