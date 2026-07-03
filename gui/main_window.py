# gui/main_window.py
"""Debug control panel for the live streaming auto voice assistant.

Provides real-time event monitoring, manual test controls,
queue visualization, and settings management.
"""
import customtkinter as ctk
from datetime import datetime
from gui.api_client import APIClient
from gui.settings_panel import SettingsPanel


class MainWindow(ctk.CTk):
    """Main debug control panel."""

    def __init__(self, api_client: APIClient, auto_poll: bool = True):
        super().__init__()
        self.api = api_client
        self.title("🎙️ 直播自动语音助手")
        self.geometry("700x700")
        self.minsize(600, 500)
        self._msg_count = 0
        self._connected = False
        self._last_history_count = 0

        self.protocol("WM_DELETE_WINDOW", self.withdraw)

        self._build_ui()
        if auto_poll:
            self._start_polling()

    # ============================================================
    # UI Construction
    # ============================================================

    def _build_ui(self) -> None:
        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(10, 0))
        ctk.CTkLabel(header, text="🎙️ 直播自动语音助手",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        self._conn_dot = ctk.CTkLabel(header, text="⚫", font=ctk.CTkFont(size=16))
        self._conn_dot.pack(side="right", padx=5)
        self._conn_label = ctk.CTkLabel(header, text="未连接",
                                        font=ctk.CTkFont(size=11))
        self._conn_label.pack(side="right")

        # ---- Connection Row ----
        conn = ctk.CTkFrame(self)
        conn.pack(fill="x", padx=15, pady=8)

        ctk.CTkLabel(conn, text="直播间URL/ID：", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=(10, 5))
        self.url_entry = ctk.CTkEntry(conn, width=220,
                                      placeholder_text="https://live.douyin.com/...")
        self.url_entry.pack(side="left", padx=5)
        self.connect_btn = ctk.CTkButton(conn, text="▶ 连接", width=70,
                                         fg_color="#4CAF50", hover_color="#388E3C",
                                         command=self._on_connect)
        self.connect_btn.pack(side="left", padx=5)
        self.disconnect_btn = ctk.CTkButton(conn, text="⏹ 断开", width=70,
                                            fg_color="#f44336", hover_color="#d32f2f",
                                            command=self._on_disconnect, state="disabled")
        self.disconnect_btn.pack(side="left", padx=5)
        ctk.CTkButton(conn, text="⚙️ 设置", width=70,
                      command=self._on_settings).pack(side="left", padx=5)

        # ---- Debug Toolbar ----
        debug_label = ctk.CTkLabel(self, text="🛠️ 调试工具",
                                   font=ctk.CTkFont(size=13, weight="bold"))
        debug_label.pack(anchor="w", padx=15, pady=(10, 0))

        toolbar = ctk.CTkFrame(self)
        toolbar.pack(fill="x", padx=15, pady=5)

        # Simulate chat
        chat_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        chat_frame.pack(fill="x", padx=10, pady=5)
        self.sim_user = ctk.CTkEntry(chat_frame, width=100, placeholder_text="用户名")
        self.sim_user.pack(side="left", padx=2)
        self.sim_msg = ctk.CTkEntry(chat_frame, width=200, placeholder_text="弹幕内容")
        self.sim_msg.pack(side="left", padx=2)
        ctk.CTkButton(chat_frame, text="💬 模拟弹幕", width=90,
                      fg_color="#2196F3", command=self._on_sim_chat).pack(side="left", padx=2)

        # Simulate join
        join_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        join_frame.pack(fill="x", padx=10, pady=3)
        self.sim_join_user = ctk.CTkEntry(join_frame, width=150, placeholder_text="进入用户名")
        self.sim_join_user.pack(side="left", padx=2)
        ctk.CTkButton(join_frame, text="🚪 模拟进入", width=90,
                      fg_color="#FF9800", command=self._on_sim_join).pack(side="left", padx=2)

        # TTS test
        tts_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        tts_frame.pack(fill="x", padx=10, pady=3)
        self.tts_text = ctk.CTkEntry(tts_frame, width=280, placeholder_text="TTS测试文本")
        self.tts_text.pack(side="left", padx=2)
        ctk.CTkButton(tts_frame, text="🔊 语音测试", width=90,
                      fg_color="#9C27B0", command=self._on_tts_test).pack(side="left", padx=2)

        # ---- Queue Status ----
        queue_label = ctk.CTkLabel(self, text="📊 队列状态",
                                   font=ctk.CTkFont(size=13, weight="bold"))
        queue_label.pack(anchor="w", padx=15, pady=(10, 0))

        queue_frame = ctk.CTkFrame(self)
        queue_frame.pack(fill="x", padx=15, pady=5)

        # Chat queue
        ctk.CTkLabel(queue_frame, text="弹幕队列：", font=ctk.CTkFont(size=11)).pack(
            anchor="w", padx=10, pady=(8, 0))
        self.chat_bar = ctk.CTkProgressBar(queue_frame, height=14,
                                           progress_color="#2196F3")
        self.chat_bar.pack(fill="x", padx=10, pady=2)
        self.chat_bar.set(0)
        self.chat_label = ctk.CTkLabel(queue_frame, text="0 / 20",
                                       font=ctk.CTkFont(size=11))
        self.chat_label.pack(anchor="e", padx=10)

        # Welcome queue
        ctk.CTkLabel(queue_frame, text="欢迎队列：", font=ctk.CTkFont(size=11)).pack(
            anchor="w", padx=10, pady=(5, 0))
        self.welcome_bar = ctk.CTkProgressBar(queue_frame, height=14,
                                              progress_color="#FF9800")
        self.welcome_bar.pack(fill="x", padx=10, pady=2)
        self.welcome_bar.set(0)
        self.welcome_label = ctk.CTkLabel(queue_frame, text="0 / 10",
                                          font=ctk.CTkFont(size=11))
        self.welcome_label.pack(anchor="e", padx=10)

        # ---- Event Log ----
        log_header = ctk.CTkFrame(self, fg_color="transparent")
        log_header.pack(fill="x", padx=15, pady=(10, 0))
        ctk.CTkLabel(log_header, text="📋 实时事件日志",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        self._msg_counter = ctk.CTkLabel(log_header, text="消息: 0",
                                         font=ctk.CTkFont(size=11))
        self._msg_counter.pack(side="right", padx=10)
        ctk.CTkButton(log_header, text="清空", width=50, height=22,
                      command=self._clear_log).pack(side="right")

        self.log_text = ctk.CTkTextbox(self, font=ctk.CTkFont(size=11),
                                       wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=15, pady=5)

        # Color tags for log
        self.log_text.tag_config("chat", foreground="#2196F3")
        self.log_text.tag_config("welcome", foreground="#FF9800")
        self.log_text.tag_config("system", foreground="#888888")
        self.log_text.tag_config("error", foreground="#f44336")
        self.log_text.tag_config("debug", foreground="#9C27B0")
        self.log_text.tag_config("ts", foreground="#aaaaaa")

    # ============================================================
    # Actions
    # ============================================================

    def _on_connect(self) -> None:
        url = self.url_entry.get().strip()
        if not url:
            self._log("system", "⚠️ 请输入直播间URL或ID")
            return
        self.connect_btn.configure(state="disabled", text="连接中...")
        try:
            result = self.api.connect_room(
                url=url if "douyin.com" in url else None,
                room_id=url if "douyin.com" not in url else None)
            if result.get("ok"):
                self.connect_btn.configure(text="▶ 连接中", state="disabled")
                self.disconnect_btn.configure(state="normal")
                self._set_connected(True)
                self._log("system", f"🔗 已连接直播间: {result.get('room_id', url)}")
            else:
                self.connect_btn.configure(text="▶ 连接", state="normal")
                self._log("error", f"❌ 连接失败: {result.get('error', '未知错误')}")
        except Exception as e:
            self.connect_btn.configure(text="▶ 连接", state="normal")
            self._log("error", f"❌ 无法连接后端: {e}")

    def _on_disconnect(self) -> None:
        self.api.disconnect_room()
        self._set_connected(False)
        self._log("system", "🔌 已断开连接")

    def _on_settings(self) -> None:
        try:
            current = self.api.get_settings()
            SettingsPanel(self, current, on_save=self._on_settings_save)
            self._log("debug", "⚙️ 打开设置面板")
        except Exception as e:
            self._log("error", f"❌ 获取设置失败: {e}")

    def _on_settings_save(self, changes: dict) -> None:
        try:
            self.api.update_settings(changes)
            self._log("system", "⚙️ 设置已更新")
        except Exception as e:
            self._log("error", f"❌ 保存设置失败: {e}")

    def _on_sim_chat(self) -> None:
        user = self.sim_user.get().strip() or "测试用户"
        msg = self.sim_msg.get().strip() or "这是一条测试弹幕"
        try:
            result = self.api.debug_chat(username=user, content=msg)
            if result.get("ok"):
                self._log("debug", f"💬 [模拟弹幕] {user}: {msg}")
            else:
                self._log("error", f"❌ 模拟弹幕失败: {result.get('error', '未知')}")
        except Exception as e:
            self._log("error", f"❌ 模拟弹幕失败: {e}")

    def _on_sim_join(self) -> None:
        user = self.sim_join_user.get().strip() or "新用户"
        try:
            result = self.api.debug_join(username=user)
            if result.get("ok"):
                self._log("debug", f"🚪 [模拟进入] {user} 进入直播间")
            else:
                self._log("error", f"❌ 模拟进入失败: {result.get('error', '未知')}")
        except Exception as e:
            self._log("error", f"❌ 模拟进入失败: {e}")

    def _on_tts_test(self) -> None:
        text = self.tts_text.get().strip() or "这是一条测试语音播报"
        try:
            result = self.api.debug_tts(text=text)
            if result.get("ok"):
                tts_info = result.get("tts_status", "")
                info = f" ({tts_info})" if tts_info and tts_info != "ok" else ""
                self._log("debug", f"🔊 [TTS测试] {text}{info}")
            else:
                self._log("error", f"❌ TTS测试失败: {result.get('error', '未知')}")
        except Exception as e:
            self._log("error", f"❌ TTS测试失败: {e}")

    # ============================================================
    # UI Helpers
    # ============================================================

    def _set_connected(self, connected: bool) -> None:
        self._connected = connected
        if connected:
            self._conn_dot.configure(text="🟢")
            self._conn_label.configure(text="已连接", text_color="#4CAF50")
            self.connect_btn.configure(text="▶ 连接中", state="disabled")
            self.disconnect_btn.configure(state="normal")
        else:
            self._conn_dot.configure(text="⚫")
            self._conn_label.configure(text="未连接", text_color="#888888")
            self.connect_btn.configure(text="▶ 连接", state="normal")
            self.disconnect_btn.configure(state="disabled")
            self.chat_bar.set(0)
            self.chat_label.configure(text="0 / 20")
            self.welcome_bar.set(0)
            self.welcome_label.configure(text="0 / 10")

    def _log(self, tag: str, text: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] ", "ts")
        self.log_text.insert("end", text + "\n", tag)
        self._msg_count += 1
        self._msg_counter.configure(text=f"消息: {self._msg_count}")
        # Limit log lines to prevent tkinter slowdown
        line_count = int(self.log_text.index("end-1c").split(".")[0])
        if line_count > 200:
            self.log_text.delete("1.0", f"{line_count - 150}.0")

    def _clear_log(self) -> None:
        self.log_text.delete("1.0", "end")
        self._msg_count = 0
        self._msg_counter.configure(text="消息: 0")

    # ============================================================
    # Polling Loop
    # ============================================================

    def start_polling(self) -> None:
        """Public method: start periodic backend polling.

        Use this when auto_poll=False was passed to avoid blocking
        the main thread during startup before the backend is ready.
        """
        self._start_polling()

    def _start_polling(self) -> None:
        self._poll_status()

    def _poll_status(self) -> None:
        try:
            status = self.api.get_status()
            connected = status.get("connected", False)

            # Update connection state
            if connected != self._connected:
                self._set_connected(connected)

            if connected:
                # Update queue bars
                chat_q = status.get("chat_queue_size", 0)
                welcome_q = status.get("welcome_queue_size", 0)
                self.chat_bar.set(chat_q / 20.0)
                self.chat_label.configure(text=f"{chat_q} / 20")
                self.welcome_bar.set(welcome_q / 10.0)
                self.welcome_label.configure(text=f"{welcome_q} / 10")

                # Update room info in connection label
                room = status.get("room_name", "-")
                if room and room != "-":
                    self._conn_label.configure(text=f"已连接 · {room}")

                # Fetch only new history items (incremental)
                history = self.api.get_history()
                items = history.get("items", [])
                new_items = items[self._last_history_count:]
                for item in new_items:
                    icon = "🔊" if item["type"] == "welcome" else "💬"
                    tag = "welcome" if item["type"] == "welcome" else "chat"
                    self._log(tag, f"{icon} {item['content']}")
                self._last_history_count = len(items)

        except Exception:
            if self._connected:
                self._set_connected(False)
        self.after(2000, self._poll_status)
