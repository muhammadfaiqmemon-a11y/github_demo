"""A desktop calculator with a small, framework-free Tkinter interface."""

from decimal import Decimal, InvalidOperation, getcontext
import math
from typing import Optional

import tkinter as tk
from tkinter import ttk


getcontext().prec = 28


def calculate(left: Decimal, right: Decimal, operator: str) -> Decimal:
    """Perform one supported arithmetic operation."""
    if operator == "+":
        return left + right
    if operator == "-":
        return left - right
    if operator == "×":
        return left * right
    if operator == "÷":
        if right == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return left / right
    if operator == "^":
        return left ** right
    raise ValueError("Invalid operator")


def format_number(value: Decimal) -> str:
    """Format a Decimal for the display without unnecessary trailing zeros."""
    if value == 0:
        return "0"

    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")

    if len(text) > 16:
        text = format(value, ".10g")
    return text


class CalculatorState:
    """The calculator's arithmetic state, independent from the UI."""

    def __init__(self) -> None:
        self.display = "0"
        self.expression = ""
        self.stored: Optional[Decimal] = None
        self.pending_operator: Optional[str] = None
        self.waiting_for_operand = True
        self.error = False
        self.angle_mode = "DEG"

    def clear(self) -> None:
        self.display = "0"
        self.expression = ""
        self.stored = None
        self.pending_operator = None
        self.waiting_for_operand = True
        self.error = False

    def toggle_angle_mode(self) -> None:
        self.angle_mode = "RAD" if self.angle_mode == "DEG" else "DEG"

    def input_constant(self, value: Decimal, label: str) -> None:
        if self.error:
            self.clear()
        self.display = format_number(value)
        self.waiting_for_operand = False
        self.expression = label

    def input_digit(self, digit: str) -> None:
        if self.error:
            self.clear()

        if self.waiting_for_operand:
            self.display = digit
            self.waiting_for_operand = False
        elif len(self.display.replace("-", "").replace(".", "")) < 15:
            self.display = "0" if self.display == "0" else self.display + digit

    def input_decimal(self) -> None:
        if self.error:
            self.clear()
        if self.waiting_for_operand:
            self.display = "0."
            self.waiting_for_operand = False
        elif "." not in self.display:
            self.display += "."

    def choose_operator(self, operator: str) -> None:
        if self.error:
            return

        try:
            current = Decimal(self.display)
        except InvalidOperation:
            self._set_error("Invalid number")
            return

        if self.pending_operator is not None and not self.waiting_for_operand:
            try:
                current = calculate(self.stored, current, self.pending_operator)
            except (ZeroDivisionError, InvalidOperation, OverflowError) as error:
                self._set_error("Cannot divide by zero" if isinstance(error, ZeroDivisionError) else "Math error")
                return
            self.stored = current
            self.display = format_number(current)
        else:
            self.stored = current

        self.pending_operator = operator
        self.waiting_for_operand = True
        self.expression = f"{format_number(self.stored)} {operator}"

    def equals(self) -> None:
        if self.error or self.pending_operator is None or self.stored is None:
            return

        try:
            left = self.stored
            right = Decimal(self.display)
            result = calculate(left, right, self.pending_operator)
            operator = self.pending_operator
            self.expression = f"{format_number(left)} {operator} {format_number(right)} ="
            self.display = format_number(result)
        except (ZeroDivisionError, InvalidOperation, OverflowError) as error:
            self._set_error("Cannot divide by zero" if isinstance(error, ZeroDivisionError) else "Math error")
            return

        self.stored = None
        self.pending_operator = None
        self.waiting_for_operand = True

    def toggle_sign(self) -> None:
        if self.error:
            return
        if self.display != "0":
            self.display = self.display[1:] if self.display.startswith("-") else "-" + self.display

    def percent(self) -> None:
        if self.error:
            return
        try:
            value = Decimal(self.display) / Decimal("100")
            self.display = format_number(value)
        except InvalidOperation:
            self._set_error("Invalid number")

    def apply_scientific(self, function: str) -> None:
        if self.error:
            return

        try:
            value = Decimal(self.display)
            number = float(value)
            if function == "sin":
                result = math.sin(math.radians(number) if self.angle_mode == "DEG" else number)
            elif function == "cos":
                result = math.cos(math.radians(number) if self.angle_mode == "DEG" else number)
            elif function == "tan":
                result = math.tan(math.radians(number) if self.angle_mode == "DEG" else number)
            elif function == "√":
                result = math.sqrt(number)
            elif function == "x²":
                result = number ** 2
            elif function == "1/x":
                if value == 0:
                    raise ZeroDivisionError
                result = 1 / number
            elif function == "ln":
                result = math.log(number)
            elif function == "log":
                result = math.log10(number)
            else:
                raise ValueError(f"Unknown scientific function: {function}")

            result_decimal = Decimal(str(result))
            if not result_decimal.is_finite():
                raise OverflowError
            self.expression = f"{function}({format_number(value)})"
            self.display = format_number(result_decimal)
            self.waiting_for_operand = True
        except (InvalidOperation, ValueError, ZeroDivisionError, OverflowError):
            self._set_error("Math error")

    def backspace(self) -> None:
        if self.error:
            self.clear()
        elif not self.waiting_for_operand:
            self.display = self.display[:-1]
            if not self.display or self.display == "-":
                self.display = "0"
                self.waiting_for_operand = True

    def _set_error(self, message: str) -> None:
        self.display = message
        self.expression = ""
        self.stored = None
        self.pending_operator = None
        self.waiting_for_operand = True
        self.error = True


class CalculatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Calculator")
        self.resizable(False, False)
        self.configure(bg="#161821")

        self.state = CalculatorState()

        style = ttk.Style(self)
        style.theme_use("clam")

        container = tk.Frame(self, bg="#161821", padx=18, pady=18)
        container.grid(row=0, column=0)

        display_frame = tk.Frame(container, bg="#20232f", padx=16, pady=14)
        display_frame.grid(row=0, column=0, columnspan=4, sticky="nsew", pady=(0, 12))

        self.expression_label = tk.Label(
            display_frame,
            text="",
            anchor="e",
            bg="#20232f",
            fg="#9aa0b4",
            font=("Segoe UI", 12),
            height=1,
        )
        self.expression_label.pack(fill="x")

        self.display_label = tk.Label(
            display_frame,
            text="0",
            anchor="e",
            bg="#20232f",
            fg="#f7f8fc",
            font=("Segoe UI", 32, "bold"),
            height=1,
        )
        self.display_label.pack(fill="x")

        buttons = [
            ("DEG", "function", 0, 0),
            ("sin", "scientific", 0, 1),
            ("cos", "scientific", 0, 2),
            ("tan", "scientific", 0, 3),
            ("√", "scientific", 1, 0),
            ("x²", "scientific", 1, 1),
            ("xʸ", "scientific", 1, 2),
            ("1/x", "scientific", 1, 3),
            ("ln", "scientific", 2, 0),
            ("log", "scientific", 2, 1),
            ("π", "scientific", 2, 2),
            ("e", "scientific", 2, 3),
            ("AC", "function", 3, 0),
            ("+/-", "function", 3, 1),
            ("%", "function", 3, 2),
            ("÷", "operator", 3, 3),
            ("7", "number", 4, 0),
            ("8", "number", 4, 1),
            ("9", "number", 4, 2),
            ("×", "operator", 4, 3),
            ("4", "number", 5, 0),
            ("5", "number", 5, 1),
            ("6", "number", 5, 2),
            ("-", "operator", 5, 3),
            ("1", "number", 6, 0),
            ("2", "number", 6, 1),
            ("3", "number", 6, 2),
            ("+", "operator", 6, 3),
            ("0", "number", 7, 0),
            (".", "number", 7, 1),
            ("⌫", "function", 7, 2),
            ("=", "equals", 7, 3),
        ]

        colors = {
            "number": ("#303442", "#f7f8fc"),
            "function": ("#454958", "#f7f8fc"),
            "scientific": ("#343849", "#c5c8ff"),
            "operator": ("#6c63ff", "#ffffff"),
            "equals": ("#ff7a66", "#ffffff"),
        }

        self.angle_mode_button: Optional[tk.Button] = None
        for text, kind, row, column in buttons:
            bg, fg = colors[kind]
            button = tk.Button(
                container,
                text=text,
                width=5,
                height=2,
                bd=0,
                relief="flat",
                bg=bg,
                fg=fg,
                activebackground=("#525766" if kind in ("number", "function") else bg),
                activeforeground=fg,
                font=("Segoe UI", 16, "bold"),
                command=lambda value=text: self.handle_button(value),
                cursor="hand2",
            )
            button.grid(row=row + 1, column=column, padx=5, pady=4, sticky="nsew")
            if text in ("DEG", "RAD"):
                self.angle_mode_button = button

        for column in range(4):
            container.grid_columnconfigure(column, weight=1, uniform="buttons")

        self.bind("<Key>", self.handle_keyboard)

    def handle_button(self, value: str) -> None:
        if value == "DEG" or value == "RAD":
            self.state.toggle_angle_mode()
        elif value == "AC":
            self.state.clear()
        elif value in ("+", "-", "×", "÷"):
            self.state.choose_operator(value)
        elif value == "=":
            self.state.equals()
        elif value == ".":
            self.state.input_decimal()
        elif value == "+/-":
            self.state.toggle_sign()
        elif value == "%":
            self.state.percent()
        elif value in ("sin", "cos", "tan", "√", "x²", "1/x", "ln", "log"):
            self.state.apply_scientific(value)
        elif value == "xʸ":
            self.state.choose_operator("^")
        elif value == "π":
            self.state.input_constant(Decimal(str(math.pi)), "π")
        elif value == "e":
            self.state.input_constant(Decimal(str(math.e)), "e")
        elif value == "⌫":
            self.state.backspace()
        elif value.isdigit():
            self.state.input_digit(value)
        self.update_display()

    def handle_keyboard(self, event: tk.Event) -> None:
        key = event.char
        if key.isdigit():
            self.handle_button(key)
        elif key == ".":
            self.handle_button(".")
        elif key in "+-*/":
            operators = {"+": "+", "-": "-", "*": "×", "/": "÷"}
            self.handle_button(operators[key])
        elif event.keysym in ("Return", "="):
            self.handle_button("=")
        elif event.keysym == "Escape":
            self.handle_button("AC")
        elif event.keysym == "BackSpace":
            self.handle_button("⌫")
        elif key == "%":
            self.handle_button("%")

    def update_display(self) -> None:
        if self.angle_mode_button is not None:
            self.angle_mode_button.configure(text=self.state.angle_mode)
        self.expression_label.configure(text=self.state.expression)
        self.display_label.configure(text=self.state.display)


def main() -> None:
    app = CalculatorApp()
    app.mainloop()


if __name__ == "__main__":
    main()