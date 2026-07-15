"""
后台 API 调用 Worker。

使用 QThread 在后台调用 Agent，避免阻塞 UI。
"""

import requests
from PySide6.QtCore import QThread, Signal

API_BASE = "http://127.0.0.1:8000"


class ApiWorker(QThread):
    """通用 API 调用线程。"""

    finished = Signal(dict)  # 成功返回数据
    error = Signal(str)  # 失败返回错误信息
    progress = Signal(str)  # 进度提示

    def __init__(self, method: str, path: str, body: dict = None, params: dict = None):
        super().__init__()
        self.method = method
        self.path = path
        self.body = body
        self.params = params

    def run(self):
        try:
            url = f"{API_BASE}{self.path}"
            self.progress.emit("正在请求...")

            if self.method == "GET":
                resp = requests.get(url, params=self.params, timeout=300)
            elif self.method == "POST":
                resp = requests.post(url, json=self.body, timeout=300)
            elif self.method == "DELETE":
                resp = requests.delete(url, params=self.params, timeout=30)
            else:
                self.error.emit(f"不支持的方法: {self.method}")
                return

            if resp.status_code >= 400:
                self.error.emit(f"请求失败 ({resp.status_code}): {resp.text[:200]}")
                return

            self.finished.emit(resp.json())

        except requests.ConnectionError:
            self.error.emit("无法连接后端服务，请确认 API 已启动 (uvicorn api.main:app)")
        except requests.Timeout:
            self.error.emit("请求超时，Agent 处理时间较长，请稍后重试")
        except Exception as e:
            self.error.emit(f"请求异常: {e}")
