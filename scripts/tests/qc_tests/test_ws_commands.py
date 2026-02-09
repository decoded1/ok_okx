import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import ws
from okx_modules.config import OKXConfig

class TestWSCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.ws_command = 'subscribe'
        self.args.type = 'public'
        self.args.channel = 'tickers'
        self.args.instId = 'BTC-USDT'
        self.args.instType = None
        self.args.instFamily = None
        self.args.timeout = 1
        self.args.count = 1

    @patch('okx_modules.commands.ws.OKXWebSocketManager')
    def test_ws_subscribe_flow(self, mock_mgr_cls):
        mock_mgr = mock_mgr_cls.return_value
        # Mock subscribe and listen
        mock_mgr.subscribe.return_value = {"event": "subscribe", "arg": {"channel": "tickers"}}
        mock_mgr.listen.return_value = [{"data": "ticker_info"}]
        
        ws.handle(self.args, self.config)
        
        mock_mgr.connect.assert_called_with('public')
        mock_mgr.subscribe.assert_called_with('public', 'tickers', instId='BTC-USDT')
        mock_mgr.listen.assert_called_with('public', timeout=1, count=1)
        mock_mgr.close_all.assert_called()

if __name__ == "__main__":
    unittest.main()
