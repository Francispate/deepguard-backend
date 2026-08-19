import re

from flask import Blueprint, request, jsonify

from extensions import db, limiter
from models import User
from auth import hash_password, check_password, generate_token

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not username or len(username) < 2:
        return jsonify({"success": False, "message": "Username must be at least 2 characters."}), 400
    if not email or not EMAIL_RE.match(email):
        return jsonify({"success": False, "message": "Enter a valid email address."}), 400
    if not password or len(password) < 8:
        return jsonify({"success": False, "message": "Password must be at least 8 characters."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "An account with that email already exists."}), 409

    # role is always 'user' here — admins can only be created via the
    # SEED_ADMIN_* env vars in app.py, never through this endpoint.
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role="user",
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({"success": True, "message": "Account created."}), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not check_password(user.password_hash, password):
        return jsonify({"success": False, "message": "Invalid email or password."}), 401

    token = generate_token(user)

    return jsonify({
        "success": True,
        "token": token,
        "user": user.to_dict(),
    }), 200
