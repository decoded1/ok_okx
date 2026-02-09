import unittest
import os
from unittest.mock import patch
from okx_modules.config import load_config, OKXConfig

class TestCoreConfig(unittest.TestCase):
    @patch.dict(os.environ, {
        "OKX_API_KEY": "test_key",
        "OKX_SECRET_KEY": "test_secret",
        "OKX_PASSPHRASE": "test_pass"
    })
    def test_load_config_success(self):
        # We need to mock 'dotenv' because it's called inside load_config
        with patch('dotenv.load_dotenv'):
            config = load_config()
            self.assertEqual(config.api_key, "test_key")
            self.assertEqual(config.secret_key, "test_secret")
            self.assertEqual(config.passphrase, "test_pass")

    @patch.dict(os.environ, {}, clear=True)
    def test_load_config_missing(self):
        with patch('dotenv.load_dotenv'):
            with patch('sys.exit') as mocked_exit:
                load_config()
                mocked_exit.assert_called_with(1)

if __name__ == "__main__":
    unittest.main()
