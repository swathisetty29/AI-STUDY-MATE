from flask import Flask

from src.api.routes import register_routes
from src.core.config import BASE_DIR
from src.core.logging_config import configure_logging
from src.services.study_monitor import StudyMonitor


def create_app() -> Flask:
    """Application factory for the Flask backend."""
    configure_logging()

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )
    study_monitor = StudyMonitor()
    register_routes(app, study_monitor)
    return app
