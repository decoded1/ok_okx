import json
import time
import threading
import websocket
from .config import OKXConfig, WS_PRIVATE_URL, WS_BUSINESS_URL, WS_PUBLIC_URL
from .auth import sign_ws_login, get_ws_timestamp


class OKXWSError(Exception):
    pass


class OKXWebSocketManager:
    """Manages dual WS connections: private + business (+ optional public)."""

    WS_URLS = {
        'private': WS_PRIVATE_URL,
        'business': WS_BUSINESS_URL,
        'public': WS_PUBLIC_URL,
    }

    def __init__(self, config: OKXConfig):
        self.config = config
        self._connections = {}
        self._heartbeat_threads = {}
        self._stop_heartbeat = {}

    def connect(self, ws_type: str):
        """Connect to a WebSocket endpoint. Logs in automatically for private/business."""
        url = self.WS_URLS.get(ws_type)
        if not url:
            raise OKXWSError(f"Unknown ws_type: {ws_type}")

        ws = websocket.create_connection(url, timeout=10)
        self._connections[ws_type] = ws

        if ws_type in ('private', 'business'):
            self._login(ws)

        self._start_heartbeat(ws_type)
        return ws

    def _login(self, ws):
        """Send login frame and await confirmation."""
        ts = get_ws_timestamp()
        sign = sign_ws_login(self.config.secret_key, ts)
        login_msg = {
            "op": "login",
            "args": [{
                "apiKey": self.config.api_key,
                "passphrase": self.config.passphrase,
                "timestamp": ts,
                "sign": sign
            }]
        }
        ws.send(json.dumps(login_msg))
        resp = json.loads(ws.recv())
        if resp.get("event") != "login" or resp.get("code") != "0":
            raise OKXWSError(f"Login failed: {resp}")

    def subscribe(self, ws_type: str, channel: str, **kwargs):
        """Subscribe to a channel."""
        ws = self._connections.get(ws_type)
        if not ws:
            ws = self.connect(ws_type)

        sub_args = {"channel": channel}
        sub_args.update({k: v for k, v in kwargs.items() if v is not None})
        sub_msg = {"op": "subscribe", "args": [sub_args]}
        ws.send(json.dumps(sub_msg))

        # Read subscription confirmation
        resp = json.loads(ws.recv())
        if resp.get("event") == "error":
            raise OKXWSError(f"Subscribe failed: {resp}")
        return resp

    def listen(self, ws_type: str, timeout: int = 30, count: int = None):
        """Yield parsed messages. Handles ping/pong internally."""
        ws = self._connections.get(ws_type)
        if not ws:
            raise OKXWSError(f"Not connected to {ws_type}")

        ws.settimeout(timeout)
        received = 0
        start = time.time()

        while True:
            if timeout and (time.time() - start) > timeout:
                break
            try:
                msg = ws.recv()
                if msg == "pong":
                    continue
                data = json.loads(msg)
                # Skip subscription confirmations
                if data.get("event") in ("subscribe", "login"):
                    continue
                yield data
                received += 1
                if count and received >= count:
                    break
            except websocket.WebSocketTimeoutException:
                break
            except Exception:
                break

    def _start_heartbeat(self, ws_type: str):
        """Send ping every 15 seconds in a background thread."""
        self._stop_heartbeat[ws_type] = False

        def heartbeat():
            while not self._stop_heartbeat.get(ws_type, True):
                try:
                    ws = self._connections.get(ws_type)
                    if ws:
                        ws.send("ping")
                except Exception:
                    break
                time.sleep(15)

        t = threading.Thread(target=heartbeat, daemon=True)
        t.start()
        self._heartbeat_threads[ws_type] = t

    def close(self, ws_type: str = None):
        """Close connection(s)."""
        types = [ws_type] if ws_type else list(self._connections.keys())
        for t in types:
            self._stop_heartbeat[t] = True
            ws = self._connections.pop(t, None)
            if ws:
                try:
                    ws.close()
                except Exception:
                    pass

    def close_all(self):
        self.close()
