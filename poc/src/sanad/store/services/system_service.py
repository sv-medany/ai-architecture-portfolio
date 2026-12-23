from ..domain.models import ServiceState
from ..domain.ports import ServiceMonitor


class SystemService:
    def __init__(self, monitor: ServiceMonitor):
        self.monitor = monitor

    def now(self) -> list[ServiceState]:
        return self.monitor.check()
