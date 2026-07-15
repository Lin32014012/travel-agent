"""
全域旅游规划助手 - 命令行交互入口。

启动后用户可以连续输入旅游需求，输入 exit 或 quit 退出。
"""

from __future__ import annotations

import logging
import sys

# Windows 控制台 UTF-8 支持
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# 配置日志
class _SafeStreamHandler(logging.StreamHandler):
    """处理 Windows 控制台编码问题的日志 Handler。"""

    def emit(self, record):
        try:
            msg = self.format(record)
            stream = self.stream
            stream.write(msg + self.terminator)
            self.flush()
        except UnicodeEncodeError:
            # 降级处理：替换无法编码的字符
            msg = self.format(record).encode("utf-8", errors="replace").decode("utf-8")
            stream = self.stream
            stream.write(msg + self.terminator)
            self.flush()
        except Exception:
            self.handleError(record)


# 只显示警告和错误，工具调用细节不打印
logging.basicConfig(
    level=logging.WARNING,
    format="%(message)s",
    handlers=[_SafeStreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


def main():
    """命令行交互主循环。"""
    # 检查依赖
    try:
        from agent.travel_agent import run_travel_agent
    except SystemExit:
        print("\n配置检查失败，请按照 .env.example 配置环境变量后重试。")
        return
    except ImportError as e:
        print(f"\n缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        return

    print("=" * 60)
    print("       🌍 全域旅游规划助手 v1.0")
    print("=" * 60)
    print("我可以帮你规划完整的旅行方案！")
    print("请告诉我：目的地、日期、天数、人数、预算和兴趣偏好。")
    print("输入 exit 或 quit 退出。")
    print("=" * 60)
    print()

    while True:
        try:
            user_input = input("🧑 你: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 再见，祝旅途愉快！")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q", "退出"):
            print("\n👋 再见，祝旅途愉快！")
            break

        print("\n🔍 正在为你规划行程，请稍候...\n")

        try:
            result = run_travel_agent(user_input)
            print(f"\n🤖 助手:\n\n{result}\n")
            print("-" * 60)
        except Exception as e:
            logger.error("规划失败: %s", e, exc_info=True)
            print(f"\n❌ 规划过程中出现错误: {e}")
            print("请检查网络连接和 API 配置后重试。\n")


if __name__ == "__main__":
    main()
