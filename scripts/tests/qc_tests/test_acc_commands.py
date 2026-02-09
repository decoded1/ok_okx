import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import account
from okx_modules.config import OKXConfig

class TestAccountCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.raw = False

    @patch('okx_modules.commands.account.OKXRestClient')
    def test_account_config(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.account_command = 'config'
        
        account.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/account/config", raw=False)

    @patch('okx_modules.commands.account.OKXRestClient')
    def test_account_balance(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.account_command = 'balance'
        self.args.ccy = 'BTC'
        
        account.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/account/balance", ccy='BTC', raw=False)

    @patch('okx_modules.commands.account.OKXRestClient')
    def test_account_positions(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.account_command = 'positions'
        self.args.instType = 'SWAP'
        self.args.instId = 'BTC-USDT-SWAP'
        
        account.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/account/positions", 
                                          instType='SWAP', instId='BTC-USDT-SWAP', raw=False)

    @patch('okx_modules.commands.account.OKXRestClient')
    def test_account_instruments(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.account_command = 'instruments'
        self.args.instType = 'SPOT'
        self.args.instId = None
        self.args.instFamily = None
        
        account.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/public/instruments", 
                                          instType='SPOT', instId=None, 
                                          instFamily=None, raw=False)

if __name__ == "__main__":
    unittest.main()
