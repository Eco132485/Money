"""Alpaca paper-only crypto broker adapter. Live endpoints are intentionally impossible."""
from __future__ import annotations

import os
import time
from typing import Dict, Optional

import requests
from .base import OrderResult


class AlpacaPaperBroker:
    BASE_URL = "https://paper-api.alpaca.markets"
    SYMBOLS = {"BTCUSDT": "BTC/USD", "ETHUSDT": "ETH/USD"}

    def __init__(self, api_key: Optional[str] = None, secret_key: Optional[str] = None, session=None, timeout: int = 12):
        self.api_key = api_key or os.getenv("ALPACA_PAPER_API_KEY", "")
        self.secret_key = secret_key or os.getenv("ALPACA_PAPER_SECRET_KEY", "")
        if not self.api_key or not self.secret_key:
            raise RuntimeError("Missing ALPACA_PAPER_API_KEY or ALPACA_PAPER_SECRET_KEY.")
        self.session = session or requests.Session()
        self.timeout = timeout
        self._account: Dict = {}
        self._positions: Dict[str, Dict[str, float]] = {}
        self.refresh()

    def _request(self, method: str, path: str, payload=None):
        response = self.session.request(
            method, self.BASE_URL + path,
            headers={"APCA-API-KEY-ID": self.api_key, "APCA-API-SECRET-KEY": self.secret_key},
            json=payload, timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json() if response.content else {}

    @classmethod
    def _api_symbol(cls, symbol: str) -> str:
        if symbol not in cls.SYMBOLS:
            raise ValueError(f"Unsupported Alpaca paper crypto symbol: {symbol}")
        return cls.SYMBOLS[symbol]

    @staticmethod
    def _portfolio_symbol(symbol: str) -> str:
        return symbol.replace("/", "").replace("USD", "USDT") if symbol.endswith("/USD") else symbol

    def refresh(self):
        account = self._request("GET", "/v2/account")
        if account.get("status") != "ACTIVE" or account.get("account_blocked") or account.get("trading_blocked"):
            raise RuntimeError("Alpaca paper account is not active or trading is blocked; refusing execution.")
        if account.get("crypto_status") not in {"ACTIVE", "ENABLED"}:
            raise RuntimeError("Alpaca crypto trading is not active; refusing execution.")
        self._account = account
        raw_positions = self._request("GET", "/v2/positions")
        positions = {}
        for item in raw_positions:
            raw_symbol = item.get("symbol", "")
            symbol = self._portfolio_symbol(raw_symbol)
            if symbol not in self.SYMBOLS:
                raise RuntimeError(f"Unmanaged asset {raw_symbol} exists in Alpaca paper account; refusing to trade.")
            qty = float(item.get("qty", 0) or 0)
            if qty > 0:
                positions[symbol] = {"qty": qty, "avg_price": float(item.get("avg_entry_price", 0) or 0), "side": "long", "margin": 0.0}
        self._positions = positions
        return self

    @property
    def positions(self):
        return self._positions

    @property
    def cash(self) -> float:
        return float(self._account.get("cash", 0) or 0)

    def position_qty(self, symbol: str) -> float:
        return self._positions.get(symbol, {}).get("qty", 0.0)

    def position_side(self, symbol: str):
        return "long" if symbol in self._positions else None

    def equity(self, prices: Dict[str, float]) -> float:
        return float(self._account.get("equity", 0) or 0)

    def exposure(self, prices: Dict[str, float]) -> float:
        return sum(p["qty"] * prices.get(s, p["avg_price"]) for s, p in self._positions.items())

    def _submit(self, symbol: str, side: str, qty: float, price: float) -> OrderResult:
        if qty <= 0 or price <= 0:
            return OrderResult(False, symbol, side, 0, price, "rejected", "invalid quantity or price")
        payload = {"symbol": self._api_symbol(symbol), "qty": f"{qty:.8f}", "side": side, "type": "market", "time_in_force": "gtc"}
        try:
            order = self._request("POST", "/v2/orders", payload)
            order_id = order.get("id")
            status = str(order.get("status", "new"))
            for _ in range(10):
                if status == "filled":
                    break
                if status in {"rejected", "canceled", "expired"}:
                    return OrderResult(False, symbol, side, 0, price, "rejected", f"Alpaca order {status}")
                if not order_id:
                    break
                time.sleep(0.5)
                order = self._request("GET", f"/v2/orders/{order_id}")
                status = str(order.get("status", status))
            if status == "filled":
                filled_qty = float(order.get("filled_qty", qty) or qty)
                fill_price = float(order.get("filled_avg_price", price) or price)
                self.refresh()
                return OrderResult(True, symbol, side, filled_qty, fill_price, "filled", f"paper order {order_id} filled")
            return OrderResult(False, symbol, side, 0, price, "pending", f"paper order {order_id} accepted; fill not yet confirmed")
        except requests.RequestException as exc:
            return OrderResult(False, symbol, side, 0, price, "rejected", f"Alpaca paper API request failed: {type(exc).__name__}")

    def market_buy(self, symbol: str, quote_amount: float, price: float) -> OrderResult:
        return self._submit(symbol, "buy", float(quote_amount) / float(price), float(price))

    def market_sell(self, symbol: str, qty: float, price: float) -> OrderResult:
        available = self.position_qty(symbol)
        if available <= 0:
            return OrderResult(False, symbol, "sell", 0, price, "rejected", "no Alpaca long position")
        return self._submit(symbol, "sell", min(float(qty), available), float(price))

    def market_short(self, symbol: str, quote_amount: float, price: float) -> OrderResult:
        return OrderResult(False, symbol, "sell", 0, price, "rejected", "Alpaca adapter is long-only; shorting is disabled")

    def market_cover(self, symbol: str, qty: float, price: float) -> OrderResult:
        return OrderResult(False, symbol, "buy", 0, price, "rejected", "Alpaca adapter does not support short positions")

    def account_summary(self) -> Dict[str, str]:
        return {"mode": "paper", "status": str(self._account.get("status", "unknown")),
                "equity": str(self._account.get("equity", "0")), "cash": str(self._account.get("cash", "0")),
                "positions": str(len(self._positions)), "crypto_status": str(self._account.get("crypto_status", "unknown"))}
