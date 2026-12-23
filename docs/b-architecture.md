# B. Architecture

![C1 Context. Everything except WhatsApp and SMS stays inside Saudi Arabia.](../diagrams/c1-context.svg)

![C2 Deployment. Orange is new, purple has a Phase 2 agent, white already exists.](../diagrams/c2-deployment.svg "wide")

![C3 Dual path. Policies are prepared offline, so customers only wait for the bottom half.](../diagrams/c3-assistant-dual-path.svg "wide")

## Why it is split this way
We started with one service. Seven questions earned a split or a separate part.

| Question | What it changed |
|---|---|
| **Security:** can a campaign mistake expose a customer's order? | Two separate agents, each with its own data, roles and tools |
| **Security:** can the assistant change an order? | No. The Order Tool API is read-only and checks ownership itself |
| **Performance:** what if a large upload arrives during a sale? | The policy team uploads at a policy desk. Ingestion runs on its own and customers go first |
| **Performance:** what if someone runs a large report? | Analytics has its own store, the Customer Store |
| **Availability:** what if Groq fails? | The LLM Gateway switches to our own GPUs, then to the policy text |
| **Performance:** can one nightly job feed analytics? | No. Sold-out items and abandoned carts can't wait, so Debezium and Flink pass on changes live, without queries on the order database |
| **Change:** what if we replace a model? | Only the LLM Gateway knows which vendor we use |


<!-- web only -->
## Connections security should review
| From | To | Protocol | Access |
|---|---|---|---|
| Customer, staff | API Gateway | HTTPS 443 | Signed token with a role |
| Policy Team | API Gateway | HTTPS 443 | Signed token with the policy editor role |
| API Gateway | Assistant and Campaign Services | HTTPS, internal | Service identity |
| Answer Grading | PostgreSQL | TLS, internal | Reads masked chats, writes scores and reviews only |
| Assistant Service | Order Tool API | HTTPS, internal | Customer ID from the token |
| LLM Gateway | Groq in Dammam | HTTPS 443, outbound | API key from a secret store; masked text |
| Campaign Service | WhatsApp / SMS | HTTPS 443, outbound, **leaves the country** | Approved text and phone number only |
<!-- end -->

## Personalization
New customers see popular items. After three actions they see the top items for their segment: new, regular, loyal or at risk. With an order and ten actions, a two-tower model finds 500 items, then a ranker and business rules choose. No language model runs while the page loads.

## Day-1 over-engineering check
| Left out for now | Why | Add it when |
|---|---|---|
| Both agents, live | The assistant must earn trust first | Phase 1 gates hold for a month |
| Always-on GPUs | They cost seven times more than Groq | About 2 million turns a month |
| Feature store product (Feast) | Redis and the Customer Store do this | Several teams share features |
| Graph search | Answers sit in single clauses | Policies refer to each other |

**Order:** the assistant first. Personal picks, the campaign agent and refund requests are Phase 2.
