# ADR-5: Store every turn, send only a little
**Status:** Accepted, 22 December 2026

**Context:** "Can I return it?" needs earlier turns. Sending the whole chat costs more, fills GPU memory and confuses the search.

**Decision:** Keep every turn in PostgreSQL. Send pinned facts, a summary of up to 300 tokens, and the last four turns.

| Rejected | Why |
|---|---|
| Whole chat | No upper limit |
| Summary only | Loses dates and conditions |
| Last turns only | Forgets the order number |

**Consequences:** Summaries can lose detail, so key facts are separate fields taken from tools. Deleting a customer deletes all three.

**Revisit when:** tests show failures after long chats.
