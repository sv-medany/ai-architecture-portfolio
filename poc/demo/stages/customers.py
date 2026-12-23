from uuid import uuid4

from ..clients import AirflowClient, ShopClient, wait_for
from .base import Stage

TESTS = "tests/personalization/"


class CustomersStage(Stage):
    name = "customers"
    title = "6. A new customer, and the job that runs every night"
    about = "Shop events go through Kafka to ClickHouse. Every night Airflow groups the customers,\nbuilds their lists and trains the two-tower model. We start that job now."

    def run(self) -> None:
        shop, visitor = ShopClient(self.settings.store), f"visitor-{uuid4().hex[:6]}"
        airflow = AirflowClient(self.settings.airflow)
        if not shop.customers()["runs"]:
            self.tell.detail("first run on this computer, so the history is scored first")
            airflow.run()
        first = shop.home(visitor)["advice"]
        self.tell.detail(f"first visit: {first['rung']}, {first['reason']}")
        self.tell.check("First visit: what sells best", first["rung"] == "popular", TESTS)
        for sku in ("BAL-401", "SHO-402", "MAT-403"):
            shop.do(visitor, "view", sku)
        second = wait_for(lambda: (now := shop.home(visitor)["advice"])["rung"] == "segment" and now, 20) or shop.home(visitor)["advice"]
        self.tell.detail(f"after 3 looks: {second['rung']}, {second['reason']}")
        self.tell.check("After three looks: what similar customers like, within seconds", second["rung"] == "segment", TESTS)
        for sku in ("BAL-401", "SHO-402", "MAT-403", "BOT-404") * 2:
            shop.do(visitor, "view", sku)
        shop.do(visitor, "purchase", "SHO-402")
        wait_for(lambda: shop.home(visitor)["advice"]["rung"] == "personal", 10)
        last_model = shop.customers()["runs"][0]["name"]
        self.tell.say("  Starting the nightly job in Airflow...")
        self.tell.check("Airflow finished all three steps", airflow.run() == "success")
        overview = shop.customers()
        third = shop.home(visitor)
        self.tell.detail(f"the next day: {third['advice']['rung']}, segment {third['advice']['segment']}")
        self.tell.check("The next day: chosen for this customer, sports first",
                        third["advice"]["rung"] == "personal" and [row["item"]["category"] for row in third["items"][:3]].count("sports") >= 2, TESTS)
        for segment in overview["segments"]:
            self.tell.detail(f"{segment['name']:<8} {segment['customers']:>4} customers. {segment['rule']}")
        newest = overview["runs"][0]
        self.tell.check(f"The new model was tested on unseen days: {newest['recall']:.0%}, popular list {newest['popular_recall']:.0%}, {'live' if newest['is_live'] else 'not live'}",
                        newest["name"] != last_model, TESTS)
        self.tell.look("http://localhost:8080/customers.html and http://localhost:8088 (Airflow)")
