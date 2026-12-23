"""URLs only: each route calls one controller method."""
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from ...domain.models import PolicyEditor
from ..dependencies import signed_in_editor
from ..schemas import DeskView, EditorView, LoginForm, PolicyUpload, PublishedView, ReviewDecision, ReviewResult, ReviewsView

router = APIRouter(prefix="/desk", tags=["policy desk"])
Editor = Annotated[PolicyEditor, Depends(signed_in_editor)]


@router.post("/login")
def login(form: LoginForm, request: Request, response: Response) -> EditorView:
    return request.app.state.desk.sign_in(form, response)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response) -> None:
    request.app.state.desk.sign_out(response)


@router.get("/me")
def me(editor: Editor) -> EditorView:
    return EditorView.model_validate(editor)


@router.get("/policies")
def documents(request: Request, editor: Editor) -> DeskView:
    return request.app.state.desk.now()


@router.post("/policies", status_code=202)
def publish(form: PolicyUpload, request: Request, editor: Editor) -> PublishedView:
    return request.app.state.desk.publish(form, editor)


@router.delete("/policies/{document}", status_code=202)
def withdraw(document: str, request: Request, editor: Editor) -> None:
    request.app.state.desk.withdraw(document, editor)


@router.get("/reviews")
def reviews(request: Request, editor: Editor) -> ReviewsView:
    return request.app.state.feedback.waiting()


@router.post("/reviews/{turn}")
def close_review(turn: int, decision: ReviewDecision, request: Request, editor: Editor) -> ReviewResult:
    return request.app.state.feedback.close(turn, decision, editor)
