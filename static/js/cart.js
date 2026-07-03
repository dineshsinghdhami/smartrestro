// Cart lives entirely in memory (a plain JS object) for the lifetime of the
// page. Nothing is saved between visits on purpose -- once the order is
// placed, the cart's job is done.

const cart = {}; // { itemId: { name, price, quantity } }

function money(n) {
  return "Rs. " + n.toFixed(0);
}

function changeQty(itemId, name, price, delta) {
  if (!cart[itemId]) {
    cart[itemId] = { name, price, quantity: 0 };
  }
  cart[itemId].quantity = Math.max(0, cart[itemId].quantity + delta);

  if (cart[itemId].quantity === 0) {
    delete cart[itemId];
  }

  document.getElementById("count-" + itemId).textContent = cart[itemId]
    ? cart[itemId].quantity
    : 0;

  renderCartBar();
}

function cartCount() {
  return Object.values(cart).reduce((sum, i) => sum + i.quantity, 0);
}

function cartTotal() {
  return Object.values(cart).reduce((sum, i) => sum + i.quantity * i.price, 0);
}

function renderCartBar() {
  const bar = document.getElementById("cart-bar");
  const summary = document.getElementById("cart-summary");
  const count = cartCount();

  if (count === 0) {
    bar.classList.remove("visible");
    return;
  }

  bar.classList.add("visible");
  summary.textContent = `${count} item${count > 1 ? "s" : ""} — ${money(cartTotal())}`;
}

function openCartModal() {
  const list = document.getElementById("cart-lines");
  list.innerHTML = "";

  Object.values(cart).forEach((item) => {
    const line = document.createElement("div");
    line.className = "cart-line";
    line.innerHTML = `<span>${item.name} × ${item.quantity}</span><span>${money(item.price * item.quantity)}</span>`;
    list.appendChild(line);
  });

  const subtotal = cartTotal();
  document.getElementById("modal-subtotal").textContent = money(subtotal);

  document.getElementById("cart-modal").classList.add("visible");
}

function closeCartModal() {
  document.getElementById("cart-modal").classList.remove("visible");
}

async function placeOrder(tableId) {
  const items = Object.entries(cart).map(([itemId, i]) => ({
    item_id: parseInt(itemId, 10),
    quantity: i.quantity,
  }));

  if (items.length === 0) return;

  const emailInput = document.getElementById("customer-email");
  const customerEmail = emailInput ? emailInput.value.trim() : "";

  if (!customerEmail) {
    alert("Please enter your email so we can send order progress updates.");
    emailInput?.focus();
    return;
  }

  const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(customerEmail);
  if (!emailOk) {
    alert("Please enter a valid email address.");
    emailInput?.focus();
    return;
  }

  const btn = document.getElementById("place-order-btn");
  btn.disabled = true;
  btn.textContent = "Sending your order...";

  try {
    const res = await fetch("/order/place", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ table_id: tableId, items, customer_email: customerEmail }),
    });
    const data = await res.json();

    if (data.success) {
      window.location.href = "/order/confirmation/" + data.order_id;
    } else {
      alert(data.error || "Something went wrong. Please try again.");
      btn.disabled = false;
      btn.textContent = "Place order";
    }
  } catch (err) {
    alert("Could not reach the server. Check your connection and try again.");
    btn.disabled = false;
    btn.textContent = "Place order";
  }
}
