# Capacity plan

Every number here comes from `python scripts/sizing.py`. They are estimates. A load test on pre-production decides the final sizes.

![Autoscaling](../diagrams/c2-autoscaling.png)

## 1. Requirements
| | Value | Source |
|---|---|---|
| Users at once | 50 usual, 100 in Ramadan and big sales | Course design document |
| Questions per user | 3 a minute | Assumption to confirm with the business |
| Demand | 2.5 questions/s usual, 5/s peak | Calculated |
| Volume | 300,000 turns a month | Assumption |
| Complete answer, P95 | 4 s; 6 s when Groq is down | Our target |
| Tokens per answer | 3,850 in, 450 out | Prompt budget |

At peak, 5 questions/s × 3.09 s means about 15 answers are in progress at any moment. We plan three months ahead, then ask the business again.

## 2. Latency budget, P95
| Step | ms | Step | ms |
|---|---|---|---|
| API Gateway | 50 | Re-rank | 300 |
| Input Guard | 250 | Order Tool API | 200 |
| Chat history | 20 | Prompt | 10 |
| Route and rewrite | 300 | Generation | 1,500 |
| Embed question | 100 | Output Guard | 300 |
| Search | 60 | **Total** | **3,090** |

That leaves 910 ms spare. Adding up P95 values is cautious, because every step is rarely slow at once.

## 3. Services
Each pod starts from the course's sizes: 1 CPU and 2 GiB requested, limits of 2 CPU and 4 GiB.

| Service | Always warm, and hard limit | Grows when | Why this signal |
|---|---|---|---|
| Assistant Service | 2 to 8 | Over 14 chats in progress per pod | It mostly waits for models, so its CPU looks idle when it is full |
| Embedding and Re-rank | 1 to 3 GPUs | Queue wait over 100 ms | 5 questions/s × 20 clauses = 100 pairs/s |
| Recommendation Service | 2 to 9 | CPU over 70% | It does real calculation |
| Ingestion Worker | 0 to 3 | Batches are waiting | Work comes in bursts and nobody waits for it |
| Training Jobs | 0 to 1 GPU node | Nightly schedule | A new pod per run, then back to zero |
| API Gateway, Order Tool API, LLM Gateway, Campaign Service | 2 | Fixed | Low load; two pods survive one failure |
| PostgreSQL, Qdrant, Redis | Fixed | Alarm at 70% of disk or memory | Moving data around during a peak makes things worse |

**Rules for all of them**
- Two copies stay warm for everything a customer waits for. With one, a crash means waiting for a new pod. The search models keep one GPU warm, because search still works without them.
- Work that nobody waits for starts from zero.
- Aim for 70% load, plus one spare pod.
- Grow immediately, but wait 5 minutes before shrinking.
- Warn at 80%, raise an urgent alarm at 85%.
- **Before a known sale, scale first.** The Assistant Service goes to 4 pods and our own GPUs are warmed up.
- Every part has a hard limit, so a fault or an attack can't run up the bill. Per-customer rate limits stop most of it earlier. Only a person can raise a hard limit.

## 4. Copies and backups
Copies sit in different zones of the Dammam region, so data never leaves Saudi Arabia.

| Store | Copies | If one is lost | If all are lost |
|---|---|---|---|
| PostgreSQL: chats, drafts, approvals | Primary and standby, each write waits for both | The standby takes over, nothing is lost | Restore from backup: at most 5 minutes of data |
| Qdrant: policies, products | 2 of each part | The other copy answers | Rebuild from the policy documents and MLflow |
| Kafka: events | 3 of each event | Events keep flowing | Events not yet in ClickHouse are lost |
| Redis: ready results | Primary and standby | The standby takes over | The next Airflow run fills it; until then, best sellers |
| ClickHouse: history | 1, with a daily backup | Reports and training wait, customers notice nothing | Restore, then replay 7 days from Kafka |

ClickHouse has one copy on purpose. No customer page reads it, so a second server would cost more than the wait it saves.

We practice a restore every three months. A backup that was never restored is only a hope.

## 5. GPUs for the fallback model
Groq serves gpt-oss-120b. If Groq fails, we run the same model on our own GPUs, so answers keep the same quality. In Dammam, Google offers only L4 cards with 24 GB each ([zone list](https://docs.cloud.google.com/compute/docs/regions-zones/gpu-regions-zones)), so one node has four.

**Memory.** Weights 61 GB, plus 0.32 GB of KV cache per answer, plus 15%.

KV cache per token = 2 × 36 layers × 8 heads × 64 × 2 bytes = 74 KB. One answer uses 4,300 tokens.

**Speed.** Every new token re-reads the active weights and the whole KV cache, so memory bandwidth sets the limit. We assume half the theoretical speed.

| Answers at once | Memory, of 96 GB | Time for a 250-token answer | Answers/s |
|---|---|---|---|
| 1 | 71 GB | 1.2 s | 0.8 |
| **3** | **71 GB** | **3.0 s** | **1.0** |
| 8 | 73 GB | 7.0 s | 1.1 |
| 16 | 76 GB | 12.4 s | 1.3 |

**Sixteen answers fit in memory, but they would take 12 seconds each.** So each node handles 3 at a time.

At 70% load, one node carries 0.7 answers/s. That is 28% of usual busy-time demand and 14% of peak. Carrying the whole peak would take 9 nodes, or 36 GPUs.

**Decision**
- Ordinary days: 0 nodes. The first starts when Groq fails. Loading takes minutes.
- Sale days: 3 warm nodes, enough for 42% of peak.
- Everyone else sees the policy text itself and can ask for a person.
- Fallback answers are limited to 250 tokens.

## 6. Cost
| Option | Cost |
|---|---|
| Groq, 300,000 turns | $549 a month |
| One GPU node, always on | $3,650 a month |
| Three nodes for a 12-hour sale | $180 |

Running our own GPUs all the time only pays off above about 2 million turns a month, seven times our volume. One node could not carry that load, so the real break-even is higher.

Groq prices are $0.33 in and $0.71 out per million tokens. The GPU price of $5 an hour per node is an assumption. We need a Dammam quote.

## 7. Prove it before launch
1. Copy production: same network, security and sizes.
2. Load it with 50 users, then 100, then until it breaks.
3. Stop Groq in the middle of the 100-user test.
4. Measure P50 and P95, answers per second per pod, and GPU tokens per second.
5. Replace the estimates in `sizing.py` with the results.
