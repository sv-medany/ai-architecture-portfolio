from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from ...domain.models import Staff
from ..dependencies import signed_in
from ..schemas import LoginForm, StaffView

router = APIRouter(tags=["staff"])


@router.post("/login")
def login(form: LoginForm, request: Request, response: Response) -> StaffView:
    return request.app.state.staff_controller.sign_in(form, response)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    request.app.state.staff_controller.sign_out(response)


@router.get("/me")
def me(staff: Annotated[Staff, Depends(signed_in)]) -> StaffView:
    return StaffView.model_validate(staff)
