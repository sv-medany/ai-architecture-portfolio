# A. Framing, governance and decisions

## The business problem
A Saudi online store answers return questions by hand, in Arabic and English. Everyone sees the same home page and gets the same campaigns. Sanad (سند, "support") fixes these three things.

| Goal | Today | Target |
|---|---|---|
| Customer satisfaction (CSAT) | 60% | 80% |
| Questions solved without a person | None; all handled by hand | 70% |

**How we measure:** CSAT is one question after each chat. Solved means nobody took over and the customer didn't ask again within 7 days.

**Not a goal:** fewer refunds. Sanad explains the policy. A person decides, and Commerce Core pays.

The store is fictional. Assumptions to confirm: 50 users at once, 100 in Ramadan and sales, 300,000 chat turns a month.

## What matters most, in order
| Rank | Requirement | Target |
|---|---|---|
| 1 | Privacy | No customer ever sees another customer's data |
| 2 | Correct answers | At least 95% supported by a cited policy clause |
| 3 | Speed | 95% of complete answers within 4 s; 6 s when the main model is down |
| 4 | Availability | 99.5% a month. Showing the policy text counts as available |
| 5 | Cost | At most $0.003 of model spend per turn |
| 6 | Auditability | Every answer traces back to its clauses, prompt and model |

## Principles
1. **Customer data stays in Saudi Arabia,** stored and in transit. This covers the models too.
2. **Agents propose, people decide.** No agent can send a campaign or approve a refund.
3. **Rules that matter live in code.** A prompt can be talked around; a permission check can't.
4. **Customer pages never wait for analytics.** Serving and analytics use separate stores.
5. **Start simple.** Every extra part needs a measured reason.

## Decisions
| ADR | Decision | Instead of | Main cost we accept |
|---|---|---|---|
| [1](../adr/0001-data-and-models-in-saudi-arabia.md) | Data and models stay in Saudi Arabia | Stronger models abroad | Fewer models |
| [2](../adr/0002-same-model-as-fallback.md) | Fallback: the same model on our GPUs | A smaller model | Covers part of peak |
| [3](../adr/0003-two-separate-agents.md) | Two agents, each its own service | One agent that switches role | Two services to run |
| [4](../adr/0004-qdrant.md) | Qdrant for vectors | pgvector next to the chats | One more database |
| [5](../adr/0005-hybrid-conversation-memory.md) | Store every turn, send only a little | Sending the whole chat | Some detail is lost |
| [6](../adr/0006-check-before-showing.md) | Check the full answer before showing it | Showing it word by word | A longer wait |
| [7](../adr/0007-separate-serving-and-analytics.md) | Separate serving from analytics | One database for both | Data must be copied |
| [8](../adr/0008-agents-propose-people-approve.md) | Agents propose, people approve | Automatic approval | Slower than automation |
| [9](../adr/0009-our-records-decide-the-policy.md) | Our order record picks the policy | The date a customer claims | Needs an order number |
| [10](../adr/0010-no-release-without-the-same-tests.md) | No release without passing the same tests | Testing only what changed | Slower releases |

## Review board and PDPL checklist
The Personal Data Protection Law (PDPL). Not legal advice. Every row closes before launch.

| Item | What we do | Owner |
|---|---|---|
| Where data lives | Everything in the Kingdom. The law allows transfers under conditions, and [draft rules from October 2026](https://www.clydeco.com/en/insights/2026/10/sdaia-publishes-draft-amendments-to-the-pdpl) would require storage in the Kingdom | Architecture |
| WhatsApp and SMS | Phone number and approved text may leave the country. Needs a transfer basis and risk assessment | Legal |
| Marketing consent | [Opt-in before any marketing message](https://cms.law/en/are/legal-updates/one-year-anniversary-saudi-personal-data-protection-law), checked again just before sending | Marketing |
| Customer requests | [Answer within 30 days](https://www.clydeco.com/en/insights/2023/09/saudi-arabia-issues-implementing-regulations). Deleting removes turns, summaries and pinned facts | Support |
| Data breach | [Tell the regulator, SDAIA, within 72 hours](https://www.clydeco.com/en/insights/2023/09/saudi-arabia-issues-implementing-regulations) | Security |
| Retention | Chats 90 days. Order records follow Commerce Core's five-year rule | Legal |
| Least data | Personal data is masked before any model sees it | Engineering |
| Security tests | Every attack case in section D passes | Security |

