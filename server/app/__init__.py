"""Flask application factory.

create_app() builds and configures the Flask application instance and
registers all blueprints. Using a factory (instead of a module-level
``app = Flask(__name__)``) lets us create multiple app instances (e.g. for
tests or different configs) and avoids circular import issues.
"""

from flask import Flask
from flask_cors import CORS

from app.config import Config
from app.routes.auth import auth as auth_blueprint
from app.routes.profile import profile
from app.routes.browse import browse
from app.routes.like import like
from app.routes.match import match
from app.routes.safety import safety
from app.routes.health import health
from app.routes.admin import admin
from app.routes.photo import photo
from app.routes.keywords import keywords as keywords_blueprint
from app.services.cloudinary_service import configure_cloudinary


def create_app(test_config=None):
    """Construct and configure the Flask application.

    Args:
        test_config: Optional dict of configuration overrides applied on top
            of the environment-based Config. Intended for tests.

    Returns:
        Flask: The configured application instance.

    Raises:
        RuntimeError: If a required environment variable is missing or empty.
    """
    # Refuse to start if a required setting is missing.
    Config.validate()

    app = Flask(__name__)

    # Load configuration from the environment-backed Config class.
    app.config.from_mapping(
        DATABASE_URL=Config.DATABASE_URL,
        TEST_DATABASE_URL=Config.TEST_DATABASE_URL,
        JWT_SECRET=Config.JWT_SECRET,
        JWT_EXPIRES_MINUTES=Config.JWT_EXPIRES_MINUTES,
        TELEGRAM_BOT_TOKEN=Config.TELEGRAM_BOT_TOKEN,
        CLOUDINARY_CLOUD_NAME=Config.CLOUDINARY_CLOUD_NAME,
        CLOUDINARY_API_KEY=Config.CLOUDINARY_API_KEY,
        CLOUDINARY_API_SECRET=Config.CLOUDINARY_API_SECRET,
        DEV_AUTH_ENABLED=Config.DEV_AUTH_ENABLED,
        CORS_ORIGINS=Config.CORS_ORIGINS,
    )

    # Apply test overrides on top (tests can replace DATABASE_URL, etc.).
    if test_config:
        app.config.from_mapping(test_config)

    configure_cloudinary(app.config)

    # Enable CORS using CORS_ORIGINS split on commas. Never the wildcard "*".
    cors_origins = [
        origin.strip() for origin in app.config["CORS_ORIGINS"].split(",") if origin.strip()
    ]
    CORS(app, origins=cors_origins)

    # Initialize the database connection pool using the configured DATABASE_URL
    # (test_config overrides are already applied above, so tests get their own URL).
    from app.db.pool import init_pool

    init_pool(app.config["DATABASE_URL"])

    # Register blueprints.
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(profile)
    app.register_blueprint(browse)
    app.register_blueprint(like)
    app.register_blueprint(match)
    app.register_blueprint(safety)
    app.register_blueprint(health)
    app.register_blueprint(admin)
    app.register_blueprint(photo)
    app.register_blueprint(keywords_blueprint)

    return app
