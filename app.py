from flask import Flask, render_template, request, send_file
import json
import io
from datetime import datetime
from generate_label import draw_label  # use draw_label from generate_label.py

app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    # Collect simple fields from the form
    data = {
        "sender_name": request.form.get("sender_name", ""),
        "sender_phone": request.form.get("sender_phone", ""),
        "sender_address": request.form.get("sender_address", ""),
        "receiver_name": request.form.get("receiver_name", ""),
        "receiver_phone": request.form.get("receiver_phone", ""),
        "receiver_address": request.form.get("receiver_address", ""),
        "tracking": request.form.get("tracking", ""),
        "order_id": request.form.get("order_id", ""),
        "qr_data": request.form.get("qr_data", ""),
        "title": request.form.get("title", ""),
        "marketplace": request.form.get("marketplace", ""),
        "printed_at": request.form.get("printed_at", datetime.now().strftime("%d/%m/%Y %H:%M")),
    }

    # Items sent as JSON string in hidden field items_json
    items_json = request.form.get("items_json", "[]")
    try:
        items = json.loads(items_json)
    except Exception:
        items = []
    data["items"] = items

    # Create PDF into buffer and return to user
    buf = io.BytesIO()
    draw_label(data, buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="label.pdf", mimetype="application/pdf")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
