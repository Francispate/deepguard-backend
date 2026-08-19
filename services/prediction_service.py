"""
Prediction service for DeepGuard.
Current state: STUB active (random result).
Switch to real model:
  - Option A: set HF_API_URL + HF_API_TOKEN in .env after Hugging Face deploy
  - Option B: set USE_LOCAL_MODEL=true in .env after saving model to backend/model/
"""

import os
import random


def run_prediction(file_path: str, media_type: str):
    """
    Entry point called by predict_routes.py.
    Returns (result, confidence) — result is 'real' or 'fake', confidence is 0.0–1.0.
    """
    from flask import current_app

    use_local = current_app.config.get("USE_LOCAL_MODEL", False)
    hf_url = current_app.config.get("HF_API_URL", "")

    # Step 1: face detection routing (image only)
    if media_type == "image":
        face_found = _has_face(file_path)
    else:
        face_found = True  # for video, assume face present and use MesoNet path

    # Step 2: choose prediction path
    if use_local:
        result, confidence = _predict_local(file_path, media_type)
    elif hf_url:
        result, confidence = _predict_huggingface(file_path, media_type)
    else:
        # STUB — remove once HF_API_URL is set or USE_LOCAL_MODEL=true
        confidence = random.random()
        result = "fake" if confidence > 0.5 else "real"
        if result == "real":
            confidence = 1 - confidence

    return result, round(confidence, 4)


def _has_face(file_path: str) -> bool:
    """Returns True if OpenCV detects at least one face in the image."""
    try:
        import cv2
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        img = cv2.imread(file_path)
        if img is None:
            return False
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        return len(faces) > 0
    except Exception:
        return True  # if OpenCV fails, don't block prediction — assume face


def _predict_huggingface(file_path: str, media_type: str):
    """Calls the trained MesoNet model on Hugging Face. Blocked until Task 10 (HF deploy)."""
    import requests
    from flask import current_app

    hf_url = current_app.config["HF_API_URL"]
    hf_token = current_app.config["HF_API_TOKEN"]

    with open(file_path, "rb") as f:
        response = requests.post(
            hf_url,
            headers={"Authorization": f"Bearer {hf_token}"},
            files={"file": f},
            timeout=30,
        )
    response.raise_for_status()
    data = response.json()

    # Adjust keys to match your HF Space's actual response shape.
    # Common Gradio shape: [{"label": "fake", "score": 0.91}, {"label": "real", "score": 0.09}]
    # Custom shape: {"result": "fake", "confidence": 0.91}
    if isinstance(data, list):
        top = max(data, key=lambda x: x["score"])
        return top["label"], float(top["score"])
    else:
        return data["result"], float(data["confidence"])


def _predict_local(file_path: str, media_type: str):
    """
    Runs the model locally — no network needed. Good for demo fallback.
    Blocked until model file is saved to backend/model/ after Colab training (Task 9).
    Uncomment the framework block that matches what you trained with.
    """

    # ── Keras / TensorFlow ───────────────────────────────────────────
    # import numpy as np
    # from PIL import Image
    # import tensorflow as tf
    # model_path = os.path.join(os.path.dirname(__file__), "..", "model", "mesonet.h5")
    # model = tf.keras.models.load_model(model_path)
    # img = Image.open(file_path).convert("RGB").resize((256, 256))
    # x = np.expand_dims(np.array(img) / 255.0, axis=0)
    # confidence = float(model.predict(x)[0][0])
    # result = "fake" if confidence > 0.5 else "real"
    # return result, confidence

    # ── PyTorch ──────────────────────────────────────────────────────
    # import torch
    # import torchvision.transforms as T
    # from PIL import Image
    # model_path = os.path.join(os.path.dirname(__file__), "..", "model", "mesonet.pt")
    # model = torch.load(model_path, map_location="cpu")
    # model.eval()
    # transform = T.Compose([T.Resize((256, 256)), T.ToTensor()])
    # img = Image.open(file_path).convert("RGB")
    # x = transform(img).unsqueeze(0)
    # with torch.no_grad():
    #     confidence = float(torch.sigmoid(model(x))[0][0])
    # result = "fake" if confidence > 0.5 else "real"
    # return result, confidence

    # Fallback until model file exists
    confidence = random.random()
    result = "fake" if confidence > 0.5 else "real"
    return result, confidence
