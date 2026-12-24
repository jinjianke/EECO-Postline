"""便携版入口：本地服务、默认浏览器、重复启动检测。"""
import argparse
import json
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from waitress import create_server

import app as application
from init_db import initialize_database
from version import VERSION


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=application.DATA_DIR)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口必须在 1 到 65535 之间")
    directory = args.data_dir.resolve()
    database = directory / "homework.db"
    application.DB_PATH = str(database)
    url = f"http://127.0.0.1:{args.port}"
    opener = build_opener(ProxyHandler({}))
    identity = {"app": "EECO-Postline", "data_dir": str(directory), "version": VERSION}

    def health():
        try:
            with opener.open(url + "/_postline_health", timeout=1) as response:
                return json.load(response)
        except (OSError, URLError, ValueError):
            return None

    application.app.add_url_rule("/_postline_health", "portable_health", lambda: identity)
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Windows 上显式独占监听，避免 SO_REUSEADDR 允许第二个进程抢占同一地址。
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind(("127.0.0.1", args.port))
    except OSError:
        listener.close()
        if health() == identity:
            print("服务已在运行，正在打开页面。", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            return 0
        print(f"端口 {args.port} 被其他程序占用，请关闭占用程序后重试。", flush=True)
        return 1
    try:
        server = create_server(application.app, sockets=[listener], threads=4)
    except Exception:
        listener.close()
        raise

    try:
        # 只在缺少数据库时初始化，已有数据及用户删除的记录不会被覆盖或补回。
        if not database.exists():
            initialize_database(database)
        with application.app.test_client() as client:
            if client.get("/").status_code != 302:
                raise RuntimeError("数据库中没有班级，请恢复 homework.db 备份")
    except Exception:
        server.close()
        raise

    def open_when_ready():
        for _ in range(100):
            if health() == identity:
                if not webbrowser.open(url):
                    print(f"请手动在浏览器打开 {url}", flush=True)
                return
            time.sleep(0.1)
        print(f"请手动在浏览器打开 {url}", flush=True)

    if not args.no_browser:
        threading.Thread(target=open_when_ready, daemon=True).start()
    print(f"EECO-Postline {VERSION} 已启动：{url}", flush=True)
    print(f"数据库：{database}", flush=True)
    print("请保留本窗口。按 Ctrl+C 或关闭窗口可停止服务。", flush=True)
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"启动失败：{error}", file=sys.stderr, flush=True)
        raise SystemExit(1)
