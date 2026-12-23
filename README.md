# SupplyGraph — Enterprise Hybrid GraphRAG System

**Independent R&D Demonstration Project (Synthetic Data)** — Production-grade Hybrid GraphRAG over B2B Supply Chain contracts, vendor SLAs, compliance policies, and plant dependencies. Combines **BM25 lexical search**, **dense vector similarity**, and **multi-hop knowledge graph traversal** using **Reciprocal Rank Fusion (RRF)** with **confidence-gated abstention** and **source-span inline citations**.

> **Upwork-Safe Notice:** This demo UI intentionally contains **zero contact information** (no email, phone, or social links). Message via Upwork to discuss this project.

## Signature Engineering Features

1. **Three-Signal Reciprocal Rank Fusion (RRF):** Fuses BM25 lexical rank, dense vector cosine rank, and multi-hop knowledge graph neighborhood rank with configurable weights (`w_bm25`, `w_vec`, `w_graph`, `k=60`).
2. **Confidence-Gated Abstention:** Refuses to hallucinate when fused evidence falls below `ABSTENTION_THRESHOLD`, returning `status="abstained"` with missing-entity diagnostics.
3. **Inline Clause Citations & Subgraph Proof:** Every answer cites exact `[doc_id#clause]` spans alongside the traversed graph triples (`Entity -[REL]-> Target`).
4. **Automated 3-Mode Retrieval Benchmark:** Real side-by-side comparison of **Vector-only** vs. **BM25 + Vector Hybrid** vs. **Hybrid + GraphRAG** across multi-hop, exact-clause, and out-of-domain abstention queries.
5. **Cloud-Ready Persistence Scripts:** Includes `db/seed_pgvector.sql` (Neon Postgres + `pgvector`), `db/seed_neo4j.cypher` (Neo4j AuraDB Free), and `.github/workflows/neo4j_keepalive.yml` (2-day heartbeat write so AuraDB Free never auto-pauses).

## Quick Start (Zero External Dependencies)

```bash
python3 -m unittest discover -s tests -v
python3 -m app.benchmark
```

## Run the Web UI Locally or via Render (Free, No Card)

```bash
docker compose up --build   # opens http://localhost:8080
```

Deploy free on **Render** (connect GitHub repo → Docker → **$0/month Free** → no billing card required).
