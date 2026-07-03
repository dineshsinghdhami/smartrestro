import os
import random
import smtplib
from email.message import EmailMessage

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash

from models import get_db

auth_bp = Blueprint("auth", __name__)


def generate_otp():
    return str(random.randint(100000, 999999))


def send_otp_email(to_email, otp, purpose="verification"):
    """
    Sends OTP using SMTP settings from environment variables.

    Required environment variables:
    MAIL_SERVER=smtp.gmail.com
    MAIL_PORT=587
    MAIL_USERNAME=smartrestaurantotp@gmail.com
    MAIL_PASSWORD=gcuqenaxqqaqarpl
    MAIL_DEFAULT_SENDER=smartrestaurantotp@gmail.com

    If mail is not configured, the app will still work in development and print
    the OTP in the terminal so you can test the full flow.
    """
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_port = int(os.getenv("MAIL_PORT", "587"))
    mail_username = "smartrestaurantotp@gmail.com"
    mail_password = "gcuqenaxqqaqarpl"
    mail_sender = "smartrestaurantotp@gmail.com"

    subject = "SmartDine OTP Verification"
    body = f"""Hello,

Your OTP for {purpose} is: {otp}

This code is valid for this session only. Do not share it with anyone.

SmartDine
"""

    if not mail_username or not mail_password:
        print("\n================ OTP EMAIL NOT CONFIGURED ================")
        print(f"To: {to_email}")
        print(f"Purpose: {purpose}")
        print(f"OTP: {otp}")
        print("Set MAIL_USERNAME and MAIL_PASSWORD to send real emails.")
        print("==========================================================\n")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = mail_sender
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(mail_server, mail_port) as smtp:
        smtp.starttls()
        smtp.login(mail_username, mail_password)
        smtp.send_message(msg)

    return True


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT * FROM staff WHERE username = ? OR email = ?", (username, username)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session["staff_id"] = user["id"]
            session["staff_username"] = user["username"]
            session["staff_role"] = user["role"]
            return redirect(url_for("staff.dashboard"))

        flash("Wrong username/email or password. Try again.")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password or not confirm_password:
            flash("All fields are required.")
            return render_template("register.html")

        if "@" not in email or "." not in email:
            flash("Enter a valid email address.")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password should be at least 6 characters.")
            return render_template("register.html")

        if password != confirm_password:
            flash("Password and confirm password do not match.")
            return render_template("register.html")

        db = get_db()
        existing = db.execute(
            "SELECT id FROM staff WHERE username = ? OR email = ?", (username, email)
        ).fetchone()
        db.close()

        if existing:
            flash("Username or email is already registered.")
            return render_template("register.html")

        otp = generate_otp()
        session["pending_register"] = {
            "username": username,
            "email": email,
            "password_hash": generate_password_hash(password),
            "otp": otp,
        }

        mail_sent = send_otp_email(email, otp, "staff account registration")
        if mail_sent:
            flash("OTP sent to your email. Please verify your account.")
        else:
            flash("Mail is not configured. OTP is printed in your Flask terminal for testing.")
        return redirect(url_for("auth.verify_register_otp"))

    return render_template("register.html")


@auth_bp.route("/verify-register-otp", methods=["GET", "POST"])
def verify_register_otp():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    pending = session.get("pending_register")
    if not pending:
        flash("Please register first.")
        return redirect(url_for("auth.register"))

    if request.method == "POST":
        entered_otp = request.form.get("otp", "").strip()

        if entered_otp != pending.get("otp"):
            flash("Invalid OTP. Please try again.")
            return render_template("verify_otp.html", email=pending.get("email"), purpose="register")

        db = get_db()
        existing = db.execute(
            "SELECT id FROM staff WHERE username = ? OR email = ?",
            (pending["username"], pending["email"]),
        ).fetchone()

        if existing:
            db.close()
            session.pop("pending_register", None)
            flash("This account already exists. Please log in.")
            return redirect(url_for("auth.login"))

        db.execute(
            "INSERT INTO staff (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (pending["username"], pending["email"], pending["password_hash"], "staff"),
        )
        db.commit()
        db.close()

        session.pop("pending_register", None)
        flash("Account verified and created. You can log in now.")
        return redirect(url_for("auth.login"))

    return render_template("verify_otp.html", email=pending.get("email"), purpose="register")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        if not email:
            flash("Email is required.")
            return render_template("forgot_password.html")

        db = get_db()
        user = db.execute("SELECT id, email FROM staff WHERE email = ?", (email,)).fetchone()
        db.close()

        if not user:
            flash("This email is not registered.")
            return render_template("forgot_password.html")

        otp = generate_otp()
        session["reset_password"] = {"email": email, "otp": otp, "verified": False}

        mail_sent = send_otp_email(email, otp, "password reset")
        if mail_sent:
            flash("OTP sent to your email.")
        else:
            flash("Mail is not configured. OTP is printed in your Flask terminal for testing.")
        return redirect(url_for("auth.verify_reset_otp"))

    return render_template("forgot_password.html")


@auth_bp.route("/verify-reset-otp", methods=["GET", "POST"])
def verify_reset_otp():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    reset_data = session.get("reset_password")
    if not reset_data:
        flash("Please enter your registered email first.")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        entered_otp = request.form.get("otp", "").strip()

        if entered_otp != reset_data.get("otp"):
            flash("Invalid OTP. Please try again.")
            return render_template("verify_otp.html", email=reset_data.get("email"), purpose="reset")

        reset_data["verified"] = True
        session["reset_password"] = reset_data
        return redirect(url_for("auth.reset_password"))

    return render_template("verify_otp.html", email=reset_data.get("email"), purpose="reset")


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    reset_data = session.get("reset_password")
    if not reset_data or not reset_data.get("verified"):
        flash("Please verify OTP first.")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not password or not confirm_password:
            flash("Both password fields are required.")
            return render_template("reset_password.html")

        if len(password) < 6:
            flash("Password should be at least 6 characters.")
            return render_template("reset_password.html")

        if password != confirm_password:
            flash("Password and confirm password do not match.")
            return render_template("reset_password.html")

        db = get_db()
        db.execute(
            "UPDATE staff SET password_hash = ? WHERE email = ?",
            (generate_password_hash(password), reset_data["email"]),
        )
        db.commit()
        db.close()

        session.pop("reset_password", None)
        flash("Password changed successfully. Please log in.")
        return redirect(url_for("auth.login"))

    return render_template("reset_password.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))
