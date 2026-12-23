"""Human release steps. No model runs here, and the agent can't call them."""
from ..domain.models import Campaign, CampaignSummary, LiveOffer, Permission, Staff, VersionStatus
from ..domain.repositories import CampaignRepository
from ..domain.rules import NotAllowed, approve_as_lead, approve_as_manager


class ReleaseService:
    def __init__(self, campaigns: CampaignRepository):
        self.campaigns = campaigns

    def list_for(self, staff: Staff) -> list[CampaignSummary]:
        return self.campaigns.for_lead() if staff.may(Permission.APPROVE_BIG) else self.campaigns.of_manager(staff.id)

    def open(self, campaign_id: str, staff: Staff) -> Campaign:
        """Managers open their own campaigns. The lead opens those that need or have an approval."""
        campaign = self.campaigns.get(campaign_id)
        if campaign is None or not (campaign.manager_id == staff.id or self._lead_may_see(campaign, staff)):
            raise NotAllowed("Campaign not found")
        return campaign

    def approve_as_manager(self, campaign_id: str, staff: Staff, version: int) -> Campaign:
        campaign = self.open(campaign_id, staff)
        approve_as_manager(campaign.draft, version, staff.id)
        self.campaigns.save(campaign)
        return campaign

    def approve_as_lead(self, campaign_id: str, staff: Staff, version: int) -> Campaign:
        campaign = self.open(campaign_id, staff)
        approve_as_lead(campaign.draft, version, staff.id)
        self.campaigns.save(campaign)
        return campaign

    def stop(self, campaign_id: str, staff: Staff) -> Campaign:
        self.open(campaign_id, staff)
        self.campaigns.stop(campaign_id)
        return self.campaigns.get(campaign_id)

    def live_offers(self) -> list[LiveOffer]:
        return self.campaigns.live_offers()

    @staticmethod
    def _lead_may_see(campaign: Campaign, staff: Staff) -> bool:
        waiting = campaign.draft is not None and campaign.draft.status == VersionStatus.WAITING_FOR_LEAD
        return staff.may(Permission.APPROVE_BIG) and (waiting or campaign.live_version is not None)
