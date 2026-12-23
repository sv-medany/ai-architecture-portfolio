# ADR-9: Our order record decides the policy, in code
**Status:** Accepted, 23 December 2026

**Context:** The return time for electronics went from 14 days to 7 on 20 December. For an order bought that day, the last day is 27 December. The old policy would say 3 January. A customer can claim an earlier date, and a model may believe it.

**Decision:** Every policy version is kept with its dates. The purchase date in our order record picks the version. Dates typed by the customer are hidden from the model. Code works out the last day, and the Output Guard rejects any other date.

| Rejected | Why |
|---|---|
| Tell the model to ignore claimed dates | A prompt can be talked around |
| Always use today's policy | Breaks the promise made when the customer bought |
| Let the model calculate the date | Small models get calendar sums wrong |

**Consequences:** A question about a past purchase needs an order number. Two customers can get different answers to the same question, and each answer names its policy version.

**Revisit when:** Commerce Core stores the policy version with each order.
