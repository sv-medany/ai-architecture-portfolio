"""Every capacity number in docs/capacity-plan.md comes from here. Run: python scripts/sizing.py"""
from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class Workload:
    users_normal: int = 50              # course design document, last six months
    users_peak: int = 100               # Ramadan and big sales
    questions_per_minute: int = 3
    turns_per_month: int = 300_000      # assumption: 60,000 chats of 5 turns
    tokens_in: int = 3850
    tokens_out: int = 450
    fallback_tokens_out: int = 250      # shorter answers while we run on our own GPUs


@dataclass(frozen=True)
class Model:
    """gpt-oss-120b, from its model card."""
    weights_gb: float = 61
    layers: int = 36
    kv_heads: int = 8
    head_dim: int = 64
    experts: int = 128
    experts_per_token: int = 4
    expert_share: float = 0.987         # 117B parameters, 5.1B active


@dataclass(frozen=True)
class GpuNode:
    """Four L4 cards: the only GPU type Google offers in Dammam."""
    cards: int = 4
    memory_gb: int = 24
    bandwidth_gb_s: int = 300
    efficiency: float = 0.5             # assumption until we benchmark
    dollars_per_hour: float = 5         # assumption


UTILISATION = 0.7
LATENCY_MS = {"API Gateway": 50, "Input Guard": 250, "Chat history": 20, "Route and rewrite": 300, "Embed question": 100, "Search": 60,
              "Re-rank": 300, "Order Tool API": 200, "Prompt": 10, "Generation": 1500, "Output Guard": 300}
W, M, G = Workload(), Model(), GpuNode()


def pods(demand: float, per_pod: float, spare: int = 1) -> int:
    """Enough pods at 70% load, plus a spare."""
    return ceil(demand / (per_pod * UTILISATION)) + spare


def kv_gb(tokens: int, bytes_per_value: int = 2) -> float:
    return 2 * M.layers * M.kv_heads * M.head_dim * bytes_per_value * tokens / 1e9


def node_memory(answers: int) -> float:
    return (M.weights_gb + answers * kv_gb(W.tokens_in + W.tokens_out)) * 1.15


def tokens_per_second_each(answers: int) -> float:
    """Decode ceiling: memory bandwidth divided by what one step reads."""
    touched = 1 - (1 - M.experts_per_token / M.experts) ** answers
    read = M.weights_gb * (1 - M.expert_share + M.expert_share * touched) + answers * kv_gb(W.tokens_in + W.tokens_out)
    return G.cards * G.bandwidth_gb_s * G.efficiency / read


def main() -> None:
    normal, peak = (u * W.questions_per_minute / 60 for u in (W.users_normal, W.users_peak))
    seconds = sum(LATENCY_MS.values()) / 1000
    in_flight = peak * seconds
    print(f"1 Demand: {normal:.1f}/s normal, {peak:.0f}/s peak, {W.turns_per_month / 30 / 86400:.2f}/s month average")
    print(f"  Latency P95 {seconds:.2f} s, headroom {4 - seconds:.2f} s, {in_flight:.1f} in flight at peak")
    print(f"  Assistant pods, 20 in flight each: {pods(in_flight, 20)}   Re-rank GPUs, 100 pairs/s against 60/s: {pods(100, 60, 0)}")
    print(f"  Recommendation pods, 1,000/s against 200/s: {pods(1000, 200)}")
    print(f"2 Weights {M.weights_gb} GB")
    print(f"3 KV {kv_gb(1) * 1e6:.0f} KB/token, {kv_gb(4300):.2f} GB/answer; one node has {G.cards * G.memory_gb} GB")
    for n in (1, 2, 3, 4, 8, 16):
        speed = tokens_per_second_each(n)
        wait = W.fallback_tokens_out / speed
        print(f"  {n:>2} answers: {node_memory(n):.0f} GB, {speed:.0f} tokens/s each, {wait:.1f} s for {W.fallback_tokens_out} tokens, {n / wait:.2f} answers/s")
    per_node = 3 / (W.fallback_tokens_out / tokens_per_second_each(3)) * UTILISATION
    print(f"5 One node carries {per_node:.2f}/s: {per_node / normal:.0%} of normal, {per_node / peak:.0%} of peak; three nodes {3 * per_node / peak:.0%}; full peak needs {ceil(peak / per_node) + 1} nodes")
    turn = (W.tokens_in * 0.33 + W.tokens_out * 0.71) / 1e6 + 0.8 * (700 * 0.33 + 100 * 0.71) / 1e6
    always = G.dollars_per_hour * 730
    print(f"6 Groq ${turn:.5f}/turn, ${turn * W.turns_per_month:,.0f}/month; one node always on ${always:,.0f}/month, break-even {always / turn / 1e6:.1f}M turns; three nodes for a 12 h sale ${3 * 12 * G.dollars_per_hour:,.0f}")
    print(f"  Embedding 10,000 clauses: {10_000 / 60 / 60:.0f} min on GPU, {10_000 / 6 / 60:.0f} min on CPU")


if __name__ == "__main__":
    main()
