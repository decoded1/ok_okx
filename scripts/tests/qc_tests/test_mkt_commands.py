import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import market
from okx_modules.config import OKXConfig

class TestMarketCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.raw = False

    @patch('okx_modules.commands.market.OKXRestClient')
    def test_market_tickers(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.market_command = 'tickers'
        self.args.instType = 'SPOT'
        
        market.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/market/tickers", instType='SPOT', raw=False)

    @patch('okx_modules.commands.market.OKXRestClient')
    def test_market_ticker(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.market_command = 'ticker'
        self.args.instId = 'BTC-USDT'
        
        market.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/market/ticker", instId='BTC-USDT', raw=False)

    @patch('okx_modules.commands.market.OKXRestClient')
    def test_market_candles(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.market_command = 'candles'
        self.args.instId = 'BTC-USDT'
        self.args.bar = '1H'
        self.args.after = 'timestamp1'
        self.args.before = 'timestamp2'
        self.args.limit = '100'
        
        market.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/market/candles", 
                                          instId='BTC-USDT', bar='1H',
                                          after='timestamp1', before='timestamp2', 
                                          limit='100', raw=False)

    @patch('okx_modules.commands.market.OKXRestClient')
    def test_market_books(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.market_command = 'books'
        self.args.instId = 'BTC-USDT'
        self.args.sz = '10'
        
        market.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/market/books", instId='BTC-USDT', sz='10', raw=False)

if __name__ == "__main__":
    unittest.main()
