import re
from datetime import datetime, timedelta

from app import db


def normalize_plate(raw_plate: str) -> str:
    """Strip spaces/punctuation and uppercase, so 'ab 12 cd' and 'AB-12-CD'
    match the same stored plate. Works for any country's plate format."""
    if not raw_plate:
        return ""
    return re.sub(r"[^A-Z0-9]", "", raw_plate.upper())


class Resident(db.Model):
    __tablename__ = "residents"

    id = db.Column(db.Integer, primary_key=True)
    plate_display = db.Column(db.String(20), nullable=False)
    plate_normalized = db.Column(db.String(20), nullable=False, unique=True, index=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    national_id = db.Column(db.String(30), nullable=False)
    # Nullable so rows created before this change survive the migration.
    vehicle_color = db.Column(db.String(30), nullable=True)  # e.g. "White"
    vehicle_type = db.Column(db.String(30), nullable=True)   # e.g. "Sedan"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_plate(self, raw_plate):
        self.plate_display = raw_plate.strip().upper()
        self.plate_normalized = normalize_plate(raw_plate)

    def to_dict(self):
        return {
            "id": self.id,
            "plate": self.plate_display,
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
            "national_id": self.national_id,
            "vehicle_color": self.vehicle_color,
            "vehicle_type": self.vehicle_type,
        }


class Visitor(db.Model):
    __tablename__ = "visitors"

    id = db.Column(db.Integer, primary_key=True)
    plate_display = db.Column(db.String(20), nullable=False)
    plate_normalized = db.Column(db.String(20), nullable=False, index=True)

    visitor_name = db.Column(db.String(120), nullable=False)
    visitor_phone = db.Column(db.String(30), nullable=True)
    visitor_national_id = db.Column(db.String(30), nullable=False)
    vehicle_color = db.Column(db.String(30), nullable=True)
    vehicle_type = db.Column(db.String(30), nullable=True)

    visiting_resident_id = db.Column(db.Integer, db.ForeignKey("residents.id"), nullable=False)
    visiting_resident = db.relationship("Resident")
    visiting_address = db.Column(db.String(255), nullable=False)

    approved_by = db.Column(db.String(120), nullable=False)
    approved_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)

    # active | departed | expired | overstayed
    status = db.Column(db.String(20), nullable=False, default="active")
    departed_at = db.Column(db.DateTime, nullable=True)

    def set_plate(self, raw_plate):
        self.plate_display = raw_plate.strip().upper()
        self.plate_normalized = normalize_plate(raw_plate)

    def is_expired(self):
        return datetime.utcnow() > self.expires_at

    def to_dict(self):
        return {
            "id": self.id,
            "plate": self.plate_display,
            "visitor_name": self.visitor_name,
            "visitor_phone": self.visitor_phone,
            "visitor_national_id": self.visitor_national_id,
            "vehicle_color": self.vehicle_color,
            "vehicle_type": self.vehicle_type,
            "visiting_resident_id": self.visiting_resident_id,
            "visiting_resident_name": self.visiting_resident.name if self.visiting_resident else None,
            "visiting_address": self.visiting_address,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "status": self.status,
            "departed_at": self.departed_at.isoformat() if self.departed_at else None,
        }


class ScanLog(db.Model):
    __tablename__ = "scan_logs"

    id = db.Column(db.Integer, primary_key=True)
    plate_display = db.Column(db.String(20), nullable=False)
    plate_normalized = db.Column(db.String(20), nullable=False, index=True)

    device_id = db.Column(db.String(120), nullable=False)
    direction = db.Column(db.String(3), nullable=False)  # "in" | "out"

    # resident | visitor | unmatched
    match_type = db.Column(db.String(20), nullable=False)
    matched_resident_id = db.Column(db.Integer, db.ForeignKey("residents.id"), nullable=True)
    matched_visitor_id = db.Column(db.Integer, db.ForeignKey("visitors.id"), nullable=True)

    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    matched_resident = db.relationship("Resident")
    matched_visitor = db.relationship("Visitor")

    def to_dict(self):
        return {
            "id": self.id,
            "plate": self.plate_display,
            "device_id": self.device_id,
            "direction": self.direction,
            "match_type": self.match_type,
            "matched_resident": self.matched_resident.to_dict() if self.matched_resident else None,
            "matched_visitor": self.matched_visitor.to_dict() if self.matched_visitor else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    # unmatched_plate | visitor_overstayed
    alert_type = db.Column(db.String(30), nullable=False)
    plate_display = db.Column(db.String(20), nullable=True)
    message = db.Column(db.String(255), nullable=False)
    device_id = db.Column(db.String(120), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    resolved = db.Column(db.Boolean, default=False)
    resolved_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "alert_type": self.alert_type,
            "plate": self.plate_display,
            "message": self.message,
            "device_id": self.device_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved": self.resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }
