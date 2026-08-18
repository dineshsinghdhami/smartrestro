# # SmartRestro - Restaurant Management System

A QR-based restaurant ordering and management system built with Flask and SQLite. Customers can scan a table QR code, browse the menu, place orders, and track their status, while staff can manage restaurant operations from a dashboard.

---

## # Project Background

This project was built as part of my web development learning journey to understand Flask, databases, authentication, QR-based ordering, and restaurant management workflows.

---

## # Features

* QR-based table ordering
* Digital food menu and cart
* Order placement and status tracking
* Staff authentication with email OTP
* Staff management dashboard
* Menu and category management
* Table and QR code management
* Coupon and billing system
* Printable bills
* Revenue and order reports

---

## # Project Structure

```text
smartrestro/
├── app.py
├── models.py
├── routes/
├── static/
├── templates/
├── requirements.txt
└── README.md
```

---

## # Workflow

1. Staff creates and manages restaurant tables
2. Customer scans the table QR code
3. Customer browses the menu and places an order
4. Staff receives and manages the order
5. Order status is updated until served
6. Staff generates the final bill

---

## # Technologies Used

* Python
* Flask
* SQLite
* HTML
* CSS
* JavaScript
* Jinja2

---

## # Installation

```bash
git clone https://github.com/dineshsinghdhami/smartrestro.git
cd smartrestro

pip install -r requirements.txt
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

---

## # Order Status

```text
Pending → Preparing → Ready → Served
```

---

## # License

This project is free to use for personal and educational purposes.

---

## # Author

**Dinesh Singh Dhami**

* Website: https://dineshsinghdhami.com.np
* GitHub: https://github.com/dineshsinghdhami
* Email: [dineshdhamidn@gmail.com](mailto:dineshdhamidn@gmail.com)
