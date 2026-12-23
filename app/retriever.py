"""Pure-Python Hybrid GraphRAG engine: BM25 + Dense Hashing Vector + Multi-Hop Graph + RRF."""
from __future__ import annotations
import json
import math
import re
import time
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any


TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-§.]*", re.IGNORECASE)
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "what", "which", "who", "how", "why", "when", "where",
    "does", "into", "over", "under", "about", "our", "any", "all", "can", "will",
    "is", "in", "on", "at", "to", "of", "by", "or", "an", "a", "be", "if",
}

ENTITY_ALIASES = {
    "apex": "V-101", "v-101": "V-101", "nordic": "V-204", "v-204": "V-204",
    "quasar": "V-309", "v-309": "V-309", "himalayan": "V-412", "v-412": "V-412",
    "pacific": "V-518", "v-518": "V-518", "rheinland": "V-625", "v-625": "V-625",
    "plant a": "PLANT-A", "plant-a": "PLANT-A", "dehradun": "PLANT-A",
    "plant b": "PLANT-B", "plant-b": "PLANT-B", "pune": "PLANT-B",
    "cnc": "CNC-SENSOR", "cnc-sensor": "CNC-SENSOR", "servo": "CNC-SENSOR",
    "kiln": "KILN-LINE-2", "kiln-line-2": "KILN-LINE-2", "refractory": "KILN-LINE-2",
    "rotterdam": "CORRIDOR-EU-IN", "corridor": "CORRIDOR-EU-IN", "customs": "CUSTOMS-HOLD",
    "soc 2": "SOC2-GAP", "soc2": "SOC2-GAP", "watchlist": "SOC2-GAP",
    "approval": "POLICY-FIN-10K", "10000": "POLICY-FIN-10K", "10,000": "POLICY-FIN-10K",
    "vp procurement": "VP-PROCUREMENT", "iso-14001": "ISO-14001", "iso-9001": "ISO-9001",
    "single-source": "SINGLE-SOURCE-RISK", "secondary": "V-518", "backup": "V-518",
}


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOPWORDS and len(t) > 1]


