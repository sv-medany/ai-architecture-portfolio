from fastapi import APIRouter, Depends, Request

from ....shared.web.access import shop_only
from ..schemas import EventForm, OverviewView, RecommendationsView

router = APIRouter(tags=["personalization"], dependencies=[Depends(shop_only)])


@router.post("/events", status_code=202)
def record(form: EventForm, request: Request) -> None:
    request.app.state.personalization.record(form)


@router.get("/recommendations/{customer_id}")
def recommend(customer_id: str, request: Request) -> RecommendationsView:
    return request.app.state.personalization.recommend(customer_id)


@router.get("/overview")
def overview(request: Request) -> OverviewView:
    return request.app.state.personalization.overview()
