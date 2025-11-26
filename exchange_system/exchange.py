from __future__ import annotations

from dataclasses import dataclass, field
from itertools import count
from typing import Dict, List

from .entities import (Account, Instrument, Order, OrderSide, OrderStatus,
                       Trade, User)
from .order_book import OrderBook


@dataclass
class Exchange:
    name: str
    _users: Dict[str, User] = field(default_factory=dict)
    _accounts: Dict[str, Account] = field(default_factory=dict)
    _instruments: Dict[str, Instrument] = field(default_factory=dict)
    _order_books: Dict[str, OrderBook] = field(default_factory=dict)
    _orders: Dict[str, Order] = field(default_factory=dict)
    _trades: List[Trade] = field(default_factory=list)
    _order_id_seq: count = field(default_factory=lambda: count(1))
    _trade_id_seq: count = field(default_factory=lambda: count(1))

    def register_user(self, user_id: str, name: str, initial_cash: float = 0.0) -> User:
        if user_id in self._users:
            raise ValueError("User already registered")
        user = User(user_id=user_id, name=name)
        self._users[user_id] = user
        account = Account(user_id=user_id, cash=initial_cash)
        self._accounts[user_id] = account
        return user

    def add_instrument(
        self, instrument_id: str, symbol: str, tick_size: float = 0.01, lot_size: int = 1
    ) -> Instrument:
        if instrument_id in self._instruments:
            raise ValueError("Instrument already exists")
        instrument = Instrument(
            instrument_id=instrument_id,
            symbol=symbol,
            tick_size=tick_size,
            lot_size=lot_size,
        )
        self._instruments[instrument_id] = instrument
        self._order_books[instrument_id] = OrderBook(instrument_id=instrument_id)
        return instrument

    def deposit_cash(self, user_id: str, amount: float) -> None:
        self._accounts[user_id].deposit_cash(amount)

    def place_limit_order(
        self, user_id: str, instrument_id: str, side: OrderSide, quantity: int, price: float
    ) -> Order:
        self._validate_user_and_instrument(user_id, instrument_id)
        instrument = self._instruments[instrument_id]
        instrument.validate_price(price)
        instrument.validate_quantity(quantity)

        order_id = f"ORD-{next(self._order_id_seq)}"
        order = Order(
            order_id=order_id,
            user_id=user_id,
            instrument_id=instrument_id,
            side=side,
            quantity=quantity,
            price=price,
        )

        account = self._accounts[user_id]
        notional = price * quantity
        if side == OrderSide.BUY:
            account.reserve_cash(notional)
        else:
            account.reserve_position(instrument_id, quantity)

        self._orders[order_id] = order
        trades = self._order_books[instrument_id].add_order(order)
        if trades:
            self._finalize_trades(trades)
        if order.status == OrderStatus.FILLED:
            self._release_unused_reserves(order, price)
        return order

    def cancel_order(self, order_id: str) -> bool:
        order = self._orders.get(order_id)
        if not order or order.status == OrderStatus.FILLED:
            return False
        cancelled = self._order_books[order.instrument_id].cancel_order(order_id)
        if cancelled:
            order.status = OrderStatus.CANCELLED
            self._release_unused_reserves(order, order.price)
        return cancelled

    def get_order_book(self, instrument_id: str):
        return self._order_books[instrument_id].snapshot()

    def list_trades(self) -> List[Trade]:
        return list(self._trades)

    def get_account(self, user_id: str) -> Account:
        return self._accounts[user_id]

    def list_accounts(self) -> List[Account]:
        return list(self._accounts.values())

    def list_users(self) -> List[User]:
        return list(self._users.values())

    def list_instruments(self) -> List[Instrument]:
        return list(self._instruments.values())

    def list_orders(self, status: OrderStatus | None = None) -> List[Order]:
        orders = list(self._orders.values())
        if status is None:
            return orders
        return [order for order in orders if order.status == status]

    def deposit_position(self, user_id: str, instrument_id: str, quantity: int) -> None:
        self._validate_user_and_instrument(user_id, instrument_id)
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self._accounts[user_id].add_position(instrument_id, quantity)

    def _validate_user_and_instrument(self, user_id: str, instrument_id: str) -> None:
        if user_id not in self._users:
            raise ValueError("Unknown user")
        if instrument_id not in self._instruments:
            raise ValueError("Unknown instrument")

    def _finalize_trades(self, trades: List[Trade]) -> None:
        for trade in trades:
            trade_id = f"TRD-{next(self._trade_id_seq)}"
            trade.trade_id = trade_id
            buy_order = self._orders[trade.buy_order_id]
            sell_order = self._orders[trade.sell_order_id]
            buy_account = self._accounts[buy_order.user_id]
            sell_account = self._accounts[sell_order.user_id]
            notional = trade.price * trade.quantity

            buy_account.release_cash(notional)
            buy_account.cash -= notional
            buy_account.add_position(trade.instrument_id, trade.quantity)

            sell_account.release_position(trade.instrument_id, trade.quantity)
            sell_account.remove_position(trade.instrument_id, trade.quantity)
            sell_account.cash += notional
            self._trades.append(trade)

    def _release_unused_reserves(self, order: Order, limit_price: float) -> None:
        account = self._accounts[order.user_id]
        if order.side == OrderSide.BUY:
            total_reserved = order.quantity * limit_price
            account.release_cash(max(0.0, total_reserved - order.executed_notional))
        elif order.side == OrderSide.SELL:
            account.release_position(order.instrument_id, order.remaining_quantity)

