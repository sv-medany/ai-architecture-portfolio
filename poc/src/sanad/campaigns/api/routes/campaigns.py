from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from ....shared.web.access import shop_only
from ...domain.models import Permission, Staff
from ..dependencies import may, signed_in
from ..schemas import AgentReplyView, ApprovalForm, CampaignView, LiveOfferView, ManagerMessage, SummaryView

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
SignedIn = Annotated[Staff, Depends(signed_in)]
MayDraft = Annotated[Staff, Depends(may(Permission.DRAFT))]
MayApprove = Annotated[Staff, Depends(may(Permission.APPROVE))]
MayApproveBig = Annotated[Staff, Depends(may(Permission.APPROVE_BIG))]
MayStop = Annotated[Staff, Depends(may(Permission.STOP))]


@router.get("/live", dependencies=[Depends(shop_only)])
def live(request: Request) -> list[LiveOfferView]:
    return request.app.state.campaigns.live_offers()


@router.get("")
def list_campaigns(request: Request, staff: SignedIn) -> list[SummaryView]:
    return request.app.state.campaigns.list_all(staff)


@router.post("", status_code=201)
def start(request: Request, staff: MayDraft) -> CampaignView:
    return request.app.state.campaigns.start(staff)


@router.get("/{campaign_id}")
def show(campaign_id: UUID, request: Request, staff: SignedIn) -> CampaignView:
    return request.app.state.campaigns.show(str(campaign_id), staff)


@router.post("/{campaign_id}/messages")
def message(campaign_id: UUID, body: ManagerMessage, request: Request, staff: MayDraft) -> AgentReplyView:
    return request.app.state.campaigns.message(str(campaign_id), staff, body)


@router.post("/{campaign_id}/approval")
def approve(campaign_id: UUID, body: ApprovalForm, request: Request, staff: MayApprove) -> CampaignView:
    return request.app.state.campaigns.approve_as_manager(str(campaign_id), staff, body)


@router.post("/{campaign_id}/lead-approval")
def approve_as_lead(campaign_id: UUID, body: ApprovalForm, request: Request, staff: MayApproveBig) -> CampaignView:
    return request.app.state.campaigns.approve_as_lead(str(campaign_id), staff, body)


@router.post("/{campaign_id}/stop")
def stop(campaign_id: UUID, request: Request, staff: MayStop) -> CampaignView:
    return request.app.state.campaigns.stop(str(campaign_id), staff)
