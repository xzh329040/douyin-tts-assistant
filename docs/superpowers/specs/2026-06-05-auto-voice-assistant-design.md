# 直播自动语音助手 — 设计规格文档

> 日期：2026-06-05 | 状态：已确认

## 1. 项目概述

一个运行在 Windows 平台的直播辅助工具，自动语音播报抖音直播间的用户进入事件和弹幕消息。

### 核心功能
- **欢迎播报**：用户进入直播间时，语音播报"欢迎xxx进入直播间"
- **弹幕播报**：实时语音播报弹幕内容，格式"xxx说xxxxxxx"

### 技术决策汇总

| 决策项 | 选择 |
|--------|------|
| 平台 | 抖音直播 |
| 技术栈 | Python 桌面应用 |
| 架构 | 前后端分离（后端服务 + 前端GUI） |
| 语音引擎 | edge-tts（微软免费TTS） |
| 界面 | CustomTkinter GUI + 系统托盘 |
| 直播间连接 | 手动输入URL/房间ID |
| 弹幕限频 | 间隔播报 + 队列丢弃 |

---

## 2. 系统架构

```
┌──────────────┐     HTTP/WebSocket      ┌──────────────┐
│   🖥️ 前端GUI  │ ◄──────────────────────► │  🔧 后端服务  │
│ CustomTkinter │    localhost:8765       │   FastAPI    │
│   + pystray   │                         │  + uvicorn   │
└──────────────┘                         └──────┬───────┘
                                                │
                                         ┌──────▼───────┐
                                         │ 📱 抖音直播间  │
                                         │  WebSocket   │
                                         └──────────────┘
```

---

## 3. 后端服务设计

### 3.1 项目结构

```
server/
├── main.py            # FastAPI 入口 + uvicorn 启动
├── config.py          # 配置管理（端口/间隔/语速等）
├── douyin_client.py   # TikTokLive 连接封装
├── event_handler.py   # 事件过滤 + 弹幕队列 + 限频
├── tts_engine.py      # edge-tts 合成 + 音频播放
├── api_routes.py      # REST API + WebSocket 端点
└── models.py          # 数据模型（Pydantic）
```

### 3.2 模块职责

#### douyin_client.py — 抖音连接模块
- 封装 `TikTokLive` 库，连接指定直播间
- 输入：直播间 URL 或 room_id
- 输出：异步事件流（chat 弹幕 / member 进入 / gift 礼物）
- 关键方法：`connect(url)`, `disconnect()`, `on_chat(cb)`, `on_join(cb)`, `get_room_info()`

#### event_handler.py — 事件处理模块
- **弹幕流程**：收到弹幕 → 去重检查 → 加入队列(max=20) → 间隔计时器(1秒) → 取出 → TTS
- **进入事件流程**：用户进入 → 独立欢迎队列(max=10) → 优先插队播报 → "欢迎{用户名}进入直播间"
- **过滤规则**：空消息 / 纯表情 / 纯数字 / 连续重复内容 → 丢弃

#### tts_engine.py — 语音合成模块
- 引擎：edge-tts
- 语音：zh-CN-XiaoxiaoNeural（女声）/ zh-CN-YunxiNeural（男声）
- 流程：`speak(text)` → 异步合成 MP3 → 保存临时文件 → playsound 播放 → 删除临时文件
- 可配参数：语速(-50%~+100%)、音量(0~100%)、音色(男女)
- 播放策略：非阻塞播放

### 3.3 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/connect | 连接直播间 `{url, room_id}` |
| POST | /api/disconnect | 断开直播间连接 |
| GET | /api/status | 获取连接状态 + 队列状态 |
| GET | /api/history | 获取最近 N 条播报记录 |
| PUT | /api/settings | 更新配置 |
| GET | /api/settings | 获取当前配置 |
| WS | /ws | 实时推送事件给 GUI |

---

## 4. 前端GUI设计

### 4.1 主窗口布局

- **顶部**：标题"🎙️ 直播自动语音助手"
- **连接区**：URL/房间ID 输入框 + 连接/断开按钮
- **状态栏**：连接状态指示灯 + 弹幕队列数 + 欢迎队列数
- **历史区**：最近播报记录滚动列表（区分欢迎🔊和弹幕💬）

### 4.2 设置面板

- **语音设置**：音色下拉（女声/男声）、语速滑块、音量滑块
- **播报设置**：弹幕间隔（默认1秒）、启用弹幕播报开关、启用欢迎播报开关
- **欢迎语模板**：可自定义，默认"欢迎{用户名}进入直播间"

### 4.3 系统托盘

- 最小化到系统托盘（pystray）
- 右键菜单：显示主窗口 / 连接/断开 / 设置 / 退出
- 托盘图标显示连接状态

### 4.4 前后端通信

- GUI → 后端：通过 `httpx` 调用 REST API 发送指令
- 后端 → GUI：通过 WebSocket 实时推送状态变化、播报事件

---

## 5. 技术栈

| 层级 | 技术 | 用途 |
|------|------|------|
| 后端框架 | FastAPI + uvicorn | REST API + WebSocket 服务 |
| 抖音连接 | TikTokLive | 连接抖音直播 WebSocket |
| 语音合成 | edge-tts | 微软 Edge TTS 引擎 |
| 音频播放 | playsound | 播放生成的语音 MP3 |
| GUI框架 | CustomTkinter | 现代化 Tkinter 界面 |
| HTTP客户端 | httpx | GUI 调用后端 API |
| 系统托盘 | pystray | Windows 系统托盘集成 |
| 打包发布 | PyInstaller | 打包成单个 exe |

---

## 6. 配置项默认值

| 参数 | 默认值 | 说明 |
|------|--------|------|
| server_port | 8765 | 后端服务端口 |
| chat_interval | 1 秒 | 弹幕播报最小间隔 |
| chat_queue_max | 20 | 弹幕队列最大长度 |
| welcome_queue_max | 10 | 欢迎队列最大长度 |
| voice | zh-CN-XiaoxiaoNeural | 默认女声 |
| rate | +0% | 语速偏移 |
| volume | +0% | 音量偏移 |
| welcome_template | 欢迎{用户名}进入直播间 | 欢迎语模板 |

---

## 7. 非功能需求

- **内存占用**：预估 170-230MB（双进程）
- **网络**：需要联网（连接抖音 + edge-tts）
- **操作系统**：Windows 10/11
- **Python版本**：3.10+

---

## 8. 自检清单

- [x] 无 "TBD" 或未完成段落
- [x] 架构图与功能描述一致
- [x] 范围聚焦，单次可实现
- [x] 所有需求无歧义
- [x] API 接口已明确定义
- [x] 队列策略已明确
- [x] 默认配置已列出
