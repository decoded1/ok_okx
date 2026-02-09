import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import signal
from okx_modules.config import OKXConfig

class TestSignalCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.raw = False
        self.args.json_body = None

    @patch('okx_modules.commands.signal.OKXRestClient')
    def test_signal_create_signal(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.signal_command = 'create-signal'
        self.args.signalChanName = 'test_signal'
        self.args.signalChanDesc = 'test_desc'
        
        signal.handle(self.args, self.config)
        mock_client.post.assert_called_with("/api/v5/tradingBot/signal/create-signal", 
                                          body={'signalChanName': 'test_signal', 'signalChanDesc': 'test_desc'}, 
                                          raw=False)

    @patch('okx_modules.commands.signal.OKXRestClient')
    def test_signal_place_sub_order(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.signal_command = 'place-sub-order'
        self.args.algoId = 'algo123'
        self.args.instId = 'BTC-USDT-SWAP'
        self.args.side = 'buy'
        self.args.ordType = 'market'
        self.args.sz = '1'
        self.args.px = None
        self.args.reduceOnly = None
        
        signal.handle(self.args, self.config)
        expected_body = {
            'algoId': 'algo123', 'instId': 'BTC-USDT-SWAP', 'side': 'buy', 
            'ordType': 'market', 'sz': '1'
        }
        mock_client.post.assert_called_with("/api/v5/tradingBot/signal/sub-order", body=expected_body, raw=False)

if __name__ == "__main__":
    unittest.main()
