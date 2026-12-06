import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("FLASK_ENV", "development") == "development"
    JSON_SORT_KEYS = False
    ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", str(5 * 1024 * 1024)))
    RECOGNITION_STABILITY_WINDOW_SIZE = int(
        os.getenv("RECOGNITION_STABILITY_WINDOW_SIZE", "5")
    )
    RECOGNITION_STABILITY_MIN_VALID_FRAMES = int(
        os.getenv("RECOGNITION_STABILITY_MIN_VALID_FRAMES", "3")
    )
    RECOGNITION_STABILITY_MIN_AGREEMENT = float(
        os.getenv("RECOGNITION_STABILITY_MIN_AGREEMENT", "0.8")
    )
