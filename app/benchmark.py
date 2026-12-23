"""Automated 3-mode retrieval benchmark: Vector-only vs Hybrid vs Hybrid + GraphRAG."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from app.retriever import HybridGraphRAGEngine


EVAL_SET = [
    {
        "id": "Q1",
        "type": "exact_clause",
        "question": "What is the cure period under clause 4.2 for Apex Precision Components?",
        "expected_docs": ["CTR-2026-01"],
        "should_abstain": False,
    },
    {
        "id": "Q2",
        "type": "multi_hop",
        "question": "Which secondary supplier mitigates a customs hold disrupting Plant B?",
        "expected_docs": ["CTR-2026-05", "INC-2026-14"],
        "should_abstain": False,
    },
    {
        "id": "Q3",
        "type": "multi_hop",
        "question": "If a vendor has a SOC 2 exception, who must approve their renewal?",
        "expected_docs": ["POL-2026-08", "CTR-2026-03"],
        "should_abstain": False,
    },
    {
        "id": "Q4",
        "type": "multi_hop",
        "question": "Which ISO-14001 certified suppliers serve Plant A?",
        "expected_docs": ["CTR-2026-04", "CTR-2026-06"],
        "should_abstain": False,
    },
    {
        "id": "Q5",
        "type": "lexical_exact",
        "question": "What triggers expedited air-freight backup under clause 7.1?",
        "expected_docs": ["CTR-2026-02"],
        "should_abstain": False,
    },
    {
        "id": "Q6",
        "type": "abstention",
        "question": "What is our corporate cryptocurrency treasury policy for Mars cargo?",
        "expected_docs": [],
        "should_abstain": True,
    },
]


def run_benchmark(out_json: str = "./logs/benchmark_results.json", out_log: str = "./logs/benchmark.log") -> dict:
    Path(out_json).parent.mkdir(parents=True, exist_ok=True)
    engine = HybridGraphRAGEngine()
    modes = ["vector_only", "hybrid", "hybrid_graph"]
    report: dict[str, dict] = {}
    lines = ["=== SUPPLYGRAPH HYBRID GRAPHRAG BENCHMARK (6 EVALUATED QUERIES) ==="]

    for mode in modes:
        recall_hits = 0
        answerable = 0
        mrr_sum = 0.0
        abstain_correct = 0
        abstain_total = 0
        latencies = []
        details = []

        for item in EVAL_SET:
            res = engine.query(item["question"], mode=mode, top_k=3)
            latencies.append(res["latency_ms"])
            got_docs = [r["doc_id"] for r in res["results"]]

            if item["should_abstain"]:
                abstain_total += 1
                ok = res["status"] == "abstained"
                if ok:
                    abstain_correct += 1
                details.append({"id": item["id"], "type": item["type"], "status": res["status"], "ok": ok})
            else:
                answerable += 1
                expected = set(item["expected_docs"])
                hits = len(expected.intersection(got_docs))
                recall = hits / len(expected)
                recall_hits += recall
                rr = 0.0
                for rank, d in enumerate(got_docs, start=1):
                    if d in expected:
                        rr = 1.0 / rank
                        break
                mrr_sum += rr
                details.append({"id": item["id"], "type": item["type"], "got": got_docs, "expected": item["expected_docs"], "recall@3": round(recall, 2), "rr": round(rr, 2)})

        metrics = {
            "recall_at_3": round((recall_hits / answerable) * 100, 1),
            "mrr": round(mrr_sum / answerable, 3),
            "abstention_accuracy": round((abstain_correct / abstain_total) * 100, 1),
            "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
            "details": details,
        }
        report[mode] = metrics
        lines.append(
            f"{mode:<14} | Recall@3={metrics['recall_at_3']:5.1f}% | MRR={metrics['mrr']:.3f} | "
            f"AbstainAcc={metrics['abstention_accuracy']:5.1f}% | AvgLat={metrics['avg_latency_ms']:.2f}ms"
        )

    text = "\n".join(lines) + "\n"
    Path(out_log).write_text(text, encoding="utf-8")
    Path(out_json).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(text)
    return report


if __name__ == "__main__":
    run_benchmark()
