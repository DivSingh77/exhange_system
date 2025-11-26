from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, MutableSequence

from .entities import Order, OrderSide, Trade


@dataclass
class OrderBookSnapshot:
    bids: List[Dict[str, float]]
    asks: List[Dict[str, float]]


@dataclass
class OrderBook:
    instrument_id: str
    bids: MutableSequence[Order] = field(default_factory=list)
    asks: MutableSequence[Order] = field(default_factory=list)

    def add_order(self, order: Order) -> List[Trade]:
        if order.side == OrderSide.BUY:
            trades = self._match_buy(order)
            if order.remaining_quantity > 0:
                self._insert_order(self.bids, order, reverse=True)
            return trades
        trades = self._match_sell(order)
        if order.remaining_quantity > 0:
            self._insert_order(self.asks, order, reverse=False)
        return trades

    def cancel_order(self, order_id: str) -> bool:
        for book in (self.bids, self.asks):
            for idx, order in enumerate(book):
                if order.order_id == order_id:
                    del book[idx]
                    return True
        return False

    def snapshot(self, depth: int = 5) -> OrderBookSnapshot:
        bid_levels = [
            {"price": order.price, "quantity": order.remaining_quantity}
            for order in self.bids[:depth]
        ]
        ask_levels = [
            {"price": order.price, "quantity": order.remaining_quantity}
            for order in self.asks[:depth]
        ]
        return OrderBookSnapshot(bids=bid_levels, asks=ask_levels)

    def _match_buy(self, incoming: Order) -> List[Trade]:
        trades: List[Trade] = []
        while (
            incoming.remaining_quantity > 0
            and self.asks
            and self.asks[0].price <= incoming.price
        ):
            resting = self.asks[0]
            trades.append(self._execute(incoming, resting, resting.price))
            if resting.remaining_quantity == 0:
                self.asks.pop(0)
        return trades

    def _match_sell(self, incoming: Order) -> List[Trade]:
        trades: List[Trade] = []
        while (
            incoming.remaining_quantity > 0
            and self.bids
            and self.bids[0].price >= incoming.price
        ):
            resting = self.bids[0]
            trades.append(self._execute(incoming, resting, resting.price))
            if resting.remaining_quantity == 0:
                self.bids.pop(0)
        return trades

    @staticmethod
    def _insert_order(book: MutableSequence[Order], order: Order, reverse: bool) -> None:
        index = 0
        while index < len(book):
            cmp = order.price - book[index].price
            if reverse:
                if cmp > 0 or (cmp == 0 and order.timestamp < book[index].timestamp):
                    break
            else:
                if cmp < 0 or (cmp == 0 and order.timestamp < book[index].timestamp):
                    break
            index += 1
        book.insert(index, order)

    @staticmethod
    def _execute(incoming: Order, resting: Order, price: float) -> Trade:
        quantity = min(incoming.remaining_quantity, resting.remaining_quantity)
        incoming.fill(quantity, price)
        resting.fill(quantity, price)
        return Trade(
            trade_id="",
            buy_order_id=incoming.order_id if incoming.side == OrderSide.BUY else resting.order_id,
            sell_order_id=incoming.order_id if incoming.side == OrderSide.SELL else resting.order_id,
            instrument_id=incoming.instrument_id,
            price=price,
            quantity=quantity,
        )

