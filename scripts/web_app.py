# -*- coding: utf-8 -*-
"""网页版分类器本地服务：双击「启动网页版分类器.bat」自动打开浏览器。

- GET  /            返回网页版分类器 HTML
- POST /predict     接收岗位字段 JSON，调用与命令行版完全一致的模型返回概率
- GET  /metrics     返回真实指标摘要（用于网页展示）

只监听 127.0.0.1，不联网、不上传数据，纯本地运行。
"""
from __future__ import annotations

import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict as P  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_PATH = os.path.join(BASE, "分类器网页版.html")
METRICS_PATH = os.path.join(BASE, "results", "metrics_summary.json")

# 启动时训练一次并缓存，网页每次预测毫秒级返回
print("正在加载真实模型（与命令行版同一套权重）...", flush=True)
PIPE, THR = P.build_model()
print(f"模型就绪，决策阈值 {THR:.2f}。正在打开浏览器...", flush=True)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(HTML_PATH, "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/metrics":
            with open(METRICS_PATH, encoding="utf-8") as f:
                data = json.load(f)
            out = {
                "decision_threshold": data.get("decision_threshold"),
                "clean_stats": data.get("clean_stats"),
                "label_info": data.get("label_info"),
                "split": data.get("split"),
                "ladder": data.get("ladder"),
                "stability": data.get("stability"),
            }
            self._send(200, json.dumps(out, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")
        else:
            self._send(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path != "/predict":
            self._send(404, b"Not Found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            params = json.loads(self.rfile.read(length).decode("utf-8"))
            result = P.predict_with_model(PIPE, THR, params)
            self._send(200, json.dumps(result, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")
        except Exception as e:  # noqa: BLE001
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

    def log_message(self, fmt, *args):
        # 只打印错误，避免刷屏
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    port = 8765
    server = None
    for p in range(port, port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    if server is None:
        print("无法启动本地服务：端口都被占用。", flush=True)
        return
    url = f"http://127.0.0.1:{port}/"
    print(f"网页版分类器已启动：{url}", flush=True)
    print("（浏览器会自动打开；关闭此黑窗口即停止服务）", flush=True)
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
