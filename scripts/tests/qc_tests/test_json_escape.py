import unittest
import json
import argparse
from okx_modules.commands.grid import _build_body

class TestJsonEscapeHatch(unittest.TestCase):
    def test_json_body_override(self):
        # Create a mock args object
        class Args:
            def __init__(self, json_body=None, instId=None, maxPx=None):
                self.json_body = json_body
                self.instId = instId
                self.maxPx = maxPx
        
        # Scenario 1: No JSON body, use flags
        args1 = Args(instId="BTC-USDT", maxPx="70000")
        body1 = _build_body(args1, ['instId', 'maxPx'])
        self.assertEqual(body1["instId"], "BTC-USDT")
        self.assertEqual(body1["maxPx"], "70000")
        
        # Scenario 2: JSON body provided, should override/ignore flags
        json_str = '{"instId": "ETH-USDT", "maxPx": "3000"}'
        args2 = Args(json_body=json_str, instId="BTC-USDT", maxPx="70000")
        body2 = _build_body(args2, ['instId', 'maxPx'])
        self.assertEqual(body2["instId"], "ETH-USDT")
        self.assertEqual(body2["maxPx"], "3000")

if __name__ == "__main__":
    unittest.main()
