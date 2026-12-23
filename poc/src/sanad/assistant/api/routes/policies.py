from fastapi import APIRouter, Request

from ..schemas import PolicyStatusView

router = APIRouter(tags=["policies"])


@router.get("/policies")
def policy_status(request: Request) -> PolicyStatusView:
    return request.app.state.policies.status()
