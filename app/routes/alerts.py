from datetime import datetime

from flask import Blueprint, request, jsonify

from app import db
from app.models import Alert

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("", methods=["GET"])
def list_alerts():
    resolved = request.args.get("resolved")
    query = Alert.query
    if resolved is not None:
        query = query.filter_by(resolved=(resolved.lower() == "true"))
    alerts = query.order_by(Alert.created_at.desc()).all()
    return jsonify([a.to_dict() for a in alerts])


@alerts_bp.route("/<int:alert_id>/resolve", methods=["POST"])
def resolve_alert(alert_id):
    alert = Alert.query.get_or_404(alert_id)
    alert.resolved = True
    alert.resolved_at = datetime.utcnow()
    db.session.commit()
    return jsonify(alert.to_dict())
