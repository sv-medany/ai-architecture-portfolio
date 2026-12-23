"""Staff portal and campaign agent. Run: uvicorn --factory sanad.campaigns.api.app:create_app --port 8001"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from ...shared.config import Settings
from ...shared.web import health
from ...shared.web.rate_limit import RateLimiter
from ..bootstrap import build_campaigns
from ..domain.rules import NotAllowed
from .controllers.campaign_controller import CampaignController
from .controllers.staff_controller import StaffController
from .routes import campaigns, staff

VIEWS = Path(__file__).parent / "views"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    services = build_campaigns(settings)
    app = FastAPI(title="Sanad campaigns")
    app.state.settings, app.state.rate_limiter, app.state.staff = settings, RateLimiter(limit=60), services.staff
    app.state.campaigns, app.state.staff_controller = CampaignController(services), StaffController(services.staff, settings)
    for router in (health.router, staff.router, campaigns.router):
        app.include_router(router)

    @app.exception_handler(NotAllowed)
    def not_allowed(_request: Request, error: NotAllowed) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=404 if "not found" in str(error) else 409)

    app.mount("/", StaticFiles(directory=VIEWS, html=True))
    return app
