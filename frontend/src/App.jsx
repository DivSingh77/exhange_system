import { useCallback, useEffect, useMemo, useState } from "react";
import "./App.css";

const numberFields = ["initialCash", "tickSize", "lotSize", "amount", "quantity", "price"];

const toNumberIfNeeded = (key, value) =>
  numberFields.includes(key) ? Number(value || 0) : value;

function App() {
  const [snapshot, setSnapshot] = useState(null);
  const [bookInstrument, setBookInstrument] = useState("");
  const [orderInstrument, setOrderInstrument] = useState("");
  const [toast, setToast] = useState(null);
  const [isBusy, setIsBusy] = useState(false);

  const showToast = useCallback((message, tone = "success") => {
    setToast({ message, tone });
    const timer = setTimeout(() => setToast(null), 2600);
    return () => clearTimeout(timer);
  }, []);

  const fetchSnapshot = useCallback(async () => {
    const response = await fetch("/api/snapshot");
    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.error || "Unable to load exchange snapshot");
    }
    const data = await response.json();
    setSnapshot(data);
    if (!bookInstrument && data.instruments?.length) {
      setBookInstrument(data.instruments[0].instrumentId);
    }
    if (!orderInstrument && data.instruments?.length) {
      setOrderInstrument(data.instruments[0].instrumentId);
    }
  }, [bookInstrument, orderInstrument]);

  useEffect(() => {
    let isMounted = true;
    const load = async () => {
      try {
        await fetchSnapshot();
      } catch (error) {
        if (isMounted) {
          console.error(error);
          showToast(error.message, "error");
        }
      }
    };
    load();
    const interval = setInterval(load, 5000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [fetchSnapshot, showToast]);

  const submitRequest = useCallback(
    async (endpoint, payload, successMessage) => {
      setIsBusy(true);
      try {
        const response = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: payload ? JSON.stringify(payload) : null,
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) {
          throw new Error(body.error || "Request failed");
        }
        showToast(successMessage || "Success");
        await fetchSnapshot();
        return body;
      } catch (error) {
        console.error(error);
        showToast(error.message, "error");
        throw error;
      } finally {
        setIsBusy(false);
      }
    },
    [fetchSnapshot, showToast],
  );

  const createSubmitHandler = useCallback(
    (endpoint, transform, successMessage) =>
      async (event) => {
        event.preventDefault();
        const entries = Object.fromEntries(new FormData(event.currentTarget).entries());
        const payload = Object.fromEntries(
          Object.entries(entries).map(([key, value]) => [key, toNumberIfNeeded(key, value)]),
        );
        const finalPayload = transform ? transform(payload) : payload;
        await submitRequest(endpoint, finalPayload, successMessage);
        event.currentTarget.reset();
      },
    [submitRequest],
  );

  const handleCancelOrder = useCallback(
    async (orderId) => {
      await submitRequest(`/api/orders/${orderId}/cancel`, null, `Order ${orderId} cancelled`);
    },
    [submitRequest],
  );

  const accounts = snapshot?.accounts ?? [];
  const instruments = snapshot?.instruments ?? [];
  const users = snapshot?.users ?? [];
  const trades = snapshot?.trades ?? [];
  const orderBooks = snapshot?.orderBooks ?? {};
  const orders = useMemo(
    () =>
      (snapshot?.orders ?? []).filter(
        (order) => order.status !== "FILLED" && order.status !== "CANCELLED",
      ),
    [snapshot],
  );

  const selectedBook = orderBooks[bookInstrument] ?? { bids: [], asks: [] };

  const formatPositions = (positions = {}) => {
    const entries = Object.entries(positions);
    if (!entries.length) return "—";
    return entries.map(([symbol, qty]) => `${symbol}: ${qty}`).join(", ");
  };

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Simplified Exchange</p>
          <h1>Build, fund, and trade in one dashboard</h1>
          <p>
            Register users, seed instruments, manage balances, and execute limit orders with live
            feedback from the matching engine.
          </p>
          <div className="hero-actions">
            <button className="primary" onClick={fetchSnapshot}>
              Refresh Snapshot
            </button>
            <span className="hint">
              Auto refresh every 5s {isBusy && <span className="loading-dot" />}
            </span>
          </div>
        </div>
      </header>

      <main>
        <section className="panel-grid">
          <div className="panel">
            <h2>Register User</h2>
            <p>Create a trading identity with optional initial cash.</p>
            <form onSubmit={createSubmitHandler("/api/users", undefined, "User registered!")}>
              <label>
                User ID
                <input name="userId" placeholder="alice" required />
              </label>
              <label>
                Name
                <input name="name" placeholder="Alice Smith" required />
              </label>
              <label>
                Initial Cash
                <input name="initialCash" type="number" step="0.01" min="0" placeholder="0" />
              </label>
              <button type="submit" disabled={isBusy}>
                Create User
              </button>
            </form>
          </div>

          <div className="panel">
            <h2>Add Instrument</h2>
            <p>Define what can be traded, including tick and lot constraints.</p>
            <form
              onSubmit={createSubmitHandler(
                "/api/instruments",
                undefined,
                "Instrument added!",
              )}
            >
              <label>
                Instrument ID
                <input name="instrumentId" placeholder="ABC" required />
              </label>
              <label>
                Symbol
                <input name="symbol" placeholder="ABC" required />
              </label>
              <div className="two-col">
                <label>
                  Tick Size
                  <input
                    name="tickSize"
                    type="number"
                    step="0.01"
                    min="0.01"
                    placeholder="0.01"
                    required
                  />
                </label>
                <label>
                  Lot Size
                  <input name="lotSize" type="number" min="1" placeholder="1" required />
                </label>
              </div>
              <button type="submit" disabled={isBusy}>
                Create Instrument
              </button>
            </form>
          </div>

          <div className="panel">
            <h2>Deposit Cash</h2>
            <p>Top up a user account to fund purchases.</p>
            <form
              onSubmit={createSubmitHandler(
                "/api/accounts/cash",
                undefined,
                "Cash deposited!",
              )}
            >
              <label>
                User
                <select name="userId" required disabled={!users.length}>
                  <option value="">Select user</option>
                  {users.map((user) => (
                    <option key={user.userId} value={user.userId}>
                      {user.name} ({user.userId})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Amount
                <input name="amount" type="number" step="0.01" min="0.01" required />
              </label>
              <button type="submit" disabled={!users.length || isBusy}>
                Deposit
              </button>
            </form>
          </div>

          <div className="panel">
            <h2>Deposit Positions</h2>
            <p>Bootstrap inventory for makers by crediting positions.</p>
            <form
              onSubmit={createSubmitHandler(
                "/api/accounts/positions",
                undefined,
                "Position updated!",
              )}
            >
              <label>
                User
                <select name="userId" required disabled={!users.length}>
                  <option value="">Select user</option>
                  {users.map((user) => (
                    <option key={user.userId} value={user.userId}>
                      {user.name} ({user.userId})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Instrument
                <select name="instrumentId" required disabled={!instruments.length}>
                  <option value="">Select instrument</option>
                  {instruments.map((instrument) => (
                    <option key={instrument.instrumentId} value={instrument.instrumentId}>
                      {instrument.symbol} ({instrument.instrumentId})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Quantity
                <input name="quantity" type="number" min="1" required />
              </label>
              <button type="submit" disabled={!users.length || !instruments.length || isBusy}>
                Update Positions
              </button>
            </form>
          </div>
        </section>

        <section className="panel wide">
          <div className="panel-header">
            <div>
              <h2>Place Limit Order</h2>
              <p>Orders lock cash or inventory until filled or cancelled.</p>
            </div>
            <span className="hint">
              {isBusy ? "Submitting…" : snapshot ? "Snapshot live" : "Loading…"}
            </span>
          </div>
          <form
            className="order-form"
            onSubmit={createSubmitHandler("/api/orders", undefined, "Order placed!")}
          >
            <label>
              User
              <select name="userId" required disabled={!users.length}>
                <option value="">Select user</option>
                {users.map((user) => (
                  <option key={user.userId} value={user.userId}>
                    {user.name} ({user.userId})
                  </option>
                ))}
              </select>
            </label>
            <label>
              Instrument
              <select
                name="instrumentId"
                value={orderInstrument}
                onChange={(event) => setOrderInstrument(event.target.value)}
                required
                disabled={!instruments.length}
              >
                <option value="">Select instrument</option>
                {instruments.map((instrument) => (
                  <option key={instrument.instrumentId} value={instrument.instrumentId}>
                    {instrument.symbol} ({instrument.instrumentId})
                  </option>
                ))}
              </select>
            </label>
            <label>
              Side
              <select name="side">
                <option value="BUY">Buy</option>
                <option value="SELL">Sell</option>
              </select>
            </label>
            <label>
              Quantity
              <input name="quantity" type="number" min="1" required />
            </label>
            <label>
              Price
              <input name="price" type="number" step="0.01" min="0.01" required />
            </label>
            <button type="submit" className="primary" disabled={!users.length || !instruments.length || isBusy}>
              Submit Order
            </button>
          </form>
        </section>

        <section className="panel wide data-grid">
          <div>
            <div className="panel-header">
              <h2>Accounts</h2>
              <p>Cash, reserves, and net positions.</p>
            </div>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Cash</th>
                    <th>Locked Cash</th>
                    <th>Positions</th>
                  </tr>
                </thead>
                <tbody>
                  {accounts.length === 0 && (
                    <tr>
                      <td colSpan="4" className="empty">
                        No accounts yet.
                      </td>
                    </tr>
                  )}
                  {accounts.map((account) => (
                    <tr key={account.userId}>
                      <td>{account.userId}</td>
                      <td>${account.cash.toFixed(2)}</td>
                      <td>${account.lockedCash.toFixed(2)}</td>
                      <td>{formatPositions(account.positions)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div>
            <div className="panel-header">
              <h2>Trades</h2>
              <p>Newest trades appear first.</p>
            </div>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Instrument</th>
                    <th>Qty</th>
                    <th>Price</th>
                  </tr>
                </thead>
                <tbody>
                  {trades.length === 0 && (
                    <tr>
                      <td colSpan="4" className="empty">
                        No trades yet.
                      </td>
                    </tr>
                  )}
                  {[...trades].reverse().map((trade) => (
                    <tr key={trade.tradeId}>
                      <td>{trade.tradeId}</td>
                      <td>{trade.instrumentId}</td>
                      <td>{trade.quantity}</td>
                      <td>${trade.price.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section className="panel wide data-grid">
          <div>
            <div className="panel-header">
              <div>
                <h2>Order Book</h2>
                <p>Price-time priority depth snapshot.</p>
              </div>
              <select
                value={bookInstrument}
                onChange={(event) => setBookInstrument(event.target.value)}
                disabled={!instruments.length}
              >
                {instruments.map((instrument) => (
                  <option key={instrument.instrumentId} value={instrument.instrumentId}>
                    {instrument.symbol} ({instrument.instrumentId})
                  </option>
                ))}
              </select>
            </div>
            <div className="book-grid">
              <div>
                <h4>Bids</h4>
                <ul>
                  {selectedBook.bids?.length === 0 && <li className="empty">No bids</li>}
                  {selectedBook.bids?.map((level, index) => (
                    <li key={`${level.price}-${index}`}>
                      <span>{level.quantity}</span>
                      <span>@ ${level.price.toFixed(2)}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h4>Asks</h4>
                <ul>
                  {selectedBook.asks?.length === 0 && <li className="empty">No asks</li>}
                  {selectedBook.asks?.map((level, index) => (
                    <li key={`${level.price}-${index}`}>
                      <span>{level.quantity}</span>
                      <span>@ ${level.price.toFixed(2)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

      <div>
            <div className="panel-header">
              <h2>Open Orders</h2>
              <p>Cancel resting orders to release reserves.</p>
      </div>
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>User</th>
                    <th>Instr.</th>
                    <th>Side</th>
                    <th>Filled</th>
                    <th>Status</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {orders.length === 0 && (
                    <tr>
                      <td colSpan="7" className="empty">
                        Nothing resting in the book.
                      </td>
                    </tr>
                  )}
                  {orders.map((order) => (
                    <tr key={order.orderId}>
                      <td>{order.orderId}</td>
                      <td>{order.userId}</td>
                      <td>{order.instrumentId}</td>
                      <td className={order.side === "BUY" ? "buy" : "sell"}>{order.side}</td>
                      <td>
                        {order.filledQuantity}/{order.quantity}
                      </td>
                      <td>{order.status}</td>
                      <td>
                        <button
                          type="button"
                          className="ghost"
                          onClick={() => handleCancelOrder(order.orderId)}
                          disabled={isBusy}
                        >
                          Cancel
        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      </main>

      {toast && <div className={`toast ${toast.tone}`}>{toast.message}</div>}
      </div>
  );
}

export default App;
