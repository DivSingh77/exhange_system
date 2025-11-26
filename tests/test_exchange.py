import unittest

from exchange_system import Exchange, OrderSide


class ExchangeTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.exchange = Exchange("Test Exchange")
        self.exchange.register_user("maker", "Maker", initial_cash=1_000)
        self.exchange.register_user("taker", "Taker", initial_cash=10_000)
        self.instrument = self.exchange.add_instrument("XYZ", "XYZ", tick_size=0.1)
        self.exchange.get_account("maker").add_position("XYZ", 100)

    def test_full_fill_generates_trade(self) -> None:
        sell_order = self.exchange.place_limit_order(
            "maker", "XYZ", OrderSide.SELL, quantity=20, price=50
        )
        buy_order = self.exchange.place_limit_order(
            "taker", "XYZ", OrderSide.BUY, quantity=20, price=55
        )

        self.assertEqual(sell_order.status.value, "FILLED")
        self.assertEqual(buy_order.status.value, "FILLED")

        trades = self.exchange.list_trades()
        self.assertEqual(len(trades), 1)
        trade = trades[0]
        self.assertEqual(trade.price, 50)
        self.assertEqual(trade.quantity, 20)

        taker_account = self.exchange.get_account("taker")
        maker_account = self.exchange.get_account("maker")
        self.assertAlmostEqual(taker_account.cash, 10_000 - 20 * 50)
        self.assertEqual(taker_account.positions["XYZ"], 20)
        self.assertAlmostEqual(maker_account.cash, 1_000 + 20 * 50)
        self.assertEqual(maker_account.positions["XYZ"], 80)

    def test_partial_fill_leaves_resting_order(self) -> None:
        self.exchange.place_limit_order(
            "maker", "XYZ", OrderSide.SELL, quantity=60, price=51
        )
        self.exchange.place_limit_order(
            "taker", "XYZ", OrderSide.BUY, quantity=30, price=55
        )

        book = self.exchange.get_order_book("XYZ")
        self.assertEqual(len(book.asks), 1)
        self.assertEqual(book.asks[0]["quantity"], 30)

    def test_cancel_order_releases_reserves(self) -> None:
        order = self.exchange.place_limit_order(
            "taker", "XYZ", OrderSide.BUY, quantity=10, price=40
        )
        self.exchange.cancel_order(order.order_id)
        account = self.exchange.get_account("taker")
        self.assertAlmostEqual(account.locked_cash, 0.0)


if __name__ == "__main__":
    unittest.main()

