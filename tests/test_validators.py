"""Unit tests for bot/validators.py. Run with: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)


class TestValidators(unittest.TestCase):
    def test_symbol_valid(self):
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")

    def test_symbol_invalid(self):
        with self.assertRaises(ValidationError):
            validate_symbol("BT")

    def test_side_valid(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("SELL"), "SELL")

    def test_side_invalid(self):
        with self.assertRaises(ValidationError):
            validate_side("HOLD")

    def test_order_type_valid(self):
        self.assertEqual(validate_order_type("market"), "MARKET")

    def test_order_type_invalid(self):
        with self.assertRaises(ValidationError):
            validate_order_type("TWAP")

    def test_quantity_valid(self):
        self.assertEqual(validate_quantity("0.01"), 0.01)

    def test_quantity_zero_or_negative(self):
        with self.assertRaises(ValidationError):
            validate_quantity("0")
        with self.assertRaises(ValidationError):
            validate_quantity("-1")

    def test_quantity_non_numeric(self):
        with self.assertRaises(ValidationError):
            validate_quantity("abc")

    def test_price_required_for_limit(self):
        with self.assertRaises(ValidationError):
            validate_price(None, "LIMIT")
        self.assertEqual(validate_price("100", "LIMIT"), 100.0)

    def test_price_ignored_for_market(self):
        self.assertIsNone(validate_price(None, "MARKET"))

    def test_stop_price_required_for_stop_market(self):
        with self.assertRaises(ValidationError):
            validate_stop_price(None, "STOP_MARKET")
        self.assertEqual(validate_stop_price("58000", "STOP_MARKET"), 58000.0)


if __name__ == "__main__":
    unittest.main()
