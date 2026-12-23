"""FastAPI service + contact-free Hybrid GraphRAG demo UI (Upwork-safe)."""
from __future__ import annotations
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from app.retriever import HybridGraphRAGEngine

app = FastAPI(title="SupplyGraph Enterprise Hybrid GraphRAG API", version="1.0.0")
engine = HybridGraphRAGEngine()


class QueryBody(BaseModel):
    question: str = Field(..., min_length=3)
    mode: Literal["vector_only", "hybrid", "hybrid_graph"] = "hybrid_graph"
    top_k: int = Field(default=3, ge=1, le=6)


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "docs": len(engine.docs), "triples": len(engine.triples)}


@app.get("/", response_class=HTMLResponse)
def demo_ui() -> str:
    return (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")


@app.post("/query")
def query_graphrag(body: QueryBody) -> dict:
    return engine.query(body.question, mode=body.mode, top_k=body.top_k)


@app.get("/graph")
def get_graph() -> dict:
    return {"triples": engine.triples, "doc_count": len(engine.docs)}
