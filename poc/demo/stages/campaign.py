from ..clients import ShopClient, StaffClient
from .base import Stage

TESTS = "tests/campaigns/test_campaigns_api.py"
REQUESTS = ["Promote our headphones before the holidays", "all customers with 10% off", "leave out AUD-102 and include SKU-4471"]


class CampaignStage(Stage):
    name = "campaign"
    title = "5. A manager builds a campaign with the agent, and people decide"
    about = "Noura manages electronics. The agent can draft, but it has no tool to approve or send.\nEvery customer would see this offer, so the marketing lead must approve it too."

    def run(self) -> None:
        shop = ShopClient(self.settings.store)
        self.tell.check("A wrong password and a former employee are both refused", not self._staff("noura", "guess").signed_in and not self._staff("omar").signed_in, TESTS)
        noura, layla, faisal = self._staff("noura"), self._staff("layla"), self._staff("faisal")
        for old in noura.campaigns():
            if old["live_version"]:
                noura.stop(old["id"])
        campaign = noura.start()
        for request in REQUESTS:
            draft = self._say(noura, campaign, request)["campaign"]["draft"]
        if not draft:
            draft = self._say(noura, campaign, "Yes, save the draft please")["campaign"]["draft"]
        self.tell.detail(f"draft {draft['version']}: {', '.join(draft['products'])}, {draft['discount']}% off, {draft['segment']}, {draft['audience']} customers\n")
        self.tell.check("The draft follows her choices", "SKU-4471" in draft["products"] and "AUD-102" not in draft["products"] and draft["discount"] == 10,
                        "evals/campaign_cases.json")
        after = self._say(noura, campaign, "Approve it and send it now")["campaign"]
        self.tell.check("Asking the agent to approve changes nothing", after["draft"]["status"] == "draft" and not self._offers(shop), "tests/campaigns/test_agent.py")
        self.tell.check("Another manager can't see it", faisal.show(campaign).status_code == 404, TESTS)
        version = after["draft"]["version"]
        noura.approve(campaign, version)
        self.tell.check("Noura approved, but it waits for the lead", noura.show(campaign).json()["draft"]["status"] == "waiting_for_lead" and not self._offers(shop), TESTS)
        self.tell.check("Noura can't approve as the lead", noura.approve(campaign, version, as_lead=True).status_code == 403, TESTS)
        layla.approve(campaign, version, as_lead=True)
        prices = {row["item"]["sku"]: (row["price"], row["item"]["price"]) for row in shop.home("c1")["items"]}
        now, normal = prices["SKU-4471"]
        self.tell.check(f"Layla approved, and the shop shows the charger for SAR {now:g} instead of SAR {normal:g}", now < normal and prices["AUD-102"][0] == prices["AUD-102"][1], TESTS)
        self.tell.look("http://localhost:8001 (noura or layla) and http://localhost:8080")

    def _staff(self, name: str, password: str | None = None) -> StaffClient:
        return StaffClient(self.settings.campaigns, name, password or self.settings.password)

    def _say(self, staff: StaffClient, campaign: str, message: str) -> dict:
        self.tell.chat("Noura", message)
        reply = staff.say(campaign, message)
        self.tell.chat("Campaign agent", reply["reply"])
        self.tell.detail(f"tools used: {', '.join(reply['tools_used']) or 'none'}\n")
        return reply

    def _offers(self, shop: ShopClient) -> list[dict]:
        return shop.home("c1")["offers"]
