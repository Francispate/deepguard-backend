import os

from flask import Flask
from flask_cors import CORS

from config import Config
from extensions import db, bcrypt, limiter
from routes.auth_routes import auth_bp
from routes.predict_routes import predict_bp
from routes.admin_routes import admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    app.register_blueprint(auth_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(admin_bp)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    with app.app_context():
        db.create_all()
        _seed_admin()

    @app.route("/")
    def health():
        return {"status": "ok", "service": "DeepGuard backend"}

    return app


def _seed_admin():
    """
    Creates one admin account on first run, IF SEED_ADMIN_EMAIL and
    SEED_ADMIN_PASSWORD are set in .env and no admin exists yet.
    This is the only way to get an admin account, since /register
    always creates role='user' accounts (by design, so nobody can
    register themselves as admin from the frontend).
    """
    from models import User
    from auth import hash_password

    admin_email = os.getenv("SEED_ADMIN_EMAIL")
    admin_password = os.getenv("SEED_ADMIN_PASSWORD")
    if not admin_email or not admin_password:
        return
    if User.query.filter_by(role="admin").first():
        return

    admin = User(
        username=os.getenv("SEED_ADMIN_USERNAME", "admin"),
        email=admin_email.strip().lower(),
        password_hash=hash_password(admin_password),
        role="admin",
    )
    db.session.add(admin)
    db.session.commit()
    print(f"[DeepGuard] Seeded admin account: {admin_email}")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5001)
