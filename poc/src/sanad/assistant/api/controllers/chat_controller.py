from ....shared.dates import today_in_riyadh
from ...services.assistant_service import AssistantService
from ...domain.models import ChatContext
from ..schemas import ChatRequest, ChatResponse, TraceView


class ChatController:
    def __init__(self, assistant: AssistantService):
        self.assistant = assistant

    def reply(self, request: ChatRequest, customer_id: str) -> ChatResponse:
        reply = self.assistant.chat(request.message, ChatContext(customer_id, request.conversation, today_in_riyadh()))
        return ChatResponse(answer=reply.answer, turn=reply.turn, trace=TraceView.model_validate(reply.trace))
