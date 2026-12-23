"""Recommendation service. Run: uvicorn --factory sanad.personalization.api.app:create_app --port 8002"""
from fastapi import FastAPI

from ...shared.config import Settings
from ...shared.web import health
from ..bootstrap import build_personalization, with_demo_history
from .controllers.personalization_controller import PersonalizationController
from .routes import personalization


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad recommendations")
    app.state.settings = settings
    app.state.personalization = PersonalizationController(with_demo_history(build_personalization(settings), settings), collect_now=not settings.kafka_servers)
    for router in (health.router, personalization.router):
        app.include_router(router)
    return app
