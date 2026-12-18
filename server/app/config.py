"""Application configuration sourced from environment variables.

Calls load_dotenv() so variables defined in .env are available via os.environ.
Defines a Config class holding all settings. Required variables are validated
with Config.validate(); the application refuses to start if any are missing.
"""

import os
from dotenv import load_dotenv

# Load variables from .env into the environment (no-op if file is absent).
load_dotenv()


class Config:
    """Configuration read from environment variables.

    Required (missing or empty => RuntimeError at startup):
        DATABASE_URL, JWT_SECRET, TELEGRAM_BOT_TOKEN, CLOUDINARY_CLOUD_NAME,
        CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET

    Optional with defaults:
        JWT_EXPIRES_MINUTES -> 60
        CORS_ORIGINS -> local Vite origins and the deployed UniLink Mini App

    
    """

    # Required
    DATABASE_URL = os.environ.get("DATABASE_URL", "")
    JWT_SECRET = os.environ.get("JWT_SECRET", "")
    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "")
    CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "")
    CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "")
    DEV_AUTH_ENABLED = os.environ.get("DEV_AUTH_ENABLED", "false").lower() in {
        "1", "true", "yes",
    }

    # Optional with defaults
    JWT_EXPIRES_MINUTES = os.environ.get("JWT_EXPIRES_MINUTES", "60")
    CORS_ORIGINS = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:3000,http://localhost:3001,http://localhost:5173,"
        "https://uni-link-hkmqm3v1i-sudonerd.vercel.app",
    )

    # Optional; tests only. Deliberately not required here.
    # TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")

    LIKES_PER_DAY = int(os.environ.get("LIKES_PER_DAY", "30"))

    @classmethod
    def validate(cls):
        """Ensure all required environment variables are present and non-empty.

        Raises:
            RuntimeError: Listing every missing/empty required variable name.
        """
        required = (
            "DATABASE_URL", "JWT_SECRET", "TELEGRAM_BOT_TOKEN",
            "CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY",
            "CLOUDINARY_API_SECRET",
        )
        missing = [name for name in required if not getattr(cls, name)]
        if missing:
            raise RuntimeError(
                "Missing required environment variables: "
                + ", ".join(missing)
                + ". Copy .env.example to .env and fill in the real values."
            )

    # Pass cooldown in days - a user may pass again after this many days
    PASS_COOLDOWN_DAYS = int(os.environ.get("PASS_COOLDOWN_DAYS", "15"))
