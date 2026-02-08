import os
import sys
from dataclasses import dataclass
from pathlib import Path

REST_BASE_URL = "https://app.okx.com"
WS_PRIVATE_URL = "wss://wspap.okx.com:8443/ws/v5/private"
WS_BUSINESS_URL = "wss://wspap.okx.com:8443/ws/v5/business"
WS_PUBLIC_URL = "wss://wspap.okx.com:8443/ws/v5/public"

DEMO_HEADER = {"x-simulated-trading": "1"}


@dataclass
class OKXConfig:
    api_key: str
    secret_key: str
    passphrase: str
    base_url: str = REST_BASE_URL


def load_config() -> OKXConfig:
    """Load credentials from .env file. Dies loudly if missing."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("Error: python-dotenv not installed. Run: pip install python-dotenv", file=sys.stderr)
        sys.exit(1)

    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)

    api_key = os.environ.get('OKX_API_KEY')
    secret_key = os.environ.get('OKX_SECRET_KEY')
    passphrase = os.environ.get('OKX_PASSPHRASE')

    if not all([api_key, secret_key, passphrase]):
        missing = [k for k, v in [('OKX_API_KEY', api_key), ('OKX_SECRET_KEY', secret_key),
                                   ('OKX_PASSPHRASE', passphrase)] if not v]
        print(f"Error: Missing credentials in .env: {', '.join(missing)}", file=sys.stderr)
        print(f"Expected .env at: {env_path}", file=sys.stderr)
        sys.exit(1)

    return OKXConfig(api_key=api_key, secret_key=secret_key, passphrase=passphrase)
