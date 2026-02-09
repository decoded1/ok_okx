import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import grid
from okx_modules.config import OKXConfig

class TestGridCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.raw = False
        self.args.json_body = None

    @patch('okx_modules.commands.grid.OKXRestClient')
    def test_grid_place_spot(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.grid_command = 'place'
        self.args.instId = 'BTC-USDT'
        self.args.algoOrdType = 'grid'
        self.args.maxPx = '70000'
        self.args.minPx = '60000'
        self.args.gridNum = '10'
        self.args.runType = '1'
        self.args.quoteSz = '100'
        # Other params None
        for attr in ['baseSz', 'sz', 'direction', 'lever', 'tpTriggerPx', 'slTriggerPx', 'tpRatio', 'slRatio', 'profitSharingRatio']:
            setattr(self.args, attr, None)

        grid.handle(self.args, self.config)
        expected_body = {
            'instId': 'BTC-USDT', 'algoOrdType': 'grid', 'maxPx': '70000', 
            'minPx': '60000', 'gridNum': '10', 'runType': '1', 'quoteSz': '100'
        }
        mock_client.post.assert_called_with("/api/v5/tradingBot/grid/order-algo", body=expected_body, raw=False)

    @patch('okx_modules.commands.grid.OKXRestClient')
    def test_grid_stop(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.grid_command = 'stop'
        self.args.algoId = '123'
        self.args.instId = 'BTC-USDT'
        self.args.algoOrdType = 'grid'
        self.args.stopType = '2'
        
        grid.handle(self.args, self.config)
        # Note: grid stop sends a LIST of dicts
        expected_body = [{'algoId': '123', 'instId': 'BTC-USDT', 'algoOrdType': 'grid', 'stopType': '2'}]
        mock_client.post.assert_called_with("/api/v5/tradingBot/grid/stop-order-algo", body=expected_body, raw=False)

    @patch('okx_modules.commands.grid.OKXRestClient')
    def test_grid_ai_param(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.grid_command = 'ai-param'
        self.args.instId = 'BTC-USDT'
        self.args.algoOrdType = 'grid'
        self.args.direction = None
        self.args.duration = None

        grid.handle(self.args, self.config)
        mock_client.get.assert_called_with("/api/v5/tradingBot/grid/ai-param", 
                                          algoOrdType='grid', instId='BTC-USDT',
                                          direction=None, duration=None, raw=False)

if __name__ == "__main__":
    unittest.main()
