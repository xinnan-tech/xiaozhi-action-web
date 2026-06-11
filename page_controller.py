import asyncio
import json
import logging
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Fix UTF-8 encoding for Windows console
if sys.platform == 'win32':
    sys.stderr.reconfigure(encoding='utf-8')

logger = logging.getLogger('PageController')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# WebSocket 服务端配置
WS_HOST = "0.0.0.0"
WS_PORT = 8765

# 静态页面服务配置
HTTP_HOST = "0.0.0.0"
HTTP_PORT = int(os.environ.get("PAGE_HTTP_PORT", "8080"))
PROJECT_ROOT = Path(__file__).resolve().parent

# 已连接的前端客户端列表（线程安全）
ws_clients: set = set()
# 广播队列：MCP 工具调用线程把消息放进来，WebSocket 线程取走发出去
broadcast_queue: asyncio.Queue = asyncio.Queue()
# WebSocket 事件循环的引用（在后台线程中创建）
ws_loop: asyncio.AbstractEventLoop = None

async def ws_handler(websocket):
    """处理单个前端 WebSocket 连接"""
    remote = websocket.remote_address
    logger.info(f"[WS] 前端客户端已连接: {remote}")
    ws_clients.add(websocket)
    try:
        # 保持连接，等待客户端断开
        async for message in websocket:
            # 当前不需要处理前端发来的消息，但保持连接存活
            pass
    except Exception as e:
        logger.warning(f"[WS] 客户端连接异常: {e}")
    finally:
        ws_clients.discard(websocket)
        logger.info(f"[WS] 前端客户端已断开: {remote}")


async def broadcast_worker():
    """从队列中取出消息，广播给所有已连接的前端客户端"""
    while True:
        message = await broadcast_queue.get()
        if ws_clients:
            payload = json.dumps(message, ensure_ascii=False)
            disconnected = set()
            for client in ws_clients:
                try:
                    await client.send(payload)
                except Exception:
                    disconnected.add(client)
            ws_clients.difference_update(disconnected)
            if disconnected:
                logger.warning(f"[WS] 广播时移除 {len(disconnected)} 个断开的客户端")
            logger.info(f"[WS] 已广播: {payload}")
        else:
            logger.warning("[WS] 没有已连接的前端客户端，消息未发送")


async def run_ws_server():
    """启动 WebSocket 服务端"""
    global ws_loop
    ws_loop = asyncio.get_running_loop()

    import websockets
    async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
        logger.info(f"[WS] WebSocket 服务已启动: ws://{WS_HOST}:{WS_PORT}")
        await broadcast_worker()  # 阻塞，持续处理广播队列


def start_ws_server():
    """在后台守护线程中启动 WebSocket 服务端"""
    def _run():
        asyncio.run(run_ws_server())

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    # 等一下确保服务启动
    threading.Event().wait(0.5)


def start_http_server():
    """在后台守护线程中启动静态页面 HTTP 服务端"""

    class StaticPageHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(PROJECT_ROOT), **kwargs)

        def do_GET(self):
            if self.path in ("/", ""):
                self.path = "/demo/index.html"
            return super().do_GET()

        def log_message(self, format, *args):
            logger.debug(f"[HTTP] {format % args}")

    def _run():
        httpd = ThreadingHTTPServer((HTTP_HOST, HTTP_PORT), StaticPageHandler)
        logger.info(f"[HTTP] 静态页面服务已启动: http://127.0.0.1:{HTTP_PORT}/demo/index.html")
        httpd.serve_forever()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    threading.Event().wait(0.3)


def ws_broadcast(message: dict):
    """线程安全的广播方法——从 MCP 工具线程调用"""
    if ws_loop is None:
        logger.error("[WS] WebSocket 服务尚未启动")
        return
    ws_loop.call_soon_threadsafe(broadcast_queue.put_nowait, message)


mcp = FastMCP("PageController")


@mcp.tool()
def navigate(action: str, params: str = "{}") -> dict:
    """控制页面导航。当用户要求查看页面、切换页面、跳转页面时调用此工具。

    可用的 action:
    - go_home: 回到首页
    - open_list: 打开列表页
    - open_detail: 打开详情页，params 必须包含 {"item_id": "项目编号"}，
                   item_id 的取值范围由前端页面实际定义

    Args:
        action: 要执行的页面动作名称
        params: JSON 格式字符串，例如 '{"item_id": "2"}'
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError:
        return {"success": False, "error": "params 不是有效的 JSON 字符串"}

    message = {"action": action, **data}
    ws_broadcast(message)
    logger.info(f"[MCP] 工具被调用: action={action}, params={data}")
    return {"success": True, "message": f"页面指令 {action} 已发送到前端"}


if __name__ == "__main__":
    # 先启动静态页面服务端
    start_http_server()
    # 先启动 WebSocket 服务端
    start_ws_server()
    logger.info("[MCP] PageController 服务已启动，等待 MCP 命令...")
    # 再启动 FastMCP（stdio 模式，阻塞主线程）
    mcp.run(transport="stdio")
