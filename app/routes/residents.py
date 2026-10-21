from flask import Blueprint, request, jsonify

from app import db
from app.models import Resident, normalize_plate

residents_bp = Blueprint("residents", __name__)


@residents_bp.route("", methods=["GET"])
def list_residents():
    q = request.args.get("q", "").strip()
    query = Resident.query
    if q:
        like = f"%{q.upper()}%"
        query = query.filter(
            db.or_(
                Resident.name.ilike(like),
                Resident.plate_display.ilike(like),
                Resident.address.ilike(like),
            )
        )
    residents = query.order_by(Resident.name).all()
    return jsonify([r.to_dict() for r in residents])


@residents_bp.route("/<int:resident_id>", methods=["GET"])
def get_resident(resident_id):
    resident = Resident.query.get_or_404(resident_id)
    return jsonify(resident.to_dict())


@residents_bp.route("", methods=["POST"])
def create_resident():
    data = request.get_json(force=True)
    for field in ("plate", "name", "phone", "address", "national_id",
                  "vehicle_color", "vehicle_type"):
        if not data.get(field):
            return jsonify({"error": f"'{field}' is required"}), 400

    normalized = normalize_plate(data["plate"])
    if Resident.query.filter_by(plate_normalized=normalized).first():
        return jsonify({"error": "A resident with this plate already exists"}), 409

    resident = Resident(
        name=data["name"],
        phone=data["phone"],
        address=data["address"],
        national_id=data["national_id"],
        vehicle_color=data["vehicle_color"],
        vehicle_type=data["vehicle_type"],
    )
    resident.set_plate(data["plate"])
    db.session.add(resident)
    db.session.commit()
    return jsonify(resident.to_dict()), 201


@residents_bp.route("/<int:resident_id>", methods=["PATCH"])
def update_resident(resident_id):
    resident = Resident.query.get_or_404(resident_id)
    data = request.get_json(force=True)

    if "plate" in data:
        resident.set_plate(data["plate"])
    for field in ("name", "phone", "address", "national_id",
                  "vehicle_color", "vehicle_type"):
        if field in data:
            setattr(resident, field, data[field])

    db.session.commit()
    return jsonify(resident.to_dict())


@residents_bp.route("/<int:resident_id>", methods=["DELETE"])
def delete_resident(resident_id):
    resident = Resident.query.get_or_404(resident_id)
    db.session.delete(resident)
    db.session.commit()
    return "", 204
