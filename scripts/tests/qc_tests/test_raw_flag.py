import unittest
from unittest.mock import MagicMock, patch
from okx_modules.rest_client import OKXRestClient
from okx_modules.config import OKXConfig

class TestRawFlag(unittest.TestCase):
    def test_raw_flag_unwrapping(self):
        config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        client = OKXRestClient(config)
        
        # Mocking the actual response from OKX
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "code": "0",
            "msg": "",
            "data": [{"some": "data"}]
        }
        
        with patch.object(client.session, 'request', return_value=mock_resp):
            # Case 1: Default (raw=False)
            data = client.get("/api/v5/test")
            self.assertEqual(data, [{"some": "data"}])
            
            # Case 2: raw=True
            raw_data = client.get("/api/v5/test", raw=True)
            self.assertEqual(raw_data["code"], "0")
            self.assertIn("data", raw_data)

if __name__ == "__main__":
    unittest.main()
