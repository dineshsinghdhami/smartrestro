from flask import Flask, render_template, session, redirect, url_for
from models import init_db
from routes.auth import auth_bp
from routes.customer import customer_bp
from routes.staff import staff_bp

app = Flask(__name__)

# In a real deployment, load this from an environment variable instead.
app.secret_key = "dev-secret-key-change-this-before-deploying"

app.register_blueprint(auth_bp)
app.register_blueprint(customer_bp)
app.register_blueprint(staff_bp)


@app.route("/")
def landing():
    # If staff/admin is already logged in, do not show landing page again.
    if session.get("staff_id"):
        return redirect(url_for("staff.dashboard"))

    return render_template("landing.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
