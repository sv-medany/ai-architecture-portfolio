# E. Ready for agents

## Two agents, kept apart
| | Customer side: Refund Agent (Phase 2) | Staff side: Campaign Agent |
|---|---|---|
| Used by | Customers | Category managers |
| Knows | Policies, own orders | Own category's products, audience sizes |
| Can do | Open a refund request, follow its status | Search products, save drafts |
| Can't do | Approve or pay | Send, approve, or see customer names |
| Decides | Support Agent | The manager, and the Marketing Lead |

## Tool contracts
| Tool | Role | Access | Main input | Returns |
|---|---|---|---|---|
| `get_order` | Customer | Read | Order number | Order facts |
| `find_products` | Manager | Read | Search words | Own category only |
| `count_audience` | Manager | Read | Segment | A number, never names |
| `update_brief` | Manager | Draft | What changed | Saved fields |
| `save_draft` | Manager | Draft | Products, both texts | A new version |
| `open_refund_request` | Customer | Request | Order, reason, photo | A request number |

The user's ID and category come from the session, never the model. **Every tool** answers within 2 seconds or returns `timeout`. Other errors are `invalid_input`, `not_found` and `not_allowed`. Reads are tried twice, writes once. The refund tool is Phase 2 and not in the PoC. **Refund requests** carry a unique key, so a repeated call returns the first request and Commerce Core can't pay twice.

## LLM Gateway
One interface for every model call. It masks personal data, tries hosts in order and rests a failing one.

## State and human approval
- **State:** decisions are saved as fields, so a long chat can't change them and work can resume later.
- **The manager always wins:** their choices are applied in code, which also tells the agent its next step.
- **Exact version:** any edit creates a new version that needs approval again.
- **Limits:** 25% off or 10,000 people also needs the Marketing Lead. An agent stops after 12 steps.

<!-- web only -->
![Building a campaign over several turns. People approve; the agent can't.](../diagrams/seq-2-campaign-agent.svg)
<!-- end -->
