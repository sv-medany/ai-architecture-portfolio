"""The demo in order. Each stage can also run alone."""
from .campaign import CampaignStage
from .customers import CustomersStage
from .dates import DatesStage
from .feedback import FeedbackStage
from .policy_change import PolicyChangeStage
from .release import ReleaseStage
from .router import RouterStage
from .system import SystemStage

STAGES = [SystemStage, DatesStage, RouterStage, PolicyChangeStage, CampaignStage, CustomersStage, FeedbackStage, ReleaseStage]
