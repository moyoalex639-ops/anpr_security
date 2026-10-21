from datetime import datetime, timedelta

from flask import Blueprint, request, jsonify, current_app

from app import db
from app.models import Visitor, Resident

visitors_bp = Blueprint("visitors", __name__)


@visitors_bp.route("", methods=["GET"])
def list_visitors():
    status = request.args.get("status")
    query = Visitor.query
    if status:
        query = query.filter_by(status=status)
    visitors = query.order_by(Visitor.approved_at.desc()).all()
    return jsonify([v.to_dict() for v in visitors])


@visitors_bp.route("/<int:visitor_id>", methods=["GET"])
def get_visitor(visitor_id):
    visitor = Visitor.query.get_or_404(visitor_id)
    return jsonify(visitor.to_dict())


@visitors_bp.route("", methods=["POST"])
def approve_visitor():
    """Called from the main device once the guard has phoned the house
    and gotten the go-ahead."""
    data = request.get_json(force=True)

    for field in ("plate", "visitor_name", "visiting_resident_id", "approved_by",
                  "visitor_national_id", "vehicle_color", "vehicle_type"):
        if not data.get(field):
            return jsonify({"error": f"'{field}' is required"}), 400

    resident = Resident.query.get(data["visiting_resident_id"])
    if not resident:
        return jsonify({"error": "visiting_resident_id does not match a known resident"}), 400

    now = datetime.utcnow()
    visitor = Visitor(
        visitor_name=data["visitor_name"],
        visitor_phone=data.get("visitor_phone"),
        visitor_national_id=data["visitor_national_id"],
        vehicle_color=data["vehicle_color"],
        vehicle_type=data["vehicle_type"],
        visiting_resident_id=resident.id,
        visiting_address=resident.address,
        approved_by=data["approved_by"],
        approved_at=now,
        expires_at=now + timedelta(hours=current_app.config["VISITOR_PASS_HOURS"]),
        status="active",
    )
    visitor.set_plate(data["plate"])

    db.session.add(visitor)
    db.session.commit()
    return jsonify(visitor.to_dict()), 201


@visitors_bp.route("/<int:visitor_id>", methods=["PATCH"])
def update_visitor(visitor_id):
    """Manual override, e.g. guard marks a visitor departed/cancelled by hand."""
    visitor = Visitor.query.get_or_404(visitor_id)
    data = request.get_json(force=True)

    if "status" in data:
        visitor.status = data["status"]
        if data["status"] == "departed" and not visitor.departed_at:
            visitor.departed_at = datetime.utcnow()

    db.session.commit()
    return jsonify(visitor.to_dict())
