import os
import uuid

from flask import Blueprint, request, jsonify, current_app

from extensions import db
from models import Scan
from auth import token_required
from services.prediction_service import run_prediction

predict_bp = Blueprint("predict", __name__)

IMAGE_EXTS = {"png", "jpg", "jpeg"}
VIDEO_EXTS = {"mp4", "mov", "webm"}


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


@predict_bp.route("/predict", methods=["POST"])
@token_required
def predict():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file provided."}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"success": False, "message": "No file selected."}), 400

    original_name = file.filename
    ext = _extension(original_name)

    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        return jsonify({
            "success": False,
            "message": "Unsupported file type. Allowed: " + ", ".join(sorted(current_app.config["ALLOWED_EXTENSIONS"])),
        }), 400

    media_type = "image" if ext in IMAGE_EXTS else "video"

    # UUID filename — prevents collisions between users uploading same-named
    # files and blocks path-traversal via crafted filenames (Task 6).
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file.save(save_path)

    try:
        result, confidence = run_prediction(save_path, media_type)
    except Exception as e:
        current_app.logger.exception("Prediction failed")
        return jsonify({"success": False, "message": "Prediction failed. Please try again."}), 500

    scan = Scan(
        user_id=request.current_user.id,
        filename=original_name,   # show user's original name in history, not the UUID
        media_type=media_type,
        result=result,
        confidence=confidence,
    )
    db.session.add(scan)
    db.session.commit()

    return jsonify({
        "result": result,
        "confidence": confidence,
        "media_type": media_type,
    }), 200
