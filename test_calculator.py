import unittest
from decimal import Decimal

from calculator import CalculatorState, calculate, format_number


class CalculatorTest(unittest.TestCase):
    def test_addition(self):
        self.assertEqual(calculate(Decimal("12"), Decimal("8"), "+"), Decimal("20"))

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            calculate(Decimal("10"), Decimal("0"), "÷")

    def test_chained_calculation(self):
        state = CalculatorState()
        state.input_digit("1")
        state.input_digit("2")
        state.choose_operator("+")
        state.input_digit("8")
        state.equals()
        self.assertEqual(state.display, "20")

    def test_decimal_entry_and_percent(self):
        state = CalculatorState()
        state.input_digit("5")
        state.input_decimal()
        state.input_digit("5")
        state.percent()
        self.assertEqual(state.display, "0.055")

    def test_format_number(self):
        self.assertEqual(format_number(Decimal("12.500")), "12.5")


if __name__ == "__main__":
    unittest.main()
