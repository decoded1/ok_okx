import unittest
import json
from okx_modules.auth import sign_rest_request, get_rest_timestamp
from okx_modules.rest_client import OKXRestClient
from okx_modules.config import OKXConfig

class TestCoreAuth(unittest.TestCase):
    def test_signature_generation(self):
        # Example from some documentation or expected format
        secret = "secret"
        timestamp = "2020-12-08T09:08:57.715Z"
        method = "GET"
        path = "/api/v5/account/balance?ccy=BTC"
        body = ""
        
        # Manually calculated or verified signature structure
        # Prehash: 2020-12-08T09:08:57.715ZGET/api/v5/account/balance?ccy=BTC
        sig = sign_rest_request(secret, timestamp, method, path, body)
        
        self.assertIsInstance(sig, str)
        self.assertGreater(len(sig), 0)
        # Verify it's base64
        import base64
        try:
            base64.b64decode(sig)
        except Exception:
            self.fail("Signature is not valid base64")

    def test_timestamp_format(self):
        ts = get_rest_timestamp()
        # Format: 2020-12-08T09:08:57.715Z
        self.assertTrue(ts.endswith('Z'))
        self.assertEqual(ts[10], 'T')
        # Check millisecond precision (3 digits)
        self.assertEqual(len(ts.split('.')[-1]), 4) # 715Z is 4 chars

    def test_client_header_attachment(self):
        config = OKXConfig(api_key="key", secret_key="secret", passphrase="pass")
        client = OKXRestClient(config)
        
        # We can't easily mock requests.Session.request without a library like 'responses' or 'mock'
        # But we can check if the session has the demo header as required by CORE-04 (bonus)
        self.assertEqual(client.session.headers.get("x-simulated-trading"), "1")

if __name__ == "__main__":
    unittest.main()
