from ...bootstrap import CampaignServices
from ...domain.models import Campaign, Staff
from ..schemas import AgentReplyView, ApprovalForm, CampaignView, LiveOfferView, ManagerMessage, ProductView, SummaryView


class CampaignController:
    def __init__(self, services: CampaignServices):
        self.agent, self.release, self.catalogue = services.agent, services.release, services.catalogue

    def start(self, staff: Staff) -> CampaignView:
        return self._view(self.agent.start(staff))

    def list_all(self, staff: Staff) -> list[SummaryView]:
        return [SummaryView.model_validate(c) for c in self.release.list_for(staff)]

    def show(self, campaign_id: str, staff: Staff) -> CampaignView:
        return self._view(self.release.open(campaign_id, staff))

    def message(self, campaign_id: str, staff: Staff, body: ManagerMessage) -> AgentReplyView:
        reply = self.agent.turn(campaign_id, staff.id, body.message)
        return AgentReplyView(reply=reply.text, tools_used=reply.tools_used, campaign=self._view(reply.campaign))

    def approve_as_manager(self, campaign_id: str, staff: Staff, body: ApprovalForm) -> CampaignView:
        return self._view(self.release.approve_as_manager(campaign_id, staff, body.version))

    def approve_as_lead(self, campaign_id: str, staff: Staff, body: ApprovalForm) -> CampaignView:
        return self._view(self.release.approve_as_lead(campaign_id, staff, body.version))

    def stop(self, campaign_id: str, staff: Staff) -> CampaignView:
        return self._view(self.release.stop(campaign_id, staff))

    def live_offers(self) -> list[LiveOfferView]:
        return [LiveOfferView.model_validate(offer) for offer in self.release.live_offers()]

    def _view(self, campaign: Campaign) -> CampaignView:
        view = CampaignView.model_validate(campaign)
        view.catalogue = [ProductView.model_validate(p) for p in self.catalogue.search(campaign.category, "")]
        return view
