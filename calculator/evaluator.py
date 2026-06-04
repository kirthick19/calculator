"""Safe math expression evaluation.

Pure-logic module with no UI dependencies. Parses expressions using Python's
`ast` module and walks the tree, allowing only a whitelist of binary/unary
operators and unary math functions. User input can never execute arbitrary
Python.
"""
from __future__ import annotations

import ast
import math
import operator as op
from typing import Callable

__all__ = [
    "CalcError",
    "evaluate",
    "preprocess",
    "evaluate_expression",
    "format_result",
]


class CalcError(Exception):
    """Raised on malformed, unsupported, or non-finite expressions."""


_BIN_OPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod,
    ast.Pow: op.pow,
}

_UNARY_OPS: dict[type, Callable[[float], float]] = {
    ast.UAdd: lambda x: +x,
    ast.USub: lambda x: -x,
}

_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "ln": math.log,
    "sqrt": math.sqrt,
    "abs": abs,
}

_CONSTANTS: dict[str, float] = {"π": math.pi, "e": math.e, "pi": math.pi}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalcError("invalid number")
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise CalcError("unsupported function")
        if node.keywords:
            raise CalcError("keyword arguments not allowed")
        if len(node.args) != 1:
            raise CalcError("functions take exactly one argument")
        return _FUNCTIONS[node.func.id](_eval(node.args[0]))
    raise CalcError("unsupported expression")


def evaluate(expr: str) -> float:
    """Safely evaluate a Python-syntax math expression."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise CalcError(f"syntax error: {e.msg}") from e
    try:
        result = _eval(tree)
    except ZeroDivisionError as e:
        raise CalcError("division by zero") from e
    if not math.isfinite(result):
        raise CalcError("result is not finite")
    return result


_PASS_THROUGH = set("0123456789.()+-*/%^ ")
_SYMBOL_MAP = {"×": "*", "÷": "/", "−": "-", "²": "**2", "^": "**"}


def preprocess(expr: str) -> str:
    """Translate display-friendly symbols into parser-compatible tokens."""
    out: list[str] = []
    i, n = 0, len(expr)
    while i < n:
        ch = expr[i]
        if ch in _SYMBOL_MAP:
            out.append(_SYMBOL_MAP[ch])
            i += 1
            continue
        if ch == "π":
            out.append(str(math.pi))
            i += 1
            continue
        if ch in _PASS_THROUGH:
            out.append(ch)
            i += 1
            continue
        if ch.isalpha():
            j = i
            while j < n and (expr[j].isalnum() or expr[j] == "_"):
                j += 1
            word = expr[i:j]
            if j < n and expr[j] == "(" and word in _FUNCTIONS:
                out.append(word + "(")
                i = j + 1
                continue
            if word in _CONSTANTS:
                out.append(str(_CONSTANTS[word]))
                i = j
                continue
            raise CalcError(f"unknown symbol: {word}")
        raise CalcError(f"unsupported character: {ch!r}")
    return "".join(out)


def evaluate_expression(expr: str) -> float:
    """High-level helper: preprocess display symbols, then evaluate."""
    return evaluate(preprocess(expr))


def format_result(value: float) -> str:
    """Format a numeric result for display."""
    if value == int(value) and abs(value) < 1e16:
        return str(int(value))
    return f"{value:.10g}"
