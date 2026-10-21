from datetime import datetime

from app import db
from app.models import Visitor, Alert


def check_overstays():
    """Runs periodically. Any visitor still marked 'active' whose pass has
    expired without a departure scan gets flagged as overstayed, and an
    alert is created (picked up by the main device via /api/alerts or a
    push notification once FCM is wired in)."""
    now = datetime.utcnow()
    overdue = Visitor.query.filter(
        Visitor.status == "active", Visitor.expires_at < now
    ).all()

    for visitor in overdue:
        visitor.status = "overstayed"

        already_alerted = Alert.query.filter_by(
            alert_type="visitor_overstayed", plate_display=visitor.plate_display, resolved=False
        ).first()
        if not already_alerted:
            db.session.add(
                Alert(
                    alert_type="visitor_overstayed",
                    plate_display=visitor.plate_display,
                    message=(
                        f"Visitor {visitor.visitor_name} ({visitor.plate_display}) "
                        f"has overstayed their 48h pass and has not been scanned leaving. "
                        f"Visiting: {visitor.visiting_resident.name if visitor.visiting_resident else 'unknown'} "
                        f"at {visitor.visiting_address}."
                    ),
                )
            )

    if overdue:
        db.session.commit()
