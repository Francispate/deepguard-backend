import datetime
from functools import wraps

import jwt
from flask import request, jsonify, current_app

from extensions import bcrypt


def hash_password(password):
    return bcrypt.generate_password_hash(password).decode("utf-8")


def check_password(password_hash, password):
    return bcrypt.check_password_hash(password_hash, password)


def generate_token(user):
    payload = {
        "user_id": user.id,
        "role": user.role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=current_app.config["JWT_EXP_HOURS"]),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def _authenticate():
    """Validates the Authorization header. Returns (user, error_response)."""
    from models import User  # local import avoids circular import at module load time

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None, (jsonify({"success": False, "message": "Missing auth token"}), 401)

    token = auth_header.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return None, (jsonify({"success": False, "message": "Token expired"}), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify({"success": False, "message": "Invalid token"}), 401)

    user = User.query.get(payload["user_id"])
    if not user:
        return None, (jsonify({"success": False, "message": "User not found"}), 401)

    return user, None


def token_required(f):
    """Any logged-in user (user or admin) may call the route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user, error = _authenticate()
        if error:
            return error
        request.current_user = user
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Only users with role == 'admin' may call the route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user, error = _authenticate()
        if error:
            return error
        if user.role != "admin":
            return jsonify({"success": False, "message": "Admin access required"}), 403
        request.current_user = user
        return f(*args, **kwargs)
    return decorated
