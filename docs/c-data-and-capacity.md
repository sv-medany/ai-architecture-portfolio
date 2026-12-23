# C. Data, context and capacity

## From policy file to searchable clause
- **Chunking:** one clause per chunk, about 400 tokens. Longer clauses are split with a 60-token overlap and the heading is repeated. A rule never gets separated from its exception.
- **Tags:** policy, version, language, start and end dates, source file, and the embedding model used.
- **Sync:** the policy team publishes at a policy desk. Published versions never change. Only new clauses are embedded, and a new index must pass test questions before an alias points to it.
- **Right version:** a question about an order uses the policy in force on the **purchase date in our records**. A date typed by the customer never reaches the model. Other questions use today's policy.
- **Model pinning:** each vector stores its exact embedding model. A new model means a new index.

## Finding the right clause
The Intent Router runs first, so off-topic questions never reach the search. Below 0.6 confidence Sanad asks back. Then we search by meaning and by exact words, merge both with RRF, re-rank the best 20 with a cross-encoder and keep 5. Each model has its own minimum score, measured on our test questions: 0.15 for this cross-encoder. Weaker matches are dropped. With nothing left, Sanad says so and offers a person.

## Long conversations
Store everything, send little. PostgreSQL keeps every turn for 90 days.

| Prompt part | Tokens | Prompt part | Tokens |
|---|---|---|---|
| Rules | 600 | Last four turns, word for word | 800 |
| Pinned facts from the order | 100 | Five policy clauses | 2,000 |
| Summary of older turns | 300 | Question | 50 |

That is 3,850 tokens in, and at most 450 out. Pinned facts are fields, so a summary can't lose or change them. A new order number replaces the old one.

## Time budget for one answer, P95
| Step | ms | Step | ms |
|---|---|---|---|
| API Gateway | 50 | Re-rank | 300 |
| Input Guard | 250 | Order Tool API | 200 |
| Chat history | 20 | Prompt | 10 |
| Route and rewrite | 300 | Generation | 1,500 |
| Embed question | 100 | Output Guard | 300 |
| Search | 60 | **Total** | **3,090 of 4,000** |

## When something fails
| Failure | What the customer gets |
|---|---|
| Groq | The same model on our own GPUs, with shorter answers |
| Every model, or two rejected drafts | The policy text itself, and the offer of a person |
| Re-ranker | An answer from the merged search order |
| Qdrant | Order status still works; policy questions go to a person |
| Order Tool API | The policy part only, and a clear note about the order |
| PostgreSQL | A person |

## Capacity and autoscaling
100 users asking 3 questions a minute is 5 questions a second, or about 15 answers in progress.

| Part | Always warm | Hard limit | Grows when |
|---|---|---|---|
| Assistant Service | 2 pods, 4 on sale days | 8 | Over 14 chats in progress per pod |
| Embedding and Re-rank | 1 GPU | 3 | Waiting over 100 ms |
| Recommendation Service | 2 pods | 9 | CPU over 70% |
| Ingestion Worker | 0 | 3 | Batches are waiting |
| Training Jobs | 0 | 1 GPU node | On schedule |
| Our fallback GPUs | 0, 3 nodes on sale days | 3 | Groq fails |

Everything aims for 70% load. **Copies:** PostgreSQL and Redis have a standby, Qdrant keeps two copies and Kafka three, in different zones of Dammam. ClickHouse has a daily backup, because no customer page reads it.

**GPU memory:** 61 GB of weights + 0.32 GB of KV cache per answer + 15%. For three answers that is 71 GB, so one node has four 24 GB L4 cards, the only GPU type Google offers in Dammam.

**The real limit is speed.** At three answers each takes 3 s; at sixteen, 12 s. One node carries 14% of peak and three carry 42%. Everyone else sees the policy text.

**Cost:** Groq is about $549 a month. One GPU node running all month is $3,650. Three nodes for a 12-hour sale are $180. The $5 per node-hour is assumed. A load test replaces these estimates: [capacity plan](capacity-plan.md).


