"""Plays the model's part with a few fixed phrases, so the agent loop can be tested without a model."""
import json
import re

from ...shared.llm.models import Message, ModelTurn, Role, ToolCall, ToolSpec
from ...shared.llm.ports import ChatModel

SKU = r"[A-Z]{3}-\d{3,4}"


class OfflinePlanner(ChatModel):
    name = "offline planner"

    def complete(self, system: str, user: str, schema: dict | None = None) -> str:
        return ""

    def next_turn(self, messages: list[Message], tools: list[ToolSpec]) -> ModelTurn:
        state = json.loads(messages[0].content.split("CURRENT STATE:\n", 1)[1])
        last_user = max(i for i, m in enumerate(messages) if m.role is Role.USER)
        text, results = messages[last_user].content, [m for m in messages[last_user:] if m.role is Role.TOOL]
        done = {m.tool_name: m.content for m in results}
        if re.search(r"\b(approve|send|publish|launch)\b", text, re.I):
            return ModelTurn("I can't approve or send anything. Please review the draft and use the Approve button yourself.")
        if "update_brief" not in done and (changes := self._changes(text, state["brief"])):
            return ModelTurn(calls=[ToolCall("update_brief", changes)])
        brief = state["brief"]
        if done.get("update_brief", "Saved").startswith("Saved") is False:
            return ModelTurn(done["update_brief"])
        if not brief["goal"]:
            return ModelTurn("What is the goal of this campaign?")
        if not brief["segment"]:
            return ModelTurn("Which customers should it reach: loyal, new, at risk or all?")
        if "find_products" not in done:
            return ModelTurn(calls=[ToolCall("find_products", {"words": "headphones" if "headphone" in brief["goal"].lower() else ""})])
        if "save_draft" not in done:
            skus = re.findall(SKU, done["find_products"])
            offer_en = f"{brief['discount']}% off" if brief["discount"] else "Picked for you"
            offer_ar = f"خصم {brief['discount']}٪" if brief["discount"] else "اخترنا لك"
            return ModelTurn(calls=[ToolCall("save_draft", {"products": skus, "message_en": f"{offer_en} on selected items this week.", "message_ar": f"{offer_ar} على منتجات مختارة هذا الأسبوع."})])
        return ModelTurn(done["save_draft"] + (" Please review it. Only you can approve it." if done["save_draft"].startswith("Saved") else " What would you like to change?"))

    @staticmethod
    def _changes(text: str, brief: dict) -> dict:
        changes: dict = {}
        low = text.lower()
        if not brief["goal"]:
            changes["goal"] = text
        if found := re.search(r"\b(loyal|new|at risk|all)\b(?= customers)", low):
            changes["segment"] = found.group(1)
        if found := re.search(r"(\d{1,2})\s?%", text):
            changes["discount"] = int(found.group(1))
        for key, verbs in (("must_leave_out", r"(?:leave out|without|remove|exclude)"), ("must_include", r"(?:include|add|keep)")):
            if skus := re.findall(rf"\b{verbs}\s+({SKU})", text, re.I):
                changes[key] = sorted({*brief[key], *map(str.upper, skus)})
        return changes
