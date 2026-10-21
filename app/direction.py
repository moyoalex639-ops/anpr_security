from app.models import ScanLog


def infer_direction(plate_normalized: str) -> str:
    """First time a plate is ever seen, it's coming IN. After that, each
    scan alternates relative to the plate's own last scan, regardless of
    which physical device saw it."""
    last = (
        ScanLog.query.filter_by(plate_normalized=plate_normalized)
        .order_by(ScanLog.timestamp.desc())
        .first()
    )
    if last is None or last.direction == "out":
        return "in"
    return "out"
