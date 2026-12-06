from flask import Flask
from flask_cors import CORS

from .config import Config
from .routes import register_blueprints
from .services.prediction_stabilizer import get_stabilization_settings


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    get_stabilization_settings(app.config)
    allowed_origins = app.config.get("ALLOWED_ORIGINS", [])
    CORS(
        app,
        resources={r"/api/*": {"origins": allowed_origins}},
        supports_credentials=True,
    )
    register_blueprints(app)
    return app
