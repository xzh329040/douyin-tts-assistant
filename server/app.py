# server/app.py
import time as _time
import sys as _sys
import os as _os
import tempfile as _tempfile

_LOG_FILE = _os.path.join(_tempfile.gettempdir(), "VoiceAssistant.log")


def _backend_log(msg: str) -> None:
    """Write backend diagnostics to the shared log file so we can debug
    slow-startup issues on the user's machine."""
    ts = _time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [Backend] {msg}"
    print(line, flush=True)
    try:
        with open(_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:
    t0 = _time.time()
    _backend_log("create_app() 开始...")

    from server.api_routes import router, init_context

    app = FastAPI(title="直播自动语音助手")
    _backend_log(f"  FastAPI 创建完成 ({_time.time()-t0:.1f}s)")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    _backend_log(f"  路由注册完成 ({_time.time()-t0:.1f}s)")

    try:
        init_context()
        _backend_log(f"  init_context() 完成 ({_time.time()-t0:.1f}s)")
    except Exception as e:
        _backend_log(f"  init_context() 失败: {e}")
        raise

    _backend_log(f"create_app() 完成 (总耗时 {_time.time()-t0:.1f}s)")
    return app


def run_server(port: int = 8765) -> None:
    """Blocking call to start the uvicorn server."""
    t0 = _time.time()
    _backend_log(f"run_server() 开始 (port={port})")

    # --- Step 1: imports ---
    try:
        import uvicorn
        _backend_log(f"  uvicorn 导入完成 ({_time.time()-t0:.1f}s)")
    except Exception as e:
        _backend_log(f"  uvicorn 导入失败: {e}")
        raise

    # --- Step 2: create FastAPI app ---
    try:
        app = create_app()
    except Exception as e:
        _backend_log(f"  create_app() 异常: {e}")
        import traceback
        traceback.print_exc(file=_sys.stderr)
        return

    # --- Step 3: configure uvicorn ---
    try:
        config = uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="warning",
            loop="asyncio",
            log_config=None,  # Disable uvicorn's own logging config — it breaks in PyInstaller
        )
        server = uvicorn.Server(config)
        _backend_log(f"  uvicorn 配置完成 ({_time.time()-t0:.1f}s)")
    except Exception as e:
        _backend_log(f"  uvicorn 配置失败: {e}")
        import traceback
        traceback.print_exc(file=_sys.stderr)
        return

    # --- Step 4: start listening ---
    _backend_log(f"正在启动 HTTP 服务...")
    try:
        server.run()
    except OSError as e:
        _backend_log(f"端口 {port} 被占用: {e}")
    except Exception as e:
        _backend_log(f"HTTP 服务异常: {e}")
        import traceback
        traceback.print_exc(file=_sys.stderr)
