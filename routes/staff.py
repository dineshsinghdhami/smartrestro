import os
import smtplib
from email.message import EmailMessage
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify, flash
import qrcode

from models import get_db

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")

TAX_RATE = 0.13


def get_mail_settings():
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_port = int(os.getenv("MAIL_PORT", "587"))
    mail_username = os.getenv("MAIL_USERNAME", "smartrestaurantotp@gmail.com")
    mail_password = os.getenv("MAIL_PASSWORD", "gcuqenaxqqaqarpl")
    mail_sender = os.getenv("MAIL_DEFAULT_SENDER", mail_username)
    return mail_server, mail_port, mail_username, mail_password, mail_sender


def send_order_status_email(to_email, order_id, table_number, status, estimated_minutes=None):
    if not to_email:
        return False

    mail_server, mail_port, mail_username, mail_password, mail_sender = get_mail_settings()

    if not mail_username or not mail_password:
        print(f"Order status email not sent. To={to_email}, Order={order_id}, Status={status}")
        return False

    status_text = status.title()

    status_design = {
        "pending": {
            "color": "#6b7280",
            "bg": "#f3f4f6",
            "msg": "Your order has been received and is waiting for confirmation.",
        },
        "preparing": {
            "color": "#ea580c",
            "bg": "#ffedd5",
            "msg": "The kitchen has started preparing your order.",
        },
        "ready": {
            "color": "#16a34a",
            "bg": "#dcfce7",
            "msg": "Your order is ready to be served.",
        },
        "served": {
            "color": "#2563eb",
            "bg": "#dbeafe",
            "msg": "Your order has been served.",
        },
        "completed": {
            "color": "#7c3aed",
            "bg": "#ede9fe",
            "msg": "Your order has been completed. Thank you for dining with us.",
        },
    }

    design = status_design.get(status, status_design["pending"])
    status_color = design["color"]
    status_bg = design["bg"]
    status_message = design["msg"]

    estimated_html = ""
    estimated_text = ""

    if estimated_minutes:
        estimated_html = f"""
        <div style="margin-top:18px;padding:14px;background:#f9fafb;border:1px solid #e5e7eb;">
            <strong style="color:#374151;">Estimated time</strong><br>
            <span style="font-size:20px;font-weight:700;color:#111827;">About {estimated_minutes} minutes</span>
        </div>
        """
        estimated_text = f"\nEstimated time: about {estimated_minutes} minutes."

    plain_body = f"""Hello,

Your SmartDine order status has been updated.

Order ID: #{order_id}
Table: {table_number}
Current status: {status_text}{estimated_text}

{status_message}

Thank you for ordering with us.
SmartDine
"""

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,sans-serif;">
        <div style="max-width:600px;margin:30px auto;background:#ffffff;border:1px solid #e5e7eb;">
            <div style="background:#111827;padding:22px 28px;color:#fff;">
                <h1 style="margin:0;font-size:20px;">SmartDine</h1>
                <p style="margin:4px 0 0;font-size:13px;color:#9ca3af;">Order update</p>
            </div>

            <div style="padding:28px;">
                <h2 style="margin:0 0 8px;color:#111827;font-size:18px;">Order #{order_id} is now {status_text}</h2>
                <p style="color:#4b5563;font-size:14px;line-height:1.6;margin:0 0 20px;">
                    {status_message}
                </p>

                <div style="border:1px solid #e5e7eb;padding:16px 18px;">
                    <p style="margin:0 0 8px;color:#374151;font-size:14px;"><strong>Order ID:</strong> #{order_id}</p>
                    <p style="margin:0 0 8px;color:#374151;font-size:14px;"><strong>Table:</strong> {table_number}</p>
                    <p style="margin:0;color:#374151;font-size:14px;"><strong>Status:</strong>
                        <span style="color:{status_color};font-weight:700;">{status_text}</span>
                    </p>
                </div>

                {estimated_html}

                <p style="margin-top:22px;color:#6b7280;font-size:13px;">
                    Thank you for ordering with us.
                </p>
            </div>

            <div style="background:#f9fafb;color:#9ca3af;text-align:center;padding:14px;font-size:12px;border-top:1px solid #e5e7eb;">
                SmartDine
            </div>
        </div>
    </body>
    </html>
    """

    msg = EmailMessage()
    msg["Subject"] = f"Order #{order_id} is now {status_text}"
    msg["From"] = mail_sender
    msg["To"] = to_email
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(mail_server, mail_port) as smtp:
            smtp.starttls()
            smtp.login(mail_username, mail_password)
            smtp.send_message(msg)

        print(f"Status email sent to {to_email} for order #{order_id}: {status}")
        return True

    except Exception as e:
        print("Status email failed:", e)
        return False


def send_bill_paid_email(to_email, bill_id, table_number, subtotal, discount, tax, total):
    if not to_email:
        print("Bill paid email not sent: customer email missing.")
        return False

    mail_server, mail_port, mail_username, mail_password, mail_sender = get_mail_settings()

    if not mail_username or not mail_password:
        print(f"Bill paid email not sent. To={to_email}, Bill={bill_id}")
        return False

    plain_body = f"""Hello,

