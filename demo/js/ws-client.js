/**
 * MCP Page Controller — WebSocket 客户端
 *
 * 自动连接 Python 服务端的 WebSocket，监听 action 指令并执行回调。
 * 支持断线自动重连。
 *
 * 用法:
 *   const wsClient = new WsClient();
 *   wsClient.onAction("go_home", () => { window.location = "index.html"; });
 *   wsClient.connect();
 */
class WsClient {
    constructor(url) {
        const host = window.location.hostname || "localhost";
        this.url = url || `ws://${host}:8765`;
        this.ws = null;
        this.reconnectDelay = 1000;
        this.maxReconnectDelay = 30000;
        this.actionHandlers = {};
        this.connected = false;
        this.statusEl = null;
    }

    onAction(action, callback) {
        this.actionHandlers[action] = callback;
        return this;
    }

    connect() {
        this._createStatusIndicator();
        this._doConnect();
    }

    _createStatusIndicator() {
        this.statusEl = document.createElement("div");
        this.statusEl.id = "ws-status";
        document.body.appendChild(this.statusEl);
        this._updateStatus("disconnected");
    }

    _updateStatus(state) {
        if (!this.statusEl) return;
        const styles = {
            connected: {
                bg: "rgba(76, 175, 80, 0.15)",
                border: "rgba(76, 175, 80, 0.4)",
                dot: "#4CAF50",
                text: "MCP 已连接"
            },
            disconnected: {
                bg: "rgba(244, 67, 54, 0.1)",
                border: "rgba(244, 67, 54, 0.3)",
                dot: "#f44336",
                text: "MCP 未连接"
            },
            connecting: {
                bg: "rgba(255, 152, 0, 0.1)",
                border: "rgba(255, 152, 0, 0.3)",
                dot: "#FF9800",
                text: "连接中..."
            }
        };
        const s = styles[state] || styles.disconnected;
        this.statusEl.style.cssText = `
            position: fixed; top: 20px; right: 20px; z-index: 9999;
            display: flex; align-items: center; gap: 8px;
            background: ${s.bg}; backdrop-filter: blur(20px);
            border: 1px solid ${s.border};
            padding: 6px 14px 6px 10px;
            border-radius: 20px; font-size: 12px;
            color: rgba(255,255,255,0.5);
            font-family: "Noto Sans SC", "Microsoft YaHei", sans-serif;
            transition: all 0.3s;
            user-select: none;
        `;
        this.statusEl.title = s.text;
        this.statusEl.innerHTML = `
            <span style="width:8px;height:8px;border-radius:50%;background:${s.dot};
                display:inline-block;box-shadow:0 0 6px ${s.dot};
                ${state === 'connecting' ? 'animation:pulse-dot 1s infinite;' : ''}"></span>
            ${s.text}
        `;

        // 确保动画样式存在
        if (!document.getElementById("ws-status-style")) {
            const style = document.createElement("style");
            style.id = "ws-status-style";
            style.textContent = `
                @keyframes pulse-dot {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.3; }
                }
            `;
            document.head.appendChild(style);
        }
    }

    _doConnect() {
        this._updateStatus("connecting");
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
            this.connected = true;
            this.reconnectDelay = 1000;
            this._updateStatus("connected");
            console.log("[WS] 已连接到 MCP 服务:", this.url);
        };

        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                console.log("[WS] 收到指令:", data);
                const handler = this.actionHandlers[data.action];
                if (handler) {
                    handler(data);
                } else {
                    console.warn("[WS] 未注册的 action:", data.action);
                }
            } catch (e) {
                console.error("[WS] 解析消息失败:", e);
            }
        };

        this.ws.onclose = () => {
            this.connected = false;
            this._updateStatus("disconnected");
            console.log("[WS] 连接断开，", this.reconnectDelay / 1000, "秒后重连...");
            setTimeout(() => this._doConnect(), this.reconnectDelay);
            this.reconnectDelay = Math.min(this.reconnectDelay * 2, this.maxReconnectDelay);
        };

        this.ws.onerror = (err) => {
            console.error("[WS] 连接错误:", err);
        };
    }
}
