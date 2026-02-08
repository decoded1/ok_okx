import json
import time
import requests
from urllib.parse import urlencode
from .config import OKXConfig, DEMO_HEADER
from .auth import sign_rest_request, get_rest_timestamp


class OKXAPIError(Exception):
    """Raised when the API returns code != "0"."""
    def __init__(self, code: str, msg: str, data: list = None):
        self.code = code
        self.msg = msg
        self.data = data or []
        super().__init__(f"OKX API Error {code}: {msg}")

    def to_dict(self):
        return {"error": True, "code": self.code, "msg": self.msg, "data": self.data}


class OKXRestClient:
    def __init__(self, config: OKXConfig):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(DEMO_HEADER)
        self._last_request = {}

    def request(self, method: str, path: str,
                params: dict = None, body=None, raw: bool = False) -> dict:
        """Execute a signed REST request. Returns parsed data or full response."""
        if method == "GET" and params:
            filtered = {k: v for k, v in params.items() if v is not None}
            if filtered:
                query = urlencode(filtered)
                request_path = f"{path}?{query}"
            else:
                request_path = path
        else:
            request_path = path

        if body is not None:
            body_str = json.dumps(body)
        else:
            body_str = ""

        timestamp = get_rest_timestamp()
        sign = sign_rest_request(self.config.secret_key, timestamp,
                                 method, request_path, body_str)

        headers = {
            "OK-ACCESS-KEY": self.config.api_key,
            "OK-ACCESS-SIGN": sign,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.config.passphrase,
            "Content-Type": "application/json",
        }

        url = self.config.base_url + request_path
        resp = self.session.request(method, url, headers=headers,
                                    data=body_str if body_str else None,
                                    timeout=10)
        data = resp.json()

        if raw:
            return data

        if data.get("code") != "0":
            raise OKXAPIError(data.get("code", "?"), data.get("msg", ""),
                              data.get("data", []))
        return data.get("data", [])

    def get(self, path: str, raw: bool = False, **params):
        return self.request("GET", path, params=params, raw=raw)

    def post(self, path: str, body=None, raw: bool = False, **kwargs):
        if body is None:
            body = {k: v for k, v in kwargs.items() if v is not None}
        return self.request("POST", path, body=body, raw=raw)
