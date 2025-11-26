from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict

from flask import Flask, abort, jsonify, request, send_from_directory

from exchange_system import Exchange, OrderSide

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

app = Flask(__name__, static_folder=str(FRONTEND_DIST), static_url_path="")
exchange = Exchange("Simplified Exchange")


def _error(message: str, status: int = 400):
    response = jsonify({"error": message})
    response.status_code = status
    return response


def _serialize_order(order) -> Dict[str, Any]:
    return {
        "orderId": order.order_id,
        "userId": order.user_id,
        "instrumentId": order.instrument_id,
        "side": order.side.value,
        "price": order.price,
        "quantity": order.quantity,
        "filledQuantity": order.filled_quantity,
        "status": order.status.value,
        "timestamp": order.timestamp.isoformat(),
    }


def _serialize_trade(trade) -> Dict[str, Any]:
    return {
        "tradeId": trade.trade_id,
        "buyOrderId": trade.buy_order_id,
        "sellOrderId": trade.sell_order_id,
        "instrumentId": trade.instrument_id,
        "price": trade.price,
        "quantity": trade.quantity,
        "timestamp": trade.timestamp.isoformat(),
    }


@app.get("/api/snapshot")
def snapshot():
    instruments = [
        {
            "instrumentId": inst.instrument_id,
            "symbol": inst.symbol,
            "tickSize": inst.tick_size,
            "lotSize": inst.lot_size,
        }
        for inst in exchange.list_instruments()
    ]
    accounts = [
        {
            "userId": account.user_id,
            "cash": account.cash,
            "lockedCash": account.locked_cash,
            "positions": account.positions,
            "lockedPositions": account.locked_positions,
        }
        for account in exchange.list_accounts()
    ]
    users = [{"userId": user.user_id, "name": user.name} for user in exchange.list_users()]
    order_books = {
        inst.instrument_id: exchange.get_order_book(inst.instrument_id).__dict__
        for inst in exchange.list_instruments()
    }
    orders = [_serialize_order(order) for order in exchange.list_orders()]
    trades = [_serialize_trade(trade) for trade in exchange.list_trades()]
    return jsonify(
        {
            "users": users,
            "accounts": accounts,
            "instruments": instruments,
            "orderBooks": order_books,
            "orders": orders,
            "trades": trades,
        }
    )


@app.post("/api/users")
def create_user():
    data = request.get_json(force=True)
    try:
        user = exchange.register_user(
            data["userId"], data["name"], float(data.get("initialCash", 0.0))
        )
        return jsonify(asdict(user)), 201
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@app.post("/api/instruments")
def create_instrument():
    data = request.get_json(force=True)
    try:
        instrument = exchange.add_instrument(
            data["instrumentId"],
            data["symbol"],
            float(data.get("tickSize", 0.01)),
            int(data.get("lotSize", 1)),
        )
        return jsonify(
            {
                "instrumentId": instrument.instrument_id,
                "symbol": instrument.symbol,
                "tickSize": instrument.tick_size,
                "lotSize": instrument.lot_size,
            }
        ), 201
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@app.post("/api/accounts/cash")
def deposit_cash():
    data = request.get_json(force=True)
    try:
        exchange.deposit_cash(data["userId"], float(data["amount"]))
        return jsonify({"message": "Cash deposited"})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@app.post("/api/accounts/positions")
def deposit_position():
    data = request.get_json(force=True)
    try:
        exchange.deposit_position(
            data["userId"], data["instrumentId"], int(data["quantity"])
        )
        return jsonify({"message": "Positions updated"})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@app.post("/api/orders")
def place_order():
    data = request.get_json(force=True)
    try:
        order = exchange.place_limit_order(
            data["userId"],
            data["instrumentId"],
            OrderSide[data["side"].upper()],
            int(data["quantity"]),
            float(data["price"]),
        )
        return jsonify(_serialize_order(order)), 201
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@app.post("/api/orders/<order_id>/cancel")
def cancel_order(order_id: str):
    cancelled = exchange.cancel_order(order_id)
    if not cancelled:
        return _error("Order not found or already filled", status=404)
    return jsonify({"message": "Order cancelled"})


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path: str):
    if path.startswith("api/"):
        abort(404)
    if not FRONTEND_DIST.exists():
        return (
            "Frontend build not found. Run `npm install && npm run build` inside the frontend/ directory.",
            501,
        )
    target = FRONTEND_DIST / path
    if path and target.exists():
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, "index.html")


if __name__ == "__main__":
    app.run(debug=True)

