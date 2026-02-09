import unittest
from unittest.mock import MagicMock, patch
from okx_modules.rest_client import OKXRestClient
from okx_modules.instruments import InstrumentCache
from okx_modules.config import OKXConfig

class TestCoreInfra(unittest.TestCase):
    def test_demo_safety_header(self):
        config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        client = OKXRestClient(config)
        self.assertEqual(client.session.headers.get("x-simulated-trading"), "1")

    def test_instrument_cache_logic(self):
        mock_client = MagicMock()
        # Mocking return for /api/v5/public/instruments
        mock_client.get.return_value = [
            {"instId": "BTC-USDT", "instIdCode": "1", "instType": "SPOT"},
            {"instId": "ETH-USDT", "instIdCode": "2", "instType": "SPOT"}
        ]
        
        cache = InstrumentCache(mock_client)
        
        # First call should trigger client.get
        code = cache.get_code("BTC-USDT")
        self.assertEqual(code, "1")
        mock_client.get.assert_called_once()
        
        # Second call for same type should NOT trigger client.get
        code2 = cache.get_code("ETH-USDT")
        self.assertEqual(code2, "2")
        mock_client.get.assert_called_once() # Still once

    def test_instrument_type_guessing(self):
        cache = InstrumentCache(None)
        self.assertEqual(cache._guess_type("BTC-USDT"), "SPOT")
        self.assertEqual(cache._guess_type("BTC-USDT-SWAP"), "SWAP")
        self.assertEqual(cache._guess_type("BTC-USDT-210924"), "FUTURES")

if __name__ == "__main__":
    unittest.main()
