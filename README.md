# MCP Page Controller 使用教程

通过 MCP 协议对接小智语音智能体，将语音指令转化为前端页面操作。

---

## 第一步：安装依赖

```bash
cd D:\projects\mcp-page-controller
pip install -r requirements.txt
```

---

## 第二步：配置小智地址

编辑 `.env` 文件，填入小智 MCP 接入点地址：

```
MCP_ENDPOINT=ws://你的IP:端口/mcp_endpoint/mcp/?token=你的token
```

> 小智管理后台可以查看 MCP 接入点地址。

---

## 第三步：启动服务

```bash
python mcp_pipe.py
```

看到类似日志说明启动成功：

```
2026-06-09 - MCP_PIPE - INFO - [page-controller] Connecting to WebSocket server...
2026-06-09 - PageController - INFO - [WS] WebSocket 服务已启动: ws://0.0.0.0:8765
2026-06-09 - PageController - INFO - [MCP] PageController 服务已启动，等待 MCP 命令...
```

---

## 第四步：打开前端页面

用浏览器打开：

```
file:///D:/projects/mcp-page-controller/demo/index.html
```

或者用 Python 自带的 HTTP 服务器：

```bash
python -m http.server 8080
# 浏览器访问 http://localhost:8080/demo/index.html
```

---

## 第五步：测试语音控制

1. 页面打开后，右上角有状态指示（绿色 = 已连接）
2. 对着小智设备说导航指令
3. 页面应自动跳转

> 状态指示为红色时，检查 `python mcp_pipe.py` 是否在运行。

---

## 项目结构

```
mcp-page-controller/
├── page_controller.py    # 核心服务（FastMCP + WebSocket服务端）
├── mcp_pipe.py           # 管道（连接小智服务器）
├── .env                  # 小智 MCP 地址配置
├── mcp_config.json       # MCP 服务声明
├── requirements.txt      # Python 依赖
└── demo/                 # 前端 Demo 页面
    ├── index.html        # 首页
    ├── list.html         # 列表页
    ├── detail.html       # 详情页
    └── js/
        └── ws-client.js  # WebSocket 客户端
```

---
