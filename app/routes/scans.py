from datetime import datetime

from flask import Blueprint, request, jsonify

from app import db
from app.models import ScanLog, Alert, normalize_plate
from app.matching import find_resident_match, find_active_visitor_match
from app.direction import infer_direction

scans_bp = Blueprint("scans", __name__)


@scans_bp.route("", methods=["POST"])
def scan_plate():
    """Called by any scanner app (dedicated device or phone) every time a
    plate is read off the live camera feed."""
    data = request.get_json(force=True)
    raw_plate = data.get("plate", "").strip()
    device_id = data.get("device_id", "unknown-device")

    if not raw_plate:
        return jsonify({"error": "'plate' is required"}), 400

    normalized = normalize_plate(raw_plate)
    direction = infer_direction(normalized)

    resident = find_resident_match(raw_plate)
    if resident:
        log = ScanLog(
            plate_display=raw_plate.strip().upper(),
            plate_normalized=normalized,
            device_id=device_id,
            direction=direction,
            match_type="resident",
            matched_resident_id=resident.id,
        )
        db.session.add(log)
        db.session.commit()
        return jsonify(
            {
                "match_type": "resident",
                "direction": direction,
                "resident": resident.to_dict(),
            }
        )

    visitor = find_active_visitor_match(raw_plate)
    if visitor:
        log = ScanLog(
            plate_display=raw_plate.strip().upper(),
            plate_normalized=normalized,
            device_id=device_id,
            direction=direction,
            match_type="visitor",
            matched_visitor_id=visitor.id,
        )
        db.session.add(log)

        # A visitor being scanned "out" means they've left - close their pass.
        if direction == "out":
            visitor.status = "departed"
            visitor.departed_at = datetime.utcnow()

        db.session.commit()
        return jsonify(
            {
                "match_type": "visitor",
                "direction": direction,
                "visitor": visitor.to_dict(),
            }
        )

    # No match at all - log it and raise an alert for the main device.
    log = ScanLog(
        plate_display=raw_plate.strip().upper(),
        plate_normalized=normalized,
        device_id=device_id,
        direction=direction,
        match_type="unmatched",
    )
    db.session.add(log)

    alert = Alert(
        alert_type="unmatched_plate",
        plate_display=raw_plate.strip().upper(),
        device_id=device_id,
        message=f"Unrecognized plate {raw_plate.strip().upper()} scanned at {device_id}.",
    )
    db.session.add(alert)
    db.session.commit()

    return jsonify(
        {
            "match_type": "unmatched",
            "direction": direction,
            "alert_id": alert.id,
        }
    ), 200
