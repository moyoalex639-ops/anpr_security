"""Plate matching: exact match first, then a small edit-distance fallback
to absorb minor OCR mistakes (e.g. O/0, I/1, B/8 confusion), without being
tied to any one country's plate format.
"""
from datetime import datetime

from app.models import Resident, Visitor, normalize_plate


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr[j] = min(
                prev[j] + 1,       # deletion
                curr[j - 1] + 1,   # insertion
                prev[j - 1] + cost # substitution
            )
        prev = curr
    return prev[-1]


# Plates within this edit distance of a known plate are treated as a
# likely OCR misread of that plate, so long as the plate is reasonably
# long (short plates are too easy to confuse with each other).
FUZZY_MAX_DISTANCE = 1
FUZZY_MIN_LENGTH = 5


def find_resident_match(raw_plate: str):
    normalized = normalize_plate(raw_plate)
    if not normalized:
        return None

    resident = Resident.query.filter_by(plate_normalized=normalized).first()
    if resident:
        return resident

    if len(normalized) < FUZZY_MIN_LENGTH:
        return None

    best, best_distance = None, FUZZY_MAX_DISTANCE + 1
    for candidate in Resident.query.all():
        d = _levenshtein(normalized, candidate.plate_normalized)
        if d <= FUZZY_MAX_DISTANCE and d < best_distance:
            best, best_distance = candidate, d
    return best


def find_active_visitor_match(raw_plate: str):
    normalized = normalize_plate(raw_plate)
    if not normalized:
        return None

    now = datetime.utcnow()
    active_visitors = Visitor.query.filter(
        Visitor.status == "active", Visitor.expires_at >= now
    ).all()

    for v in active_visitors:
        if v.plate_normalized == normalized:
            return v

    if len(normalized) < FUZZY_MIN_LENGTH:
        return None

    best, best_distance = None, FUZZY_MAX_DISTANCE + 1
    for v in active_visitors:
        d = _levenshtein(normalized, v.plate_normalized)
        if d <= FUZZY_MAX_DISTANCE and d < best_distance:
            best, best_distance = v, d
    return best
