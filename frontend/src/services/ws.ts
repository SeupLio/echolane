type WsHandler = (type: string, payload: Record<string, unknown>) => void;

class EchoSocketClient {
  private ws: WebSocket | null = null;
  private playerId: string | null = null;
  private reconnectTimer: number | null = null;
  private pingTimer: number | null = null;
  private onEvent: WsHandler | null = null;
  private closedManually = false;

  connect(playerId: string, handler: WsHandler) {
    this.disconnect();
    this.playerId = playerId;
    this.onEvent = handler;
    this.closedManually = false;
    this.openSocket();
  }

  private openSocket() {
    if (!this.playerId) return;
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${protocol}//${window.location.host}/ws?player_id=${encodeURIComponent(this.playerId)}`;
    const ws = new WebSocket(url);
    this.ws = ws;

    ws.onopen = () => {
      this.onEvent?.("ws:connected", {});
      this.pingTimer = window.setInterval(() => {
        this.send("ping", {});
      }, 25000);
    };

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg?.type) {
          this.onEvent?.(msg.type, msg.payload ?? {});
        }
      } catch {
        // ignore malformed frame
      }
    };

    ws.onclose = () => {
      if (this.pingTimer) {
        window.clearInterval(this.pingTimer);
        this.pingTimer = null;
      }
      this.onEvent?.("ws:disconnected", {});
      if (!this.closedManually && this.playerId) {
        this.reconnectTimer = window.setTimeout(() => this.openSocket(), 2000);
      }
    };
  }

  send(type: string, payload: Record<string, unknown>) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, payload }));
      return true;
    }
    return false;
  }

  disconnect() {
    this.closedManually = true;
    if (this.reconnectTimer) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.pingTimer) {
      window.clearInterval(this.pingTimer);
      this.pingTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}

export const echoWs = new EchoSocketClient();
