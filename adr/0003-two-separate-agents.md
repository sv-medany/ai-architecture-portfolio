# ADR-3: Customer assistant and campaign agent are separate services
**Status:** Accepted, 23 December 2026

**Context:** Customers ask about policies and their own orders. Category managers work with stock, margins and audiences.

**Decision:** Two services with their own API, database, roles, tools and prompts. They share only model access, masking and tokens.

**Rejected:** One agent that switches role. A single prompt attack could then reach the other side's tools.

**Consequences:** Two services to deploy and monitor. Each can be released, scaled and stopped alone. Automated tests stop either from importing the other's code.

**Revisit when:** never merge them. Add a third service if a new audience appears.
