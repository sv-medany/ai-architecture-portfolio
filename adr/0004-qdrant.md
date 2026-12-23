# ADR-4: Qdrant for vectors
**Status:** Accepted, 22 December 2026

**Context:** We search policy clauses by meaning and by exact words, and personalization searches product vectors.

**Decision:** Run Qdrant in the Kingdom, with separate collections for policies and products.

| Rejected | Why |
|---|---|
| pgvector | Enough for policies alone, but search would compete with chat history for the same database |
| Managed service | Must first prove that data stays in the Kingdom |

**Consequences:** One more database to run. It can be rebuilt from the original files. An alias makes going live or back a single switch.

**Revisit when:** personalization is dropped, or the company already runs another vector database.
