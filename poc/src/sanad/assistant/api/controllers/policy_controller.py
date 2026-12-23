from ....shared.dates import today_in_riyadh
from ...services.policy_status_service import PolicyStatusService
from ..schemas import PolicyStatusView


class PolicyController:
    def __init__(self, policies: PolicyStatusService):
        self.policies = policies

    def status(self) -> PolicyStatusView:
        return PolicyStatusView.model_validate(self.policies.now(today_in_riyadh()))
