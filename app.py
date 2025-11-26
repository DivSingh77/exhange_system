from exchange_system import Exchange, OrderSide


def main() -> None:
    exchange = Exchange(name="Simplified Exchange")

    exchange.register_user("alice", "Alice", initial_cash=10_000)
    exchange.register_user("bob", "Bob", initial_cash=5_000)

    instrument = exchange.add_instrument("ABC", "ABC", tick_size=0.5, lot_size=1)

    exchange.get_account("bob").add_position(instrument.instrument_id, 100)

    exchange.place_limit_order("alice", "ABC", OrderSide.BUY, quantity=50, price=100)
    exchange.place_limit_order("bob", "ABC", OrderSide.SELL, quantity=20, price=99)
    exchange.place_limit_order("bob", "ABC", OrderSide.SELL, quantity=30, price=101)

    trades = exchange.list_trades()
    print("Executed trades:")
    for trade in trades:
        print(
            f"{trade.trade_id}: {trade.quantity} {trade.instrument_id} @ {trade.price} "
            f"(buy={trade.buy_order_id}, sell={trade.sell_order_id})"
        )

    alice = exchange.get_account("alice")
    bob = exchange.get_account("bob")

    print("\nAccount snapshots:")
    print(f"Alice cash={alice.cash:.2f}, positions={alice.positions}")
    print(f"Bob cash={bob.cash:.2f}, positions={bob.positions}")

    print("\nRemaining book:")
    book = exchange.get_order_book("ABC")
    print("Bids:", book.bids)
    print("Asks:", book.asks)


if __name__ == "__main__":
    main()

