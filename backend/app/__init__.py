"""
Flask application factory for SignBridge AI.
"""

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from app.models.database import init_db
from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.gestures import gestures_bp
from app.routes.predict import predict_bp
from app.routes.translations import translations_bp


def create_app(config_object=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", ["*"])}},
        supports_credentials=True,
    )

    init_db(app.config["DATABASE_PATH"])

    if not app.config.get("TESTING"):
        from ml.predict import get_predictor

        get_predictor(app.config["MODEL_PATH"], app.config["MODEL_META_PATH"])

    app.register_blueprint(auth_bp)
    app.register_blueprint(gestures_bp)
    app.register_blueprint(translations_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(admin_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify(
            {
                "status": "ok",
                "service": "SignBridge AI Backend",
                "version": "1.0.0",
            }
        ), 200

    return app
