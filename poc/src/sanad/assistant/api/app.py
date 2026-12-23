"""Customer assistant API. Run: uvicorn --factory sanad.assistant.api.app:create_app"""
from fastapi import FastAPI

from ...shared.config import Settings
from ...shared.web import health
from ...shared.web.access import demo_sign_in
from ...shared.web.rate_limit import RateLimiter
from ..bootstrap import build_services, warm_up, with_policies
from .controllers.chat_controller import ChatController
from .controllers.desk_controller import DeskController
from .controllers.feedback_controller import FeedbackController
from .controllers.policy_controller import PolicyController
from .routes import chat, desk, pages, policies


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad customer assistant")
    app.state.settings, app.state.rate_limiter = settings, RateLimiter()
    services = with_policies(build_services(settings), settings)
    warm_up(services)
    app.state.chat, app.state.policies = ChatController(services.assistant), PolicyController(services.policies)
    app.state.desk, app.state.feedback = DeskController(services.desk, settings), FeedbackController(services.feedback)
    for router in (health.router, pages.router, desk.router, policies.router, demo_sign_in(settings), chat.router):
        app.include_router(router)
    return app