Your bill has been paid successfully.

Bill ID: #{bill_id}
Table: {table_number}
Subtotal: Rs. {subtotal:.2f}
Discount: Rs. {discount:.2f}
VAT: Rs. {tax:.2f}
Total Paid: Rs. {total:.2f}

Thank you for dining with us.
SmartDine
"""

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,sans-serif;">
        <div style="max-width:600px;margin:30px auto;background:#ffffff;border:1px solid #e5e7eb;">
            <div style="background:#111827;padding:22px 28px;color:#fff;">
                <h1 style="margin:0;font-size:20px;">SmartDine</h1>
                <p style="margin:4px 0 0;font-size:13px;color:#9ca3af;">Bill receipt</p>
            </div>

            <div style="padding:28px;">
                <h2 style="margin:0 0 8px;color:#111827;font-size:18px;">Payment received</h2>
                <p style="color:#4b5563;font-size:14px;margin:0 0 20px;">
                    Your bill has been marked as paid by our staff.
                </p>

                <div style="border:1px solid #e5e7eb;padding:16px 18px;">
                    <p style="margin:0 0 8px;color:#374151;font-size:14px;"><strong>Bill ID:</strong> #{bill_id}</p>
                    <p style="margin:0 0 8px;color:#374151;font-size:14px;"><strong>Table:</strong> {table_number}</p>
                    <p style="margin:0;color:#374151;font-size:14px;"><strong>Status:</strong>
                        <span style="color:#16a34a;font-weight:700;">Paid</span>
                    </p>
                </div>

                <div style="margin-top:18px;border:1px solid #e5e7eb;">
                    <div style="padding:12px 18px;background:#f9fafb;color:#111827;font-weight:700;font-size:14px;border-bottom:1px solid #e5e7eb;">
                        Payment summary
                    </div>
                    <div style="padding:16px 18px;">
                        <p style="margin:0 0 8px;color:#374151;font-size:14px;">Subtotal: <strong>Rs. {subtotal:.2f}</strong></p>
                        <p style="margin:0 0 8px;color:#374151;font-size:14px;">Discount: <strong>Rs. {discount:.2f}</strong></p>
                        <p style="margin:0 0 8px;color:#374151;font-size:14px;">VAT: <strong>Rs. {tax:.2f}</strong></p>
                        <hr style="border:none;border-top:1px solid #e5e7eb;margin:12px 0;">
                        <p style="margin:0;color:#111827;font-size:18px;font-weight:700;">
                            Total paid: Rs. {total:.2f}
                        </p>
                    </div>
                </div>

                <p style="margin-top:22px;color:#6b7280;font-size:13px;">
                    Thank you for dining with us.
                </p>
            </div>

            <div style="background:#f9fafb;color:#9ca3af;text-align:center;padding:14px;font-size:12px;border-top:1px solid #e5e7eb;">
                SmartDine
            </div>
        </div>
    </body>
    </html>
    """

    msg = EmailMessage()
    msg["Subject"] = f"Bill #{bill_id} Paid Successfully"
    msg["From"] = mail_sender
    msg["To"] = to_email
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(mail_server, mail_port) as smtp:
            smtp.starttls()
            smtp.login(mail_username, mail_password)
            smtp.send_message(msg)

        print(f"Bill paid email sent to {to_email} for bill #{bill_id}")
        return True

    except Exception as e:
        print("Bill paid email failed:", e)
        return False


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "staff_id" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return wrapper


