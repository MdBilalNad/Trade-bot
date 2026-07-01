"""
Order construction and submission logic.

Sits between the CLI (cli.py) and the raw API client (client.py):
validates input, builds the correct parameter set for each order type,
submits it, and returns a structured result the CLI can render.
"""
import logging

from .client import BinanceAPIError, BinanceFuturesClient
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = logging.getLogger("trading_bot.orders")


class OrderManager:
    """Builds and submits validated orders through a BinanceFuturesClient."""

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def build_order_params(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
        stop_price=None,
        time_in_force: str = "GTC",
    ) -> dict:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)

        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        # LIMIT and STOP (stop-limit) orders need a limit price + time-in-force
        if order_type in ("LIMIT", "STOP"):
            params["price"] = price
            params["timeInForce"] = time_in_force
        # STOP and STOP_MARKET (bonus order type) need a trigger price
        if order_type in ("STOP", "STOP_MARKET"):
            params["stopPrice"] = stop_price

        return params

    def place_order(self, **kwargs) -> dict:
        """
        Returns a dict with:
          - "request": the parameters actually sent
          - "success": bool
          - "response": raw API response (on success)
          - "error": error message (on failure)
        Never raises BinanceAPIError -- callers get a structured result instead.
        ValidationError (bad input) IS allowed to propagate, since that's a
        programming/user-input error, not an API/network failure.
        """
        params = self.build_order_params(**kwargs)
        logger.info("Submitting order request: %s", params)
        try:
            response = self.client.place_order(**params)
            logger.info(
                "Order accepted: orderId=%s status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            return {"request": params, "response": response, "success": True}
        except BinanceAPIError as exc:
            logger.error("Order rejected: %s", exc)
            return {"request": params, "error": str(exc), "success": False}
