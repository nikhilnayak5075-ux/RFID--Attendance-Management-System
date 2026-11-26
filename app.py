import os
from datetime import datetime, timezone

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "rfid.db")

os.makedirs(DATA_DIR, exist_ok=True)

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "change-this-secret-key"
)

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ---------------------------------------------------------
# Database Models
# ---------------------------------------------------------

class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    uid = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    holder_name = db.Column(
        db.String(120),
        nullable=False
    )

    department = db.Column(
        db.String(120),
        default=""
    )

    status = db.Column(
        db.String(20),
        default="Active"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    logs = db.relationship(
        "AccessLog",
        backref="card",
        lazy=True
    )


class AccessLog(db.Model):
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    card_id = db.Column(
        db.Integer,
        db.ForeignKey("card.id"),
        nullable=True
    )

    uid = db.Column(
        db.String(64),
        nullable=False
    )

    action = db.Column(
        db.String(30),
        nullable=False
    )

    result = db.Column(
        db.String(30),
        nullable=False
    )

    timestamp = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# ---------------------------------------------------------
# Database Initialization
# ---------------------------------------------------------

def init_db():

    os.makedirs(DATA_DIR, exist_ok=True)

    with app.app_context():

        db.create_all()

        # Add demo cards only when database is empty
        if Card.query.count() == 0:

            demo_cards = [
                Card(
                    uid="A1B2C3D4",
                    holder_name="Rahul Sharma",
                    department="Electronics",
                    status="Active"
                ),

                Card(
                    uid="E5F6G7H8",
                    holder_name="Priya Singh",
                    department="IT",
                    status="Active"
                ),

                Card(
                    uid="DEMO0001",
                    holder_name="Demo User",
                    department="Engineering",
                    status="Blocked"
                )
            ]

            db.session.add_all(demo_cards)
            db.session.commit()


# ---------------------------------------------------------
# Dashboard
# ---------------------------------------------------------

@app.route("/")
def dashboard():

    cards = Card.query.order_by(
        Card.created_at.desc()
    ).all()

    logs = AccessLog.query.order_by(
        AccessLog.timestamp.desc()
    ).limit(10).all()

    today = datetime.now(timezone.utc).date()

    stats = {

        "total_cards":
            Card.query.count(),

        "active_cards":
            Card.query.filter_by(
                status="Active"
            ).count(),

        "today_access":
            AccessLog.query.filter(
                db.func.date(
                    AccessLog.timestamp
                ) == today
            ).count(),

        "denied":
            AccessLog.query.filter_by(
                result="Denied"
            ).count()
    }

    return render_template(
        "dashboard.html",
        cards=cards,
        logs=logs,
        stats=stats
    )


# ---------------------------------------------------------
# Manual RFID Scan
# ---------------------------------------------------------

@app.route("/scan", methods=["POST"])
def scan():

    uid = request.form.get(
        "uid",
        ""
    ).strip().upper()

    if not uid:

        flash(
            "Please enter an RFID UID.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    card = Card.query.filter_by(
        uid=uid
    ).first()

    if card and card.status == "Active":

        result = "Granted"
        action = "ENTRY"

        flash(
            f"Access granted: {card.holder_name}",
            "success"
        )

    elif card:

        result = "Denied"
        action = "BLOCKED"

        flash(
            f"Access denied: {card.holder_name}'s card is blocked.",
            "error"
        )

    else:

        result = "Denied"
        action = "UNKNOWN"

        flash(
            f"Access denied: unknown RFID UID {uid}.",
            "error"
        )

    access_log = AccessLog(
        card_id=card.id if card else None,
        uid=uid,
        action=action,
        result=result
    )

    db.session.add(access_log)
    db.session.commit()

    return redirect(
        url_for("dashboard")
    )


# ---------------------------------------------------------
# Add RFID Card
# ---------------------------------------------------------

@app.route("/cards/add", methods=["POST"])
def add_card():

    uid = request.form.get(
        "uid",
        ""
    ).strip().upper()

    holder_name = request.form.get(
        "holder_name",
        ""
    ).strip()

    department = request.form.get(
        "department",
        ""
    ).strip()

    if not uid or not holder_name:

        flash(
            "UID and holder name are required.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    existing_card = Card.query.filter_by(
        uid=uid
    ).first()

    if existing_card:

        flash(
            "That RFID UID already exists.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    new_card = Card(
        uid=uid,
        holder_name=holder_name,
        department=department,
        status="Active"
    )

    db.session.add(new_card)
    db.session.commit()

    flash(
        "RFID card registered successfully.",
        "success"
    )

    return redirect(
        url_for("dashboard")
    )


# ---------------------------------------------------------
# Activate / Block RFID Card
# ---------------------------------------------------------

@app.route(
    "/cards/<int:card_id>/toggle",
    methods=["POST"]
)
def toggle_card(card_id):

    card = Card.query.get_or_404(
        card_id
    )

    if card.status == "Active":

        card.status = "Blocked"

    else:

        card.status = "Active"

    db.session.commit()

    flash(
        f"{card.holder_name} card is now {card.status}.",
        "success"
    )

    return redirect(
        url_for("dashboard")
    )


# ---------------------------------------------------------
# RFID Hardware API
# ---------------------------------------------------------

@app.route(
    "/api/scan",
    methods=["POST"]
)
def api_scan():

    data = request.get_json(
        silent=True
    ) or {}

    uid = str(
        data.get("uid", "")
    ).strip().upper()

    if not uid:

        return jsonify({
            "ok": False,
            "error": "UID is required"
        }), 400

    card = Card.query.filter_by(
        uid=uid
    ).first()

    if card and card.status == "Active":

        result = "Granted"
        action = "ENTRY"

        message = (
            f"Access granted for "
            f"{card.holder_name}"
        )

    elif card:

        result = "Denied"
        action = "BLOCKED"

        message = "Card is blocked"

    else:

        result = "Denied"
        action = "UNKNOWN"

        message = "Unknown RFID card"

    access_log = AccessLog(
        card_id=card.id if card else None,
        uid=uid,
        action=action,
        result=result
    )

    db.session.add(access_log)
    db.session.commit()

    return jsonify({

        "ok": True,

        "uid": uid,

        "result": result,

        "action": action,

        "message": message,

        "holder":
            card.holder_name
            if card
            else None,

        "timestamp":
            access_log.timestamp.isoformat()
    })


# ---------------------------------------------------------
# Health Check
# ---------------------------------------------------------

@app.route("/health")
def health():

    return jsonify({
        "status": "ok",
        "service": "RFID Access System"
    })


# ---------------------------------------------------------
# IMPORTANT:
# Initialize database when Gunicorn imports app.py
# ---------------------------------------------------------

init_db()


# ---------------------------------------------------------
# Development Server
# ---------------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(
            os.getenv(
                "PORT",
                5000
            )
        ),
        debug=False
    )