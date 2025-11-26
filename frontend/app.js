const toast = document.getElementById("toast");
let snapshot = null;

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.style.background = isError ? "#dc2626" : "#111827";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2500);
}

async function apiRequest(url, payload, options = {}) {
  const response = await fetch(url, {
    method: options.method || "POST",
    headers: { "Content-Type": "application/json" },
    body: payload ? JSON.stringify(payload) : null,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Unexpected error");
  }
  return data;
}

function populateSelects() {
  const userOptions = snapshot.users || [];
  const instrumentOptions = snapshot.instruments || [];

  document
    .querySelectorAll("select[data-select='users']")
    .forEach((select) => fillSelect(select, userOptions, "userId", "name"));

  document
    .querySelectorAll("select[data-select='instruments']")
    .forEach((select) => fillSelect(select, instrumentOptions, "instrumentId", "symbol"));
}

function fillSelect(select, options, valueKey, labelKey) {
  const previous = select.value;
  select.innerHTML = "";
  options.forEach((option) => {
    const opt = document.createElement("option");
    opt.value = option[valueKey];
    opt.textContent = `${option[labelKey]} (${option[valueKey]})`;
    select.appendChild(opt);
  });
  if (options.length === 0) {
    const placeholder = document.createElement("option");
    placeholder.textContent = "None";
    placeholder.value = "";
    select.appendChild(placeholder);
  }
  if (options.some((opt) => opt[valueKey] === previous)) {
    select.value = previous;
  }
}

function renderAccounts() {
  const body = document.querySelector("#accounts-table tbody");
  body.innerHTML = "";
  snapshot.accounts.forEach((account) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${account.userId}</td>
      <td>${account.cash.toFixed(2)}</td>
      <td>${account.lockedCash.toFixed(2)}</td>
      <td>${formatPositions(account.positions)}</td>
    `;
    body.appendChild(row);
  });
}

function renderTrades() {
  const body = document.querySelector("#trades-table tbody");
  body.innerHTML = "";
  snapshot.trades
    .slice()
    .reverse()
    .forEach((trade) => {
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${trade.tradeId}</td>
        <td>${trade.instrumentId}</td>
        <td>${trade.quantity}</td>
        <td>${trade.price.toFixed(2)}</td>
      `;
      body.appendChild(row);
    });
}

function renderOrderBook() {
  const selectedInstrument = document.getElementById("book-instrument").value;
  if (!selectedInstrument) return;
  const book = snapshot.orderBooks[selectedInstrument] || { bids: [], asks: [] };
  const bidsList = document.getElementById("bids-list");
  const asksList = document.getElementById("asks-list");
  bidsList.innerHTML = "";
  asksList.innerHTML = "";
  book.bids.forEach((level) => {
    const li = document.createElement("li");
    li.textContent = `${level.quantity} @ ${level.price.toFixed(2)}`;
    bidsList.appendChild(li);
  });
  book.asks.forEach((level) => {
    const li = document.createElement("li");
    li.textContent = `${level.quantity} @ ${level.price.toFixed(2)}`;
    asksList.appendChild(li);
  });
}

function renderOrders() {
  const body = document.querySelector("#orders-table tbody");
  body.innerHTML = "";
  snapshot.orders
    .filter((order) => order.status !== "FILLED" && order.status !== "CANCELLED")
    .forEach((order) => {
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${order.orderId}</td>
        <td>${order.userId}</td>
        <td>${order.instrumentId}</td>
        <td>${order.side}</td>
        <td>${order.filledQuantity}/${order.quantity}</td>
        <td>${order.status}</td>
        <td><button data-cancel="${order.orderId}">Cancel</button></td>
      `;
      body.appendChild(row);
    });
}

function formatPositions(positions) {
  const entries = Object.entries(positions || {});
  if (entries.length === 0) return "-";
  return entries
    .map(([instrument, qty]) => `${instrument}: ${qty}`)
    .join(", ");
}

async function refreshSnapshot() {
  const response = await fetch("/api/snapshot");
  snapshot = await response.json();
  populateSelects();
  renderAccounts();
  renderTrades();
  renderOrders();
  renderOrderBook();
}

function setupForms() {
  handleForm("user-form", "/api/users");
  handleForm("instrument-form", "/api/instruments");
  handleForm("cash-form", "/api/accounts/cash");
  handleForm("position-form", "/api/accounts/positions");
  handleForm("order-form", "/api/orders");
}

function handleForm(formId, url) {
  const form = document.getElementById(formId);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());
    try {
      await apiRequest(url, payload);
      form.reset();
      await refreshSnapshot();
      showToast("Success!");
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

function setupOrderCancels() {
  document
    .getElementById("orders-table")
    .addEventListener("click", async (event) => {
      const id = event.target.dataset.cancel;
      if (!id) return;
      try {
        await apiRequest(`/api/orders/${id}/cancel`, null);
        await refreshSnapshot();
        showToast(`Order ${id} canceled`);
      } catch (err) {
        showToast(err.message, true);
      }
    });
}

function setupBookSelect() {
  document.getElementById("book-instrument").addEventListener("change", renderOrderBook);
}

async function init() {
  setupForms();
  setupOrderCancels();
  setupBookSelect();
  await refreshSnapshot();
}

init();

