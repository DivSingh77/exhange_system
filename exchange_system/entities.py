from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Optional


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class User:
    user_id: str
    name: str


@dataclass
class Instrument:
    instrument_id: str
    symbol: str
    tick_size: float = 0.01
    lot_size: int = 1

    def validate_price(self, price: float) -> None:
        if price <= 0:
            raise ValueError("Price must be positive")
        fractional = round(price / self.tick_size, 8)
        if abs(fractional - round(fractional)) > 1e-8:
            raise ValueError("Price must align to tick size")

    def validate_quantity(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if quantity % self.lot_size != 0:
            raise ValueError("Quantity must align to lot size")


@dataclass
class Account:
    user_id: str
    cash: float = 0.0
    locked_cash: float = 0.0
    positions: Dict[str, int] = field(default_factory=dict)
    locked_positions: Dict[str, int] = field(default_factory=dict)

    def deposit_cash(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Cannot deposit negative amount")
        self.cash += amount

    @property
    def available_cash(self) -> float:
        return self.cash - self.locked_cash

    def reserve_cash(self, amount: float) -> None:
        if amount > self.available_cash + 1e-9:
            raise ValueError("Insufficient cash to reserve")
        self.locked_cash += amount

    def release_cash(self, amount: float) -> None:
        self.locked_cash = max(0.0, self.locked_cash - amount)

    def add_position(self, instrument_id: str, quantity: int) -> None:
        self.positions[instrument_id] = self.positions.get(instrument_id, 0) + quantity
        if self.positions[instrument_id] == 0:
            self.positions.pop(instrument_id)

    def remove_position(self, instrument_id: str, quantity: int) -> None:
        current = self.positions.get(instrument_id, 0)
        if quantity > current:
            raise ValueError("Cannot remove more than current position")
        new_qty = current - quantity
        if new_qty == 0:
            self.positions.pop(instrument_id, None)
        else:
            self.positions[instrument_id] = new_qty

    def reserve_position(self, instrument_id: str, quantity: int) -> None:
        available = self.positions.get(instrument_id, 0) - self.locked_positions.get(
            instrument_id, 0
        )
        if quantity > available:
            raise ValueError("Insufficient position to reserve")
        self.locked_positions[instrument_id] = (
            self.locked_positions.get(instrument_id, 0) + quantity
        )

    def release_position(self, instrument_id: str, quantity: int) -> None:
        locked = self.locked_positions.get(instrument_id, 0)
        locked = max(0, locked - quantity)
        if locked == 0:
            self.locked_positions.pop(instrument_id, None)
        else:
            self.locked_positions[instrument_id] = locked


@dataclass
class Order:
    order_id: str
    user_id: str
    instrument_id: str
    side: OrderSide
    quantity: int
    price: float
    timestamp: datetime = field(default_factory=utcnow)
    status: OrderStatus = OrderStatus.NEW
    filled_quantity: int = 0
    executed_notional: float = 0.0

    def fill(self, quantity: int, price: float) -> None:
        self.filled_quantity += quantity
        self.executed_notional += price * quantity
        remaining = self.remaining_quantity
        if remaining == 0:
            self.status = OrderStatus.FILLED
        else:
            self.status = OrderStatus.PARTIALLY_FILLED

    @property
    def remaining_quantity(self) -> int:
        return self.quantity - self.filled_quantity


@dataclass
class Trade:
    trade_id: str
    buy_order_id: str
    sell_order_id: str
    instrument_id: str
    price: float
    quantity: int
    timestamp: datetime = field(default_factory=utcnow)


