# E. Ready for agents

## Two agents, kept apart
| | Customer side: Refund Agent | Staff side: Campaign Agent |
|---|---|---|
| Used by | Customers | Category managers |
| Knows | Policies, own orders | Own category's products, audience sizes |
| Can do | Open a refund request, follow its status | Search products, count audiences, save drafts |
| Can't do | Approve or pay | Send, approve, or see customer names |
| Decides | Support Agent | The manager, and the Marketing Lead |

## Tool contracts
| Tool | Role | Access | Main input | Returns |
|---|---|---|---|---|
| `get_order` | Customer | Read | Order number | Order facts or "not found" |
| `find_products` | Manager | Read | Search words | Products in their category |
| `count_audience` | Manager | Read | Segment | A number, never names |
| `update_brief` | Manager | Own draft | Goal, segment, discount | Saved fields |
| `save_draft` | Manager | Own draft | Products, both texts | A new version |
| `open_refund_request` | Customer | Request | Order, reason, photo | A request number |

The user's ID and category come from the session, never the model. Invalid input is rejected first.

## LLM Gateway
All model calls go through one interface. It masks personal data, tries each host in order and rests a failing one for a minute. A new vendor is one new adapter.

## State and human approval
- **State:** decisions are saved as fields, so a long chat can't change them and work can resume later.
- **The manager always wins:** their choices are applied in code, which also tells the agent its next step.
- **Exact version:** any edit creates a new version that needs approval again.
- **Two people for big campaigns:** 25% off or 10,000 people also needs the Marketing Lead.
- **Refunds:** a Support Agent decides, and Commerce Core pays once. An agent stops after 12 steps.

<!-- web only -->
![Building a campaign over several turns. People approve; the agent can't.](../diagrams/seq-2-campaign-agent.svg)
<!-- end -->
