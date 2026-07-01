"""
Thin REST wrapper around the Binance USDT-M Futures API.

Implemented with plain `requests` calls (rather than python-binance) so the
signing logic is transparent and there's one fewer third-party dependency.
Every request/response/error is logged so the log file forms a full audit
trail of what the bot sent and what Binance returned.
"""
import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised for any non-2xx / malformed response from the Binance API,
    and also for network-level failures (wrapped with code=-1)."""

    def __init__(self, status_code: int, code, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message} (HTTP {status_code})")


class BinanceFuturesClient:
    """
    Minimal signed/unsigned request handler for Binance Futures (testnet by default).

    Docs: https://developers.binance.com/docs/derivatives/usds-margined-futures
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("API key and secret are required")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals --------------------------------------------------------

    def _sign(self, params: dict) -> str:
        query = urlencode(params, doseq=True)
        return hmac.new(
            self.api_secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
        ).hexdigest()

    @staticmethod
    def _redact(params: dict) -> dict:
        """Never write the signature to logs (harmless here, but good habit)."""
        redacted = dict(params)
        if "signature" in redacted:
            redacted["signature"] = "***"
        return redacted

    def _request(self, method: str, endpoint: str, params: dict = None, signed: bool = False):
        params = dict(params or {})
        url = f"{self.base_url}{endpoint}"

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params.setdefault("recvWindow", 5000)
            params["signature"] = self._sign(params)

        logger.info("REQUEST %s %s params=%s", method, endpoint, self._redact(params))

        try:
            resp = self.session.request(method, url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR on %s %s: %s", method, endpoint, exc)
            raise BinanceAPIError(status_code=0, code=-1, message=f"Network error: {exc}") from exc

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (HTTP %s): %s", resp.status_code, resp.text[:500])
            raise BinanceAPIError(resp.status_code, -1, "Invalid JSON response from server")

        if resp.status_code != 200:
            code = data.get("code", resp.status_code)
            msg = data.get("msg", "Unknown error")
            logger.error("API ERROR on %s %s -> code=%s msg=%s", method, endpoint, code, msg)
            raise BinanceAPIError(resp.status_code, code, msg)

        logger.info("RESPONSE %s %s -> %s", method, endpoint, data)
        return data

    # -- public (unsigned) endpoints ---------------------------------------

    def get_symbol_price(self, symbol: str) -> dict:
        return self._request("GET", "/fapi/v1/ticker/price", {"symbol": symbol})

    def get_exchange_info(self) -> dict:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def ping(self) -> dict:
        return self._request("GET", "/fapi/v1/ping")

    # -- signed (account/trade) endpoints ----------------------------------

    def place_order(self, **kwargs) -> dict:
        params = {k: v for k, v in kwargs.items() if v is not None}
        return self._request("POST", "/fapi/v1/order", params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "GET", "/fapi/v1/order", {"symbol": symbol, "orderId": order_id}, signed=True
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "DELETE", "/fapi/v1/order", {"symbol": symbol, "orderId": order_id}, signed=True
        )

    def get_account_balance(self) -> dict:
        return self._request("GET", "/fapi/v2/balance", signed=True)
