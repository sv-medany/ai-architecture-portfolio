from ..clients import ShopClient
from .base import Stage


class SystemStage(Stage):
    name = "system"
    title = "1. Every part of the system is running"
    about = "The shop asks each service one cheap question."

    def run(self) -> None:
        for service in ShopClient(self.settings.store).system():
            self.tell.check(f"{service['name']} answers", service["is_up"])
        self.tell.look("http://localhost:8080/system.html")
