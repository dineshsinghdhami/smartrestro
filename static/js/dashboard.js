// Polling-based "live" order board. No WebSockets needed for v1 --
// every 5 seconds we just re-fetch the full active order list and redraw.

const STATUS_FLOW = ["pending", "preparing", "ready", "served", "completed"];

function nextStatus(current) {
  const idx = STATUS_FLOW.indexOf(current);
  return idx >= 0 && idx < STATUS_FLOW.length - 1 ? STATUS_FLOW[idx + 1] : null;
}

function badgeClass(status) {
  return "badge badge-" + status;
}

async function loadOrders() {
  const res = await fetch("/staff/api/orders");
  const orders = await res.json();
  const board = document.getElementById("orders-board");

  if (!board) return;

  if (orders.length === 0) {
    board.innerHTML = '<p>No active orders right now. New orders will show up here automatically.</p>';
    return;
  }

  board.innerHTML = "";

  orders.forEach((order) => {
    const card = document.createElement("div");
    card.className = "order-card";

    const itemsHtml = order.items
      .map((i) => `<li><span>${i.name} × ${i.quantity}</span><span>Rs. ${i.subtotal.toFixed(0)}</span></li>`)
      .join("");

    const next = nextStatus(order.status);
    let actionBtn = "";

    if (next === "preparing") {
      actionBtn = `
        <div class="prepare-control">
          <input type="number" min="1" max="120" value="10" id="mins-${order.id}" class="time-input" />
          <button class="btn btn-sm" onclick="advanceStatus(${order.id}, 'preparing')">Mark preparing</button>
        </div>
      `;
    } else if (next) {
      actionBtn = `<button class="btn btn-sm" onclick="advanceStatus(${order.id}, '${next}')">Mark ${next}</button>`;
    }

    const emailLine = order.customer_email
      ? `<p class="muted">Email: ${order.customer_email}</p>`
      : `<p class="muted">No customer email added.</p>`;

    const timeLine = order.estimated_minutes
      ? `<p class="muted">Estimated time: ${order.estimated_minutes} minutes</p>`
      : "";

    card.innerHTML = `
      <div class="head">
        <strong>Table ${order.table_number}</strong>
        <span class="${badgeClass(order.status)}">${order.status}</span>
      </div>
      ${emailLine}
      ${timeLine}
      <ul>${itemsHtml}</ul>
      <div class="status-actions">${actionBtn}</div>
    `;

    board.appendChild(card);
  });
}

async function advanceStatus(orderId, newStatus) {
  let estimatedMinutes = null;

  if (newStatus === "preparing") {
    const input = document.getElementById(`mins-${orderId}`);
    estimatedMinutes = input ? input.value : 10;
  }

  await fetch(`/staff/orders/${orderId}/status`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: newStatus, estimated_minutes: estimatedMinutes }),
  });
  loadOrders();
}

if (document.getElementById("orders-board")) {
  loadOrders();
  setInterval(loadOrders, 5000);
}
