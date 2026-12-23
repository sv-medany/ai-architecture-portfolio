# B. Architecture

![C1 Context. Everything except WhatsApp and SMS stays inside Saudi Arabia.](../diagrams/c1-context.svg)

![C2 Containers. Orange is new, purple has a Phase 2 agent, white already exists.](../diagrams/c2-containers.svg "wide")

![C3 Dual path. Policies are prepared offline, so customers only wait for the bottom half.](../diagrams/c3-assistant-dual-path.svg "wide")

## Why it is split this way
We started with one service and asked what security, performance, availability and change would each break. Six questions earned a split or a separate part.

| Question | What it changed |
|---|---|
| **Security:** can a campaign mistake expose a customer's order? | Two separate agents, each with its own data, roles and tools |
| **Security:** can the assistant change an order? | No. The Order Tool API is read-only and checks ownership itself |
| **Performance:** what if a large upload arrives during a sale? | Ingestion runs on its own and customers go first |
| **Performance:** what if someone runs a large report? | Analytics has its own store, the Customer Store |
| **Availability:** what if Groq fails? | The LLM Gateway switches to our own GPUs, then to the policy text |
| **Change:** what if we replace a model? | Only the LLM Gateway knows which vendor we use |

The embedding model is one shared service because both paths need it. Two copies could drift apart, and search would quietly stop working.

<!-- web only -->
## Connections security should review
| From | To | Protocol | Access |
|---|---|---|---|
| Customer, staff | API Gateway | HTTPS 443 | Signed token with a role |
| API Gateway | Assistant and Campaign Services | HTTPS, internal | Service identity |
| Assistant Service | Order Tool API | HTTPS, internal | Customer ID from the token |
| LLM Gateway | Groq in Dammam | HTTPS 443, outbound | API key from a secret store; masked text |
| Campaign Service | WhatsApp / SMS | HTTPS 443, outbound, **leaves the country** | Approved text and phone number only |
<!-- end -->

## Personalization
New customers see popular items. Customers with a little history see the top items for their segment. With enough history, a two-tower model finds 500 items, then a ranker and business rules choose.

No language model runs while the home page loads. Training runs at night in Airflow. A new model goes live only if it beats the old one.

## Day-1 over-engineering check
| Left out for now | Why | Add it when |
|---|---|---|
| Both agents, live | The assistant must earn trust first | Phase 1 gates hold for a month |
| Always-on GPUs | They cost seven times more than Groq | About 2 million turns a month |
| Feature store product (Feast) | Redis and the Customer Store already do this | Several teams share features |
| Graph search | Answers sit in single clauses | Questions need links between policies |
| Answer cache | It could show an old policy | Model cost becomes a problem |
| Multi-region | Recovery is a company-wide decision | The company funds a second site |

**Order of delivery:** the assistant first, with popular and segment lists. Personal picks, the campaign agent and refund requests follow in Phase 2.
