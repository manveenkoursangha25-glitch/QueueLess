
from flask import Flask, render_template, request, jsonify
from tcp_client import send_request

app = Flask(__name__)


@app.route("/")
def home():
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
            return render_template("index.html", error=response["error"])

        token = response["token"]

        return render_template(
            "index.html",
            success={
                "token": token["token"],
                "customer": token["customer"],
                "service": token["service"],
                "priority": token["priority"]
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
            return render_template("index.html", error=response["error"])

        return render_template("index.html", tracking=response)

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
        return jsonify({"error": "Unable to fetch token status."}), 500


@app.route("/cancel", methods=["POST"])
def cancel_token():
    token_id = request.form.get("token", "").strip().upper()

    try:
        response = send_request({
            "action": "cancel",
            "token": token_id
        })
        return jsonify(response)

    except Exception as error:
        print("Cancellation error:", error)
        return jsonify({"error": "Unable to cancel token."}), 500


@app.route("/admin")
def admin():
    return render_template("admin.html")


@app.route("/admin/waiting")
def admin_waiting():
    try:
        response = send_request({"action": "waiting"})
        return jsonify(response)

    except Exception as error:
        print("Waiting queue error:", error)
        return jsonify({"error": "Unable to load waiting queue."}), 500


@app.route("/admin/current")
def admin_current():
    try:
        response = send_request({"action": "current"})
        return jsonify(response)

    except Exception as error:
        print("Current customer error:", error)
        return jsonify({"error": "Unable to load current customer."}), 500


@app.route("/admin/summary")
def admin_summary():
    try:
        response = send_request({"action": "summary"})
        return jsonify(response)

    except Exception as error:
        print("Summary error:", error)
        return jsonify({"error": "Unable to load queue summary."}), 500


@app.route("/admin/analytics")
def admin_analytics():
    try:
        response = send_request({"action": "analytics"})
        return jsonify(response)

    except Exception as error:
        print("Analytics error:", error)
        return jsonify({"error": "Unable to load queue analytics."}), 500


# Service-wise analytics
@app.route("/admin/service-analytics")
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


# NEW: Peak-hour analytics
@app.route("/admin/peak-hour-analytics")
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
def admin_history():
    try:
        response = send_request({"action": "history"})
        return jsonify(response)

    except Exception as error:
        print("History error:", error)
        return jsonify({"error": "Unable to load queue history."}), 500


@app.route("/admin/call-next", methods=["POST"])
def admin_call_next():
    try:
        response = send_request({"action": "call_next"})
        return jsonify(response)

    except Exception as error:
        print("Call next error:", error)
        return jsonify({"error": "Unable to call next customer."}), 500


@app.route("/admin/complete", methods=["POST"])
def admin_complete():
    try:
        response = send_request({"action": "complete"})
        return jsonify(response)

    except Exception as error:
        print("Complete service error:", error)
        return jsonify({"error": "Unable to complete service."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
