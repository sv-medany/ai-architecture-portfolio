from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ....shared.security.tokens import Identity
from ....shared.web.access import signed_in_customer
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat")
def chat(body: ChatRequest, request: Request, customer: Annotated[Identity, Depends(signed_in_customer)]) -> ChatResponse:
    return request.app.state.chat.reply(body, customer.id)
