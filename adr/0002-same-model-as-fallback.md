# ADR-2: The fallback is the same model on our own GPUs
**Status:** Accepted, 23 December 2026

**Context:** Groq can fail, most painfully during a sale. A smaller model could give different answers about refunds.

**Decision:** Run the same gpt-oss-120b on our own GPUs in Dammam. Start them when Groq fails, and warm them up before big sales. If nothing is available, show the policy text itself.

| Rejected | Why |
|---|---|
| Smaller model | Untested answers at the worst moment |
| Foreign provider | Breaks ADR-1 |
| GPUs always on | About $3,650 a month against $549 for Groq |

**Consequences:** Three warm nodes cover about 42% of peak. Everyone else sees the policy text. On ordinary days the GPUs take minutes to start.

**Revisit when:** volume nears 2 million turns a month, or a load test changes the numbers.
