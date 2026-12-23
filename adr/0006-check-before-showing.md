# ADR-6: Check the full answer before showing it
**Status:** Accepted, 22 December 2026

**Context:** Showing words as they arrive feels faster, but a wrong refund promise can't be taken back.

**Decision:** Wait for the Output Guard, then show the whole answer. Meanwhile, show "checking our policy".

**Rejected:** Word by word shows unchecked claims. Sentence by sentence misses a condition that comes later.

**Consequences:** The 4-second target covers the complete answer, and answers are limited to 450 tokens.

**Revisit when:** measured P95 passes 4 seconds.
