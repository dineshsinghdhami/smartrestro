import re

from flask import Blueprint, render_template, request, jsonify, session

from models import get_db

customer_bp = Blueprint("customer", __name__)


@customer_bp.route("/menu/table/<int:table_id>")
def menu(table_id):
    """
    This is the page a customer lands on after scanning the QR code
    stuck on their table. The table is identified purely by the URL --
    no login needed.
    """
    db = get_db()
    table = db.execute("SELECT * FROM tables WHERE id = ?", (table_id,)).fetchone()

    if not table:
        db.close()
        return render_template("invalid_table.html"), 404

    categories = db.execute("SELECT * FROM categories").fetchall()
    items = db.execute(
        "SELECT * FROM menu_items WHERE is_available = 1"
    ).fetchall()
    db.close()

    # Remember which table this browser belongs to for this visit.
    session["table_id"] = table_id

    menu_by_category = []
    for cat in categories:
        cat_items = [i for i in items if i["category_id"] == cat["id"]]
        if cat_items:
            # NOTE: key is "dishes", not "items" -- "items" collides with
            # Python's built-in dict.items() method when Jinja looks it up
            # as group.items in the template, which silently breaks the loop.
            menu_by_category.append({"category": cat["name"], "dishes": cat_items})

    return render_template(
        "customer_menu.html", table=table, menu_by_category=menu_by_category
    )


@customer_bp.route("/order/place", methods=["POST"])
def place_order():
    data = request.get_json(silent=True) or {}
    table_id = data.get("table_id")
    cart = data.get("items", [])
    customer_email = (data.get("customer_email") or "").strip().lower()

    if not table_id or not cart:
        return jsonify({"error": "Your cart is empty."}), 400

    if not customer_email:
        return jsonify({"error": "Please enter your email for order updates."}), 400

    if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", customer_email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    db = get_db()
    table = db.execute("SELECT * FROM tables WHERE id = ?", (table_id,)).fetchone()

    if not table:
        db.close()
        return jsonify({"error": "This table is not valid."}), 400

    cur = db.cursor()
    cur.execute(
        "INSERT INTO orders (table_id, customer_email, status) VALUES (?, ?, 'pending')",
        (table_id, customer_email or None),
    )
    order_id = cur.lastrowid

    for entry in cart:
        item = db.execute(
            "SELECT * FROM menu_items WHERE id = ?", (entry.get("item_id"),)
        ).fetchone()
        if not item:
            continue

        try:
            qty = max(1, int(entry.get("quantity", 1)))
        except (TypeError, ValueError):
            qty = 1

        subtotal = item["price"] * qty
        cur.execute(
            "INSERT INTO order_items (order_id, menu_item_id, quantity, subtotal) "
            "VALUES (?, ?, ?, ?)",
            (order_id, item["id"], qty, subtotal),
        )

    cur.execute("UPDATE tables SET status = 'occupied' WHERE id = ?", (table_id,))
    db.commit()
    db.close()

    return jsonify({"success": True, "order_id": order_id})


@customer_bp.route("/order/confirmation/<int:order_id>")
def order_confirmation(order_id):
    db = get_db()
    order = db.execute(
        "SELECT o.*, t.table_number FROM orders o "
        "JOIN tables t ON o.table_id = t.id WHERE o.id = ?",
        (order_id,),
    ).fetchone()
    db.close()

    if not order:
        return render_template("invalid_table.html"), 404

    return render_template("order_confirmation.html", order=order)


@customer_bp.route("/order/<int:order_id>/status")
def order_status(order_id):
    """Small JSON endpoint the confirmation page polls to show live status."""
    db = get_db()
    order = db.execute(
        "SELECT status, estimated_minutes, estimated_ready_at, status_updated_at FROM orders WHERE id = ?",
        (order_id,),
    ).fetchone()
    db.close()
    if not order:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "status": order["status"],
        "estimated_minutes": order["estimated_minutes"],
        "estimated_ready_at": order["estimated_ready_at"],
        "status_updated_at": order["status_updated_at"],
    })
