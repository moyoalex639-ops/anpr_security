from datetime import datetime

from flask import Blueprint, request, jsonify

from app.models import ScanLog

logs_bp = Blueprint("logs", __name__)


@logs_bp.route("", methods=["GET"])
def list_logs():
    query = ScanLog.query

    plate = request.args.get("plate")
    if plate:
        query = query.filter(ScanLog.plate_display.ilike(f"%{plate.upper()}%"))

    direction = request.args.get("direction")
    if direction:
        query = query.filter_by(direction=direction)

    match_type = request.args.get("match_type")
    if match_type:
        query = query.filter_by(match_type=match_type)

    date_from = request.args.get("from")
    if date_from:
        query = query.filter(ScanLog.timestamp >= datetime.fromisoformat(date_from))

    date_to = request.args.get("to")
    if date_to:
        query = query.filter(ScanLog.timestamp <= datetime.fromisoformat(date_to))

    page = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 50)), 200)

    pagination = query.order_by(ScanLog.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify(
        {
            "logs": [log.to_dict() for log in pagination.items],
            "page": page,
            "per_page": per_page,
            "total": pagination.total,
            "total_pages": pagination.pages,
        }
    )
