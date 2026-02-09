import unittest
from unittest.mock import MagicMock, patch
import sys
import cx_cli_test as cx

class TestChromeCDP(unittest.TestCase):
    def test_chrome_path_retrieval(self):
        path = cx.get_chrome_path()
        if sys.platform == 'darwin':
            # Check for common Darwin paths if path is found
            if path:
                self.assertIn('Google Chrome', path)

    def test_builtin_helpers_existence(self):
        self.assertIn('page-info', cx.HELPERS)
        self.assertIn('blueprint', cx.HELPERS)
        self.assertIn('act', cx.HELPERS)

    @patch('requests.get')
    def test_debug_port_check(self, mock_get):
        mock_get.return_value.status_code = 200
        self.assertTrue(cx.is_debug_port_available())
        
        mock_get.side_effect = Exception("Connection refused")
        self.assertFalse(cx.is_debug_port_available())

if __name__ == "__main__":
    unittest.main()