"""
Input validation for order parameters.

Kept separate from client.py and orders.py so validation rules can be
unit-tested in isolation and reused anywhere (CLI, future web UI, etc.).
"""
import re

VALID_SIDES = {"BUY", "SELL"}
VALID_TYPES = {"MARKET", "LIMIT", "STOP", "STOP_MARKET"}


class ValidationError(ValueError):
    """Raised when user-supplied order input fails validation."""


def validate_symbol(symbol: str) -> str:
    if not symbol:
        raise ValidationError("Symbol is required")
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{5,20}", symbol):
        raise ValidationError(
            f"Invalid symbol format: '{symbol}' (expected something like 'BTCUSDT')"
        )
    return symbol


def validate_side(side: str) -> str:
    if not side:
        raise ValidationError("Side is required")
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'")
    return side


def validate_order_type(order_type: str) -> str:
    if not order_type:
        raise ValidationError("Order type is required")
    order_type = order_type.strip().upper()
    if order_type not in VALID_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_TYPES)}, got '{order_type}'"
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be numeric, got '{quantity}'")
    if qty <= 0:
        raise ValidationError("Quantity must be greater than 0")
    return qty


def validate_price(price, order_type: str):
    """Price is mandatory for LIMIT / STOP orders, ignored otherwise."""
    if order_type in ("LIMIT", "STOP") and price is None:
        raise ValidationError(f"Price is required for {order_type} orders")
    if price is None:
        return None
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"Price must be numeric, got '{price}'")
    if p <= 0:
        raise ValidationError("Price must be greater than 0")
    return p


def validate_stop_price(stop_price, order_type: str):
    """Stop price is mandatory for STOP / STOP_MARKET orders (bonus order type)."""
    if order_type in ("STOP", "STOP_MARKET") and stop_price is None:
        raise ValidationError(f"Stop price is required for {order_type} orders")
    if stop_price is None:
        return None
    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValidationError(f"Stop price must be numeric, got '{stop_price}'")
    if sp <= 0:
        raise ValidationError("Stop price must be greater than 0")
    return sp