def generate_qr(table_id, base_url):
    qr_dir = os.path.join(os.path.dirname(__file__), "..", "static", "qrcodes")
    os.makedirs(qr_dir, exist_ok=True)

    url = f"{base_url.rstrip('/')}/menu/table/{table_id}"
    img = qrcode.make(url)
    img.save(os.path.join(qr_dir, f"table_{table_id}.png"))


@staff_bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()

    active_orders = db.execute(
        "SELECT COUNT(*) c FROM orders WHERE archived = 0"
    ).fetchone()["c"]

    occupied_tables = db.execute(
        "SELECT COUNT(*) c FROM tables WHERE status = 'occupied'"
    ).fetchone()["c"]

    today_revenue = db.execute(
        "SELECT COALESCE(SUM(total), 0) t FROM bills "
        "WHERE status = 'paid' AND date(created_at) = date('now')"
    ).fetchone()["t"]

    db.close()

    return render_template(
        "staff_dashboard.html",
        active_orders=active_orders,
        occupied_tables=occupied_tables,
        today_revenue=today_revenue,
    )


@staff_bp.route("/orders")
@login_required
def orders():
    return render_template("staff_orders.html")


@staff_bp.route("/api/orders")
@login_required
def api_orders():
    db = get_db()

    rows = db.execute(
        """
        SELECT o.id, o.table_id, o.status, o.created_at, o.customer_email,
               o.estimated_minutes, o.estimated_ready_at, t.table_number
        FROM orders o
        JOIN tables t ON o.table_id = t.id
        WHERE o.archived = 0
        ORDER BY o.created_at ASC
        """
    ).fetchall()

    result = []

    for r in rows:
        items = db.execute(
            """
            SELECT oi.quantity, oi.subtotal, m.name
            FROM order_items oi
            JOIN menu_items m ON oi.menu_item_id = m.id
            WHERE oi.order_id = ?
            """,
            (r["id"],),
        ).fetchall()

        result.append(
            {
                "id": r["id"],
                "table_number": r["table_number"],
                "status": r["status"],
                "created_at": r["created_at"],
                "customer_email": r["customer_email"],
                "estimated_minutes": r["estimated_minutes"],
                "estimated_ready_at": r["estimated_ready_at"],
                "items": [
                    {
                        "name": i["name"],
                        "quantity": i["quantity"],
                        "subtotal": i["subtotal"],
                    }
                    for i in items
                ],
            }
        )

    db.close()
    return jsonify(result)


