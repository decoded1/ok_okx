import hmac
import hashlib
import base64
import time
from datetime import datetime, timezone


def sign_rest_request(secret_key: str, timestamp: str, method: str,
                      request_path: str, body: str = "") -> str:
    """REST signature: HMAC-SHA256(timestamp + METHOD + path_with_query + body)
    timestamp must be ISO 8601 with milliseconds (e.g., 2020-12-08T09:08:57.715Z)
    """
    prehash = timestamp + method.upper() + request_path + body
    mac = hmac.new(secret_key.encode('utf-8'), prehash.encode('utf-8'), hashlib.sha256)
    return base64.b64encode(mac.digest()).decode('utf-8')


def sign_ws_login(secret_key: str, timestamp: str) -> str:
    """WS login signature: HMAC-SHA256(timestamp + "GET" + "/users/self/verify")
    timestamp must be Unix epoch seconds as string (e.g., "1538054050")
    """
    prehash = timestamp + "GET" + "/users/self/verify"
    mac = hmac.new(secret_key.encode('utf-8'), prehash.encode('utf-8'), hashlib.sha256)
    return base64.b64encode(mac.digest()).decode('utf-8')


def get_rest_timestamp() -> str:
    """ISO 8601 UTC timestamp with milliseconds."""
    now = datetime.now(timezone.utc)
    return now.strftime('%Y-%m-%dT%H:%M:%S.') + f"{now.microsecond // 1000:03d}Z"


def get_ws_timestamp() -> str:
    """Unix epoch seconds as string."""
    return str(int(time.time()))
