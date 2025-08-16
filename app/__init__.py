from flask import Flask
from flask_wtf.csrf import generate_csrf
from app.config import configurations
from app.utils.blueprints import register_blueprint
from app.utils.extensions import init_extensions
from app.utils.error_handlers import register_error_handlers
from app.utils.caching import cache
from app.utils.logging import configure_logging
from dotenv import load_dotenv
import os

load_dotenv()


def create_app():
    """Create and configure the Flask application."""
    # Load environment variables and configurations
    config_env = os.getenv('ENV', 'development')
    config_class = configurations.get(config_env, configurations['development'])

    # Configure logging
    logger = configure_logging()

    # Initialize the Flask application
    app = Flask(__name__)

    # Apply configuration settings
    app.config.from_object(config_class)
    logger.info(f"Starting application with {config_env} configuration")

    # Initialize extensions
    init_extensions(app)

    # Add CSRF
    @app.after_request
    def add_csrf_headers(response):
        response.headers['X-CSRF-Token'] = generate_csrf()
        return response

    register_blueprint(app)
    register_error_handlers(app)
    cache.init_app(app)


    logger.info("Application initialization complete")
    return app
