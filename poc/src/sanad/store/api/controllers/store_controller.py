from fastapi import HTTPException

from ....shared.config import Settings
from ...bootstrap import StoreServices
from ..schemas import EventForm, HomeView, PageSettings, ServiceStateView


class StoreController:
    def __init__(self, services: StoreServices, settings: Settings):
        self.services, self.settings = services, settings

    def home(self, customer_id: str) -> HomeView:
        return HomeView.model_validate(self.services.home.home(customer_id))

    def record(self, form: EventForm) -> None:
        if not self.services.home.record(form.customer, form.kind, form.sku):
            raise HTTPException(503, "Events can't be recorded right now")

    def customers(self) -> dict:
        overview = self.services.home.customers_overview()
        if overview is None:
            raise HTTPException(503, "The recommendation service is not answering")
        return overview

    def system(self) -> list[ServiceStateView]:
        return [ServiceStateView.model_validate(state) for state in self.services.system.now()]

    def page_settings(self) -> PageSettings:
        return PageSettings(assistant_page=self.settings.assistant_page, portal_page=self.settings.portal_page)
