# gui/settings_panel.py
import customtkinter as ctk
from typing import Callable


class SettingsPanel(ctk.CTkToplevel):
    """Settings popup window for TTS and broadcast configuration."""

    def __init__(self, parent, current_settings: dict,
                 on_save: Callable[[dict], None]):
        super().__init__(parent)
        self.title("⚙️ 设置")
        self.geometry("420x500")
        self.resizable(False, False)
        self._saved = False
        self.on_save = on_save

        self.transient(parent)
        self.grab_set()

        self._build_ui(current_settings)

    def _build_ui(self, settings: dict) -> None:
        # Voice Settings
        ctk.CTkLabel(self, text="🎤 语音设置",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)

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

        # Broadcast Settings
        ctk.CTkLabel(self, text="⏱️ 播报设置",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5), anchor="w", padx=20)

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

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(15, 10))

        ctk.CTkButton(btn_frame, text="✅ 应用", width=100,
                      fg_color="#2196F3", hover_color="#1976D2",
                      command=self._apply).pack(side="left", padx=5)

        ctk.CTkButton(btn_frame, text="💾 保存并关闭", width=130,
                      fg_color="#4CAF50", hover_color="#388E3C",
                      command=self._save).pack(side="right", padx=5)

    def _apply(self) -> None:
        """Apply settings without closing the window."""
        changes = self._collect_changes()
        self.on_save(changes)
        self._saved = True

    def _save(self) -> None:
        """Save settings and close the window."""
        if not self._saved:
            changes = self._collect_changes()
            self.on_save(changes)
        self.destroy()

    def _collect_changes(self) -> dict:
        return {
            "voice": self.voice_var.get(),
            "rate": self.rate_var.get(),
            "volume": self.vol_var.get(),
            "chat_interval": self.interval_var.get(),
            "chat_enabled": self.chat_enabled_var.get(),
            "welcome_enabled": self.welcome_enabled_var.get(),
            "welcome_template": self.template_var.get(),
        }
