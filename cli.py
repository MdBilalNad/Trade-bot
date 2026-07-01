#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance USDT-M Futures Testnet).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

Stop-Market order (bonus third order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000

Credentials are read from environment variables BINANCE_API_KEY / BINANCE_API_SECRET
(a .env file is auto-loaded if python-dotenv is installed -- see README.md).
"""
import argparse
import os
import sys

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; env vars can be set any other way

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import ValidationError

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_MARKET orders on Binance Futures Testnet"
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument(
        "--type", required=True, dest="order_type", help="MARKET, LIMIT, STOP, or STOP_MARKET"
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", default=None, help="Required for LIMIT / STOP orders")
    parser.add_argument(
        "--stop-price", default=None, dest="stop_price", help="Required for STOP / STOP_MARKET orders"
    )
    parser.add_argument(
        "--time-in-force", default="GTC", dest="time_in_force", help="GTC / IOC / FOK (default: GTC)"
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_BASE_URL", DEFAULT_BASE_URL),
        help="API base URL (defaults to the Futures testnet)",
    )
    return parser.parse_args()


def print_summary(title: str, data: dict) -> None:
    print(f"\n--- {title} ---")
    for key, value in data.items():
        print(f"{key:>15}: {value}")


def main():
    logger = setup_logging()
    args = parse_args()

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        print(
            "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set as environment "
            "variables (or in a .env file). See README.md for setup steps."
        )
        sys.exit(1)

    try:
        client = BinanceFuturesClient(api_key, api_secret, base_url=args.base_url)
        manager = OrderManager(client)
        result = manager.place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\nInvalid input: {exc}")
        sys.exit(1)
    except ValueError as exc:
        # e.g. missing client credentials at construction time
        logger.error("Configuration error: %s", exc)
        print(f"\nConfiguration error: {exc}")
        sys.exit(1)

    print_summary("Order Request", result["request"])

    if result["success"]:
        resp = result["response"]
        print_summary(
            "Order Response",
            {
                "orderId": resp.get("orderId"),
                "status": resp.get("status"),
                "executedQty": resp.get("executedQty"),
                "avgPrice": resp.get("avgPrice", "N/A"),
                "origQty": resp.get("origQty"),
            },
        )
        print("\n✅ Order placed successfully. See logs/trading_bot.log for full detail.\n")
    else:
        print(f"\n❌ Order failed: {result['error']}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