def dense_vector(text: str, dims: int = 128) -> list[float]:
    """Deterministic character/word n-gram projection vector (zero PyTorch/DLL dependency)."""
    vec = [0.0] * dims
    toks = tokenize(text)
    for tok in toks:
        h = 2166136261
        for ch in tok:
            h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
        vec[h % dims] += 1.0
        # Add stemmed prefix bucket to mimic semantic proximity
        stem = tok[:4]
        hs = 2166136261
        for ch in stem:
            hs = ((hs ^ ord(ch)) * 16777619) & 0xFFFFFFFF
        vec[hs % dims] += 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class HybridGraphRAGEngine:
    def __init__(
        self,
        corpus_path: str = "./data/corpus.json",
        triples_path: str = "./data/graph_triples.json",
        rrf_k: int = 60,
        w_bm25: float = 0.40,
        w_vec: float = 0.30,
        w_graph: float = 0.30,
        abstention_threshold: float = 0.011,
    ) -> None:
        self.docs = json.loads(Path(corpus_path).read_text(encoding="utf-8"))
        self.triples = json.loads(Path(triples_path).read_text(encoding="utf-8"))
        self.rrf_k = rrf_k
        self.w_bm25 = w_bm25
        self.w_vec = w_vec
        self.w_graph = w_graph
        self.abstention_threshold = abstention_threshold

        # Build BM25 stats
        self.doc_tokens = [tokenize(f"{d['title']} {d['text']} {' '.join(d['entities'])}") for d in self.docs]
        self.doc_freqs = [Counter(toks) for toks in self.doc_tokens]
        self.avgdl = sum(len(t) for t in self.doc_tokens) / max(1, len(self.doc_tokens))
        df_counts: dict[str, int] = defaultdict(int)
        for toks in self.doc_tokens:
            for term in set(toks):
                df_counts[term] += 1
        self.idf = {
            t: math.log(1 + (len(self.docs) - df + 0.5) / (df + 0.5))
            for t, df in df_counts.items()
        }

        # Pre-compute dense embeddings
        self.doc_vecs = [
            dense_vector(f"{d['title']} {d['text']} {' '.join(d['entities'])}") for d in self.docs
        ]

        # Build undirected adjacency list for multi-hop graph traversal
        self.adj: dict[str, list[dict[str, str]]] = defaultdict(list)
        for tr in self.triples:
            self.adj[tr["src"]].append(tr)
            self.adj[tr["dst"]].append(tr)

    def _bm25_scores(self, query: str) -> list[float]:
        q_toks = tokenize(query)
        k1, b = 1.5, 0.75
        scores = []
        for idx, freqs in enumerate(self.doc_freqs):
            dl = len(self.doc_tokens[idx]) or 1
            s = 0.0
            for qt in q_toks:
                tf = freqs.get(qt, 0)
                if tf > 0:
                    denom = tf + k1 * (1 - b + b * dl / self.avgdl)
                    s += self.idf.get(qt, 0.0) * (tf * (k1 + 1)) / denom
            scores.append(s)
        return scores

    def _vector_scores(self, query: str) -> list[float]:
        qv = dense_vector(query)
        return [cosine(qv, dv) for dv in self.doc_vecs]

    def _extract_seed_entities(self, query: str) -> list[str]:
        low = query.lower()
        found = []
        for alias, ent_id in ENTITY_ALIASES.items():
            if alias in low and ent_id not in found:
                found.append(ent_id)
        return found

    def _graph_expand(self, seed_entities: list[str], max_hops: int = 2) -> tuple[dict[str, float], list[dict[str, str]]]:
        if not seed_entities:
            return {}, []
        entity_weights: dict[str, float] = {e: 1.0 for e in seed_entities}
        queue: deque[tuple[str, int]] = deque((e, 0) for e in seed_entities)
        visited_edges: list[dict[str, str]] = []
        seen_edge_keys: set[tuple[str, str, str]] = set()

        while queue:
            cur, depth = queue.popleft()
            if depth >= max_hops:
                continue
            for edge in self.adj.get(cur, []):
                ek = (edge["src"], edge["rel"], edge["dst"])
                if ek not in seen_edge_keys:
                    seen_edge_keys.add(ek)
                    visited_edges.append(edge)
                nxt = edge["dst"] if edge["src"] == cur else edge["src"]
                weight = 0.65 if depth == 0 else 0.35
                if weight > entity_weights.get(nxt, 0.0):
                    entity_weights[nxt] = weight
                    queue.append((nxt, depth + 1))
        return entity_weights, visited_edges

    def _graph_doc_scores(self, entity_weights: dict[str, float]) -> list[float]:
        if not entity_weights:
            return [0.0] * len(self.docs)
        scores = []
        for d in self.docs:
            score = sum(entity_weights.get(e, 0.0) for e in d["entities"])
            scores.append(score)
        return scores

    def _ranks(self, scores: list[float]) -> dict[int, int]:
        ranked = sorted(
            [(idx, s) for idx, s in enumerate(scores) if s > 0.0],
            key=lambda x: x[1],
            reverse=True,
        )
        return {idx: rank + 1 for rank, (idx, _) in enumerate(ranked)}

    def query(self, question: str, mode: str = "hybrid_graph", top_k: int = 3) -> dict[str, Any]:
        t0 = time.perf_counter()
        if mode not in {"vector_only", "hybrid", "hybrid_graph"}:
            raise ValueError(f"Unsupported mode: {mode}")

        bm25 = self._bm25_scores(question)
        vec = self._vector_scores(question)
        seeds = self._extract_seed_entities(question)
        ent_weights, subgraph = self._graph_expand(seeds, max_hops=2)
        graph_s = self._graph_doc_scores(ent_weights) if mode == "hybrid_graph" else [0.0] * len(self.docs)

        r_bm25 = self._ranks(bm25)
        r_vec = self._ranks(vec)
        r_graph = self._ranks(graph_s)

        fused = []
        for idx in range(len(self.docs)):
            if mode == "vector_only":
                score = (1.0 / (self.rrf_k + r_vec[idx])) if idx in r_vec else 0.0
                raw_sim = vec[idx]
            elif mode == "hybrid":
                score = 0.0
                if idx in r_bm25:
                    score += 0.5 / (self.rrf_k + r_bm25[idx])
                if idx in r_vec:
                    score += 0.5 / (self.rrf_k + r_vec[idx])
                raw_sim = max(vec[idx], min(1.0, bm25[idx] / 5.0))
            else:
                score = 0.0
                if idx in r_bm25:
                    score += self.w_bm25 / (self.rrf_k + r_bm25[idx])
                if idx in r_vec:
                    score += self.w_vec / (self.rrf_k + r_vec[idx])
                if idx in r_graph:
                    score += self.w_graph / (self.rrf_k + r_graph[idx])
                raw_sim = max(vec[idx], min(1.0, bm25[idx] / 5.0), min(1.0, graph_s[idx] / 2.0))

            fused.append((idx, score, raw_sim))

        fused.sort(key=lambda x: x[1], reverse=True)
        top = fused[:top_k]
        best_score = top[0][1] if top else 0.0
        best_raw = top[0][2] if top else 0.0

        # Confidence-gated abstention check (refuse weak/out-of-domain queries)
        q_toks = set(tokenize(question))
        best_idx = top[0][0] if top else -1
        best_tok_ov = (
            len(q_toks & set(self.doc_tokens[best_idx])) / max(1, len(q_toks))
            if best_idx >= 0 and q_toks
            else 0.0
        )
        if mode == "vector_only":
            abstain = (best_score < self.abstention_threshold) or (best_raw < 0.30 and best_tok_ov < 0.25)
        else:
            abstain = (best_score < self.abstention_threshold) or (
                not seeds and best_tok_ov < 0.25 and best_raw < 0.45
            )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        if abstain:
            return {
                "status": "abstained",
                "mode": mode,
                "question": question,
                "answer": (
                    "Insufficient grounded evidence in the procurement corpus and knowledge graph "
                    "to answer safely. Please refine the query with a known vendor, plant, clause, or policy ID."
                ),
                "citations": [],
                "seed_entities": seeds,
                "subgraph_triples": [],
                "results": [],
                "confidence_score": round(best_score, 5),
                "latency_ms": latency_ms,
            }

        results = []
        citations = []
        for idx, score, _ in top:
            if score <= 0:
                continue
            d = self.docs[idx]
            cite = f"[{d['doc_id']} {d['clause']}]"
            citations.append(cite)
            results.append(
                {
                    "citation": cite,
                    "doc_id": d["doc_id"],
                    "clause": d["clause"],
                    "title": d["title"],
                    "entities": d["entities"],
                    "snippet": d["text"],
                    "rrf_score": round(score, 5),
                    "signals": {
                        "bm25": round(bm25[idx], 3),
                        "vector": round(vec[idx], 3),
                        "graph": round(graph_s[idx], 3),
                    },
                }
            )

        lead = results[0]
        extra = f" Related graph context also links {', '.join(c['citation'] for c in results[1:])}." if len(results) > 1 else ""
        answer = f"{lead['snippet']} {lead['citation']}{extra}"

        return {
            "status": "grounded",
            "mode": mode,
            "question": question,
            "answer": answer,
            "citations": citations,
            "seed_entities": seeds,
            "subgraph_triples": subgraph[:10] if mode == "hybrid_graph" else [],
            "results": results,
            "confidence_score": round(best_score, 5),
            "latency_ms": latency_ms,
        }
