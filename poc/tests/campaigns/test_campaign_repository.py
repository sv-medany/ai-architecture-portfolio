"""The same storage tests run on SQLite and, when there is a server, on PostgreSQL."""
import pytest

from sanad.campaigns.adapters.persistence.campaign_repository import SqlCampaignRepository
from sanad.campaigns.adapters.persistence.seed_repository import seed
from sanad.campaigns.adapters.persistence.staff_repository import SqlStaffRepository
from sanad.campaigns.bootstrap import MIGRATIONS
from sanad.campaigns.domain.models import Approval, Brief, Campaign, Draft, VersionStatus
from sanad.shared.llm.models import Message, Role
from sanad.shared.persistence.database import Database

ID = "0b6f3c52-5d0e-4a39-9f6e-2f6f0c1d7a11"


@pytest.fixture()
def database(database_url):
    database = Database(database_url, MIGRATIONS)
    seed(database, "secret")
    yield database
    database.close()


def version(number, status=VersionStatus.DRAFT, **extra):
    return Draft(number, ["AUD-101"], 10, "loyal", 4200, "نص", "text", status, **extra)


def test_everything_comes_back_as_it_was_saved(database):
    campaigns = SqlCampaignRepository(database)
    campaign = Campaign(ID, "m1", "electronics", Brief("goal", "loyal", 10, ["SKU-4471"], ["AUD-102"]), version(1), [Message(Role.USER, "hi"), Message(Role.ASSISTANT, "أهلا")])
    campaigns.save(campaign)
    campaigns.save(campaign)
    assert campaigns.get(ID) == campaign
    assert campaigns.get("0b6f3c52-5d0e-4a39-9f6e-000000000000") is None


def test_customers_see_the_old_version_until_the_new_one_is_live(database):
    campaigns = SqlCampaignRepository(database)
    campaign = Campaign(ID, "m1", "electronics", draft=version(1, VersionStatus.LIVE, approvals=[Approval("manager", "m1")]))
    campaigns.save(campaign)
    campaign.draft = version(2)
    campaigns.save(campaign)
    assert campaigns.get(ID).live_version == 1 and campaigns.of_manager("m1")[0].version == 2
    campaign.draft.status = VersionStatus.LIVE
    campaigns.save(campaign)
    assert campaigns.get(ID).live_version == 2 and len(campaigns.live_offers()) == 1
    campaigns.stop(ID)
    assert campaigns.live_offers() == [] and campaigns.get(ID).draft.status == VersionStatus.STOPPED


def test_the_database_itself_refuses_two_live_versions(database):
    campaigns = SqlCampaignRepository(database)
    campaigns.save(Campaign(ID, "m1", "electronics", draft=version(1, VersionStatus.LIVE)))
    campaigns.save(Campaign(ID, "m1", "electronics", draft=version(2)))
    with pytest.raises(Exception, match="(?i)unique|one_live_version"):
        database.write("UPDATE campaign_version SET status = 'live' WHERE version = 2")


def test_approvals_are_permanent_on_postgres(database):
    if not database.is_postgres:
        pytest.skip("the trigger only exists on PostgreSQL")
    SqlCampaignRepository(database).save(Campaign(ID, "m1", "electronics", draft=version(1, VersionStatus.LIVE, approvals=[Approval("manager", "m1")])))
    with pytest.raises(Exception, match="approvals cannot be changed"):
        database.write("DELETE FROM approval")


def test_people_who_left_are_not_found(database):
    staff = SqlStaffRepository(database)
    assert staff.by_id("m3") is None and staff.by_username("omar") is None
    assert staff.by_id("m1").permissions == {"campaign.draft", "campaign.approve", "campaign.stop"}


def test_migrations_run_once(database_url):
    for _ in range(2):
        database = Database(database_url, MIGRATIONS)
        assert len(database.read("SELECT name FROM schema_migration")) == 2
        database.close()
