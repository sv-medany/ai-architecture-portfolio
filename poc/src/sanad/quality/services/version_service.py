"""Works out exactly which version of the agents is being tested."""
import hashlib
import json

from ...assistant.adapters.ranking.factory import reranker
from ...assistant.bootstrap import minimum
from ...assistant.services import intent_router, messages
from ...campaigns.bootstrap import CampaignServices
from ...campaigns.services import campaign_agent
from ...shared.config import Settings
from ..domain.models import AgentVersion


def fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:8]


def current_version(settings: Settings, campaigns: CampaignServices) -> AgentVersion:
    offline = settings.mode == "offline"
    return AgentVersion({
        "chat_model": "none" if offline else settings.chat_model,
        "embedding_model": "offline-hash-v1" if offline else settings.embedding_model,
        "reranker": reranker(settings).name,
        "assistant_prompt": fingerprint([messages.SYSTEM, messages.FIXED]),
        "router_prompt": fingerprint([intent_router.SYSTEM, intent_router.SCHEMA]),
        "campaign_prompt": fingerprint(campaign_agent.SYSTEM),
        "campaign_tools": fingerprint(campaigns.agent.toolbox.specs()),
        "judge": "word rules" if offline else settings.judge_model,
        "minimum_scores": f"similarity {settings.minimum_similarity}, relevance {minimum(settings, reranker(settings))}, confidence {settings.minimum_confidence}",
        "policies": fingerprint({p.name: p.read_text(encoding="utf-8") for p in settings.policies.glob("*.md")}),
    })
