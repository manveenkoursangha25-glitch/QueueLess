
import os
from dotenv import load_dotenv
import hmac
from datetime import timedelta
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    session,
    flash
)

from tcp_client import send_request
from flask_wtf.csrf import CSRFProtect

load_dotenv(".env.local")
app = Flask(__name__)
csrf = CSRFProtect(app)

# Session security
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "local-development-only-change-this"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    ),
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30)
)


# Admin credentials come from environment variables.
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")


def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return wrapper


# ---------------- PUBLIC CUSTOMER ROUTES ----------------

@app.route("/")
def home():

    return render_template("welcome.html")


@app.route("/customer")
def customer():

    return render_template("index.html")


@app.route("/book", methods=["POST"])
def book_token():

    customer = request.form.get("customer", "").strip()
    service = request.form.get("service", "").strip()
    priority = request.form.get("priority") == "yes"

    if not customer or not service:

        return render_template(
            "index.html",
            error="Please enter your name and select a service."
        )

    try:

        response = send_request({
            "action": "register",
            "customer": customer,
            "service": service,
            "priority": priority
        })

        if "error" in response:

            return render_template(
                "index.html",
                error=response["error"]
            )

        token = response["token"]
        cancel_secret = response["cancel_secret"]

        return render_template(
            "index.html",
            success={
                "token": token["token"],
                "customer": token["customer"],
                "service": token["service"],
                "priority": token["priority"],
                "cancel_secret": cancel_secret
            }
        )

    except Exception as error:

        print("Booking error:", error)

        return render_template(
            "index.html",
            error="Unable to connect to QueueLess server."
        )


@app.route("/track", methods=["POST"])
def track_token():

    token_id = request.form.get("token", "").strip().upper()

    if not token_id:

        return render_template(
            "index.html",
            error="Please enter your token number."
        )

    try:

        response = send_request({
            "action": "status",
            "token": token_id
        })

        if "error" in response:

            return render_template(
                "index.html",
                error=response["error"]
            )

        return render_template(
            "index.html",
            tracking=response
        )

    except Exception as error:

        print("Tracking error:", error)

        return render_template(
            "index.html",
            error="Unable to connect to QueueLess server."
        )


@app.route("/track-status")
def track_status():

    token_id = request.args.get("token", "").strip().upper()

    try:

        response = send_request({
            "action": "status",
            "token": token_id
        })

        return jsonify(response)

    except Exception as error:

        print("Live tracking error:", error)

        return jsonify({
            "error": "Unable to fetch token status."
        }), 500


@app.route("/cancel", methods=["POST"])
def cancel_token():

    token_id = request.form.get("token", "").strip().upper()
    cancel_secret = request.form.get("cancel_secret", "")

    if not token_id or not cancel_secret:

        return jsonify({
            "error": "Token number and private cancellation code are required."
        }), 400

    try:

        response = send_request({
            "action": "cancel",
            "token": token_id,
            "cancel_secret": cancel_secret
        })

        return jsonify(response)

    except Exception as error:

        print("Cancellation error:", error)

        return jsonify({
            "error": "Unable to cancel token."
        }), 500


# ---------------- ADMIN LOGIN ----------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    if not ADMIN_USERNAME or not ADMIN_PASSWORD:

        return (
            "Admin login is not configured. "
            "Set ADMIN_USERNAME and ADMIN_PASSWORD environment variables.",
            503
        )

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        username_valid = hmac.compare_digest(
            username,
            ADMIN_USERNAME
        )

        password_valid = hmac.compare_digest(
            password,
            ADMIN_PASSWORD
        )

        if username_valid and password_valid:

            session.clear()
            session["admin_logged_in"] = True
            session.permanent = True

            return redirect(url_for("admin"))

        flash("Incorrect username or password.")

    return render_template("login.html")


@app.route("/admin/logout")
def admin_logout():

    session.clear()

    return redirect(url_for("admin_login"))


# ---------------- PROTECTED ADMIN DASHBOARD ----------------

@app.route("/admin")
@admin_required
def admin():

    return render_template("admin.html")


@app.route("/admin/waiting")
@admin_required
def admin_waiting():

    try:

        response = send_request({"action": "waiting"})

        return jsonify(response)

    except Exception as error:

        print("Waiting queue error:", error)

        return jsonify({
            "error": "Unable to load waiting queue."
        }), 500


@app.route("/admin/current")
@admin_required
def admin_current():

    try:

        response = send_request({"action": "current"})

        return jsonify(response)

    except Exception as error:

        print("Current customer error:", error)

        return jsonify({
            "error": "Unable to load current customer."
        }), 500


@app.route("/admin/summary")
@admin_required
def admin_summary():

    try:

        response = send_request({"action": "summary"})

        return jsonify(response)

    except Exception as error:

        print("Summary error:", error)

        return jsonify({
            "error": "Unable to load queue summary."
        }), 500


@app.route("/admin/analytics")
@admin_required
def admin_analytics():

    try:

        response = send_request({"action": "analytics"})

        return jsonify(response)

    except Exception as error:

        print("Analytics error:", error)

        return jsonify({
            "error": "Unable to load queue analytics."
        }), 500


@app.route("/admin/service-analytics")
@admin_required
def admin_service_analytics():

    try:

        response = send_request({
            "action": "service_analytics"
        })

        return jsonify(response)

    except Exception as error:

        print("Service analytics error:", error)

        return jsonify({
            "error": "Unable to load service-wise analytics."
        }), 500


@app.route("/admin/peak-hour-analytics")
@admin_required
def admin_peak_hour_analytics():

    try:

        response = send_request({
            "action": "peak_hour_analytics"
        })

        return jsonify(response)

    except Exception as error:

        print("Peak-hour analytics error:", error)

        return jsonify({
            "error": "Unable to load peak-hour analytics."
        }), 500


@app.route("/admin/history")
@admin_required
def admin_history():

    try:

        response = send_request({"action": "history"})

        return jsonify(response)

    except Exception as error:

        print("History error:", error)

        return jsonify({
            "error": "Unable to load queue history."
        }), 500


@app.route("/admin/call-next", methods=["POST"])
@admin_required
def admin_call_next():

    try:

        response = send_request({"action": "call_next"})

        return jsonify(response)

    except Exception as error:

        print("Call next error:", error)

        return jsonify({
            "error": "Unable to call next customer."
        }), 500


@app.route("/admin/complete", methods=["POST"])
@admin_required
def admin_complete():

    try:

        response = send_request({"action": "complete"})

        return jsonify(response)

    except Exception as error:

        print("Complete service error:", error)

        return jsonify({
            "error": "Unable to complete service."
        }), 500


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
