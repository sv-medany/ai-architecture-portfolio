from itertools import groupby

from ....shared.llm.models import Message, Role
from ....shared.persistence.database import Database, Transaction
from ...domain.models import Approval, Brief, Campaign, CampaignSummary, Draft, LiveOffer, VersionStatus
from ...domain.repositories import CampaignRepository

# The newest version of each campaign, next to the one customers see now.
SUMMARY = """
    SELECT c.id, c.goal, c.category, s.full_name, v.version, v.status, live.version
    FROM campaign c
    JOIN staff s ON s.id = c.manager_id
    LEFT JOIN campaign_version v ON v.campaign_id = c.id
         AND v.version = (SELECT MAX(version) FROM campaign_version WHERE campaign_id = c.id)
    LEFT JOIN campaign_version live ON live.campaign_id = c.id AND live.status = 'live'
"""

# Starts from the two small partial indexes instead of reading every campaign.
FOR_LEAD = """
    WHERE c.id IN (SELECT campaign_id FROM campaign_version WHERE status = 'waiting_for_lead'
                   UNION SELECT campaign_id FROM campaign_version WHERE status = 'live')
      AND (v.status = 'waiting_for_lead' OR live.version IS NOT NULL)
    ORDER BY v.created_at LIMIT 50
"""


class SqlCampaignRepository(CampaignRepository):
    def __init__(self, database: Database):
        self.database = database

    def get(self, campaign_id: str) -> Campaign | None:
        with self.database.transaction() as now:
            rows = now.read("SELECT manager_id, category, goal, segment, discount FROM campaign WHERE id = ?", campaign_id)
            if not rows:
                return None
            manager_id, category, goal, segment, discount = rows[0]
            choices = now.read("SELECT sku, is_included FROM campaign_choice WHERE campaign_id = ? ORDER BY sku", campaign_id)
            brief = Brief(goal, segment or "", discount, [sku for sku, included in choices if included], [sku for sku, included in choices if not included])
            messages = [Message(Role(role), content) for role, content in now.read("SELECT role, content FROM campaign_message WHERE campaign_id = ? ORDER BY position", campaign_id)]
            live = now.read("SELECT version FROM campaign_version WHERE campaign_id = ? AND status = 'live'", campaign_id)
            return Campaign(campaign_id, manager_id, category, brief, self._newest(now, campaign_id), messages, live[0][0] if live else None)

    def save(self, campaign: Campaign) -> None:
        brief, draft = campaign.brief, campaign.draft
        with self.database.transaction() as now:
            now.write("""INSERT INTO campaign (id, manager_id, category, goal, segment, discount) VALUES (?, ?, ?, ?, ?, ?)
                         ON CONFLICT (id) DO UPDATE SET goal = excluded.goal, segment = excluded.segment, discount = excluded.discount""",
                      campaign.id, campaign.manager_id, campaign.category, brief.goal, brief.segment or None, brief.discount)
            now.write("DELETE FROM campaign_choice WHERE campaign_id = ?", campaign.id)
            for included, skus in ((True, brief.must_include), (False, brief.must_leave_out)):
                for sku in sorted(set(skus)):
                    now.write("INSERT INTO campaign_choice (campaign_id, sku, is_included) VALUES (?, ?, ?)", campaign.id, sku, included)
            saved = now.read("SELECT COUNT(*) FROM campaign_message WHERE campaign_id = ?", campaign.id)[0][0]
            for position, message in enumerate(campaign.messages[saved:], saved):
                now.write("INSERT INTO campaign_message (campaign_id, position, role, content) VALUES (?, ?, ?, ?)", campaign.id, position, message.role.value, message.content)
            if draft:
                self._save_version(now, campaign.id, draft)
        if draft and draft.status == VersionStatus.LIVE:
            campaign.live_version = draft.version

    def stop(self, campaign_id: str) -> None:
        self.database.write("UPDATE campaign_version SET status = 'stopped' WHERE campaign_id = ? AND status = 'live'", campaign_id)

    def of_manager(self, manager_id: str) -> list[CampaignSummary]:
        return self._summaries(SUMMARY + "WHERE c.manager_id = ? ORDER BY c.created_at DESC LIMIT 50", manager_id)

    def for_lead(self) -> list[CampaignSummary]:
        return self._summaries(SUMMARY + FOR_LEAD)

    def live_offers(self) -> list[LiveOffer]:
        rows = self.database.read(
            """SELECT v.campaign_id, v.segment, v.discount, v.message_ar, v.message_en, p.sku
               FROM campaign_version v JOIN campaign_version_product p ON p.campaign_id = v.campaign_id AND p.version = v.version
               WHERE v.status = 'live' ORDER BY v.campaign_id, p.sku""")
        return [LiveOffer(str(offer[0]), *offer[1:], products=[row[5] for row in group]) for offer, group in groupby(rows, key=lambda row: row[:5])]

    @staticmethod
    def _save_version(now: Transaction, campaign_id: str, draft: Draft) -> None:
        if draft.status == VersionStatus.LIVE:
            now.write("UPDATE campaign_version SET status = 'replaced' WHERE campaign_id = ? AND version <> ? AND status = 'live'", campaign_id, draft.version)
        is_new = not now.read("SELECT 1 FROM campaign_version WHERE campaign_id = ? AND version = ?", campaign_id, draft.version)
        if is_new:
            now.write("""INSERT INTO campaign_version (campaign_id, version, status, segment, discount, audience, message_ar, message_en)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", campaign_id, draft.version, draft.status.value, draft.segment, draft.discount, draft.audience, draft.message_ar, draft.message_en)
            for sku in draft.products:
                now.write("INSERT INTO campaign_version_product (campaign_id, version, sku) VALUES (?, ?, ?)", campaign_id, draft.version, sku)
        else:
            now.write("UPDATE campaign_version SET status = ? WHERE campaign_id = ? AND version = ?", draft.status.value, campaign_id, draft.version)
        for approval in draft.approvals:
            now.write("INSERT INTO approval (campaign_id, version, step, staff_id) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING", campaign_id, draft.version, approval.step, approval.staff_id)

    @staticmethod
    def _newest(now: Transaction, campaign_id: str) -> Draft | None:
        rows = now.read("""SELECT version, discount, segment, audience, message_ar, message_en, status
                           FROM campaign_version WHERE campaign_id = ? ORDER BY version DESC LIMIT 1""", campaign_id)
        if not rows:
            return None
        version, discount, segment, audience, message_ar, message_en, status = rows[0]
        products = [sku for (sku,) in now.read("SELECT sku FROM campaign_version_product WHERE campaign_id = ? AND version = ? ORDER BY sku", campaign_id, version)]
        approvals = [Approval(*row) for row in now.read("SELECT step, staff_id FROM approval WHERE campaign_id = ? AND version = ? ORDER BY approved_at", campaign_id, version)]
        return Draft(version, products, discount, segment, audience, message_ar, message_en, VersionStatus(status), approvals)

    def _summaries(self, sql: str, *values) -> list[CampaignSummary]:
        return [CampaignSummary(str(row[0]), *row[1:]) for row in self.database.read(sql, *values)]
