# SmartDine — SmartDine

A working starter build of the QR-based ordering system: scan a table's QR
code, browse the menu, add items, send the order — staff track it live and
generate the bill.

## Tech stack
- **Backend:** Flask (Python)
- **Database:** SQLite (no ORM — plain `sqlite3`, so every query is visible)
- **Frontend:** HTML + CSS + vanilla JS (no framework, no build step)

## How to run it

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

The app starts at **http://127.0.0.1:5000**. The database (`database.db`) and
seed data (6 tables, a starter menu, one coupon `WELCOME10`, one staff login)
are created automatically the first time you run it.

## Demo staff login
- Username: `admin`
- Password: `admin123`

## Trying the full flow
1. Log in at `/login`, go to **Tables & QR** — you'll see 6 tables, each with
   a generated QR code.
2. Open `/menu/table/1` directly in a browser tab (this is what scanning the
   QR would do). Add a couple of items, place the order.
3. Go to **Live Orders** in the staff dashboard — the order appears there,
   and you can move it through Pending → Preparing → Ready → Served.
4. Go to **Billing**, pick Table 1, optionally apply the coupon `WELCOME10`,
   and mark it paid — a printable receipt is generated.

## Testing with a real phone
Flask's dev server binds to `127.0.0.1` by default, which your phone can't
reach. To test real QR scanning on your phone (same Wi-Fi network):

```bash
python app.py
```
then edit the last line of `app.py` temporarily to:
```python
app.run(debug=True, host="0.0.0.0")
```
Find your laptop's local IP (e.g. `192.168.1.42`), then regenerate the QR
codes from the **Tables & QR** page — this makes them point to
`http://192.168.1.42:5000/...` instead of `127.0.0.1`, so your phone can
actually load them.

## Project structure
```
qr-restaurant/
├── app.py                 # entry point
├── models.py               # SQLite schema + seed data
├── routes/
│   ├── auth.py              # staff login/register/logout
│   ├── customer.py          # QR menu page, place order
│   └── staff.py              # dashboard, orders, menu, tables, billing, reports
├── static/
│   ├── css/style.css
│   ├── js/cart.js            # customer-side cart logic
│   ├── js/dashboard.js       # staff live-orders polling
│   └── qrcodes/               # generated QR PNGs (auto-created)
└── templates/                # all HTML pages
```

## What's simplified vs. a production system (on purpose)
- One merged "staff" role instead of separate Admin/Waiter/Cashier/Kitchen
  logins — easy to split later by adding role checks in `routes/staff.py`.
- No live payment gateway — bills are marked paid manually (add
  eSewa/Khalti sandbox integration later as an enhancement).
- No email receipts — the printable receipt page covers that need for now.
- Live order updates use polling (`setInterval` every 5s), not WebSockets —
  simpler to build and completely fine for a small restaurant's scale.

These are good "Future Enhancements" talking points if this becomes a
college project report.

## Email OTP setup

Registration and forgot-password now use email OTP.

For development, if mail is not configured, the OTP is printed in the Flask terminal so you can test the flow.

To send real email OTPs with Gmail, create a Gmail App Password and set these variables before running Flask:

Windows PowerShell:

```powershell
$env:MAIL_SERVER="smtp.gmail.com"
$env:MAIL_PORT="587"
$env:MAIL_USERNAME="your_email@gmail.com"
$env:MAIL_PASSWORD="your_16_digit_app_password"
$env:MAIL_DEFAULT_SENDER="your_email@gmail.com"
python app.py
```

CMD:

```cmd
set MAIL_SERVER=smtp.gmail.com
set MAIL_PORT=587
set MAIL_USERNAME=your_email@gmail.com
set MAIL_PASSWORD=your_16_digit_app_password
set MAIL_DEFAULT_SENDER=your_email@gmail.com
python app.py
```
