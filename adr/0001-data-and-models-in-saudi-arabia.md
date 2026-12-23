# ADR-1: Data and models stay in Saudi Arabia
**Status:** Accepted, 23 December 2026

**Context:** Customers share orders, phone numbers and complaints. The PDPL allows transfers abroad under conditions, and [draft rules](https://www.clydeco.com/en/insights/2026/10/sdaia-publishes-draft-amendments-to-the-pdpl) would require storage in the Kingdom.

**Decision:** Store and process customer data in the Kingdom, including model calls. gpt-oss-120b runs on [Groq inside Saudi Arabia](https://www.arabnews.com/node/2610991).

**Rejected:** The strongest foreign models. Masked text can still be personal data.

**Exception:** WhatsApp and SMS providers may handle data abroad. They receive a phone number and approved text, never order details.

**Consequences:** Fewer models to choose from. Groq must confirm in the contract that our requests stay in the Kingdom.

**Revisit when:** the final PDPL rules are published.
