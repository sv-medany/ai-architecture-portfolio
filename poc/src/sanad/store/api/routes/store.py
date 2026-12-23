from fastapi import APIRouter, Request

from ..schemas import EventForm, HomeView, PageSettings, ServiceStateView

router = APIRouter(prefix="/api", tags=["shop"])


@router.get("/home")
def home(request: Request, customer: str = "guest") -> HomeView:
    return request.app.state.store.home(customer)


@router.post("/events", status_code=202)
def record(form: EventForm, request: Request) -> None:
    request.app.state.store.record(form)


@router.get("/customers")
def customers(request: Request) -> dict:
    return request.app.state.store.customers()


@router.get("/system")
def system(request: Request) -> list[ServiceStateView]:
    return request.app.state.store.system()


@router.get("/settings")
def settings(request: Request) -> PageSettings:
    return request.app.state.store.page_settings()
