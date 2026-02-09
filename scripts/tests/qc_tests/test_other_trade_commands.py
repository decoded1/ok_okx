import unittest
from unittest.mock import MagicMock, patch
from okx_modules.commands import recurring, algo
from okx_modules.config import OKXConfig

class TestOtherTradeCommands(unittest.TestCase):
    def setUp(self):
        self.config = OKXConfig(api_key="k", secret_key="s", passphrase="p")
        self.args = MagicMock()
        self.args.raw = False
        self.args.json_body = None

    @patch('okx_modules.commands.recurring.OKXRestClient')
    def test_recurring_place(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.recurring_command = 'place'
        self.args.stgyName = 'dca_test'
        self.args.recurringList = '[{"ccy":"BTC","ratio":"1"}]'
        self.args.period = 'daily'
        self.args.amt = '100'
        self.args.investmentCcy = 'USDT'
        self.args.tdMode = 'cash'
        for attr in ['recurringDay', 'recurringTime', 'timeZone']:
            setattr(self.args, attr, None)
        
        recurring.handle(self.args, self.config)
        expected_body = {
            'stgyName': 'dca_test', 'recurringList': [{"ccy":"BTC","ratio":"1"}],
            'period': 'daily', 'amt': '100', 'investmentCcy': 'USDT', 'tdMode': 'cash'
        }
        mock_client.post.assert_called_with("/api/v5/tradingBot/recurring/order-algo", body=expected_body, raw=False)

    @patch('okx_modules.commands.algo.OKXRestClient')
    def test_algo_place(self, mock_client_cls):
        mock_client = mock_client_cls.return_value
        self.args.algo_command = 'place'
        self.args.instId = 'BTC-USDT'
        self.args.tdMode = 'cash'
        self.args.side = 'buy'
        self.args.ordType = 'trigger'
        self.args.sz = '0.1'
        self.args.triggerPx = '60000'
        self.args.orderPx = '-1'
        for attr in ['posSide', 'tpTriggerPx', 'tpOrdPx', 'slTriggerPx', 'slOrdPx', 'reduceOnly']:
            setattr(self.args, attr, None)

        algo.handle(self.args, self.config)
        expected_body = {
            'instId': 'BTC-USDT', 'tdMode': 'cash', 'side': 'buy', 
            'ordType': 'trigger', 'sz': '0.1', 'triggerPx': '60000', 'orderPx': '-1'
        }
        mock_client.post.assert_called_with("/api/v5/trade/order-algo", body=expected_body, raw=False)

if __name__ == "__main__":
    unittest.main()
