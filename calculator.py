"""A desktop calculator with a small, framework-free Tkinter interface."""

from decimal import Decimal, InvalidOperation, getcontext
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

    def clear(self) -> None:
        self.display = "0"
        self.expression = ""
        self.stored = None
        self.pending_operator = None
        self.waiting_for_operand = True
        self.error = False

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
            except (ZeroDivisionError, InvalidOperation):
                self._set_error("Cannot divide by zero")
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
        except (ZeroDivisionError, InvalidOperation):
            self._set_error("Cannot divide by zero")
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
            ("AC", "function", 0, 0),
            ("+/-", "function", 0, 1),
            ("%", "function", 0, 2),
            ("÷", "operator", 0, 3),
            ("7", "number", 1, 0),
            ("8", "number", 1, 1),
            ("9", "number", 1, 2),
            ("×", "operator", 1, 3),
            ("4", "number", 2, 0),
            ("5", "number", 2, 1),
            ("6", "number", 2, 2),
            ("-", "operator", 2, 3),
            ("1", "number", 3, 0),
            ("2", "number", 3, 1),
            ("3", "number", 3, 2),
            ("+", "operator", 3, 3),
            ("0", "number", 4, 0),
            (".", "number", 4, 1),
            ("⌫", "function", 4, 2),
            ("=", "equals", 4, 3),
        ]

        colors = {
            "number": ("#303442", "#f7f8fc"),
            "function": ("#454958", "#f7f8fc"),
            "operator": ("#6c63ff", "#ffffff"),
            "equals": ("#ff7a66", "#ffffff"),
        }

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
            button.grid(row=row + 1, column=column, padx=5, pady=5, sticky="nsew")

        for column in range(4):
            container.grid_columnconfigure(column, weight=1, uniform="buttons")

        self.bind("<Key>", self.handle_keyboard)

    def handle_button(self, value: str) -> None:
        if value == "AC":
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
        self.expression_label.configure(text=self.state.expression)
        self.display_label.configure(text=self.state.display)


def main() -> None:
    app = CalculatorApp()
    app.mainloop()


if __name__ == "__main__":
    main()