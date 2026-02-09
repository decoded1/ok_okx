import unittest
import time
from okx_modules.auth import sign_ws_login, get_ws_timestamp
from okx_modules.ws_client import OKXWebSocketManager
from okx_modules.config import OKXConfig

class TestWSAuth(unittest.TestCase):
    def test_ws_signature_generation(self):
        secret = "secret"
        timestamp = "1538054050"
        
        # Expected prehash: 1538054050GET/users/self/verify
        sig = sign_ws_login(secret, timestamp)
        
        self.assertIsInstance(sig, str)
        self.assertGreater(len(sig), 0)
        
        import base64
        try:
            base64.b64decode(sig)
        except Exception:
            self.fail("WS Signature is not valid base64")

    def test_ws_timestamp_format(self):
        ts = get_ws_timestamp()
        # Must be unix epoch seconds as string
        self.assertTrue(ts.isdigit())
        self.assertLess(len(ts), 12) # Should be ~10 chars for current epoch

    def test_ws_manager_init(self):
        config = OKXConfig(api_key="key", secret_key="secret", passphrase="pass")
        mgr = OKXWebSocketManager(config)
        self.assertEqual(len(mgr._connections), 0)
        self.assertEqual(mgr.WS_URLS['private'], "wss://wspap.okx.com:8443/ws/v5/private")

if __name__ == "__main__":
    unittest.main()