@staff_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@login_required
def update_order_status(order_id):
    data = request.json or {}
    new_status = data.get("status")
    estimated_minutes = data.get("estimated_minutes")

    if new_status not in ("pending", "preparing", "ready", "served", "completed"):
        return jsonify({"error": "Invalid status"}), 400

    try:
        estimated_minutes = int(estimated_minutes) if estimated_minutes not in (None, "") else None
    except (TypeError, ValueError):
        estimated_minutes = None

    db = get_db()

    order = db.execute(
        """
        SELECT o.id, o.customer_email, t.table_number
        FROM orders o
        JOIN tables t ON o.table_id = t.id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()

    if not order:
        db.close()
        return jsonify({"error": "Order not found"}), 404

    if new_status == "preparing" and estimated_minutes:
        db.execute(
            """
            UPDATE orders
            SET status = ?,
                estimated_minutes = ?,
                estimated_ready_at = datetime('now', ?),
                status_updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_status, estimated_minutes, f"+{estimated_minutes} minutes", order_id),
        )
    else:
        db.execute(
            """
            UPDATE orders
            SET status = ?,
                status_updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_status, order_id),
        )

    db.commit()
    db.close()

    email_sent = send_order_status_email(
        order["customer_email"],
        order_id,
        order["table_number"],
        new_status,
        estimated_minutes if new_status == "preparing" else None,
    )

    return jsonify({"success": True, "email_sent": email_sent})


@staff_bp.route("/menu", methods=["GET", "POST"])
@login_required
def menu_manage():
    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = request.form.get("price")
        category_id = request.form.get("category_id")

        if name and price and category_id:
            db.execute(
                "INSERT INTO menu_items (name, price, category_id) VALUES (?, ?, ?)",
                (name, float(price), category_id),
            )
            db.commit()
            flash(f'"{name}" added to the menu.')

    categories = db.execute("SELECT * FROM categories ORDER BY name").fetchall()

    items = db.execute(
        """
        SELECT m.*, c.name as category_name
        FROM menu_items m
        LEFT JOIN categories c ON m.category_id = c.id
        ORDER BY c.name, m.name
        """
    ).fetchall()

    db.close()

    return render_template(
        "staff_menu_manage.html",
        categories=categories,
        items=items,
    )


@staff_bp.route("/menu/<int:item_id>/toggle", methods=["POST"])
@login_required
def menu_toggle(item_id):
    db = get_db()
    db.execute(
        "UPDATE menu_items SET is_available = 1 - is_available WHERE id = ?",
        (item_id,),
    )
    db.commit()
    db.close()

    return redirect(url_for("staff.menu_manage"))


@staff_bp.route("/menu/<int:item_id>/delete", methods=["POST"])
@login_required
def menu_delete(item_id):
    db = get_db()
    db.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
    db.commit()
    db.close()

    return redirect(url_for("staff.menu_manage"))


@staff_bp.route("/categories", methods=["POST"])
@login_required
def category_add():
    name = request.form.get("name", "").strip()

    if name:
        db = get_db()
        db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        db.commit()
        db.close()

    return redirect(url_for("staff.menu_manage"))


@staff_bp.route("/tables", methods=["GET", "POST"])
@login_required
def tables_manage():
    db = get_db()

    if request.method == "POST":
        table_number = request.form.get("table_number")

        if table_number:
            cur = db.cursor()
            cur.execute(
                "INSERT INTO tables (table_number) VALUES (?)",
                (table_number,),
            )
            db.commit()

            generate_qr(cur.lastrowid, request.host_url)
            flash(f"Table {table_number} added and QR code generated.")

    tables = db.execute("SELECT * FROM tables ORDER BY table_number").fetchall()
    db.close()

    return render_template("staff_tables.html", tables=tables)


@staff_bp.route("/tables/<int:table_id>/qr", methods=["POST"])
@login_required
def regenerate_qr(table_id):
    generate_qr(table_id, request.host_url)
    flash("QR code regenerated.")

    return redirect(url_for("staff.tables_manage"))


@staff_bp.route("/tables/<int:table_id>/free", methods=["POST"])
@login_required
def free_table(table_id):
    db = get_db()
    db.execute("UPDATE tables SET status = 'available' WHERE id = ?", (table_id,))
    db.commit()
    db.close()

    return redirect(url_for("staff.tables_manage"))


@staff_bp.route("/coupons", methods=["GET", "POST"])
@login_required
def coupons_manage():
    db = get_db()

    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        discount = request.form.get("discount_percent")

        if code and discount:
            db.execute(
                """
                INSERT OR REPLACE INTO coupons (code, discount_percent, is_active)
                VALUES (?, ?, 1)
                """,
                (code, float(discount)),
            )
            db.commit()
            flash(f"Coupon {code} saved.")

    coupons = db.execute("SELECT * FROM coupons ORDER BY code").fetchall()
    db.close()

    return render_template("staff_coupons.html", coupons=coupons)


@staff_bp.route("/coupons/<int:coupon_id>/toggle", methods=["POST"])
@login_required
def coupon_toggle(coupon_id):
    db = get_db()
    db.execute(
        "UPDATE coupons SET is_active = 1 - is_active WHERE id = ?",
        (coupon_id,),
    )
    db.commit()
    db.close()

    return redirect(url_for("staff.coupons_manage"))


@staff_bp.route("/billing")
@login_required
def billing_select():
    db = get_db()

    occupied_tables = db.execute(
        "SELECT * FROM tables WHERE status = 'occupied' ORDER BY table_number"
    ).fetchall()

    db.close()

    return render_template("staff_billing_select.html", tables=occupied_tables)


@staff_bp.route("/billing/table/<int:table_id>", methods=["GET", "POST"])
@login_required
def billing_table(table_id):
    db = get_db()

    table = db.execute(
        "SELECT * FROM tables WHERE id = ?",
        (table_id,),
    ).fetchone()

    orders = db.execute(
        "SELECT * FROM orders WHERE table_id = ? AND archived = 0",
        (table_id,),
    ).fetchall()

    line_items = []
    subtotal = 0.0

    customer_email = None
    for o in orders:
        if o["customer_email"]:
            customer_email = o["customer_email"]

        items = db.execute(
            """
            SELECT oi.quantity, oi.subtotal, m.name
            FROM order_items oi
            JOIN menu_items m ON oi.menu_item_id = m.id
            WHERE oi.order_id = ?
            """,
            (o["id"],),
        ).fetchall()

        for i in items:
            line_items.append(i)
            subtotal += i["subtotal"]

    discount = 0.0
    coupon_code = ""

    if request.method == "POST":
        coupon_code = request.form.get("coupon_code", "").strip().upper()

        if coupon_code:
            coupon = db.execute(
                """
                SELECT * FROM coupons
                WHERE code = ? AND is_active = 1
                """,
                (coupon_code,),
            ).fetchone()

            if coupon:
                discount = subtotal * (coupon["discount_percent"] / 100)
            else:
                flash("That coupon code was not found or is not active.")

        if request.form.get("action") == "mark_paid":
            tax = (subtotal - discount) * TAX_RATE
            total = subtotal - discount + tax

            cur = db.cursor()

            cur.execute(
                """
                INSERT INTO bills (table_id, subtotal, discount, tax, total, status)
                VALUES (?, ?, ?, ?, ?, 'paid')
                """,
                (table_id, subtotal, discount, tax, total),
            )

            bill_id = cur.lastrowid

            for o in orders:
                cur.execute(
                    "UPDATE orders SET archived = 1 WHERE id = ?",
                    (o["id"],),
                )

            cur.execute(
                "UPDATE tables SET status = 'available' WHERE id = ?",
                (table_id,),
            )

            db.commit()
            db.close()

            send_bill_paid_email(
                customer_email,
                bill_id,
                table["table_number"],
                subtotal,
                discount,
                tax,
                total,
            )

            return redirect(url_for("staff.bill_receipt", bill_id=bill_id))

    tax = (subtotal - discount) * TAX_RATE
    total = subtotal - discount + tax

    db.close()

    return render_template(
        "staff_billing_table.html",
        table=table,
        line_items=line_items,
        subtotal=subtotal,
        discount=discount,
        tax=tax,
        total=total,
        coupon_code=coupon_code,
    )


@staff_bp.route("/bill/<int:bill_id>")
@login_required
def bill_receipt(bill_id):
    db = get_db()

    bill = db.execute(
        """
        SELECT b.*, t.table_number
        FROM bills b
        JOIN tables t ON b.table_id = t.id
        WHERE b.id = ?
        """,
        (bill_id,),
    ).fetchone()

    db.close()

    return render_template("bill.html", bill=bill)


@staff_bp.route("/reports")
@login_required
def reports():
    db = get_db()

    today = db.execute(
        """
        SELECT COALESCE(SUM(total), 0) t, COUNT(*) c
        FROM bills
        WHERE status = 'paid' AND date(created_at) = date('now')
        """
    ).fetchone()

    month = db.execute(
        """
        SELECT COALESCE(SUM(total), 0) t, COUNT(*) c
        FROM bills
        WHERE status = 'paid'
        AND strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')
        """
    ).fetchone()

    recent_bills = db.execute(
        """
        SELECT b.*, t.table_number
        FROM bills b
        JOIN tables t ON b.table_id = t.id
        WHERE b.status = 'paid'
        ORDER BY b.created_at DESC
        LIMIT 15
        """
    ).fetchall()

    db.close()

    return render_template(
        "staff_reports.html",
        today=today,
        month=month,
        recent_bills=recent_bills,
    )