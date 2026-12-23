"""Demo shop. Run: uvicorn --factory sanad.store.api.app:create_app --port 8080"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from ...shared.config import Settings
from ...shared.web import health
from ..bootstrap import build_store
from .controllers.store_controller import StoreController
from .routes import store

VIEWS = Path(__file__).parent / "views"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad demo shop")
    app.state.store = StoreController(build_store(settings), settings)
    for router in (health.router, store.router):
        app.include_router(router)
    app.mount("/", StaticFiles(directory=VIEWS, html=True))
    return app
