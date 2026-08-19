from flask import Blueprint, jsonify

from models import User, Scan
from auth import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _user_with_stats(user):
    """User dict plus scan_count and last_scan_at, for the admin dashboard."""
    data = user.to_dict()
    scans = user.scans  # relationship from models.py (backref, cascade delete)
    data["scan_count"] = len(scans)
    data["fake_count"] = sum(1 for s in scans if s.result == "fake")
    data["real_count"] = sum(1 for s in scans if s.result == "real")
    last = max(scans, key=lambda s: s.scanned_at) if scans else None
    data["last_scan_at"] = last.scanned_at.isoformat() if last else None
    return data


@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"success": True, "users": [_user_with_stats(u) for u in users]}), 200


@admin_bp.route("/scans", methods=["GET"])
@admin_required
def list_scans():
    scans = Scan.query.order_by(Scan.scanned_at.desc()).all()
    return jsonify({"success": True, "scans": [s.to_dict() for s in scans]}), 200


@admin_bp.route("/summary", methods=["GET"])
@admin_required
def summary():
    """Aggregate stats for the admin dashboard header tiles."""
    total_users = User.query.count()
    total_scans = Scan.query.count()
    fake_scans = Scan.query.filter_by(result="fake").count()
    real_scans = Scan.query.filter_by(result="real").count()
    return jsonify({
        "success": True,
        "total_users": total_users,
        "total_scans": total_scans,
        "fake_scans": fake_scans,
        "real_scans": real_scans,
    }), 200
