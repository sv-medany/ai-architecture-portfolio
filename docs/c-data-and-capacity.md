# C. Data, context and capacity

## From policy file to searchable clause
- **Chunking:** one clause per chunk, about 400 tokens. Longer clauses are split with a 60-token overlap and the heading is repeated. A rule never gets separated from its exception.
- **Tags:** policy, version, language, start and end dates, source file, and the embedding model used.
- **Sync:** Airflow re-processes only changed files. A new index must pass test questions before an alias points to it. Going back is one switch.
- **Right version:** a question about an order uses the policy in force on the **purchase date**. Other questions use today's.
- **Model pinning:** the exact embedding model is stored with every vector. Changing it means building a new index.

## Finding the right clause
Search by meaning and by exact words, merge both with RRF, re-rank the best 20 and keep 5. If nothing is relevant enough, Sanad says so and offers a person.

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
| Groq and our GPUs | The policy text itself, and the offer of a person |
| Re-ranker | An answer from the merged search order |
| Qdrant | Order status still works; policy questions go to a person |
| Order Tool API | The policy part only, and a clear note about the order |
| PostgreSQL | A person |

## Capacity and autoscaling
100 users asking 3 questions a minute is 5 questions a second, or about 15 answers in progress.

| Part | Size | Grows when |
|---|---|---|
| Assistant Service | 2 to 8 pods, 4 on sale days | Over 14 chats in progress per pod |
| Embedding and Re-rank | 1 to 3 GPUs | Waiting over 100 ms |
| Recommendation Service | 2 to 9 pods | CPU over 70% |
| Ingestion Worker | 0 to 3 | Batches are waiting |
| Training Jobs | 0 to 1 GPU node, nightly | On schedule |
| Our fallback GPUs | 0 to 3 nodes, warm on sale days | Groq fails |

Pods start at 1 CPU and 2 GiB, with limits of 2 CPU and 4 GiB. Everything aims for 70% load. Databases stay a fixed size with a standby.

**GPU memory:** 61 GB of weights + 0.32 GB of KV cache per answer + 15%. For three answers that is 71 GB, so one node has four 24 GB L4 cards, the only GPU type Google offers in Dammam.

**The real limit is speed.** Sixteen answers fit in 76 GB, but each would take 12 s. At three, each takes 3 s. One node carries 14% of peak, and three carry 42%. Everyone else sees the policy text.

**Cost:** Groq is about $549 a month. One GPU node running all month is $3,650. Three nodes for a 12-hour sale are $180. The $5 per node-hour is our assumption.

These are estimates until a load test. Full working: [capacity plan](capacity-plan.md).
