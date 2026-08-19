import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-jwt-secret")
    JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", "24"))

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    # Production: set DATABASE_URL in Render dashboard (PostgreSQL)
    # Local: falls back to SQLite automatically
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'deepguard.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Changed from 'uploads' to 'private_uploads' — not served as static files
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "private_uploads")
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "mp4", "mov", "webm"}

    HF_API_URL = os.getenv("HF_API_URL", "")
    HF_API_TOKEN = os.getenv("HF_API_TOKEN", "")

    # Demo fallback: set USE_LOCAL_MODEL=true in .env to skip HF and run model locally
    USE_LOCAL_MODEL = os.getenv("USE_LOCAL_MODEL", "false").lower() == "true"

    # Production: set CORS_ORIGINS=https://deepguard.netlify.app in Render dashboard
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
