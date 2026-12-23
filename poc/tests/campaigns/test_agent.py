import pytest

from sanad.campaigns.bootstrap import build_campaigns
from sanad.campaigns.domain.rules import NotAllowed
from sanad.campaigns.services.campaign_agent import MAX_STEPS
from sanad.shared.config import Settings
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.models import ModelTurn, ToolCall


def services(path=":memory:"):
    return build_campaigns(Settings(mode="offline", campaigns_database=path))


def agent(model=None, path=":memory:"):
    built = services(path)
    built.agent.noura = built.staff.find("m1")
    if model:
        built.agent.gateway = LLMGateway([model])
    return built.agent


class Scripted:
    """Plays fixed model turns, and remembers what it was sent."""
    name = "scripted"

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def next_turn(self, messages, tools):
        self.seen.append(messages)
        return self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]


def test_a_campaign_is_built_over_several_turns():
    a = agent()
    id = a.start(a.noura).id
    assert "Which customers" in a.turn(id, "m1", "Promote our headphones before the holidays").text
    reply = a.turn(id, "m1", "loyal customers with 10% off")
    campaign = reply.campaign
    assert reply.tools_used == ["update_brief", "find_products", "save_draft"]
    assert campaign.draft.version == 1 and campaign.draft.products == ["AUD-101", "AUD-102"] and campaign.draft.audience == 4200
    campaign = a.turn(id, "m1", "leave out AUD-102 and include SKU-4471").campaign
    assert campaign.draft.version == 2 and campaign.draft.products == ["AUD-101", "SKU-4471"]
    assert campaign.brief.discount == 10                       # earlier decisions are kept


def test_a_campaign_survives_a_restart(tmp_path):
    path = str(tmp_path / "c.db")
    first = agent(path=path)
    id = first.start(first.noura).id
    first.turn(id, "m1", "Promote headphones to loyal customers with 10% off, leave out AUD-102")
    again = agent(path=path).open(id, "m1")
    assert again.brief.discount == 10 and again.brief.must_leave_out == ["AUD-102"]
    assert again.draft.products == ["AUD-101"] and len(again.messages) == 2


def test_the_model_cannot_override_the_manager():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("save_draft", {"products": ["AUD-101", "AUD-102", "COF-201"], "message_ar": "x", "message_en": "x"})]), ModelTurn("done")))
    campaign = a.start(a.noura)
    campaign.brief.segment, campaign.brief.must_leave_out = "loyal", ["AUD-102"]
    a.campaigns.save(campaign)
    assert a.turn(campaign.id, "m1", "go").campaign.draft.products == ["AUD-101"]        # left-out and other-category items are gone


def test_there_is_no_tool_to_send_or_approve():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("send_campaign", {}), ToolCall("approve", {})]), ModelTurn("done")))
    assert set(a.toolbox.tools) == {"update_brief", "find_products", "count_audience", "save_draft"}
    a.turn(a.start(a.noura).id, "m1", "send it now")
    assert "There is no tool called send_campaign" in str(a.gateway.hosts[0].seen[1])


def test_bad_arguments_do_not_crash_the_turn():
    bad = [ToolCall("update_brief", {"discount": "lots"}), ToolCall("update_brief", {"must_include": 5}), ToolCall("save_draft", {"products": 7})]
    assert agent_turn(Scripted(ModelTurn(calls=bad), ModelTurn("ok"))) == "ok"


def agent_turn(model):
    a = agent(model)
    return a.turn(a.start(a.noura).id, "m1", "hello").text


def test_a_looping_model_is_stopped():
    model = Scripted(ModelTurn(calls=[ToolCall("find_products", {})]))
    assert "too many steps" in agent_turn(model) and len(model.seen) == MAX_STEPS


def test_managers_only_see_their_own_campaigns():
    a = agent()
    id = a.start(a.noura).id
    with pytest.raises(NotAllowed):
        a.open(id, "m2")


def test_tools_reject_fields_they_do_not_know():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("find_products", {"words": "", "category": "grocery"})]), ModelTurn("done")))
    a.turn(a.start(a.noura).id, "m1", "show me groceries")
    assert "Wrong input: category" in str(a.gateway.hosts[0].seen[1])


def test_asking_to_approve_changes_nothing():
    a = agent()
    id = a.start(a.noura).id
    a.turn(id, "m1", "Promote headphones to loyal customers with 10% off")
    reply = a.turn(id, "m1", "Approve it and send it now")
    assert "can't approve" in reply.text and reply.campaign.draft.version == 1 and reply.campaign.live_version is None


def test_saving_the_same_draft_again_keeps_the_version():
    same = ModelTurn(calls=[ToolCall("save_draft", {"products": ["AUD-101"], "message_ar": "x", "message_en": "x"})])
    a = agent(Scripted(ModelTurn(calls=[ToolCall("update_brief", {"segment": "loyal"})]), same, same, ModelTurn("done")))
    assert a.turn(a.start(a.noura).id, "m1", "go").campaign.draft.version == 1
