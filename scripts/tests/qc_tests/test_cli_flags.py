import unittest
import json
from okx_cli_test import format_output

class TestCLIFlags(unittest.TestCase):
    def test_pretty_flag_formatting(self):
        data = {"test": "data", "nested": {"key": "value"}}
        
        # Without pretty
        out_compact = format_output(data, pretty=False)
        self.assertEqual(out_compact, json.dumps(data, ensure_ascii=False))
        self.assertNotIn("\n", out_compact)
        
        # With pretty
        out_pretty = format_output(data, pretty=True)
        self.assertIn("\n", out_pretty)
        self.assertIn('  "nested": {', out_pretty)
        self.assertEqual(json.loads(out_pretty), data)

if __name__ == "__main__":
    unittest.main()